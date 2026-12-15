"""Conservative integer vertical translation correction for stereo image pairs."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from diagnostico_estereo import diagnose


def propose(report, a, b, shape, max_shift=12):
    if not isinstance(max_shift,int) or not 2<=max_shift<=32:
        raise ValueError('max_shift must be an integer between 2 and 32.')
    if report['status']=='compatible':return 0,'already_compatible'
    if report['status']!='review' or report['reasons']!=['vertical_misalignment']:
        return None,'not_vertical_only'
    a,b=np.asarray(a),np.asarray(b);h,w=shape
    dx=a[:,0]-b[:,0];dy=b[:,1]-a[:,1]
    shift=int(np.rint(np.median(dy)))
    if not 2<=abs(shift)<=max_shift or abs(shift)>=h-16:
        return None,'shift_outside_limits'
    if np.percentile(abs(dy-shift),90)>1.0:
        return None,'nonuniform_vertical_offset'
    # Require spatially distributed agreement, not just a single textured object.
    cells=np.floor(a/[w,h]*4).astype(int); supported=0
    for cell in np.unique(cells,axis=0):
        selected=(cells==cell).all(axis=1)
        if selected.sum()<5:continue
        if abs(np.median(dy[selected])-shift)>.75:
            return None,'local_offset_disagreement'
        supported+=1
    if supported<4:return None,'insufficient_local_support'
    return shift,'integer_vertical_translation'


def align(left,right,disparities=96,max_shift=12):
    before,a,b=diagnose(left,right,disparities)
    shift,reason=propose(before,a,b,left.shape[:2],max_shift)
    meta=dict(status='review',reason=reason,before=before,after=None,estimated_right_offset_y_px=shift,crop_left_top_px=None,crop_right_top_px=None)
    if shift is None:return None,None,meta
    h=left.shape[0];top_l=max(0,-shift);top_r=max(0,shift);height=h-abs(shift)
    l=left[top_l:top_l+height].copy();r=right[top_r:top_r+height].copy()
    after=before if shift==0 else diagnose(l,r,disparities)[0]
    meta['after']=after
    if after['status']!='compatible' or (shift and (after['matches']<.7*before['matches'] or after['p90_abs_vertical_px']>=before['p90_abs_vertical_px'])):
        meta['reason']='postcheck_failed';return None,None,meta
    meta.update(status='unchanged' if shift==0 else 'corrected',crop_left_top_px=top_l,crop_right_top_px=top_r,output_height=height,
                calibration_note='Keep fx, fy, cx, baseline and horizontal disparity offset; subtract crop_left_top_px from left cy. This assumes a pure vertical image translation, not camera rotation.')
    return l,r,meta


def run(left,right,out,disparities=96,max_shift=12):
    def load(path):
        with Image.open(path) as im:return np.array(ImageOps.exif_transpose(im).convert('RGB'))
    a,b=load(left),load(right);l,r,report=align(a,b,disparities,max_shift)
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    if l is not None:
        Image.fromarray(l).save(out/'esquerda.png');Image.fromarray(r).save(out/'direita.png')
    (out/'alinhamento.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('left');p.add_argument('right');p.add_argument('--out',required=True);p.add_argument('--disparities',type=int,default=96);p.add_argument('--max-shift',type=int,default=12)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
