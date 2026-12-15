"""Triangulate visible calibrated depth without bridging layers or depth gaps."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image


def build_mesh(rgb, depth, mask, fx, fy, cx, cy, step=2, jump_m=.03, jump_rel=.03):
    if depth.ndim != 2 or rgb.shape != (*depth.shape, 3) or mask.shape != depth.shape:
        raise ValueError('Incompatible image, depth and mask shapes.')
    if rgb.dtype != np.uint8 or not np.isin(mask, [0, 127, 255]).all():
        raise ValueError('Invalid RGB or layer encoding.')
    if not np.isfinite([fx, fy, cx, cy, jump_m, jump_rel]).all() or min(fx, fy) <= 0 or min(jump_m, jump_rel) < 0:
        raise ValueError('Invalid calibration or discontinuity threshold.')
    if not isinstance(step, int) or step < 1:
        raise ValueError('Invalid sampling step.')
    z = depth[::step, ::step].astype(np.float64)
    layers = mask[::step, ::step]
    valid = np.isfinite(z) & (z > 0) & (layers != 127)
    v, u = np.where(valid)
    d = z[valid]
    xyz = np.column_stack(((u*step-cx)*d/fx, (v*step-cy)*d/fy, d)).astype('<f4')
    if not np.isfinite(xyz).all():
        raise ValueError('Coordinate overflow.')
    colors = rgb[::step, ::step][valid]
    labels = layers[valid]
    idx = np.full(z.shape, -1, dtype=np.int64)
    idx[valid] = np.arange(len(xyz))
    a,b,c,e = idx[:-1,:-1],idx[:-1,1:],idx[1:,:-1],idx[1:,1:]
    candidates = np.concatenate([np.stack([a,c,b],axis=-1).reshape(-1,3), np.stack([b,c,e],axis=-1).reshape(-1,3)])
    candidates = candidates[(candidates >= 0).all(axis=1)]
    same = (labels[candidates] == labels[candidates[:, :1]]).all(axis=1)
    depths = xyz[candidates, 2]
    spread = np.ptp(depths, axis=1)
    accepted = same & (spread <= jump_m + jump_rel * depths.min(axis=1))
    faces = candidates[accepted].astype('<i4')
    stats = {'vertices': len(xyz), 'faces': len(faces), 'valid_candidates': len(candidates),
             'rejected_layer': int((~same).sum()), 'rejected_depth': int((same & ~accepted).sum()),
             'foreground_faces': int((labels[faces[:,0]] == 255).sum())}
    return xyz, colors, labels, faces, stats


def write_mesh(path, xyz, colors, labels, faces):
    vertices = np.empty(len(xyz), dtype=[('x','<f4'),('y','<f4'),('z','<f4'),('red','u1'),('green','u1'),('blue','u1'),('layer','u1')])
    for i,k in enumerate(('x','y','z')): vertices[k] = xyz[:,i]
    for i,k in enumerate(('red','green','blue')): vertices[k] = colors[:,i]
    vertices['layer'] = labels
    triangles = np.empty(len(faces), dtype=[('count','u1'),('indices','<i4',(3,))])
    triangles['count'] = 3; triangles['indices'] = faces
    header = (f'ply\nformat binary_little_endian 1.0\ncomment visible surface in meters\nelement vertex {len(xyz)}\n'
              'property float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nproperty uchar layer\n'
              f'element face {len(faces)}\nproperty list uchar int vertex_indices\nend_header\n')
    with open(path,'wb') as f:
        f.write(header.encode('ascii')); vertices.tofile(f); triangles.tofile(f)


def run(source, out, fx, fy, cx, cy, step=2, jump_m=.03, jump_rel=.03):
    source, out = Path(source), Path(out)
    meta = json.loads((source/'resultado.json').read_text(encoding='utf-8'))
    if meta.get('distance_kind') != 'calibrated_stereo_m':
        raise ValueError('Calibrated stereo required.')
    with Image.open(source/'antes.png') as im: rgb = np.asarray(im.convert('RGB'))
    with Image.open(source/'mascara.png') as im: mask = np.asarray(im.convert('L'))
    depth = np.load(source/'distancia_m.npy', allow_pickle=False)
    xyz, colors, labels, faces, stats = build_mesh(rgb,depth,mask,fx,fy,cx,cy,step,jump_m,jump_rel)
    out.mkdir(parents=True, exist_ok=True)
    write_mesh(out/'malha.ply',xyz,colors,labels,faces)
    stats.update(step=step, jump_m=jump_m, jump_rel=jump_rel, intrinsics=[fx,fy,cx,cy])
    (out/'malha.json').write_text(json.dumps(stats,indent=2,allow_nan=False),encoding='utf-8')
    return stats


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source'); p.add_argument('--out',default='resultado-malha')
    for key in ('fx','fy','cx','cy'): p.add_argument('--'+key,type=float,required=True)
    p.add_argument('--step',type=int,default=2); p.add_argument('--jump-m',type=float,default=.03); p.add_argument('--jump-rel',type=float,default=.03)
    a=p.parse_args(); print(json.dumps(run(a.source,a.out,a.fx,a.fy,a.cx,a.cy,a.step,a.jump_m,a.jump_rel),indent=2))


if __name__=='__main__': main()
