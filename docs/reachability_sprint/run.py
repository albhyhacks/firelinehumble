"""Read-only reachability audit. Uses frozen snapshots, no model edits or fitting."""
import csv,hashlib,heapq,json,time
from collections import deque
from dataclasses import replace
from pathlib import Path
import numpy as np
from fireline.snapshot import load,wind_by_step
from fireline.engine import earliest,cross,PARAMS,BASE,CHANCE,CELL,_spread
ROOT=Path(__file__).resolve().parents[2]
FROZEN=json.loads((ROOT/'docs/intelligence_m0/baseline_manifest.json').read_text())
assert hashlib.sha256((ROOT/'config.yaml').read_bytes()).hexdigest()==FROZEN['config_sha256']
assert hashlib.sha256((ROOT/'runs/real_final_reference.json').read_bytes()).hexdigest()==FROZEN['historical_reference_sha256']
OUT=Path(__file__).parent
NEIGHBORS=[(dr,dc) for dr in (-1,0,1) for dc in (-1,0,1) if dr or dc]

def independent_arrivals(s,wind,step):
    """Separate heap-based earliest arrival solver using only the project's edge law."""
    dist=np.full((64,64),np.inf)
    todo=[]
    for r,c in s.ignition:
        dist[r,c]=0.;heapq.heappush(todo,(0.,int(r),int(c)))
    while todo:
        t,r,c=heapq.heappop(todo)
        if t!=dist[r,c]:continue
        u,v=wind[min(int(t//step),len(wind)-1)]
        for dr,dc in NEIGHBORS:
            a,b=r+dr,c+dc
            if not (0<=a<64 and 0<=b<64 and s.burnable[a,b]):continue
            odds,minutes=cross(s.elevation,s.fuel,s.density,s.moisture,r,c,dr,dc,u,v,PARAMS,BASE,CHANCE,CELL)
            if odds<=0:continue
            arrival=t+minutes
            if arrival<dist[a,b]:dist[a,b]=arrival;heapq.heappush(todo,(arrival,a,b))
    return dist

def topology(s):
    found=np.zeros((64,64),bool)
    todo=deque(map(tuple,s.ignition))
    while todo:
        r,c=todo.popleft()
        if found[r,c]:continue
        found[r,c]=True
        for dr,dc in NEIGHBORS:
            a,b=r+dr,c+dc
            if 0<=a<64 and 0<=b<64 and s.burnable[a,b] and not found[a,b]:todo.append((a,b))
    return found

def record(name,variant,arr,real,start,use,end,elapsed):
    pred=(arr<=end)&use
    target=real&use
    hit=pred&target
    return dict(name=name,variant=variant,minute=end,observed_new=int(target.sum()),pred_new=int(pred.sum()),hit=int(hit.sum()),
                missed=int((target&~pred).sum()),extra=int((pred&~target).sum()),
                iou=float(hit.sum()/max((pred|target).sum(),1)),
                area_ratio=float(pred.sum()/target.sum()),runtime_ms=round(elapsed*1000,3))
rows=[];detail=[]
for path in sorted((ROOT/'data/real_fires/test').glob('*.npz')):
    if path.stem.endswith('_mapped'):continue
    s=load(path)
    with np.load(path.with_name(path.stem+'_mapped.npz')) as z: real=z['burned'][0].astype(bool);end=int(z['minute'][0])
    start=np.zeros((64,64),bool);start[tuple(s.ignition.T)]=True
    use=s.burnable&~start
    wind=wind_by_step(s,end+1)
    begin=time.perf_counter();base=independent_arrivals(s,wind,10);elapsed=time.perf_counter()-begin
    rows.append(record(path.stem,'independent_baseline',base,real,start,use,end,elapsed))
    begin=time.perf_counter();builtin=earliest(s,np.where(start,0.,np.inf),0,wind,np.full((64,64),np.inf));elapsed=time.perf_counter()-begin
    rows.append(record(path.stem,'engine_earliest',builtin,real,start,use,end,elapsed))
    mismatch=np.isfinite(base)!=np.isfinite(builtin)
    timed=np.isfinite(base)&np.isfinite(builtin)
    maxdiff=float(np.max(np.abs(base[timed]-builtin[timed]))) if timed.any() else 0
    assert not mismatch.any() and maxdiff<1e-8,(path.stem,int(mismatch.sum()),maxdiff)
    connected=topology(s)
    target=real&use
    detail.append(dict(name=path.stem,observed_nonburnable=int((real&~s.burnable).sum()),topology_disconnected=int((target&~connected).sum()),
                       timed_unreachable=int((target&connected&(base>end)).sum()),max_arrival_difference_min=maxdiff))
    # One-change-at-a-time diagnostic inputs. These retain the frozen fuel, rates and barriers.
    variations=[('flat_elevation',replace(s,elevation=np.full((64,64),float(s.elevation.mean()))),wind,10),
                ('neutral_wind',s,np.zeros_like(wind),10),
                ('first_wind_held',s,np.repeat(wind[:1],len(wind),axis=0),10),
                ('uniform_mean_moisture',replace(s,moisture=np.full((64,64),float(s.moisture.mean()))),wind,10)]
    for label,ss,ww,step in variations:
        begin=time.perf_counter();arr=independent_arrivals(ss,ww,step);elapsed=time.perf_counter()-begin
        rows.append(record(path.stem,label,arr,real,start,use,end,elapsed))
    # Same archived wind values, sampled at one minute rather than at ten-minute boundaries.
    starts=np.arange(0,end+11,1)
    fine=s.wind_uv[np.searchsorted(s.wind_time,starts,side='right')-1]
    begin=time.perf_counter();arr=independent_arrivals(s,fine,1);elapsed=time.perf_counter()-begin
    rows.append(record(path.stem,'one_minute_wind_sampling',arr,real,start,use,end,elapsed))
    print(path.stem,flush=True)
with (OUT/'per_event.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
with (OUT/'decomposition.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,detail[0]);w.writeheader();w.writerows(detail)
summary={}
for variant in dict.fromkeys(x['variant'] for x in rows):
    a=[x for x in rows if x['variant']==variant]
    summary[variant]={'events':len(a),'missed_observed_total':sum(x['missed'] for x in a),
    'median_area_ratio':float(np.median([x['area_ratio'] for x in a])),
    'mean_iou':float(np.mean([x['iou'] for x in a])),
    'median_runtime_ms':float(np.median([x['runtime_ms'] for x in a])),
    'p95_runtime_ms':float(np.percentile([x['runtime_ms'] for x in a],95))}
summary['decomposition']={k:sum(x[k] for x in detail) for k in ['observed_nonburnable','topology_disconnected','timed_unreachable']}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
