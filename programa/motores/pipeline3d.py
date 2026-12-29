"""Execute the existing calibrated stereo modules in one local, auditable run."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from datetime import datetime, timezone


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def run(left, right, out, fx, fy, cx, cy, baseline_m, offset_px=0., near_m=3.,
        disparities=96, step=2, mode='auto', ocr=False, lang='por+eng', strict_stereo=False, align_stereo=False, contours=False, material_model=None, material_threshold=.8, structure=False):
    if not all(math.isfinite(x) for x in (fx,fy,cx,cy,baseline_m,offset_px,near_m)) or min(fx,fy,baseline_m,near_m)<=0:
        raise ValueError('Invalid calibration.')
    if not isinstance(disparities,int) or disparities<=0 or disparities%16 or not isinstance(step,int) or step<1:
        raise ValueError('Invalid sampling or disparity range.')
    if mode not in ('auto','recovery'):
        raise ValueError('Invalid mode.')
    left,right,out=map(lambda p:Path(p).resolve(),(left,right,out))
    if left==right or not left.is_file() or not right.is_file():
        raise ValueError('Two distinct input image files required.')
    sources={k:{'path':str(p),'sha256':digest(p)} for k,p in [('left',left),('right',right)]}
    if sources['left']['sha256']==sources['right']['sha256']:
        raise ValueError('Identical stereo input files.')
    out.mkdir(parents=True,exist_ok=False)
    manifest={'status':'running','started_utc':datetime.now(timezone.utc).isoformat(),
              'inputs':sources,'mode':mode,'calibration':dict(fx=fx,fy=fy,cx=cx,cy=cy,baseline_m=baseline_m,offset_px=offset_px,near_m=near_m),
              'disparities':disparities,'step':step,'strict_stereo':strict_stereo,'align_stereo':align_stereo,'ocr':ocr,'lang':lang if ocr else None,'contours':contours,'structure':structure,'stages':{}}
    def save():
        temp=out/'manifest.tmp'; temp.write_text(json.dumps(manifest,indent=2,allow_nan=False),encoding='utf-8');temp.replace(out/'manifest.json')
    def stage(name, task):
        manifest['stages'][name]={'status':'running'};save()
        try:
            task()
        except Exception as exc:
            manifest['stages'][name]={'status':'failed','error':str(exc)};raise
        manifest['stages'][name]={'status':'completed'};save()
    save()
    try:
        import auto_fotometria,recuperacao3d,regioes3d,medidas3d,nuvem3d,malha3d
        # Private working snapshots: all later stages use the same input bytes.
        import shutil
        for key,p in [('left',left),('right',right)]:
            dst=out/(key+p.suffix.lower());shutil.copyfile(p,dst)
            if digest(dst)!=sources[key]['sha256']:
                raise ValueError('Input changed during copy.')
            sources[key]['snapshot']=dst.name
        l=out/sources['left']['snapshot'];r=out/sources['right']['snapshot']
        from visao3d import load_rgb
        a,b=load_rgb(l),load_rgb(r)
        if a.shape!=b.shape or a.shape[1]<=disparities+21 or a.shape[0]<21:
            raise ValueError('Pair dimensions do not support selected disparity range.')
        if align_stereo:
            from alinhamento_estereo import run as align_pair
            def align_inputs():
                nonlocal l,r,cy
                target=out/'alinhamento'
                report=align_pair(l,r,target,disparities)
                manifest['stereo_alignment']=report
                if report['status'] not in ('corrected','unchanged'):
                    raise ValueError('Stereo alignment: '+report['reason'])
                # Both images are cropped, never rescaled. Only the left principal
                # point's vertical coordinate changes in downstream geometry.
                l,r=target/'esquerda.png',target/'direita.png'
                aa,bb=load_rgb(l),load_rgb(r)
                top=report['crop_left_top_px'];height=report['output_height']
                if aa.shape!=bb.shape or aa.shape!=(height,a.shape[1],3) or height<21 or not 0<=top<=a.shape[0]-height:
                    raise ValueError('Invalid aligned image dimensions.')
                cy-=top
                manifest['effective_calibration']=dict(manifest['calibration'],cy=cy)
                manifest['effective_inputs']={k:{'path':str(q.relative_to(out)),'sha256':digest(q)} for k,q in [('left',l),('right',r)]}
            stage('stereo_alignment',align_inputs)
        if strict_stereo:
            from diagnostico_estereo import run as check_pair
            def preflight():
                report=check_pair(l,r,out/'diagnostico',disparities)
                manifest['stereo_diagnostic']=report
                if report['status']!='compatible':
                    raise ValueError('Stereo diagnostic: '+', '.join(report['reasons']))
            stage('stereo_diagnostic',preflight)
        if not align_stereo:
            manifest['effective_calibration']=dict(manifest['calibration'])
            manifest['effective_inputs']={k:{'path':str(q.relative_to(out)),'sha256':digest(q)} for k,q in [('left',l),('right',r)]}
        opts=dict(disparities=disparities,focal_px=fx,baseline_m=baseline_m,offset_px=offset_px,near_m=near_m)
        depth=out/'profundidade'
        if mode=='auto':
            stage('depth',lambda:auto_fotometria.run(l,r,depth,**opts))
        else:
            stage('depth',lambda:recuperacao3d.run(l,r,depth,**opts));depth=depth/'depois'
        intr=(fx,fy,cx,cy)
        if contours:
            from contornos_visiveis import trace
            import cv2
            def export_contours():
                report=trace(cv2.imread(str(depth/'mascara.png'),cv2.IMREAD_GRAYSCALE))
                (out/'contornos.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
            stage('visible_contours',export_contours)
        if structure:
            from vision_common.structure import export,read
            import numpy as np
            from PIL import Image
            def analyze_structure():
                rgb=read(depth/'antes.png')
                z=np.load(depth/'distancia_m.npy',allow_pickle=False)
                with Image.open(depth/'mascara.png') as im: mask=np.array(im.convert("L"))
                z=np.where(mask!=127,z,np.nan)
                export(rgb,out/'estrutura',depth=z,intrinsics=intr,mask=mask==255)
            stage('structure',analyze_structure)
        if material_model is not None:
            from vision_common.annotate import load
            model=load(material_model)
            stage('regions',lambda:regioes3d.run(depth,out/'regioes',material_model=model,material_threshold=material_threshold))
        else:
            stage('regions',lambda:regioes3d.run(depth,out/'regioes'))
        stage('measurements',lambda:medidas3d.run(depth,out/'regioes',out/'medidas',*intr))
        stage('cloud',lambda:nuvem3d.run(depth,out/'nuvem',*intr,step))
        stage('mesh',lambda:malha3d.run(depth,out/'malha',*intr,step))
        if ocr:
            import ocr_espacial
            stage('ocr',lambda:ocr_espacial.report(depth,out/'ocr',*intr,lang=lang))
        manifest['status']='completed'
    except (Exception, KeyboardInterrupt) as exc:
        manifest['status']='failed';manifest['error']=str(exc) or type(exc).__name__;raise
    finally:
        manifest['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('left');p.add_argument('right');p.add_argument('--out',required=True)
    for key in ('fx','fy','cx','cy','baseline-m'):p.add_argument('--'+key,type=float,required=True)
    p.add_argument('--offset-px',type=float,default=0.);p.add_argument('--near-m',type=float,default=3.)
    p.add_argument('--disparities',type=int,default=96);p.add_argument('--step',type=int,default=2)
    p.add_argument('--mode',choices=['auto','recovery'],default='auto');p.add_argument('--ocr',action='store_true');p.add_argument('--lang',default='por+eng')
    p.add_argument('--strict-stereo',action='store_true',help='Require a compatible heuristic stereo diagnostic before reconstruction.')
    p.add_argument('--align-stereo',action='store_true',help='Attempt conservative vertical alignment; stop if incompatible.')
    p.add_argument('--contours',action='store_true',help='Export visible foreground contours and unknown boundaries.')
    p.add_argument('--structure',action='store_true');p.add_argument('--material-model');p.add_argument('--material-threshold',type=float,default=.8)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
