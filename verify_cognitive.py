"""Frozen own synthetic image suite; independent text/box/layer/metric oracle."""
from pathlib import Path
import hashlib,json,sys,os,subprocess,time,statistics,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/"programa/motores"))
import ocr_camadas as native
import ocr_espacial as spatial
from ocr_cognitive import CognitiveOCR,engine_identity,oracle,sha,digest,canon
EXE="/usr/bin/tesseract";TESS="/usr/share/tesseract-ocr/5/tessdata"
DEV=["LANTERN","GARDEN","MATRIX","CLOUD","PAPER","BRIDGE","RIVER","FOREST","VECTOR","WINDOW","SIGNAL","GEOMETRY"]
HOLD=["HARBOR","ORCHARD","QUARTZ","SILVER","PENCIL","MEADOW","FALCON","VIOLET","CIRCLE","CANYON","BOTTLE","ANCHOR"]
FONTS=["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf","/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
def make():
    case=ROOT/"qa";case.mkdir(exist_ok=False);(case/"fixtures").mkdir()
    specs=[]
    for i in range(36):
        part="dev" if i<24 else "holdout";words=DEV if i<24 else HOLD;idx=i if i<24 else i-24
        fontpath=FONTS[(i%2)+(0 if i<24 else 2)];font=ImageFont.truetype(fontpath,30+(i%4)*5)
        im=Image.new("RGB",(680,270),(255,255,255) if i%3 else (245,245,240));d=ImageDraw.Draw(im)
        truth=[];mask=np.zeros((270,680),np.uint8);dep=np.full((270,680),np.nan,np.float32)
        labels=[("foreground",255,2.),("background",0,5.),("unknown",127,None)]
        if i%2:labels=labels[1:]+labels[:1]
        vals=[words[(idx+j*3)%len(words)] for j in range(3)]
        kind="calibrated_stereo_m" if i%2==0 else "relative_nearness_0_far_1_near"
        for j,text in enumerate(vals):
            x=25+12*(i%5);y=15+j*90;box=list(d.textbbox((x,y),text,font=font));d.text((x,y),text,font=font,fill=(17,24,38) if i%4 else (0,0,0))
            layer,code,z=labels[j];mask[j*90:(j+1)*90,:]=code
            if z is not None:dep[j*90:(j+1)*90,:]=z
            truth.append({"text":text,"box":box,"layer":layer,"z":z})
        if i%6==5:im=im.filter(ImageFilter.GaussianBlur(.35))
        id=f"{part}-{idx:02d}";p=case/"fixtures"/id;p.mkdir()
        im.save(p/"antes.png");Image.fromarray(mask).save(p/"mascara.png");(p/"resultado.json").write_text(canon({"distance_kind":kind}))
        # Relative fixture deliberately has unrelated stale metric data; native/candidate both skip it.
        np.save(p/"distancia_m.npy",dep if kind=="calibrated_stereo_m" else np.ones((1,1)),allow_pickle=False)
        names=["antes.png","mascara.png","resultado.json"]+(["distancia_m.npy"] if kind=="calibrated_stereo_m" else [])
        cfg={"lang":"eng","psm":6,"min_fraction":.7,"intrinsics":[500.,500.,340.,135.],"min_conf":50.,"min_samples":10}
        specs.append({"id":id,"partition":part,"revision":i+1,"kind":kind,"config":cfg,"files":{n:sha((p/n).read_bytes()) for n in names},"truth":truth,"font_sha":sha(Path(fontpath).read_bytes())})
    # Same image bytes, different mask/depth receipts; reuse verified inference only.
    for j in range(4):
        old=specs[j];src=case/"fixtures"/old["id"];id="composition-"+str(j);p=case/"fixtures"/id;p.mkdir();shutil.copy2(src/"antes.png",p/"antes.png")
        kind="calibrated_stereo_m";mask=np.zeros((270,680),np.uint8);dep=np.full((270,680),np.nan,np.float32)
        labels=[("background",0,7.),("foreground",255,3.),("unknown",127,None)];truth=[]
        for i,(e,(layer,code,z)) in enumerate(zip(old["truth"],labels)):
            mask[i*90:(i+1)*90,:]=code
            if z is not None:dep[i*90:(i+1)*90,:]=z
            truth.append({**e,"layer":layer,"z":z})
        Image.fromarray(mask).save(p/"mascara.png");np.save(p/"distancia_m.npy",dep,allow_pickle=False);(p/"resultado.json").write_text(canon({"distance_kind":kind}))
        specs.append({**old,"id":id,"partition":"review","revision":37+j,"kind":kind,"files":{n:sha((p/n).read_bytes()) for n in ["antes.png","mascara.png","resultado.json","distancia_m.npy"]},"truth":truth})
    scope={"schema":"ocrota.synthetic-scope/1","synthetic_only":True,"engine":engine_identity(EXE,TESS),"fixtures":specs}
    (case/"scope.json").write_text(canon(scope));(case/"holdout-freeze.json").write_text(canon({"scope_sha":sha((case/"scope.json").read_bytes()),"holdout_ids":[s["id"] for s in specs if s["partition"]=="holdout"],"font_hashes":sorted({s["font_sha"] for s in specs if s["partition"]=="holdout"})}))
    return case,specs
def stats(x):
    a=sorted(x);return {"p50_ms":statistics.median(x),"p95_ms":a[int(.95*(len(a)-1))]}
def main():
    case,specs=make();os.environ["TESSDATA_PREFIX"]=TESS
    checks=[]
    def chk(v,n):
        if not v:raise AssertionError(n)
        checks.append(n)
    chk(sha((case/"scope.json").read_bytes())==json.loads((case/"holdout-freeze.json").read_text())["scope_sha"],"holdout frozen before inference")
    chk(not ({s["font_sha"] for s in specs if s["partition"]=="dev"} & {s["font_sha"] for s in specs if s["partition"]=="holdout"}),"independent held-out font families")
    side=case/"ocrota-cognitive-r1.sqlite";c=CognitiveOCR(case/"scope.json",side,EXE,TESS)
    baseline=[];cold=[];warm=[];all_rows=[];before_engine=engine_identity(EXE,TESS)
    before_native={str(p):sha(p.read_bytes()) for p in (ROOT/"programa/motores").glob("ocr_*.py")}
    for s in specs:
        _,im,mask,dep,_,_=c.snapshot(s["id"]);cfg=s["config"]
        t=time.perf_counter_ns();w=native.recognize(im,cfg["lang"],cfg["psm"],EXE);a=native.associate(w,mask,dep,cfg["min_fraction"]);l=spatial.locate(a,mask,dep,*cfg["intrinsics"],cfg["min_conf"],cfg["min_samples"]) if dep is not None else None;baseline.append((time.perf_counter_ns()-t)/1e6)
        n={"words":w,"associated":a,"located":l};req=c.request(s["id"]);t=time.perf_counter_ns();r=c.audit(req);cold.append((time.perf_counter_ns()-t)/1e6)
        chk(r["state"]=="audited" and r["result"]==n,"exact native same task "+s["id"])
        ev=oracle(s,w,a,l,cfg);chk(ev==r["evidence"],"independent oracle equivalent "+s["id"])
        t=time.perf_counter_ns();rep=c.audit(req);warm.append((time.perf_counter_ns()-t)/1e6)
        chk(rep["reused"] and rep["result"]==n and not rep["graph_written"],"repeat exact no graph write "+s["id"])
        all_rows.append({"id":s["id"],"partition":s["partition"],"approved":r["approved"],"evidence":ev,"recognized_reused":r["recognition_cache"]})
    chk(c.inferences==36,"36 novel native LSTM inferences, four image-composition cache hits")
    chk(c.associations==40 and c.spatial_calls==22,"only required native downstream operations")
    chk(sum(x["recognized_reused"] for x in all_rows)==4,"typed same image reuse across changed layer contexts")
    st=c.status();pairs=c.db.execute("SELECT partition,count(*) FROM ledger GROUP BY partition").fetchall();chk(dict(pairs)=={"dev":24,"holdout":12,"review":4},"holdout receipts separate")
    chk(c.db.execute("SELECT count(*) FROM recognition").fetchone()[0]<=24,"holdout never writes recognition learning")
    ranked=c.retrieve([.1,.2,.9],5);nodes=[dict(x) for x in c.db.execute("SELECT * FROM nodes")]
    want=sorted(nodes,key=lambda r:(sum((r[k]-v)**2 for k,v in zip(("x","y","z"),(.1,.2,.9)))/(1+r["weight"]),r["key"]))[:5]
    chk(ranked==want and bool(ranked),"semantic weighted XYZ exact baseline");chk(c.compose(["native_ocr","native_layer","native_spatial"])["state"]=="proposal_only","typed composition candidate")
    chk(c.compose(["native_spatial","native_ocr"])["state"]=="abstain","wrong typed order rejected")
    chk(c.status()==st,"retrieval/recipe does not execute or write")
    req=c.request("dev-00");c.enqueue(req);c.enqueue(req);chk(len(c.pulse(1))==1,"durable queue dedupe");chk(c.pulse(1)==[],"empty repeat pulse")
    chk(c.status()["inferences_this_process"]==36,"queue existing proof no inference")
    c.close()
    # Native CLI on own synthetic fixture, real Tesseract and native report output.
    nativeout=case/"native-cli";p=case/"fixtures"/"dev-00"
    result=subprocess.check_output([sys.executable,str(ROOT/"programa/motores/ocr_camadas.py"),str(p),"--out",str(nativeout),"--lang","eng","--psm","6","--tesseract",EXE],text=True)
    chk((nativeout/"ocr_comparativo.png").is_file() and json.loads(result)==json.loads((nativeout/"ocr.json").read_text())["counts"],"native OCR CLI real output")
    c=CognitiveOCR(case/"scope.json",side,EXE,TESS);r=c.audit(c.request("dev-00"));chk(r["result"]["associated"]==json.loads((nativeout/"ocr.json").read_text())["words"],"candidate identical native CLI OCR layers")
    chk(c.status()["inferences_this_process"]==0 and c.status()["ledger"]==40,"separate reopen exact receipt cache")
    bad={**req,"source_digest":"0"*64};chk(c.audit(bad)["reason"]=="stale_source","source digest stale denied")
    chk(c.audit({**req,"revision":999})["reason"]=="stale_source","revision stale denied")
    chk(c.audit({**req,"id":"private-screen"})["approved"] is False,"no arbitrary source")
    prior=c.status();img=p/"antes.png";data=img.read_bytes();img.write_bytes(data+b"tamper")
    try:chk(c.audit(req)["reason"]=="fixture digest changed","fixture byte mutation rejected, no inference")
    finally:img.write_bytes(data)
    chk(c.status()==prior,"mutation no graph or inference")
    # Tamper only disposable sidecar's output digest; no positive reuse.
    q=c.db.execute("SELECT key,result FROM ledger WHERE partition='dev' ORDER BY rowid LIMIT 1").fetchone();c.db.execute("UPDATE ledger SET result='{}' WHERE key=?",(q["key"],));c.db.commit()
    chk(c.audit(req)["reason"]=="cached_receipt_corrupt","cached result corruption rejected")
    c.db.execute("UPDATE ledger SET result=? WHERE key=?",(q["result"],q["key"]));c.db.commit()
    chk(c.audit(req)["reused"],"restored receipt exact")
    c.close();chk(engine_identity(EXE,TESS)==before_engine,"original model and engine exact hashes unchanged")
    chk({str(p):sha(p.read_bytes()) for p in (ROOT/"programa/motores").glob("ocr_*.py")}==before_native,"native source unchanged")
    result={"checks":checks,"passed":len(checks),"cases":all_rows,"development_approved":sum(x["approved"] and x["partition"]=="dev" for x in all_rows),"holdout_approved":sum(x["approved"] and x["partition"]=="holdout" for x in all_rows),"composition_approved":sum(x["approved"] and x["partition"]=="review" for x in all_rows),"native_baseline":stats(baseline),"cold_audit":stats(cold),"warm_audit":stats(warm),"actual_model":before_engine,"inferences_candidate":36,"baseline_native_inferences":40,"status":st,"model_trained":False,"holdout_training":False,"no_private_inputs":True}
    result["warm_speedup_vs_native"]=result["native_baseline"]["p50_ms"]/result["warm_audit"]["p50_ms"]
    (ROOT/"proof-r1.json").write_text(json.dumps(result,indent=2,sort_keys=True));print(json.dumps({k:v for k,v in result.items() if k not in ("checks","cases")}))
if __name__=="__main__":main()

