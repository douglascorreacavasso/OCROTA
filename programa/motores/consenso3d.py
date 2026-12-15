"""Stereo consensus: reject matches not confirmed by another matcher."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def block_disparity(left, right, disparities=96, block=15):
    if left.shape != right.shape or left.ndim != 3 or left.shape[2] != 3 or left.dtype != np.uint8 or right.dtype != np.uint8:
        raise ValueError('Expected equal RGB uint8 images.')
    h,w = left.shape[:2]
    if disparities <= 0 or disparities % 16 or w <= disparities+block or block < 5 or block > 255 or block % 2 != 1 or h < block:
        raise ValueError('Invalid block or disparity range for image.')
    matcher = cv2.StereoBM_create(numDisparities=disparities,blockSize=block)
    matcher.setUniquenessRatio(10)
    matcher.setSpeckleWindowSize(100)
    matcher.setSpeckleRange(2)
    a,b = (cv2.cvtColor(im,cv2.COLOR_RGB2GRAY) for im in (left,right))
    d = matcher.compute(a,b).astype(np.float32)/16
    d[d<=0] = np.nan
    return d


def consensus(primary, alternate, tolerance=1.5):
    if primary.ndim != 2 or primary.shape != alternate.shape or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Invalid disparity maps or tolerance.')
    ok = np.isfinite(primary) & np.isfinite(alternate) & (primary>0) & (alternate>0)
    with np.errstate(invalid='ignore'):
        ok &= np.abs(primary-alternate)<=tolerance
    return np.where(ok,primary,np.nan).astype(np.float32)


def run(left,right,out,focal_px,baseline_m,offset_px=0,near_m=3.,disparities=96,block=15,agreement_px=1.5):
    from visao3d import load_rgb,stereo,metric_depth,layers,save_report
    from stereo_quality import cross_check
    from regioes3d import regions
    from confianca3d import assess
    l,r=load_rgb(left),load_rgb(right)
    raw=stereo(l,r,disparities)
    reverse=stereo(np.ascontiguousarray(r[:,::-1]),np.ascontiguousarray(l[:,::-1]),disparities)[:,::-1]
    checked=cross_check(raw,reverse,1.)
    accepted=consensus(checked,block_disparity(l,r,disparities,block),agreement_px)
    z,zlr,zc=(metric_depth(d,focal_px,baseline_m,offset_px) for d in (raw,checked,accepted))
    _,mask=layers(raw,z,near_m)
    labels,_=regions(mask,z,.08,30,True)
    before=assess(labels,z,zlr)
    after=assess(labels,z,zc)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    save_report(l,accepted,out/'depth',zc,near_m)
    np.save(out/'labels.npy',labels);np.save(out/'raw.npy',raw);np.save(out/'checked.npy',checked);np.save(out/'consensus.npy',accepted)
    panels=[]
    for rows in (before,after):
        overlay=l.copy()
        for status,tint in [('accepted',[35,220,100]),('review',[255,170,40])]:
            sel=np.isin(labels,[row['id'] for row in rows if row['status']==status])
            overlay[sel]=(.55*l[sel]+.45*np.array(tint)).astype(np.uint8)
        panels.append(overlay)
    Image.fromarray(np.concatenate([l,*panels],axis=1)).save(out/'consenso_comparativo.png')
    report={'before':before,'after':after,'agreement_px':agreement_px,'block':block,'disparities':disparities,
            'before_accepted':sum(r['status']=='accepted' for r in before),'after_accepted':sum(r['status']=='accepted' for r in after)}
    (out/'consenso.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',default='resultado-consenso')
    p.add_argument('--focal-px',type=float,required=True);p.add_argument('--baseline-m',type=float,required=True)
    p.add_argument('--offset-px',type=float,default=0.);p.add_argument('--near-m',type=float,default=3.)
    p.add_argument('--disparities',type=int,default=96);p.add_argument('--block',type=int,default=15);p.add_argument('--agreement-px',type=float,default=1.5)
    result=run(**vars(p.parse_args()));print(result['before_accepted'],result['after_accepted'])
