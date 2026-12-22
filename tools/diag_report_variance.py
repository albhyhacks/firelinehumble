import json, numpy as np
d=json.load(open("docs/v5/evidence/DIAG/variance.json"))
out={}
for m in ("v5","v51"):
    a=np.array([[s["affected_iou"] for s in r[m]["per_seed"]] for r in d])      # fire-steps x seeds
    b=np.array([[s["burning_iou"] for s in r[m]["per_seed"]] for r in d])
    within=a.var(1,ddof=1).mean(); between=a.mean(1).var(ddof=1)
    out[m]={"affected_iou_mean":round(a.mean(),3),"seed_sd_within_fire":round(np.sqrt(within),3),"sd_between_fire_steps_of_seed_means":round(np.sqrt(between),3),
            "seed_share_of_total_variance":round(within/(within+between),3),"max_seed_range_one_fire":round(float((a.max(1)-a.min(1)).max()),3),
            "median_seed_range":round(float(np.median(a.max(1)-a.min(1))),3),"burning_iou_seed_sd":round(float(np.sqrt(b.var(1,ddof=1).mean())),3),
            "single_run_iou":round(a[:,0].mean(),3),"ensemble5_iou_mean":round(float(np.mean([r[m]["ensemble_affected_iou"] for r in d])),3),
            "area_error_seed_sd":round(float(np.sqrt(np.array([[s["area_error"] for s in r[m]["per_seed"]] for r in d]).var(1,ddof=1).mean())),3)}
a5=np.array([[s["affected_iou"] for s in r["v5"]["per_seed"]] for r in d]); a51=np.array([[s["affected_iou"] for s in r["v51"]["per_seed"]] for r in d])
diff=a51-a5   # paired by seed index only (seed 0..4 in both: same seed numbers, different algorithms)
fire_diff=diff.mean(1)
out["v51_minus_v5"]={"mean":round(diff.mean(),4),"sd_of_single_pair_difference":round(float(diff.std(ddof=1)),3),"sd_of_5seed_mean_difference_across_fire_steps":round(float(fire_diff.std(ddof=1)),3),
   "fire_steps":len(d),"boot95":[round(float(x),4) for x in np.quantile(fire_diff[np.random.default_rng(0).integers(0,len(d),(5000,len(d)))].mean(1),[.025,.975])]}
sd=out["v51_minus_v5"]["sd_of_5seed_mean_difference_across_fire_steps"]
out["fires_needed_to_resolve_0.01_at_95pct"]=int(np.ceil((1.96*sd/0.01)**2))
out["ensemble_gain_over_single"]={m:round(out[m]["ensemble5_iou_mean"]-out[m]["single_run_iou"],3) for m in ("v5","v51")}
json.dump(out,open("docs/v5/evidence/DIAG/variance_summary.json","w"),indent=1); print(json.dumps(out,indent=1))
