import json
import pandas as pd

base = "output/runs/spotify_plan_01"
char_path = f"{base}/evidence/R5_T2/platform_archetype_characterization.csv"
sil_path = f"{base}/evidence/R5_T2/silhouette_scores.csv"
find_path = f"{base}/findings/R5_T2.json"

required_char_cols = ["archetype_id","archetype_size","in_spotify_playlists_median","in_spotify_charts_median","in_apple_playlists_median","in_apple_charts_median","in_deezer_charts_median","streams_median","bpm_median","danceability_pct_median","valence_pct_median","energy_pct_median","acousticness_pct_median","instrumentalness_pct_median","liveness_pct_median","speechiness_pct_median","released_year_median","released_month_median"]

char = pd.read_csv(char_path)
sil = pd.read_csv(sil_path)
with open(find_path) as f:
    finding = json.load(f)

results = {}
results["char_cols_exact"] = list(char.columns) == required_char_cols
results["char_cols_actual"] = list(char.columns)
results["char_rows"] = len(char)
results["sil_cols_exact"] = list(sil.columns) == ["k", "silhouette_score"]
results["sil_rows"] = len(sil)
results["sil_k_values"] = sorted(sil["k"].tolist())
results["char_size_sum"] = int(char["archetype_size"].sum())
results["finding_included"] = finding["song_counts"]["included"]
results["finding_archetype_sizes_sum"] = finding["archetype_sizes_sum"]
results["sizes_sum_matches_included"] = results["char_size_sum"] == results["finding_included"] == results["finding_archetype_sizes_sum"]
results["finding_selected_k"] = finding["selected_number_of_archetypes"]
results["finding_has_excluded_cols"] = finding["clustering_columns_excluded"] == ["in_deezer_playlists", "in_shazam_charts"]
results["finding_has_streams_usage"] = "streams" in finding["streams_usage"].lower()
results["finding_has_evidence"] = len(finding["evidence_artifacts"]) == 2
results["char_archetype_ids"] = sorted(char["archetype_id"].tolist())
results["num_archetypes_matches_k"] = len(char) == finding["selected_number_of_archetypes"]

print(json.dumps(results, indent=2))
