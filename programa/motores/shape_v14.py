"""OCROTA: bounded matte and separately tagged visible side surface."""
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

def matte(mask, sigma=.65):
    m=np.asarray(mask,bool)
    if m.ndim!=2 or not m.any() or not 0<=sigma<=1.5: raise ValueError('Invalid matte')
    d=distance_transform_edt(m)-distance_transform_edt(~m)
    d=d-np.sign(d)*.5
    d=cv2.GaussianBlur(d.astype(np.float32),(0,0),sigma) if sigma else d
    return np.clip(.5+d,0,1).astype(np.float32),d.astype(np.float32)

def side_surface(mask,z,outer,inner,depth=.022):
    """Guided visible side band; inner/outer points correspond along observed arc."""
    m=np.asarray(mask,bool);h,w=m.shape;outer=np.asarray(outer,float);inner=np.asarray(inner,float)
    if outer.shape!=inner.shape or outer.ndim!=2 or outer.shape[1]!=2 or len(outer)<3 or depth<=0:raise ValueError('Invalid side guide')
    poly=np.vstack([outer,inner[::-1]]);band=np.zeros(m.shape,np.uint8)
    cv2.fillPoly(band,[np.rint(poly).astype(np.int32)],1);band=band.astype(bool)
    dist,ix=distance_transform_edt(~m,return_indices=True);out=m|band;z=np.where(out,z[tuple(ix)],0).astype(np.float32)
    # Decrease depth across the side face, rather than treating it as front color.
    edge=np.zeros_like(band,np.uint8);cv2.polylines(edge,[np.rint(inner).astype(np.int32)],False,1,1)
    q=distance_transform_edt(~edge.astype(bool));weight=np.clip(q/np.maximum(1,np.percentile(q[band],90)),0,1)
    z[band]-=depth*weight[band]
    return out,z,band

def clean_rgb(rgb,alpha,background):
    """Decontaminate mixed boundary pixels, preserving dark opaque interiors."""
    a=np.asarray(alpha,np.float32);f=np.asarray(rgb,np.float32);b=np.asarray(background,np.float32)
    if f.shape!=b.shape or f.shape[:2]!=a.shape:raise ValueError('Invalid matte colors')
    recovered=np.clip((f-(1-a[...,None])*b)/np.maximum(a[...,None],.25),0,1)
    core=a>.95
    if not core.any():raise ValueError('No opaque core')
    ix=distance_transform_edt(~core,return_distances=False,return_indices=True)
    near=f[tuple(ix)];w=np.clip((a-.15)/.65,0,1)[...,None]
    return np.where((a>.95)[...,None],f,w*recovered+(1-w)*near)
