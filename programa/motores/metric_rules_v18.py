"""V18 shared metric rules; no automatic semantic classifier."""
import numpy as np

def course_plan(length, width=.10):
    if not np.isfinite([length,width]).all() or length<=0 or width<=0: raise ValueError('Invalid scale')
    count=int(np.floor(length/width+1e-9)); remainder=max(0.,length-count*width)
    return dict(full=count,partial=remainder,visible=count+int(remainder>1e-8))

def surface_boundaries(vertices,faces,labels):
    v=np.asarray(vertices,float);f=np.asarray(faces,int)
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all() or f.ndim!=2 or f.shape[1]!=3 or len(labels)!=len(f) or np.any(f<0) or np.any(f>=len(v)):raise ValueError('Invalid mesh')
    edges={}
    for tri,label in zip(f,labels):
        for a,b in zip(tri,np.roll(tri,-1)):
            edges.setdefault(tuple(sorted((int(a),int(b)))),[]).append(label)
    boundaries=[edge for edge,slots in edges.items() if len(slots)==2 and slots[0]!=slots[1]]
    return dict(boundaries=boundaries,boundary_length=sum(float(np.linalg.norm(v[a]-v[b])) for a,b in boundaries),open_edges=sum(len(x)==1 for x in edges.values()),nonmanifold_edges=sum(len(x)>2 for x in edges.values()))

def directional_projection(vertices,light):
    v=np.asarray(vertices,float);L=np.asarray(light,float)
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all() or L.shape!=(3,) or not np.isfinite(L).all() or L[1]<=0:raise ValueError('Invalid projection')
    return v-v[:,1:2]*L/L[1]

def assess_identity(expected,user_label):
    return dict(expected=expected,observed_label=user_label,accepted=expected==user_label,review_required=True)
