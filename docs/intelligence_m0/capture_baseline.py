"""Capture unchanged Fireline baseline. Run from repository root with Python 3.12 environment."""
import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from fireline import ai, ai_region

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'intelligence_m0'

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()

models = {}
for name, module in [('general', ai), ('ooty', ai_region)]:
    with np.load(module.TABLE, allow_pickle=False) as table:
        selected = np.isin(table['year'], [2024, 2025])
        features = list(table['features'])
        x = table['x'][selected].astype(float)
        y = table['found'][selected]
        days = table['day'][selected]
    model = joblib.load(module.MODEL)
    assert features == model['features'] == module.FEATURES
    scores = module._chance(model, x)
    cutoff = np.quantile(scores[~y], .95)
    models[name] = {
        'model_sha256': digest(module.MODEL), 'table_sha256': digest(module.TABLE),
        'features': features, 'test_rows': len(y), 'detected_events': int(y.sum()),
        'sample_prevalence': float(y.mean()), 'ap': float(average_precision_score(y, scores)),
        'roc_auc': float(roc_auc_score(y, scores)),
        'top_5pct_background_threshold': float(cutoff),
        'detections_above_threshold': int((y & (scores > cutoff)).sum()),
        'background_above_threshold': int((~y & (scores > cutoff)).sum()),
        'test_years': [2024, 2025], 'score_sha256': hashlib.sha256(scores.tobytes()).hexdigest(),
        'score_order': 'table row order restricted to 2024 and 2025'
    }
manifest = {
    'captured_utc': datetime.now(timezone.utc).isoformat(), 'git_head': command('git','rev-parse','HEAD'),
    'git_status_at_capture': command('git','status','--short'),
    'python': platform.python_version(), 'platform': platform.platform(),
    'config_sha256': digest(ROOT/'config.yaml'), 'requirements_sha256': digest(ROOT/'requirements.txt'),
    'plan_sha256': digest(ROOT/'Fireline_Intelligence_Engineering_Plan.md'),
    'models': models,
    'historical_reference_sha256': digest(ROOT/'runs/real_final_reference.json'),
    'historical_candidate_sha256': digest(ROOT/'runs/real_final.json'),
    'synthetic_six_crew_csv_sha256': digest(ROOT/'runs/gate_6_crews.csv'),
    'synthetic_six_crew_json_sha256': digest(ROOT/'runs/gate_6_crews.json'),
    'seeds': {'ignition_models': 'saved estimators random_state=0', 'spread_repeats': '0..199 per incident', 'synthetic_test': '1000..1099'},
    'package_versions': {name: __import__('importlib.metadata', fromlist=['version']).version(name) for name in
                         ['numpy','scipy','numba','scikit-learn','pandas','pytest','fastapi']}
}
(OUT/'baseline_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'head':manifest['git_head'],'models':{k:{n:v[n] for n in ['test_rows','detected_events','ap','roc_auc']} for k,v in models.items()}},indent=2))
