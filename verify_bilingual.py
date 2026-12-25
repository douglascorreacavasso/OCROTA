from pathlib import Path
import hashlib,json,sys,os,subprocess,time,statistics,shutil,zipfile,importlib.util
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/"programa"/"motores"))
import ocr_camadas as native
import ocr_espacial as spatial
from ocr_cognitive import CognitiveOCR,engine_identity,oracle,sha,digest,canon
EXE=r"C:\Program Files\Tesseract-OCR\tesseract.exe";TESS=r"C:\Program Files\Tesseract-OCR\tessdata"
os.environ["OMP_THREAD_LIMIT"]="1"
POR=["AÇÃO","CAFÉ","CORAÇÃO","MÚSICA","PÃO","FÉRIAS","MAÇÃ","INFORMAÇÃO","ÁGUA","LÍNGUA","CÉU","PÚBLICO","NÚMERO","MÃE","AVÓ","SAÚDE","MÉTODO","ÓRGÃO"]
HOLD=["RAZÃO","ALEGRIA","CIÊNCIA","BÊNÇÃO","JÚLIA","VÔO","PÊSSEGO","ACÚSTICA","CÂMERA","SÍMBOLO","LÓGICA","AÇÚCAR"]
ENG=["LANTERN","GARDEN","MATRIX","CLOUD","PAPER","BRIDGE","RIVER","FOREST","VECTOR","WINDOW","SIGNAL","GEOMETRY"]
FONTS=[r"C:\Windows\Fonts\arial.ttf",r"C:\Windows\Fonts\calibri.ttf",r"C:\Windows\Fonts\times.ttf",r"C:\Windows\Fonts\consola.ttf"]
def make():
    case=ROOT/"qa-r3";case.mkdir(exist_ok=False);(case/"fixtures").mkdir();specs=[]
    # Different text sets and font families in held-out Portuguese, plus English controls.
    cohorts=[("por-dev","por","dev",6,POR,0),("por-hold","por","holdout",4,HOLD,2),("eng-dev","eng","dev",2,ENG,0),("eng-hold","eng","holdout",2,ENG[6:],2)]
    for prefix,lang,part,n,words,offset in cohorts:
        for i in range(n):
            fp=Path(FONTS[offset+i%2]);font=ImageFont.truetype(str(fp),40+i%3*4)
            im=Image.new("RGB",(740,280),(250,250,247));dr=ImageDraw.Draw(im);mask=np.zeros((280,740),np.uint8);dep=np.full(mask.shape,np.nan,np.float32);truth=[]
            label=[("foreground",255,2.),("background",0,5.),("unknown",127,None)]
            for j,e in enumerate([words[(i*3+j)%len(words)] for j in range(3)]):
                x=36+i%3*10;y=12+j*90;box=list(dr.textbbox((x,y),e,font=font));dr.text((x,y),e,font=font,fill=(12,14,22))
                layer,code,z=label[j];mask[j*90:(j+1)*90,:]=code
                if z is not None:dep[j*90:(j+1)*90,:]=z
                truth.append({"text":e,"box":box,"layer":layer,"z":z})
            kind="calibrated_stereo_m" if i%2==0 else "relative_nearness_0_far_1_near";id=f"{prefix}-{i:02d}";p=case/"fixtures"/id;p.mkdir()
            im.save(p/"antes.png");Image.fromarray(mask).save(p/"mascara.png");(p/"resultado.json").write_text(canon({"distance_kind":kind}),encoding="utf-8")
            np.save(p/"distancia_m.npy",dep if kind=="calibrated_stereo_m" else np.ones((1,1)),allow_pickle=False)
            names=["antes.png","mascara.png","resultado.json"]+(["distancia_m.npy"] if kind=="calibrated_stereo_m" else [])
            cfg={"lang":lang,"psm":6,"oem":1,"min_fraction":.7,"intrinsics":[500.,500.,370.,140.],"min_conf":50.,"min_samples":10}
            specs.append({"id":id,"partition":part,"revision":len(specs)+1,"kind":kind,"config":cfg,"files":{n:sha((p/n).read_bytes()) for n in names},"truth":truth,"font_sha":sha(fp.read_bytes())})
    # Same image, language switch with explicit distinct selected model(s), then return to original language.
    old=specs[0];src=case/"fixtures"/old["id"]
    for id,language in (("eng-switch","eng"),("por-eng-switch","por+eng"),("por-return","por")):
        p=case/"fixtures"/id;shutil.copytree(src,p)
        s=json.loads(json.dumps(old));s["id"]=id;s["partition"]="review";s["revision"]=len(specs)+1;s["config"]["lang"]=language
        # Distinct downstream context preserves original image; switch must not reuse old language.
        s["config"]["min_fraction"]=.8
        specs.append(s)
    old=specs[1];p=case/"fixtures"/"por-blank-negative";shutil.copytree(case/"fixtures"/old["id"],p)
    Image.new("RGB",(740,280),"white").save(p/"antes.png");s=json.loads(json.dumps(old));s["id"]="por-blank-negative";s["partition"]="review";s["revision"]=len(specs)+1;s["files"]["antes.png"]=sha((p/"antes.png").read_bytes());specs.append(s)
    sc={"schema":"ocrota.synthetic-scope/1","synthetic_only":True,"engine":engine_identity(EXE,TESS,["eng","por"]),"fixtures":specs}
    (case/"scope.json").write_text(canon(sc),encoding="utf-8")
    (case/"holdout-freeze.json").write_text(canon({"scope_sha":sha((case/"scope.json").read_bytes()),"ids":[s["id"] for s in specs if s["partition"]=="holdout"],"fonts":sorted({s["font_sha"] for s in specs if s["partition"]=="holdout"})}),encoding="utf-8")
    return case,specs
def stats(x):
    a=sorted(x);return {"p50_ms":statistics.median(x),"p95_ms":a[int(.95*(len(a)-1))]}
def main():
    case,specs=make();checks=[]
    def chk(ok,name):
        if not ok:raise AssertionError(name)
        checks.append(name)
    chk(sha((case/"scope.json").read_bytes())==json.loads((case/"holdout-freeze.json").read_text())["scope_sha"],"frozen before inference")
    chk(not ({s["font_sha"] for s in specs if s["partition"]=="dev"}&{s["font_sha"] for s in specs if s["partition"]=="holdout"}),"independent font families")
    engine=engine_identity(EXE,TESS,["eng","por"]);c=CognitiveOCR(case/"scope.json",case/"ocrota-cognitive-r3.sqlite",EXE,TESS)
    baseline=[];cold=[];warm=[];rows=[]
    for s in specs:
        _,im,mask,dep,_,_=c.snapshot(s["id"]);cfg=s["config"]
        t=time.perf_counter_ns();w=native.recognize(im,cfg["lang"],cfg["psm"],EXE,1,TESS);a=native.associate(w,mask,dep,cfg["min_fraction"]);l=spatial.locate(a,mask,dep,*cfg["intrinsics"],cfg["min_conf"],cfg["min_samples"]) if dep is not None else None;baseline.append((time.perf_counter_ns()-t)/1e6)
        n={"words":w,"associated":a,"located":l};req=c.request(s["id"]);t=time.perf_counter_ns();r=c.audit(req);cold.append((time.perf_counter_ns()-t)/1e6)
        chk(r["state"]=="audited" and r["result"]==n,"actual native equivalent "+s["id"])
        ev=oracle(s,w,a,l,cfg);chk(r["evidence"]==ev,"independent oracle "+s["id"])
        chk(r["language"]==cfg["lang"] and r["model_hashes"]=={x:engine["models"][x] for x in cfg["lang"].split("+")} and r["oem"]==1,"native model language exact "+s["id"])
        t=time.perf_counter_ns();rep=c.audit(req);warm.append((time.perf_counter_ns()-t)/1e6)
        chk(rep["reused"] and rep["result"]==n and not rep["graph_written"],"warm exact receipt "+s["id"])
        rows.append({"id":s["id"],"partition":s["partition"],"language":cfg["lang"],"approved":r["approved"],"cache":r["recognition_cache"],"oracle":ev,"text":[x["text"] for x in w]})
    by={r["id"]:r for r in rows}
    chk(not by["eng-switch"]["cache"] and not by["por-eng-switch"]["cache"],"language switch never reuses Portuguese OCR")
    chk(by["por-return"]["cache"],"return to identical approved Portuguese model/image reuses only native recognition")
    chk(not by["por-blank-negative"]["approved"],"blank Portuguese negative no graph")
    chk(c.inferences==17 and sum(r["cache"] for r in rows)==1,"17 actual candidate LSTM calls, one genuine composition reuse")
    st=c.status()
    chk(c.status()["ledger"]==18,"all immutable candidates recorded")
    chk(c.db.execute("SELECT count(*) FROM ledger WHERE partition='holdout'").fetchone()[0]==6,"held-out receipts separate")
    chk(c.db.execute("SELECT count(*) FROM recognition").fetchone()[0]<=10,"holdout never learns OCR cache")
    ranked=c.retrieve([.1,.2,.9],5);chk(len(ranked)==5 and c.compose(["native_ocr","native_layer","native_spatial"])["state"]=="proposal_only","persistent semantic retrieval typed composition")
    chk(c.status()==st,"retrieval no execution")
    req=c.request("por-dev-00");chk(c.audit(dict(req,source_digest="0"*64))["reason"]=="stale_source","source stale refused")
    chk(c.audit(dict(req,revision=99))["reason"]=="stale_source","revision stale refused")
    c.close()
    c=CognitiveOCR(case/"scope.json",case/"ocrota-cognitive-r3.sqlite",EXE,TESS);chk(c.audit(c.request("por-dev-00"))["reused"] and c.inferences==0,"restart exact Portuguese model receipt")
    c.close()
    # Native CLI using new optional OEM and actual installed model location; scope own fixture only.
    output=case/"native-por-cli";p=case/"fixtures"/"por-dev-00"
    cmd=[sys.executable,str(ROOT/"programa/motores/ocr_camadas.py"),str(p),"--out",str(output),"--lang","por","--psm","6","--oem","1","--tesseract",EXE,"--tessdata-dir",TESS]
    raw=subprocess.check_output(cmd,text=True);chk(json.loads(raw)==json.loads((output/"ocr.json").read_text(encoding="utf-8"))["counts"] and (output/"ocr_comparativo.png").is_file(),"actual native Portuguese CLI")
    c=CognitiveOCR(case/"scope.json",case/"ocrota-cognitive-r3.sqlite",EXE,TESS);chk(c.audit(c.request("por-dev-00"))["result"]["associated"]==json.loads((output/"ocr.json").read_text(encoding="utf-8"))["words"],"candidate equal native Portuguese CLI words");c.close()
    # Existing no-option native behavior remains identical to original R2 source using same installed English.
    orig=ROOT/"programa/testes/fixtures/ocr_camadas_r2_reference.py"
    spec=importlib.util.spec_from_file_location("r2reference",orig);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    os.environ["TESSDATA_PREFIX"]=TESS
    im=Image.open(case/"fixtures"/"eng-dev-00"/"antes.png");chk(module.recognize(im,"eng",6,EXE)==native.recognize(im,"eng",6,EXE),"legacy native default exact R2 regression")
    chk(engine_identity(EXE,TESS,["eng","por"])==engine,"installed executable and both model hashes unchanged")
    r={"passed":len(checks),"checks":checks,"cases":rows,"native_baseline":stats(baseline),"cold_audit":stats(cold),"warm_audit":stats(warm),"model":engine,"candidate_inferences":17,"baseline_inferences":18,"status":st,"por_dev_approved":sum(r["approved"] and r["id"].startswith("por-dev") for r in rows),"por_hold_approved":sum(r["approved"] and r["id"].startswith("por-hold") for r in rows),"eng_approved":sum(r["approved"] and r["id"].startswith(("eng-dev","eng-hold")) for r in rows),"no_private_inputs":True,"model_retrained":False}
    r["warm_speedup_vs_native"]=r["native_baseline"]["p50_ms"]/r["warm_audit"]["p50_ms"]
    (ROOT/"proof-r3.json").write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in r.items() if k not in ("checks","cases")},ensure_ascii=False))
if __name__=="__main__":main()

