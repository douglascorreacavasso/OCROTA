"""Orthographic software renderer: solid geometry casts onto actual receiver planes."""
import numpy as np
import cv2
from numba import njit

@njit(cache=True)
def raster(p,f,c,n,size):
    depth=np.full((size,size),-1e6,np.float32);col=np.zeros((size,size,3),np.float32);normal=np.zeros_like(col)
    for face in f:
        a,b,d=p[face[0]],p[face[1]],p[face[2]];den=(b[1]-d[1])*(a[0]-d[0])+(d[0]-b[0])*(a[1]-d[1])
        if abs(den)<1e-8:continue
        for y in range(max(0,int(np.floor(min(a[1],b[1],d[1])))),min(size,int(np.ceil(max(a[1],b[1],d[1])))+1)):
            for x in range(max(0,int(np.floor(min(a[0],b[0],d[0])))),min(size,int(np.ceil(max(a[0],b[0],d[0])))+1)):
                u=((b[1]-d[1])*(x+.5-d[0])+(d[0]-b[0])*(y+.5-d[1]))/den;v=((d[1]-a[1])*(x+.5-d[0])+(a[0]-d[0])*(y+.5-d[1]))/den;w=1-u-v
                if min(u,v,w)<-1e-6:continue
                z=u*a[2]+v*b[2]+w*d[2]
                if z>depth[y,x]:
                    depth[y,x]=z
                    for k in range(3):col[y,x,k]=u*c[face[0],k]+v*c[face[1],k]+w*c[face[2],k];normal[y,x,k]=u*n[face[0],k]+v*n[face[1],k]+w*n[face[2],k]
    return col,normal,depth


def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)

def render(v,f,c,angle=0,elevation=0,size=420,light=(.5,.75,.85),background=(.16,.18,.21),clay=False,shadow=True,wall_gap=.07,wall_shadow=.48,floor_shadow=.55):
    if not 64<=size<=1024 or wall_gap<=0:raise ValueError('invalid scene')
    t,p=np.deg2rad([angle,elevation]);R=np.array([[np.cos(t),0,np.sin(t)],[0,1,0],[-np.sin(t),0,np.cos(t)]]);P=np.array([[1,0,0],[0,np.cos(p),-np.sin(p)],[0,np.sin(p),np.cos(p)]]);R=P@R
    q=v@R.T;N=np.zeros_like(v);a=v[f];fn=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    for k in range(3):np.add.at(N,f[:,k],fn)
    N=unit(N)@R.T;L=unit(np.array(light,float));U=unit(np.cross([0,1,0],L));B=np.cross(L,U);basis=np.stack([U,B,L]);scale=size*.73;mid=size*.5;cy=size*.46
    def project(q,scale,mid,cy):return np.column_stack([q[:,0]*scale+mid,-q[:,1]*scale+cy,q[:,2]]).astype(np.float32)
    col,n,z=raster(project(q,scale,mid,cy),f,c,N.astype(np.float32),size);m=z>-1e5;n=unit(n)
    # Light-space z buffer records actual blockers; the wall and floor never cast onto the asset.
    ss=640;ls=ss*.32;lp=q@basis.T;_,_,sd=raster(project(lp,ls,ss/2,ss/2),f,c,N.astype(np.float32),ss)
    yy,xx=np.indices((size,size),dtype=np.float32);X=(xx+.5-mid)/scale;Y=(cy-yy-.5)/scale
    def visibility(Z,bias=.008):
        pts=np.stack([X,Y,Z],-1)@basis.T;px=(pts[...,0]*ls+ss/2-.5).astype(np.float32);py=(-pts[...,1]*ls+ss/2-.5).astype(np.float32)
        d=cv2.remap(sd,px,py,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=-1e6)
        return (d<=pts[...,2]+bias).astype(np.float32)
    wall_z=float(q[:,2].min()-wall_gap);W=np.full_like(X,wall_z);floor_normal=R@np.array([0,1,0]);floor_y=float(v[:,1].min()-.008)
    if floor_normal[2]>.001:
        fz=(floor_y-floor_normal[0]*X-floor_normal[1]*Y)/floor_normal[2];floor=(fz>W)&(fz<2.7)
    else:fz=W;floor=Y<floor_y
    recv=np.where(floor,fz,W);vis=visibility(recv) if shadow else np.ones_like(X);soft=cv2.GaussianBlur(vis,(0,0),max(1,size/160))
    bg=np.broadcast_to(np.asarray(background,float),(size,size,3)).copy();bg*= (1.10-.20*yy/size)[...,None];bg=np.where(floor[...,None],bg*1.19,bg);strength=np.where(floor,floor_shadow,wall_shadow);bg*= (1-strength*(1-soft))[...,None]
    self_vis=visibility(np.where(m,z,0),.012) if shadow else np.ones_like(X);diff=np.maximum(0,n@L)*self_vis
    if clay:col[:]=[.73,.72,.68];col*= (.26+.74*diff)[...,None]
    else:col*= (.88+.12*diff)[...,None] # reference colors already include illumination
    img=np.where(m[...,None],col,bg)
    return np.uint8(np.clip(img*255+.5,0,255)),m,{'receiver_shadow_pixels':int(((soft<.85)&~m&(strength>0)).sum()),'solid_pixels':int(m.sum())}
