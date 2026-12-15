"""Measure visible labeled regions in calibrated camera coordinates."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def measure(labels, depth, fx, fy, cx, cy):
    if labels.ndim != 2 or labels.shape != depth.shape or labels.dtype.kind not in 'iu' or np.any(labels < 0):
        raise ValueError('Invalid region labels or depth shape.')
    if not np.isfinite([fx, fy, cx, cy]).all() or min(fx, fy) <= 0:
        raise ValueError('Invalid camera intrinsics.')
    ys, xs = np.where(labels > 0)
    ids = labels[ys, xs]
    order = np.argsort(ids, kind='stable')
    ys, xs, ids = ys[order], xs[order], ids[order]
    rows = []
    for group in np.split(np.arange(len(ids)), np.flatnonzero(np.diff(ids))+1):
        if not len(group):
            continue
        y, x = ys[group], xs[group]
        z = depth[y, x].astype(np.float64)
        ok = np.isfinite(z) & (z > 0)
        row = dict(id=int(ids[group[0]]), pixels=len(group), valid_samples=int(ok.sum()),
                   valid_fraction=float(ok.mean()), center_xyz_m=None, span_p10_p90_xyz_m=None,
                   z_median_m=None, radial_median_m=None, label_anchor_xy=None)
        if ok.any():
            x, y, z = x[ok], y[ok], z[ok]
            xyz = np.column_stack(((x-cx)*z/fx, (y-cy)*z/fy, z))
            if not np.isfinite(xyz).all():
                raise ValueError('Coordinate overflow.')
            q = np.percentile(xyz, [10,50,90], axis=0)
            anchor = np.argmin((x-np.median(x))**2+(y-np.median(y))**2)
            row.update(center_xyz_m=q[1].tolist(), span_p10_p90_xyz_m=(q[2]-q[0]).tolist(),
                       z_median_m=float(q[1,2]), radial_median_m=float(np.median(np.linalg.norm(xyz,axis=1))),
                       label_anchor_xy=[int(x[anchor]),int(y[anchor])])
        rows.append(row)
    return rows


def run(source, regions, out, fx, fy, cx, cy):
    source, regions, out = map(Path, (source, regions, out))
    meta = json.loads((source/'resultado.json').read_text(encoding='utf-8'))
    if meta.get('distance_kind') != 'calibrated_stereo_m':
        raise ValueError('Calibrated stereo required; relative depth cannot measure meters.')
    labels = np.load(regions/'regioes.npy', allow_pickle=False)
    depth = np.load(source/'distancia_m.npy', allow_pickle=False)
    with Image.open(source/'antes.png') as im: image = im.convert('RGB')
    if labels.shape != (image.height,image.width):
        raise ValueError('Image and regions have different dimensions.')
    rows = measure(labels, depth, fx, fy, cx, cy)
    after = image.copy(); draw = ImageDraw.Draw(after)
    for row in rows:
        if row['label_anchor_xy'] is not None:
            draw.text(tuple(row['label_anchor_xy']), f"{row['id']}: {row['z_median_m']:.2f} m", fill='white', stroke_width=2, stroke_fill='black')
    comparison = Image.new('RGB',(image.width*2,image.height))
    comparison.paste(image,(0,0)); comparison.paste(after,(image.width,0))
    out.mkdir(parents=True,exist_ok=True)
    comparison.save(out/'medidas_comparativo.png')
    result = dict(intrinsics=[fx,fy,cx,cy], units='m', regions=rows)
    (out/'medidas.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    return result


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source'); p.add_argument('regions'); p.add_argument('--out',default='resultado-medidas')
    for key in ('fx','fy','cx','cy'): p.add_argument('--'+key,type=float,required=True)
    a=p.parse_args(); print(len(run(a.source,a.regions,a.out,a.fx,a.fy,a.cx,a.cy)['regions']),'regions')
