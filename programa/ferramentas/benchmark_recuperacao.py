"""Evaluate added pixels separately from unchanged baseline support."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data
from recuperacao3d import recover, METHODS
from fotometria3d import match
from auto_fotometria import select


def run(out='benchmark-recuperacao'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    l,r,gt=data.stereo_motorcycle();ref=np.isfinite(gt);stats={}
    cases={'original':r,'dark':np.rint(r*.55).astype(np.uint8),'bright':np.rint(np.clip(r*1.25+20,0,255)).astype(np.uint8),'gamma':np.rint(255*(r.astype(np.float32)/255)**1.8).astype(np.uint8)}
    for name,b in cases.items():
        maps={m:match(l,b,m) for m in METHODS};chosen,a,_=select(maps);d,s=recover(maps,chosen)
        old=ref&np.isfinite(a);new=ref&np.isfinite(d);added=ref&(s==2)
        np.testing.assert_array_equal(a[s==1],d[s==1]);assert not (old&~new).any()
        def mae(x,mask):return float(np.abs(x[mask]-gt[mask]).mean()) if mask.any() else None
        stats[name]=dict(selected=chosen,baseline_coverage=float(old.sum()/ref.sum()),new_coverage=float(new.sum()/ref.sum()),added_reference_pixels=int(added.sum()),baseline_mae_px=mae(a,old),new_mae_px=mae(d,new),added_mae_px=mae(d,added))
        before=l.copy();before[~np.isfinite(a)]=(before[~np.isfinite(a)]*.25).astype(np.uint8)
        after=l.copy();after[s==0]=(after[s==0]*.25).astype(np.uint8);after[s==2]=(.4*l[s==2]+.6*np.array([40,255,110])).astype(np.uint8)
        Image.fromarray(np.concatenate([l,b,before,after],axis=1)).save(out/(name+'_comparativo.png'))
    (out/'validacao.json').write_text(json.dumps(stats,indent=2,allow_nan=False),encoding='utf-8')
    return stats

if __name__=='__main__':print(json.dumps(run(),indent=2))
