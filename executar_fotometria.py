"""Compare optional exposure normalization and export a compatible depth report."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from visao3d import load_rgb, metric_depth, save_report
from fotometria3d import match


def run(left,right,out,method='percentile',disparities=96,focal_px=None,baseline_m=None,offset_px=0.,near_m=None):
    if (focal_px is None)!=(baseline_m is None) or (focal_px is None and (offset_px!=0 or near_m is not None)):
        raise ValueError('Metric options require focal length and baseline.')
    if method not in ('percentile','clahe'):
        raise ValueError('Invalid normalization.')
    l,r=load_rgb(left),load_rgb(right)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    masks=[]
    for name,mode in [('antes','none'),('depois',method)]:
        d=match(l,r,mode,disparities)
        z=metric_depth(d,focal_px,baseline_m,offset_px) if focal_px is not None else None
        np.save(out/(name+'.npy'),d)
        save_report(l,d,out/name,z,near_m)
        masks.append(np.isfinite(d))
    a,b=masks
    panels=[l,r]
    for mask in masks:
        overlay=l.copy();overlay[~mask]=(overlay[~mask]*.25).astype(np.uint8);panels.append(overlay)
    Image.fromarray(np.concatenate(panels,axis=1)).save(out/'comparativo.png')
    report=dict(method=method,disparities=disparities,before_fraction=float(a.mean()),after_fraction=float(b.mean()),
                recovered_pixels=int((b&~a).sum()),discarded_pixels=int((a&~b).sum()))
    (out/'relatorio.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',default='resultado-fotometria')
    p.add_argument('--method',choices=['percentile','clahe'],default='percentile')
    p.add_argument('--disparities',type=int,default=96)
    p.add_argument('--focal-px',type=float);p.add_argument('--baseline-m',type=float)
    p.add_argument('--offset-px',type=float,default=0.);p.add_argument('--near-m',type=float)
    print(run(**vars(p.parse_args())))
