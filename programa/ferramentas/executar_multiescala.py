"""Run optional multi-scale verification on a rectified stereo pair."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from visao3d import load_rgb, stereo, metric_depth, save_report
from stereo_quality import cross_check
from consenso3d import consensus, block_disparity
from multiescala3d import multiscale


def run(left,right,out,focal_px,baseline_m,offset_px=0.,near_m=3.,disparities=96):
    l,r=load_rgb(left),load_rgb(right)
    f=stereo(l,r,disparities)
    rev=stereo(np.ascontiguousarray(r[:,::-1]),np.ascontiguousarray(l[:,::-1]),disparities)[:,::-1]
    checked=cross_check(f,rev,1.)
    old=consensus(checked,block_disparity(l,r,disparities,15),1.5)
    new,votes=multiscale(l,r,checked,disparities)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for name,d in [('old',old),('new',new)]:
        np.save(out/(name+'.npy'),d)
        save_report(l,d,out/name,metric_depth(d,focal_px,baseline_m,offset_px),near_m)
    np.save(out/'votes.npy',votes)
    a,b=np.isfinite(old),np.isfinite(new)
    panels=[l]
    for ok in (a,b):
        overlay=l.copy();overlay[~ok]=(overlay[~ok]*.3).astype('uint8');panels.append(overlay)
    Image.fromarray(np.concatenate(panels,axis=1)).save(out/'comparativo.png')
    stats=dict(old_pixels=int(a.sum()),new_pixels=int(b.sum()),recovered=int((b&~a).sum()),lost=int((a&~b).sum()))
    (out/'relatorio.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    return stats


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',default='resultado-multiescala')
    p.add_argument('--focal-px',type=float,required=True);p.add_argument('--baseline-m',type=float,required=True)
    p.add_argument('--offset-px',type=float,default=0.);p.add_argument('--near-m',type=float,default=3.)
    p.add_argument('--disparities',type=int,default=96)
    print(run(**vars(p.parse_args())))
