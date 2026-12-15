"""Exercise the actual packaged executable, not source-module imports."""
import argparse
import json
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data


def check(exe,out):
    exe=Path(exe).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    l,r,_=data.stereo_motorcycle()
    left,right=out/'left sample.png',out/'right sample.png'
    Image.fromarray(l).save(left);Image.fromarray(r).save(right)
    def launch(name,*args):
        result=subprocess.run([str(exe),'--tool',name,*map(str,args)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
        (out/(name+'.log')).write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
        if result.returncode:raise RuntimeError(f'{name}: exit {result.returncode}\n{result.stderr[-4000:]}')
        return result
    gui=subprocess.run([str(exe),'--smoke-gui'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
    (out/'desktop.log').write_text(gui.stdout+'\n'+gui.stderr,encoding='utf-8')
    if gui.returncode or 'OCROTA desktop window created successfully' not in gui.stdout:
        raise RuntimeError(f'Desktop window check failed: {gui.returncode}\n{gui.stderr[-4000:]}')
    # Each dispatch has to be resolved from the frozen distribution.
    for name in ('visualizador_local','superficies_local','explorar_regioes'):
        launch(name,'--help')
    target=out/'resultado'
    launch('pipeline3d',left,right,'--out',target,'--fx',994.978,'--fy',994.978,'--cx',311.193,'--cy',254.877,'--baseline-m',.193001,'--offset-px',31.086,'--align-stereo','--strict-stereo')
    manifest=json.loads((target/'manifest.json').read_text(encoding='utf-8'))
    assert manifest['status']=='completed'
    assert all(s['status']=='completed' for s in manifest['stages'].values())
    assert manifest['stereo_alignment']['status']=='unchanged'
    depth=np.load(target/'profundidade'/'distancia_m.npy',allow_pickle=False)
    assert depth.shape==l.shape[:2] and np.isfinite(depth).any()
    cloud=json.loads((target/'nuvem'/'nuvem.json').read_text(encoding='utf-8'))
    mesh=json.loads((target/'malha'/'malha.json').read_text(encoding='utf-8'))
    assert cloud['vertices']==mesh['vertices']>0 and mesh['faces']>0
    assert (target/'malha'/'malha.ply').is_file()
    labels=np.load(target/'regioes'/'regioes.npy',allow_pickle=False)
    positions=np.argwhere(labels>0)
    assert len(positions)>0
    y,x=map(int,positions[len(positions)//2])
    exported=out/'região selecionada'
    launch('explorar_regioes',target/'profundidade',target/'regioes','--pixel',x,y,'--out',exported)
    info=json.loads((exported/'regiao.json').read_text(encoding='utf-8'))
    assert info['id']==int(labels[y,x]) and info['pixels']>0
    with Image.open(exported/'regiao.png') as crop:
        assert crop.mode=='RGBA' and np.count_nonzero(np.asarray(crop)[...,3])==info['pixels']
    print('Frozen pipeline completed:', cloud['vertices'],mesh['faces'])
    print('Frozen region export completed:', info['id'],info['pixels'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('--out',required=True);a=p.parse_args();check(a.exe,a.out)
