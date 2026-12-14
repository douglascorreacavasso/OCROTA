"""Evaluate selective stereo consensus using real Middlebury reference."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data
from consenso3d import run
from visao3d import metric_depth


def main(out='benchmark-consenso'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    left,right,gt=data.stereo_motorcycle()
    Image.fromarray(left).save(out/'left.png');Image.fromarray(right).save(out/'right.png')
    calibration=(994.978,.193001,31.086)
    rows=run(out/'left.png',out/'right.png',out,*calibration)
    target=metric_depth(gt,*calibration)
    reference=np.isfinite(target)
    labels=np.load(out/'labels.npy',allow_pickle=False)
    result={}
    for name,file,region_rows in [('raw','raw.npy',None),('lr','checked.npy',rows['before']),('consensus','consensus.npy',rows['after'])]:
        d=np.load(out/file,allow_pickle=False);depth=metric_depth(d,*calibration)
        ok=reference&np.isfinite(depth)
        stats=dict(coverage=float(ok.sum()/reference.sum()),mae_px=float(np.mean(np.abs(d[ok]-gt[ok]))),
                   mae_m=float(np.mean(np.abs(depth[ok]-target[ok]))))
        if region_rows is not None:
            errors=[]
            for row in region_rows:
                mask=(labels==row['id'])&reference
                if row['accepted_z_m'] is not None and mask.sum()>=30:
                    errors.append(abs(row['accepted_z_m']-float(np.median(target[mask]))))
            stats.update(accepted_regions=sum(r['status']=='accepted' for r in region_rows),
                         review_regions=sum(r['status']=='review' for r in region_rows),
                         mean_region_error_m=float(np.mean(errors)) if errors else None,
                         max_region_error_m=max(errors) if errors else None)
        result[name]=stats
    (out/'validacao.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
