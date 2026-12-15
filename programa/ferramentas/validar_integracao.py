"""Real photograph integration check. Run explicitly; retain generated artifacts."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data
from pipeline3d import run


def check(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    l,r,_=data.stereo_motorcycle()
    left,right=out/'left.png',out/'right.png'
    Image.fromarray(l).save(left);Image.fromarray(r).save(right)
    for mode in ('auto','recovery'):
        dest=out/mode
        report=run(left,right,dest,994.978,994.978,311.193,254.877,.193001,31.086,mode=mode,ocr=True,lang='eng')
        assert report['status']=='completed'
        assert all(s['status']=='completed' for s in report['stages'].values())
        depth=dest/'profundidade'
        if mode=='recovery':depth=depth/'depois'
        mask=np.asarray(Image.open(depth/'mascara.png'))
        labels=np.load(dest/'regioes'/'regioes.npy',allow_pickle=False)
        assert mask.shape==labels.shape==l.shape[:2]
        assert not np.any((mask==127)&(labels>0))
        assert np.any(mask==255) and np.any(mask==0)
        measurements=json.loads((dest/'medidas'/'medidas.json').read_text())
        assert len(measurements['regions'])>0
        cloud=json.loads((dest/'nuvem'/'nuvem.json').read_text())
        mesh=json.loads((dest/'malha'/'malha.json').read_text())
        assert cloud['vertices']==mesh['vertices']>0
        assert mesh['faces']>0
        for filename,n,f in [('nuvem/nuvem.ply',cloud['vertices'],0),('malha/malha.ply',mesh['vertices'],mesh['faces'])]:
            head,payload=(dest/filename).read_bytes().split(b'end_header\n',1)
            assert f'element vertex {n}'.encode() in head and len(payload)==16*n+13*f
        ocr=json.loads((dest/'ocr'/'ocr_espacial.json').read_text())
        assert sum(ocr['counts'].values())==len(ocr['words'])
        print(mode, 'completed', cloud['vertices'], mesh['faces'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True)
    check(p.parse_args().out)
