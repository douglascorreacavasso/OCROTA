"""Local OCR with explicit foreground/background/unknown association."""
import argparse
import csv
import io
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def recognize(image, lang='por+eng', psm=11, executable='tesseract', oem=None, tessdata_dir=None):
    if not 0 <= psm <= 13:
        raise ValueError('Invalid Tesseract PSM.')
    buffer = io.BytesIO()
    image.convert('RGB').save(buffer, format='PNG')
    command = [executable, 'stdin', 'stdout', '-l', lang, '--psm', str(psm)]
    if oem is not None:
        if type(oem) is not int or not 0 <= oem <= 3:
            raise ValueError('Invalid Tesseract OEM.')
        command += ['--oem', str(oem)]
    if tessdata_dir is not None:
        tessdata_dir = Path(tessdata_dir).resolve()
        if not tessdata_dir.is_dir():
            raise ValueError('Explicit tessdata directory does not exist.')
        command += ['--tessdata-dir', str(tessdata_dir)]
    command += ['tsv']
    try:
        result = subprocess.run(command, input=buffer.getvalue(), capture_output=True, timeout=120, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError('Tesseract not installed or not on PATH.') from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(exc.stderr.decode('utf-8', errors='replace').strip()) from exc
    words = []
    for row in csv.DictReader(io.StringIO(result.stdout.decode('utf-8')), delimiter='\t', quoting=csv.QUOTE_NONE):
        if row['level'] != '5' or not row['text'].strip():
            continue
        x, y, w, h = (int(row[k]) for k in ('left', 'top', 'width', 'height'))
        confidence = float(row['conf'])
        if np.isfinite(confidence) and confidence >= 0 and w > 0 and h > 0:
            words.append({'text': row['text'].strip(), 'confidence': confidence, 'box': [x, y, x+w, y+h]})
    return words


def associate(words, mask, meters=None, min_fraction=.7):
    if mask.ndim != 2 or not np.isin(mask, [0, 127, 255]).all():
        raise ValueError('Expected mask values 0, 127 and 255.')
    if not .5 < min_fraction <= 1:
        raise ValueError('Minimum fraction must be in (0.5, 1].')
    if meters is not None and meters.shape != mask.shape:
        raise ValueError('Metric map shape mismatch.')
    h, w = mask.shape
    output = []
    for word in words:
        x0, y0, x1, y1 = word['box']
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
            raise ValueError('OCR box outside image.')
        patch = mask[y0:y1, x0:x1]
        fractions = {name: float((patch == code).mean()) for name, code in [('foreground', 255), ('background', 0), ('unknown', 127)]}
        layer = next((name for name in ('foreground', 'background') if fractions[name] >= min_fraction), 'unknown')
        distance = None
        if meters is not None and layer != 'unknown':
            depth = meters[y0:y1, x0:x1]
            code = 255 if layer == 'foreground' else 0
            valid = depth[(patch == code) & np.isfinite(depth) & (depth > 0)]
            if valid.size:
                distance = float(np.median(valid))
        output.append({**word, 'layer': layer, 'fractions': fractions, 'median_distance_m': distance})
    return output


def run(source, out, lang='por+eng', psm=11, min_fraction=.7, executable='tesseract', oem=None, tessdata_dir=None):
    source, out = Path(source), Path(out)
    with Image.open(source / 'antes.png') as im:
        image = im.convert('RGB')
    with Image.open(source / 'mascara.png') as im:
        mask = np.asarray(im.convert('L'))
    if mask.shape != (image.height, image.width):
        raise ValueError('Image and mask dimensions differ.')
    meta = json.loads((source / 'resultado.json').read_text(encoding='utf-8'))
    meters = np.load(source / 'distancia_m.npy', allow_pickle=False) if meta['distance_kind'] == 'calibrated_stereo_m' else None
    words = associate(recognize(image, lang, psm, executable, oem, tessdata_dir), mask, meters, min_fraction)
    before, after = image.copy(), image.copy()
    a, b = ImageDraw.Draw(before), ImageDraw.Draw(after)
    palette = {'foreground': '#36ff80', 'background': '#529bff', 'unknown': '#ffba44'}
    for word in words:
        x0, y0, x1, y1 = word['box']
        box = (x0, y0, x1-1, y1-1)
        a.rectangle(box, outline='white', width=2)
        b.rectangle(box, outline=palette[word['layer']], width=2)
    out.mkdir(parents=True, exist_ok=True)
    before.save(out / 'ocr_antes.png'); after.save(out / 'ocr_depois.png')
    comparison = Image.new('RGB', (image.width*2, image.height))
    comparison.paste(before, (0, 0)); comparison.paste(after, (image.width, 0))
    comparison.save(out / 'ocr_comparativo.png')
    report = {'words': words, 'counts': {layer: sum(w['layer'] == layer for w in words) for layer in palette}, 'min_fraction': min_fraction, 'language': lang}
    (out / 'ocr.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', help='Directory generated by visao3d.py')
    p.add_argument('--out', default='resultado-ocr'); p.add_argument('--lang', default='por+eng')
    p.add_argument('--psm', type=int, default=11); p.add_argument('--min-fraction', type=float, default=.7)
    p.add_argument('--tesseract', default='tesseract'); p.add_argument('--oem', type=int); p.add_argument('--tessdata-dir')
    args = p.parse_args()
    print(json.dumps(run(args.source, args.out, args.lang, args.psm, args.min_fraction, args.tesseract, args.oem, args.tessdata_dir)['counts']))


if __name__ == '__main__':
    main()
