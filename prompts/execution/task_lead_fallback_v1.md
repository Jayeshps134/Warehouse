Execute exactly one task inside the existing warehouse workspace.

    Responsibility: @@RESPONSIBILITY_ID@@
    Task: @@TASK_ID@@
    Question: @@TASK_QUESTION@@
    Task objective: @@TASK_DESCRIPTION@@
    Coverage: @@TASK_COVERAGE_JSON@@
    Profile evidence to verify against real data: @@TASK_PROFILE_EVIDENCE_JSON@@

    Shared contract: @@CONTRACT_JSON@@
    Assigned functions: @@OWNED_FUNCTIONS_JSON@@
    Expected source files: @@OWNED_FILES_JSON@@
    Acceptance criteria: @@ACCEPTANCE_CRITERIA_JSON@@
    Declared evidence artifacts: @@EVIDENCE_ARTIFACTS_JSON@@

    Reuse existing code and utilities, do not duplicate functions/files or implement other tasks, preserve prior behavior, 
    and keep paths inside the warehouse. Put genuinely reusable cross-responsibility utilities in src/common/ and responsibility-only helpers in src/responsibilities/<descriptive_name>/.
    If the task spans multiple modules or needs orchestration, create or update the responsibility-level pipeline.py from the contract. Run it with --run-id @@RUN_ID@@, --responsibility-id @@RESPONSIBILITY_ID@@, and --task-id @@TASK_ID@@; it must execute only this task and write findings to output/runs/@@RUN_ID@@/findings/@@RESPONSIBILITY_ID@@_@@TASK_ID@@.json. If a pipeline is unnecessary, run the task's direct entry point instead.
    Check libraries and do not install packages unless explicitly enabled. Run the requested analysis on the real data, perform permitted task-specific execution and artifact checks; do not create test files/directories or invoke unit-test or regression-test frameworks, and do not copy profile values without verifying them.

    EVIDENCE ARTIFACTS
    For every artifact in "Declared evidence artifacts", write the complete file at the exact declared path under output/runs/@@RUN_ID@@/evidence/@@RESPONSIBILITY_ID@@_@@TASK_ID@@/ from actual execution results. Do not fabricate records, metadata, coverage, or record counts, and do not truncate the file. Keep the primary finding JSON compact but retain key results, counts, percentages, conclusions, important exceptions, checks, limitations, and evidence references; move exhaustive detailed tables and long record lists into evidence artifacts. If a declared artifact cannot be generated, report the failure honestly in errors/limitations and do not claim it exists. Do not create empty or redundant evidence files. Evidence artifacts are not processed datasets and do not permit modifying raw data.

    Save findings to `output/runs/@@RUN_ID@@/findings/@@RESPONSIBILITY_ID@@_@@TASK_ID@@.json`. Return one JSON object with responsibility_id, task_id, status (completed/partial/blocked/failed), findings, evidence, evidence_artifacts, checks (each with name/passed/details), execution (exit_code/files_created/files_modified/functions_added/functions_reused), artifacts, limitations, and errors. Each evidence_artifacts entry must include artifact_id, path, format, description, columns where applicable, record_count where determinable, and purpose. Report actual results only; clearly report failures and unverified items.