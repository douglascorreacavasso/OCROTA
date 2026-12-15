"""Heuristic preflight for already rectified stereo pairs, not camera calibration."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps


def evaluate(left_xy,right_xy,shape,disparities=96):
    a,b=np.asarray(left_xy,dtype=float),np.asarray(right_xy,dtype=float)
    h,w=shape
    if a.ndim!=2 or a.shape[1]!=2 or a.shape!=b.shape or not np.isfinite(a).all() or not np.isfinite(b).all() or min(h,w)<16 or not isinstance(disparities,int) or disparities<=0:
        raise ValueError('Invalid correspondence data.')
    if ((a<0)|(a>=[w,h])|(b<0)|(b>=[w,h])).any():raise ValueError('Match outside image.')
    dy=b[:,1]-a[:,1];dx=a[:,0]-b[:,0]
    cells=np.unique(np.floor(a/[w,h]*4).astype(int),axis=0)
    report=dict(matches=len(a),occupied_cells=len(cells),median_vertical_px=None,p90_abs_vertical_px=None,in_range_fraction=None,status='insufficient_evidence',reasons=[])
    if len(a):
        report.update(median_vertical_px=float(np.median(dy)),p90_abs_vertical_px=float(np.percentile(abs(dy),90)),in_range_fraction=float(np.mean((dx>=.5)&(dx<disparities))))
    if len(a)<30 or len(cells)<4:
        report['reasons'].append('insufficient_distributed_matches');return report
    if report['p90_abs_vertical_px']>1.5:report['reasons'].append('vertical_misalignment')
    if report['in_range_fraction']<.8:report['reasons'].append('disparity_direction_or_range')
    report['status']='review' if report['reasons'] else 'compatible'
    return report


def diagnose(left,right,disparities=96):
    if left.shape!=right.shape or left.ndim!=3 or left.shape[2]!=3 or left.dtype!=np.uint8 or right.dtype!=np.uint8 or min(left.shape[:2])<16:
        raise ValueError('Equal RGB uint8 image dimensions required.')
    sift=cv2.SIFT_create(nfeatures=2500)
    ka,da=sift.detectAndCompute(cv2.cvtColor(left,cv2.COLOR_RGB2GRAY),None)
    kb,db=sift.detectAndCompute(cv2.cvtColor(right,cv2.COLOR_RGB2GRAY),None)
    pairs=[]
    if da is not None and db is not None and min(len(da),len(db))>=2:
        matcher=cv2.BFMatcher(cv2.NORM_L2)
        def ratio(a,b):
            return {m.queryIdx:m.trainIdx for pair in matcher.knnMatch(a,b,k=2) if len(pair)==2 for m,n in [pair] if m.distance<.75*n.distance}
        forward,backward=ratio(da,db),ratio(db,da)
        pairs=[(i,j) for i,j in sorted(forward.items()) if backward.get(j)==i]
    a=np.array([ka[i].pt for i,j in pairs],dtype=float).reshape(-1,2)
    b=np.array([kb[j].pt for i,j in pairs],dtype=float).reshape(-1,2)
    report=evaluate(a,b,left.shape[:2],disparities)
    return report,a,b


def run(left,right,out,disparities=96):
    def load(p):
        with Image.open(p) as im:return np.array(ImageOps.exif_transpose(im).convert('RGB'))
    l,r=load(left),load(right);report,a,b=diagnose(l,r,disparities)
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    panel=np.concatenate([l,r],axis=1).copy();w=l.shape[1]
    for x,y in zip(a,b):
        good=abs(x[1]-y[1])<=1.5 and .5<=x[0]-y[0]<disparities
        cv2.line(panel,tuple(np.rint(x).astype(int)),tuple(np.rint(y+[w,0]).astype(int)),(45,220,110) if good else (255,95,50),1,cv2.LINE_AA)
    Image.fromarray(panel).save(out/'correspondencias.png')
    (out/'diagnostico.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('left');p.add_argument('right');p.add_argument('--out',required=True);p.add_argument('--disparities',type=int,default=96);a=p.parse_args()
    print(json.dumps(run(**vars(a)),indent=2))
