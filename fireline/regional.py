"""B01 regional MODIS susceptibility pilot. Separate from the daily ignition model.

python -m fireline.regional SOURCE_DIRECTORY OUTPUT_DIRECTORY
Requires rasterio for training only. No network access or automatic deployment.
"""
import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SOURCE = 'https://github.com/RelativelyBurberry/wildfire-wuipi'
REVISION = '12b8f422bf89953e354992e7b8e29b11bfcf8366'
LABEL = 'fire_labels2'
PREDICTORS = ['NDVI_TN_KA', 'aspect_TN_KA', 'builtup_density_TN_KA',
              'forest', 'fragmentation', 'road_density']
EXCLUDED = {'LST_TN_KA': 'Acquisition period uncertain',
            'ntl2': '2023 composite overlaps the label window',
            'VPD_TN_KA_FIXED': '2023 aggregate overlaps the label window'}
TARGET = 'Relative susceptibility to a 2023 MOD14A1 FireMask > 6 detection, approx. 500 m'


def read_inputs(root):
    import rasterio
    from rasterio.warp import reproject, Resampling

    bands, audit = {}, {}
    with rasterio.open(root / (LABEL + '.tif')) as ref:
        if ref.crs.to_epsg() != 4326 or not ref.transform.is_rectilinear or ref.transform.a <= 0:
            raise ValueError('Expected the B01 geographic grid with eastward columns')
        grid = dict(crs=ref.crs, transform=ref.transform, height=ref.height, width=ref.width)
        for name in [LABEL, *PREDICTORS, *EXCLUDED]:
            path = root / (name + '.tif')
            with rasterio.open(path) as src:
                if src.count != 1 or src.crs is None:
                    raise ValueError(f'Expected one georeferenced band in {path}')
                a = src.read(1, masked=True).astype('float32').filled(np.nan)
                method = 'native'
                if src.shape != ref.shape or src.transform != ref.transform or src.crs != ref.crs:
                    interp = Resampling.nearest if name == 'forest' else Resampling.bilinear
                    out = np.full(ref.shape, np.nan, np.float32)
                    reproject(a, out, src_transform=src.transform, src_crs=src.crs,
                              dst_transform=ref.transform, dst_crs=ref.crs,
                              src_nodata=np.nan, dst_nodata=np.nan, resampling=interp)
                    a, method = out, interp.name
                valid = a[np.isfinite(a)]
                if not valid.size or name in (LABEL, 'forest') and not np.isin(valid, [0, 1]).all():
                    raise ValueError(f'Invalid values in {name}')
                audit[name] = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                   source_shape=list(src.shape), source_transform=list(src.transform)[:6],
                                   source_crs=str(src.crs), alignment=method, valid=int(valid.size),
                                   minimum=float(valid.min()), maximum=float(valid.max()))
                if name not in EXCLUDED:
                    bands[name] = a
    x = np.stack([bands[k] for k in PREDICTORS], axis=-1)
    mask = np.isfinite(x).all(axis=-1) & np.isfinite(bands[LABEL])
    return x[mask], bands[LABEL][mask].astype('uint8'), mask, grid, audit


def partitions(cols):
    # Fixed for this pinned B01 grid. Entire columns, with 10 unused columns per border.
    return {'train': cols < 741, 'validation': (cols >= 751) & (cols < 956), 'test': cols >= 966}


def metrics(y, p):
    order = np.argsort(-p, kind='stable')
    top = order[:int(np.ceil(.05 * len(y)))]
    return dict(average_precision=float(average_precision_score(y, p)),
                roc_auc=float(roc_auc_score(y, p)), brier=float(brier_score_loss(y, p)),
                mean_score=float(p.mean()), top_5pct_recall=float(y[top].sum()/y.sum()))


def train(root, dest):
    import rasterio
    dest.mkdir(parents=True, exist_ok=True)
    x, y, mask, grid, audit = read_inputs(root)
    if mask.shape != (2312, 1404):
        raise ValueError('Split boundaries require the original B01 grid')
    groups = partitions(np.where(mask)[1])
    tr, va, te = groups.values()
    sizes = {}
    for name, idx in groups.items():
        if len(np.unique(y[idx])) != 2:
            raise ValueError(f'Missing label class in {name}')
        sizes[name] = dict(pixels=int(idx.sum()), detected_pixels=int(y[idx].sum()),
                           detection_share=float(y[idx].mean()))
    print(sizes, flush=True)
    best, best_ap, selection = None, -1, []
    for leaves, rounds in [(4, 60), (4, 150), (8, 60), (8, 150)]:
        model = HistGradientBoostingClassifier(max_leaf_nodes=leaves, max_iter=rounds,
                min_samples_leaf=200, learning_rate=.06, l2_regularization=5.,
                early_stopping=False, random_state=0).fit(x[tr], y[tr])
        ap = float(average_precision_score(y[va], model.predict_proba(x[va])[:, 1]))
        selection.append(dict(leaves=leaves, rounds=rounds, validation_ap=ap))
        if ap > best_ap:
            best, best_ap = model, ap
    baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)).fit(x[tr], y[tr])
    report = dict(source=SOURCE, source_commit=REVISION, target=TARGET, bands=audit,
                  features=PREDICTORS, excluded=EXCLUDED, valid_pixels=len(y),
                  dropped_pixels=int(mask.size-len(y)), buffer_pixels=int((~(tr|va|te)).sum()),
                  split='Zero-based columns: train 0-740, validation 751-955, test 966-end',
                  groups=sizes, selection=selection, chosen=max(selection,key=lambda r:r['validation_ap']),
                  caveats=['0 denotes background, not confirmed absence. Pixels are not distinct fires.',
                           'Spatial holdout only. No future-year or operational validation.',
                           'Source dates for some static proxies are uncertain. No daily or spread inference.'])
    joblib.dump(dict(estimator=best, features=PREDICTORS, target=TARGET, source=REVISION),
                dest / 'regional.joblib', compress=3)
    joblib.dump(dict(estimator=baseline, features=PREDICTORS, target=TARGET, source=REVISION),
                dest / 'regional_logistic.joblib', compress=3)
    # Only evaluate the chosen estimator and the predeclared comparator on the test block.
    saved = joblib.load(dest / 'regional.joblib')['estimator']
    p = saved.predict_proba(x)[:, 1]
    np.testing.assert_allclose(p[:128], best.predict_proba(x[:128])[:, 1])
    report['test'] = {'trees': metrics(y[te], p[te]),
                      'logistic': metrics(y[te], baseline.predict_proba(x[te])[:, 1])}
    print(report['test'])
    (dest / 'regional.json').write_text(json.dumps(report, indent=2, allow_nan=False))
    with rasterio.open(dest / 'regional_scores.tif', 'w', driver='GTiff', count=2, dtype='float32',
                       nodata=-1, compress='deflate', **grid) as out:
        for j, (values, title) in enumerate([(p, TARGET), (tr*1 + va*2 + te*3,
                'Split: 0 buffer, 1 train, 2 validation, 3 test')], start=1):
            image = np.full(mask.shape, -1, np.float32)
            image[mask] = values
            out.write(image, j)
            out.set_band_description(j, title)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    train(args.source, args.output)
