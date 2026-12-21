"""Read-only physical bounds and unit probes with the frozen engine."""
import csv,json
from pathlib import Path
import numpy as np
from fireline.snapshot import load,wind_by_step
from fireline.engine import earliest,cross,PARAMS,BASE,CHANCE,CELL,simulate
root=Path(__file__).resolve().parents[2]
rows=[]
for p in sorted((root/'data/real_fires/test').glob('*.npz')):
 if p.stem.endswith('_mapped'):continue
 s=load(p)
 with np.load(p.with_name(p.stem+'_mapped.npz')) as z: real=z['burned'][0];end=int(z['minute'][0])
 start=np.zeros((64,64),bool);start[tuple(s.ignition.T)]=True
 observed=real&s.burnable&~start
 original=simulate(s,wind_by_step(s,end+1),np.full((64,64),np.inf),0,end+1)
 possible=earliest(s,np.where(start,0.,np.inf),0,wind_by_step(s,end+1),np.full((64,64),np.inf))
 predicted=(original<=end)&~start
 upper=(possible<=end)&~start
 rows.append({'name':p.stem,'minute':end,'observed_new':int(observed.sum()),'seed0_new':int(predicted.sum()),
 'possible_new':int(upper.sum()),'observed_unreachable_even_if_every_attempt_succeeds':int((observed&~upper).sum()),
 'observed_at_or_above_moisture_extinction':int((observed&(s.moisture>=PARAMS.moisture_extinction)).sum()),
 'observed_in_nonburnable':int((real&~s.burnable).sum())})
out=Path(__file__).parent
with (out/'physical_bounds.csv').open('w',newline='') as f:w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
print(json.dumps({'events':len(rows),'observed_new_total':sum(r['observed_new'] for r in rows),
 'unreachable_total':sum(r['observed_unreachable_even_if_every_attempt_succeeds'] for r in rows),
 'events_with_unreachable_observed':sum(r['observed_unreachable_even_if_every_attempt_succeeds']>0 for r in rows),
 'median_possible_to_observed_ratio':float(np.median([r['possible_new']/r['observed_new'] for r in rows])),
 'events_possible_below_observed':sum(r['possible_new']<r['observed_new'] for r in rows),
 'wet_observed_total':sum(r['observed_at_or_above_moisture_extinction'] for r in rows)},indent=2))
s=load(root/'data/real_fires/test'/ (rows[0]['name']+'.npz'))
r,c=tuple(s.ignition[0]);
for dr,dc in [(0,1),(1,0),(1,1)]:
 a,b=r+dr,c+dc
 if s.burnable[a,b]:
  odds,minutes=cross(s.elevation,s.fuel,s.density,s.moisture,r,c,dr,dc,*s.wind_uv[0],PARAMS,BASE,CHANCE,CELL)
  print('edge',dr,dc,'odds',odds,'minutes',minutes,'distance_m',CELL*np.hypot(dr,dc),'speed_mps',CELL*np.hypot(dr,dc)/minutes/60)
