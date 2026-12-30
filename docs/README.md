# DataMind

**An autonomous, evidence-oriented AI data-science system.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](pyproject.toml)

DataMind takes a CSV or Excel dataset described by a JSON configuration and a
high-level analytical objective, decomposes the work into responsibilities and
tasks, executes each task through a controlled coding agent, reviews the
reported coverage, and synthesizes the resulting findings. It is built for
people who want agentic analysis to remain inspectable: every important step
produces a plan, contract, prompt, finding, review, or report on the local
filesystem.

## The problem DataMind addresses

LLM-based analysis can produce useful code and prose quickly, but the process
is often opaque: there is no explicit decomposition, no stable handoff between
agents, and no clear record of what was requested, executed, and reviewed.
DataMind adds that structure around the work:

- **Planning before execution.** A responsibility plan and task plan are created
  and persisted before any analysis code runs.
- **Explicit implementation contracts.** The Task Lead Executor obtains and
  validates a contract specifying where code belongs, which functions each task
  owns, what dependencies exist, and how results will be verified.
- **A bounded coding workspace.** The Coding Agent's file tools are confined to
  `warehouse/`; executed Python is not sandboxed.
- **Recorded evidence.** Findings, implementation metadata, review results, and
  synthesis output are written under a shared run directory.
- **A deliberately limited reviewer.** The Task Lead Reviewer checks whether the
  coding result reports the required information; it does not independently
  verify code or numbers.

| Example | Description | Input configuration | HTML report |
|---|---|---|---|
| **Uber Ride Analytics 2024** | Analysis of demand, cancellations, operational efficiency, customer experience, booking value, data quality, and predictive opportunities. | [`uber_rides.json`](examples/uber_rides/uber_rides.json) | [View report](https://jayeshps134.github.io/Warehouse/uber_rides_report.html) |

**Intended users:** data scientists and analysts exploring agentic workflows,
ML engineers evaluating multi-agent analysis systems, and developers extending
the orchestration, coding-agent, or review layers.

## Core capabilities

- Dataset-agnostic input through JSON configuration files, with CSV, XLSX, and
  XLS loading.
- Dataset profiling with column roles, missingness, cardinality, target-type
  heuristics, and duplicate counts.
- Objective and responsibility planning from a dataset overview, column
  descriptions, and an optional user objective.
- Per-responsibility task planning with a parallel LangGraph fan-out.
- Responsibility-level implementation contracts and coding-agent prompts.
- A tool-using coding agent with workspace-confined file tools, process
  execution, search, and package installation into the shared project-root
  `.venv` virtual environment.
- Coverage review with targeted repair prompts and a bounded repair cycle.
- Per-responsibility synthesis from persisted findings. Each responsibility
  writes its own `<responsibility_id>_Synthesis.md`, so reports are retained.
- A single-run artifact layout and a `run_summary.json` manifest.
- A CLI with stage commands (`plan`, `execute`, `synthesize`, `run`) and
  thin notebooks for exploration.

## End-to-end workflow

1. **Input.** A JSON dataset configuration is validated and converted into a
   `DatasetSpec`. It supplies the CSV/Excel path, target column, dataset
   overview, column descriptions, objective, and reader options.
2. **Plan.** The profiler builds a `DatasetProfile`; the responsibility planner
   produces a `DataScientistPlan`; task planners produce one `TaskBatch` per
   responsibility.
3. **Execute and review.** Responsibilities run sequentially. For each one, the
   Task Lead Executor creates an implementation contract, generates a task
   prompt, invokes the Coding Agent, and coordinates the coverage-review/repair
   cycle.
4. **Summarize findings.** Immediately after a responsibility's review/repair
   cycle finishes, the Task Summariser reads each task finding from disk and
   writes one evidence-preserving Markdown summary per finding under
   `summaries/<responsibility_id>_<task_id>_summary.md`. Each finding is
   summarised independently with its own task context; original JSON findings
   are never modified.
5. **Synthesize.** The Responsibility Synthesizer receives the Markdown
   summaries and writes
   `synthesis/<responsibility_id>_Synthesis.md`. The next responsibility starts
   only after this synthesis step.
6. **Summarize the run.** The orchestrator writes `run_summary.json` with
   completion status, per-responsibility execution results and synthesis paths,
   and execution/synthesis errors.

```mermaid
flowchart TD
    A["JSON config → DatasetSpec + objective"] --> B["Profiler"]
    B --> C["Responsibility planner"]
    C --> D["Task planner per responsibility"]
    D --> E{"More responsibilities?"}
    E -- "yes" --> F["Task Lead Executor"]
    F --> G["Contract + task prompt"]
    G --> H["Coding Agent in warehouse/"]
    H --> I["Coding result JSON"]
    I --> J["Task Lead Reviewer"]
    J -- "needs_changes" --> K["Repair prompt"]
    K --> H
    J -- "coverage_complete" --> L["Findings + review artifacts"]
    L --> S["Task Summariser: one .md per finding"]
    S --> M["Responsibility Synthesizer"]
    M --> N["synthesis/<rid>_Synthesis.md"]
    N --> E
    E -- "no" --> O["run_summary.json"]
```

## Components at a glance

| Component | Implementation | Responsibility | Primary output |
|---|---|---|---|
| Orchestrator | `src/orchestration/pipeline.py` | Runs planning, execution, and synthesis under one run context | `RunResult`, `run_summary.json` |
| Dataset configuration loader | `src/config/dataset_loader.py` | Validates JSON configurations, resolves dataset paths, and builds `DatasetSpec` | `DatasetSpec` |
| Dataset profiler | `src/profiling/profiler.py` | Profiles dtypes, missingness, cardinality, identifiers, target type, duplicates | `DatasetProfile` |
| Responsibility planner | `src/planning/responsibility_planner.py` | Produces one objective and a set of responsibilities | `DataScientistPlan` |
| Task planner | `src/planning/task_planner.py` | Produces candidate tasks for each responsibility | `TaskBatch` |
| Task Lead Executor | `src/execution/lead.py` | Contracts, task prompts, coding execution, review coordination | `ResponsibilityRunResult` |
| Coding Agent | `src/coding_agent/` | Works inside `warehouse/` with file and process tools | Code, execution evidence, result JSON |
| Task Lead Reviewer | `src/review/task_lead_reviewer.py` | Reviews reported requirements coverage only | `TaskLeadReview` |
| Task Summariser | `src/synthesis/summarizer.py` | Converts each task's complete JSON finding into an evidence-preserving Markdown summary | `summaries/<rid>_<tid>_summary.md` |
| Responsibility Synthesizer | `src/synthesis/synthesizer.py` | Consolidates one responsibility's Markdown task summaries into a responsibility-specific report | `<responsibility_id>_Synthesis.md` |

> **Review boundary:** `coverage_complete` means the required information was
> reported. It does **not** mean the code was verified, the numbers are correct,
> or the analysis is scientifically valid. The reviewer has no tools and does
> not inspect the workspace.

## Repository map

```text
DataMind/
├── main.py                     # CLI: plan, execute, synthesize, run
├── pyproject.toml              # Python 3.12+, dependencies, package metadata
├── README.md
├── docs/
│   ├── architecture.md         # implemented architecture reference
│   └── developer-guide.md      # setup, workflow, troubleshooting
├── configs/
│   ├── titanic.json            # packaged dataset configuration
│   └── spotify.json            # packaged dataset configuration
├── examples/
│   ├── titanic.py              # legacy DatasetSpec inputs (used by notebooks)
│   ├── spotify.py              # legacy DatasetSpec inputs (used by notebooks)
│   ├── run_responsibility.py   # stage-level execution demo
│   └── fixtures/               # example task-plan fixture
├── notebooks/                  # thin demos calling the package
├── src/
│   ├── config/                 # .env settings and JSON dataset loader
│   ├── paths.py                # project/warehouse roots and path safety
│   ├── run_context.py          # run ID and run-scoped directories
│   ├── artifacts.py            # atomic writes and findings loading
│   ├── parsing.py              # JSON/message parsing and template rendering
│   ├── llm.py                  # DeepSeek client factories
│   ├── schemas/                # Pydantic and TypedDict contracts
│   ├── profiling/              # dataset profiling
│   ├── planning/               # planners, graph, state
│   ├── coding_agent/           # agent loop, tools, workspace, display
│   ├── execution/              # contracts, task prompts, results, adapters
│   ├── review/                 # coverage reviewer
│   ├── synthesis/              # task summariser and responsibility synthesizer
│   ├── orchestration/          # end-to-end pipeline
│   └── prompts/                # Markdown prompts by stage
├── tests/                      # offline characterization and regression tests
├── data/metadata/              # tracked dataset documentation
└── warehouse/                  # runtime workspace, gitignored
    ├── .agent/contracts/
    ├── .agent/prompts/
    ├── data/raw/               # read-only inputs by convention
    ├── data/processed/
    ├── src/                    # generated responsibility code
    └── output/runs/<run_id>/
        ├── plan.json
        ├── task_plan.json
        ├── findings/
        ├── summaries/
        │   └── <responsibility_id>_<task_id>_summary.md
        ├── reviews/
        ├── synthesis/
        │   └── <responsibility_id>_Synthesis.md
        └── run_summary.json
```

`warehouse/` is intentionally gitignored. It holds raw data, generated code,
contracts, prompts, findings, reviews, synthesis output, and run summaries.
`data/metadata/` contains tracked dataset documentation; runnable dataset
inputs live in `warehouse/data/raw/` and must be supplied locally.

## Technology stack

| Layer | Technology |
|---|---|
| Language | Python 3.12+ (`pyproject.toml`; this workspace uses 3.12.12) |
| Agent graphs | LangGraph |
| LLM integration | LangChain Core and `langchain-deepseek` |
| LLM provider | DeepSeek; default model `deepseek-v4-flash`, configurable with `DEEPSEEK_MODEL` |
| Data handling | pandas; `openpyxl` for XLSX and `xlrd` for XLS |
| Schemas | Pydantic v2 and `TypedDict` |
| Terminal output | Rich |
| Environment loading | python-dotenv |
| Observability | LangSmith via environment variables (optional) |
| Persistence | Local filesystem: JSON, Markdown, Python source |
| Tests | Python standard-library `unittest`; `pytest` is an optional dev dependency |

There is no database, message queue, web server, or frontend in the current
implementation.

## Getting started

### Prerequisites

- Python 3.12 or newer.
- A DeepSeek API key for any real planning, coding, review, or synthesis call.
- The raw CSV or Excel files you intend to analyze. The repository does not
  track `warehouse/data/raw/`.
- Optional: a LangSmith account and API key for tracing.

### Install

From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

### Configure

```bash
cp .env
```

Edit `.env` and set at least `DEEPSEEK_API_KEY`. Never commit `.env`; it is
ignored by Git. See [Configuration](#configuration) for the supported variables.

### Provide datasets

The packaged configurations expect these local files:

```text
warehouse/data/raw/Titanic-Dataset.csv
warehouse/data/raw/spotify-songs-2023.csv
```

The current workspace already contains them locally, but they are not tracked.
A fresh clone must supply its own copies before running the examples.

For any other dataset, place a CSV, XLSX, or XLS file where the Coding Agent can
read it (normally under `warehouse/data/raw/`) and describe it in a JSON
configuration. Relative dataset paths are resolved against the project root,
not the terminal's current directory. See
[Dataset configuration](#dataset-configuration).

### Run the workflow

```bash
python main.py --help
python main.py run --config configs/titanic.json
python main.py run --config configs/spotify.json
```

`run` performs planning, then per-responsibility execution, review, and
synthesis, and finally summary writing. It requires valid DeepSeek credentials
and the dataset file referenced by the configuration. A full real-LLM run was
not executed as part of this documentation update. CLI help and the offline test
suite were exercised; all 246 offline tests pass.

Stage commands are useful when you want to inspect or retry one part:

```bash
python main.py plan       --config configs/titanic.json
python main.py execute    --run-id <run_id>
python main.py synthesize --run-id <run_id>
```

`plan` and `run` require `--config`. `execute` and `synthesize` load
`plan.json` and `task_plan.json` from the run directory, so `plan` must have
completed first; they do not need a dataset configuration, although they accept
and validate `--config` for consistency. See the
[developer guide](docs/developer-guide.md#running-datamind) for expected
outputs and limitations.

### Other entry points

```bash
# Standalone coding agent
python -m src.coding_agent --help

# Stage-level responsibility execution demo (real LLM/coding calls)
python examples/run_responsibility.py
```

The notebooks are thin demos:

- `01 - Data Profiling-v1.ipynb` profiles the warehouse datasets.
- `02 - Responsibility Planner-v1.ipynb` calls the responsibility planner.
- `03 - Task Planner-v1.ipynb` runs the planning graph on Titanic and Spotify.
- `05 - Responsibility Synthesizer.ipynb` loads findings from a seeded run and
  writes a synthesis report.

## Configuration

Environment configuration is loaded from the project-root `.env` by
`src/config/__init__.py`.

| Variable | Required | Purpose |
|---|---|---|
| `DEEPSEEK_API_KEY` | Yes for real runs | Authenticates the DeepSeek client |
| `DEEPSEEK_MODEL` | No | Model name; defaults to `deepseek-v4-flash` |
| `LANGSMITH_TRACING` | No | Enables LangSmith tracing according to the SDK |
| `LANGSMITH_API_KEY` | No | LangSmith authentication |
| `LANGSMITH_PROJECT` | No | Default tracing project name |
| `LANGSMITH_ENDPOINT` | No | Custom LangSmith endpoint, when needed |

The coding-agent profile uses temperature `0`, disables thinking mode, and sets
`max_retries=2`; planning and synthesis use the DeepSeek defaults. The coding
agent also sets the LangSmith project name to `Coding_Agent` when imported.

### Dataset configuration

Dataset input is described by one JSON file per dataset. The loader in
`src/config/dataset_loader.py` validates the file and converts it into the
existing `DatasetSpec` dataclass, which the planning and execution pipeline
already consumes. There is no separate dataset registry and no second dataset
schema: the path passed to `--config` is the source of truth.

| Field | Required | Type | Meaning |
|---|---|---|---|
| `name` | Yes | Non-empty string | Display name used in planning and run summaries |
| `path` | Yes | Non-empty string | Dataset path; relative paths resolve against the project root, absolute paths are preserved |
| `target_column` | Yes (the key must exist) | String or `null` | Target column; `null` supports exploratory and unsupervised analysis |
| `dataset_overview` | Yes | Non-empty string | Natural-language description given to the planners |
| `column_descriptions` | Yes | List of `{"name", "description"}` objects | May be empty; descriptions naming absent columns warn but do not block planning |
| `analysis_objective` | No | String or `null` | Optional analysis objective; defaults to `null` |
| `read_kwargs` | No | JSON object | Reader options; defaults to `{}` |

Unknown fields, missing required fields, wrong types, and malformed column
description entries are rejected with an error naming the file and field.

#### Supported formats

| Extension | pandas reader | Package |
|---|---|---|
| `.csv` | `pandas.read_csv` | pandas |
| `.xlsx` | `pandas.read_excel` | `openpyxl` |
| `.xls` | `pandas.read_excel` | `xlrd` |

`read_kwargs` is passed to whichever reader the extension selects. For CSV it
accepts options such as `encoding`, `sep`, and `dtype`; for Excel it accepts
options such as `sheet_name`, `usecols`, and `dtype`. Without `sheet_name`,
pandas reads the first sheet. The extension check is case-insensitive.

#### Example commands

```bash
python main.py run --config configs/titanic.json
python main.py run --config configs/spotify.json
python main.py plan --config configs/titanic.json
python main.py run --config configs/my_dataset.json
```

`configs/spotify.json` uses `"target_column": null` and
`"read_kwargs": {"encoding": "latin1"}`. `configs/titanic.json` uses pandas'
default CSV settings with `"target_column": "Survived"`.

#### CSV example

```json
{
  "name": "Sales",
  "path": "warehouse/data/raw/sales.csv",
  "target_column": "Revenue",
  "dataset_overview": "Sales transaction dataset.",
  "analysis_objective": "Analyze sales trends and revenue drivers.",
  "column_descriptions": [
    {"name": "Revenue", "description": "Revenue booked for the transaction."}
  ],
  "read_kwargs": {"sep": ";"}
}
```

#### Excel example

```json
{
  "name": "Sales",
  "path": "warehouse/data/raw/sales.xlsx",
  "target_column": "Revenue",
  "dataset_overview": "Sales transaction dataset.",
  "analysis_objective": "Analyze sales trends and revenue drivers.",
  "column_descriptions": [],
  "read_kwargs": {"sheet_name": "Sheet1"}
}
```

For a target-free dataset, set `"target_column": null`. Descriptions may also be
an empty list when column metadata is unavailable.

## Outputs and artifacts

| Artifact | Location |
|---|---|
| Plan | `warehouse/output/runs/<run_id>/plan.json` |
| Task plan | `warehouse/output/runs/<run_id>/task_plan.json` |
| Contracts | `warehouse/.agent/contracts/<rid>.json` |
| Task prompts | `warehouse/.agent/prompts/<run_id>/<rid>_<tid>.txt` |
| Findings | `warehouse/output/runs/<run_id>/findings/<rid>_<tid>.json` |
| Evidence artifacts | `warehouse/output/runs/<run_id>/evidence/<rid>_<tid>/...` (optional, run-specific) |
| Evidence validation | `warehouse/output/runs/<run_id>/reviews/<rid>_<tid>_evidence_validation.json` |
| Task summaries | `warehouse/output/runs/<run_id>/summaries/<rid>_<tid>_summary.md` (plus `.sha256` reuse sidecar) |
| Reviews | `warehouse/output/runs/<run_id>/reviews/<rid>_<tid>_task_lead_review.json` |
| Synthesis | `warehouse/output/runs/<run_id>/synthesis/<responsibility_id>_Synthesis.md` |
| Run summary | `warehouse/output/runs/<run_id>/run_summary.json` |

Each responsibility is summarised and synthesized immediately after its
execution and review/repair cycle. One Markdown summary is written per finding
before the Responsibility Synthesizer runs, and each responsibility writes its
own `<responsibility_id>_Synthesis.md`; reports are retained. A saved summary is
reused only when its finding, matching task context, and both summariser prompts
are unchanged; any input change regenerates only the affected summary.
`RunResult.synthesis_paths` lists the reports,
`synthesis_paths_by_responsibility` maps responsibility IDs to their reports,
and the run summary records both plus separate `execution_errors` and
`synthesis_errors`. No `synthesis.json` is emitted; existing `synthesis.json`
files are legacy/unspecified artifacts and should not be treated as current
output.

### Findings and evidence artifacts

Task results use two layers:

1. **Primary finding JSON** (`findings/<rid>_<tid>.json`) holds the key results,
   counts, conclusions, important exceptions, checks, limitations, and
   references to detailed evidence. It stays compact so it can be summarised
   and synthesized without exhausting an LLM context.
2. **Evidence artifacts** (`evidence/<rid>_<tid>/...`) hold complete detailed
   evidence that would make the primary finding unwieldy: exhaustive
   group-level records, large cross-tabulations, full exception lists, and
   large calculation outputs. They are optional. A small task should keep
   everything in JSON and declare no evidence files.

Supported evidence formats are CSV, JSON, PNG, SVG, HTML, TXT, Markdown (`md`),
and Parquet. The declared `format` must match the artifact's actual file
extension and content. `required_columns` is content-validated for CSV and JSON;
Parquet declarations are metadata-only because no Parquet reader is a declared
dependency. Non-tabular artifacts such as plots declare an empty list.

The responsibility contract may declare evidence requirements per task, and the
generated Coding Agent prompt carries those requirements through. A compact
finding references its evidence files in `evidence_artifacts`:

```json
{
  "responsibility_id": "R1",
  "task_id": "T4",
  "status": "completed",
  "findings": {
    "total_records": 125000,
    "groups_with_gaps": 37,
    "conclusion": "Coverage is complete for 92% of observed groups."
  },
  "evidence_artifacts": [
    {
      "artifact_id": "R1_T4_E01",
      "path": "output/runs/20260101T120000Z_ab12cd34/evidence/R1_T4/group_counts.csv",
      "format": "csv",
      "description": "Complete counts for every observed group.",
      "columns": ["group", "count"],
      "record_count": 125000,
      "purpose": "Detailed supporting evidence for the coverage conclusion."
    }
  ],
  "checks": [{"name": "record count", "passed": true, "details": "rows=125000"}],
  "execution": {"exit_code": 0},
  "artifacts": [],
  "limitations": [],
  "errors": []
}
```

The corresponding evidence directory is
`warehouse/output/runs/<run_id>/evidence/R1_T4/`. All evidence paths must stay
inside the current run directory; absolute paths, parent traversal, symlink
escapes, and paths from another run are rejected.

Deterministic application code validates each declared required artifact before
each review iteration (and again after any repair): reference presence, path,
format, existence, non-empty content, format-specific content validity, required
columns or fields for formats that support column validation, and record-count
consistency. It does not check analytical correctness. The Task
Lead Reviewer receives that validation report but remains tool-free: it does not
open evidence files, run code, recalculate statistics, or claim independent
verification. The Task Summariser and Responsibility Synthesizer receive
finding metadata and Markdown summaries only; they never load evidence-file
contents automatically.

Historical findings that omit `evidence_artifacts` remain readable and are
treated as having no evidence artifacts. Existing findings and historical runs
are never migrated or rewritten.

## Current limitations and caveats

- **Prototype status.** DataMind is a research/engineering prototype, not a
  production-hardened analysis platform. There is no CI workflow, lint/format
  configuration, or benchmark suite in the repository.
- **Coverage-only review.** The reviewer does not inspect source files, run
  code, read evidence artifacts, or verify numeric results.
- **Evidence validation is structural.** Deterministic validation checks
  declared paths, formats, file presence, required columns/fields, and record
  counts. It does not establish that the evidence is analytically correct.
- **Evidence files are not loaded automatically.** The Task Summariser and
  Responsibility Synthesizer consume finding metadata and Markdown summaries;
  retrieving a detailed evidence file for a targeted investigation is a future
  extension, not part of the current workflow.
- **Unsandboxed execution.** `run_code_file` runs Python locally with the
  current user's permissions. Treat generated code as trusted code only.
- **Package installation is enabled.** `ALLOW_PACKAGE_INSTALLS` is currently
  `True`; installation uses the shared project-root `.venv` and fails with
  `missing_venv` if that environment has not been created.
- **API dependency.** Real runs require DeepSeek access; there is no offline
  analysis mode. The offline tests use fake models and agents.
- **Untracked runtime inputs.** `warehouse/` is gitignored, so raw datasets and
  seeded runs are not available in a fresh clone.
- **Dataset formats.** Input loading supports CSV, XLSX, and XLS only. Additional
  formats require extending `load_dataframe()` and declaring any pandas engine
  dependency.
- **Dataset checks happen at load time.** The configuration loader validates the
  JSON structure and resolves the path; dataset existence, readability, format,
  target presence, and column names are checked when `plan` or `run` loads the
  data. `execute` and `synthesize` do not load the dataset.
- **Legacy Python examples.** `examples/titanic.py` and `examples/spotify.py`
  remain for the notebooks and programmatic callers. `configs/*.json` is the
  standard CLI interface; the Python examples can be removed once the notebooks
  are migrated.
- **Task-planning prompt mismatch.** `task_planner_v2.md` references a separate
  task reviewer/selector that is not implemented; current code consumes each
  `TaskBatch` directly.
- **Synthesis is a terminal handoff artifact.** It is not automatically fed
  back into planning; planning happens before execution.
- **Finding summarisation uses one call per finding.** The current version does
  not chunk or recursively reduce an oversized finding. If an individual
  finding exceeds the summariser model's usable context, the stage fails
  visibly and reports the affected task ID.
- **Synthesis is responsibility-scoped.** Each report covers one
  responsibility's findings and is written immediately after that
  responsibility runs. There is no cross-responsibility synthesis stage, and
  deferred global requirements remain recorded in review artifacts without
  automatic verification.
- **Legacy synthesis JSON.** `synthesis.json` is not produced by the current
  code path.
- **Seeded notebook dependency.** The synthesis notebook expects the seeded R2
  run under `warehouse/output/runs/`; without it, findings are empty.

## Documentation

- [Architecture reference](docs/architecture.md) — implemented components,
  state flow, artifacts, boundaries, and future improvements.
- [Developer guide](docs/developer-guide.md) — prerequisites, setup, running,
  code navigation, testing, Git/secret precautions, and troubleshooting.
- [Historical architecture audit](.architecture_audit/architecture_proposal.md)
  — the pre-migration audit and target proposal. It is a historical record, not
  a description of the current implementation.

## Development and contributing

The offline test suite uses fake LLM and agent adapters:

```bash
.venv/bin/python -B -m unittest discover -s tests -t . -v
```

See the [developer guide](docs/developer-guide.md) for the codebase map,
artifact inspection commands, prompt-hash maintenance, and troubleshooting.
Contributions should keep the run-artifact layout and the coding-agent
workspace boundary intact.

## License

DataMind is released under the [MIT License](LICENSE).
