"""Pure CPU local contrast and Sobel edges; no OpenCV or path changes.
Depth and orientation explicitly abstain. RGB arrays only, not screen/camera.
"""
import numpy as np
from .numpy_fallback import sharpness
def gaussian_reflect(g,sigma=5):
    r=20
    x=np.arange(-r,r+1,dtype=float);k=np.exp(-(x*x)/(2*sigma*sigma));k/=k.sum()
    a=np.pad(g,((0,0),(r,r)),mode='reflect')
    h=np.lib.stride_tricks.sliding_window_view(a,len(k),axis=1)@k
    b=np.pad(h,((r,r),(0,0)),mode='reflect')
    return np.lib.stride_tricks.sliding_window_view(b,len(k),axis=0)@k
def sobel(g):
    a=np.pad(g,1,mode='reflect')
    gx=(a[:-2,2:]+2*a[1:-1,2:]+a[2:,2:])-(a[:-2,:-2]+2*a[1:-1,:-2]+a[2:,:-2])
    gy=(a[2:,:-2]+2*a[2:,1:-1]+a[2:,2:])-(a[:-2,:-2]+2*a[:-2,1:-1]+a[:-2,2:])
    mag=np.hypot(gx,gy);peak=float(mag.max())
    return mag/peak if peak>1e-7 else np.zeros_like(mag),peak
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada objeto'}
    a=np.asarray(e.get('imagem'))
    if a.ndim!=3 or a.shape[2]!=3 or not 16<=min(a.shape[:2]) or max(a.shape[:2])>128 or not np.issubdtype(a.dtype,np.number) or not np.isfinite(a).all() or (a<0).any() or (a>255).any() or (a!=np.floor(a)).any():return {'erro':'RGB inteiros 16-128'}
    a=a.astype(np.uint8);gray=np.floor(a.astype(float)@np.array([.299,.587,.114])+.5).astype(np.float32)
    edge,peak=sobel(gray);g=gray/255;local=np.abs(g-gaussian_reflect(g));m=float(local.max());heat=local/m if m>1e-7 else np.zeros_like(local)
    return {'heat':np.round(heat,5).tolist(),'edge':np.round(edge,5).tolist(),'shape':list(gray.shape),'sharpness':sharpness(a),'edge_peak':peak,'depth_edge_count':None,'mode':'visual_evidence_not_semantic','depth_state':'unsupported_depth_abstain' if e.get('depth') is not None else 'not_supplied','orientation_state':'unsupported_orientation_abstain' if e.get('roi_confirmado') is True else 'not_requested'}
