"""UV unwrapping through xatlas, preserving exact mesh topology correspondence."""
import numpy as np

def unwrap(vertices,faces):
    v=np.asarray(vertices,dtype=np.float32);f=np.asarray(faces)
    if v.ndim!=2 or v.shape[1]!=3 or not 3<=len(v)<=500000 or not np.isfinite(v).all():
        raise ValueError("Finite Nx3 vertices required")
    if f.ndim!=2 or f.shape[1]!=3 or not 1<=len(f)<=1000000 or f.dtype.kind not in "iu" or np.any(f<0) or np.any(f>=len(v)):
        raise ValueError("Valid triangular faces required")
    f=f.astype(np.uint32)
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]
    if np.any(np.linalg.norm(np.cross(b-a,c-a),axis=1)<=1e-12):raise ValueError("Degenerate triangles")
    import xatlas
    mapping,indices,uv=xatlas.parametrize(np.ascontiguousarray(v),np.ascontiguousarray(f))
    mapping=np.asarray(mapping);indices=np.asarray(indices);uv=np.asarray(uv)
    if mapping.ndim!=1 or indices.shape!=f.shape or uv.shape!=(len(mapping),2) or np.any(mapping>=len(v)) or np.any(indices>=len(mapping)) or not np.isfinite(uv).all() or np.any(uv< -1e-5) or np.any(uv>1+1e-5):
        raise RuntimeError("Invalid upstream atlas")
    # xatlas preserves triangle/corner ordering in its index buffer.
    if not np.array_equal(mapping[indices],f):raise RuntimeError("Unexpected upstream topology change")
    return {"schema":"ocrota.uv-atlas.v1","vertices":v[mapping],"faces":indices,"uv":uv,
            "source_vertex_indices":mapping,"texture_baked":False}
