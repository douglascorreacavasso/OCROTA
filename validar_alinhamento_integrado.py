"""Validate real pipeline integration of optional alignment, including rejection."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from skimage import data
from pipeline3d import run, digest


def check(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    l,r,_=data.stereo_motorcycle();h,w=l.shape[:2]
    left=out/'left.png';Image.fromarray(l).save(left)
    cal=(994.978,994.978,311.193,254.877,.193001,31.086)
    for name,shift,mode in [('original',0,'auto'),('down4',4,'auto'),('up4',-4,'recovery')]:
        right=out/(name+'.png')
        moved=cv2.warpAffine(r,np.float32([[1,0,0],[0,1,shift]]),(w,h))
        Image.fromarray(moved).save(right)
        before=(digest(left),digest(right))
        target=out/name
        report=run(left,right,target,*cal,mode=mode,align_stereo=True,strict_stereo=True)
        assert report['status']=='completed'
        assert report['stereo_alignment']['estimated_right_offset_y_px']==shift
        assert report['effective_calibration']['cy']==cal[3]-max(0,-shift)
        assert (digest(left),digest(right))==before
        assert report['effective_inputs']['left']['sha256']==digest(target/'alinhamento'/'esquerda.png')
        depth=target/'profundidade'
        if mode=='recovery':depth=depth/'depois'
        z=np.load(depth/'distancia_m.npy',allow_pickle=False)
        assert z.shape==(h-abs(shift),w) and np.isfinite(z).any()
        cloud=json.loads((target/'nuvem'/'nuvem.json').read_text())
        assert cloud['intrinsics'][3]==report['effective_calibration']['cy']
        print(name,'completed', 'crop',z.shape,'cy',report['effective_calibration']['cy'],'vertices',cloud['vertices'])
    wrong=out/'wrong.png';Image.fromarray(l).save(wrong)
    # Different bytes, but nearly identical geometry, invalid stereo disparity.
    altered=l.copy();altered[0,0,0]^=1;Image.fromarray(altered).save(wrong)
    target=out/'rejected'
    try:run(left,wrong,target,*cal,align_stereo=True)
    except ValueError:
        m=json.loads((target/'manifest.json').read_text())
        assert m['status']=='failed' and m['stages']['stereo_alignment']['status']=='failed'
        assert 'depth' not in m['stages']
        print('invalid pair rejected before depth')
    else:raise AssertionError('Invalid pair accepted')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);check(p.parse_args().out)
