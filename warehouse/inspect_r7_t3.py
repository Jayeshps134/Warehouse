"""Temporary inspection: load R7 analysis frame and report columns/dtypes/missingness."""
import json
from src.responsibilities.predictive_modeling.data_loader import (
    load_analysis_frame, get_predictor_registry, get_candidate_predictor_columns,
)

df = load_analysis_frame()
print("shape", df.shape)
print("columns", list(df.columns))
print("dtypes", {c: str(t) for c, t in df.dtypes.items()})
print("missing", {c: int(df[c].isna().sum()) for c in df.columns if df[c].isna().sum() > 0})
print("registry", json.dumps(get_predictor_registry(), indent=1))
print("candidate_cols", get_candidate_predictor_columns(df))
print("streams_dtype", df["streams"].dtype, "unique", df["streams"].nunique(), "missing", int(df["streams"].isna().sum()))
