"""Task-specific verification/extraction for R6 T2 deliverables."""
import csv
import json
import os

FINDINGS = "output/runs/spotify_plan_01/findings/R6_T2.json"
E01 = "output/runs/spotify_plan_01/evidence/R6_T2/artist_level_summary.csv"
E02 = "output/runs/spotify_plan_01/evidence/R6_T2/flagged_artist_drivers.csv"

E01_COLS = ["artist_string","song_count","median_streams","total_streams","spotify_playlists_sum","spotify_charts_sum","apple_playlists_sum","apple_charts_sum","deezer_charts_sum","shazam_charts_sum","catalog_size_flag","performance_flag"]
E02_COLS = ["artist_string","flag_type","top_song_share_of_total_streams","song_count","naming_artifact_note"]

out = {}

for path, cols, key in [(E01, E01_COLS, "E01"), (E02, E02_COLS, "E02")]:
    exists = os.path.exists(path)
    info = {"exists": exists, "path": path}
    if exists:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, [])
            rows = list(reader)
        info["header"] = header
        info["columns_match"] = header == cols
        info["missing_cols"] = [c for c in cols if c not in header]
        info["n_data_rows"] = len(rows)
        info["non_empty"] = len(rows) > 0
    out[key] = info

with open(FINDINGS, encoding="utf-8") as f:
    fj = json.load(f)

out["findings_keys"] = list(fj.keys())
for k in ["flagged_artists", "driver_classifications", "ambiguous_naming_cases"]:
    v = fj.get(k)
    out[k + "_type"] = type(v).__name__
    if isinstance(v, list):
        out[k + "_len"] = len(v)
        out[k + "_sample"] = v[:2]
    else:
        out[k + "_value"] = v

out["n_distinct_artist_strings"] = fj.get("dataset", {}).get("n_distinct_artist_strings")
out["multi_artist_records"] = fj.get("multi_artist_records")
out["n_flagged_artists"] = fj.get("n_flagged_artists")
out["conclusion"] = fj.get("conclusion")
out["flag_rule"] = fj.get("flag_rule")
out["parsing_summary"] = fj.get("parsing_summary")
out["evidence_artifacts_in_findings"] = fj.get("evidence_artifacts")
out["limitations"] = fj.get("limitations")

print(json.dumps(out, indent=2, default=str))
