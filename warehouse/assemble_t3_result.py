"""Assemble and verify T3 result: load finding JSON, verify evidence CSVs, check for leftover scripts."""
import json, os, csv

FINDING = "output/runs/spotify_plan_01/findings/R6_T3.json"
E01 = "output/runs/spotify_plan_01/evidence/R6_T3/audio_anomaly_scores.csv"
E02 = "output/runs/spotify_plan_01/evidence/R6_T3/flagged_song_audio_platform_comparison.csv"

with open(FINDING) as f:
    finding = json.load(f)

psc = finding.get("per_song_conclusions", [])
print("per_song_conclusions count:", len(psc))
if psc:
    print("keys:", sorted(psc[0].keys()))
    concl_vals = set(p.get("conclusion") for p in psc)
    print("conclusion values:", concl_vals)
    missing_fields = [i for i,p in enumerate(psc) if not all(k in p for k in ("track_name","artist","anomaly_score","driver_summary","conclusion","rationale"))]
    print("entries missing required fields:", len(missing_fields))

for path, req in [
    (E01, ["track_name","artist","anomaly_score","anomaly_flag","key_missing","mode_missing","audio_features_used"]),
    (E02, ["track_name","artist","audio_feature","flagged_value","rest_median","rest_iqr","streams","spotify_playlists","apple_playlists","deezer_charts","shazam_charts"]),
]:
    exists = os.path.exists(path)
    print(path, "exists:", exists)
    if exists:
        with open(path, newline="") as f:
            r = csv.reader(f)
            header = next(r)
            nrows = sum(1 for _ in r)
        print("  header:", header)
        print("  missing required cols:", [c for c in req if c not in header])
        print("  data rows:", nrows)

# check for leftover helper/test scripts
for fn in os.listdir("."):
    if fn.endswith(".py") and ("verify" in fn or "extract" in fn or "assemble" in fn or "tmp" in fn):
        print("LEFTOVER SCRIPT:", fn)
print("done")
