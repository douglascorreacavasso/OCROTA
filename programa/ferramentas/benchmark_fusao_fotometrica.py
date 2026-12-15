"""Compare automatic global profile with per-pixel profile consensus."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data
from fotometria3d import match
from auto_fotometria import select
from fusao_fotometrica import fuse, METHODS


def run(out='benchmark-fusao'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    l,r,gt=data.stereo_motorcycle();ref=np.isfinite(gt);stats={}
    for name,b in {'original':r,'dark':np.rint(r*.55).astype(np.uint8),'bright':np.rint(np.clip(r*1.25+20,0,255)).astype(np.uint8),'gamma':np.rint(255*(r.astype(np.float32)/255)**1.8).astype(np.uint8)}.items():
        maps={m:match(l,b,m) for m in METHODS}
        chosen,a,_=select(maps);d,_,_=fuse(maps)
        common=ref&np.isfinite(a)&np.isfinite(d)
        def metric(x):
            ok=ref&np.isfinite(x)
            return dict(coverage=float(ok.sum()/ref.sum()),mae_px=float(np.abs(x[ok]-gt[ok]).mean()) if ok.any() else None,
                        common_mae_px=float(np.abs(x[common]-gt[common]).mean()) if common.any() else None)
        stats[name]=dict(selected=chosen,before=metric(a),after=metric(d),common_pixels=int(common.sum()))
        panels=[l,b]
        for x in (a,d):
            p=l.copy();p[~np.isfinite(x)]=(p[~np.isfinite(x)]*.25).astype(np.uint8);panels.append(p)
        Image.fromarray(np.concatenate(panels,axis=1)).save(out/(name+'_comparativo.png'))
    (out/'validacao.json').write_text(json.dumps(stats,indent=2,allow_nan=False),encoding='utf-8')
    return stats


if __name__=='__main__':print(json.dumps(run(),indent=2))
