"""Real stereo benchmark and controlled isolated defects on its reference depth."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data
from visao3d import stereo, metric_depth, save_report
from regularizacao3d import regularize, run


def benchmark(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    l,r,gt=data.stereo_motorcycle();cal=(994.978,.193001,31.086)
    d=stereo(l,r);base=metric_depth(d,*cal);truth=metric_depth(gt,*cal)
    mask=save_report(l,d,out/'base',base,3.)
    run(out/'base',out/'regularizado')
    new=np.load(out/'regularizado'/'distancia_regularizada_m.npy',allow_pickle=False)
    changed=np.load(out/'regularizado'/'alterados.npy',allow_pickle=False)
    valid=np.isfinite(base)&np.isfinite(truth);c=changed&valid
    stats=dict(changed=int(changed.sum()),changed_with_reference=int(c.sum()),coverage_unchanged=bool(np.array_equal(np.isfinite(base),np.isfinite(new))),mae_before_m=float(np.mean(abs(base[valid]-truth[valid]))),mae_after_m=float(np.mean(abs(new[valid]-truth[valid]))),changed_mae_before_m=float(np.mean(abs(base[c]-truth[c]))) if c.any() else None,changed_mae_after_m=float(np.mean(abs(new[c]-truth[c]))) if c.any() else None)
    w=np.lib.stride_tricks.sliding_window_view(truth,(3,3));good=np.isfinite(w).all(axis=(-1,-2))&(np.ptp(w,axis=(-1,-2))<=.01)&(w.min(axis=(-1,-2))>3.5)
    y,x=np.where(good);keep=(y%10==0)&(x%10==0);y,x=y[keep]+1,x[keep]+1
    inj=truth.copy();inj[y,x]+=.3;tags=np.where(np.isfinite(truth),np.where(truth<=3,255,0),127).astype(np.uint8)
    corrected,modified=regularize(inj,tags)
    stats['injected_test']=dict(injected=int(len(y)),recovered=int(modified[y,x].sum()),mae_before_m=float(np.abs(inj[y,x]-truth[y,x]).mean()),mae_after_m=float(np.abs(corrected[y,x]-truth[y,x]).mean()),other_changes=int(modified.sum()-modified[y,x].sum()))
    before=l.copy();after=l.copy();before[y,x]=[255,90,30];after[modified]=[35,240,100]
    Image.fromarray(np.concatenate([l,before,after],axis=1)).save(out/'injecao_comparativo.png')
    (out/'validacao.json').write_text(json.dumps(stats,indent=2,allow_nan=False),encoding='utf-8')
    return stats

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True)
    print(json.dumps(benchmark(p.parse_args().out),indent=2))
