"""Class-dependent closed meshes. Rear surfaces are explicit editable priors, not observations."""
import numpy as np
import cv2
from scipy.ndimage import distance_transform_edt, gaussian_filter1d


def prepare(rgb, mask, kind):
    if rgb.dtype!=np.uint8 or rgb.shape!=mask.shape+(3,) or not mask.any(): raise ValueError('RGB and reviewed support required')
    h,w=mask.shape
    # Preserve dark interior, only refine the narrow uncertainty band.
    d=distance_transform_edt(mask)-distance_transform_edt(~mask)
    if kind in ('shield','disk'):
        contours,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        (cx,cy),(a,b),angle=cv2.fitEllipse(max(contours,key=cv2.contourArea))
        ell=np.zeros_like(mask,np.uint8);cv2.ellipse(ell,((cx,cy),(a,b),angle),1,-1)
        # Ellipse is a class prior; don't silently remove reviewed dark support.
        m=(d>=1.5)|((d>=-2)&(ell>0));m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
    elif kind=='pillar':
        band=max(1,round(min(h,w)*.018));labels=np.where(d>band,1,np.where(d<-band,0,np.where(mask,3,2))).astype(np.uint8)
        cv2.setRNGSeed(42);cv2.grabCut(rgb,labels,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK)
        m=(d>band)|((d>=-band)&((labels==1)|(labels==3)))
        n,lab,stats,_=cv2.connectedComponentsWithStats(m.astype(np.uint8),8);m=lab==1+int(np.argmax(stats[1:,4])) if n>1 else mask.copy()
    else:m=mask.copy()
    return m


def build(rgb, mask, kind, rear='auto', detail=144):
    if kind not in ('shield','pillar','disk','banner') or rear not in ('auto','mirror','plain') or not 32<=detail<=256:raise ValueError('Invalid class or rear rule')
    m=prepare(rgb,mask,kind);h,w=m.shape;s=max(h,w);yy,xx=np.indices(m.shape)
    interior=distance_transform_edt(m)>max(1,s*.004);interior=interior if interior.any() else m
    ij=distance_transform_edt(~interior,return_distances=False,return_indices=True)
    gray=rgb.astype(np.float32)@np.array([.2126,.7152,.0722],np.float32)/255;g=gray[tuple(ij)];fine=np.clip(g-cv2.GaussianBlur(g,(0,0),max(.8,s/130)),-.14,.14)
    def sample(x,y):
        u=np.clip(np.rint(x).astype(int),0,w-1);v=np.clip(np.rint(y).astype(int),0,h-1);py,px=ij[:,v,u];return rgb[py,px].astype(float)/255,fine[py,px]
    V=[];C=[];F=[]
    def ring(x,y,z,col):
        start=len(V);V.extend(np.column_stack(((x-(w-1)/2)/s,((h-1)/2-y)/s,z)));C.extend(col);return np.arange(start,start+len(x))
    def connect(a,b):
        for i in range(len(a)):
            j=(i+1)%len(a);F.extend([(a[i],b[i],a[j]),(a[j],b[i],b[j])])
    def cap(a):
        center=len(V);V.append(np.mean(np.asarray(V)[a],axis=0));C.append(np.mean(np.asarray(C)[a],axis=0));F.extend((center,a[i],a[(i+1)%len(a)]) for i in range(len(a)))
    t=np.arange(detail)*2*np.pi/detail
    if kind in ('shield','disk'):
        contours,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);pts=max(contours,key=cv2.contourArea)[:,0,:].astype(float)
        (cx,cy),(a,b),ang=cv2.fitEllipse(pts.astype(np.float32));q=np.deg2rad(ang)
        ex=np.cos(t)*a/2*np.cos(q)-np.sin(t)*b/2*np.sin(q);ey=np.cos(t)*a/2*np.sin(q)+np.sin(t)*b/2*np.cos(q)
        # Right side strip has physical thickness. Front is convex, rear concave for wooden shield.
        offset=(.045*s if kind=='shield' else .0);tilt=.47 if kind=='shield' else .025;dish=.065 if kind=='shield' else .024;thickness=.042 if kind=='shield' else .075
        front_rings=[];back_rings=[];nr=max(16,detail//2)
        for r in np.linspace(1/nr,1,nr):
            x=cx+r*ex-offset*.5*(r**4)*(1+np.maximum(ex/(max(abs(ex))),0));y=cy+r*ey
            col,f=sample(x,y);base=tilt*(x-cx)/s+dish*(1-r*r)
            boss=.075*np.sqrt(np.maximum(0,1-((x-cx+.09*s)/(.115*s))**2-((y-cy+.005*s)/(.115*s))**2)) if kind=='shield' else 0
            rim=.015*np.exp(-((r-.90)/.065)**2);z=base+thickness/2+rim+boss+f*.022
            front_rings.append(ring(x,y,z,col))
            xb=cx+r*ex+offset*.35*r**4;yb=cy+r*ey
            zb=tilt*(xb-cx)/s+dish*(1-r*r)-thickness/2
            if rear=='mirror':bc,_=sample(cx-r*ex,cy+r*ey)
            elif kind=='shield':
                # Interior wood sampled from a strip clear of the boss, metal rim retained.
                u=r*np.cos(t);v0=r*np.sin(t);grain=.07*np.sin(u*105+np.sin(v0*14)*1.6)+.025*np.sin(u*390+v0*17);joint=.19*np.exp(-((np.sin((u+.04)*np.pi*4))/.07)**2);wood=np.array([.36,.245,.145]);bc=np.clip(wood[None,:]*(1+grain[:,None]-joint[:,None]),0,1);bc=np.where((r>.86),col*.84,bc)
            else:
                u=r*np.cos(t);v0=r*np.sin(t);grain=.026*np.sin(91*u+73*v0)+.018*np.cos(139*u-105*v0)+.016*np.sin(212*u+195*v0);bc=np.tile(np.median(rgb[interior],axis=0)/255,(detail,1))*(1+grain[:,None])
            back_rings.append(ring(xb,yb,zb,bc))
        cap(front_rings[0]);cap(back_rings[0])
        for A in (front_rings,back_rings):
            for i in range(len(A)-1):connect(A[i],A[i+1])
        # Separate side band, sampled at its actual projected position on the visible edge.
        a,b=front_rings[-1],back_rings[-1];mid=[]
        for k in (.33,.67):
            va=(1-k)*np.asarray(V)[a]+k*np.asarray(V)[b];col,_=sample(va[:,0]*s+(w-1)/2,(h-1)/2-va[:,1]*s);mid.append(ring(va[:,0]*s+(w-1)/2,(h-1)/2-va[:,1]*s,va[:,2],col))
        for u,v in zip([a]+mid,mid+[b]):connect(u,v)
    else:
        ys=np.where(m.any(1))[0];rows=np.linspace(ys[0],ys[-1],min(240,max(64,h*2)));left=np.min(np.where(m,xx,w),axis=1);right=np.max(np.where(m,xx,-1),axis=1)
        l=gaussian_filter1d(np.interp(rows,ys,left[ys]),.8);r=gaussian_filter1d(np.interp(rows,ys,right[ys]),.8);rings=[]
        for j,y in enumerate(rows):
            center=(l[j]+r[j])/2;half=max((r[j]-l[j])/2,.75);u=np.sin(t);v=np.cos(t);ratio=(y-rows[0])/max(rows[-1]-rows[0],1)
            if kind=='pillar' and (ratio<.13 or ratio>.85):
                scale=1/np.maximum(abs(u)+abs(v),1e-8);u=u*scale;v=v*scale
            x=center+half*u;z=half/s*v*(.92 if kind=='pillar' else .12); yv=np.full(detail,y)
            # Rear sampling is mirrored around each row's center; no hidden-surface claim.
            source_x=np.where(v>=0,x,2*center-x) if rear!='plain' else x;col,f=sample(source_x,yv)
            if rear=='plain':col[v<0]=np.median(rgb[interior],axis=0)/255
            z+=np.sign(v)*f*(.016 if kind=='pillar' else .005);rings.append(ring(x,yv,z,col))
        cap(rings[0]);cap(rings[-1]);
        for i in range(len(rings)-1):connect(rings[i],rings[i+1])
    v=np.array(V,np.float32);f=np.array(F,np.int32);c=np.clip(C,0,1).astype(np.float32)
    # Orient faces consistently by adjacency, then outward; preserve closed topology.
    import trimesh
    mesh=trimesh.Trimesh(v,f,process=False);trimesh.repair.fix_normals(mesh,multibody=True);f=np.asarray(mesh.faces,np.int32)
    return v,f,c,m,{'kind':kind,'rear_rule':rear,'observed_back':False,'watertight':bool(mesh.is_watertight),'volume':float(mesh.volume),'triangles':len(f),'scope':'class prior, projected source colors, reviewed support'}


def emission(rgb, solid):
    """Soft warm-excess alpha over estimated row background; keep isolated components."""
    x=rgb.astype(np.float32)/255;h,w=solid.shape
    border=np.concatenate([x[:,:max(2,w//12)],x[:,-max(2,w//12):]],axis=1);bg=np.median(border,axis=1);bg=gaussian_filter1d(bg,2,axis=0)
    delta=np.maximum(x-bg[:,None,:],0);warm=np.minimum(x[...,0]-x[...,2],x[...,1]-x[...,2]);warm_bg=np.minimum(bg[:,0]-bg[:,2],bg[:,1]-bg[:,2])[:,None]
    strength=np.maximum(warm-warm_bg,0);alpha=np.clip((strength-.012)*4,0,1)*np.clip(delta.max(2)*4,0,1)
    return alpha.astype(np.float32),delta.astype(np.float32)
