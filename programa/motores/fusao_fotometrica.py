"""Cross-profile stereo consensus without inventing disparity values."""
import numpy as np

METHODS = ('none', 'percentile', 'clahe')


def fuse(maps, tolerance=1.0):
    if set(maps) != set(METHODS) or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Invalid profiles or tolerance.')
    shape = maps['none'].shape
    if len(shape) != 2 or not maps['none'].size or any(m.shape != shape for m in maps.values()):
        raise ValueError('Expected equal nonempty 2D maps.')
    stack = np.stack([maps[m] for m in METHODS]).astype(np.float32)
    valid = np.isfinite(stack) & (stack > 0)
    votes = np.zeros(stack.shape, np.uint8)
    for i in range(len(METHODS)):
        for j in range(len(METHODS)):
            with np.errstate(invalid='ignore', over='ignore'):
                agree = valid[i] & valid[j] & (np.abs(stack[i]-stack[j]) <= tolerance)
            votes[i] += agree
    index = np.argmax(votes, axis=0)
    support = np.max(votes, axis=0)
    chosen = np.take_along_axis(stack, index[None], axis=0)[0]
    accepted = support >= 2
    return np.where(accepted, chosen, np.nan), support, np.where(accepted, index+1, 0).astype(np.uint8)


def run(left, right, out, tolerance=1., disparities=96, focal_px=None, baseline_m=None, offset_px=0., near_m=None):
    import json
    from pathlib import Path
    from fotometria3d import match
    from visao3d import load_rgb, metric_depth, save_report
    if (focal_px is None) != (baseline_m is None) or (focal_px is None and (offset_px != 0 or near_m is not None)):
        raise ValueError('Metric options require calibration.')
    l,r = load_rgb(left),load_rgb(right)
    maps = {m:match(l,r,m,disparities) for m in METHODS}
    d,support,source = fuse(maps,tolerance)
    z = metric_depth(d,focal_px,baseline_m,offset_px) if focal_px is not None else None
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    save_report(l,d,out,z,near_m)
    for name,array in [('disparidade',d),('votos',support),('origem',source)]: np.save(out/(name+'.npy'),array)
    report=dict(tolerance_px=tolerance,valid_fraction=float(np.isfinite(d).mean()),
                source_pixels={m:int((source==i+1).sum()) for i,m in enumerate(METHODS)},
                unknown_pixels=int((source==0).sum()),criterion='correlated_profile_agreement_not_accuracy')
    (out/'fusao.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',default='resultado-fusao')
    p.add_argument('--tolerance',type=float,default=1.);p.add_argument('--disparities',type=int,default=96)
    p.add_argument('--focal-px',type=float);p.add_argument('--baseline-m',type=float)
    p.add_argument('--offset-px',type=float,default=0.);p.add_argument('--near-m',type=float)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
