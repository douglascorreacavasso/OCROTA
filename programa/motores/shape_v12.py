import cv2
import numpy as np

def polygon(shape,points):
    h,w=shape; m=np.zeros(shape,np.uint8)
    cv2.fillPoly(m,[np.rint(np.array(points)*[w-1,h-1]).astype(np.int32)],1)
    return m.astype(bool)

def disk(shape,points,thickness=.025):
    h,w=shape; p=np.array(points,np.float32)*[w-1,h-1]
    (cx,cy),(a,b),angle=cv2.fitEllipse(p.astype(np.float32))
    yy,xx=np.indices(shape,dtype=np.float32); t=np.deg2rad(angle); u=((xx-cx)*np.cos(t)+(yy-cy)*np.sin(t))/(a/2); v=(-(xx-cx)*np.sin(t)+(yy-cy)*np.cos(t))/(b/2)
    r=np.hypot(u,v); m=r<=1
    # Elliptical projection of a circle is a geometric hypothesis, not measured pose.
    minor,major=min(a,b),max(a,b); tilt=float(np.degrees(np.arccos(np.clip(minor/major,0,1))))
    q=u if a<b else v
    depth=.15+q*np.sin(np.deg2rad(tilt))*major/(2*max(h,w))
    z=(depth+thickness*np.sqrt(np.maximum(0,1-r*r))+.013*np.exp(-((r-.90)/.045)**2))*m
    return m,z.astype(np.float32),r,dict(center=[cx,cy],axes=[a,b],angle=angle,tilt_deg=tilt)

def column(shape,points):
    m=polygon(shape,points); h,w=shape; yy,xx=np.indices(shape,dtype=np.float32); x=xx/(w-1); y=yy/(h-1)
    # Separate cylindrical shaft from two planar faces of capital and plinth.
    shaft=.10+.13*np.sqrt(np.maximum(0,1-((x-.49)/.19)**2))
    planes=.15-.20*np.abs(x-.45)+.06*y
    blend=np.clip(np.minimum((y-.17)/.045,(.79-y)/.05),0,1)
    z=(shaft*blend+planes*(1-blend))*m
    return m,z.astype(np.float32)
