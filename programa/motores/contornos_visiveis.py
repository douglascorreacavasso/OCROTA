"""Trace visible foreground in OCROTA's 0/127/255 tri-state mask."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np


def trace(mask, min_area=6):
    if (not isinstance(mask,np.ndarray) or mask.ndim!=2 or mask.dtype!=np.uint8
        or not mask.size or not np.isin(mask,[0,127,255]).all()
        or not isinstance(min_area,int) or min_area<1):
        raise ValueError("Expected uint8 mask: 0 background, 127 unknown, 255 foreground")
    n,labels,stats,_=cv2.connectedComponentsWithStats((mask==255).astype(np.uint8),connectivity=8)
    unknown=(mask==127).astype(np.uint8)
    adjacent=cv2.dilate(unknown,np.ones((3,3),np.uint8))>0
    regions=[]
    for i in range(1,n):
        x,y,w,h,area=map(int,stats[i])
        if area<min_area: continue
        component=labels[y:y+h,x:x+w]==i
        curves,hierarchy=cv2.findContours(component.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
        paths=[]
        for j,curve in enumerate(curves):
            points=curve[:,0,:]+np.array([x,y])
            paths.append(dict(points_px=points.tolist(),hole=bool(hierarchy[0,j,3]>=0)))
        touches=bool((component & adjacent[y:y+h,x:x+w]).any())
        border=x==0 or y==0 or x+w==mask.shape[1] or y+h==mask.shape[0]
        regions.append(dict(bbox_px=[x,y,w,h],area_px=area,paths=paths,
                            touches_unknown=touches,touches_image_border=border,
                            status="incomplete_visible_boundary" if touches or border else "visible_mask_boundary"))
    return dict(unknown_fraction=float(np.mean(unknown)),regions=regions,
                units="pixels",physical_completeness="not_established")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mask");p.add_argument("--out",required=True);p.add_argument("--min-area",type=int,default=6)
    a=p.parse_args()
    r=trace(cv2.imread(a.mask,cv2.IMREAD_GRAYSCALE),a.min_area)
    with Path(a.out).open("x",encoding="utf-8") as f:
        json.dump(r,f,indent=2,allow_nan=False)

if __name__=="__main__": main()
