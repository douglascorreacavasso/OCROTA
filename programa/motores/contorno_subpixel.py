"""Subpixel iso-contours from continuous scalar observations, not binary masks."""
import argparse
import json
from pathlib import Path
import numpy as np
from skimage.measure import find_contours
from PIL import Image


def trace(field,level,valid=None,min_vertices=4):
    a=np.asarray(field,dtype=float)
    if a.ndim!=2 or min(a.shape)<2 or a.size>7680*4320 or not np.isfinite(level) or type(min_vertices) is not int or min_vertices<2:
        raise ValueError("Invalid scalar field or level")
    known=np.isfinite(a)
    if valid is not None:
        valid=np.asarray(valid)
        if valid.shape!=a.shape or valid.dtype!=bool:raise ValueError("Expected boolean validity")
        known &=valid
    # Reject constant/binary fields: interpolated mask edges are not subpixel evidence.
    values=np.unique(a[known])
    if len(values)<3:raise ValueError("Continuous scalar evidence required")
    paths=[]
    for line in find_contours(np.where(known,a,0.),level=float(level),mask=known,fully_connected="low"):
        if len(line)<min_vertices:continue
        xy=line[:,::-1]
        closed=bool(np.linalg.norm(xy[0]-xy[-1])<1e-8)
        length=float(np.linalg.norm(np.diff(xy,axis=0),axis=1).sum())
        paths.append(dict(points_xy_px=xy.tolist(),closed=closed,length_px=length,
                          status="closed_iso_contour" if closed else "open_boundary_or_unknown"))
    return dict(level=float(level),units="pixel_center_coordinates",valid_fraction=float(known.mean()),
                contours=paths,interpolation="linear_marching_squares",
                physical_accuracy="not_established",hidden_geometry="not_inferred")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("field",help="Continuous scalar field NPY")
    p.add_argument("--level",type=float,required=True);p.add_argument("--mask",help="OCROTA 0/127/255 mask (127 excluded)")
    p.add_argument("--out",required=True)
    a=p.parse_args();field=np.load(a.field,allow_pickle=False);valid=None
    if a.mask:
        with Image.open(a.mask) as im:mask=np.asarray(im.convert("L"))
        if not np.isin(mask,[0,127,255]).all():p.error("Invalid mask values")
        valid=mask!=127
    r=trace(field,a.level,valid)
    with Path(a.out).open("x",encoding="utf-8") as f:json.dump(r,f,indent=2,allow_nan=False)

if __name__=="__main__":main()
