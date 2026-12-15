"""Recover missing stereo disparities without replacing valid baseline pixels."""
import numpy as np

METHODS = ('none', 'percentile', 'clahe')


def recover(maps, chosen, tolerance=.25, neighbor_tolerance=.5, min_neighbors=5):
    if set(maps) != set(METHODS) or chosen not in METHODS:
        raise ValueError('Invalid profiles.')
    if not np.isfinite([tolerance, neighbor_tolerance]).all() or min(tolerance, neighbor_tolerance) < 0:
        raise ValueError('Invalid tolerances.')
    if not isinstance(min_neighbors, int) or not 0 <= min_neighbors <= 8:
        raise ValueError('Invalid neighbor count.')
    p = np.asarray(maps[chosen], dtype=np.float32)
    if p.ndim != 2 or not p.size or any(m.shape != p.shape for m in maps.values()):
        raise ValueError('Expected aligned nonempty 2D maps.')
    a, b = (np.asarray(maps[m], dtype=np.float32) for m in METHODS if m != chosen)
    valid = np.isfinite(p) & (p > 0)
    with np.errstate(invalid='ignore', over='ignore'):
        candidate = ~valid & np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0) & (np.abs(a-b) <= tolerance)
    # Only the original baseline supplies neighbors: no recursive propagation.
    padded = np.pad(np.where(valid, p, np.nan), 1, constant_values=np.nan)
    h,w = p.shape
    support = np.zeros(p.shape, np.uint8)
    for dy in range(3):
        for dx in range(3):
            if (dy,dx) == (1,1): continue
            near = padded[dy:dy+h,dx:dx+w]
            with np.errstate(invalid='ignore', over='ignore'):
                support += (np.isfinite(near) & (np.abs(near-a) <= neighbor_tolerance) & (np.abs(near-b) <= neighbor_tolerance)).astype(np.uint8)
    recovered = candidate & (support >= min_neighbors)
    result = np.where(valid,p,np.nan).astype(np.float32)
    result[recovered] = a[recovered]
    source = np.where(valid,1,np.where(recovered,2,0)).astype(np.uint8)
    return result,source


def run(left,right,out,disparities=96,tolerance=.25,neighbor_tolerance=.5,min_neighbors=5,focal_px=None,baseline_m=None,offset_px=0.,near_m=None):
    import json
    from pathlib import Path
    from PIL import Image
    from visao3d import load_rgb,metric_depth,save_report
    from fotometria3d import match
    from auto_fotometria import select
    if (focal_px is None)!=(baseline_m is None) or (focal_px is None and (offset_px!=0 or near_m is not None)):
        raise ValueError('Metric options require calibration.')
    l,r=load_rgb(left),load_rgb(right)
    maps={m:match(l,r,m,disparities) for m in METHODS}
    chosen,before,_=select(maps)
    after,source=recover(maps,chosen,tolerance,neighbor_tolerance,min_neighbors)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for name,d in [('antes',before),('depois',after)]:
        z=metric_depth(d,focal_px,baseline_m,offset_px) if focal_px is not None else None
        save_report(l,d,out/name,z,near_m)
    np.save(out/'origem.npy',source);np.save(out/'disparidade.npy',after)
    overlay=l.copy();overlay[source==0]=(overlay[source==0]*.25).astype(np.uint8)
    overlay[source==2]=(.4*l[source==2]+.6*np.array([40,255,110])).astype(np.uint8)
    Image.fromarray(np.concatenate([l,overlay],axis=1)).save(out/'recuperacao.png')
    report=dict(selected=chosen,baseline_pixels=int((source==1).sum()),recovered_pixels=int((source==2).sum()),unknown_pixels=int((source==0).sum()),tolerance_px=tolerance,neighbor_tolerance_px=neighbor_tolerance,min_neighbors=min_neighbors)
    (out/'recuperacao.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',default='resultado-recuperacao')
    p.add_argument('--disparities',type=int,default=96);p.add_argument('--tolerance',type=float,default=.25)
    p.add_argument('--neighbor-tolerance',type=float,default=.5);p.add_argument('--min-neighbors',type=int,default=5)
    p.add_argument('--focal-px',type=float);p.add_argument('--baseline-m',type=float)
    p.add_argument('--offset-px',type=float,default=0.);p.add_argument('--near-m',type=float)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
