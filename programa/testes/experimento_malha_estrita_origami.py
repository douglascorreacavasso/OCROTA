"""Run from repo root: python programa/testes/experimento_malha_estrita_origami.py"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'motores'))
import numpy as np, json
from malha3d import build_mesh
from malha3d_estrita import build_mesh_strict


def run():
    rows=[]
    for step in [2,3,4,5,8]:
        for seed in range(12):
            h,w=33+seed,39+seed
            rgb=np.full((h,w,3),120,np.uint8)
            base=np.ones((h,w),np.float64)
            layer=np.full((h,w),255,np.uint8)
            # The stripe is deliberately between retained sample columns.
            col=step*(1+seed%3)+1
            for case in ['plane','unknown','missing','other_layer','depth_jump']:
                z=base.copy();mask=layer.copy()
                if case=='unknown':mask[:,col]=127
                elif case=='missing':z[:,col]=np.nan
                elif case=='other_layer':mask[:,col]=0
                elif case=='depth_jump':z[:,col]=1.2
                args=(rgb,z,mask,100.,100.,w/2,h/2,step,.01,.01)
                old=build_mesh(*args);new=build_mesh_strict(*args)
                valid=np.isfinite(z[::step,::step])&(z[::step,::step]>0)&(mask[::step,::step]!=127)
                y,x=np.where(valid);y*=step;x*=step
                def crosses(face):return min(x[face])<col<max(x[face])
                old_bridges=sum(crosses(f) for f in old[3]);new_bridges=sum(crosses(f) for f in new[3])
                assert np.array_equal(old[0],new[0]) and np.array_equal(old[1],new[1])
                # Independent direct cell scan determines the expected retained faces.
                expected=[]
                for f in old[3]:
                    a,b=min(y[f]),min(x[f]);block=z[a:a+step+1,b:b+step+1];m=mask[a:a+step+1,b:b+step+1]
                    if np.all(np.isfinite(block)&(block>0)) and np.all(m==m[0,0]) and m[0,0]!=127 and np.ptp(block)<=.01+.01*block.min():expected.append(f)
                assert np.array_equal(new[3],np.array(expected,dtype=np.int32).reshape(-1,3))
                if case=='plane':assert np.array_equal(old[3],new[3])
                else:assert old_bridges>0 and new_bridges==0
                rows.append(dict(step=step,seed=seed,case=case,old_faces=len(old[3]),new_faces=len(new[3]),old_bridges=int(old_bridges),new_bridges=int(new_bridges)))
    summary={}
    for case in ['plane','unknown','missing','other_layer','depth_jump']:
        group=[r for r in rows if r['case']==case];summary[case]=dict(scenarios=len(group),before_faces=sum(r['old_faces'] for r in group),after_faces=sum(r['new_faces'] for r in group),before_stripe_crossing=sum(r['old_bridges'] for r in group),after_stripe_crossing=sum(r['new_bridges'] for r in group))
    return dict(scenarios=len(rows),summary=summary,rows=rows)
if __name__=='__main__':print(json.dumps(run(),indent=2))
