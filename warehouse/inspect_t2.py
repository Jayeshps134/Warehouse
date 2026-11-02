import json, os
p='output/runs/spotify_plan_01/findings/R6_T2.json'
print('size', os.path.getsize(p))
d=json.load(open(p))
print('keys', list(d.keys()))
for k in ['flagged_artists','driver_classifications','ambiguous_naming_cases']:
    v=d.get(k)
    print(k, type(v).__name__, len(v) if v is not None else None)
    if isinstance(v,list) and v:
        print('  sample keys', list(v[0].keys()))
