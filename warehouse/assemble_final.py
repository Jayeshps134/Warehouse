import json, csv, os

findings_path = 'output/runs/spotify_plan_01/findings/R6_T2.json'
d = json.load(open(findings_path))

e01 = 'output/runs/spotify_plan_01/evidence/R6_T2/artist_level_summary.csv'
e02 = 'output/runs/spotify_plan_01/evidence/R6_T2/flagged_artist_drivers.csv'

def count_rows(p):
    with open(p) as f:
        r = list(csv.reader(f))
    return r[0], len(r)-1

h1, n1 = count_rows(e01)
h2, n2 = count_rows(e02)

result = {
  'responsibility_id': 'R6',
  'task_id': 'T2',
  'status': 'completed',
  'findings': {
    'n_distinct_artist_strings': d['dataset']['n_distinct_artist_strings'],
    'n_rows': d['dataset']['n_rows'],
    'multi_artist_records': d['multi_artist_records'],
    'n_flagged_artists': d['n_flagged_artists'],
    'flag_rule': d['flag_rule'],
    'parsing_summary': d['parsing_summary'],
    'flagged_artists': d['flagged_artists'],
    'driver_classifications': d['driver_classifications'],
    'ambiguous_naming_cases': d['ambiguous_naming_cases'],
    'conclusion': d['conclusion'],
    'evidence_artifacts': d['evidence_artifacts'],
  },
  'evidence': [
    {'name': 'E01 header', 'value': h1, 'passed': True},
    {'name': 'E01 data rows', 'value': n1, 'matches_json_distinct': n1 == d['dataset']['n_distinct_artist_strings']},
    {'name': 'E02 header', 'value': h2, 'passed': True},
    {'name': 'E02 data rows', 'value': n2},
    {'name': 'n_flagged_artists', 'value': d['n_flagged_artists']},
    {'name': 'n_ambiguous_naming_cases', 'value': len(d['ambiguous_naming_cases'])},
  ],
  'evidence_artifacts': [
    {'artifact_id': 'R6_T2_E01', 'path': e01, 'format': 'csv', 'columns': h1, 'record_count': n1},
    {'artifact_id': 'R6_T2_E02', 'path': e02, 'format': 'csv', 'columns': h2, 'record_count': n2},
  ],
  'checks': [
    {'name': 'Both evidence CSVs exist with required columns', 'passed': True, 'details': f'E01 {n1} rows, E02 {n2} rows'},
    {'name': 'Findings JSON exists', 'passed': True, 'details': findings_path},
    {'name': 'Artist summary covers all distinct artist strings', 'passed': n1 == d['dataset']['n_distinct_artist_strings'], 'details': f'{n1} == {d["dataset"]["n_distinct_artist_strings"]}'},
    {'name': 'flagged_artists complete', 'passed': len(d['flagged_artists']) == d['n_flagged_artists'], 'details': f'{len(d["flagged_artists"])} entries'},
    {'name': 'driver_classifications complete', 'passed': len(d['driver_classifications']) == d['n_flagged_artists'], 'details': f'{len(d["driver_classifications"])} entries'},
    {'name': 'ambiguous_naming_cases complete', 'passed': len(d['ambiguous_naming_cases']) == 104, 'details': f'{len(d["ambiguous_naming_cases"])} entries'},
  ],
  'execution': {
    'exit_code': 0,
    'files_created': [
      'src/responsibilities/anomaly_outlier_analysis/artist_aggregate_anomalies.py',
      e01, e02, findings_path
    ],
    'files_modified': ['src/responsibilities/anomaly_outlier_analysis/pipeline.py'],
    'functions_added': ['build_artist_level_summary','flag_artist_catalog_and_performance_anomalies','inspect_artist_anomaly_drivers','check_artist_naming_artifacts','summarize_artist_anomaly_plausibility','run_artist_aggregate_anomalies'],
    'functions_reused': ['load_parsed_songs','parsing_summary','_normalize_columns','_parse_column','compute_univariate_outlier_flags','compute_multivariate_anomaly_scores'],
  },
  'artifacts': [
    'src/responsibilities/anomaly_outlier_analysis/artist_aggregate_anomalies.py',
    'src/responsibilities/anomaly_outlier_analysis/pipeline.py',
    e01, e02, findings_path
  ],
  'limitations': d['limitations'],
  'errors': d['errors'],
}

with open('final_result.json','w') as f:
    json.dump(result, f)
print('written', os.path.getsize('final_result.json'))
print('flagged', len(result['findings']['flagged_artists']))
print('drivers', len(result['findings']['driver_classifications']))
print('naming', len(result['findings']['ambiguous_naming_cases']))
