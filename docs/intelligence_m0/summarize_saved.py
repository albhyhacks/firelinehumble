"""Summarize unchanged saved per-event evidence, without fitting or selecting models."""
import csv
import json
from pathlib import Path
from statistics import mean, median

root = Path(__file__).resolve().parents[2]
rows = list(csv.DictReader((root/'runs/gate_6_crews.csv').open()))
by = {}
for row in rows:
    if row['died_early'] == 'False':
        by.setdefault(int(row['seed']), {})[row['policy']] = float(row['burned_ha'])
assert len(by) == 65 and all({'nearest','planner'} <= set(v) for v in by.values())
gains = [v['nearest']-v['planner'] for v in by.values()]
historical = json.loads((root/'runs/real_final_reference.json').read_text())
assert len(historical['rows']) == historical['fires'] == 48
assert historical['simulations_each'] == 200
out = {
    'synthetic': {'all_seeds': 100, 'evaluated':len(by),'early_deaths':35,
                  'nearest_mean_ha':mean(v['nearest'] for v in by.values()),
                  'planner_mean_ha':mean(v['planner'] for v in by.values()),
                  'mean_gain_ha':mean(gains),'median_gain_ha':median(gains),
                  'wins':sum(x>0 for x in gains),'losses':sum(x<0 for x in gains),'ties':sum(x==0 for x in gains),
                  'gain_without_largest':mean(sorted(gains)[:-1])},
    'historical': {'unique_incidents':historical['fires'],
                   'repeats_per_incident':historical['simulations_each'],
                   'years':'2022–2024','median_area_ratio':historical['median_area_ratio'],
                   'mean_ap':historical['mean']['average_precision'],
                   'mean_iou':historical['mean']['overlap'],
                   'duration_min_range':[min(r['minutes'] for r in historical['rows']), max(r['minutes'] for r in historical['rows'])],
                   'area_ratio_by_incident':[{'name':r['name'],'area_ratio':r['area_ratio'],'minutes':r['minutes'],'new_ha':r['new_ha']} for r in historical['rows']]}
}
Path(__file__).with_name('saved_summary.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:{i:v for i,v in a.items() if i!='area_ratio_by_incident'} for k,a in out.items()},indent=2))
