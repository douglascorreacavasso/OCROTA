"""Automatic exposure profile selection using valid stereo support, not ground truth."""
import argparse
import json
from pathlib import Path
import numpy as np

METHODS = ('none', 'percentile', 'clahe')


def select(maps, min_gain=.03):
    if not np.isfinite(min_gain) or not 0 <= min_gain <= 1 or set(maps) != set(METHODS):
        raise ValueError('Invalid profiles or gain threshold.')
    shape = maps['none'].shape
    if len(shape) != 2 or not maps['none'].size or any(d.shape != shape for d in maps.values()):
        raise ValueError('Expected equal nonempty 2D disparity maps.')
    scores = {m: float((np.isfinite(maps[m]) & (maps[m] > 0)).mean()) for m in METHODS}
    best = max(METHODS, key=scores.get)
    chosen = best if scores[best] - scores['none'] > min_gain else 'none'
    d = maps[chosen]
    return chosen, np.where(np.isfinite(d) & (d > 0), d, np.nan).astype(np.float32), scores


def run(left, right, out, min_gain=.03, disparities=96, focal_px=None, baseline_m=None, offset_px=0., near_m=None):
    from fotometria3d import match
    from visao3d import load_rgb, metric_depth, save_report
    if (focal_px is None) != (baseline_m is None) or (focal_px is None and (offset_px != 0 or near_m is not None)):
        raise ValueError('Metric options require calibration.')
    l, r = load_rgb(left), load_rgb(right)
    maps = {m: match(l,r,m,disparities) for m in METHODS}
    chosen, d, scores = select(maps,min_gain)
    z = metric_depth(d,focal_px,baseline_m,offset_px) if focal_px is not None else None
    out = Path(out); out.mkdir(parents=True,exist_ok=True)
    save_report(l,d,out,z,near_m)
    report = dict(selected=chosen, valid_fractions=scores, minimum_gain=min_gain, criterion='valid_support_not_accuracy')
    (out/'perfil.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    np.save(out/'disparidade.npy',d)
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left'); p.add_argument('right'); p.add_argument('--out',default='resultado-auto')
    p.add_argument('--min-gain',type=float,default=.03); p.add_argument('--disparities',type=int,default=96)
    p.add_argument('--focal-px',type=float); p.add_argument('--baseline-m',type=float)
    p.add_argument('--offset-px',type=float,default=0.); p.add_argument('--near-m',type=float)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
