"""Prompt discovery and loading for DataMind.

Prompts are package resources, so loading is independent of the current working
directory and works from PyCharm, the terminal, and notebooks.
"""

from __future__ import annotations

from functools import lru_cache
from importlib.resources import files
from pathlib import PurePosixPath

RESPONSIBILITY_PLANNER_V2 = "planning/responsibility_planner_v2.md"
TASK_PLANNER_V2 = "planning/task_planner_v2.md"


@lru_cache(maxsize=None)
def load_prompt(relative_path: str) -> str:
    """Read a UTF-8 prompt from ``src/prompts`` or a subdirectory.

    Rejects absolute paths and parent traversal. Raises ``FileNotFoundError``
    for missing prompts and ``ValueError`` for empty prompts.
    """
    normalized = str(relative_path).strip().replace("\\", "/")
    path = PurePosixPath(normalized)
    if not normalized or path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Unsafe prompt path: {relative_path!r}")

    resource = files(__package__).joinpath(*path.parts)
    try:
        text = resource.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Prompt not found: {relative_path}") from exc
    if not text.strip():
        raise ValueError(f"Prompt is empty: {relative_path}")
    return text
