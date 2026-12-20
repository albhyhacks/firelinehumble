"""Reproduce the B01 spatially held-out regional logistic benchmark.

Run: python -m fireline.regional_next SOURCE_DIR OUTPUT_DIR
Requires the optional training dependency rasterio. Results are not daily forecasts.
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .regional import PREDICTORS, metrics, partitions, read_inputs


def train(source, output):
    output.mkdir(parents=True, exist_ok=True)
    x, y, mask, _, _ = read_inputs(source)
    train_rows, validation_rows, test_rows = partitions(np.where(mask)[1]).values()
    candidates = []
    for alpha in (10.0, 1.0, 0.1):
        model = make_pipeline(StandardScaler(), LogisticRegression(alpha=alpha, max_iter=500))
        model.fit(x[train_rows], y[train_rows])
        score = float(average_precision_score(y[validation_rows], model.predict_proba(x[validation_rows])[:, 1]))
        candidates.append((score, alpha, model))
    selected = max(candidates, key=lambda item: item[0])
    artifact = {'estimator': selected[2], 'features': PREDICTORS,
                'target': '2023 MODIS detection susceptibility on the B01 grid',
                'source': 'RelativelyBurberry/wildfire-wuipi@12b8f422bf89953e354992e7b8e29b11bfcf8366'}
    path = output / 'regional_logistic.joblib'
    joblib.dump(artifact, path, compress=3)
    loaded = joblib.load(path)
    probs = loaded['estimator'].predict_proba(x[test_rows])[:, 1]
    original = json.loads((output.parent / 'regional.json').read_text())
    result = {'source': original['source'], 'source_commit': original['source_commit'],
              'split': original['split'], 'training_pixels': int(train_rows.sum()),
              'validation_pixels': int(validation_rows.sum()), 'test_pixels': int(test_rows.sum()),
              'test_detected_pixels': int(y[test_rows].sum()),
              'validation_selection': [{'alpha': alpha, 'average_precision': ap} for ap, alpha, _ in candidates],
              'chosen_alpha': selected[1], 'test': metrics(y[test_rows], probs),
              'previous_tree_test': original['test']['trees'],
              'previous_logistic_test': original['test']['logistic'],
              'limitations': ['Spatial holdout only', 'Background is not verified non-fire',
                              'No daily ignition or ten-minute spread validation',
                              'FIRMS pilot rows were not used because coverage masks are missing']}
    (output / 'results.json').write_text(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(train(args.source, args.output), indent=2))
