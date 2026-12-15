"""Export metric RGB point clouds from OCROTA calibrated stereo reports."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image


def points(rgb, depth, mask, fx, fy, cx, cy, step=2, layer='all'):
    if depth.ndim != 2 or mask.shape != depth.shape or rgb.shape != (*depth.shape, 3):
        raise ValueError('Image, depth and mask dimensions differ.')
    if rgb.dtype != np.uint8 or not np.isin(mask, [0, 127, 255]).all():
        raise ValueError('Invalid RGB or layer encoding.')
    if not np.isfinite([fx, fy, cx, cy]).all() or min(fx, fy) <= 0:
        raise ValueError('Invalid camera intrinsics.')
    if not isinstance(step, int) or step < 1 or layer not in ('all', 'foreground', 'background'):
        raise ValueError('Invalid sampling or layer.')
    d = depth[::step, ::step]
    m = mask[::step, ::step]
    valid = np.isfinite(d) & (d > 0) & (m != 127)
    if layer != 'all':
        valid &= m == (255 if layer == 'foreground' else 0)
    v, u = np.where(valid)
    z = d[valid].astype(np.float64)
    xyz = np.column_stack(((u*step-cx)*z/fx, (v*step-cy)*z/fy, z)).astype('<f4')
    if not np.isfinite(xyz).all():
        raise ValueError('Coordinate overflow.')
    return xyz, rgb[::step, ::step][valid], m[valid]


def write_ply(path, xyz, colors, labels):
    data = np.empty(len(xyz), dtype=[('x','<f4'),('y','<f4'),('z','<f4'),('red','u1'),('green','u1'),('blue','u1'),('layer','u1')])
    for i, key in enumerate(('x','y','z')): data[key] = xyz[:, i]
    for i, key in enumerate(('red','green','blue')): data[key] = colors[:, i]
    data['layer'] = labels
    header = ('ply\nformat binary_little_endian 1.0\ncomment meters; x right y down z forward\n'
              f'element vertex {len(data)}\nproperty float x\nproperty float y\nproperty float z\n'
              'property uchar red\nproperty uchar green\nproperty uchar blue\nproperty uchar layer\nend_header\n')
    with open(path, 'wb') as f:
        f.write(header.encode('ascii')); data.tofile(f)


def run(source, out, fx, fy, cx, cy, step=2, layer='all'):
    source, out = Path(source), Path(out)
    meta = json.loads((source/'resultado.json').read_text(encoding='utf-8'))
    if meta.get('distance_kind') != 'calibrated_stereo_m':
        raise ValueError('Metric stereo required; relative depth is not geometry in meters.')
    with Image.open(source/'antes.png') as im: rgb = np.asarray(im.convert('RGB'))
    with Image.open(source/'mascara.png') as im: mask = np.asarray(im.convert('L'))
    depth = np.load(source/'distancia_m.npy', allow_pickle=False)
    xyz, colors, labels = points(rgb, depth, mask, fx, fy, cx, cy, step, layer)
    out.mkdir(parents=True, exist_ok=True)
    write_ply(out/'nuvem.ply', xyz, colors, labels)
    report = {'vertices': len(xyz), 'foreground': int((labels == 255).sum()), 'background': int((labels == 0).sum()),
              'step': step, 'layer': layer, 'units': 'm', 'intrinsics': [fx, fy, cx, cy],
              'bounds_xyz_m': [xyz.min(axis=0).tolist(), xyz.max(axis=0).tolist()] if len(xyz) else None}
    (out/'nuvem.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source'); p.add_argument('--out', default='resultado-nuvem')
    for key in ('fx','fy','cx','cy'): p.add_argument('--'+key, type=float, required=True)
    p.add_argument('--step', type=int, default=2); p.add_argument('--layer', choices=['all','foreground','background'], default='all')
    a = p.parse_args(); print(json.dumps(run(a.source,a.out,a.fx,a.fy,a.cx,a.cy,a.step,a.layer),indent=2))


if __name__ == '__main__': main()
