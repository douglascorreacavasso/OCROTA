import json,sys
from pathlib import Path
import cv2, numpy as np, onnxruntime as ort
from bench_neural_contour import scene, score
from u2netp_contour import U2NetP, WEIGHTS_SHA256
def main():
    cv2.setNumThreads(1)
    model=U2NetP(sys.argv[1])
    rows=[]
    for s in range(800,818):
        rgb,t=scene(s,"heldout");cv2.setRNGSeed(7)
        b,bt,p,pt=model.compare(rgb)
        rows.append([s,score(b["mask"],t),score(bt["mask"],t),score(p,t),score(pt["mask"],t)])
    r={"weights_sha256":WEIGHTS_SHA256,"ort":ort.__version__,"opencv":cv2.__version__,"rows_seed_grabcut_grabcut_track_u2netp_u2netp_track":rows,
       "mean_iou":dict(zip(["grabcut","grabcut_track","u2netp","u2netp_track"],np.mean(rows,axis=0)[1:]))}
    if len(sys.argv)>2:
        import hashlib
        raw=Path(sys.argv[2]).read_bytes()
        rgb=cv2.cvtColor(cv2.imdecode(np.frombuffer(raw,np.uint8),1),cv2.COLOR_BGR2RGB);cv2.setRNGSeed(7)
        b,bt,p,pt=model.compare(rgb)
        r["catalogue_no_ground_truth"]={"sha256":hashlib.sha256(raw).hexdigest(),"agreement_not_accuracy":score(bt["mask"],pt["mask"]),"baseline_edge":bt["edge_after"],"u2netp_edge":pt["edge_after"],"baseline_fraction":float(bt["mask"].mean()),"u2netp_fraction":float(pt["mask"].mean())}
    print(json.dumps(r,indent=2,allow_nan=False))
if __name__=="__main__":main()
