"""MOTRIZ 0.1.2 candidate: explicit static chromatic scalar evidence only."""
import numpy as np
from collections import deque

def _abstain(reason):
    return {"estado":"abster","reason":reason,"edge":None,"heat":None,"depth":None,"orientation":None,"scope":"static_chromatic_evidence"}

def _retained(mask):
    h,w=mask.shape; seen=np.zeros_like(mask); keep=np.zeros_like(mask)
    for y,x in zip(*np.nonzero(mask)):
        if seen[y,x]:continue
        seen[y,x]=True;q=deque([(int(y),int(x))]);pts=[]
        while q:
            a,b=q.popleft();pts.append((a,b))
            for dy,dx in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
                i,j=a+dy,b+dx
                if 0<=i<h and 0<=j<w and mask[i,j] and not seen[i,j]:
                    seen[i,j]=True;q.append((i,j))
        if len(pts)>=12:
            yy,xx=np.asarray(pts).T;keep[yy,xx]=True
    return keep

def executar(e,p=None):
    if not isinstance(e,dict) or e.get("modo")!="chromatic_scalar" or e.get("synthetic") is not True:
        return _abstain("explicit_synthetic_chromatic_mode_required")
    if e.get("depth") is not None or e.get("orientation"):return _abstain("unsupported_depth_orientation")
    try: a=np.asarray(e.get("imagem"))
    except (ValueError,TypeError): return _abstain("invalid_rgb_16_128")
    if a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<16 or max(a.shape[:2])>128 or not np.issubdtype(a.dtype,np.number) or not np.isfinite(a).all() or (a<0).any() or (a>255).any() or (a!=np.floor(a)).any():
        return _abstain("invalid_rgb_16_128")
    g=a.astype(np.float32)
    v=np.pad(g,((1,1),(1,1),(0,0)),mode="reflect")
    gx=v[:-2,2:]+2*v[1:-1,2:]+v[2:,2:]-v[:-2,:-2]-2*v[1:-1,:-2]-v[2:,:-2]
    gy=v[2:,:-2]+2*v[2:,1:-1]+v[2:,2:]-v[:-2,:-2]-2*v[:-2,1:-1]-v[:-2,2:]
    mag=np.hypot(gx,gy).max(axis=2);peak=float(mag.max())
    if peak<80:return _abstain("weak_color_contrast")
    mask=mag>=max(48,.35*peak)
    density=float(mask.mean())
    if density>.23:return _abstain("dense_texture_ambiguous")
    keep=_retained(mask)
    if not keep.any():return _abstain("unsupported_edge_fragments")
    # 5x5 local mean difference, explicitly scalar; not depth, class or orientation.
    pad=np.pad(g,((2,2),(2,2),(0,0)),mode="reflect")
    h,w=g.shape[:2];mean=sum(pad[i:i+h,j:j+w] for i in range(5) for j in range(5))/25
    delta=np.abs(g-mean).max(axis=2);d=float(delta.max())
    return {"estado":"edge_candidate","edge":np.round(np.where(keep,mag/peak,0),5).tolist(),"heat":np.round(delta/d if d>1e-6 else delta*0,5).tolist(),"peak":peak,"density":density,"scope":"static_chromatic_evidence","depth":None,"orientation":None,"motor_version":"0.1.2"}
