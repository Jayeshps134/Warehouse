"""Task-specific extraction/verification for R6 T2 repair: reads findings JSON and evidence CSVs, verifies structure, and writes a compact summary plus full lists to extract_t2_out.json."""
import csv
import json
import os

FIND = "output/runs/spotify_plan_01/findings/R6_T2.json"
E01 = "output/runs/spotify_plan_01/evidence/R6_T2/artist_level_summary.csv"
E02 = "output/runs/spotify_plan_01/evidence/R6_T2/flagged_artist_drivers.csv"
OUT = "extract_t2_out.json"

E01_COLS = ["artist_string","song_count","median_streams","total_streams","spotify_playlists_sum","spotify_charts_sum","apple_playlists_sum","apple_charts_sum","deezer_charts_sum","shazam_charts_sum","catalog_size_flag","performance_flag"]
E02_COLS = ["artist_string","flag_type","top_song_share_of_total_streams","song_count","naming_artifact_note"]

with open(FIND) as f:
    fj = json.load(f)

with open(E01, newline="") as f:
    r = csv.reader(f)
    e01_header = next(r)
    e01_rows = list(r)
with open(E02, newline="") as f:
    r = csv.reader(f)
    e02_header = next(r)
    e02_rows = list(r)

summary = {
    "findings_keys": list(fj.keys()),
    "n_distinct_artist_strings": fj.get("dataset", {}).get("n_distinct_artist_strings"),
    "multi_artist_records": fj.get("multi_artist_records"),
    "n_flagged_artists": fj.get("n_flagged_artists"),
    "len_flagged_artists": len(fj.get("flagged_artists", [])),
    "len_driver_classifications": len(fj.get("driver_classifications", [])),
    "len_ambiguous_naming_cases": len(fj.get("ambiguous_naming_cases", {})),
    "e01_header_ok": e01_header == E01_COLS,
    "e01_header": e01_header,
    "e01_rows": len(e01_rows),
    "e02_header_ok": e02_header == E02_COLS,
    "e02_header": e02_header,
    "e02_rows": len(e02_rows),
    "parsing_summary": fj.get("parsing_summary"),
    "limitations": fj.get("limitations"),
    "errors": fj.get("errors"),
    "conclusion": fj.get("conclusion"),
    "flag_rule": fj.get("flag_rule"),
    "evidence_artifacts": fj.get("evidence_artifacts"),
}

out = {
    "summary": summary,
    "flagged_artists": fj.get("flagged_artists", []),
    "driver_classifications": fj.get("driver_classifications", []),
    "ambiguous_naming_cases": fj.get("ambiguous_naming_cases", {}),
}
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
print(json.dumps(summary, indent=1))
print("OUT_SIZE", os.path.getsize(OUT))
