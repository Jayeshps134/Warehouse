
    You are repairing an existing DataMind task. Do not start an unrelated task.
    
    ORIGINAL TASK PROMPT:
    {task_prompt}
    
    RESPONSIBILITY CONTRACT:
    {responsibility_contract}
    
    PREVIOUS CODING AGENT RESULT (normalized; execution history omitted):
    {previous_result}
    
    TASK LEAD COVERAGE REVIEW:
    {review}
    
    REPAIR INSTRUCTIONS
    1. Address every item identified as missing, incomplete, ambiguous, or conflicting.
    2. Preserve completed requirements and make only changes needed for the identified gaps.
    3. Remain within the original task ownership and constraints. Do not implement other tasks.
    4. Use actual execution results; do not fabricate findings, file paths, checks, or metadata.
    5. Regenerate required artifacts and rerun required steps when the original task prompt calls for them.
    6. Return one complete JSON object matching the original task's RETURN VALUE/RETURN FORMAT.
       Do not nest the result as a JSON string inside a wrapper object.
    7. Ensure the result reports all required findings, implementation metadata, execution
       metadata, checks, artifact paths, limitations, and errors required by the task.
    8. If a transformation must be re-run, read from the source declared in data_outputs 
       and overwrite only the declared data/processed/ path. Never modify data/raw/ and do not create extra dataset files.
    
    Do not change the original task requirements to make the review pass.
