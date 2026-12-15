"""Sensitivity to controlled exposure changes on real stereo photographs."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data
from fotometria3d import match


def run(out='benchmark-fotometria'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    left,right,gt=data.stereo_motorcycle()
    reference=np.isfinite(gt)
    scenarios={'original':right,'dark':np.rint(right*.55).astype(np.uint8),
               'bright':np.rint(np.clip(right*1.25+20,0,255)).astype(np.uint8),
               'gamma':np.rint(255*(right.astype(np.float32)/255)**1.8).astype(np.uint8)}
    results={}
    for name,r in scenarios.items():
        maps={method:match(left,r,method) for method in ('none','percentile','clahe')}
        common=reference & np.logical_and.reduce([np.isfinite(d) for d in maps.values()])
        stats={};panels=[left,r]
        for method,d in maps.items():
            ok=reference&np.isfinite(d)
            stats[method]={'coverage':float(ok.sum()/reference.sum()),'mae_px':float(np.mean(np.abs(d[ok]-gt[ok]))) if ok.any() else None,
                           'common_mae_px':float(np.mean(np.abs(d[common]-gt[common]))) if common.any() else None}
            overlay=left.copy();overlay[~np.isfinite(d)]=(overlay[~np.isfinite(d)]*.25).astype(np.uint8);panels.append(overlay)
        results[name]={'common_pixels':int(common.sum()),'methods':stats}
        Image.fromarray(np.concatenate(panels,axis=1)).save(out/(name+'_comparativo.png'))
    (out/'validacao.json').write_text(json.dumps(results,indent=2,allow_nan=False),encoding='utf-8')
    return results


if __name__=='__main__': print(json.dumps(run(),indent=2))
