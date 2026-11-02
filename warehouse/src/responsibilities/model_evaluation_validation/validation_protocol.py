"""Consistent validation protocol shared by R8 tasks T1, T2, and T4.

Provides a fixed-seed repeated K-fold cross-validation splitter and an optional
held-out test split. Group-aware splits are exposed for reuse by T3 (leakage /
subgroup work) but are not used by T1.

With ~953 rows, 5-fold repeated CV (3 repeats) gives ~190 validation rows per
fold, which is adequate for stable metric estimates while keeping every row in
validation multiple times.
"""
from __future__ import annotations

from typing import Iterator, List, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, KFold, RepeatedKFold, train_test_split

RANDOM_STATE = 42
N_SPLITS = 5
N_REPEATS = 3
TEST_SIZE = 0.2


def make_repeated_cv(n_splits: int = N_SPLITS, n_repeats: int = N_REPEATS,
                     random_state: int = RANDOM_STATE) -> RepeatedKFold:
    """Repeated K-fold CV splitter with a fixed seed for reproducibility."""
    return RepeatedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=random_state)


def iter_repeated_cv_splits(n_rows: int, n_splits: int = N_SPLITS,
                            n_repeats: int = N_REPEATS,
                            random_state: int = RANDOM_STATE) -> Iterator[Tuple[int, int, np.ndarray, np.ndarray]]:
    """Yield (repeat_index, fold_index, train_idx, test_idx) deterministically."""
    cv = make_repeated_cv(n_splits=n_splits, n_repeats=n_repeats, random_state=random_state)
    X = np.zeros((n_rows, 1))
    for i, (tr, te) in enumerate(cv.split(X)):
        repeat_index = i // n_splits
        fold_index = i % n_splits
        yield repeat_index, fold_index, tr, te


def make_held_out_split(n_rows: int, test_size: float = TEST_SIZE,
                        random_state: int = RANDOM_STATE) -> Tuple[np.ndarray, np.ndarray]:
    """Single deterministic held-out test split (indices)."""
    idx = np.arange(n_rows)
    tr, te = train_test_split(idx, test_size=test_size, random_state=random_state)
    return tr, te


def iter_group_cv_splits(groups, n_splits: int = N_SPLITS) -> Iterator[Tuple[int, np.ndarray, np.ndarray]]:
    """Group-aware K-fold splits (exposed for reuse by T3; unused by T1)."""
    groups = np.asarray(groups)
    gkf = GroupKFold(n_splits=n_splits)
    X = np.zeros((len(groups), 1))
    for i, (tr, te) in enumerate(gkf.split(X, groups=groups)):
        yield i, tr, te


def protocol_description() -> dict:
    return {
        "protocol": "repeated_k_fold_cross_validation",
        "n_splits": N_SPLITS,
        "n_repeats": N_REPEATS,
        "random_state": RANDOM_STATE,
        "total_folds": N_SPLITS * N_REPEATS,
        "held_out_test_size": TEST_SIZE,
        "rationale": (
            "Modest sample (~953 rows): 5-fold repeated 3x yields ~190 validation rows per "
            "fold and 15 fold-level metric values per model for variability estimation, "
            "while every row is validated multiple times."
        ),
    }
