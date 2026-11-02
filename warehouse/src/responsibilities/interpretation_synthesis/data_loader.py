"""Responsibility-local shared data loader for R9 interpretation and synthesis.

Resolves workspace-relative paths for a run's findings and evidence
directories, reads upstream findings JSON files and evidence artifacts, and
exposes typed accessors. All R9 task modules reuse this loader; loading logic
is not duplicated elsewhere.

Paths are always workspace-relative (never absolute, never '..'). Raw data is
read only through the existing R1 loader (read-only); this module never writes
to data/raw/.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

RUNS_ROOT = "output/runs"
RAW_DATA_PATH = "data/raw/spotify-songs-2023.csv"


def run_dir(run_id: str) -> str:
    """Return the workspace-relative directory for a run."""
    return os.path.join(RUNS_ROOT, run_id)


def findings_dir(run_id: str) -> str:
    """Return the workspace-relative findings directory for a run."""
    return os.path.join(run_dir(run_id), "findings")


def evidence_dir(run_id: str, responsibility_id: str, task_id: str) -> str:
    """Return the workspace-relative evidence directory for a task."""
    return os.path.join(run_dir(run_id), "evidence", f"{responsibility_id}_{task_id}")


def findings_path(run_id: str, responsibility_id: str, task_id: str) -> str:
    """Return the workspace-relative findings JSON path for a task."""
    return os.path.join(findings_dir(run_id), f"{responsibility_id}_{task_id}.json")


def ensure_dir(path: str) -> str:
    """Create a workspace-relative directory (and parents) if missing."""
    os.makedirs(path, exist_ok=True)
    return path


def read_json(path: str) -> Optional[Dict[str, Any]]:
    """Read a JSON file; return None if it does not exist or cannot be parsed."""
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return None


def write_json(path: str, payload: Dict[str, Any]) -> str:
    """Write a JSON payload to a workspace-relative path (creating parents)."""
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
    return path


def list_findings(run_id: str) -> List[str]:
    """List workspace-relative paths of all findings JSON files for a run."""
    directory = findings_dir(run_id)
    if not os.path.isdir(directory):
        return []
    out = []
    for name in sorted(os.listdir(directory)):
        if name.endswith(".json"):
            out.append(os.path.join(directory, name))
    return out


def load_findings_by_task(run_id: str, responsibility_id: str, task_id: str) -> Optional[Dict[str, Any]]:
    """Load a specific upstream findings JSON, or None if unavailable."""
    return read_json(findings_path(run_id, responsibility_id, task_id))


def load_upstream_findings(run_id: str, responsibility_id: str) -> Dict[str, Dict[str, Any]]:
    """Load all available findings JSONs for an upstream responsibility.

    Returns a mapping of task_id -> findings dict for every task file that
exists and parses. Missing tasks are simply absent (never fabricated).
    """
    out: Dict[str, Dict[str, Any]] = {}
    prefix = f"{responsibility_id}_"
    for path in list_findings(run_id):
        name = os.path.basename(path)
        if not name.startswith(prefix):
            continue
        task_id = name[len(prefix):-len(".json")]
        payload = read_json(path)
        if payload is not None:
            out[task_id] = payload
    return out


def load_evidence_csv(path: str):
    """Read an evidence CSV into a pandas DataFrame; None if unavailable."""
    import pandas as pd

    if not os.path.isfile(path):
        return None
    try:
        return pd.read_csv(path)
    except (OSError, ValueError):
        return None


def load_raw_songs_columns(columns: List[str]):
    """Read only the requested columns from the raw Spotify songs CSV.

    Uses the existing R1 loader for consistent decoding behavior, then
    restricts to the requested columns. Read-only; never modifies raw data.
    """
    from src.responsibilities.dataset_quality_profiling.data_loader import load_spotify_songs

    df = load_spotify_songs(RAW_DATA_PATH)
    present = [c for c in columns if c in df.columns]
    return df[present].copy()
