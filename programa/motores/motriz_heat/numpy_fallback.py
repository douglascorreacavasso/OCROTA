"""Deterministic NumPy RGB->CIELAB and OCROTA-compatible local sharpness.
No OpenCV import, DLL/PATH changes, network or system access.
"""
import numpy as np
def rgb_lab(rgb):
    srgb=np.asarray(rgb,dtype=np.float64)/255
    lin=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
    # sRGB D65, normalized white.
    xyz=lin @ np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]]).T
    t=xyz/np.array([.95047,1.,1.08883])
    d=6/29
    f=np.where(t>d**3,np.cbrt(t),t/(3*d*d)+4/29)
    return np.stack((116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])),axis=-1)
def sharpness(rgb):
    if rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.dtype!=np.uint8 or min(rgb.shape[:2])<16:raise ValueError('RGB uint8 >=16')
    gray=np.floor(rgb.astype(np.float64)@np.array([.299,.587,.114])+.5).astype(np.float32)
    lo,hi=np.percentile(gray,[2,98])
    if hi-lo<8:return None
    g=np.clip((gray-lo)/(hi-lo),0,1).astype(np.float32)
    # Interior Laplacian ksize=1, same crop positioning, no border extension required.
    lap=g[3:-5,4:-4]+g[5:-3,4:-4]+g[4:-4,3:-5]+g[4:-4,5:-3]-4*g[4:-4,4:-4]
    return float(np.mean(lap*lap))
