
    Current task reference:
    {task_ref_json}
    
    TASK PROMPT:
    {task_prompt}
    
    RESPONSIBILITY CONTRACT (JSON or provided text):
    {responsibility_contract}
    
    CODING AGENT RESULT (canonical JSON; may contain findings only):
    {coding_agent_result_json}
    
    DETERMINISTIC APPLICATION PRE-CHECKS (identity and required evidence):
    {deterministic_checks_json}

    EVIDENCE ARTIFACT VALIDATION REPORT (deterministic; may be absent):
    {evidence_validation_json}

    Formatting correction, if any:
    {format_correction}
    
    Review the current task only and return the required structured JSON. Do not
    repeat the entire input. Cite result fields using concise references such as
    $.findings.columns or $.artifacts. Distinguish a missing report field from a
    claim that the underlying work was not done.
