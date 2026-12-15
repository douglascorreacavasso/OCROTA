"""Visible spherical surface inspection. Assumed sphere, not recovered metric depth."""
import cv2
import numpy as np

def observe(rgb, size=256):
    if rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or min(rgb.shape[:2])<32:
        raise ValueError("RGB uint8 sphere crop required")
    h,w=rgb.shape[:2]
    y,x=np.indices((h,w),dtype=np.float32)
    cx,cy=(w-1)/2,(h-1)/2
    rx,ry=w*.475,h*.475
    X,Y=(x-cx)/rx,(cy-y)/ry
    valid=X*X+Y*Y<.96
    z=np.sqrt(np.maximum(0,1-X*X-Y*Y))
    # Orthographic sphere prior: observe only a central angular patch.
    lon,lat=np.meshgrid(np.linspace(-.88,.88,size),np.linspace(.86,-.86,size))
    px=cx+rx*np.sin(lon)*np.cos(lat);py=cy-ry*np.sin(lat)
    patch=cv2.remap(rgb,px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR)
    nz=np.cos(lon)*np.cos(lat)
    return dict(patch=patch,normal_z=nz,valid=valid,prior_depth=z,
                angles=[-.88,.88,-.86,.86],observed_fraction=float(valid.mean()),
                depth_kind="assumed_sphere_not_measured",source_size=[w,h])
