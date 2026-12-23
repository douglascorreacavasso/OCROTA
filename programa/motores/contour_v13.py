"""OCROTA: guided edge tracking independent of absolute brightness."""
try:
    import cv2
except ImportError:
    cv2 = None
import numpy as np

def evidence(rgb):
    if cv2 is None: raise RuntimeError("OpenCV unavailable; offline synthetic scalar review is explicitly optional")
    a=rgb.astype(np.float32)/255
    lum=a@np.array([.2126,.7152,.0722],np.float32)
    log=np.log(.06+lum)
    channels=[log,a[:,:,0]-a[:,:,1],a[:,:,1]-a[:,:,2]]
    g=[]
    for c in channels:
        c=cv2.GaussianBlur(c,(0,0),.7); dy,dx=np.gradient(c);g.append((dx,dy))
    return g

def track(rgb,seed,radius=4):
    """Optimize the silhouette within a bounded band of a supplied seed.
    DP follows the closed contour; dark edges retain log-luminance contrast.
    """
    m=np.asarray(seed,bool);h,w=m.shape
    if rgb.shape!=(h,w,3) or not m.any() or not 1<=radius<=12:raise ValueError('Invalid contour input')
    cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    c=max(cs,key=cv2.contourArea)[:,0].astype(np.float32)
    # Retain original shape where evidence is weak, no filling holes.
    x,y=c.T;dx=np.roll(x,-2)-np.roll(x,2);dy=np.roll(y,-2)-np.roll(y,2)
    norm=np.maximum(np.hypot(dx,dy),1e-6);nx=-dy/norm;ny=dx/norm
    offsets=np.arange(-radius,radius+1,dtype=np.float32);px=x[:,None]+nx[:,None]*offsets;py=y[:,None]+ny[:,None]*offsets
    def rem(a):return cv2.remap(a.astype(np.float32),px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    g=evidence(rgb);E=sum(weight*np.abs(rem(gx)*nx[:,None]+rem(gy)*ny[:,None]) for weight,(gx,gy) in zip([1.,.65,.65],g))
    E=E/np.maximum(np.percentile(E,85),.018);E=np.minimum(E,2.5)
    valid=(px>=0)&(px<w-1)&(py>=0)&(py<h-1)
    cost=-E+.13*offsets[None,:]**2;cost[~valid]+=100
    trans=.22*np.abs(offsets[:,None]-offsets[None,:]);best=None
    # Exact cyclic path with fixed start state enumerated.
    for start in range(len(offsets)):
        d=np.full(len(offsets),np.inf);d[start]=cost[0,start];parents=[]
        for row in cost[1:]:
            q=d[:,None]+trans;parents.append(q.argmin(0));d=q.min(0)+row
        j=int(np.argmin(d+trans[:,start]));score=float(d[j]+trans[j,start]);path=[j]
        for p in reversed(parents):j=int(p[j]);path.append(j)
        if best is None or score<best[0]:best=(score,np.array(path[::-1]))
    ids=best[1];pts=np.column_stack([px[np.arange(len(c)),ids],py[np.arange(len(c)),ids]])
    out=np.zeros_like(m,np.uint8);cv2.fillPoly(out,[np.rint(pts).astype(np.int32)],1)
    # Preserve holes and disconnected components from input.
    hull=np.zeros_like(out);cv2.drawContours(hull,[max(cs,key=cv2.contourArea)],-1,1,-1)
    out[hull.astype(bool)&~m]=0;out[m&~hull.astype(bool)]=1
    new=out.astype(bool);ratio=new.sum()/m.sum();old_score=float(E[:,radius].mean());new_score=float(E[np.arange(len(c)),ids].mean())
    accepted=bool(.82<=ratio<=1.18 and new_score>old_score+.025)
    return dict(mask=new if accepted else m,candidate=new,edge_matrix=E,offsets=offsets[ids],accepted=accepted,edge_before=old_score,edge_after=new_score,area_ratio=float(ratio))

def track_ellipse(rgb,seed,radius=4):
    """Constrained round-object tracker; prevent jagged local edge wins."""
    m=np.asarray(seed,bool);h,w=m.shape;p=track(rgb,m,radius)
    def contour(mask):return max(cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea)[:,0].astype(np.float32)
    c=contour(m);q=contour(p['mask']);base=cv2.fitEllipse(c);candidate=cv2.fitEllipse(q)
    # A bounded conic fit rejects isolated background/ornament gradients.
    for _ in range(3):
        (cx,cy),(a,b),ang=candidate;t=np.deg2rad(ang);dx=q[:,0]-cx;dy=q[:,1]-cy
        r=np.hypot((dx*np.cos(t)+dy*np.sin(t))/(a/2),(-dx*np.sin(t)+dy*np.cos(t))/(b/2));keep=np.abs(r-1)*min(a,b)/2<=2.0
        if keep.sum()<max(12,len(q)//2):break
        candidate=cv2.fitEllipse(q[keep])
    (cx,cy),(a,b),ang=candidate;t=np.deg2rad(ang);y,x=np.indices(m.shape,dtype=np.float32);dx=x-cx;dy=y-cy
    rad=np.hypot((dx*np.cos(t)+dy*np.sin(t))/(a/2),(-dx*np.sin(t)+dy*np.cos(t))/(b/2));out=rad<=1
    def score(mask):
        q=contour(mask);x,y=q.T;dx=np.roll(x,-2)-np.roll(x,2);dy=np.roll(y,-2)-np.roll(y,2);norm=np.maximum(np.hypot(dx,dy),1e-6);nx=-dy/norm;ny=dx/norm
        x=x.astype(int);y=y.astype(int);return float(np.mean(sum(weight*np.abs(gx[y,x]*nx+gy[y,x]*ny) for weight,(gx,gy) in zip([1.,.65,.65],evidence(rgb)))))
    before,after=score(m),score(out);ratio=float(out.sum()/m.sum());shift=float(np.linalg.norm(np.subtract(candidate[0],base[0])))
    accepted=bool(.9<=ratio<=1.1 and shift<=radius and after>before*1.015)
    p.update(mask=out if accepted else m,candidate=out,accepted=accepted,edge_before=before,edge_after=after,area_ratio=ratio,ellipse=candidate,metric='mean directional gradient on conic perimeter')
    return p

def review_evidence(rgb,*,backend="native",synthetic=False,depth=None,orientation=False):
    """Independent static shape evidence. Scalar map is not a directional tracker."""
    if synthetic is not True: raise ValueError("Authored synthetic matrices only")
    if depth is not None or orientation: raise ValueError("No depth/orientation in scalar review")
    if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or min(rgb.shape[:2])<16 or max(rgb.shape[:2])>128:
        raise ValueError("RGB uint8 16-128")
    if backend=="native":
        if cv2 is None:return dict(status="opencv_unavailable",edge=None,heat=None,scope="static_scalar_evidence")
        g=evidence(rgb);edge=sum(w*np.hypot(x,y) for w,(x,y) in zip([1.,.65,.65],g))
        peak=float(edge.max())
        return dict(status="edge_candidate" if peak>1e-7 else "abster_uniform",edge=edge/peak if peak>1e-7 else None,heat=None,scope="static_scalar_evidence")
    if backend=="motriz_chromatic":
        from .motriz_heat_chromatic import motor
        result=motor.executar({"imagem":rgb,"modo":"chromatic_scalar","synthetic":True})
        if result["estado"]!="edge_candidate":return dict(status="abster_"+result["reason"],edge=None,heat=None,scope="static_chromatic_evidence")
        return dict(status="edge_candidate",edge=np.asarray(result["edge"]),heat=np.asarray(result["heat"]),scope=result["scope"],depth=None,orientation=None,motor_version="0.1.2",density=result["density"])
    if backend!="motriz_heat":raise ValueError("Unknown backend")
    from .motriz_heat import motor
    # CPU luminance magnitude does not encode isoluminant color boundaries.
    gray=np.floor(rgb.astype(float)@np.array([.299,.587,.114])+.5)
    if float(np.ptp(gray))<12:
        return dict(status="abster_low_luminance_contrast",edge=None,heat=None,scope="static_scalar_evidence")
    v=motor.executar({"imagem":rgb})
    if "erro" in v or v["edge_peak"]<30:
        return dict(status="abster_weak_edges",edge=None,heat=None,scope="static_scalar_evidence")
    return dict(status="edge_candidate",edge=np.asarray(v["edge"]),heat=np.asarray(v["heat"]),sharpness=v["sharpness"],scope="static_scalar_evidence",depth=None,orientation=None,motor_version="0.1.1")
