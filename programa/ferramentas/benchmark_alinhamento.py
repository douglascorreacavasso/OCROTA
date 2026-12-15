"""Real Motorcycle pair with artificial vertical shifts and invalid controls."""
import argparse,json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw
from skimage import data
from alinhamento_estereo import align


def stereo(left,right):
    matcher=cv2.StereoSGBM_create(minDisparity=0,numDisparities=96,blockSize=5,P1=8*25,P2=32*25,disp12MaxDiff=1,uniquenessRatio=10,speckleWindowSize=100,speckleRange=2)
    a,b=(cv2.cvtColor(x,cv2.COLOR_RGB2GRAY) for x in (left,right))
    d=matcher.compute(a,b).astype(np.float32)/16;d[d<=0]=np.nan
    return d


def benchmark(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    l,r,gt=data.stereo_motorcycle();h,w=l.shape[:2]
    cases={'original':(l,r),'right_down4':(l,cv2.warpAffine(r,np.float32([[1,0,0],[0,1,4]]),(w,h))),'right_up4':(l,cv2.warpAffine(r,np.float32([[1,0,0],[0,1,-4]]),(w,h))),'right_down8':(l,cv2.warpAffine(r,np.float32([[1,0,0],[0,1,8]]),(w,h))),'right_down20':(l,cv2.warpAffine(r,np.float32([[1,0,0],[0,1,20]]),(w,h))),'rotation':(l,cv2.warpAffine(r,cv2.getRotationMatrix2D((w/2,h/2),2,1),(w,h))),'reversed':(r,l),'unrelated':(l,cv2.resize(data.astronaut(),(w,h)))}
    results={}
    for name,(a,b) in cases.items():
        x,y,m=align(a,b);results[name]=m
        if x is None:continue
        top=m['crop_left_top_px'];height=m['output_height'];truth=gt[top:top+height];ref=np.isfinite(truth)
        old=stereo(a,b)[top:top+height];new=stereo(x,y)
        common=ref&np.isfinite(old)&np.isfinite(new)
        def score(d):
            ok=ref&np.isfinite(d)
            return dict(coverage=float(ok.sum()/ref.sum()),mae_px=float(np.abs(d[ok]-truth[ok]).mean()) if ok.any() else None,common_mae_px=float(np.abs(d[common]-truth[common]).mean()) if common.any() else None)
        m['stereo_before']=score(old);m['stereo_after']=score(new);m['common_pixels']=int(common.sum())
        def color(d):
            im=cv2.cvtColor(cv2.applyColorMap(np.clip(np.nan_to_num(d)*255/96,0,255).astype(np.uint8),cv2.COLORMAP_TURBO),cv2.COLOR_BGR2RGB);im[~np.isfinite(d)]=0;return im
        panel=Image.new('RGB',(w*3,height+28),'#102034');draw=ImageDraw.Draw(panel)
        for i,(img,label) in enumerate([(x,'Foto esquerda (recorte comum)'),(color(old),'Disparidade antes'),(color(new),'Disparidade depois')]):
            panel.paste(Image.fromarray(img),(i*w,28));draw.text((i*w+10,8),label,fill='white')
        panel.save(out/(name+'_comparativo.png'))
    (out/'validacao.json').write_text(json.dumps(results,indent=2,allow_nan=False),encoding='utf-8')
    return results

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);print(json.dumps(benchmark(p.parse_args().out),indent=2))
