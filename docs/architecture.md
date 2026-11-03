# DataMind Architecture

This document describes the architecture that is implemented in the repository
as of **2026-10-31**. It is an implementation reference, not a product roadmap.
Items that are proposed but not built are confined to
[Proposed architecture and future improvements](#10-proposed-architecture-and-future-improvements).
The behavior described here was verified by source inspection, CLI help, and
the offline test suite; all 246 tests currently pass. A full real-LLM workflow
was not executed for this documentation update.

The historical [architecture audit](../.architecture_audit/architecture_proposal.md)
predates the modularization. Most of its proposed target directory structure now
exists, but its descriptions of the old notebooks and monolithic files are not a
description of the current code. Use this document for current behavior.

## Contents

1. [Purpose and scope](#1-purpose-and-scope)
2. [System overview](#2-system-overview)
3. [Component architecture](#3-component-architecture)
4. [Execution sequence](#4-execution-sequence)
5. [State, schemas, and contracts](#5-state-schemas-and-contracts)
6. [Artifacts and persistence](#6-artifacts-and-persistence)
7. [Configuration and integrations](#7-configuration-and-integrations)
8. [Security, trust, and verification boundaries](#8-security-trust-and-verification-boundaries)
9. [Current limitations and design decisions](#9-current-limitations-and-design-decisions)
10. [Proposed architecture and future improvements](#10-proposed-architecture-and-future-improvements)
11. [Related documentation](#11-related-documentation)

## 1. Purpose and scope

DataMind is a local, single-process, file-backed multi-agent analysis pipeline.
It takes a CSV or Excel dataset described by a JSON configuration and a
`DatasetSpec`, plans analytical responsibilities and tasks, executes each
responsibility through a coding agent, asks a reviewer to check reported
coverage, and synthesizes the persisted findings.

The current architecture is optimized for:

- **Inspectability.** Plans, implementation contracts, task prompts, findings,
  reviews, and synthesis output are readable local artifacts.
- **Separation of concerns.** Planning, execution, reviewing, synthesis, and
  orchestration have separate modules.
- **A fixed file perimeter.** The Coding Agent's file tools operate only inside
  the project's `warehouse/` directory; `run_code_file` is not a sandbox.
- **Offline testability.** The test suite replaces LLM and agent calls with
  fakes and does not require network access.

It is not currently optimized for production deployment, multi-tenant
isolation, resumable graphs, or independent factual verification. Those are
explicit non-goals or future work, not implemented features.

## 2. System overview

The runtime has four planes:

1. **Entry and orchestration.** `main.py` loads a JSON dataset configuration
   into a `DatasetSpec` through `src/config/dataset_loader.py`; a Python caller
   may construct a `DatasetSpec` directly. `src/orchestration/pipeline.py`
   creates a `RunContext` and coordinates the stages.
2. **Planning.** A LangGraph graph profiles the dataframe, plans
   responsibilities, and fans out one task planner per responsibility.
3. **Execution and review.** The Task Lead Executor turns each responsibility
   into an implementation contract, generates task prompts, invokes the Coding
   Agent, and runs the coverage-review/repair cycle.
4. **Summarisation and synthesis.** The Task Summariser reads each of one
   responsibility's findings from the run directory and writes an independent
   Markdown summary per finding under `summaries/`. The Responsibility
   Synthesizer then consumes those summaries and writes
   `synthesis/<responsibility_id>_Synthesis.md`. Both steps run immediately
   after that responsibility's execution and review/repair cycle, before the
   next responsibility starts, so each report is retained.

All stages share one run ID. Run-scoped artifacts such as plans, findings,
reviews, synthesis, and the summary are written beneath the run directory;
contracts and task prompts live under the warehouse's `.agent/` directory. The
current implementation uses the local filesystem as its only persistence layer;
there is no database, queue, web service, or checkpointer.

```mermaid
flowchart TB
    subgraph Entry["Entry points"]
        CLI["main.py CLI"]
        API["Python API: run_end_to_end and stage functions"]
        DEMO["Thin notebooks and examples"]
    end

    subgraph Foundation["Shared foundation"]
        CONFIG["src/config/ and llm.py"]
        CONTEXT["paths.py, run_context.py, artifacts.py"]
        PARSING["parsing.py"]
        PROMPTS["Prompt loader and Markdown prompts"]
        SCHEMAS["schemas"]
    end

    subgraph Planning["Planning"]
        PROFILER["Dataset profiler"]
        RPLAN["Responsibility planner"]
        TPLAN["Task planner fan-out"]
    end

    subgraph Execution["Execution and review"]
        LEAD["Task Lead Executor"]
        CODER["Coding Agent and warehouse tools"]
        REVIEWER["Task Lead Reviewer"]
    end

    subgraph Synthesis["Summarisation and synthesis"]
        SUMMARY["Task Summariser"]
        SYNTH["Responsibility Synthesizer"]
        SUMMARY --> SYNTH
    end

    CLI --> API
    DEMO --> API
    API --> Planning
    API --> Execution
    API --> Synthesis
    Planning --> Execution
    Execution --> Synthesis
    Foundation -.-> Planning
    Foundation -.-> Execution
    Foundation -.-> Synthesis
```

The diagram shows dependency direction, not the order in which every node is
called. The concrete order is in [Execution sequence](#4-execution-sequence).

## 3. Component architecture

### 3.1 Entry points and orchestrator

**Files:** `main.py`, `src/orchestration/pipeline.py`, `src/run_context.py`

`main.py` exposes four subcommands:

| Command | Planning | Execution | Review | Synthesis | Writes `run_summary.json` |
|---|---|---|---|---|---|
| `plan` | Yes | No | No | No | No |
| `execute` | No; loads `plan.json` and `task_plan.json` | Yes | Yes | No | No |
| `synthesize` | No; loads `plan.json` and `task_plan.json` | No | No | Yes | No |
| `run` | Yes | Yes | Yes | Yes | Yes |

All commands accept `--config`, `--run-id`, `--max-repair-attempts`, and
`--no-fail-fast`. `plan` and `run` require `--config`; `execute` and
`synthesize` accept it optionally and validate it when supplied, but they load
the persisted plan from the run directory and do not need the dataset. The CLI
passes the configuration path to `load_dataset_config()`, which converts the
JSON file into the existing `DatasetSpec`. Missing or invalid configuration
files produce a `Configuration error` message and exit code 2. The CLI does not
maintain a dataset registry, and the configuration file is the only dataset
selection mechanism.

`execute` exits `0` when no orchestration errors are collected; unresolved
review coverage is not treated as an orchestration error, so inspect the results
and review artifacts rather than relying on the exit code alone. `run` exits `0`
only when `RunResult.completed` is true.

The programmatic surface is in `src/orchestration/pipeline.py`:

- `run_planning_stage(spec, run_context, config=None)` loads the dataframe,
  invokes the planning graph, and persists `plan.json` and `task_plan.json`.
- `run_execution_stage(plan, task_plan, run_context, ...)` executes each
  responsibility sequentially without synthesis. A failure in one responsibility
  is captured and the remaining responsibilities still run.
- `run_execution_and_synthesis_stage(plan, task_plan, run_context, ...)` is used
  by `run_end_to_end`. It executes each responsibility, lets the review/repair
  cycle finish, and then immediately synthesizes that responsibility before
  moving to the next one. Execution and synthesis errors are collected
  separately, and synthesis is attempted even when a responsibility returns
  incomplete.
- `run_synthesis_stage(plan, task_plan, run_context, ...)` is the standalone
  synthesis stage used by the `synthesize` command. It synthesizes each
  responsibility from findings already on disk and writes
  `run_context.synthesis_dir/<responsibility_id>_Synthesis.md`. A synthesis
  failure is captured per responsibility and does not remove earlier reports.
- `run_end_to_end(spec, ...)` performs planning, then the interleaved execution
  and synthesis stage, and writes `run_summary.json`. If planning raises, it
  writes a minimal failed summary and re-raises the exception.

`run_end_to_end` returns a `RunResult` containing the run ID and directory, the
plan, task batches, dataset profile, responsibility results, synthesis paths
(both as a list and a responsibility-ID mapping), summary path, completion flag,
collected errors, and the separate execution and synthesis error lists.

**Completion is intentionally strict.** `RunResult.completed` is true only when:

- the plan has at least one responsibility;
- no execution or synthesis errors were collected;
- the number of responsibility results equals the number of planned
  responsibilities;
- every `ResponsibilityRunResult.completed` is true; and
- every responsibility produced a synthesis path.

Synthesis filenames are derived from the responsibility ID, so successful
synthesis calls produce distinct retained reports.

`ResponsibilityRunResult.completed` itself is based on review readiness, not on
the Coding Agent's status or the unused `_is_verified` helper. This distinction
is important when interpreting a successful run.

The `plan`, `execute`, and `synthesize` stage commands do not write
`run_summary.json`. A summary is written only by `run_end_to_end`; `execute` and
`synthesize` print their results and errors.

### 3.2 Dataset profiler

**File:** `src/profiling/profiler.py`

`profile_dataset(df, target_column=None)` returns a `DatasetProfile` with:

- row and column counts;
- per-column dtype, unique count, missing count, missing percentage, constant
  flag, and identifier flag;
- numerical statistics (mean, median, standard deviation, minimum, maximum);
- the top ten categories for categorical columns, including missing values in
  the value counts;
- datetime, boolean, numerical, categorical, and identifier column lists;
- target column and target type;
- duplicate row count.

The identifier heuristic marks a column when its non-null unique count equals
the dataframe length and it is not the target. The target-type heuristic is:

| Target dtype | Unique values | `target_type` |
|---|---|---|
| Numeric | 2 | `binary` |
| Numeric | 3–20 | `multiclass_or_discrete` |
| Numeric | More than 20 | `continuous` |
| Categorical | 2 | `binary` |
| Categorical | More than 2 | `multiclass` |
| Boolean | Any | `binary` |
| Datetime | Any | `datetime` |

`dataset_profiler_node` wraps this function for the LangGraph state.

### 3.3 Responsibility planner

**File:** `src/planning/responsibility_planner.py`

`plan_responsibilities(dataset_overview, column_descriptions,
analysis_objective, planner_system_prompt=None)` builds a ChatPromptTemplate,
calls the planning LLM, and parses the response into a `DataScientistPlan`. The
plan contains one `Objective` and an ordered list of `Responsibility` records
with `responsibility_id`, `name`, `description`, and `reason`.

The prompt receives the dataset overview, column descriptions, and the supplied
or inferred analysis objective. **It does not receive the computed
`DatasetProfile`**, even though the `Objective` schema descriptions say the
objective should be grounded in the profile. This is a current inconsistency,
not a hidden feature.

`planner_node` is the LangGraph wrapper that writes the `plan` state key.

### 3.4 Task planner

**File:** `src/planning/task_planner.py`

`dispatch_task_planners` reads the responsibility plan and returns one
LangGraph `Send("task_planner", ...)` per responsibility. Each send carries:

- dataset overview and column descriptions;
- the planned objective's description;
- the dataset profile;
- a mapping of all responsibility IDs to descriptions;
- the current responsibility.

`plan_tasks(...)` builds a prompt and parses a `TaskBatch` with task IDs,
questions, executable task descriptions, coverage statements, and profile
evidence. The prompt template is partially bound with `n=4` and `k=4`, so it
asks for roughly four candidate tasks per responsibility. The task plan is
accumulated with `operator.add` in `DataMindState.task_plan`.

The task-planner prompt describes a separate **TASK REVIEWER** and final
selector with a budget of `k` tasks. No such reviewer/selector stage exists in
the current code. Each generated `TaskBatch` is consumed directly by execution.

Because execution and synthesis map batches by `responsibility_id`, callers
should not rely on the task-plan list order.

### 3.5 Task Lead Executor

**File:** `src/execution/lead.py` (with `contracts.py`, `task_prompts.py`,
`results.py`, and `adapters.py` in the same package)

`run_responsibility(...)` executes one responsibility. It expects a task-plan
list whose first entry identifies the responsibility and contains its tasks; the
orchestrator passes a single batch per call. The executor:

1. Ensures the warehouse layout exists and validates the responsibility ID.
2. Builds a workspace snapshot containing source-file metadata, Python symbols,
   and data-file listings (without source bodies).
3. Asks the CTO/executor model for a responsibility-level implementation
   contract and validates it.
4. Registers the contract at `.agent/contracts/<rid>.json`.
5. For each task, asks the CTO to generate the exact Coding Agent prompt. If the
   response is malformed, it uses a deterministic fallback prompt.
6. Writes the prompt to
   `.agent/prompts/<run_id>/<rid>_<tid>.txt`. If the generated prompt omits a
   contract-declared evidence requirement, a deterministic section is appended
   before the prompt is saved.
7. Invokes the Coding Agent, normalizes the result, and runs the review cycle.
   Before each review, deterministic code validates the declared evidence
   artifacts against the run workspace and supplies the report to the reviewer.
8. Writes a review artifact containing the final review, full review history,
   repair count, prompt source, evidence-validation report, and review-failure
   metadata. It also writes
   `reviews/<rid>_<tid>_evidence_validation.json`.
9. Enriches the stored task result with review status, summary, artifact path,
   repair count, review error metadata, and the evidence-validation report.

**Contract fields.** The generated contract is a JSON object with:

| Field | Meaning |
|---|---|
| `responsibility_id` | Must match the responsibility |
| `objective` | Responsibility-level implementation objective |
| `code_structure` | Planned modules and their purposes |
| `shared_files` | Files intentionally reused across tasks |
| `task_ownership` | Functions and files owned by each task ID |
| `dependencies` | Task dependencies, keyed by task ID |
| `acceptance_criteria` | Per-task criteria |
| `global_acceptance_criteria` | Criteria evaluated across the responsibility |
| `common_rules` | Rules applicable to the responsibility |
| `data_outputs` | Declared processed datasets, when applicable |
| `evidence_artifacts` | Declared detailed evidence files, keyed by task ID |

Validation checks the responsibility ID, requires `task_ownership` to be an
object, fills missing task ownership with empty function/file lists, checks that
`code_structure` and `shared_files` have the expected shapes, and rejects
absolute paths or `..` traversal in contract paths. It does not verify that
every file in `code_structure` will actually be created. Evidence declarations
are validated separately: each declaration must have a unique artifact ID and
path, a supported format matching its extension, a description and purpose, and
a run-specific path under
`output/runs/<run_id>/evidence/<rid>_<tid>/`. A task may declare an empty list.

**Execution scope and stop behavior.** Tasks run sequentially. When a task's
review is not ready, `fail_fast=True` (the default) stops the remaining tasks in
that responsibility and sets `stopped_early=True`. It does not stop the remaining
responsibilities at the orchestrator level; `run_execution_stage` continues them
unless the responsibility itself raises. `--no-fail-fast` sets `fail_fast=False`
so later tasks in the same responsibility still run.

**Result normalization.** `src/execution/results.py` accepts a JSON object,
fills missing result fields, and forces status to `partial` when the response is
not JSON, identity fields are wrong, the status is invalid, or
findings/checks/evidence-artifacts have the wrong types. A missing
`evidence_artifacts` value is filled with an empty list for backward
compatibility. The executor stores a result only after the review cycle; the
review layer also unwraps a `final_output` JSON object from the Coding Agent's
runtime envelope.

**Evidence validation.** `src/execution/evidence.py` owns the deterministic
checks. It validates contract declarations and, for each submitted finding,
checks reference presence, metadata, path safety, run containment, file
existence, non-empty content, declared format, format-specific content validity,
required columns or fields for formats that support column validation, and
record-count consistency. It never checks whether the underlying analysis is
correct. The report is supplied to the reviewer and persisted next
to the review artifact.

`src/execution/adapters.py` provides the default callables: `cto_call` invokes
the executor LLM, and `coding_agent_call` invokes `run_agent` with a
25-tool-call budget.

### 3.6 Coding Agent

**Directory:** `src/coding_agent/` (`agent.py`, `tools.py`, `workspace.py`,
`display.py`, `__main__.py`)

The Coding Agent is a LangGraph loop with four nodes:

- `thought`: asks the model for a structured `ThoughtOutput`.
- `action`: records the selected tool and arguments.
- `observation`: executes the tool, appends bounded history, and tracks whether
  Python changes have been verified by a successful `run_code_file` call.
- `finalize`: emits a `max_iterations_reached` result when the budget is
  exhausted.

`ThoughtOutput` requires requirements, acceptance criteria, an approach, a
decision (`CALL_TOOL` or `FINISH`), a tool name, tool arguments, and a
`final_output` for finishing. A `FINISH` decision must include non-empty
`final_output` and must not include a tool or arguments.

The tool registry contains nine tools:

| Tool | Purpose |
|---|---|
| `get_file_info` | List immediate files and directories |
| `get_warehouse_details` | Inventory warehouse files with concise descriptions |
| `get_file_content` | Read a text or source file, optionally by line range |
| `write_file` | Create a text file; overwriting requires `overwrite=true` |
| `edit_file` | Replace one exact, unique text block |
| `delete_file` | Delete a single file; not directories or symlinks |
| `search_files` | Search text files for a literal string |
| `run_code_file` | Run a `.py` file with optional arguments and stdin |
| `install_python_package` | Install a package into the shared project-root `.venv` |

There is no `run_tests` tool. The system prompt explicitly tells the agent not
to create unit tests or invoke test frameworks; validation is through the
actual task entry point and its generated findings.

**Limits.** `run_agent` has a hard limit of 40 tool calls. The executor adapter
uses 25, while the standalone coding-agent CLI defaults to 8. The thought node
makes two structured-output attempts and then one plain-response fallback. The
history retains up to 12 records; the thought prompt includes the latest five
records before the current observation. Tool outputs are bounded (for example,
12,000 characters by default, and 120 seconds for process execution).

**Findings ownership.** The coding-agent system prompt, the deterministic
fallback task prompt, and the CTO-generated task prompt instruct the agent to
write `output/runs/<run_id>/findings/<rid>_<tid>.json`; the executor does not
write this file. It reviews the returned in-memory result and writes the review
artifact.

The task result uses two layers. The primary finding JSON stays compact and
carries key results, conclusions, exceptions, checks, limitations, and
`evidence_artifacts` references. Complete detailed evidence is written by the
Coding Agent under `output/runs/<run_id>/evidence/<rid>_<tid>/` when the
responsibility contract declares it. A task with small evidence declares an
empty artifact list and creates no evidence files. The Coding Agent must not
truncate a declared evidence file or fabricate records. Synthesis depends on the
Coding Agent having actually created the findings file, not merely on the run's
review status.

### 3.7 Task Lead Reviewer

**File:** `src/review/task_lead_reviewer.py`

`TaskLeadReviewer` is an LLM-backed, **tool-free** reviewer. Its inputs are the
task prompt, responsibility contract, normalized Coding Agent result, and a
deterministic identity/evidence pre-check report plus evidence-validation report
when available. It does not receive the source tree, evidence-file contents, or
a tool registry. Its system prompt tells it to check report completeness, not
factual correctness.

The reviewer may report what the Coding Agent says it generated and what the
deterministic report states. It must not open, read, list, stat, or parse
evidence files, run code, inspect implementation files, recalculate statistics,
or claim analytical correctness. It must not state that an evidence file exists
unless the deterministic report says so. `evidence_refs` identify locations in
the supplied JSON result (for example `evidence_artifacts[0].path`); they do not
prove that the referenced file exists or is correct.

The review schema has two top-level statuses:

| Status | Meaning |
|---|---|
| `coverage_complete` | Every applicable required criterion is reported as present |
| `needs_changes` | At least one required item is missing, incomplete, ambiguous, conflicting, or unassessed |

Per-item coverage statuses are `present`, `missing`, `incomplete`, `ambiguous`,
`conflict`, and `not_applicable`. The review also records expected deliverables,
criteria, missing items, deferred global requirements, repair instructions,
review errors, and two hard-coded false flags:
`independent_code_verification=False` and
`independent_numeric_verification=False`.

The reviewer enforces internal consistency. A review that reports any missing,
incomplete, ambiguous, or conflicting item is forced to `needs_changes`. A
`coverage_complete` review with missing items or repair instructions is also
forced to `needs_changes`. A review with no criteria cannot remain
`coverage_complete`. Deterministic identity mismatches and required
evidence-artifact failures also force `needs_changes` and add missing items and
repair instructions; this comes from application code, not from model
verification.

`run_task_lead_review_cycle` performs:

1. Review the current result.
2. If coverage is complete, stop.
3. If review generation/parsing failed, stop without asking the Coding Agent to
   repair a reviewer failure. The result is `needs_changes` with
   `review_generation_error=True`.
4. Otherwise, build a repair prompt and call the Coding Agent again.
5. Re-run the deterministic evidence validation, re-review, up to
   `max_repair_attempts` repairs.

A failed repair call is recorded as an orchestration error. The review artifact
contains the complete review history, not just the final verdict.

The reviewer's acceptance is a **coverage statement**, not proof of execution or
numeric correctness. A responsibility can be marked complete on the strength of
reported fields alone.

### 3.8 Task Summariser and Responsibility Synthesizer

**Files:** `src/synthesis/summarizer.py`, `src/synthesis/synthesizer.py`

#### Task Summariser

`summarize_task_finding(task_id, task_details, finding, llm=None)` summarises
one complete JSON finding as Markdown using the task's own context.
`summarize_task_findings(responsibility_id, task_details, task_findings,
summaries_dir, llm=None, force=False)` processes every loaded finding
independently and returns a mapping keyed by the original finding keys (for
example `R1_T1`).

The task's details are located from the serialized `TaskBatch` by exact
`task_id` match against the task portion of the finding key (`R1_T1` -> `T1`).
Only that task's context is supplied, not the whole batch. A malformed batch
(non-list `tasks`, non-object entries, or entries without a non-empty string
`task_id`) is rejected rather than converted into empty context; `None`, `{}`,
and an empty `tasks` list represent genuinely absent optional context. The
prompts are
`src/prompts/synthesis/task_summarizer_system_v1.md` and
`src/prompts/synthesis/task_summarizer_user_v1.md`, loaded through
`load_prompt()`. The system prompt defines evidence-preservation and
schema-independent compression rules; the user prompt supplies labelled task
context and the complete finding JSON.

Summaries are written atomically to
`run_context.summaries_dir/<finding_key>_summary.md`. A
`<finding_key>_summary.md.sha256` sidecar records two SHA-256 digests: one over
the complete finding JSON, matching task context, both prompt texts, and the
rendered user prompt; and one over the generated Markdown file. A summary is
reused only when both digests match. Modified, truncated, or corrupted summary
files regenerate, as do older sidecars without the content-digest field.
`force=True` regenerates unconditionally. Original finding JSON is read-only. A
failed or empty summary raises, is reported with the task ID, and prevents
responsibility synthesis for that responsibility. The current implementation
makes one LLM call per complete finding and does not chunk oversized findings.

The summariser receives the complete primary finding JSON, including any
`evidence_artifacts` metadata. It does not open or read evidence files, so
evidence contents do not enter the cache key. Because the finding JSON and both
prompts contribute to the inputs digest, a change to evidence references or
prompt rules invalidates the affected cached summary.

#### Responsibility Synthesizer

`synthesize_responsibility(...)` generates and saves a report for supplied
in-memory summaries. `synthesize_from_run(run_context,
current_responsibility, all_responsibilities, task_details, llm=None,
summarizer_llm=None, force_summaries=False)` loads findings from
`run_context.findings_dir` using the glob `<responsibility_id>_*.json`,
summarises each finding, validates that the summary keys exactly match the
loaded finding keys and are non-empty strings, then calls the synthesis LLM and
saves to `run_context.synthesis_dir/<responsibility_id>_Synthesis.md`. Zero
findings is valid and produces a report that explicitly withholds any inference
of execution or completion.

`save_report(report, output_dir, responsibility_id)` validates the
responsibility ID with `safe_identifier`, writes
`<responsibility_id>_Synthesis.md` atomically, and rejects empty reports. Each
responsibility therefore keeps its own report; later responsibilities do not
overwrite earlier ones.

The synthesis LLM receives a system prompt and one user prompt containing three
JSON sections — the current responsibility, all responsibilities, and task
details — plus the task findings as readable Markdown sections inserted under
their original finding IDs. Only findings matching the current responsibility
ID are loaded. The output is stripped of a single outer Markdown fence and must
be non-empty.

Task summaries may preserve references to detailed evidence artifacts. The
synthesizer receives those references only as text in the Markdown summaries; it
does not load the evidence files, and its prompts prohibit claiming that it
inspected them or inferring their contents. If detailed evidence is needed, the
report should recommend a targeted follow-up retrieval.

The synthesizer does **not** write `synthesis.json`. It does not consume review
artifacts, deferred global requirements, or prior synthesis reports through code;
those may appear only if a caller includes them in the supplied inputs. In a
`run`, synthesis happens immediately after each responsibility's execution and
review/repair cycle rather than after all responsibilities have executed. No
synthesis report is fed back into planning.

### 3.9 Shared foundation

| Module | Responsibility |
|---|---|
| `src/config/__init__.py` | Loads `.env` once, exposes immutable `Settings`, optional tracing helper |
| `src/config/dataset_loader.py` | Validates JSON dataset configurations and returns `DatasetSpec` |
| `src/llm.py` | DeepSeek client factories and structured-output wrapper |
| `src/paths.py` | Project/warehouse roots, safe identifiers, safe relative paths, run IDs |
| `src/run_context.py` | One run ID and all run-scoped directory paths |
| `src/artifacts.py` | Atomic text/JSON writes, JSON reads, findings loading |
| `src/parsing.py` | JSON extraction from messages/text, sentinel rendering, message text |
| `src/prompts/__init__.py` | Package-resource prompt loader with traversal checks |
| `src/schemas/` | Dataset, profiling, planning, execution, and review contracts |

`RunContext` creates the run, findings, summaries, reviews, synthesis, logs,
prompts, and contracts directories when `ensure=True`. A run ID has the form
`YYYYMMDDTHHMMSSZ_<8 hex characters>` unless supplied by the caller; supplied IDs
must satisfy `safe_identifier` (1–64 characters, first character alphanumeric,
then letters, digits, dots, underscores, or hyphens).

Prompt files are loaded through `importlib.resources`, so prompt loading is
independent of the current working directory. A missing prompt raises
`FileNotFoundError`; an empty prompt raises `ValueError`; absolute paths and
`..` are rejected.

### 3.10 Dataset configuration and loading

**Files:** `src/config/dataset_loader.py`, `src/orchestration/pipeline.py`,
`configs/*.json`

`configs/titanic.json` and `configs/spotify.json` are the packaged CLI inputs.
`load_dataset_config(config_path, project_root=None)` performs the configuration
transformation:

1. Verifies that the configuration file exists and is a file.
2. Reads UTF-8 text and parses JSON, reporting the line and column on failure.
3. Requires a JSON object and rejects unknown top-level fields.
4. Validates required fields and their types: `name`, `path`,
   `target_column` (string or `null`), `dataset_overview`, and
   `column_descriptions` are required; `analysis_objective` and `read_kwargs`
   are optional with defaults `null` and `{}`.
5. Validates every column description as an object with exactly `name` and
   `description` non-empty string fields.
6. Resolves `path` against `PROJECT_ROOT` when it is relative, or preserves and
   resolves an absolute path. Resolution does not depend on the terminal's
   current working directory.
7. Returns the existing `DatasetSpec`; no second dataset schema or registry is
   introduced.

The loader does not open the dataset itself. When `plan` or `run` reaches
`run_planning_stage`, `load_dataframe(spec)` checks that the dataset file exists
and selects a reader by lowercase extension:

| Extension | Reader | Required package |
|---|---|---|
| `.csv` | `pandas.read_csv` | pandas |
| `.xlsx` | `pandas.read_excel` | `openpyxl` |
| `.xls` | `pandas.read_excel` | `xlrd` |

`spec.read_kwargs` is passed unchanged to the selected reader, so it accepts
CSV options such as `encoding` and Excel options such as `sheet_name`; without
`sheet_name`, pandas reads the first sheet. An unsupported extension raises a
`ValueError` listing the supported formats, and a missing file raises
`FileNotFoundError`. A missing Excel engine raises an `ImportError` that names
the required package.

Immediately after loading and before invoking any planning agent,
`validate_dataset_spec(spec, df)` checks that the dataset has columns and rows,
that all column names are non-empty strings, that the target column exists when
`target_column` is not `null`, and that column descriptions have the expected
structure. Descriptions that name columns absent from the dataset produce
`UserWarning` messages and remain unchanged; they do not block planning. The
validator does not recompute profiling statistics; profiling remains the
responsibility of `src/profiling/profiler.py`.

## 4. Execution sequence

The following sequence describes a full `run` invocation. The stage commands
reuse the same components but skip earlier or later stages.

1. `main.py` loads a JSON dataset configuration and converts it into a
   `DatasetSpec`.
2. `run_end_to_end` creates a `RunContext` and ensures its directories.
3. `run_planning_stage` loads the CSV/XLSX/XLS file with pandas, validates the
   dataset, and invokes the planning graph.
4. The profiler stores a `DatasetProfile` in graph state.
5. The responsibility planner produces the objective and responsibility list.
6. LangGraph sends one task-planning job per responsibility; each returns a
   `TaskBatch`; the batches accumulate in `DataMindState.task_plan`.
7. The planning stage writes `plan.json` and `task_plan.json`.
8. The execution-and-synthesis stage maps batches by responsibility ID and
   processes the planned responsibilities in order, sharing the run ID.
9. For each responsibility, the executor generates and validates a contract,
   writes it under `.agent/contracts/`, and prepares each task prompt.
10. The Coding Agent executes the task inside `warehouse/` and is instructed to
    write its findings JSON under the run's `findings/` directory.
11. The reviewer checks the returned result's reported coverage. If changes are
    required and attempts remain, the Coding Agent receives a repair prompt and
    the result is re-reviewed.
12. The executor writes a review artifact for every attempted task and records
    the final normalized result with review metadata.
13. As soon as `run_responsibility` returns, the Task Summariser loads the
    current responsibility's findings from disk and writes one Markdown summary
    per finding under `summaries/`. The Responsibility Synthesizer then consumes
    those summaries and writes
    `synthesis/<responsibility_id>_Synthesis.md`. Synthesis is attempted even
    when the responsibility is incomplete. The next responsibility starts only
    after these steps.
14. After every responsibility has been processed, the orchestrator writes
    `run_summary.json` and computes `completed`.

```mermaid
sequenceDiagram
    autonumber
    participant CLI as CLI or Python caller
    participant Orch as Orchestrator
    participant Plan as Planning graph
    participant Exec as Task Lead Executor
    participant Code as Coding Agent
    participant Rev as Task Lead Reviewer
    participant Sum as Task Summariser
    participant Syn as Responsibility Synthesizer

    CLI->>Orch: run_end_to_end(spec)
    Orch->>Plan: run_planning(initial state)
    Plan-->>Orch: plan and task_plan
    Orch->>Orch: write plan.json and task_plan.json
    loop Each responsibility, in plan order
        Orch->>Exec: run_responsibility(batch)
        Exec->>Exec: generate, validate, and write contract
        Exec->>Exec: generate task prompt or fallback
        Exec->>Code: task prompt
        Code->>Code: inspect, edit, execute in warehouse
        Code-->>Exec: result envelope and findings file
        Exec->>Rev: review reported coverage
        Rev-->>Exec: coverage_complete or needs_changes
        opt needs_changes and attempts remain
            Exec->>Code: repair prompt
            Code-->>Exec: repaired result
            Exec->>Rev: re-review
        end
        Exec->>Exec: write review artifact and enrich result
        Exec-->>Orch: ResponsibilityRunResult
        Orch->>Sum: summarize each finding with its task context
        Sum-->>Orch: summaries/<rid>_<tid>_summary.md
        Orch->>Syn: synthesize_from_run(responsibility, summaries)
        Syn-->>Orch: synthesis/<rid>_Synthesis.md
    end
    Orch->>Orch: write run_summary.json and compute completed
    Orch-->>CLI: RunResult
```

Synthesis failures and execution failures are collected separately and do not
stop later responsibilities. A responsibility whose execution raises is not
synthesized because no reviewed artifacts exist for it.

### Error handling summary

| Failure point | Current behavior |
|---|---|
| Configuration file missing or invalid | CLI prints `Configuration error: ...` and exits 2 before creating a run |
| Dataset file missing, format unsupported, or unreadable | Planning raises; CLI exits 1; `run` writes a minimal failed summary and re-raises |
| Target column missing from the dataset | Planning raises before any agent call; CLI exits 1 |
| Column description names an absent column | `UserWarning`; planning continues with the description unchanged |
| Planning raises | Minimal failed `run_summary.json` is written; exception is re-raised; CLI exits 1 |
| A responsibility throws | Execution error is collected; that responsibility is not synthesized; later responsibilities continue to execute and synthesize |
| A task review is unresolved | Responsibility stops early when `fail_fast=True`; result is incomplete, but synthesis is still attempted after `run_responsibility` returns |
| Review generation/parsing fails | `needs_changes` with `review_generation_error`; no repair request is sent |
| Repair call raises | `orchestration_error` is recorded; review cycle stops |
| Summarisation for one finding raises | The summary error is emitted with the task ID and re-raised; responsibility synthesis is skipped for that responsibility, the synthesis error is collected, and later responsibilities still execute and synthesize |
| Synthesis for one responsibility raises | Synthesis error is collected per responsibility; previously written reports remain; later responsibilities still execute and synthesize |
| Missing run ID for `execute`/`synthesize` | CLI exits 2 |
| Missing or invalid stage inputs | CLI exits 2 |

## 5. State, schemas, and contracts

### 5.1 Planning state

`src/planning/state.py` defines:

- `DataMindState`: input dataframe, target column, dataset overview, column
  descriptions, analysis objective, `plan`, `dataset_profile`, and an
  `Annotated[list[TaskBatch], operator.add]` task plan.
- `TaskPlannerState`: the per-responsibility task-planner input.

The dataframe lives in graph state. No checkpointer or serializable state store
is configured, so the planning graph is not set up for resume or durable
checkpointing. The graph is compiled at import in `src/planning/graph.py`.

### 5.2 Schema families

| Schema | Definition | Runtime validation |
|---|---|---|
| `DatasetSpec` | Frozen dataclass in `src/schemas/dataset.py` | Dataclass construction only |
| `DatasetProfile` | `TypedDict` in `src/schemas/profiling.py` | No runtime validation |
| `Objective`, `Responsibility`, `DataScientistPlan`, `Task`, `TaskBatch` | Pydantic models in `src/schemas/planning.py` | Parsed by `PydanticOutputParser` |
| `ImplementationContract`, `TaskRecord`, `CodingAgentResult`, `EvidenceArtifactRequirement`, `EvidenceArtifactReference` | `TypedDict` shapes in `src/schemas/execution.py` | Documentation only; executor checks selected fields manually |
| `TaskReference`, `DeliverableReview`, `CriterionReview`, `TaskLeadReview` | Pydantic models in `src/schemas/review.py` | Parsed by `PydanticOutputParser` |

`DatasetSpec` fields are `path`, `target_column`, `dataset_overview`,
`column_descriptions`, `analysis_objective`, `name`, and `read_kwargs`. The
JSON loader constructs this dataclass after validating the configuration; it
does not introduce a second schema. The Spotify configuration uses
`read_kwargs={"encoding": "latin1"}`. The same `read_kwargs` mapping is passed
to `pandas.read_excel` for Excel inputs, so options such as `sheet_name` work
there too.

### 5.3 Status vocabulary

Coding Agent statuses:

| Status | Meaning |
|---|---|
| `completed` | The agent reports the task as complete |
| `partial` | The result is incomplete, malformed, or identity-inconsistent |
| `blocked` | The agent reports a blocking condition |
| `failed` | The agent reports failure |

The executor preserves these statuses in the normalized result, but it does not
use the coding status as a gate on the reviewer. The reviewer independently
decides coverage; a `coverage_complete` review can be produced even when the
coding status is not `completed`, because the review is about reported coverage
only.

Review statuses are only `coverage_complete` and `needs_changes`. Per-criterion
statuses are listed in [Task Lead Reviewer](#37-task-lead-reviewer).

## 6. Artifacts and persistence

### 6.1 Run layout

```text
warehouse/
├── .agent/
│   ├── contracts/
│   │   └── <rid>.json
│   └── prompts/
│       └── <run_id>/
│           └── <rid>_<tid>.txt
├── data/
│   ├── raw/                     # inputs, read-only by convention
│   └── processed/               # transformed datasets
├── src/
│   ├── common/
│   └── responsibilities/
└── output/
    └── runs/
        └── <run_id>/
            ├── plan.json
            ├── task_plan.json
            ├── findings/
            │   └── <rid>_<tid>.json
            ├── evidence/
            │   └── <rid>_<tid>/
            │       └── <artifact files>       # optional detailed evidence
            ├── summaries/
            │   ├── <rid>_<tid>_summary.md
            │   └── <rid>_<tid>_summary.md.sha256
            ├── reviews/
            │   ├── <rid>_<tid>_task_lead_review.json
            │   └── <rid>_<tid>_evidence_validation.json
            ├── synthesis/
            │   └── <rid>_Synthesis.md
            ├── logs/
            └── run_summary.json
```

`warehouse/` is gitignored. `ensure_warehouse_layout` creates the standard
directories but does not create raw datasets. A fresh clone must supply
`warehouse/data/raw/Titanic-Dataset.csv` and
`warehouse/data/raw/spotify-songs-2023.csv` to run the packaged configurations,
or provide its own CSV/XLSX/XLS dataset and JSON configuration.

### 6.2 Artifact producers and consumers

| Artifact | Producer | Consumer | Notes |
|---|---|---|---|
| `plan.json` | Orchestrator planning stage | `execute`, `synthesize`, humans | Persisted Pydantic plan |
| `task_plan.json` | Orchestrator planning stage | `execute`, `synthesize`, synthesis | List of task batches |
| Contract | Task Lead Executor after CTO response | Task prompts, Coding Agent, reviewer | Stored per responsibility ID, not per run |
| Task prompt | Executor | Coding Agent, reviewer, humans | Run-scoped and written before the coding call |
| Findings | Coding Agent, per prompt instructions | Task Summariser, humans | Compact primary finding JSON; the executor does not write this file |
| Evidence artifacts | Coding Agent, per contract requirements | Humans; targeted follow-up (not automatic) | Optional detailed evidence in supported formats under `evidence/<rid>_<tid>/` |
| Evidence validation | Task Lead Executor | Task Lead Reviewer, review artifact, humans | Deterministic path/format/columns/record-count checks; not analytical verification |
| `summaries/<rid>_<tid>_summary.md` | Task Summariser | Responsibility Synthesizer, humans | Reused while both input and content SHA-256 digests match |
| Review | Executor | Humans, run summary | Includes final review, history, repair count, evidence validation, and flags |
| `synthesis/<rid>_Synthesis.md` | Synthesizer | Humans; no automatic consumer | One retained report per responsibility |
| `run_summary.json` | `run_end_to_end` | Humans, tooling | Includes status, errors, profile, plan, task plan, compact results, synthesis paths and mapping |

`run_summary.json` contains the dataset name/path/target, objective,
responsibilities, task plan, dataset profile, compact responsibility result
summaries, synthesis paths (a list and a responsibility-ID mapping), `completed`,
`errors`, `execution_errors`, and `synthesis_errors`. It does not embed the
full task result objects or the full synthesis text.

### 6.3 Persistence caveats

- Contracts live at `.agent/contracts/<rid>.json`; a later run of the same
  responsibility overwrites that path. Contracts are not run-scoped.
- Prompts are run-scoped under `.agent/prompts/<run_id>/`.
- Findings, evidence artifacts, validation reports, and reviews are run-scoped.
- Evidence paths are validated against the current run's
  `evidence/<rid>_<tid>/` directory. Paths from another run, absolute paths,
  parent traversal, and symlink escapes are rejected.
- Historical findings without `evidence_artifacts` are read as having none.
  They are not migrated or rewritten, and summarisation continues to work.
- Evidence-file contents are not loaded by the summariser or synthesizer; only
  the metadata included in the finding and the Markdown summaries cross those
  boundaries.
- Synthesis reports are run-scoped and named
  `<rid>_Synthesis.md`, one per responsibility; a later responsibility does not
  overwrite an earlier report.
- `synthesis.json` is not written by the current code. Existing files with that
  name are legacy/unspecified and should not be treated as current output.
- The synthesis stage does not require review artifacts. It loads findings
  files, so a missing or malformed findings file can leave the report with less
  evidence even when a review exists.
- `load_task_findings` reads `<rid>_*.json` in sorted filename order and uses the
  file stem as the key (for example, `R1_T1`).

## 7. Configuration and integrations

### 7.1 Environment

`src/config/__init__.py` calls `load_dotenv(PROJECT_ROOT / ".env")` once and
caches the resulting `Settings` with `lru_cache`. Changing `.env` requires a
process restart to guarantee a fresh read. Dataset selection is separate: JSON
files under `configs/` (or any path passed to `--config`) are validated by
`src/config/dataset_loader.py`; see
[Dataset configuration and loading](#310-dataset-configuration-and-loading).

| Variable | Required | Default | Use |
|---|---|---|---|
| `DEEPSEEK_API_KEY` | Yes for real calls | None | Authenticates `ChatDeepSeek`; missing key raises `RuntimeError` |
| `DEEPSEEK_MODEL` | No | `deepseek-v4-flash` | Model name for all LLM profiles |
| `LANGSMITH_TRACING` | No | None | Passed through for LangSmith tracing |
| `LANGSMITH_API_KEY` | No | None | LangSmith authentication |
| `LANGSMITH_PROJECT` | No | None | Default project; the coding agent sets `Coding_Agent` at import |
| `LANGSMITH_ENDPOINT` | No | None | Custom LangSmith endpoint |

`Settings` also records `warehouse_root` as `PROJECT_ROOT / "warehouse"`.

### 7.2 LLM profiles

`src/llm.py` creates DeepSeek clients:

| Factory | Profile | Used by |
|---|---|---|
| `get_coding_llm` | Temperature 0, thinking disabled, `max_retries=2` | Coding Agent, structured output |
| `get_executor_llm` | Same as coding | Contract generation, task-prompt generation, reviewer |
| `get_planning_llm` | DeepSeek defaults | Responsibility and task planners |
| `get_synthesis_llm` | DeepSeek defaults | Synthesizer |
| `get_structured_llm` | Coding profile plus JSON mode | `ThoughtOutput` parsing |

There is a single provider implementation: `langchain-deepseek`. Adding a
different provider requires code changes in `src/llm.py`; it is not a runtime
plugin choice.

### 7.3 External services

The only external service required for real work is the DeepSeek API. LangSmith
is optional. There is no database connection, object store, message broker, or
web API server. All other state is local filesystem data.

## 8. Security, trust, and verification boundaries

### 8.1 Coding-agent workspace confinement

The Coding Agent's tools resolve paths against the fixed warehouse root. The
workspace layer enforces:

- the warehouse root is a real directory, not a symlink;
- absolute paths are rejected;
- `..` components are rejected;
- resolved paths must stay inside `warehouse/`;
- symlinks that resolve outside the root are rejected;
- protected names such as `.env`, `.ssh`, `.aws`, `.netrc`, `credentials`,
  `secrets`, and SSH key names are denied;
- protected suffixes such as `.pem`, `.key`, `.p12`, and `.pfx` are denied;
- credential-like JSON/YAML/TOML/INI/text filenames are denied;
- `.git` path components are denied;
- writes are atomic;
- `write_file` refuses to overwrite unless explicitly allowed.

`get_file_info`, `get_file_content`, `write_file`, `edit_file`, `delete_file`,
`search_files`, `run_code_file`, and `install_python_package` all go through the
workspace path checks or the tool registry. `run_code_file` executes a `.py`
file with the warehouse as the working directory and `PYTHONPATH`, using the
project-root `.venv` interpreter. There is no fallback to the system
interpreter; if the project virtual environment is missing, the tool returns a
`missing_venv` error explaining how to create it.

### 8.2 Process execution is not a sandbox

`run_code_file` is documented in code and prompts as **not a security sandbox**.
It runs with the current user's permissions. Child processes receive a limited
environment allowlist (`PATH`, `HOME`, `LANG`, `LC_ALL`, `TMPDIR`, `SYSTEMROOT`,
`WINDIR`) plus `PYTHONPATH=warehouse`; API keys are not passed through the
allowlist. This reduces accidental credential exposure; it does not prevent
malicious code from reading other files available to the OS user or making
network calls.

### 8.3 Package installation

`ALLOW_PACKAGE_INSTALLS` is currently `True`. `install_python_package` runs pip
with the same shared project-root `.venv` interpreter used by `run_code_file`.
DataMind and its Coding Agent share that one environment; no separate virtual
environment exists or should be created inside `warehouse/`. The registry
description still says installation is disabled by default; it is stale
relative to the constant. Treat package installation as an enabled trust
boundary in the current code.

### 8.4 Read-only raw data is a convention

Prompt and contract rules say `data/raw/` is read-only and transformed data
belongs in `data/processed/`. The filesystem tools do not have a special
read-only enforcement for `data/raw/`; an authorized Coding Agent could write
there. The restriction is instructional, not a hard permission boundary.

### 8.5 Verification boundary

The reviewer checks whether the supplied result **reports** the required fields.
It does not inspect source files, execute code, read output artifacts, recompute
numbers, or validate statistical claims. The explicit false flags
`independent_code_verification` and `independent_numeric_verification` exist to
make this boundary visible in artifacts.

Evidence artifacts add a separate deterministic boundary, not independent
reviewer verification. `src/execution/evidence.py` checks that declared files
exist inside the current run, are non-empty, match the declared format, pass
format-specific structural content checks, contain required columns or fields
where applicable, and report a consistent record count. This is structural
validation only. The review artifact records
`independent_evidence_verification=False` to make clear that the reviewer did
not verify evidence contents.

The executor defines `_is_verified` in `src/execution/results.py` (completed
status, non-empty findings, exit code 0, non-empty checks all passing), but the
current pipeline does not call it. It also does not use the helper to gate
responsibility completion. Completion is review-coverage-driven.

## 9. Current limitations and design decisions

### 9.1 Planning gaps

- **No task reviewer/selector.** The task-planner prompt refers to a separate
  TASK REVIEWER and selector; only the task planner exists.
- **No profile input to responsibility planning.** The responsibility planner
  does not receive `dataset_profile`, despite schema text saying the objective
  should be grounded in it.
- **In-memory dataframe state.** `DataMindState` includes a pandas DataFrame; no
  durable checkpointing is configured.

### 9.2 Execution and artifact gaps

- **Coverage is not verification.** The reviewer does not verify code or
  numbers, and the executor's `_is_verified` helper is unused by the pipeline.
  Evidence validation is structural and does not verify analytical correctness.
- **Findings are written by the Coding Agent.** The executor does not persist
  findings from the reviewed result, so synthesis depends on the agent's own
  file write. Evidence files are likewise produced by the Coding Agent; the
  executor only validates declared artifacts.
- **Evidence is not retrieved automatically.** The summariser and synthesizer
  never load evidence-file contents. A future targeted investigation must
  request and load only the relevant artifact.
- **Contracts are shared per responsibility.** `.agent/contracts/<rid>.json` is
  overwritten by a later run of the same responsibility.
- **Deferred global requirements are recorded but not automatically checked.**
  The executor collects them; the orchestrator does not pass them to synthesis
  or a later validation stage.
- **Synthesis has no structured companion.** `synthesis.json` is not produced.
- **Synthesis runs per responsibility.** Each report covers only the current
  responsibility's findings and is written before the next responsibility
  starts. There is no cross-responsibility synthesis stage. Deferred global
  requirements are not passed to synthesis, so an individual report cannot
  verify them globally.
- **Synthesis is not fed back into planning.** All planning happens before
  execution, and the current orchestration does not supply a synthesis report to
  a subsequent planning run.
- **Stage commands do not update summaries.** `execute` and `synthesize` do not
  rewrite `run_summary.json`.
- **Synthesis reads only matching findings files.** Missing files are silently
  absent from the input map; the synthesizer has no completeness check.

### 9.3 Interface and operational gaps

- **Dataset format coverage.** Input loading supports CSV, XLSX, and XLS only.
  Another format requires extending `load_dataframe()` and declaring the
  corresponding pandas engine dependency.
- **Dataset checks are staged.** The configuration loader validates structure
  and resolves paths; dataset existence, readability, format, target presence,
  and column names are checked only when `plan` or `run` loads the data.
  `execute` and `synthesize` do not load it.
- **No registry or onboarding.** Dataset selection is one JSON file per
  invocation. There is no registry, discovery mechanism, or interactive
  onboarding; this is deliberate and keeps `DatasetSpec` as the only schema.
- **Legacy Python examples.** `examples/titanic.py` and `examples/spotify.py`
  remain for the notebooks and programmatic callers. `configs/*.json` is the
  standard CLI interface and the examples can be removed after the notebooks
  migrate.
- **No CI, lint, or formatter configuration.** The repository has tests but no
  workflow or tool configuration for static checks.
- **No provider abstraction.** DeepSeek is the only configured provider.
- **Prompt changes are content-sensitive.** Prompt files are loaded at import
  and guarded by hash/length tests; changing a prompt may require updating test
  baselines.
- **Runtime data is untracked.** A fresh clone does not include raw datasets,
  generated responsibility code, contracts, findings, reviews, or seeded runs.
- **Seeded notebook.** The synthesis notebook uses a specific seeded run ID and
  will produce an empty findings input if that run is absent.
- **Stale package-install description.** Code enables installs while the
  docstring/description says disabled by default.
- **Unsandboxed execution.** `run_code_file` uses local OS permissions.
- **No independent verification stage.** This is a deliberate current boundary,
  not an accidentally omitted test.

## 10. Proposed architecture and future improvements

The modular directory structure proposed in the historical audit largely
exists. The items below are **not implemented** unless explicitly marked
otherwise. They are candidates for future work, not current behavior.

| Proposal | Problem it addresses | Intended improvement | Status |
|---|---|---|---|
| Task reviewer/selector stage | Prompt expects a reviewer/selector that does not exist | Add a planning-stage review and selection step, or revise prompt to match direct batch consumption | Not implemented |
| Pass profile to responsibility planner | Objective may not be grounded in computed profile | Add `dataset_profile` to the planner prompt/input and tests | Not implemented |
| Structured synthesis artifact | `synthesis/<rid>_Synthesis.md` is the only output | Define and validate a `synthesis.json` schema with a Markdown companion | Not implemented |
| Synthesis handoff | Reports are not consumed by later planning | Feed prior synthesis into downstream task planning with explicit scope rules | Not implemented |
| Independent verification | Reviewer only checks reported coverage | Add optional code execution / numeric checks with a separate trust boundary | Not implemented |
| Canonical verification gate | `_is_verified` exists but is unused | Wire a documented verification policy into completion, if desired | Not implemented |
| Prompt consolidation | Overlapping rules across prompts | Extract shared prompt fragments while preserving content/hash tests | Not implemented |
| Serializable planning state | DataFrame in graph state prevents durable resume | Introduce checkpoint-safe state and explicit dataframe handling | Not implemented |
| Sandboxed execution | `run_code_file` is not sandboxed | Use a container or OS-level sandbox for generated code | Not implemented |
| Package-install policy alignment | Code enables installs; docs say disabled | Make the constant, tool description, and operational policy agree | Not implemented |
| Artifact retention | Contracts overwrite per responsibility | Run-scope contracts or add explicit retention/versioning | Not implemented |
| Additional input formats | Only CSV, XLSX, and XLS are supported | Extend reader dispatch and declare the pandas engine dependency, with tests | Not implemented |
| Provider abstraction | Only DeepSeek is supported | Introduce a provider interface if multi-provider support is needed | Not implemented |
| CI and static checks | No automated workflow or lint config | Add CI for tests and prompt-hash checks, plus documented linting | Not implemented |

These changes should be evaluated against the repository's current verification
limits. For example, adding independent verification changes the trust model and
should not be described as a cosmetic reviewer improvement.

## 11. Related documentation

- [README](../README.md) — project overview, setup, and usage.
- [Developer guide](developer-guide.md) — local workflow, code navigation,
  testing, and troubleshooting.
- [Historical architecture audit](../.architecture_audit/architecture_proposal.md)
  — pre-migration audit. Historical context only; not current implementation.
- [MIT License](../LICENSE)
