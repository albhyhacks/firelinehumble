"""Score the regional model (training/) and our ignition model on the same fires of 2024 and 2025.

python tools/compare_models.py FOLDER_WITH_B01_TIFS      writes runs/model_comparison.json
Needs rasterio, data/nilgiris/region/ (tools/get_nilgiris.py land roads) and the rasters named in training/README.md.
"""
import inspect, json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).parent.parent; sys.path.insert(0, str(ROOT))
import numpy as np, joblib, rasterio
theirs = joblib.load(ROOT / 'training/next-run/regional_logistic.joblib')
from fireline import regional as g, ai
from sklearn.metrics import average_precision_score as AP, roc_auc_score as AUC
g.EXCLUDED={}
x,y,mask,grid,_=g.read_inputs(Path(sys.argv[1])); parts=g.partitions(np.where(mask)[1]); te=parts['test']
P=theirs['estimator'].predict_proba(x)[:,1]
print('their own test, reproduced',g.metrics(y[te],P[te]),'base',y[te].mean())
print('weights',dict(zip(theirs['features'],theirs['estimator'][-1].coef_[0].round(3))))
img=np.full(mask.shape,np.nan); img[mask]=P
# our table again, with the place of each row
import get_nilgiris as t
src=inspect.getsource(t.table)
def sub(a,b):
    global src; assert src.count(a)==1,a; src=src.replace(a,b)
sub("    west, south, east, north = REGION","    pos = [np.c_[r, c][seen]]\n    west, south, east, north = REGION")
sub("ux, day = ux[ok][:want], day[ok][:want]","pos.append(np.c_[r, c][ok][:want]); ux, day = ux[ok][:want], day[ok][:want]")
sub("np.savez_compressed(TABLE,","q = np.concatenate(pos); np.savez_compressed(OUTFILE, lon=lon[q[:,0],q[:,1]], lat=lat[q[:,0],q[:,1]],")
src=src[:src.index("    shares = ")]
t.OUTFILE=Path(tempfile.gettempdir())/'placed.npz'; exec(src,t.__dict__); t.table()
a,b=np.load(Path(tempfile.gettempdir())/'placed.npz'),np.load(ai.TABLE)
print('same rows as our saved table',all(np.array_equal(a[k],b[k]) for k in('x','found','year','day')))
r,c=rasterio.transform.rowcol(grid['transform'],a['lon'],a['lat']); s=img[np.array(r),np.array(c)]
k=(a['year']>=2024)&(a['year']<=2025); ok=k&np.isfinite(s)
print('test rows',k.sum(),'fires',a['found'][k].sum(),'| with their inputs',ok.sum(),a['found'][ok].sum())
o=ai._chance(joblib.load(ai.MODEL),a['x'][ok].astype(float)); h=s[ok]; f=a['found'][ok]; w=a['day'][ok]//7
top=lambda p,f:float((p[f]>np.quantile(p[~f],.95)).mean())
res={n:dict(ap=round(AP(f,p),4),auc=round(AUC(f,p),3),top5=round(top(p,f),3)) for n,p in(('ours',o),('theirs',h))}; res['guessing_ap']=round(f.mean(),4)
rng=np.random.default_rng(0); rows=[np.flatnonzero(w==v) for v in np.unique(w)]; d=[]
for _ in range(1000):
    q=np.concatenate([rows[j] for j in rng.integers(0,len(rows),len(rows))])
    if f[q].any(): d.append((AP(f[q],o[q])-AP(f[q],h[q]),top(o[q],f[q])-top(h[q],f[q]),AP(f[q],h[q])))
res['ours_minus_theirs_95']=dict(ap=np.percentile([i[0] for i in d],(2.5,97.5)).round(4).tolist(),top5=np.percentile([i[1] for i in d],(2.5,97.5)).round(3).tolist()); res['theirs_ap_95']=np.percentile([i[2] for i in d],(2.5,97.5)).round(4).tolist()
res['test']='2024-2025, the same satellite fires and random cells and days for both'; res['fires']=int(f.sum()); res['rows']=int(ok.sum())
res['their_own_test']=g.metrics(y[te],P[te])
print(json.dumps(res,indent=1)); (ROOT/'runs/model_comparison.json').write_text(json.dumps(res,indent=1))
print('spread of their score over Nilgiris rows',np.percentile(h,[5,50,95]).round(4))
