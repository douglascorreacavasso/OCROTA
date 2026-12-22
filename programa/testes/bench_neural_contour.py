"""Standalone deterministic synthetic experiment; optional external catalogue photo."""
import argparse, hashlib, json, sys
from pathlib import Path
import cv2
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"motores"))
from neural_contour import SCHEMA,features
from contour_observation import observe_shape
from contour_v13 import track

def scene(seed, family):
    r=np.random.default_rng(seed); h,w=88,104
    cy,cx=r.integers(40,50),r.integers(44,60)
    ry,rx=r.integers(17,29),r.integers(22,33)
    t=np.linspace(0,2*np.pi,96,endpoint=False)
    radial=1+.16*np.sin(3*t+float(r.uniform(0,1)))+.12*np.cos(4*t)
    if family=="heldout":radial=1+.16*np.sin(5*t)+.12*np.cos(7*t)
    contour=np.rint(np.stack((cx+rx*radial*np.cos(t),cy+ry*radial*np.sin(t)),axis=1)).astype(np.int32)
    base=np.zeros((h,w),np.uint8);cv2.fillPoly(base,[contour],1)
    for dx in [-int(rx*.37),int(rx*.37)]:
        cv2.ellipse(base,(cx+dx,cy-3),(4,2),int(r.integers(-30,30)),0,360,0,-1)
    fg=r.uniform(60,195,(1,1,3)); bg=r.uniform(25,225,(1,1,3))
    if np.linalg.norm(fg-bg)<54: fg=255-bg
    xx,yy=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h))
    noise=r.normal(0,5,(h,w,3)); gradient=(r.uniform(-36,36)*xx+r.uniform(-20,20)*yy)[...,None]
    rgb=np.where(base[...,None]>0,fg,bg)+gradient+noise
    return np.clip(rgb,0,255).astype(np.uint8),base.astype(bool)

def train(path):
    r=np.random.default_rng(20261222); X=[];Y=[]
    for s in range(100,220):
        rgb,y=scene(s,"train"); ids=r.choice(y.size,280,replace=False)
        X.append(features(rgb).reshape(-1,9)[ids]);Y.append(y.ravel()[ids])
    x=np.concatenate(X);y=np.concatenate(Y).astype(np.float32)
    p={"w1":r.normal(0,.22,(9,16)).astype(np.float32),"b1":np.zeros(16,np.float32),"w2":r.normal(0,.22,16).astype(np.float32),"b2":np.zeros(1,np.float32)}
    losses=[]
    for epoch in range(65):
        ids=r.permutation(len(y))
        for inds in np.array_split(ids,100):
            a,b=x[inds],y[inds]; h=np.tanh(a@p["w1"]+p["b1"]); z=np.clip(h@p["w2"]+p["b2"][0],-35,35)
            prob=1/(1+np.exp(-z)); delta=(prob-b)*np.where(b>.5,1.65,1)/len(b)
            dh=(delta[:,None]*p["w2"][None,:])*(1-h*h)
            for k,v in dict(w1=a.T@dh,b1=dh.sum(0),w2=h.T@delta,b2=np.array([delta.sum()])).items():p[k]-=.09*v
        if epoch in [0,64]:
            z=np.tanh(x@p["w1"]+p["b1"])@p["w2"]+p["b2"][0]
            losses.append(float(np.mean(np.logaddexp(0,z)-y*z)))
    path.write_text(json.dumps({"schema":SCHEMA,**{k:v.round(6).tolist() for k,v in p.items()}},separators=(",",":"),allow_nan=False),encoding="utf8")
    return losses

def score(a,b): return float((a&b).sum()/(a|b).sum())

def get(rgb,weights=None):
    cv2.setRNGSeed(7)
    obs=observe_shape(rgb,neural_weights=weights)
    tr=track(rgb,obs.get("neural_candidate",obs["mask"]),4)
    return obs,tr

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("weights",type=Path); ap.add_argument("--catalogue",type=Path)
    a=ap.parse_args()
    cv2.setNumThreads(1)
    losses=train(a.weights)
    rows=[]
    for s in range(800,836):
        rgb,t=scene(s,"heldout")
        g,gt=get(rgb);n,nt=get(rgb,a.weights)
        assert np.array_equal(g["mask"],n["mask"]) and n["segmentation"]=="grabcut"
        rows.append([score(g["mask"],t),score(gt["mask"],t),score(n.get("neural_candidate",n["mask"]),t),score(nt["mask"],t),int("neural_candidate" not in n)])
    rgb,t=scene(1001,"heldout")
    g,_=get(rgb); b,_=get(rgb,a.weights.with_name("nonexistent.json"))
    assert b["neural_fallback"]=="FileNotFoundError" and np.array_equal(g["mask"],b["mask"])
    poly=[[(.2,.2),(.8,.2),(.8,.8),(.2,.8)]]
    assert np.array_equal(observe_shape(rgb,polygons=poly)["mask"],observe_shape(rgb,polygons=poly,neural_weights=a.weights)["mask"])
    assert losses[1]<losses[0] and np.sum(np.array(rows)[:,4])<len(rows)
    out={"weights_sha256":hashlib.sha256(a.weights.read_bytes()).hexdigest(),"numpy":np.__version__,"opencv":cv2.__version__,"training_seeds":[100,219],"test_seeds":[800,835],"test_changed_shape_family":True,
         "training_loss":[*losses],"heldout_cases":len(rows),"mean_iou":dict(zip(["grabcut","grabcut_track","neural_optional","neural_optional_track"],np.mean(rows,axis=0)[:4])),
         "rows_iou_baseline_baseline_track_neural_neural_track_fallback":rows,"fallback_count":int(np.sum(np.array(rows)[:,4])),"missing_weights_fallback":True,"manual_priority":True,"baseline_unchanged_even_with_candidate":True}
    if a.catalogue:
        raw=a.catalogue.read_bytes(); rgb=cv2.cvtColor(cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR),cv2.COLOR_BGR2RGB)
        g,gt=get(rgb);n,nt=get(rgb,a.weights)
        out["catalogue_no_ground_truth"]={"sha256":hashlib.sha256(raw).hexdigest(),"baseline_fraction":float(gt["mask"].mean()),"optional_fraction":float(nt["mask"].mean()),
            "optional_method":"experimental_neural_candidate" if "neural_candidate" in n else n["segmentation"],"agreement_iou_not_accuracy":score(gt["mask"],nt["mask"]),"baseline_edge":gt["edge_after"],"optional_edge":nt["edge_after"]}
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))

if __name__=="__main__":main()
