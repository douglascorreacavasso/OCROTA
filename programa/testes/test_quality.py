"""Compare the existing stereo engine against explicitly selected stereo profiles."""
import json
from pathlib import Path
import numpy as np
from skimage import data
from visao3d import stereo, metric_depth, save_report
from stereo_quality import consistent_disparity, cross_check, inspect_region


def run(out='quality-results'):
    out = Path(out)
    forward = np.array([[np.nan, 1., 1., 1., 6.]])
    reverse = np.array([[1., 4., 1., np.nan, 1.]])
    assert np.allclose(cross_check(forward, reverse), [[np.nan, 1., np.nan, 1., np.nan]], equal_nan=True)
    mask = np.array([[255, 0], [127, 255]], np.uint8)
    meters = np.array([[2., 9.], [np.nan, 4.]])
    region = inspect_region(mask, (0, 0, 2, 2), meters)
    assert region['distance_m_p10_median_p90'][1] == 3 and region['unknown_fraction'] == .25
    assert inspect_region(mask, (0, 0, 2, 2))['distance_m_p10_median_p90'] is None
    try:
        inspect_region(mask, (0, 0, 3, 2))
    except ValueError:
        pass
    else:
        raise AssertionError('Out-of-bounds region accepted')
    l, r, gt = data.stereo_motorcycle()
    calibration = (994.978, .193001, 31.086)
    target = metric_depth(gt, *calibration)
    reference = np.isfinite(target)
    truth = reference & (target <= 3.)
    profiles = {'original_96': stereo(l, r), 'range_64': stereo(l, r, 64),
                'range_64_checked': consistent_disparity(l, r, 64)}
    stats = {}
    for name, d in profiles.items():
        m = metric_depth(d, *calibration)
        valid = reference & np.isfinite(m)
        mask = save_report(l, d, out / name, m, 3.)
        fg = mask == 255
        stats[name] = {'coverage': float(valid.sum()/reference.sum()),
                       'disparity_mae_px': float(np.abs(d[valid]-gt[valid]).mean()),
                       'foreground_iou': float((fg & truth).sum()/((fg | truth) & reference).sum()),
                       'metric_mae_m': float(np.abs(m[valid]-target[valid]).mean())}
    assert stats['range_64']['foreground_iou'] > stats['original_96']['foreground_iou']
    assert stats['range_64_checked']['disparity_mae_px'] < stats['range_64']['disparity_mae_px']
    assert stats['range_64_checked']['coverage'] <= stats['range_64']['coverage']
    (out / 'metricas.json').write_text(json.dumps(stats, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    run()
