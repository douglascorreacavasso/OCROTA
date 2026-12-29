"""Segment connected visible regions without crossing depth gaps or layers."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def regions(mask, depth, jump=.08, min_area=30, metric=False):
    if mask.ndim != 2 or depth.shape != mask.shape or not np.isin(mask, [0,127,255]).all():
        raise ValueError('Invalid mask or depth map.')
    if not np.isfinite(jump) or jump < 0 or not isinstance(min_area, int) or min_area < 1:
        raise ValueError('Invalid jump or minimum area.')
    valid = np.isfinite(depth) & (mask != 127)
    valid &= (depth > 0) if metric else ((depth >= 0) & (depth <= 1))
    ids = np.full(mask.shape, -1, dtype=np.int32)
    ids[valid] = np.arange(valid.sum(), dtype=np.int32)
    n = int(valid.sum())
    labels = np.zeros(mask.shape, np.int32)
    if not n:
        return labels, []
    edges = []
    for a,b in [(np.s_[:,:-1],np.s_[:,1:]),(np.s_[:-1,:],np.s_[1:,:])]:
        good = valid[a] & valid[b] & (mask[a] == mask[b])
        with np.errstate(invalid='ignore'):
            good &= np.abs(depth[a]-depth[b]) <= jump
        edges.append((ids[a][good],ids[b][good]))
    u,v = (np.concatenate([e[i] for e in edges]) for i in (0,1))
    graph = coo_matrix((np.ones(len(u),np.uint8),(u,v)),shape=(n,n)).tocsr()
    count, components = connected_components(graph,directed=False)
    sizes = np.bincount(components,minlength=count)
    keep = sizes >= min_area
    mapping = np.zeros(count,np.int32)
    mapping[keep] = np.arange(1,int(keep.sum())+1)
    labels[valid] = mapping[components]
    # Group once rather than scanning the entire image for every region.
    ys,xs = np.where(labels > 0)
    group = labels[ys,xs]
    order = np.argsort(group,kind='stable')
    ys,xs,group = ys[order],xs[order],group[order]
    rows = []
    for indices in np.split(np.arange(len(group)),np.flatnonzero(np.diff(group))+1):
        if not len(indices):
            continue
        y,x = ys[indices],xs[indices]
        values = depth[y,x]
        rows.append({'id':int(group[indices[0]]),'layer':'foreground' if mask[y[0],x[0]]==255 else 'background',
                     'pixels':len(indices),'box_xyxy_exclusive':[int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)],
                     'depth_p10_median_p90':np.percentile(values,[10,50,90]).tolist()})
    return labels, rows


def run(source,out,jump=None,min_area=30,material_model=None,material_threshold=.8):
    source,out = Path(source),Path(out)
    meta = json.loads((source/'resultado.json').read_text(encoding='utf-8'))
    kind = meta['distance_kind']
    if kind not in ('calibrated_stereo_m','relative_nearness_0_far_1_near'):
        raise ValueError('Unsupported depth kind.')
    metric = kind == 'calibrated_stereo_m'
    if jump is None: jump = .08 if metric else .05
    with Image.open(source/'mascara.png') as im: mask = np.asarray(im.convert('L'))
    with Image.open(source/'antes.png') as im: rgb = np.asarray(im.convert('RGB'))
    if rgb.shape[:2] != mask.shape: raise ValueError('Image shape mismatch.')
    depth = np.load(source/('distancia_m.npy' if metric else 'profundidade_relativa.npy'),allow_pickle=False)
    labels, rows = regions(mask,depth,jump,min_area,metric)
    out.mkdir(parents=True,exist_ok=True)
    rng = np.random.default_rng(9)
    palette = rng.integers(35,256,(len(rows)+1,3),dtype=np.uint8)
    overlay = rgb.copy()
    assigned = labels > 0
    overlay[assigned] = (.45*rgb[assigned]+.55*palette[labels[assigned]]).astype(np.uint8)
    Image.fromarray(np.concatenate([rgb,overlay],axis=1)).save(out/'regioes_comparativo.png')
    np.save(out/'regioes.npy',labels)
    if material_model is not None:
        from vision_common.annotate import annotate
        annotate(rgb,rows,material_model,material_threshold,labels)
    report = {'depth_kind':kind,'jump':jump,'min_area':min_area,'regions':rows,
              'unassigned_fraction':float((labels==0).mean())}
    (out/'regioes.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source'); p.add_argument('--out',default='resultado-regioes')
    p.add_argument('--jump',type=float); p.add_argument('--min-area',type=int,default=30)
    p.add_argument('--material-model');p.add_argument('--material-threshold',type=float,default=.8)
    a=p.parse_args()
    from vision_common.annotate import load
    print(len(run(a.source,a.out,a.jump,a.min_area,load(a.material_model) if a.material_model else None,a.material_threshold)['regions']),'regions')
