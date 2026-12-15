"""Locate recognized text in calibrated camera coordinates, without fabricating depth."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def locate(words, mask, depth, fx, fy, cx, cy, min_conf=50., min_samples=10):
    if mask.ndim != 2 or depth.shape != mask.shape or not np.isin(mask, [0, 127, 255]).all():
        raise ValueError('Invalid depth or mask.')
    if not np.isfinite([fx, fy, cx, cy, min_conf]).all() or min(fx, fy) <= 0 or not 0 <= min_conf <= 100 or min_samples < 1:
        raise ValueError('Invalid calibration or filter.')
    h, w = mask.shape
    results = []
    for word in words:
        row = dict(word)
        row.update(xyz_m=None, z_p10_p90_m=None, samples=0, status='unknown_layer')
        x0, y0, x1, y1 = word['box']
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
            raise ValueError('Invalid OCR box.')
        confidence = float(word['confidence'])
        layer = word['layer']
        if not np.isfinite(confidence) or confidence < min_conf:
            row['status'] = 'low_ocr_confidence'
        elif layer in ('foreground', 'background'):
            m = mask[y0:y1, x0:x1]
            z = depth[y0:y1, x0:x1]
            valid = (m == (255 if layer == 'foreground' else 0)) & np.isfinite(z) & (z > 0)
            v, u = np.where(valid)
            z = z[valid].astype(np.float64)
            row['samples'] = int(z.size)
            row['status'] = 'insufficient_depth'
            if z.size >= min_samples:
                xyz = np.column_stack(((u+x0-cx)*z/fx, (v+y0-cy)*z/fy, z))
                row['xyz_m'] = np.median(xyz, axis=0).tolist()
                row['z_p10_p90_m'] = np.percentile(z, [10, 90]).tolist()
                row['status'] = 'located'
        results.append(row)
    return results


def report(source, out, fx, fy, cx, cy, min_conf=50., min_samples=10, lang='por+eng'):
    from ocr_camadas import run as ocr_run
    source, out = Path(source), Path(out)
    meta = json.loads((source/'resultado.json').read_text(encoding='utf-8'))
    if meta.get('distance_kind') != 'calibrated_stereo_m':
        raise ValueError('Calibrated stereo required.')
    with Image.open(source/'mascara.png') as im: mask = np.asarray(im.convert('L'))
    depth = np.load(source/'distancia_m.npy', allow_pickle=False)
    words = ocr_run(source, out, lang=lang)['words']
    rows = locate(words, mask, depth, fx, fy, cx, cy, min_conf, min_samples)
    with Image.open(source/'antes.png') as im: image = im.convert('RGB')
    draw = ImageDraw.Draw(image)
    for row in rows:
        x0,y0,x1,y1 = row['box']
        draw.rectangle((x0,y0,x1-1,y1-1), outline='#39ff85' if row['status']=='located' else '#ffb544', width=2)
    image.save(out/'ocr_espacial.png')
    data = {'intrinsics': [fx,fy,cx,cy], 'min_confidence': min_conf, 'min_samples': min_samples,
            'counts': {s: sum(r['status']==s for r in rows) for s in ('located','low_ocr_confidence','unknown_layer','insufficient_depth')}, 'words':rows}
    (out/'ocr_espacial.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source'); p.add_argument('--out',default='resultado-espacial')
    for key in ('fx','fy','cx','cy'): p.add_argument('--'+key,type=float,required=True)
    p.add_argument('--min-conf',type=float,default=50.); p.add_argument('--min-samples',type=int,default=10)
    p.add_argument('--lang',default='por+eng')
    a=p.parse_args(); print(json.dumps(report(a.source,a.out,a.fx,a.fy,a.cx,a.cy,a.min_conf,a.min_samples,a.lang)['counts']))


if __name__=='__main__': main()
