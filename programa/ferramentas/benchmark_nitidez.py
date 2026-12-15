import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from skimage import data
from nitidez3d import balance,choose_profile


def run(out, matcher, selector):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    l,r,gt=data.stereo_motorcycle();ref=np.isfinite(gt);stats={}
    cases={'original':(l,r),'right_mild':(l,cv2.GaussianBlur(r,(0,0),.8)),
           'right_strong':(l,cv2.GaussianBlur(r,(0,0),1.6)),
           'left_strong':(cv2.GaussianBlur(l,(0,0),1.6),r),
           'both_blurred':(cv2.GaussianBlur(l,(0,0),1.6),cv2.GaussianBlur(r,(0,0),1.6))}
    for name,(a,b) in cases.items():
        x,y,meta=balance(a,b)
        p,old=choose_profile(a,b,matcher,selector);q,new=choose_profile(x,y,matcher,selector)
        common=ref&np.isfinite(old)&np.isfinite(new)
        def metric(d):
            ok=ref&np.isfinite(d)
            return dict(coverage=float(ok.sum()/ref.sum()),mae_px=float(np.abs(d[ok]-gt[ok]).mean()) if ok.any() else None,common_mae_px=float(np.abs(d[common]-gt[common]).mean()) if common.any() else None)
        stats[name]=dict(diagnostic=meta,profile_before=p,profile_after=q,before=metric(old),after=metric(new),common_pixels=int(common.sum()))
        panels=[a,b]
        for d in (old,new):
            overlay=a.copy();overlay[~np.isfinite(d)]=(overlay[~np.isfinite(d)]*.25).astype(np.uint8);panels.append(overlay)
        Image.fromarray(np.concatenate(panels,axis=1)).save(out/(name+'_comparativo.png'))
    (out/'validacao.json').write_text(json.dumps(stats,indent=2,allow_nan=False),encoding='utf-8')
    return stats

if __name__=='__main__':
    from fotometria3d import match
    from auto_fotometria import select
    print(json.dumps(run('benchmark-nitidez',match,select),indent=2))
