"""Conservative regional depth estimates using independent match directions."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image


def assess(labels, raw, checked, min_samples=30, min_fraction=.6, max_shift_m=.15, max_spread_m=.5):
    if labels.ndim != 2 or labels.dtype.kind not in 'iu' or np.any(labels < 0) or raw.shape != labels.shape or checked.shape != labels.shape:
        raise ValueError('Invalid label or depth maps.')
    if not isinstance(min_samples, int) or min_samples < 1 or not np.isfinite([min_fraction,max_shift_m,max_spread_m]).all() or not 0 < min_fraction <= 1 or min(max_shift_m,max_spread_m) < 0:
        raise ValueError('Invalid quality thresholds.')
    y,x = np.where(labels > 0)
    order = np.argsort(labels[y,x],kind='stable'); y,x = y[order],x[order]
    ids = labels[y,x]
    rows=[]
    for group in np.split(np.arange(len(ids)),np.flatnonzero(np.diff(ids))+1):
        if not len(group): continue
        a,b=y[group],x[group]; r=raw[a,b]; c=checked[a,b]
        valid=np.isfinite(r)&(r>0)
        paired=valid&np.isfinite(c)&(c>0)
        n=int(paired.sum()); fraction=n/len(group)
        before=float(np.median(r[valid])) if valid.any() else None
        candidate=shift=spread=None
        if n:
            p10,candidate,p90=map(float,np.percentile(c[paired],[10,50,90]))
            spread=p90-p10; shift=abs(candidate-before)
        reasons=[]
        if n<min_samples: reasons.append('insufficient_samples')
        if fraction<min_fraction: reasons.append('low_agreement_coverage')
        if shift is not None and shift>max_shift_m: reasons.append('median_shift')
        if spread is not None and spread>max_spread_m: reasons.append('depth_dispersion')
        rows.append(dict(id=int(ids[group[0]]),pixels=len(group),paired_samples=n,paired_fraction=fraction,
                         raw_z_m=before,checked_candidate_z_m=candidate,median_shift_m=shift,spread_p10_p90_m=spread,
                         accepted_z_m=candidate if not reasons else None,status='review' if reasons else 'accepted',reasons=reasons))
    return rows


def run(left,right,out,focal_px,baseline_m,offset_px=0,near_m=3.,disparities=96,tolerance=1.,jump=.08,min_area=30,**quality):
    from visao3d import load_rgb, stereo, metric_depth, layers
    from stereo_quality import cross_check
    from regioes3d import regions
    l,r=load_rgb(left),load_rgb(right)
    d=stereo(l,r,disparities)
    rev=stereo(np.ascontiguousarray(r[:,::-1]),np.ascontiguousarray(l[:,::-1]),disparities)[:,::-1]
    confirmed=cross_check(d,rev,tolerance)
    raw=metric_depth(d,focal_px,baseline_m,offset_px)
    checked=metric_depth(confirmed,focal_px,baseline_m,offset_px)
    _,mask=layers(d,raw,near_m)
    labels,_=regions(mask,raw,jump,min_area,True)
    rows=assess(labels,raw,checked,**quality)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    np.save(out/'regioes.npy',labels);np.save(out/'raw_z.npy',raw);np.save(out/'checked_z.npy',checked)
    overlay=l.copy()
    for status,tint in [('accepted',[35,220,100]),('review',[255,170,40])]:
        ids=[row['id'] for row in rows if row['status']==status]
        selected=np.isin(labels,ids)
        overlay[selected]=(.55*l[selected]+.45*np.array(tint)).astype(np.uint8)
    Image.fromarray(np.concatenate([l,overlay],axis=1)).save(out/'confianca_comparativo.png')
    result=dict(method='heuristic_not_calibrated_probability',thresholds=quality,regions=rows,
                accepted=sum(row['status']=='accepted' for row in rows),review=sum(row['status']=='review' for row in rows))
    (out/'confianca.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',default='resultado-confianca')
    p.add_argument('--focal-px',type=float,required=True);p.add_argument('--baseline-m',type=float,required=True)
    for key,default in [('offset-px',0.),('near-m',3.),('tolerance',1.),('jump',.08),('min-fraction',.6),('max-shift-m',.15),('max-spread-m',.5)]:
        p.add_argument('--'+key,type=float,default=default)
    for key,default in [('disparities',96),('min-area',30),('min-samples',30)]:p.add_argument('--'+key,type=int,default=default)
    a=vars(p.parse_args()); print(json.dumps({k:v for k,v in run(**a).items() if k!='regions'}))
