"""Optional isolated depth outlier correction; no hole filling or layer crossing."""
import numpy as np


def regularize(depth, mask, min_jump=.08, max_spread=.04, relative_jump=.03):
    depth=np.asarray(depth);mask=np.asarray(mask)
    if depth.ndim!=2 or not depth.size or depth.shape!=mask.shape or not np.isin(mask,[0,127,255]).all():
        raise ValueError('Invalid aligned depth and mask.')
    if not np.isfinite([min_jump,max_spread,relative_jump]).all() or min_jump<=0 or max_spread<0 or relative_jump<0:
        raise ValueError('Invalid depth tolerances.')
    z=depth.astype(np.float64);valid=np.isfinite(z)&(z>0)&(mask!=127)
    result=depth.copy();changed=np.zeros(z.shape,bool)
    if min(z.shape)<3:return result,changed
    windows=np.lib.stride_tricks.sliding_window_view(z,(3,3));labels=np.lib.stride_tricks.sliding_window_view(mask,(3,3))
    good=np.lib.stride_tricks.sliding_window_view(valid,(3,3)).all(axis=(-1,-2))
    same=(labels==mask[1:-1,1:-1,None,None]).all(axis=(-1,-2))
    y,x=np.where(good&same)
    if not len(y):return result,changed
    samples=windows[y,x].reshape(-1,9)[:,[0,1,2,3,5,6,7,8]]
    center=z[y+1,x+1];med=np.median(samples,axis=1)
    accept=(np.ptp(samples,axis=1)<=max_spread)&(np.abs(center-med)>np.maximum(min_jump,relative_jump*med))
    y,x,samples,med=y[accept]+1,x[accept]+1,samples[accept],med[accept]
    nearest=np.argmin(np.abs(samples-med[:,None]),axis=1)
    result[y,x]=samples[np.arange(len(y)),nearest];changed[y,x]=True
    return result,changed


def run(source,out,min_jump=.08,max_spread=.04,relative_jump=.03):
    import json
    from pathlib import Path
    from PIL import Image
    source,out=Path(source),Path(out)
    meta=json.loads((source/'resultado.json').read_text(encoding='utf-8'))
    if meta.get('distance_kind')!='calibrated_stereo_m':raise ValueError('Metric stereo required.')
    depth=np.load(source/'distancia_m.npy',allow_pickle=False)
    with Image.open(source/'mascara.png') as im:mask=np.asarray(im.convert('L'))
    with Image.open(source/'antes.png') as im:rgb=np.asarray(im.convert('RGB'))
    if rgb.shape[:2]!=depth.shape:raise ValueError('Image shape mismatch.')
    after,changed=regularize(depth,mask,min_jump,max_spread,relative_jump)
    out.mkdir(parents=True,exist_ok=False)
    # Derived metric map only: original disparity and original report remain untouched.
    np.save(out/'distancia_regularizada_m.npy',after);np.save(out/'alterados.npy',changed)
    overlay=rgb.copy();overlay[changed]=[255,90,30]
    Image.fromarray(np.concatenate([rgb,overlay],axis=1)).save(out/'comparativo.png')
    report=dict(changed_pixels=int(changed.sum()),max_change_m=float(np.max(np.abs(after[changed]-depth[changed]))) if changed.any() else 0.,min_jump_m=min_jump,max_spread_m=max_spread,relative_jump=relative_jump,experimental=True)
    (out/'regularizacao.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('--out',required=True)
    p.add_argument('--min-jump',type=float,default=.08);p.add_argument('--max-spread',type=float,default=.04);p.add_argument('--relative-jump',type=float,default=.03)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
