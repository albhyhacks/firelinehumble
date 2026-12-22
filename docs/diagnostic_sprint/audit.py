"""Read-only audit of every saved historical fire and frozen baseline result."""
import csv, hashlib, json
from pathlib import Path
import numpy as np
from fireline.snapshot import load

root=Path(__file__).resolve().parents[2]
base=json.loads((root/'docs/intelligence_m0/baseline_manifest.json').read_text())
assert hashlib.sha256((root/'config.yaml').read_bytes()).hexdigest()==base['config_sha256']
assert hashlib.sha256((root/'runs/real_final_reference.json').read_bytes()).hexdigest()==base['historical_reference_sha256']
report=json.loads((root/'runs/real_final_reference.json').read_text())
rows=[]
for saved in report['rows']:
 name=saved['name']; prefix=root/'data/real_fires/test'/name
 snap=load(prefix.with_suffix('.npz'))
 with np.load(prefix.with_name(name+'_mapped.npz'),allow_pickle=False) as z:
  observed=z['burned'][0].astype(bool); minute=int(z['minute'][0]); windows=z['minute'].tolist()
 with prefix.with_name(name+'_sources.json').open() as f:src=json.load(f)
 start=np.zeros((64,64),bool);start[tuple(snap.ignition.T)]=True
 use=snap.burnable & ~start
 boundary=np.zeros((64,64),bool);boundary[[0,-1],:]=True;boundary[:,[0,-1]]=True
 entry={'name':name,'start':src['start'],'end':src['maps'][0],'minute':minute,'scored_minute':saved['minutes'],
 'start_cells':int(start.sum()),'observed_total':int(observed.sum()),'observed_new_scored':int((observed&use).sum()),'reported_new':saved['new_ha'],
 'initial_missing_from_observation':int((start&~observed).sum()),'observed_nonburnable':int((observed&~snap.burnable).sum()),
 'observed_boundary_cells':int((observed&boundary).sum()),'initial_boundary_cells':int((start&boundary).sum()),
 'min_wind_mps':float(np.linalg.norm(snap.wind_uv,axis=1).min()),'max_wind_mps':float(np.linalg.norm(snap.wind_uv,axis=1).max()),
 'saved_area_ratio':saved['area_ratio'],'source_crs':src['crs'],'extra_windows':len(windows)}
 assert minute==saved['minutes'] and entry['observed_new_scored']==saved['new_ha']
 rows.append(entry)
out=Path(__file__).parent
with (out/'event_audit.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
summary={'incidents':len(rows),'duration_min':[min(r['minute'] for r in rows),max(r['minute'] for r in rows)],
'initial_mask_mismatch_events':sum(r['initial_missing_from_observation']>0 for r in rows),
'nonburnable_observed_events':sum(r['observed_nonburnable']>0 for r in rows),
'boundary_touch_events':sum(r['observed_boundary_cells']>0 for r in rows),
'boundary_touch_cells':sum(r['observed_boundary_cells'] for r in rows),
'start_boundary_events':sum(r['initial_boundary_cells']>0 for r in rows),
'area_ratio_median_all':float(np.median([r['saved_area_ratio'] for r in rows])),
'area_ratio_median_no_boundary_touch':float(np.median([r['saved_area_ratio'] for r in rows if not r['observed_boundary_cells']])),
'min_max_start_cells':[min(r['start_cells'] for r in rows),max(r['start_cells'] for r in rows)]}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
