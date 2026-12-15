"""Reproduce regional quality screening on real Motorcycle stereo."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data
from confianca3d import run
from visao3d import metric_depth

def benchmark(out='benchmark-confianca'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    l,r,gt=data.stereo_motorcycle()
    Image.fromarray(l).save(out/'left.png');Image.fromarray(r).save(out/'right.png')
    result=run(out/'left.png',out/'right.png',out,994.978,.193001,31.086,
               min_samples=30,min_fraction=.6,max_shift_m=.15,max_spread_m=.5)
    target=metric_depth(gt,994.978,.193001,31.086)
    labels=np.load(out/'regioes.npy',allow_pickle=False)
    rows=[]
    for row in result['regions']:
        region=(labels==row['id']) & np.isfinite(target)
        if region.sum()<30:continue
        ref=float(np.median(target[region]))
        rows.append(dict(id=row['id'],reference_z_m=ref,before_error_m=abs(row['raw_z_m']-ref),
                         after_error_m=None if row['accepted_z_m'] is None else abs(row['accepted_z_m']-ref),status=row['status']))
    accepted=[r for r in rows if r['after_error_m'] is not None];review=[r for r in rows if r['after_error_m'] is None]
    def stats(v):return dict(mean=float(np.mean(v)),median=float(np.median(v)),maximum=float(np.max(v))) if v else None
    report=dict(scene='Middlebury Motorcycle',regions=len(result['regions']),accepted=result['accepted'],review=result['review'],
                reference_regions=len(rows),all_before=stats([r['before_error_m'] for r in rows]),
                accepted_before=stats([r['before_error_m'] for r in accepted]),accepted_after=stats([r['after_error_m'] for r in accepted]),
                review_before=stats([r['before_error_m'] for r in review]),rows=rows)
    (out/'validacao.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report

if __name__=='__main__': print(json.dumps(benchmark(),indent=2))
