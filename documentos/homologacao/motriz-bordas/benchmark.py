"""Only synthetic scalar matrices, no camera, observation, or movement."""
import sys,json,subprocess,types
from pathlib import Path
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent;r=D.parents[2];sys.path.insert(0,str(r))
from programa.motores import contour_v13 as B
p=r/'programa/motores/contour_v13_original.py'
source=p.read_bytes() if p.exists() else subprocess.check_output(['git','-C',str(r),'show','d89f0a78c65aad33ceed3054f2d62455075527cb:programa/motores/contour_v13.py'])
A=types.ModuleType('baseline');exec(compile(source,'baseline.py','exec'),A.__dict__)
def fixture(f,i):
 y,x=np.indices((76,88));x=x-44-i%3;y=y-38+i%4
 if f==0:m=(abs(y)<=19)&(abs(x)+.52*abs(y)<=22)
 elif f==1:m=(abs(x)<=22)&(abs(y)<=20)&~((x>0)&(y<0))
 else:m=(abs(x*.83+y*.55)<=24)&(abs(-x*.55+y*.83)<=7)
 light=150+10*i; dark=20+5*i
 a=np.where(m,light if i%2==0 else dark,dark if i%2==0 else light)
 rgb=np.repeat(a[:,:,None],3,axis=2).astype(np.uint8)
 return rgb,m
def dilate(m):
 p=np.pad(m,1);h,w=m.shape
 return np.logical_or.reduce([p[i:i+h,j:j+w] for i in range(3) for j in range(3)])
def boundary(m):
 p=np.pad(m,1);h,w=m.shape
 return np.logical_or.reduce([m!=p[i:i+h,j:j+w] for i,j in ((0,1),(2,1),(1,0),(1,2))])
def score(p,t):
 precision=(p&dilate(t)).sum()/max(1,p.sum());recall=(t&dilate(p)).sum()/t.sum()
 return float(2*precision*recall/max(1e-12,precision+recall))
rows=[]
for f in range(3):
 for i in range(6):
  rgb,m=fixture(f,i);truth=boundary(m)
  ga=A.evidence(rgb);gb=B.evidence(rgb)
  assert all(np.array_equal(x,y) for p,q in zip(ga,gb) for x,y in zip(p,q))
  a=B.review_evidence(rgb,synthetic=True,backend='native');b=B.review_evidence(rgb,synthetic=True,backend='motriz_heat')
  assert b['status']=='edge_candidate'
  near=dilate(truth);far=~near.copy()
  for _ in range(6):far=~dilate(~far)
  rows.append({'family':f,'i':i,'split':'holdout' if i>=2 else 'calib','f1_native':score(a['edge']>=.35,truth),'f1_cpu':score(b['edge']>=.35,truth),'heat_near':float(b['heat'][near].mean()),'heat_far':float(b['heat'][far].mean())})
  if i<2:
   seed=np.roll(m,1,axis=1)
   ga=A.track(rgb,seed,radius=3);gb=B.track(rgb,seed,radius=3)
   assert all(np.array_equal(ga[k],gb[k]) for k in ga)
# guard and known blind spot: (255,0,0) and (0,130,0) nearly identical BT.601 luma
rgb,m=fixture(2,5);guards={}
def guard(name,arr,**kw):
 try:guards[name]=B.review_evidence(arr,backend='motriz_heat',**kw)['status']
 except ValueError as e:guards[name]=str(e)
guard('origin',rgb,synthetic=False);guard('uniform',np.full_like(rgb,60),synthetic=True)
guard('low_contrast',np.where(m[:,:,None],100,106).repeat(3,axis=2).astype(np.uint8),synthetic=True)
guard('size',np.zeros((12,30,3),np.uint8),synthetic=True);guard('dtype',rgb.astype(float),synthetic=True)
guard('depth',rgb,synthetic=True,depth=np.ones(m.shape));guard('orientation',rgb,synthetic=True,orientation=True)
chroma=np.where(m[:,:,None],np.array([255,0,0]),np.array([0,130,0])).astype(np.uint8)
guard('isoluminance',chroma,synthetic=True)
native_chroma=B.review_evidence(chroma,synthetic=True,backend='native')
blind=score(native_chroma['edge']>=.35,boundary(m))
assert all(v!='edge_candidate' for v in guards.values())
Image.fromarray(rgb).save(D/'input.png')
code="""import sys,importlib.abc,runpy
class NoCV(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname=='cv2' or fullname.startswith('cv2.'):raise ImportError('blocked cv2')
sys.meta_path.insert(0,NoCV());sys.path.insert(0,sys.argv.pop(1));sys.path.insert(0,sys.argv.pop(1))
from programa.motores.contour_v13 import review_evidence
import numpy as np
assert review_evidence(np.zeros((20,20,3),dtype=np.uint8),synthetic=True)['status']=='opencv_unavailable'
sys.argv=['programa.motores.revisao_bordas_virtual',*sys.argv[1:]]
runpy.run_module('programa.motores.revisao_bordas_virtual',run_name='__main__')
"""
dep=str(Path(np.__file__).resolve().parent.parent)
q=subprocess.run([sys.executable,'-B','-I','-c',code,str(r),dep,str(D/'input.png'),'--synthetic','--backend','motriz_heat','--out',str(D/'cli')],capture_output=True,text=True)
assert q.returncode==0,q.stderr
a=B.review_evidence(rgb,synthetic=True,backend='motriz_heat')
for k in ('heat','edge'):assert np.array_equal(np.asarray(Image.open(D/'cli'/f'{k}.png')),np.rint(a[k]*255).astype(np.uint8))
h=[v for v in rows if v['split']=='holdout'];metrics={k:float(np.mean([v[k] for v in h])) for k in ('f1_native','f1_cpu','heat_near','heat_far')}
rec={'metrics':metrics,'rows':rows,'guards':guards,'chroma_native_f1':blind,'default_evidence_parity':18,'default_static_contour_parity':6,'cli_no_cv2':q.returncode,'cli_api_parity':True}
(D/'receipt.json').write_text(json.dumps(rec,indent=2));print(json.dumps({k:v for k,v in rec.items() if k!='rows'},indent=2))
assert metrics['f1_cpu']>=.90 and metrics['f1_cpu']>=metrics['f1_native']-.05 and metrics['heat_near']>metrics['heat_far'],metrics
