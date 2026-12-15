"""Reproduce the six diagnostic cases on real photographs with controlled perturbations."""
import argparse
import json
import tempfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from skimage import data
from diagnostico_estereo import run


def benchmark(out):
    p=Path(out);p.mkdir(parents=True,exist_ok=False)
    l,r,_=data.stereo_motorcycle();h,w=l.shape[:2]
    cases={'original':(l,r),'vertical_4px':(l,cv2.warpAffine(r,np.float32([[1,0,0],[0,1,4]]),(w,h))),'vertical_8px':(l,cv2.warpAffine(r,np.float32([[1,0,0],[0,1,8]]),(w,h))),'reversed':(r,l),'unrelated':(l,cv2.resize(data.astronaut(),(w,h))),'duplicate':(l,l)}
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        left,right=Path(tmp)/'l.png',Path(tmp)/'r.png'
        for name,(a,b) in cases.items():
            Image.fromarray(a).save(left);Image.fromarray(b).save(right);results[name]=run(left,right,p/name)
    (p/'validacao.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True)
    print(json.dumps(benchmark(parser.parse_args().out),indent=2))
