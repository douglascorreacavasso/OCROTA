"""Real Middlebury 2014 stereo benchmark and optional monocular smoke tests."""
import argparse
import json
from pathlib import Path
import numpy as np
from skimage import data
from scipy.stats import spearmanr
from visao3d import layers, metric_depth, monocular, save_report, stereo


def run(out, mono=False, offline=False):
    out = Path(out)
    _, flat = layers(np.ones((8, 8), np.float32))
    assert np.all(flat == 127), 'Flat depth must remain unknown'
    _, mixed = layers(np.array([[0., 1., np.nan]], np.float32))
    assert mixed.tolist() == [[0, 255, 127]]
    assert np.isclose(metric_depth(np.array([10.]), 100., .2)[0], 2.)
    left, right, gt = data.stereo_motorcycle()
    predicted = stereo(left, right)
    meters = metric_depth(predicted, 994.978, .193001, 31.086)
    target = metric_depth(gt, 994.978, .193001, 31.086)
    mask = save_report(left, predicted, out / 'motorcycle_stereo', meters, 3.)
    valid = np.isfinite(gt) & np.isfinite(predicted)
    reference = np.isfinite(target)
    truth = reference & (target <= 3.)
    fg = mask == 255
    iou = float((fg & truth).sum() / ((fg | truth) & reference).sum())
    baseline = float(truth.sum() / reference.sum())  # naive all-foreground, not legacy code
    stats = {'scene': 'Middlebury 2014 Motorcycle (real photographs)', 'coverage': float(valid.sum()/reference.sum()),
             'disparity_mae_px': float(np.abs(predicted[valid]-gt[valid]).mean()),
             'foreground_iou': iou, 'naive_all_foreground_iou': baseline,
             'depth_rank_spearman': float(spearmanr(predicted[valid], gt[valid]).statistic),
             'monocular': 'not executed'}
    assert stats['coverage'] > .65 and stats['disparity_mae_px'] < 4 and iou > baseline
    if mono:
        for name, photo in [('motorcycle', left), ('astronaut', data.astronaut())]:
            estimate = monocular(photo, offline=offline)
            result = save_report(photo, estimate, out / (name + '_mono'))
            assert (result == 255).any() and (result == 0).any()
            if name == 'motorcycle':
                ok = reference & np.isfinite(estimate)
                rank = float(spearmanr(estimate[ok], gt[ok]).statistic)
                stats['monocular_rank_spearman'] = rank
                assert rank > .5
        stats['monocular'] = 'two real photographs executed; astronaut smoke test only'
    (out / 'metricas.json').write_text(json.dumps(stats, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', default='test-results'); p.add_argument('--mono', action='store_true'); p.add_argument('--offline', action='store_true')
    args = p.parse_args(); run(args.out, args.mono, args.offline)
