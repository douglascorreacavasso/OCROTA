"""OCROTA: subpixel silhouette and curved line evidence; not measured depth."""
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

def curves(rgb, mask, scale=2):
    if rgb.shape[:2]!=mask.shape or scale not in (1,2,3) or not np.any(mask): raise ValueError('Invalid ROI')
    mask=np.asarray(mask,bool); h,w=mask.shape
    # Padded signed distance retains interior holes and external boundary.
    p=np.pad(mask,2); sd=distance_transform_edt(p)-distance_transform_edt(~p); sd=(sd-np.sign(sd)*.5)[2:-2,2:-2].astype(np.float32)
    if mask.all(): sd[:]=4
    field=cv2.resize(sd,(w*scale,h*scale),interpolation=cv2.INTER_CUBIC)
    smooth=cv2.GaussianBlur(field,(0,0),.65*scale)
    # Retain thin features; do not replace corners with broad rounded contours.
    field=.7*field+.3*smooth
    alpha=np.clip(.5+field*scale,0,1)
    g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    g=cv2.GaussianBlur(g,(0,0),.85)
    gx=cv2.Sobel(g,cv2.CV_32F,1,0,scale=.125); gy=cv2.Sobel(g,cv2.CV_32F,0,1,scale=.125)
    a,b,c=[cv2.GaussianBlur(q,(0,0),1.5) for q in (gx*gx,gx*gy,gy*gy)]
    angle=.5*np.arctan2(2*b,a-c)
    coherence=np.sqrt((a-c)**2+4*b*b)/(a+c+1e-8)
    # Curvature of the unoriented line field; avoids pi-angle discontinuity.
    tx,ty=-np.sin(angle),np.cos(angle)
    u,v=np.cos(2*angle),np.sin(2*angle)
    uy,ux=np.gradient(u);vy,vx=np.gradient(v)
    turn=.5*np.abs(u*(vx*tx+vy*ty)-v*(ux*tx+uy*ty))
    strength=np.hypot(gx,gy); ridge=np.clip(strength/(np.percentile(strength[mask],90)+1e-6),0,1)*coherence*mask
    return dict(alpha=alpha,field=field,ridge=ridge,turn=turn,angle=angle,coherence=coherence,scope='visible silhouette and tangent field; not metric geometry')
