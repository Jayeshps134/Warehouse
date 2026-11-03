# DataMind Rich Terminal Display

This document describes how DataMind renders its execution workflow in the
terminal with [Rich](https://rich.readthedocs.io/). It documents the current
implementation only; proposed additions are kept in a separate section and are
clearly labelled.

The source of truth is the code:

- `src/orchestration/display.py` — dashboard state machine, panels, live display,
  and `RunSession`
- `src/events.py` — `RunEvent` and the context-local event reporter
- `src/orchestration/logging.py` — run logs written from the same events
- `src/orchestration/pipeline.py` — stage orchestration and `run_session()` use
- `src/execution/lead.py` — responsibility, task, contract, prompt, and evidence
  validation events
- `src/review/task_lead_reviewer.py` — review and repair events
- `src/synthesis/summarizer.py` and `src/synthesis/synthesizer.py` — summary and
  synthesis events
- `src/coding_agent/display.py` — standalone Coding Agent Rich panels (also used
  for logging-only sessions)
- `main.py` — plain CLI output printed after stages complete

There is no older dedicated terminal-interface document in this repository;
`README.md` only lists Rich as the terminal library.

## 1. Scope and terminology

DataMind has two related terminal paths:

1. **The orchestration dashboard.** A single persistent Rich `Live` dashboard
   owned by `RunSession` and rendered by `DataMindDashboard`. It is used when the
   console is a TTY and the dashboard is not disabled.
2. **Standalone/fallback panels.** When no dashboard owns the terminal, the
   Coding Agent prints its original per-iteration Rich panels from
   `src/coding_agent/display.py`. In a logging-only session the Task Lead also
   prints plain-text review summaries. In a fully standalone Coding Agent run
   with no reporter, only the Coding Agent panels are printed. The synthesizer's
   `save()` graph node prints its saved path when used without a live dashboard;
   the pipeline's `synthesize_responsibility()` path emits events without that
   plain print.

The two paths do not share identical mechanics. Orchestration and logging-enabled
sessions use the active `RunEvent` reporter: `RunSession.report()` writes each
event to `RunLogger` and forwards it to `DataMindDashboard`. A standalone Coding
Agent run with no reporter does not consume or produce the orchestration event
stream; `_emit()` sees no active reporter and renders the Rich panels directly.
The dashboard is a renderer and a small state machine; it has no domain state
beyond the events it has observed and never writes files or changes execution
behaviour.

### 1.1 Terminology

| Term | Meaning in this document |
|---|---|
| Workflow stage status | The dashboard's display state for one of the eight workflow stages: `waiting`, `running`, `completed`, `failed`, or `skipped`. It is derived by `_update_stages()` from lifecycle events and is not the agent's own result status. |
| Agent outcome | The status an agent reports for itself. For the Coding Agent, the final outcome is `completed`, `failed`, `max_iterations_reached`, or `recovery_exhausted` from the `final` event. Other agents report `agent_completed`/`agent_failed`. The dashboard displays this outcome but does not treat it as review acceptance. |
| Review outcome | The Task Lead Reviewer's `coverage_complete` or `needs_changes` result from `src/schemas/review.py`. `coverage_complete` means the reviewer accepted the result's reported requirement coverage. It does not mean the reviewer inspected code, numbers, or evidence files; the reviewer is tool-free. The dashboard renders messages such as `Review approved`, `Coverage complete`, `Changes requested`, and `Review failed`, not the schema values. |
| Task outcome | The lead's `task_completed` or `task_failed` event, chosen from `ready_to_proceed` after the review cycle. It drives task counts and task text in the dashboard and is distinct from the Coding Agent outcome and the review outcome. |

## 2. Rendering architecture

### 2.1 Modules and responsibilities

| Module | Responsibility |
|---|---|
| `src/events.py` | Defines `RunEvent`; installs the active reporter with `event_scope`/`set_reporter`; marks whether a live dashboard owns the terminal with `display_active()` |
| `src/orchestration/display.py` | `DataMindDashboard` (event state + Rich panels), `RunSession` (dashboard + logger), `run_session()` context manager |
| `src/orchestration/logging.py` | `RunLogger`: writes `datamind.log`, `events.jsonl`, and `coding_agent.log` from the same events |
| `src/orchestration/pipeline.py` | Opens `run_session()` for planning, execution, synthesis, or the full run; emits stage events |
| `src/planning/graph.py` | Emits profiler/planner lifecycle events |
| `src/execution/lead.py` | Emits responsibility, contract, task, prompt, review-initiation, and evidence-validation events |
| `src/review/task_lead_reviewer.py` | Emits review and repair lifecycle events |
| `src/synthesis/summarizer.py` | Emits summary batch/task/save/reuse/failure events |
| `src/synthesis/synthesizer.py` | Emits synthesis lifecycle events |
| `src/coding_agent/display.py` | Emits ReAct events when a reporter is active; prints standalone panels when no dashboard is active |
| `main.py` | Prints plain stage results after the Rich session ends |

### 2.2 Event flow

Dashboard state in this path is event-derived:

```text
Agents / planning / execution / review / synthesis
                    │
                    │ events.emit_event(...)
                    ▼
          current event reporter
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
  RunLogger                DataMindDashboard
  (three log files)        (persistent Rich Live)
        │                       │
        └───────────┬───────────┘
                    ▼
          terminal + run artifacts
```

`RunSession.report()` is the reporter. It writes every event to the logger and
then forwards it to the dashboard when one exists. Dashboard exceptions are
contained: the first failure prints
`[DataMind dashboard warning] <type>: <message>` to stderr, disables the
dashboard, and does not stop the workflow. Logging failures are contained and
reported separately as `[DataMind logging warning] ...`.

`main.py` is a separate output path from the dashboard. It receives the returned
stage/run values and prints plain-text results after the session, such as the run
ID, completion flag, summary or synthesis paths, and errors. Those lines do not
pass through `RunEvent` and do not update dashboard state.

Event emission is a no-op when no reporter is installed. The Coding Agent uses
`_emit()` to choose between modes: with no active reporter it prints the
standalone panel without emitting; with a reporter it emits the event and returns
`events.display_active()`, so a live dashboard suppresses the standalone panel
while a logging-only session does not.

### 2.3 Dashboard lifecycle and nested sessions

`RunSession.__enter__`:

1. Installs `self.report` with `events.set_reporter`.
2. Emits `run_started` with the run ID, dataset name, and run directory.
3. Starts the `Live` dashboard if one was created.
4. Sets `events.set_display_active(True)` when the dashboard started.

`RunSession.__exit__`:

1. Emits a terminal event only if none was emitted yet: `run_failed` when an
   exception escaped, otherwise `run_completed`.
2. Stops the `Live` dashboard, resetting the display-active flag.
3. Restores the previous reporter and closes the logger.

`run_session()` is a context manager that yields `None` when another reporter is
already active. This is why `run_end_to_end()` can open one session and call
`run_planning_stage()`, `run_execution_and_synthesis_stage()`, and the other stage
functions without creating competing dashboards: the outer session owns the
terminal for the whole run, and the nested stage sessions do not emit their own
terminal finish event.

The dashboard renders its final state once more in `stop()` before stopping the
`Live` display. Per-event refreshes are intentionally avoided; the `Live` object
uses `auto_refresh=True` at two refreshes per second to limit flicker in long
ReAct histories.

### 2.4 Interactive, non-interactive, and standalone modes

`RunSession` creates a dashboard only when both of these are true:

- `console.is_terminal` is true; and
- `DATAMIND_NO_DASHBOARD` is not one of `1`, `true`, `yes`, or `on`
  (case-insensitive).

| Mode | Dashboard | Coding Agent panels | Logs | Typical use |
|---|---|---|---|---|
| Interactive TTY | Yes, one persistent `Live` dashboard | Suppressed; ReAct activity is rendered in the dashboard | Yes | `python main.py run ...` in a terminal |
| Non-TTY / dashboard disabled | No | Printed for each thought/action/observation/final event | Yes | Redirected output, CI, `DATAMIND_NO_DASHBOARD=1` |
| Standalone Coding Agent, no reporter | No | Printed | No orchestration logger | `python -m src.coding_agent` |

In a non-dashboard DataMind session, the Task Lead also prints a plain summary such as
`Task Lead: R1/T1 coverage complete` and any missing items, because
`_print_standalone()` checks `events.display_active()`. The synthesizer's
`save()` graph node also prints `Synthesis report saved to: <path>` when no live
dashboard is active; the pipeline's `synthesize_responsibility()` path emits
events without that plain print. The CLI then prints its own plain result
lines.

### 2.5 Dashboard layout

`DataMindDashboard.__rich_console__` yields five panels in this fixed order:

1. **Overview** — title `DataMind — Autonomous Data Science`
2. **Workflow** — stage table followed by the responsibility table
3. **Current Agent**
4. **Recent Activity**
5. **CODING AGENT** — the task-scoped Coding Agent panel

The panels are stacked vertically. The dashboard is not a full-screen layout and
does not use Rich `Layout`, `Columns`, `Status`, or `Progress` widgets.

### 2.6 Event reference

This table lists event names, their emitters, and payload fields that exist in
the source. The dashboard-effect column states what the dashboard actually
renders; some listed fields are written only to the logs.

| Event(s) | Emitter | Key payload fields | Dashboard effect |
|---|---|---|---|
| `run_started` | `RunSession.__enter__` (`src/orchestration/display.py`) | `status`, `message`, `details.dataset` | Sets run status to running; dataset fallback; Recent Activity |
| `run_completed`, `run_failed` | `RunSession.finish`, pipeline `_finish_run` | `status`, `message` | Final run status and elapsed time; Current Agent becomes orchestrator; Recent Activity |
| `dataset_loading`, `dataset_loaded` | `src/orchestration/pipeline.py` | `status`, `message` | Current Agent and Recent Activity only; no stage row |
| `stage_started`, `stage_completed`, `stage_failed` | `src/orchestration/pipeline.py` | `status`, `message` | Current Agent and Recent Activity only; orchestrator key is not a stage row |
| `agent_started`, `agent_completed`, `agent_failed` | `src/planning/graph.py`; `src/coding_agent/agent.py` (coding start/failure) | `agent`, `status`, `message`, `details.max_iterations` (coding), `details.responsibilities` (responsibility planner) | Stage status; responsibility rows for the planner; Current Agent; Previous Agent; coding-run initialization |
| `plan_generated` | `src/orchestration/pipeline.py` | `details.responsibilities[].responsibility_id`, `.name`, `message` | Responsibility table rows; Recent Activity |
| `task_plan_generated` | `src/orchestration/pipeline.py` | `details.batches[].responsibility_id`, `.task_ids`, `message` | Responsibility task counts; Recent Activity |
| `responsibility_started`, `responsibility_completed`, `responsibility_failed`, `responsibility_skipped` | `src/execution/lead.py`; `src/orchestration/pipeline.py` (skipped) | `responsibility_id`, `status`, `message` | Responsibility status; Task Execution Lead stage; completed-task counts; activity |
| `task_started`, `task_completed`, `task_failed` | `src/execution/lead.py` | `responsibility_id`, `task_id`, `status`, `message` | Task IDs/counts; Current Agent; activity. Richer `details` are logged but not rendered |
| `contract_generation_started`, `contract_generated`, `task_prompt_generated`, `coding_agent_invoked`, `review_initiated` | `src/execution/lead.py` | `responsibility_id`, `task_id`, `status`, `message` | Current Agent and Recent Activity only |
| `file_created` | `src/execution/lead.py`, `src/orchestration/pipeline.py` | `message`, `details.path` | Recent Activity `Created <path>`; Current Activity; no stage row |
| `thought`, `action`, `observation`, `action_rejected`, `no_progress`, `thought_failed` | `src/coding_agent/display.py` | `iteration`, `status`, `tool`, `message`; `details.decision`, `.tool_name`, `.tool_args`, `.observation`, `.decision`, `.consecutive_count`, `.threshold`, `.recovery_attempt`, `.max_recovery_attempts`, `.error` | CODING AGENT panel; Current Agent; Recent Activity; issues/counters |
| `file_activity` | `src/coding_agent/agent.py` | `iteration`, `tool`, `message`, `details.files` | CODING AGENT `FILE CHANGES`; Recent Activity. These are reported operations, not validation |
| `final` | `src/coding_agent/display.py` | `iteration`, `status`, `message`; `details.changed_files`, `.rejected_actions`, `.recovery_attempts`, `.max_recovery_attempts`, `.termination_reason`, `.max_iterations` | Coding panel final result; Workflow Coding Agent row; Current Agent/Previous Agent |
| `review_started`, `review_approved`, `review_changes_requested`, `review_failed` | `src/review/task_lead_reviewer.py` | `responsibility_id`, `task_id`, `status`, `message` | Reviewer stage status; Current Agent; Recent Activity. Structured review details are logged but not rendered |
| `repair_started`, `repair_completed`, `repair_failed` | `src/review/task_lead_reviewer.py` | `responsibility_id`, `task_id`, `status`, `message`, `details.attempt` | CODING AGENT Issues & Recovery; Current Agent; Recent Activity; no stage row change |
| `summary_batch_started`, `summary_started`, `summary_generated`, `summary_saved`, `summary_reused`, `summary_failed`, `summary_batch_completed` | `src/synthesis/summarizer.py` | `responsibility_id`, `task_id`, `status`, `message`; `details.findings_total`, `.task_description`, `.summaries_generated`, `.summaries_reused`, `.error_type` | Summariser stage/counts; Current Agent; Recent Activity; `summary_batch_started` resets the Coding Agent panel once at the Execution → Synthesis transition |
| `synthesis_started`, `synthesis_report_generated`, `synthesis_summaries_ready`, `synthesis_saved`, `synthesis_failed` | `src/synthesis/synthesizer.py` | `responsibility_id`, `status`, `message`, `details.stage` (to distinguish summariser failures) | Synthesis stage/report path; responsibility synthesis status; Current Agent; Recent Activity; `synthesis_started` is a fallback reset trigger if no summary batch was seen |
| `warning`, `error` | `src/execution/lead.py`, `src/orchestration/pipeline.py` | `agent`, `status`, `level`, `message` | Current Agent and Recent Activity; warning yellow, error red |

Events not listed, such as `synthesis_findings_loaded`, have no dashboard state
effect in the current implementation and are only written to the run logs.

## 3. Rich components used

Only these Rich components are used by the orchestration display:

| Component | Use in DataMind | Location |
|---|---|---|
| `Console` | Output target; `Console(highlight=False)` by default; may be injected for tests | `DataMindDashboard.__init__`, `RunSession.__init__`, `src/coding_agent/display.py` |
| `Live` | Persistent dashboard rendering; `refresh_per_second=2`, `transient=False`, `vertical_overflow="visible"`, `auto_refresh=True` | `DataMindDashboard.__init__`, `start()`, `stop()` |
| `Panel` | Overview, Workflow, Current Agent, Recent Activity, CODING AGENT, and standalone Coding Agent panels | `_overview_panel`, `_workflow_panel`, `_current_agent_panel`, `_recent_activity_panel`, `_react_panel`, `src/coding_agent/display.py` |
| `Table` / `Table.grid` | Stage table (`box.SIMPLE`), responsibility table, label grids, iteration/issue/file tables | `_stage_table`, `_responsibility_table`, `_current_agent_panel`, coding panel helpers |
| `Group` | Composes the stage table with the responsibility table; composes coding-panel sections | `_workflow_panel`, `_coding_panel_body` |
| `Text` | Styled labels, status text, symbols, progress bars, truncation | Throughout `src/orchestration/display.py` |
| `Rule` | Section headings inside the CODING AGENT panel (`_coding_heading`) | `src/orchestration/display.py` |
| `box` | `box.SIMPLE` table borders for stage/responsibility tables | `_stage_table`, `_responsibility_table` |

The standalone Coding Agent display uses `Console`, `Panel`, `Table`, and `Text`
only; it does not use `Live`.

Rich `Progress` and `Status` are **not** used. Progress is rendered manually as
styled `Text` bars. Rich `Columns` is **not** used; the panels are vertically
stacked and narrow layouts are handled by branching table code.

## 4. Dashboard panels

### 4.1 Overview panel

Source: `_overview_panel()`.

Rows:

- `Run ID`
- `Dataset`
- `Status` — uppercase run status
- `Elapsed` — `HHh MMm SSs` or `MMm SSs`; frozen when the run finishes
- `Planning` — progress bar
- `Execution` — progress bar
- `Synthesis` — progress bar
- `Overall` — progress bar

Run status styles:

| Status | Style |
|---|---|
| `RUNNING` | yellow |
| `COMPLETED` | green |
| `INCOMPLETE` | yellow |
| `FAILED` | bold red |

When progress is unknown, the row shows `waiting` or, for Overall, `waiting for
plan`. If planning completed but no responsibilities were produced, Overall
shows `No responsibilities were planned` in yellow.

### 4.2 Workflow panel

Source: `_workflow_panel()` → `_stage_table()` plus `_responsibility_table()`.

The stage table has three groups and eight stages:

| Group | Stage label | Internal key |
|---|---|---|
| Planning | Dataset Profiler | `dataset_profiler` |
| Planning | Responsibility Planner | `responsibility_planner` |
| Planning | Task Planner | `task_planner` |
| Execution | Task Execution Lead | `task_execution_lead` |
| Execution | Coding Agent | `coding_agent` |
| Execution | Task Lead Reviewer | `task_lead_reviewer` |
| Synthesis | Task Finding Summariser | `task_summarizer` |
| Synthesis | Responsibility Synthesis Agent | `synthesis_agent` |

Each row shows the stage label, a lowercase status, and a detail message. Status
styles:

| Status | Style |
|---|---|
| `waiting` | dim |
| `running` | yellow |
| `completed` | green |
| `failed` | bold red |
| `skipped` | dim |

The responsibility table shows one row per responsibility from
`plan_generated`/`agent_completed` (responsibility planner), enriched by
`task_plan_generated` task IDs. Columns:

- `Responsibility` — ID such as `R1`
- `Name`
- `Status`
- `Tasks` — `completed/total`, or `—` when no task plan is known
- `Synthesis`

At widths below 72 columns, the responsibility table becomes stacked lines:
the ID and name, then `tasks n/m · status · synthesis status`. The stage table
wraps its cells.

If no responsibilities are known, the panel shows
`Responsibilities: waiting for the responsibility plan.` in dim text.

### 4.3 Current Agent panel

Source: `_current_agent_panel()`.

Rows:

- `Agent` — the most recent non-orchestrator agent label, or `Waiting`
- `Responsibility` — ID, plus `— <name>` when known
- `Task` — task ID; for the Task Finding Summariser the task description from
  `summary_started` is appended
- `Iteration` — current Coding Agent iteration; for the summariser,
  `n / m findings` when the total is known; otherwise `—`
- `Current Activity` — latest activity text
- `Last result` — latest result text
- `Previous Agent` — the most recent completed agent that differs from the
  active agent, for example `Coding Agent — Completed`

The Current Agent panel does not display review criteria, evidence metadata,
finding contents, summary text, or synthesis text. It displays status text and
the latest activity/result only.

### 4.4 Recent Activity panel

Source: `_recent_activity_panel()`.

- Keeps the most recent 12 entries (`deque(maxlen=12)`).
- Each row is `HH:MM:SS` (dim) plus a description.
- Descriptions come from `_activity_description()`, for example:
  - `Created <path>` for `file_created`
  - `Changed: <path>, <path>` for `file_activity`
  - `Ran Python script (exit code 0)` for a successful `run_code_file`
  - `Tool <name> failed: <message>` for a failed observation
  - `Coding Agent action 1: get_file_content`
  - `Review approved R1/T1: ...`
  - `Review requested changes for R1/T1 after 0 repair attempt(s)`
  - `T1 summary generated and saved`
  - `Synthesis report saved to: <path>`
- Activity colour styles:
  - green for run/agent/task completion, review approval, summary saved/reused,
    synthesis saved, responsibility completed
  - yellow for warnings, failed statuses, rejected actions, no-progress,
    skipped responsibilities
  - bold red for errors, failures, and `level="error"`
  - cyan for file activity and file creation
  - white by default

`thought` events do not create a Recent Activity row. File changes are emitted as
a dedicated `file_activity` event and are deduplicated per iteration so the same
change does not appear twice.

`file_activity` reports paths the Coding Agent's tool layer reported as changed,
using its own change detection and, when that is unavailable, the tool's reported
`changed_files`. It is not independent confirmation that an artifact exists, is
well formed, or passed evidence validation. Evidence validation is separate
deterministic work in `src/execution/evidence.py`.

### 4.5 CODING AGENT panel

Source: `_react_panel()` → `_coding_panel_body()`.

Title: `CODING AGENT — <responsibility> / <task>` when the panel has activity and
a task context is known; otherwise `CODING AGENT`. Before any activity, or after
the synthesis reset, the panel shows
`Coding Agent activity will appear here when a task starts.`

Panel sections, in order:

1. **STATUS** — status label and colour.
2. **Overview counters** — `Iterations`, `Repairs`, `Errors`, `Files changed`,
   `Rejections`.
3. **Earlier iterations** — when there are more than eight iteration blocks,
   earlier blocks are summarized by run/iteration span with completed, error,
   rejection, and recovery counts.
4. **RECENT ITERATIONS** — up to eight blocks with iteration number, approach
   summary, tool, and status symbol. The current block is prefixed with `▶`.
5. **CURRENT ITERATION** or **LAST ITERATION** — iteration status, thought,
   action, and observation.
6. **ISSUES & RECOVERY** — compact grouped summary of issues by category and
   resolution bucket, with occurrence counts, concise unresolved/terminal
   descriptions, recovery attempt information, one aggregate repair summary, and
   no-issue/all-recovered states. The full issue and repair history remains in
   dashboard state and the run logs; it is no longer rendered chronologically.
7. **FILE CHANGES** — up to eight file operations; additional changes are
   summarized as `… and N more change(s); full details are in the run logs.`
8. **FINAL RESULT** — final status, iterations, repairs, errors, rejected
   actions, recovery attempts, files changed, termination reason, and a short
   final-response summary.

Presentation limits (`src/orchestration/display.py`):

| Constant | Value | Effect |
|---|---:|---|
| `_CODING_RECENT_LIMIT` | 8 | Maximum recent iteration blocks |
| `_CODING_ISSUE_DESCRIPTION_LIMIT` | 3 | Maximum distinct unresolved/terminal descriptions shown per issue group |
| `_CODING_FILE_LIMIT` | 8 | Maximum file-change rows |
| `_CODING_SUMMARY_LIMIT` | 72 | Approach summary length |
| `_CODING_TEXT_LIMIT` | 240 | Thought/action/message text length |

The `Errors` counter is `_coding_errors`. It increments only for a failed tool
observation (an `observation` whose `success` is not true), a `thought_failed`
event, and a Coding Agent `agent_failed` event. It does not increment for an
iteration-limit (`max_iterations_reached`) or recovery-exhausted
(`recovery_exhausted`) final status, a rejected action, or a failed repair call;
those have their own issue, repair, or final status displays. The `FINAL RESULT`
section labels this value `Errors encountered`.

**Issues & Recovery presentation.** `_coding_issue_groups()` groups
`coding_issues` by issue `kind` and one of three presentation buckets:
`resolved`, `unresolved`, or `terminal`. A category can therefore have separate
resolved and unresolved rows. Terminal issues have their own bucket for
exhausted no-progress, iteration-limit, recovery-exhausted, or agent-failed
issues; they are sorted first, followed by other unresolved groups, then
resolved groups. Each row shows the category label, occurrence count, and status
(`Resolved`, `Unresolved`, or `Terminal — ...`). Unresolved and terminal groups
show up to three distinct messages from the existing issue data and the latest
recovery-attempt value when available; additional distinct messages point to the
run logs. Repair attempts are collapsed into one `REPAIR ATTEMPTS` line showing
`completed / total`, plus failed or in-progress counts when present. With no
issues, the section shows `✓ No issues reported`; when every reported issue is
resolved, it adds `✓ All reported issues recovered`.

Grouping is presentation-only while the panel is active. The complete
`coding_issues` and `coding_repairs` state and the `coding_agent.log`/
`events.jsonl` history are not trimmed or rewritten by the grouped rendering.
The later synthesis reset clears task-scoped dashboard state, but the run logs
retain the full issue and repair history.

The complete payloads remain in `coding_agent.log` and `events.jsonl`; the panel
limits only affect what is displayed.

The coding panel is task-scoped. `task_started` resets the ReAct state. A
completed task keeps its final panel visible until the next task starts. The
panel status is derived from the current/pending run and its final event, not
from the number of iterations.

The panel is also reset to its existing idle presentation once when the dashboard
moves from the Execution stage to the Synthesis stage. In the normal pipeline
`summary_batch_started` is the transition event; `synthesis_started` is a
fallback for callers that synthesize already-prepared summaries. The reset calls
the existing `_reset_react_state()` and clears task-scoped status, iteration and
repair counters, error/rejection counters, current/previous iteration state,
ReAct history, thought/action/observation entries, issues/recovery, file-change
state, and final/termination state. Overview, Workflow, Current Agent, and Recent
Activity are not reset. Later synthesis events do not reset again, and the next
Coding Agent task starts from clean display state. Standalone Coding Agent
display behaviour is unchanged.

### 4.6 Rendering and refresh behaviour

- `handle_event()` updates state but does not call `Live.refresh()`; the display
  refreshes through `auto_refresh` and one final refresh in `stop()`.
- `Live` is non-transient: the final dashboard remains on screen after the run.
- Terminal width is taken from the injected `Console`. Width below 72 switches
  the responsibility table and coding recent-iteration table to narrow layouts.
  Values are wrapped/truncated with `…` and table cells use `overflow="fold"`.
- If the console is not a terminal, the dashboard is not created by
  `RunSession`; tests construct `DataMindDashboard` directly with a `Console`
  writing to a `StringIO`.

## 5. Workflow stage-by-stage

The event names and messages below are the actual ones emitted by the current
code. Stage statuses in the Workflow table are driven by `_update_stages()`.

| Stage | Main trigger events | Dashboard representation | Dedicated content panel? |
|---|---|---|---|
| Dataset profiling | `dataset_loading`, `dataset_loaded`, `agent_started`/`agent_completed` for `dataset_profiler` | Dataset Profiler stage row; Current Agent; Recent Activity | No |
| Responsibility planning | `agent_started`/`agent_completed` for `responsibility_planner`, `plan_generated` | Responsibility Planner stage row; responsibility IDs/names; Current Agent | No |
| Task planning | `agent_started`/`agent_completed` for `task_planner`, `task_plan_generated` | Task Planner stage row; task counts per responsibility | No |
| Task execution | `responsibility_started`, `contract_*`, `task_started`, prompt/event/file events | Task Execution Lead row; responsibility/task state; Current Agent; Recent Activity | No |
| Coding Agent execution | `agent_started`, `thought`, `action`, `observation`, `file_activity`, `final` | CODING AGENT panel; Current Agent; Recent Activity | Yes, the coding panel |
| Task Lead Review | `review_started`, `review_approved`, `review_changes_requested`, `review_failed`, `repair_*` | Task Lead Reviewer row; Current Agent; Recent Activity | No criteria/deliverable table |
| Task Finding Summarisation | `summary_batch_started`, `summary_started`, `summary_generated`, `summary_saved`, `summary_reused`, `summary_failed`, `summary_batch_completed` | Task Finding Summariser row; counts/progress; Current Agent | No summary text |
| Responsibility Synthesis | `synthesis_summaries_ready`, `synthesis_started`, `synthesis_report_generated`, `synthesis_saved`, `synthesis_failed` | Responsibility Synthesis Agent row; Current Agent; Recent Activity | No report text |
| Final pipeline summary | `run_completed` / `run_failed`; CLI print statements | Overview status/elapsed; Current Agent; Recent Activity; plain CLI lines | No run-summary contents |

### 5.1 Dataset profiling

**Triggers:** the planning stage emits `stage_started` (orchestrator), then
`dataset_loading` and `dataset_loaded` (Dataset Profiler), followed by
`agent_started` and `agent_completed` from `src/planning/graph.py`.

**Displayed:** the Dataset Profiler stage becomes `running`, then `completed`
with the completion message. Current Agent switches to Dataset Profiler and
shows the latest activity/result. Recent Activity shows the loading message,
the `rows × columns` message, and the lifecycle messages.

**Not displayed:** per-column profile details, dtypes, missing counts, and the
profile object. There is no dataset-profile table or panel.

**Failures:** a `stage_failed` event marks the planning stage failed and the run
eventually fails; the detail is in the stage row and Recent Activity, with the
full error in the logs and CLI stderr.

### 5.2 Responsibility planning

**Triggers:** `agent_started`/`agent_completed` for the responsibility planner,
then `plan_generated` with `responsibilities` details.

**Displayed:** stage status/detail, responsibility IDs and names in the
responsibility table, and activity messages. Planning progress reaches 33% after
the profiler, 67% after responsibility planning, and 100% after task planning.

**Not displayed:** the objective text, responsibility descriptions, reasons, or
the full plan JSON.

**Failures:** `agent_failed`/`stage_failed` marks the stage failed and the run
fails; details appear in Recent Activity and logs.

### 5.3 Task planning

**Triggers:** `agent_started`/`agent_completed` for the task planner,
`task_plan_generated` with per-responsibility `task_ids`, and `stage_completed`
for planning.

**Displayed:** Task Planner stage status/detail; `Tasks` counts in the
responsibility table. The example `task_plan_generated` message says
`Task plan generated: N tasks across M responsibilities`.

**Not displayed:** task questions, task descriptions, coverage, profile evidence,
or the per-task plan JSON.

**Failures:** task-planner failures are emitted as `agent_failed` and propagate
to the run; no dedicated task-plan error panel exists.

### 5.4 Task execution

**Triggers:** `responsibility_started`, `contract_generation_started`,
`contract_generated`, `file_created` for the contract, `task_started`,
`task_prompt_generated`, `file_created` for the prompt, `coding_agent_invoked`,
review initiation, `task_completed`/`task_failed`, and
`responsibility_completed`/`responsibility_failed`.

**Displayed:** Task Execution Lead stage status and responsibility ID; the
responsibility row becomes `running`; task counts and completed task counts
update from `task_started` and `task_completed`; Current Agent shows the latest
activity and result; Recent Activity shows contract/prompt creation, task
starts, coding-agent invocation, review initiation, and task outcomes.

**Not displayed:** the contract JSON, the generated task prompt, task ownership,
acceptance criteria, or a per-task execution table. A task's `Tasks` count only
changes on explicit `task_completed`; a failed task does not increment it.

**Failures:** `task_failed` makes the task row/text "Task needs changes" and the
reviewer row "changes requested"; `responsibility_failed` marks the
responsibility and execution stage failed. Errors are also written to the logs.

### 5.5 Coding Agent execution

**Triggers:** `agent_started` (Coding Agent), then ReAct events emitted by
`src/coding_agent/display.py`: `thought`, `action`, `observation`,
`action_rejected`, `no_progress`, `thought_failed`, `file_activity`, and
`final`.

**Displayed:** the CODING AGENT panel (status, counters, iteration history,
current/last iteration, grouped Issues & Recovery summary, file changes, final
result); Current Agent (agent, iteration, current activity, last result); Recent
Activity (actions, Python executions, file changes, final status); the Coding
Agent stage row in Workflow.

**Not displayed:** the full ReAct trace, full tool arguments, full observations,
or the final response JSON. Those are preserved in the logs. The final summary
says `Final response delivered as structured JSON; full output is preserved in
the run logs.` when the final output is structured JSON.

**Failures:** failed observations increment `Errors` and create issues; repeated
actions create rejections; no-progress/recovery events create warning issues;
iteration limits and recovery exhaustion produce `STOPPED — MAX ITERATIONS` or
`STOPPED — RECOVERY EXHAUSTED`; an agent failure produces a `FAILED` final
result. These issues are summarised by category in the grouped Issues & Recovery
section, with terminal issues separated and shown first. The Workflow Coding
Agent row becomes failed when its final event is not `completed`.

### 5.6 Task Lead Review

**Triggers:** `review_initiated` from the lead; `review_started`,
`review_approved`, `review_changes_requested`, or `review_failed` from
`src/review/task_lead_reviewer.py`; `repair_started`, `repair_completed`, or
`repair_failed` when a repair cycle runs.

**Displayed:** Task Lead Reviewer stage status; Current Agent activity
(`Reviewing requirement coverage`, `Review approved`, `Changes requested by the
reviewer`, `Review could not be generated`, `Repair started/completed/failed`);
Last result values such as `Coverage complete`, `Changes requested`, or
`Review failed`; Recent Activity messages.

**Not displayed:** the review schema's `review_status` values
(`coverage_complete`/`needs_changes`), criterion rows, deliverable coverage,
`evidence_refs`, `missing_items`, `repair_instructions`, or
`deferred_global_requirements`. These remain in the review JSON artifact and
logs. With no live dashboard, the Task Lead's `_print_standalone()` prints the
summary and missing items; with the dashboard active, it does not.

A `coverage_complete` review means the reviewer accepted the result's reported
requirement coverage. It does not mean the reviewer inspected evidence files,
source code, or numbers. The reviewer is tool-free and receives the
deterministic evidence-validation report as supplied report data; it does not
independently verify the evidence. When that report contains a required
evidence-artifact validation issue, the reviewer treats it as a reported coverage
gap and the deterministic application check also forces `needs_changes`.

**Failures:** `review_failed` marks the reviewer stage failed; `review_changes_requested`
marks the reviewer stage `completed` with detail `changes requested` and shows
the "needs changes" path. Repair events update Current Agent, Recent Activity,
and the CODING AGENT Issues & Recovery section; they do not change the Workflow
reviewer row. Repair failures are shown as activity/issues and can produce an
orchestration error.

### 5.7 Task Finding Summarisation

**Triggers:** `summary_batch_started`, `summary_started`, `summary_generated`,
`summary_saved`, `summary_reused`, `summary_failed`, and
`summary_batch_completed` from `src/synthesis/summarizer.py`; synthesis failures
with `details.stage == "summarization"` are also mapped to this stage.

**Displayed:** Task Finding Summariser stage status/detail; progress text such as
`Summarising task findings: n / m`; Current Agent iteration `n / m findings`;
Current Agent activity (`Generating Markdown summary`, `Saving Markdown summary`,
`Markdown summary generated and saved`, `Markdown summary reused from cache`,
`Task finding summarisation failed`); Last result
`N generated · M reused from cache`; Recent Activity rows such as
`T1 summary generated and saved` and `T1 summary reused from cache`.

**Not displayed:** the finding JSON, the Markdown summary text, or the summary
file path. The summary path appears only in the emitted event details/logs, not
in the dashboard rows.

**Failures:** `summary_failed` marks the summariser stage failed and shows
`Failed · N generated · M reused from cache`; a `synthesis_failed` with
`stage="summarization"` is displayed as a summariser failure rather than a
synthesis-agent failure.

`summary_batch_started` also marks the Execution → Synthesis transition and
triggers the one-time Coding Agent panel reset described in
[Section 4.5](#45-coding-agent-panel). Later summarisation/synthesis events do
not reset the panel again.

### 5.8 Responsibility Synthesis

**Triggers:** `synthesis_summaries_ready`, `synthesis_started`,
`synthesis_report_generated`, `synthesis_saved`, and `synthesis_failed` from
`src/synthesis/synthesizer.py`.

**Displayed:** Responsibility Synthesis Agent stage status/detail; Current Agent
activity (`Task summaries ready; starting responsibility synthesis`,
`Synthesizing findings`, `Synthesis report generated`, `Synthesis report saved`,
`Synthesis failed`); Last result (`Task summaries ready`, `Synthesis in progress`,
`Report generated`, `Report saved`, `Synthesis failed`); Recent Activity messages
including the saved report path.

**Not displayed:** the synthesis report text. The stage detail shows the saved
path (wrapped in the table), and Recent Activity shows
`Synthesis report saved to: <path>`. The report itself is in the synthesis
artifact.

**Failures:** `synthesis_failed` marks the synthesis stage and responsibility
synthesis status failed; the error appears in Recent Activity/logs and is
collected as a synthesis error.

### 5.9 Final pipeline summary

**Triggers:** `run_completed` or `run_failed` from `RunSession.finish()`; for a
full run, `run_end_to_end()` calls `_finish_run()` after writing the run summary.

**Displayed:** the Overview status becomes `COMPLETED`, `INCOMPLETE`, or
`FAILED`; elapsed time freezes; Overall shows a failure/incomplete suffix when
applicable; Current Agent becomes DataMind Orchestrator with the final activity
message; Recent Activity receives the terminal message. The dashboard then stops
and remains visible (non-transient).

**Not displayed:** the contents of `run_summary.json`, the list of synthesis
paths, or the error list beyond the terminal activity message. The CLI prints
the run ID, completion flag, and summary path to stdout, and each error to
stderr, after the session ends. Stage-only commands print their own plain lines
(`Run ID`, `Plan`, `Task plan`, `Executed responsibilities`,
`Synthesis: <path>`), with resolved `Path` values. These CLI values come from
returned stage/run results, not from dashboard events.

## 6. Status, symbols, and colour conventions

### 6.1 Run and stage status labels

| Context | Labels | Notes |
|---|---|---|
| Run status | `RUNNING`, `COMPLETED`, `INCOMPLETE`, `FAILED` | Uppercase in Overview; run starts as `RUNNING` |
| Stage status | `waiting`, `running`, `completed`, `failed`, `skipped` | Lowercase in Workflow |
| Task text | `Task in progress`, `Task completed`, `Task needs changes`, `Task did not pass review` | Current Activity/Last result |
| Review text | `Reviewing requirement coverage`, `Review approved`, `Coverage complete`, `Changes requested`, `Review failed` | The review schema values are not shown verbatim |
| Summary text | `Summarising task findings: n / m`, `Markdown summary generated and saved`, `Markdown summary reused from cache`, `Task finding summarisation failed` | Current Agent |
| Synthesis text | `Synthesizing findings`, `Synthesis report generated`, `Synthesis report saved`, `Synthesis failed` | Current Agent |

### 6.2 Coding Agent status labels

| Label | Source | Symbol |
|---|---|---|
| `WAITING` | No run observed yet | `·` |
| `IDLE` | A run exists but is not active | `·` |
| `RUNNING` | Agent started or an iteration is active; a pending repair also shows RUNNING | `▶` |
| `COMPLETED` | Final status `completed` | `✓` |
| `FAILED` | Final status `failed` or agent failure | `✗` |
| `STOPPED — MAX ITERATIONS` | Final status `max_iterations_reached` | `⚠` |
| `STOPPED — RECOVERY EXHAUSTED` | Final status `recovery_exhausted` | `✗` |

The panel's `STATUS:` line shows the label without a symbol. The symbols above
appear in the `FINAL RESULT` section (`✓ COMPLETED`, `✗ FAILED`,
`⚠ STOPPED — MAX ITERATIONS`, and so on) and in iteration/issue rows.

Iteration block labels in the rendered panel include `COMPLETED`, `FAILED`,
`RECOVERY`, `REJECTED`, `RUNNING`, `WAITING`, `INCOMPLETE`, `STOPPED`, and
`RECOVERY EXHAUSTED`. The current block is identified by the
`CURRENT ITERATION` heading and the `▶` marker; the public `block_state()`
presentation helper additionally reports `CURRENT` or
`CURRENT · <status>` for the current block.

### 6.3 Symbols and icons

| Symbol | Meaning |
|---|---|
| `✓` | Success/completed/resolved |
| `✗` | Failure/error/unresolved terminal issue |
| `⚠` | Warning, stopped, incomplete, iteration limit |
| `⊘` | Rejected action |
| `▶` | Running/current iteration |
| `·` | Waiting/idle/default |
| `+` | File written |
| `~` | File edited |
| `-` | File deleted |
| `•` | File changed (other tool) |
| `↻` | Repair in progress |
| `█` / `░` | Filled/empty progress bar cells |
| `—` | Not available / not applicable |
| `…` | Truncated value |

### 6.4 Colour and style conventions

| Element | Rich style |
|---|---|
| Overview panel border/title | cyan / bold cyan |
| Workflow panel border/title | blue / bold blue |
| Current Agent panel border/title | green / bold green |
| Recent Activity panel border/title | yellow / bold yellow |
| Coding Agent current-run border | bold bright_cyan |
| Completed Coding Agent border | grey50 |
| Failed border | bold red |
| Warning border | yellow |
| Thought heading | bold magenta |
| Action heading | bold blue |
| Successful observation heading | bold green |
| Failed observation heading | bold red |
| Warning text | bold yellow |
| Error text | bold red |
| File events in Recent Activity | cyan |
| Success events in Recent Activity | green |
| Waiting stage | dim |

Colours are Rich style names; whether they appear as ANSI colours depends on the
terminal and Rich console configuration. The `Console(highlight=False)` setting
disables automatic highlighting, not the explicit styles above.

### 6.5 Progress indicators

Progress bars are manually rendered `Text`:

- 18 cells wide; filled with `█`, empty with `░`; followed by a right-aligned
  3-digit percentage, for example `██████████░░░░░░░░  56%`.
- Planning bar: percentage of the three planning stages marked `completed`.
  A failed planning stage is shown as failed but does not count as completed in
  this bar.
- Execution bar: completed task IDs divided by total task IDs when the task plan
  is known; otherwise completed responsibilities divided by total
  responsibilities.
- Synthesis bar: per responsibility, half the score is the completed summary
  fraction (when summary counts are known) and half is the completed synthesis
  report. Before summary counts are known, the report alone is used.
- Overall bar: `(planning_fraction + completed_responsibilities +
  completed_synthesis) / (1 + 2 × number_of_responsibilities)`. The planning
  fraction includes stages marked `failed` or `skipped`, unlike the Planning bar,
  because those stages have been reached.
- When a percentage is unknown, the bar is replaced by status text (`waiting` or
  `waiting for plan`). When Overall is unknown and planning has completed with no
  responsibilities, it shows `No responsibilities were planned` in yellow.
- Percentages are rounded to the nearest integer. Execution and synthesis bars
  can show `0%` while work is in progress if no explicit completion event has
  arrived.

### 6.6 Errors and warnings

| Situation | Terminal representation |
|---|---|
| Run failure | Overview `FAILED`; overall `[failed]` suffix; Current Agent final message; red Recent Activity row |
| Stage failure | Stage status `failed` (bold red); detail message; red activity |
| Coding tool failure | `Errors` counter; `FAILED` block; grouped issue row with `✗`; red activity line |
| Repeated action | `Rejections` counter; `⊘` grouped issue; yellow `REJECTED` block |
| No progress / recovery | Yellow grouped issue/`RECOVERY`; terminal recovery exhaustion uses `✗` and red |
| Thought generation failure | `✗ Thought generation failed` issue; `FAILED` block |
| Review failure | `Review failed` in Current Agent; reviewer stage failed; activity/log |
| Summary failure | Summariser stage failed; `Failed · N generated · M reused from cache`; activity/log |
| Synthesis failure | Synthesis stage failed; `Synthesis failed`; activity/log |
| Dashboard rendering failure | `[DataMind dashboard warning] <type>: <message>` on stderr; dashboard disabled; workflow continues |
| Logging failure | `[DataMind logging warning] <type>: <message>` on stderr; workflow continues |

There is no dedicated error panel or stack-trace panel. Detailed errors and
tracebacks are in the run logs; the dashboard shows statuses and messages.

## 7. Findings and evidence artifact display (current behaviour)

DataMind supports a two-layer findings model: a compact primary finding JSON and
optional detailed evidence artifacts under
`output/runs/<run_id>/evidence/<rid>_<tid>/`. The Rich dashboard **does not
currently have a dedicated Findings or Evidence panel**.

### 7.1 What is not displayed

The current `src/orchestration/display.py` contains no `findings`, `evidence`,
or `artifact` rendering path beyond the generic file-change/activity handling.
In particular, the dashboard does not display:

- the finding JSON path (unless the Coding Agent's file activity happens to show
  it as a changed file);
- the number of evidence artifacts generated;
- artifact IDs, names, formats, columns, record counts, or purposes;
- required versus optional artifact counts;
- evidence validation results (valid, missing, invalid, empty, column mismatch,
  record-count mismatch);
- the reviewer's `coverage_complete`/`needs_changes` status or its criteria;
- whether the summariser or synthesizer loaded evidence files.

The summariser and synthesizer never load evidence-file contents, so there is no
current terminal event that could show evidence-file loading.

**Evidence-validation boundary.** The deterministic validator in
`src/execution/evidence.py` checks structural properties: declared references,
run-contained paths, formats, file existence, non-empty content, required CSV
columns or JSON fields, and record-count consistency. It does not establish
analytical or numerical correctness, does not recompute statistics, and does not
judge whether the analysis conclusion is right. A valid report means the declared
artifacts are structurally acceptable, not that the evidence is scientifically
correct.

### 7.2 Indirect signals that do exist

Some evidence-related information reaches the dashboard indirectly:

| Event | Dashboard effect |
|---|---|
| `file_created` with `details.kind="evidence_validation"` from the lead | Recent Activity row `Created output/runs/<run_id>/reviews/<rid>_<tid>_evidence_validation.json` |
| `warning` from the lead when required evidence validation issues are reported | Current Agent `Current Activity` becomes the warning message (`Task R1/T1 has unresolved required evidence artifact issue(s)`); yellow Recent Activity row |
| Coding Agent writes the finding or evidence file through a tool | `file_activity` may show the path as `Changed: ...`, and the CODING AGENT `FILE CHANGES` section may list it with `+ Written`/`~ Edited`/`- Deleted`/`• Changed`. These are reported tool operations, not independent confirmation that the artifact exists or passed validation. `file_created` activity rows come from lead/pipeline artifacts such as contracts, prompts, reviews, and evidence-validation reports, not from arbitrary Coding Agent writes. |
| Review outcome after evidence problems | Reviewer stage status and Current Agent messages (`Changes requested`, `Review approved`, etc.); task/responsibility status |
| `task_completed` details include `evidence_required_valid` and `evidence_issue_count` | These detail fields are available in the event/logs but are **not** rendered by the dashboard |
| `task_prompt_generated` details include `declared_evidence_artifacts` | This count is available in the event/logs but is **not** rendered by the dashboard |

### 7.3 Scenario behaviour

| Scenario | Current terminal behaviour |
|---|---|
| Finding with no evidence artifacts | No evidence-specific line. If validation runs, the evidence-validation report creation may appear in Recent Activity. Review/summary/synthesis proceed normally. |
| Valid declared evidence artifacts | No dedicated success line or count. The validation report file creation may appear in Recent Activity. Reviewer approval is shown as `Review approved`/`Coverage complete`; `coverage_complete` means accepted reported coverage, not independent evidence verification. |
| Required evidence validation issue reported | The lead emits a `warning`; Current Activity and Recent Activity show `Task R1/T1 has unresolved required evidence artifact issue(s)`. The reviewer is informed that deterministic validation reported a required evidence-artifact issue; deterministic enforcement forces `needs_changes` in that cycle. The reviewer does not inspect the file independently. If repairs do not resolve it, the task shows "Task needs changes" and the reviewer shows "changes requested". Artifact IDs and validation details are in the review artifact, evidence-validation JSON, and logs, not in the dashboard. |
| Optional evidence validation issue reported | The lead does not emit the required-evidence warning (it checks `required_issues` only). The evidence-validation report file creation may be the only terminal signal; details are in the validation JSON/logs. Review may still pass if reported coverage is accepted. |
| Evidence validation report itself | Shown only as a `file_created` activity row when it falls within the last 12 activity entries. |
| Reviewer coverage details | Not shown; only reviewer status/messages. `coverage_complete` is a coverage statement about reported requirements, not independent evidence or analytical verification. The review JSON contains `criteria`, `expected_deliverables`, `missing_items`, `repair_instructions`, and `evidence_refs`. |
| Summariser/synthesizer evidence loading | Never occurs; there is no terminal indication because there is no loading event. |

## 8. Recommended Terminal Display Enhancements

> **Status: proposed. None of the behaviour in this section is implemented in the
> current code.** The examples in this section are labelled
> `Proposed Example — Not Current Behaviour`.

A future dashboard enhancement could add a compact **Findings & Evidence** section
to the CODING AGENT panel, Current Agent panel, or a new panel. The existing
events already carry some of the required data, and a future implementation could
surface it without changing the summariser or synthesizer boundaries.

Recommended information:

- **Finding JSON path** — the compact primary finding file path.
- **Declared evidence artifacts** — contract declarations, with required and
  optional counts.
- **Reported/generated evidence artifacts** — entries the Coding Agent reports in
  the finding's `evidence_artifacts` array and files it reports generating.
- **Validated evidence artifacts** — deterministic structural validation
  results. This does not establish analytical or numerical correctness.
- **Evidence artifact names and paths** — artifact IDs and run-relative paths.
- **Required vs optional counts** — for example `2 required · 1 optional`.
- **Evidence validation result** — checked count, missing count, invalid count,
  and issue kinds.
- **Missing or invalid artifacts** — artifact IDs with reason (missing file,
  empty file, missing columns, format mismatch, record-count mismatch, unsafe
  path).
- **Reviewer coverage status** — `coverage_complete`/`needs_changes` over
  reported requirements. A `coverage_complete` result means accepted reported
  coverage, not independent evidence verification. A required evidence-validation
  issue supplied to the reviewer is reported as a coverage gap.
- **Whether detailed evidence files were loaded by the summariser or
  synthesizer** — in the current architecture this would always be "not loaded";
  a future retrieval feature would need its own event.

The proposed display should distinguish **declared** (contract), **reported or
generated** (Coding Agent finding/result), and **validated** (deterministic
structural validation) artifacts. These are separate facts and should not be
collapsed into one "evidence artifacts" count.

### Proposed example — valid evidence

**Proposed Example — Not Current Behaviour**

Validation in these examples means structural validation only, not analytical
correctness.

```text
╭────────────────────────────── FINDINGS & EVIDENCE — R1 / T1 ───────────────────────────────╮
│ Finding JSON        output/runs/20261101T120000Z_ab12cd34/findings/R1_T1.json              │
│ Declared artifacts  2 · 1 required · 1 optional                                            │
│ Reported/generated  2 · 2 referenced in the finding                                        │
│ Validated           2 structurally valid · 0 missing · 0 invalid                           │
│ Reviewer coverage   coverage_complete — accepted reported coverage only                    │
│ Evidence loaded     no — summariser and synthesizer receive metadata only                  │
│                                                                                            │
│ Artifact      Contract   Reported   Validation                                             │
│ R1_T1_E01     required   yes        ✓ structurally valid — 125,000 rows                    │
│ R1_T1_E02     optional   yes        ✓ structurally valid — 14 rows                         │
╰────────────────────────────────────────────────────────────────────────────────────────────╯
```

### Proposed example — missing required artifact

**Proposed Example — Not Current Behaviour**

```text
╭────────────────────────────── FINDINGS & EVIDENCE — R1 / T1 ───────────────────────────────╮
│ Finding JSON        output/runs/20261101T120000Z_ab12cd34/findings/R1_T1.json              │
│ Declared artifacts  1 · 1 required · 0 optional                                            │
│ Reported/generated  0 · 0 referenced in the finding                                        │
│ Validated           0 checked · 1 required validation issue — missing reference/file       │
│ Reviewer coverage   needs_changes — required evidence validation issue reported            │
│                                                                                            │
│ Artifact      Contract   Reported   Validation                                             │
│ R1_T1_E01     required   no         ✗ missing file                                         │
│   output/runs/.../evidence/R1_T1/group_counts.csv                                          │
╰────────────────────────────────────────────────────────────────────────────────────────────╯
```

### Proposed example — optional artifact failure

**Proposed Example — Not Current Behaviour**

```text
╭────────────────────────────── FINDINGS & EVIDENCE — R1 / T1 ───────────────────────────────╮
│ Declared artifacts  2 · 1 required · 1 optional                                            │
│ Reported/generated  2 · 2 referenced in the finding                                        │
│ Validated           1 required valid · 1 optional issue — empty file                       │
│ Reviewer coverage   coverage_complete — accepted reported coverage; optional issue does    │
│                     not fail required coverage                                             │
│                                                                                            │
│ Artifact      Contract   Reported   Validation                                             │
│ R1_T1_E01     required   yes        ✓ structurally valid — 125,000 rows                    │
│ R1_T1_E02     optional   yes        ⚠ empty file — optional artifact not usable            │
╰────────────────────────────────────────────────────────────────────────────────────────────╯
```

### Implementation note

The current event stream already provides inputs that a future display could
consume:

- `task_prompt_generated.details.declared_evidence_artifacts`
- `task_completed.details.evidence_required_valid`
- `task_completed.details.evidence_issue_count`
- `file_created` with `details.kind="evidence_validation"`
- `warning` details with required evidence validation issues

The Coding Agent's final result also reports `evidence_artifacts` metadata, but
the dashboard does not retain or render it. A future change would need to extend
`DataMindDashboard` state and add a panel/rows; it would not require changing the
summariser or synthesizer, which intentionally do not read evidence contents.

## 9. Terminal output examples

The examples in this section were produced by feeding synthetic `RunEvent`
objects to the actual `DataMindDashboard` renderer at a 120-column width. They
are not captures of a live LLM run, and timestamps/IDs are illustrative. Labels,
symbols, statuses, panel order, and layout come from the current code.

### 9.1 Example A — complete pipeline execution

**Current behaviour — captured from synthetic RunEvent input**

```text
╭───────────────────────────────────────── DataMind — Autonomous Data Science ─────────────────────────────────────────╮
│ Run ID     20261101T120000Z_ab12cd34                                                                                 │
│ Dataset    Titanic                                                                                                   │
│ Status     COMPLETED                                                                                                 │
│ Elapsed    00m 00s                                                                                                   │
│ Planning   ██████████████████ 100%                                                                                   │
│ Execution  ██████████████████ 100%                                                                                   │
│ Synthesis  ██████████████████ 100%                                                                                   │
│ Overall    ██████████████████ 100%                                                                                   │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭────────────────────────────────────────────────────── Workflow ──────────────────────────────────────────────────────╮
│                                                                                                                      │
│   Stage                              Status      Detail                                                              │
│  ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────  │
│   Planning                                                                                                           │
│     Dataset Profiler                 completed   Dataset profile completed                                           │
│     Responsibility Planner           completed   Responsibility plan generated: 1 responsibility                     │
│     Task Planner                     completed   Task plan generated: 1 task across 1 responsibility                 │
│                                                                                                                      │
│   Execution                                                                                                          │
│     Task Execution Lead              completed   R1                                                                  │
│     Coding Agent                     completed   completed                                                           │
│     Task Lead Reviewer               completed   Review approved R1/T1: all required fields reported                 │
│                                                                                                                      │
│   Synthesis                                                                                                          │
│     Task Finding Summariser          completed   Task finding summarisation completed: 1 / 1                         │
│     Responsibility Synthesis Agent   completed   Synthesis report saved to:                                          │
│                                                  warehouse/output/runs/20261101T120000Z_ab12cd34/synthesis/R1_Synt   │
│                                                  hesis.md                                                            │
│                                                                                                                      │
│                                                                                                                      │
│   Responsibility               Name                               Status              Tasks        Synthesis         │
│  ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────  │
│   R1                           Data Understanding                 completed           1/1          completed         │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─────────────────────────────────────────────────── Current Agent ────────────────────────────────────────────────────╮
│ Agent             DataMind Orchestrator                                                                              │
│ Responsibility    —                                                                                                  │
│ Task              —                                                                                                  │
│ Iteration         —                                                                                                  │
│ Current Activity  DataMind run 20261101T120000Z_ab12cd34 completed                                                   │
│ Last result       Completed                                                                                          │
│ Previous Agent    Responsibility Synthesis Agent — Report saved for R1                                               │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭────────────────────────────────────────────────── Recent Activity ───────────────────────────────────────────────────╮
│ 11:47:00  Review approved R1/T1: all required fields reported                                                        │
│ 11:47:00  Created output/runs/20261101T120000Z_ab12cd34/reviews/R1_T1_evidence_validation.json                       │
│ 11:47:00  Created output/runs/20261101T120000Z_ab12cd34/reviews/R1_T1_task_lead_review.json                          │
│ 11:47:00  Task R1/T1 coverage complete                                                                               │
│ 11:47:00  Task Finding Summariser started: R1 — 1 finding                                                            │
│ 11:47:00  T1 summary generated and saved                                                                             │
│ 11:47:00  Task finding summarisation completed: 1 / 1                                                                │
│ 11:47:00  Responsibility Synthesis Agent started for R1                                                              │
│ 11:47:00  Synthesis report generated for R1                                                                          │
│ 11:47:00  Synthesis report saved to: warehouse/output/runs/20261101T120000Z_ab12cd34/synthesis/R1_Synthesis.md       │
│ 11:47:00  Responsibility R1 completed                                                                                │
│ 11:47:00  DataMind run 20261101T120000Z_ab12cd34 completed                                                           │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭──────────────────────────────────────────────────── CODING AGENT ────────────────────────────────────────────────────╮
│ Coding Agent activity will appear here when a task starts.                                                           │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

The Coding Agent panel is in its idle state because the run reached Synthesis:
the Execution → Synthesis transition reset the previous task's panel while the
Overview, Workflow, Current Agent, and Recent Activity panels retained their
state.

After the dashboard stops, `main.py run` prints plain lines:

```text
Run ID: 20261101T120000Z_ab12cd34
Completed: True
Summary: /absolute/path/to/warehouse/output/runs/20261101T120000Z_ab12cd34/run_summary.json
```

Errors are printed to stderr as `Error: <message>`.

### 9.2 Example B — task execution and Coding Agent

**Current behaviour — captured from synthetic RunEvent input**

While the Coding Agent is active, the Current Agent panel and coding panel show
the current run:

```text
╭─────────────────────────────────────────────────── Current Agent ────────────────────────────────────────────────────╮
│ Agent             Coding Agent                                                                                       │
│ Responsibility    R1 — Data Understanding                                                                            │
│ Task              T1                                                                                                 │
│ Iteration         2                                                                                                  │
│ Current Activity  Observed run_code_file: success                                                                    │
│ Last result       Tool succeeded                                                                                     │
│ Previous Agent    Task Planner — Completed                                                                           │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─────────────────────────────────────────────── CODING AGENT — R1 / T1 ───────────────────────────────────────────────╮
│ STATUS: RUNNING                                                                                                      │
│                                                                                                                      │
│ Iterations     2 / 25                                                                                                │
│ Repairs        0                                                                                                     │
│ Errors         0                                                                                                     │
│ Files changed  0                                                                                                     │
│ Rejections     0                                                                                                     │
│                                                                                                                      │
│ RECENT ITERATIONS ────────────────────────────────────────────────────────────────────────────────────────────────── │
│  01    Inspect the dataset schema before calculating survival rates.                       get_file_content       ✓  │
│ ▶02    Run the survival analysis script and write findings.                                run_code_file          ✓  │
│                                                                                                                      │
│ CURRENT ITERATION ────────────────────────────────────────────────────────────────────────────────────────────────── │
│ ITERATION 02                                                                                               COMPLETED │
│                                                                                                                      │
│ THOUGHT                                                                                                              │
│ Run the survival analysis script and write findings.                                                                 │
│                                                                                                                      │
│ ACTION                                                                                                               │
│ run_code_file — src/responsibilities/survival_analysis/pipeline.py                                                   │
│                                                                                                                      │
│ OBSERVATION                                                                                                          │
│ ✓ Exit code: 0                                                                                                       │
│                                                                                                                      │
│ ISSUES & RECOVERY ────────────────────────────────────────────────────────────────────────────────────────────────── │
│                                                                                                                      │
│ ✓ No issues reported                                                                                                 │
│                                                                                                                      │
│ REPAIR ATTEMPTS                                                                           0 / 0                      │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

After the final event, the panel keeps the last iteration and adds the final
result:

```text
│ FINAL RESULT ─────────────────────────────────────────────────────────────────────────────────────────────────────── │
│ ✓ COMPLETED                                                                                                          │
│                                                                                                                      │
│ Iterations                                                   2 / 25                                                  │
│ Files changed                                                2 — 2 written                                           │
│                                                                                                                      │
│ Final response delivered as structured JSON; full output is preserved in the run logs.                               │
```

The Workflow Coding Agent row becomes `completed` with detail `completed` for a
successful final event; a non-completed final event marks it failed.

### 9.3 Example C — task review

**Current behaviour — captured from synthetic RunEvent input**

When the reviewer requests changes, the Workflow row, Current Agent, and Recent
Activity show status and messages only:

```text
│   Execution                                                                                                          │
│     Task Execution Lead                   running       R1                                                           │
│     Coding Agent                          completed     completed                                                    │
│     Task Lead Reviewer                    completed     changes requested                                            │
...
╭─────────────────────────────────────────────────── Current Agent ────────────────────────────────────────────────────╮
│ Agent             Task Lead Reviewer                                                                                 │
│ Responsibility    R1 — Data Understanding                                                                            │
│ Task              T1                                                                                                 │
│ Iteration         —                                                                                                  │
│ Current Activity  Changes requested by the reviewer                                                                  │
│ Last result       Changes requested                                                                                  │
│ Previous Agent    Coding Agent — Completed                                                                           │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭────────────────────────────────────────────────── Recent Activity ───────────────────────────────────────────────────╮
│ 11:47:00 Coding Agent finished: completed                                                                            │
│ 11:47:00 Review requested changes for R1/T1 after 0 repair attempt(s)                                                │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

On approval, the current activity becomes `Review approved` and the last result
becomes `Coverage complete`; the reviewer stage detail contains the approval
message.

**Not shown:** criterion-by-criterion coverage, `expected_deliverables`,
`missing_items`, `repair_instructions`, `deferred_global_requirements`, or
`evidence_refs`. Those are in the review JSON artifact and logs. In a
non-dashboard session, the Task Lead prints the approval/needs-changes summary
and missing items as plain text.

### 9.4 Example D — evidence validation

**Current behaviour — captured from synthetic RunEvent input**

There is no evidence panel. A required evidence validation issue appears only as
a warning message in Current Agent and Recent Activity, plus the report file
creation:

```text
╭─────────────────────────────────────────────────── Current Agent ────────────────────────────────────────────────────╮
│ Agent             Task Execution Lead                                                                                │
│ Responsibility    R1 — Data Understanding                                                                            │
│ Task              T1                                                                                                 │
│ Iteration         —                                                                                                  │
│ Current Activity  Task R1/T1 has unresolved required evidence artifact issue(s)                                      │
│ Last result       Changes requested                                                                                  │
│ Previous Agent    Task Lead Reviewer — Changes requested for R1/T1                                                   │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭────────────────────────────────────────────────── Recent Activity ───────────────────────────────────────────────────╮
│ 11:47:00 Review requested changes for R1/T1 after 0 repair attempt(s)                                                │
│ 11:47:00 Created output/runs/20261101T120000Z_ab12cd34/reviews/R1_T1_evidence_validation.json                        │
│ 11:47:00 Task R1/T1 has unresolved required evidence artifact issue(s)                                               │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

The warning message names the task but not artifact IDs, paths, or counts. Those
are in the evidence-validation JSON and logs. Ordinary optional artifact issues
(missing file, metadata, format, columns, record count) do not produce this
warning and may leave only the validation-report file-creation row; path-safety
violations on any reference are escalated to required issues by the
deterministic validator.

**Proposed behaviour:** see the `Proposed Example — Not Current Behaviour`
examples in [Section 8](#8-recommended-terminal-display-enhancements).

### 9.5 Example E — task summarisation

**Current behaviour — captured from synthetic RunEvent input**

After all summaries are written, the Workflow and Current Agent show counts, not
summary text:

```text
│   Synthesis                                                                                                          │
│     Task Finding Summariser               completed     Task finding summarisation completed: 1 / 1                  │
│     Responsibility Synthesis Agent        waiting       Task summaries ready                                         │
...
╭─────────────────────────────────────────────────── Current Agent ────────────────────────────────────────────────────╮
│ Agent             Task Finding Summariser                                                                            │
│ Responsibility    R1 — Data Understanding                                                                            │
│ Task              —                                                                                                  │
│ Iteration         1 / 1 findings                                                                                     │
│ Current Activity  Task finding summarisation completed                                                               │
│ Last result       1 generated · 0 reused from cache                                                                  │
│ Previous Agent    Task Lead Reviewer — Approved R1/T1                                                                │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

During summarisation the stage detail reads
`Summarising task findings: n / m`; while processing one finding, the Current
Agent task row includes the summary task description. Recent Activity shows
`T1 summary generated and saved` or `T1 summary reused from cache`. The Markdown
summary text and summary file path are not shown.

### 9.6 Example F — responsibility synthesis

**Current behaviour — captured from synthetic RunEvent input**

After the synthesis report is saved, the Workflow row and Current Agent report
status and the saved path; the report text is not shown:

```text
│   Synthesis                                                                                                          │
│     Task Finding Summariser          completed   Task finding summarisation completed: 1 / 1                         │
│     Responsibility Synthesis Agent   completed   Synthesis report saved to:                                          │
│                                                  warehouse/output/runs/20261101T120000Z_ab12cd34/synthesis/R1_Synt   │
│                                                  hesis.md                                                            │
...
╭─────────────────────────────────────────────────── Current Agent ────────────────────────────────────────────────────╮
│ Agent             Responsibility Synthesis Agent                                                                     │
│ Responsibility    R1 — Data Understanding                                                                            │
│ Task              —                                                                                                  │
│ Iteration         —                                                                                                  │
│ Current Activity  Synthesis report saved                                                                             │
│ Last result       Report saved                                                                                       │
│ Previous Agent    Task Finding Summariser — Completed 1 / 1                                                          │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭────────────────────────────────────────────────── Recent Activity ───────────────────────────────────────────────────╮
│ 11:47:00 Task finding summarisation completed: 1 / 1                                                                 │
│ 11:47:00 Responsibility Synthesis Agent started for R1                                                               │
│ 11:47:00 Synthesis report generated for R1                                                                           │
│ 11:47:00 Synthesis report saved to: warehouse/output/runs/20261101T120000Z_ab12cd34/synthesis/R1_Synthesis.md        │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

### 9.7 Example G — failed execution

**Current behaviour — captured from synthetic RunEvent input**

A failed run changes the run status, progress suffixes, workflow statuses, and
Current Agent message. The Coding Agent panel keeps its grouped issue summary
and final result:

```text
╭───────────────────────────────────────── DataMind — Autonomous Data Science ─────────────────────────────────────────╮
│ Run ID     20261101T120000Z_ab12cd34                                                                                 │
│ Dataset    Titanic                                                                                                   │
│ Status     FAILED                                                                                                    │
│ Elapsed    00m 00s                                                                                                   │
│ Planning   ██████████████████ 100%                                                                                   │
│ Execution  ░░░░░░░░░░░░░░░░░░   0%  [failed]                                                                         │
│ Synthesis  ░░░░░░░░░░░░░░░░░░   0%                                                                                   │
│ Overall    ██████░░░░░░░░░░░░  33%  [failed]                                                                         │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
...
│   Execution                                                                                                          │
│     Task Execution Lead                   failed        R1                                                           │
│     Coding Agent                          failed        max_iterations_reached                                       │
│     Task Lead Reviewer                    completed     changes requested                                            │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─────────────────────────────────────────────────── Current Agent ────────────────────────────────────────────────────╮
│ Agent             DataMind Orchestrator                                                                              │
│ Responsibility    —                                                                                                  │
│ Task              —                                                                                                  │
│ Iteration         —                                                                                                  │
│ Current Activity  DataMind run 20261101T120000Z_ab12cd34 finished with 1 error(s)                                    │
│ Last result       Failed                                                                                             │
│ Previous Agent    Task Lead Reviewer — Changes requested for R1/T1                                                   │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─────────────────────────────────────────────── CODING AGENT — R1 / T1 ───────────────────────────────────────────────╮
│ STATUS: STOPPED — MAX ITERATIONS                                                                                     │
│                                                                                                                      │
│ Iterations     25 / 25                                                                                               │
│ Repairs        0                                                                                                     │
│ Errors         0                                                                                                     │
│ Files changed  2                                                                                                     │
│ Rejections     0                                                                                                     │
│                                                                                                                      │
│ ISSUES & RECOVERY ────────────────────────────────────────────────────────────────────────────────────────────────── │
│                                                                                                                      │
│ ⚠ Iteration limit reached                                                  1 occurrence · Terminal — iteration limit │
│   Iteration limit reached (25 / 25).                                                                                 │
│                                                                                                                      │
│ REPAIR ATTEMPTS                                                                           0 / 0                      │
│                                                                                                                      │
│ FINAL RESULT ─────────────────────────────────────────────────────────────────────────────────────────────────────── │
│ ⚠ STOPPED — MAX ITERATIONS                                                                                           │
│                                                                                                                      │
│ Iterations                                                   25 / 25                                                 │
│ Files changed                                                2 — 2 written                                           │
│                                                                                                                      │
│ Iteration limit reached (25 / 25).                                                                                   │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
```

The CLI prints the final plain lines and errors:

```text
Run ID: 20261101T120000Z_ab12cd34
Completed: False
Summary: /absolute/path/to/warehouse/output/runs/20261101T120000Z_ab12cd34/run_summary.json
Error: R1/T1: review coverage incomplete
```

### 9.8 Example H — grouped Issues & Recovery

These are section excerpts from the CODING AGENT panel, generated by the current
renderer from synthetic `RunEvent` input.

**Current behaviour — captured from synthetic RunEvent input**

Active execution with resolved and unresolved occurrences of the same category:

```text
ISSUES & RECOVERY ──────────────────────────────────────────────────────────────────────────────────────────────────────

⊘ Duplicate action rejected                                                                   2 occurrences · Unresolved
  get_file_info: Repeated get_file_info call.
  Recovery 1/2
✓ Duplicate action rejected                                                                    12 occurrences · Resolved

REPAIR ATTEMPTS                                                                          1 / 2 completed · 1 in progress
```

**Current behaviour — captured from synthetic RunEvent input**

Successful completion with all issues recovered:

```text
ISSUES & RECOVERY ──────────────────────────────────────────────────────────────────────────────────────────────────────

✓ Duplicate action rejected                                                                    14 occurrences · Resolved
✓ Execution error                                                                    1 occurrence · Resolved
✓ No progress detected                                                              1 occurrence · Resolved

REPAIR ATTEMPTS                                                                                 2 / 2 completed

✓ All reported issues recovered
```

**Current behaviour — captured from synthetic RunEvent input**

No issues reported:

```text
ISSUES & RECOVERY ──────────────────────────────────────────────────────────────────────────────────────────────────────

✓ No issues reported

REPAIR ATTEMPTS                                                                                                 0 / 0
```

## 10. Terminal output reference

| Workflow Stage | Display Component | Information Displayed | Source Module |
|---|---|---|---|
| Dataset profiling | Workflow stage row; Current Agent; Recent Activity | Dataset Profiler waiting/running/completed; loading and `rows × columns` messages; no profile table | `src/orchestration/pipeline.py`, `src/planning/graph.py`, `src/orchestration/display.py` |
| Responsibility planning | Workflow stage row; responsibility table; Current Agent | Planner status/message; responsibility IDs/names; no objective or description text | `src/planning/graph.py`, `src/orchestration/display.py` |
| Task planning | Workflow stage row; responsibility table task counts | Planner status/message; per-responsibility task IDs/counts; no task questions or coverage | `src/orchestration/pipeline.py`, `src/orchestration/display.py` |
| Task execution | Workflow Task Execution Lead row; responsibility table; Current Agent; Recent Activity | Responsibility/task starts, contract/prompt creation, task completion/failure, responsibility status | `src/execution/lead.py`, `src/orchestration/display.py` |
| Coding Agent | CODING AGENT panel; Current Agent; Recent Activity; Workflow Coding Agent row | Status, iterations, repairs, errors, rejections, files, current/last iteration, thought/action/observation, grouped Issues & Recovery summary, final result; panel resets to idle at the Execution → Synthesis transition | `src/coding_agent/display.py`, `src/coding_agent/agent.py`, `src/orchestration/display.py` |
| Task Lead Review | Workflow Task Lead Reviewer row; Current Agent; Recent Activity | Review started/approved/changes/failed, repair started/completed/failed, approval or changes text; no criteria table | `src/review/task_lead_reviewer.py`, `src/orchestration/display.py` |
| Task Finding Summarisation | Workflow Task Finding Summariser row; Current Agent; Recent Activity | `n / m` progress, generated/reused counts, current summary task description, saved/reused/failed messages; no summary text; `summary_batch_started` triggers the one-time Coding Agent panel reset | `src/synthesis/summarizer.py`, `src/orchestration/display.py` |
| Responsibility Synthesis | Workflow Responsibility Synthesis Agent row; Current Agent; Recent Activity | Started/generated/saved/failed, report path in stage detail, status messages; no report text | `src/synthesis/synthesizer.py`, `src/orchestration/display.py` |
| Final pipeline summary | Overview; Current Agent; Recent Activity; plain CLI output | Run status, elapsed, overall progress, final message; CLI run ID/completion/summary path/errors | `src/orchestration/display.py` (`RunSession.finish`), `main.py` |
| Findings and evidence artifacts | No dedicated component | Indirect file-change rows, evidence-validation report creation, required-evidence warning; no counts, paths list, or validation details | `src/orchestration/display.py` (no evidence rendering), `src/execution/lead.py` (events) |

## 11. Source map for changing the display

| Concern | Primary location |
|---|---|
| Dashboard state and event handling | `DataMindDashboard.handle_event`, `_update_*` methods in `src/orchestration/display.py` |
| Overview panel | `_overview_panel`, `_progress_renderable` |
| Workflow/stage/responsibility panels | `_stage_table`, `_responsibility_table`, `_update_stages`, `_update_responsibilities` |
| Current Agent panel | `_current_agent_panel`, `_update_agent` |
| Recent Activity panel | `_recent_activity_panel`, `_activity_description`, `_activity_style` |
| Coding Agent panel | `_react_panel`, `_coding_panel_body`, `_coding_*` helpers, `_coding_issue_groups`, `_coding_issue_group_*`, `_coding_repair_summary`, `_update_react_history`, `_update_coding_monitoring` |
| Dashboard lifecycle | `DataMindDashboard.start/stop`, `_maybe_reset_coding_panel_for_synthesis`, `_reset_coding_panel_for_synthesis`, `RunSession`, `run_session` |
| Event schema/reporting | `src/events.py` |
| Run logs | `src/orchestration/logging.py` |
| Stage orchestration and session entry points | `src/orchestration/pipeline.py` |
| Standalone Coding Agent panels | `src/coding_agent/display.py` |
| Plain CLI output | `main.py` |
| Display tests | `tests/test_observability.py` (`DashboardTests`, `CodingAgentEventTests`, `PipelineObservabilityTests`) |

## 12. Verification notes

- The current implementation supports a single persistent `Live` dashboard with
  five stacked panels. It is not a per-agent panel layout; the Coding Agent is the
  only agent with a dedicated detailed panel.
- The dashboard is event-driven and read-only. It does not call agents, write
  artifacts, or alter execution state.
- This document covers current behaviour and separates proposed enhancements in
  Section 8. The proposed examples are explicitly labelled
  `Proposed Example — Not Current Behaviour`.
- The terminal examples were produced with the actual `DataMindDashboard` code
  using synthetic `RunEvent` objects and a non-color, 120-column `Console`. They
  preserve the source labels, statuses, symbols, and panel layout, but they are
  not live API-run captures.
- The Coding Agent panel reset is display-only and task-scoped: it happens once
  at the Execution → Synthesis transition and leaves the other panels intact.
  Dashboard tests cover the reset, the once-per-transition guard, retained panel
  state, and a clean subsequent task.
- The grouped Issues & Recovery presentation is derived from existing
  `coding_issues` and `coding_repairs` state. Tests cover category grouping,
  resolved/unresolved separation, occurrence counts, terminal visibility,
  aggregate repairs, no-issue/all-recovered states, and retention of the full
  underlying issue state.
- Live TTY auto-refresh, terminal-specific ANSI colours, Unicode cell widths, and
  real-time event timing were not exercised in a real terminal during this
  documentation pass. The non-interactive rendering path and the event-to-panel
  state transitions were verified from source and synthetic rendering.
- The current display has no dedicated findings/evidence artifact panel. The
  indirect signals and the proposed enhancement are documented in Section 7 and
  Section 8.

## 13. Document maintenance

The source code is authoritative. Update this document when panel layout, event
names or payloads, status labels, progress calculations, CLI output, or
evidence-display behaviour changes. In particular, update the event reference in
Section 2.6 and the workflow reference in Section 10 whenever
`src/orchestration/display.py` or the event emitters change. If labels or layout
change, regenerate the synthetic examples from the current renderer. Do not
present synthetic examples as live-run captures, and keep proposed enhancements
in Section 8 clearly labelled as proposed.
