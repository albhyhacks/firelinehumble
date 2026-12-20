import json,sys,re,numpy as np
d=json.load(open(sys.argv[1])); G=[tuple(g) for g in d["grid"]]; R=d["rows"]; n=len(R); I=np.arange(n)
get=lambda k:np.array([[s[k] for s in r["scores"]] for r in R])
ap,area,ov,auc,st,circ,dist=(get(k) for k in("average_precision","area_ratio","overlap","auc","stalled","overlap_circle","average_precision_distance"))
err=abs(np.log(np.maximum(area,.005)))
year=np.array([int(re.search(r"_\d{4}(\d{4})(_\d)?$",r["name"])[1]) for r in R]); damp=np.array([r["moisture"] for r in R])>=.075
def pick(m): return int(np.where(ap[m].mean(0)>=ap[m,0].mean()-.02,np.median(err[m],axis=0),9).argmin())
def line(x,m): a=area[I,x][m]; return dict(fires=int(m.sum()),average_precision=ap[I,x][m].mean(),auc=auc[I,x][m].mean(),overlap=ov[I,x][m].mean(),median_area=np.median(a),size_error=np.exp(np.median(err[I,x][m])),half_to_double=int(((a>=.5)&(a<=2)).sum()),stalled=st[I,x][m].mean())
cv=np.zeros(n,int); ch={}
for y in np.unique(year): cv[year==y]=pick(year!=y); ch[int(y)]=G[cv[year==y][0]]
rng=np.random.default_rng(0)
def boot(v): b=[v[rng.integers(0,n,n)].mean() for _ in range(5000)]; return [float(v.mean()),*map(float,np.percentile(b,[2.5,97.5]))]
every=np.ones(n,bool); zero=np.zeros(n,int); out=dict(sims=d["sims"],chosen_by_year=ch,chosen_on_all=G[pick(every)],distance_guess=dict(average_precision=dist[:,0].mean(),overlap=circ[:,0].mean()),
 before={k:line(zero,m) for k,m in(("all",every),("damp",damp),("dry",~damp))},left_out_years={k:line(cv,m) for k,m in(("all",every),("damp",damp),("dry",~damp))},
 cut_in_log_size_error=boot(err[:,0]-err[I,cv]),gain_average_precision=boot(ap[I,cv]-ap[:,0]),gain_overlap=boot(ov[I,cv]-ov[:,0]),gain_over_distance=boot(ap[I,cv]-dist[:,0]),overlap_minus_circle=boot(ov[I,cv]-circ[:,0]))
out["passes"]=bool(out["cut_in_log_size_error"][1]>0 and out["left_out_years"]["damp"]["size_error"]<out["before"]["damp"]["size_error"] and out["gain_overlap"][0]>=0 and out["gain_average_precision"][1]>-.03)
rd=lambda o:{k:rd(v) for k,v in o.items()} if isinstance(o,dict) else [rd(v) for v in o] if isinstance(o,(list,tuple)) else round(float(o),4) if isinstance(o,(float,np.floating)) else o
out["settings"]="hourly moisture, damping power, chance factor, speed factor"
out["grid"]=[dict(setting=g,average_precision=ap[:,k].mean(),overlap=ov[:,k].mean(),median_area=np.median(area[:,k]),size_error=np.exp(np.median(err[:,k]))) for k,g in enumerate(G)]
print(json.dumps(rd({k:v for k,v in out.items() if k!="grid"}),indent=1))
for g in rd(out["grid"]): print(g)
json.dump(rd(out),open(sys.argv[2],"w"),indent=1)
