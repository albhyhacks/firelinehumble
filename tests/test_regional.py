import numpy as np
from fireline.regional import EXCLUDED, LABEL, PREDICTORS, partitions, metrics


def test_eastern_holdout_and_buffers():
    cols = np.arange(1404)
    tr, va, te = partitions(cols).values()
    assert np.max(np.sum([tr, va, te], axis=0)) == 1
    assert cols[va].min() - cols[tr].max() == cols[te].min() - cols[va].max() == 11
    assert (~(tr | va | te)).sum() == 20


def test_feature_contract():
    assert LABEL not in PREDICTORS
    assert not set(PREDICTORS).intersection(EXCLUDED)
    assert len(set(PREDICTORS)) == 6


def test_ranking_metrics():
    y = np.zeros(100)
    y[0] = y[10] = 1
    score = metrics(y, np.linspace(1, 0, 100))
    assert score['top_5pct_recall'] == .5
    assert 0 < score['average_precision'] < 1
