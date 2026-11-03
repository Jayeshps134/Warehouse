# DataMind Developer Guide

This guide is for developers who need to install DataMind, navigate the code,
run the workflow, inspect artifacts, change behavior, or diagnose a failure.
For component boundaries and design rationale, read the
[architecture reference](architecture.md) first.

## Contents

- [Audience and scope](#audience-and-scope)
- [Prerequisites](#prerequisites)
- [First-time setup](#first-time-setup)
- [Repository orientation](#repository-orientation)
- [Running DataMind](#running-datamind)
- [Inspecting a run](#inspecting-a-run)
- [Development workflow](#development-workflow)
- [Testing](#testing)
- [Extending DataMind](#extending-datamind)
- [Git and secret hygiene](#git-and-secret-hygiene)
- [Troubleshooting](#troubleshooting)
- [Documentation maintenance](#documentation-maintenance)

## Audience and scope

DataMind is a Python 3.12+ application built around LangGraph, LangChain,
DeepSeek, pandas, and Pydantic. This guide assumes familiarity with Python,
virtual environments, command-line tools, and the idea of an LLM-backed agent
pipeline. You do not need prior knowledge of the DataMind source layout.

The project is a research/engineering prototype. It has offline tests but no CI
workflow, lint configuration, or production deployment configuration. Do not
assume that an LLM run is reproducible, that a `coverage_complete` review is a
factual verification, or that `warehouse/` contains trusted code.

## Prerequisites

- **Python 3.12 or newer.** `pyproject.toml` declares `requires-python =
  ">=3.12"`; the existing workspace virtual environment uses Python 3.12.12.
- **A DeepSeek API key** for any real planning, execution, review,
  summarisation, or synthesis
  call.
- **Raw CSV or Excel inputs** for the configurations you run. The packaged
  configurations expect:
  - `warehouse/data/raw/Titanic-Dataset.csv`
  - `warehouse/data/raw/spotify-songs-2023.csv`
- **Optional:** LangSmith credentials for tracing.
- **Git** if you are working from a clone. The project root is the directory
  containing `pyproject.toml`, `main.py`, and `src/`.

## First-time setup

### Create and activate an environment

From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python --version
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python --version
```

If your Python 3.12 executable has a different name, use that name. The
repository also has an existing `.venv` in this workspace, but virtual
environments are local and gitignored.

### Install the package

```bash
pip install -e .
```

This installs the project in editable mode from `pyproject.toml`. There is no
`requirements.txt`; dependencies are declared in `pyproject.toml`. The optional
development extra is available with:

```bash
pip install -e ".[dev]"
```

The editable install command was not executed during the documentation update;
it is the configured installation path defined by the project metadata.

### Configure the environment

```bash
cp .env.example .env
```

Edit `.env` and set at least:

```text
DEEPSEEK_API_KEY=your-key-here
```

The supported keys are:

| Variable | Required | Purpose |
|---|---|---|
| `DEEPSEEK_API_KEY` | Yes for real runs | DeepSeek authentication |
| `DEEPSEEK_MODEL` | No | Model name; defaults to `deepseek-v4-flash` |
| `LANGSMITH_TRACING` | No | LangSmith tracing control |
| `LANGSMITH_API_KEY` | No | LangSmith authentication |
| `LANGSMITH_PROJECT` | No | Default tracing project |
| `LANGSMITH_ENDPOINT` | No | Custom LangSmith endpoint |

`src/config/__init__.py` loads `.env` once and caches settings. Restart the
Python process after changing `.env`. Never commit `.env`; it is ignored by
Git, as are `.venv`, `warehouse/`, and `.idea`.

### Provide data

The executor creates the standard workspace directories when it runs, but raw
datasets are not created:

```bash
mkdir -p warehouse/data/raw
cp /path/to/Titanic-Dataset.csv warehouse/data/raw/
cp /path/to/spotify-songs-2023.csv warehouse/data/raw/
```

You can also use a CSV, XLSX, or XLS file anywhere the Coding Agent can read it
(by convention under `warehouse/data/raw/`) and describe it in a JSON
configuration; see
[Use a custom dataset with a JSON configuration](#use-a-custom-dataset-with-a-json-configuration).

`warehouse/` is gitignored because it contains raw data, generated code,
contracts, findings, reviews, logs, and reports. A fresh clone will not contain
the seeded runs referenced by the synthesis notebook.

### Verify the installation

These commands were executed during the documentation update:

```bash
python -B main.py --help
python -B main.py run --help
python -B -m src.coding_agent --help
```

They print the CLI and coding-agent usage without making an LLM call. A real
run additionally needs a valid key and the expected CSV.

## Repository orientation

```text
DataMind/
├── main.py
├── pyproject.toml
├── README.md
├── configs/
│   ├── titanic.json
│   └── spotify.json
├── docs/
├── examples/
├── notebooks/
├── src/
│   ├── config/
│   │   ├── __init__.py
│   │   └── dataset_loader.py
│   ├── paths.py
│   ├── run_context.py
│   ├── artifacts.py
│   ├── parsing.py
│   ├── llm.py
│   ├── schemas/
│   ├── profiling/
│   ├── planning/
│   ├── coding_agent/
│   ├── execution/
│   ├── review/
│   ├── synthesis/
│   ├── orchestration/
│   └── prompts/
├── tests/
├── data/metadata/
└── warehouse/                  # gitignored runtime workspace
```

| Path | What it contains |
|---|---|
| `main.py` | CLI for `plan`, `execute`, `synthesize`, and `run` |
| `configs/` | Packaged JSON dataset configurations |
| `src/config/dataset_loader.py` | JSON configuration validation and `DatasetSpec` construction |
| `src/orchestration/pipeline.py` | Stage functions, CSV/Excel loading, dataset validation, and `run_end_to_end` |
| `src/planning/` | Planning state, graph, responsibility planner, task planner |
| `src/profiling/` | Dataset profiling |
| `src/execution/` | Contract generation, evidence validation, task prompts, result normalization, execution orchestration |
| `src/coding_agent/` | LangGraph coding loop, tools, workspace rules, display, standalone CLI |
| `src/review/` | Tool-free coverage reviewer and repair cycle |
| `src/synthesis/` | Task finding summarisation, responsibility synthesis, and saving |
| `src/schemas/` | Pydantic models and TypedDict shapes |
| `src/prompts/` | Markdown prompt assets grouped by stage |
| `src/config/`, `src/llm.py` | Settings, dataset configuration loading, and DeepSeek client profiles |
| `src/paths.py`, `src/run_context.py` | Safe roots, run IDs, run-scoped paths |
| `src/artifacts.py`, `src/parsing.py` | Atomic writes and parsing |
| `examples/` | Legacy Titanic/Spotify Python specs, a responsibility demo, task-plan fixture |
| `notebooks/` | Thin demos calling package functions |
| `tests/` | Offline unit/characterization tests with fake LLMs/agents |
| `data/metadata/` | Tracked dataset documentation |
| `warehouse/` | Local runtime data and artifacts; not versioned |
| `.architecture_audit/` | Historical pre-migration audit; not runtime code |

The package uses absolute imports such as `from src.paths import WAREHOUSE_ROOT`.
Run commands from the repository root, or install the package as above and keep
the repository on `sys.path` as configured by the tests and notebooks.

## Running DataMind

### Full workflow

```bash
python main.py run --config configs/titanic.json
```

This performs planning, then per-responsibility execution, review, finding
summarisation, and synthesis, and finally summary writing. It requires a valid DeepSeek key and the
dataset referenced by the configuration
(`warehouse/data/raw/Titanic-Dataset.csv` for the packaged Titanic config).
The complete real-LLM workflow was not executed during the documentation
update; only the CLI contract and offline tests were exercised.

For the Spotify configuration:

```bash
python main.py run --config configs/spotify.json
```

The Spotify configuration uses `"target_column": null` and
`"read_kwargs": {"encoding": "latin1"}` because the source CSV uses latin-1
encoding and the dataset is analyzed without a fixed target.

### Stage commands

```bash
python main.py plan       --config configs/titanic.json
python main.py execute    --run-id <run_id>
python main.py synthesize --run-id <run_id>
```

| Command | Requires | Produces |
|---|---|---|
| `plan` | `--config`, API access | `plan.json`, `task_plan.json`; no code execution |
| `execute` | Existing `plan.json`/`task_plan.json`, API access | Contracts, prompts, findings (from the Coding Agent), review artifacts |
| `synthesize` | Existing plan/task plan and findings where available, API access | One `summaries/<rid>_<tid>_summary.md` per finding and one `<rid>_Synthesis.md` report per responsibility; both are retained |
| `run` | `--config`, API access | All of the above plus `run_summary.json` |

`execute` and `synthesize` require `--run-id`. They load the persisted plan and
task plan from that run directory and do not load the dataset.
`--config` is required for `plan` and `run`; `execute` and `synthesize` accept
it optionally and validate it when supplied, but use the persisted plan.

`run_end_to_end` and the stage commands write artifacts under one run ID. The
stage commands do not update an existing `run_summary.json`.

### CLI options

| Option | Default | Applies to | Notes |
|---|---|---|---|
| `--config <path>` | None | `plan`, `run` (required); `execute`, `synthesize` (optional) | JSON dataset configuration; relative dataset paths resolve against the project root |
| `--run-id <id>` | Generated | All | Required for `execute`/`synthesize`; must satisfy the safe-ID rule when supplied |
| `--max-repair-attempts <n>` | `3` | `execute`, `run` | Maximum repair calls after the initial review |
| `--no-fail-fast` | Off | `execute`, `run` | Continue later tasks in a responsibility after an unresolved review |

The safe-ID rule is 1–64 characters, starting with a letter or digit, followed
by letters, digits, dots, underscores, or hyphens. Generated run IDs use
`YYYYMMDDTHHMMSSZ_<8 hex characters>`.

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Stage succeeded; for `run`, `completed` is true |
| `1` | Failure, incomplete run, or collected stage errors |
| `2` | Missing/invalid `--config`, missing `--run-id` for `execute`/`synthesize`, or unreadable stage inputs |

A configuration error is reported before a run starts and exits `2`. A dataset
file, format, target-column, or planning failure exits `1`; `run` also writes a
minimal failed summary before re-raising.

`execute` can exit `0` even when a reviewer returns `needs_changes`: unresolved
coverage is not an orchestration error. Inspect the responsibility results and
review artifacts. Only `run` ties exit `0` to strict `RunResult.completed`
semantics.

### Standalone coding agent

```bash
python -m src.coding_agent --help
python -m src.coding_agent "Inspect warehouse/data/raw and report the CSV files." --max-iterations 8
```

The standalone agent works only inside `warehouse/`. It requires a valid
DeepSeek key. Its CLI defaults to 8 tool calls; the executor adapter uses 25,
and the hard `run_agent` limit is 40. The coding agent can write files and run
Python locally. Treat it as a trusted-code tool, not a sandbox.

### Examples and notebooks

`examples/run_responsibility.py` loads the R2 Titanic fixture and runs one
responsibility through the executor. It makes real LLM/coding calls:

```bash
python examples/run_responsibility.py
```

The notebooks are thin clients:

| Notebook | What it calls | Notes |
|---|---|---|
| `notebooks/01 - Data Profiling-v1.ipynb` | `profile_dataset` | Profiles warehouse datasets; requires raw files |
| `notebooks/02 - Responsibility Planner-v1.ipynb` | `plan_responsibilities` | Requires API access |
| `notebooks/03 - Task Planner-v1.ipynb` | `run_planning` | Titanic and Spotify examples |
| `notebooks/05 - Responsibility Synthesizer.ipynb` | `synthesize_from_run` | Uses a seeded run ID under `warehouse/output/runs/`; absent run means empty findings; writes `<rid>_Synthesis.md` |

The notebooks have no saved outputs. Select the project virtual environment as
the notebook kernel, or run from the repository root so the project modules are
importable.

## Inspecting a run

Start with the summary and the run directory:

```bash
find warehouse/output/runs/<run_id> -maxdepth 4 -type f | sort
jq . warehouse/output/runs/<run_id>/run_summary.json
```

Useful artifact locations:

| Artifact | Path |
|---|---|
| Plan | `warehouse/output/runs/<run_id>/plan.json` |
| Task plan | `warehouse/output/runs/<run_id>/task_plan.json` |
| Contract | `warehouse/.agent/contracts/<rid>.json` |
| Task prompt | `warehouse/.agent/prompts/<run_id>/<rid>_<tid>.txt` |
| Findings | `warehouse/output/runs/<run_id>/findings/<rid>_<tid>.json` |
| Evidence artifacts | `warehouse/output/runs/<run_id>/evidence/<rid>_<tid>/` (optional) |
| Evidence validation | `warehouse/output/runs/<run_id>/reviews/<rid>_<tid>_evidence_validation.json` |
| Task summary | `warehouse/output/runs/<run_id>/summaries/<rid>_<tid>_summary.md` |
| Summary reuse hash | `warehouse/output/runs/<run_id>/summaries/<rid>_<tid>_summary.md.sha256` |
| Review | `warehouse/output/runs/<run_id>/reviews/<rid>_<tid>_task_lead_review.json` |
| Synthesis | `warehouse/output/runs/<run_id>/synthesis/<rid>_Synthesis.md` |
| Summary | `warehouse/output/runs/<run_id>/run_summary.json` |

Interpretation rules:

- `run_summary.json.completed` is the orchestrator's strict completion flag. It
  is not a scientific-validity certificate.
- `ready_to_proceed` and `review_status` belong to the reviewer. A
  `coverage_complete` review means the required fields were reported; it does
  not prove that code ran or numbers are correct.
- Findings files are written by the Coding Agent. If a findings file is absent,
  the Task Summariser and Responsibility Synthesizer will not see it even if a
  review artifact exists.
- A finding may reference detailed evidence files under
  `evidence/<rid>_<tid>/`. The primary finding JSON stays compact; the evidence
  files hold exhaustive tables, plots, reports, or records. Evidence is optional,
  and a missing `evidence_artifacts` field in a historical finding means no
  evidence files.
- `reviews/<rid>_<tid>_evidence_validation.json` is the deterministic
  structural report for declared artifacts: path containment, format/extension
  agreement, format-specific content validity, file presence, non-empty content,
  required columns/fields for formats that support column validation, and
  record-count consistency. It does not establish analytical correctness. The reviewer
  receives this report but does not open the files.
- Evidence-file contents are not loaded by the summariser or synthesizer. Only
  finding metadata and Markdown summaries cross those boundaries.
- Contracts are stored per responsibility ID, not per run. A later run of the
  same responsibility overwrites the contract file.
- `synthesis/<rid>_Synthesis.md` is the report for that responsibility. Each
  responsibility is summarised and synthesized immediately after its execution
  and review/repair cycle, so earlier reports are retained.
- `summaries/<rid>_<tid>_summary.md` is the Markdown summary consumed by the
  Responsibility Synthesizer. Its `.sha256` sidecar stores both the input digest
  and a digest of the generated Markdown; reuse requires both to match, and
  deleting either file forces regeneration.
- `run_summary.json` records `synthesis_paths` and
  `synthesis_paths_by_responsibility`, plus separate `execution_errors` and
  `synthesis_errors` lists alongside the combined `errors` list.
- `synthesis.json` is not produced by this code path.

Avoid editing files under an active run. If you need to preserve a run, copy the
whole run directory to a separate location before starting another run with the
same responsibility IDs.

## Development workflow

A practical loop is:

1. Read the relevant architecture section and source module.
2. Reproduce behavior with a focused offline test.
3. Make the smallest change that preserves the documented contracts.
4. Run the relevant tests, then the full offline suite.
5. Run the CLI help or a stage-only smoke test if the change affects entry
   points.
6. Inspect a run artifact if the change affects persistence.
7. Update `README.md` or either document in `docs/` when behavior changes.

### Style and imports

There is no repository-wide formatter or linter configuration. Match the
surrounding code: four-space indentation, type hints, module docstrings, and
short functions with explicit names. Use `from __future__ import annotations` as
the surrounding files do. Keep imports absolute from `src` for application code.

The codebase uses both Pydantic models and `TypedDict` shapes. Pydantic models
provide runtime parsing for planner and reviewer output; execution contracts and
coding results are deliberately tolerant dictionaries documented by
`TypedDict`. Do not describe a `TypedDict` as runtime validation.

### Prompt changes

Prompts live under `src/prompts/` and are loaded through
`src/prompts/__init__.py`. They are package resources because prompt content is
part of the application behavior. Prompt changes are guarded by raw-file hashes
and, for some prompts, rendered-prompt or length assertions.

If you intentionally change a prompt:

1. Make the behavioral change deliberately.
2. Update the relevant baseline in `tests/fixtures/prompt_hashes.json` only
   after reviewing the diff.
3. Update any explicit length or rendered-output assertions in the affected
   tests.
4. Run the prompt and component tests.
5. Re-check the prompt text for accidental changes to unrelated rules.

Do not update a hash merely to make a failure disappear. A hash mismatch means
the tested prompt content changed.

### Adding dependencies

Dependencies are declared in `pyproject.toml`. Add a dependency only when the
implementation genuinely requires it, update the project metadata, and run the
tests in a fresh environment. The Coding Agent's package-install tool is a
separate runtime concern; it installs into the shared project-root `.venv` and
is currently enabled (`ALLOW_PACKAGE_INSTALLS = True`).

### Working with the warehouse

`warehouse/` is the runtime perimeter. The Coding Agent and DataMind share the
project-root `.venv`; `warehouse/` holds datasets, generated code, and runtime
artifacts, and no separate virtual environment should be created inside it. The
coding tools reject absolute paths,
`..`, escaping symlinks, protected names, and credential-like paths. Keep test
fixtures out of `data/raw/`; use temporary directories for synthetic files. If
you change path handling, add tests for traversal, symlink escape, protected
names, and atomic create/overwrite behavior.

## Testing

Run the offline suite from the repository root:

```bash
.venv/bin/python -B -m unittest discover -s tests -t . -v
```

The suite uses fake LLMs and fake coding agents; it does not make real API calls
and does not execute notebook cells. The optional `pytest` dependency is
declared in `pyproject.toml`, but the repository's documented test runner is
`unittest`.

The test modules cover:

| Area | Representative modules |
|---|---|
| Foundation and paths | `test_foundation.py`, `test_paths.py`, `test_artifacts.py`, `test_parsing.py` |
| Dataset configuration and loading | `test_dataset_config.py`, `test_dataset_loading.py` |
| Schemas and prompts | `test_schemas.py`, `test_prompt_loader.py`, `test_prompts.py` |
| Profiling and planning | `test_profiler.py`, `test_planning_package.py` |
| Execution and contracts | `test_execution_package.py`, `test_contracts.py`, `test_results.py` |
| Findings and evidence artifacts | `test_findings_evidence.py` |
| Coding agent | `test_coding_agent_package.py` |
| Review | `test_reviewer.py`, `test_reviewer_package.py` |
| Summarisation and synthesis | `test_task_summarizer.py`, `test_synthesis_package.py` |
| Orchestration and CLI | `test_orchestration.py` |

### Validation snapshot

At the time of this documentation update (2026-11-01), the suite collected 429
tests and all 429 passed. The dataset configuration and loading tests use
temporary CSV/XLSX files, a small committed XLS fixture, and fake LLM/agent
adapters. The suite makes no network calls and does not require raw warehouse
datasets.

The tests are offline, so a green run verifies the local contracts, parsing,
orchestration, configuration, loading, and artifact behavior they cover; it does
not replace a real end-to-end LLM run.

### Running a subset

```bash
.venv/bin/python -B -m unittest tests.test_orchestration -v
.venv/bin/python -B -m unittest tests.test_prompts tests.test_synthesis_package -v
```

The tests use temporary directories and patch LLM factories. They should not
need network access.

## Extending DataMind

### Use a custom dataset with a JSON configuration

Create a JSON file describing the dataset. The loader accepts only the fields
listed below; unknown fields, missing required fields, and wrong types are
rejected.

```json
{
  "name": "My dataset",
  "path": "warehouse/data/raw/my-dataset.csv",
  "target_column": "target",
  "dataset_overview": "Describe the dataset and its intended use.",
  "column_descriptions": [
    {"name": "target", "description": "Outcome to analyze."},
    {"name": "feature", "description": "Candidate explanatory variable."}
  ],
  "analysis_objective": "Explain how the features relate to the target.",
  "read_kwargs": {}
}
```

`name`, `path`, `target_column`, `dataset_overview`, and `column_descriptions`
are required; `target_column` may be `null`. `analysis_objective` defaults to
`null` and `read_kwargs` defaults to `{}`. Every column description must be
an object with non-empty `name` and `description` strings.

**Paths.** Relative dataset paths are resolved against the project root, not the
directory where you run the command. Absolute paths are accepted and resolved.

**Reader options.** Put pandas reader options in `read_kwargs`, for example
`{"encoding": "latin1", "sep": ";"}` for CSV or
`{"sheet_name": "Sheet1"}` for Excel. The same mapping is passed to whichever
reader the file extension selects.

**Excel paths and sheets.** Use a `.xlsx` or `.xls` path and optionally select a
sheet with `sheet_name`:

```json
{
  "name": "Sales",
  "path": "warehouse/data/raw/sales.xlsx",
  "target_column": "Revenue",
  "dataset_overview": "Sales transactions.",
  "column_descriptions": [],
  "read_kwargs": {"sheet_name": "Sheet1"}
}
```

`.xlsx` requires `openpyxl`; `.xls` requires `xlrd`. Both are declared project
dependencies, and omitting `sheet_name` reads the first sheet.

**Target-free datasets.** Set `"target_column": null`. Planning supports
exploratory and unsupervised analysis; no classification or regression target is
assumed.

**Validate and execute.** The loader validates the configuration when it is
loaded; `plan` and `run` then load the dataset and validate its file, format,
columns, and target.

```bash
python -c "from src.config.dataset_loader import load_dataset_config; print(load_dataset_config('configs/my_dataset.json'))"
python main.py plan --config configs/my_dataset.json
python main.py run  --config configs/my_dataset.json
```

Dataset validation checks that the file exists, the extension is supported, the
file can be read, the dataset has rows and non-empty string column names, and
the target column exists when it is not `null`. Column descriptions that name
absent columns emit warnings and do not block planning.

Programmatic callers can still construct `DatasetSpec` and call
`run_end_to_end`, but the JSON configuration is the supported CLI interface.

### Support another file format

`load_dataframe()` in `src/orchestration/pipeline.py` dispatches by lowercase
extension. To add a format:

1. Add the extension to `_SUPPORTED_SUFFIXES` and dispatch it to the appropriate
   pandas reader in `load_dataframe()`. Keep `read_kwargs` as the options
   mapping.
2. Declare the required pandas engine in `pyproject.toml`.
3. Add a loading test for the new extension and keep the unsupported-extension
   test in `tests/test_dataset_loading.py` accurate.
4. Update the format tables in `README.md`, `docs/architecture.md`, and this
   guide.

Keep `validate_dataset_spec()` format-agnostic unless the new format changes
column or target semantics.

### Add or change a coding tool

Adding a tool touches more than one place:

1. Implement the function in `src/coding_agent/tools.py`.
2. Define a Pydantic argument schema with `extra="forbid"`.
3. Add the tool to `TOOL_REGISTRY` with a description.
4. Add the tool name to the `ThoughtOutput.tool_name` literal in
   `src/coding_agent/agent.py`.
5. Update the coding-agent system prompt with usage rules.
6. Add tests for schema validation, path safety, output bounds, and failure
   behavior.

Do not add a tool that bypasses `_safe_path`, expands the workspace, or forwards
the parent process's API keys. If a tool executes code, document whether it is
sandboxed; currently `run_code_file` is not.

### Change the reviewer

The reviewer is intentionally narrow. If you add verification:

- extend `src/schemas/review.py` and the reviewer prompts;
- keep `independent_code_verification` and
  `independent_numeric_verification` truthful;
- add a distinct execution/verification boundary rather than relabeling
  coverage checks;
- update the review artifact fields and tests;
- revisit the completion semantics in `src/execution/lead.py` and
  `src/orchestration/pipeline.py`.

Changing those false flags without adding real verification would make the
artifacts misleading.

### Change the artifact layout

Run paths are centralized in `src/run_context.py`; atomic writes live in
`src/artifacts.py`; execution artifacts are written in
`src/execution/lead.py`; orchestration summaries are written in
`src/orchestration/pipeline.py`; synthesis loading uses
`src/synthesis/synthesizer.py`. Update all consumers together, plus the
notebooks and tests that assume the layout.

The engine and synthesis currently expect:

- findings named `<rid>_<tid>.json` under the run's `findings/`;
- optional detailed evidence under the run's `evidence/<rid>_<tid>/`, referenced
  by an `evidence_artifacts` array in the finding and validated structurally by
  `src/execution/evidence.py`;
- one retained Markdown summary per finding under the run's `summaries/`, with
  a `.sha256` sidecar used for reuse;
- review artifacts under the run's `reviews/`, including the deterministic
  evidence-validation report;
- one retained `<rid>_Synthesis.md` under the run's `synthesis/`, written
  immediately after that responsibility's summarisation, execution, and review
  cycle.

Summary reuse is keyed by a SHA-256 over the complete finding JSON, the matching
task context, both Task Summariser prompts, and the rendered user prompt, plus a
second SHA-256 over the generated Markdown file. Change any of those inputs,
modify the summary file, or pass `force=True` to `summarize_task_findings` to
regenerate the affected summary. Sidecars written by the earlier input-only
cache format are treated as stale. Original findings are never rewritten.

### Change planning inputs

The responsibility planner currently does not receive the dataset profile. If
you add it, update the function signature, prompt, LangGraph node, tests, and
the architecture document. The task planner already receives the profile and all
responsibility descriptions.

## Git and secret hygiene

- `.env`, `.venv`, `warehouse/`, `.idea`, caches, and generated artifacts are
  gitignored. Do not force-add them.
- Do not place API keys in prompts, contracts, findings, reviews, source files,
  notebooks, or documentation.
- The Coding Agent's path rules deny obvious credential filenames, but this is
  not a guarantee that generated code cannot access data available to your OS
  user. Run untrusted work in an isolated environment.
- Treat `warehouse/` code as generated code. Review it before executing it
  outside the agent.
- Do not commit run summaries or generated reports unless a repository policy
  explicitly requires a sanitized fixture.

## Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| `Set DEEPSEEK_API_KEY in the project-root .env file.` | Missing key or stale process | Add the key to `.env`; restart the Python process |
| `Configuration error: Dataset configuration file not found` | Wrong `--config` path; config paths follow the terminal's working directory | Check the path or run from the repository root |
| `Invalid JSON in dataset configuration` | Malformed JSON, trailing comma, or comment | Fix the JSON at the reported line and column |
| `unknown field(s)` or `missing required field(s)` | Configuration does not match the supported schema | Use only the documented fields; include every required key |
| `Dataset file not found` | Dataset path absent or wrong | Use a project-root-relative path or an absolute path; place files under `warehouse/data/raw/` by convention |
| `Unsupported dataset format` | Extension is not `.csv`, `.xlsx`, or `.xls` | Convert the file or extend `load_dataframe()` deliberately |
| `Target column ... was not found` | `target_column` does not match a column name | Inspect the header or set `"target_column": null` for exploratory analysis |
| `Column description references unknown column` (warning) | Description names a column not in the dataset | Correct or remove the description; planning still proceeds |
| `Reading .xlsx files requires the 'openpyxl' package` | Excel engine not installed | Run `pip install -e .` to install declared dependencies |
| `the following arguments are required: --config` | `plan`/`run` invoked without a configuration | Pass `--config configs/titanic.json` or another JSON file |
| `--run-id is required for execute and synthesize` | Stage command without a run ID | Pass the run ID created by `plan` or `run` |
| `Could not load stage inputs` | Missing/invalid `plan.json` or `task_plan.json` | Run `plan` first or correct the run ID |
| `no task batch was produced` | Planning did not yield a batch for a responsibility | Inspect `task_plan.json` and rerun planning |
| Contract JSON error | CTO returned malformed contract | Rerun the responsibility; inspect the contract prompt/response path; do not relax validation silently |
| Reviewer generation error | LLM output failed schema parsing | This is marked separately from a coding defect; retry or investigate the reviewer prompt/model |
| `needs_changes` after repairs | Coding result still does not report required fields | Inspect the review artifact and repair instructions; the reviewer is coverage-only |
| Coding Agent hits the iteration limit | Task too broad or tool loop | Reduce scope, inspect the prompt, and use the standalone agent for diagnosis; executor budget is fixed at 25 |
| Missing findings file | Coding Agent did not write it | Check the task prompt and review artifact; synthesis only sees files on disk |
| Old run contains only `synthesis/synthesis.md` | The run was produced before per-responsibility reports | Resynthesize with the current version; new runs write `<rid>_Synthesis.md` |
| No `synthesis.json` | Current code writes Markdown reports only | Use `synthesis/<rid>_Synthesis.md`; do not add a fake JSON artifact |
| Package install fails with `missing_venv` | The project-root `.venv` interpreter is missing | Create the project virtual environment (`python3 -m venv .venv`) or avoid package installation |
| `Access to protected or credential-like paths is denied` | Path safety rule | Use a non-protected workspace path; do not weaken the rule for convenience |
| Prompt hash or length test fails | Prompt changed without baseline update, or local working-tree edit | Review the prompt diff; update baselines only for intentional changes |
| Notebook cannot import `src` | Kernel/CWD outside the project | Run from the repository root or select the project environment |
| `run_summary.json` is stale after `execute` | Stage commands do not rewrite summaries | Use `run` for a summary, or inspect stage output directly |

### Prompt-baseline failures

The repository stores raw prompt hashes in `tests/fixtures/prompt_hashes.json`.
A failure means the file content differs from the baseline. To resolve it:

1. Open the failing prompt and the diff or working-tree state.
2. Decide whether the change was intentional.
3. If intentional, update the hash fixture and any explicit length/render
   assertions, then rerun the prompt and component tests.
4. If unintentional, restore the prompt rather than rewriting the baseline.

The current validation snapshot in [Testing](#testing) is green. When a prompt
is intentionally changed, update its hash and any explicit length/render
assertions in the same change; when the change is unintentional, restore the
prompt rather than rewriting the baseline.

## Documentation maintenance

- `README.md` is the entry point: problem, capabilities, quick start, and links.
- `docs/architecture.md` is the implementation reference and design boundary.
- `docs/developer-guide.md` is the setup, workflow, and troubleshooting guide.
- Keep Markdown relative links pointing at files that exist in the repository.
- Keep Mermaid diagrams syntactically valid and consistent with the code.
- Do not document planned functionality as implemented; put it under a clearly
  labeled future-work section.
- When behavior changes, update the code, tests, and relevant document in the
  same change. In particular, keep the artifact tables and the reviewer
  verification boundary accurate.

Related documents:

- [README](../README.md)
- [Architecture reference](architecture.md)
- [Historical architecture audit](../.architecture_audit/architecture_proposal.md)
- [MIT License](../LICENSE)
