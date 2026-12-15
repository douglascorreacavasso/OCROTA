"""Optional stereo sharpness diagnostics and conservative blur matching."""
import cv2
import numpy as np


def sharpness(rgb):
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8 or min(rgb.shape[:2]) < 16:
        raise ValueError('Expected RGB uint8 image at least 16 x 16.')
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    # Ignore border effects. Normalize by contrast to reduce exposure sensitivity.
    lo, hi = np.percentile(gray, [2, 98])
    if hi-lo < 8:
        return None
    gray = np.clip((gray-lo)/(hi-lo),0,1).astype(np.float32)
    lap = cv2.Laplacian(gray, cv2.CV_32F)[4:-4,4:-4]
    return float(np.mean(lap*lap))


def balance(left, right, ratio_threshold=2., sigmas=(.5,.8,1.,1.3,1.6,2.)):
    if left.shape != right.shape or not np.isfinite(ratio_threshold) or ratio_threshold <= 1:
        raise ValueError('Invalid pair or ratio threshold.')
    sigmas = tuple(sigmas)
    if not sigmas or any(not np.isfinite(s) or s <= 0 or s > 5 for s in sigmas):
        raise ValueError('Invalid blur candidates.')
    a,b = sharpness(left),sharpness(right)
    meta = dict(left_score=a,right_score=b,side=None,sigma=0.,status='unchanged')
    if a is None or b is None or min(a,b) <= 1e-9:
        meta['status']='insufficient_texture'
        return left,right,meta
    if max(a,b)/min(a,b) < ratio_threshold:
        return left,right,meta
    side = 'left' if a>b else 'right'
    source,target = (left,b) if side=='left' else (right,a)
    original = max(a,b)
    best_error = abs(np.log(original/target)); best=None
    for sigma in sigmas:
        image=cv2.GaussianBlur(source,(0,0),sigmaX=sigma,sigmaY=sigma)
        score=sharpness(image)
        if score is None or score <= 1e-9: continue
        error=abs(np.log(score/target))
        if error < best_error:
            best_error=error; best=(image,float(sigma),score)
    if best is None:
        meta['status']='no_better_balance'
        return left,right,meta
    image,sigma,score=best
    meta.update(side=side,sigma=sigma,balanced_score=score,status='balanced')
    return (image,right,meta) if side=='left' else (left,image,meta)


def choose_profile(left,right,matcher,selector):
    maps={m:matcher(left,right,m) for m in ('none','percentile','clahe')}
    return selector(maps)[:2]


def run(left,right,out,compare=False,ratio_threshold=2.):
    import json
    from pathlib import Path
    from PIL import Image,ImageOps
    def load(path):
        with Image.open(path) as im:
            return np.asarray(ImageOps.exif_transpose(im).convert('RGB'))
    l,r=load(left),load(right)
    a,b,meta=balance(l,r,ratio_threshold)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    Image.fromarray(a).save(out/'esquerda_balanceada.png')
    Image.fromarray(b).save(out/'direita_balanceada.png')
    if compare:
        from fotometria3d import match
        from auto_fotometria import select
        from visao3d import save_report
        p,old=choose_profile(l,r,match,select);q,new=choose_profile(a,b,match,select)
        save_report(l,old,out/'antes');save_report(l,new,out/'depois')
        meta.update(profile_before=p,profile_after=q,valid_fraction_before=float(np.isfinite(old).mean()),valid_fraction_after=float(np.isfinite(new).mean()))
    (out/'nitidez.json').write_text(json.dumps(meta,indent=2,allow_nan=False),encoding='utf-8')
    return meta


if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',default='resultado-nitidez')
    p.add_argument('--compare',action='store_true');p.add_argument('--ratio-threshold',type=float,default=2.)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
