"""OCROTA R3: local synthetic-only bilingual OCR audit. Original Tesseract model untouched."""
import argparse,hashlib,io,json,math,os,sqlite3,sys,time,subprocess,re
from pathlib import Path
from PIL import Image
import numpy as np
import ocr_camadas as native
import ocr_espacial as spatial

HERE=Path(__file__).resolve().parent;FACT=HERE/"cognitive_factories"
NATIVE_REF="d89f0a78c65aad33ceed3054f2d62455075527cb"
NATIVE_PINS={'ocr_camadas.py': '3168f75ee569eb5e1af01230e9b93400898d2dad332aa7a4c5985a71dec45014', 'ocr_espacial.py': '3892152d869306b7eb86abf303cdd6e880e4cd1ebdefd222741ccd481e7969cd'}
FACT_PIN="9afb2c2a2779dd04ea9afc4b691ea0731422afd1db1f925834649d78ff57e985"
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(v):return sha(canon(v).encode())
assert sha((FACT/"factory-pins.json").read_bytes())==FACT_PIN
PINS=json.loads((FACT/"factory-pins.json").read_text())
for name,h in NATIVE_PINS.items():assert sha((HERE/name).read_bytes())==h
for item in PINS["sources"]:assert sha((FACT/item["name"]).read_bytes())==item["sha256"]
for name in ("receita","formula","regras","meta"):sys.path.insert(0,str(FACT/"factories"/name))
from receitas_v32 import grafo_receita
from receitas_v31 import conformidade
from engine import compile_expr,metrics
from mre import MotorRegras,Regra,Observacao,valor_fato
import evolucao as meta

def gate(action,facts):
    obs=[Observacao(k,v,"ocrota-native") for k,v in sorted(facts.items())]
    rule=Regra("ocrota-"+action,(tuple((k,True) for k in sorted(facts)),),"permitir:"+action,1,"validado")
    mre=MotorRegras();mre.autorizar(rule)
    return mre.decidir([rule],obs,action),{k:str(valor_fato(obs,k)) for k in facts}
def edt(a,b):
    q=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        p=[i]
        for j,y in enumerate(b,1):p.append(min(q[j]+1,p[-1]+1,q[j-1]+(x!=y)))
        q=p
    return q[-1]
def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));i=x*y
    return i/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i)
def oracle(spec,words,associated,located,config):
    expected=spec["truth"];texts=[x["text"] for x in words];target=[x["text"] for x in expected]
    cer=edt(" ".join(texts)," ".join(target))/max(1,len(" ".join(target)))
    ok_text=texts==target
    boxes=ok_text and all(iou(w["box"],e["box"])>=.35 for w,e in zip(words,expected))
    layer=ok_text and all(w["layer"]==e["layer"] for w,e in zip(associated,expected))
    metric=spec["kind"]=="calibrated_stereo_m";depth_ok=ok_text
    spatial_ok=ok_text
    if metric and ok_text:
        fx,fy,cx,cy=config["intrinsics"]
        for w,e,r in zip(associated,expected,located):
            z=e["z"]
            if z is None:
                depth_ok &= w["median_distance_m"] is None
                spatial_ok &= r["xyz_m"] is None
            else:
                depth_ok &= w["median_distance_m"] is not None and abs(w["median_distance_m"]-z)<1e-6
                x0,y0,x1,y1=w["box"]
                if w["confidence"]>=config["min_conf"] and (x1-x0)*(y1-y0)>=config["min_samples"]:
                    want=[((x0+x1-1)/2-cx)*z/fx,((y0+y1-1)/2-cy)*z/fy,z]
                    spatial_ok &= r["status"]=="located" and r["xyz_m"] is not None and max(abs(a-b) for a,b in zip(want,r["xyz_m"]))<1e-6
                else:spatial_ok &= r["xyz_m"] is None
    else:
        depth_ok &= all(w["median_distance_m"] is None for w in associated)
        spatial_ok &= located is None
    return {"text_exact":bool(ok_text),"box_iou":bool(boxes),"layer_exact":bool(layer),"depth_exact":bool(depth_ok),"spatial_exact":bool(spatial_ok),"cer":cer,"expected_words":len(target),"observed_words":len(texts)}
KNOWN_MODELS={"eng":"7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2","por":"016c6a371bb1e4c48fe521908cf3ba3d751fade0ab846ad5d4086b563f5c528c"}
KNOWN_ENGINES={"74b76a5b994adcc18be362bf64ed5118082b2401d5d9a35242e92fc4c62e2b4b":{"eng"},"ccd044d6cf16eaaad151260e1fcc5e3e1504cd1b8644e940b4f7ae3e315dd0d3":{"eng","por"}}
def engine_identity(executable,tessdata,languages=("eng",)):
    exe=Path(executable).resolve();td=Path(tessdata).resolve()
    if exe.name.casefold() not in ("tesseract","tesseract.exe") or not exe.is_file():raise ValueError("installed local engine required")
    if not isinstance(languages,(tuple,list)) or not languages or len(languages)!=len(set(languages)) or any(x not in KNOWN_MODELS for x in languages):raise ValueError("explicit reviewed language list")
    es=sha(exe.read_bytes())
    if es not in KNOWN_ENGINES or not set(languages)<=KNOWN_ENGINES[es]:raise ValueError("unreviewed engine/model; separate native review required")
    models={}
    for lang in sorted(languages):
        model=td/(lang+".traineddata")
        if not model.is_file() or model.is_symlink():raise ValueError("installed local language model required")
        models[lang]=sha(model.read_bytes())
        if models[lang]!=KNOWN_MODELS[lang]:raise ValueError("unreviewed language model")
    return {"executable_sha":es,"models":models,"languages":sorted(languages),"oem":1,"native_ref":NATIVE_REF,"numpy":np.__version__,"pillow":Image.__version__}
class CognitiveOCR:
    def __init__(self,scope_file,sidecar,executable,tessdata):
        self.scope_file=Path(scope_file).resolve();self.root=self.scope_file.parent
        self.scope=json.loads(self.scope_file.read_text())
        if self.scope.get("schema")!="ocrota.synthetic-scope/1" or self.scope.get("synthetic_only") is not True:raise ValueError("synthetic approved scope required")
        self.scope_digest=digest(self.scope);self.specs={x["id"]:x for x in self.scope["fixtures"]}
        if any(not re.fullmatch(r"[a-z0-9-]{1,64}",id) for id in self.specs):raise ValueError("invalid fixture identity")
        if len(self.specs)!=len(self.scope["fixtures"]):raise ValueError("duplicate fixtures")
        self.executable=str(Path(executable).resolve());self.tessdata=str(Path(tessdata).resolve());self.engine=engine_identity(executable,tessdata,self.scope["engine"]["languages"])
        if self.scope["engine"]!=self.engine:raise ValueError("engine/model mismatch")

        os.environ["TESSDATA_PREFIX"]=self.tessdata
        p=Path(sidecar)
        if p.is_symlink() or p.name!="ocrota-cognitive-r3.sqlite":raise ValueError("isolated sidecar")
        self.db=sqlite3.connect(p);self.db.row_factory=sqlite3.Row
        self.db.executescript("""CREATE TABLE IF NOT EXISTS kv(name TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS preflight(key TEXT PRIMARY KEY,receipt TEXT);
        CREATE TABLE IF NOT EXISTS recognition(key TEXT PRIMARY KEY,words TEXT,result_sha TEXT,source_sha TEXT,engine_sha TEXT);
        CREATE TABLE IF NOT EXISTS ledger(key TEXT PRIMARY KEY,receipt TEXT,result TEXT,result_sha TEXT,partition TEXT);
        CREATE TABLE IF NOT EXISTS nodes(key TEXT PRIMARY KEY,token TEXT,layer TEXT,weight REAL,x REAL,y REAL,z REAL);
        CREATE TABLE IF NOT EXISTS edges(a TEXT,b TEXT,kind TEXT,PRIMARY KEY(a,b,kind));
        CREATE TABLE IF NOT EXISTS queue(key TEXT PRIMARY KEY,request TEXT,status TEXT,lease REAL,owner TEXT,receipt TEXT);""")
        prev=self.db.execute("SELECT value FROM kv WHERE name='scope'").fetchone()
        if prev and prev[0]!=self.scope_digest:raise ValueError("new scope needs new sidecar")
        self.db.execute("INSERT OR IGNORE INTO kv VALUES('scope',?)",(self.scope_digest,));meta.setup(self.db);self.db.commit()
        self.inferences=0;self.associations=0;self.spatial_calls=0
    def close(self):self.db.close()
    def snapshot(self,id):
        if id not in self.specs:raise ValueError("not approved synthetic fixture")
        if digest(json.loads(self.scope_file.read_text()))!=self.scope_digest:raise ValueError("scope changed")
        for name,h in NATIVE_PINS.items():
            if sha((HERE/name).read_bytes())!=h:raise ValueError("native source changed")
        s=self.specs[id]
        if type(s["revision"]) is not int or s["partition"] not in ("dev","holdout","review") or s["kind"] not in ("relative_nearness_0_far_1_near","calibrated_stereo_m"):raise ValueError("fixture schema")
        folder=self.root/"fixtures"/id
        if folder.resolve()!=folder or not folder.is_relative_to(self.root/"fixtures") or not folder.is_dir():raise ValueError("fixture directory")
        names=["antes.png","mascara.png","resultado.json"]+(["distancia_m.npy"] if s["kind"]=="calibrated_stereo_m" else [])
        raw={}
        for name in names:
            p=folder/name
            if p.is_symlink() or not p.is_file() or p.stat().st_size>10_000_000:raise ValueError("fixture file")
            raw[name]=p.read_bytes()
            if sha(raw[name])!=s["files"][name]:raise ValueError("fixture digest changed")
        if json.loads(raw["resultado.json"])["distance_kind"]!=s["kind"]:raise ValueError("distance kind")
        if engine_identity(self.executable,self.tessdata,self.engine["languages"])!=self.engine or os.environ.get("TESSDATA_PREFIX")!=self.tessdata:raise ValueError("model/engine changed")
        rawim=Image.open(io.BytesIO(raw["antes.png"]))
        if rawim.width*rawim.height>2_000_000:raise ValueError("image pixel limit")
        im=rawim.convert("RGB")
        mask=np.asarray(Image.open(io.BytesIO(raw["mascara.png"])).convert("L"))
        dep=np.load(io.BytesIO(raw["distancia_m.npy"]),allow_pickle=False) if "distancia_m.npy" in raw else None
        if im.width*im.height>2_000_000 or mask.shape!=(im.height,im.width) or not np.isin(mask,[0,127,255]).all() or dep is not None and dep.shape!=mask.shape:raise ValueError("shape or mask")
        return s,im,mask,dep,digest([s["files"],s["revision"],s["config"],self.engine]),sha(raw["antes.png"])
    def request(self,id):
        s,_,_,_,source,_=self.snapshot(id)
        return {"id":id,"revision":s["revision"],"source_digest":source,"operation":"ocr_layer_spatial","scope":self.scope_digest}
    def preflight(self,req,spec,image):
        stages=["native_ocr","native_layer","native_spatial" if spec["kind"]=="calibrated_stereo_m" else "relative_skip"]
        edges=[[stages[0],stages[1]],[stages[1],stages[2]]]
        key=digest([FACT_PIN,req,stages,edges])
        old=self.db.execute("SELECT receipt FROM preflight WHERE key=?",(key,)).fetchone()
        if old:return json.loads(old[0]),True
        plan=meta.choose_recipe(limited=True);assert meta.validate(plan["escolhida"]["passos"])[0]
        rule,truth=gate("admit",{"scope_verified":True,"local_model":True,"typed_operations":True,"synthetic_source":True})
        if rule!="permitido":raise ValueError("rule gate")
        value=compile_expr("w*h",["w","h"])([[image.width,image.height]])
        m=metrics(value,[image.width*image.height],1e-12,1e-12)
        if m["acerto"]!=1 or m["invalidos"]!=0:raise ValueError("pixel formula")
        g=grafo_receita({"nos":stages,"arestas":edges})
        if g["ordem"]!=stages:raise ValueError("recipe order")
        r={"key":key,"revision":req["revision"],"order":["metacognition_plan","rule_gate","formula_evaluate_or_skip","recipe_graph"],"stages":stages,"perStep":{"plan":plan["escolhida"],"rule":truth,"formula":m},"steps":stages,"factory_revision":PINS["factory_revision"]}
        self.db.execute("INSERT OR IGNORE INTO preflight VALUES(?,?)",(key,canon(r)));self.db.commit()
        return r,False
    def audit(self,req):
        if set(req)!={"id","revision","source_digest","operation","scope"} or req["scope"]!=self.scope_digest or req["operation"]!="ocr_layer_spatial":raise ValueError("typed request")
        try:s,im,mask,dep,source,imgsha=self.snapshot(req["id"])
        except ValueError as e:return {"state":"abstain","reason":str(e),"approved":False,"graph_written":False}
        if source!=req["source_digest"] or s["revision"]!=req["revision"]:return {"state":"abstain","reason":"stale_source","approved":False,"graph_written":False}
        key=digest([req,self.engine,FACT_PIN]);pre,prehit=self.preflight(req,s,im)
        prior=self.db.execute("SELECT receipt,result,result_sha FROM ledger WHERE key=?",(key,)).fetchone()
        if prior:
            result=json.loads(prior["result"]);r=json.loads(prior["receipt"])
            if digest(result)!=prior["result_sha"] or r["resultDigest"]!=prior["result_sha"]:return {"state":"abstain","reason":"cached_receipt_corrupt","approved":False,"graph_written":False}
            observed=oracle(s,result["words"],result["associated"],result["located"],s["config"])
            expected=all(observed[k] for k in ("text_exact","box_iou","layer_exact","depth_exact","spatial_exact"))
            if observed!=r["evidence"] or expected!=r["approved"] or r["revision"]!=s["revision"] or r["preflightKey"]!=pre["key"]:return {"state":"abstain","reason":"cached_oracle_mismatch","approved":False,"graph_written":False}
            return {**r,"result":result,"reused":True,"native_source_fresh":True,"graph_written":False}
        cfg=s["config"]
        langs=cfg["lang"].split("+")
        if not langs or len(langs)!=len(set(langs)) or any(lang not in self.engine["models"] for lang in langs) or cfg.get("oem")!=1 or type(cfg["psm"]) is not int or not 0<=cfg["psm"]<=13:raise ValueError("approved local OCR options and explicit LSTM OEM1")
        selected_models={lang:self.engine["models"][lang] for lang in langs}
        rk=digest([imgsha,self.engine["executable_sha"],selected_models,cfg["lang"],cfg["psm"],cfg["oem"],NATIVE_PINS["ocr_camadas.py"]])
        old=self.db.execute("SELECT * FROM recognition WHERE key=?",(rk,)).fetchone()
        if old:
            words=json.loads(old["words"])
            if digest(words)!=old["result_sha"] or old["source_sha"]!=imgsha or old["engine_sha"]!=digest(self.engine):return {"state":"abstain","reason":"recognition_cache_corrupt","approved":False,"graph_written":False}
            reco_hit=True
        else:
            words=native.recognize(im,cfg["lang"],cfg["psm"],self.executable,cfg["oem"],self.tessdata);self.inferences+=1;reco_hit=False
        trace=["native_ocr"];associated=native.associate(words,mask,dep,cfg["min_fraction"]);self.associations+=1;trace.append("native_layer")
        if dep is not None:
            located=spatial.locate(associated,mask,dep,*cfg["intrinsics"],cfg["min_conf"],cfg["min_samples"]);self.spatial_calls+=1;trace.append("native_spatial")
        else:located=None;trace.append("relative_skip")
        result={"words":words,"associated":associated,"located":located}
        evidence=oracle(s,words,associated,located,cfg);cf=conformidade({"variantes":[pre["steps"]],"observado":trace})
        # Fresh source/model verification prior to positive graph admission.
        _,_,_,_,after,_=self.snapshot(req["id"])
        if after!=source:return {"state":"abstain","reason":"source_changed","approved":False,"graph_written":False}
        rule,truth=gate("final",{"conformity":cf["conforme"],"text":evidence["text_exact"],"boxes":evidence["box_iou"],"layers":evidence["layer_exact"],"depth":evidence["depth_exact"],"spatial":evidence["spatial_exact"],"source_current":True})
        approved=rule=="permitido";r={"state":"audited","fixture":req["id"],"revision":s["revision"],"preflightKey":pre["key"],"approved":approved,"resultDigest":digest(result),"stages":["recipe_conformity_or_skip","rule_gate","metacognition_validate/assertion_or_reflect"],"truth":truth,"evidence":evidence,"partition":s["partition"],"native_source_fresh":True,"preflight_cache":prehit,"recognition_cache":reco_hit,"language":cfg["lang"],"model_hashes":selected_models,"oem":1,"reused":False,"graph_written":False}
        self.db.execute("BEGIN IMMEDIATE")
        try:
            prior=self.db.execute("SELECT receipt,result,result_sha FROM ledger WHERE key=?",(key,)).fetchone()
            if prior:
                self.db.commit();return {**json.loads(prior["receipt"]),"result":json.loads(prior["result"]),"reused":True,"graph_written":False}
            # Holdout can be measured but never learns semantic graph or builds reusable recognition.
            if approved and s["partition"] in ("dev","review"):
                meta.assertion(self.db,key,"native_ocr_oracle_verified",True,0,None,"ocrota-synthetic")
                if not reco_hit:self.db.execute("INSERT OR IGNORE INTO recognition VALUES(?,?,?,?,?)",(rk,canon(words),digest(words),imgsha,digest(self.engine)))
                nodes=[]
                for w in associated:
                    token=w["text"].casefold();layer=w["layer"];nk=digest([token,layer])
                    bx=w["box"];xyz=((bx[0]+bx[2])/(2*im.width),(bx[1]+bx[3])/(2*im.height),w["confidence"]/100.)
                    weight=max(.001,w["confidence"]/100.);old=self.db.execute("SELECT weight,x,y,z FROM nodes WHERE key=?",(nk,)).fetchone()
                    if old:xyz=tuple((old[0]*old[i+1]+weight*xyz[i])/(old[0]+weight) for i in range(3));weight+=old[0]
                    self.db.execute("INSERT OR REPLACE INTO nodes VALUES(?,?,?,?,?,?,?)",(nk,token,layer,weight,*xyz));nodes.append(nk)
                for a,b in zip(nodes,nodes[1:]):
                    if a!=b:self.db.execute("INSERT OR IGNORE INTO edges VALUES(?,?,'observed_order')",(a,b))
                r["graph_written"]=True
            elif not approved and s["partition"] in ("dev","review"):meta.reflect(self.db,"ocr_receipt","ocrota-synthetic",{"key":key,"evidence":evidence})
            r["metacognition_validation"]=meta.validate(meta.choose_recipe(limited=True)["escolhida"]["passos"])[0]
            self.db.execute("INSERT INTO ledger VALUES(?,?,?,?,?)",(key,canon(r),canon(result),digest(result),s["partition"]))
            self.db.commit()
        except Exception:self.db.rollback();raise
        return {**r,"result":result}
    def enqueue(self,req):
        k=digest(req)
        with self.db:self.db.execute("INSERT OR IGNORE INTO queue VALUES(?,?,'pending',NULL,NULL,NULL)",(k,canon(req)))
        return k
    def pulse(self,limit=4):
        if type(limit) is not int or not 1<=limit<=8:raise ValueError("bounded pulse")
        results=[];owner=sha(str(time.time_ns()).encode())
        self.db.execute("BEGIN IMMEDIATE")
        prior=self.db.execute("SELECT value FROM kv WHERE name='pulse_lease'").fetchone()
        if prior and json.loads(prior[0])["expires"]>time.time():self.db.commit();return []
        self.db.execute("INSERT OR REPLACE INTO kv VALUES('pulse_lease',?)",(canon({"owner":owner,"expires":time.time()+180}),));self.db.commit()
        try:
            for _ in range(limit):
                self.db.execute("BEGIN IMMEDIATE")
                row=self.db.execute("SELECT key,request FROM queue WHERE status='pending' OR status='running' AND lease<? ORDER BY rowid LIMIT 1",(time.time(),)).fetchone()
                if not row:self.db.commit();break
                self.db.execute("UPDATE kv SET value=? WHERE name='pulse_lease'",(canon({"owner":owner,"expires":time.time()+180}),))
                self.db.execute("UPDATE queue SET status='running',lease=?,owner=? WHERE key=?",(time.time()+180,owner,row["key"]));self.db.commit()
                try:r=self.audit(json.loads(row["request"]))
                except (ValueError,RuntimeError) as e:r={"state":"abstain","reason":str(e),"approved":False,"graph_written":False}
                with self.db:self.db.execute("UPDATE queue SET status='done',receipt=?,lease=NULL,owner=NULL WHERE key=? AND owner=?",(canon({k:v for k,v in r.items() if k!="result"}),row["key"],owner))
                results.append(r)
            return results
        finally:
            with self.db:
                v=self.db.execute("SELECT value FROM kv WHERE name='pulse_lease'").fetchone()
                if v and json.loads(v[0])["owner"]==owner:self.db.execute("DELETE FROM kv WHERE name='pulse_lease'")
    def retrieve(self,xyz,limit=5):
        if len(xyz)!=3 or not all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=1 for v in xyz) or type(limit) is not int or not 1<=limit<=16:raise ValueError("semantic coordinates")
        return sorted((dict(r) for r in self.db.execute("SELECT * FROM nodes")),key=lambda r:(sum((r[k]-v)**2 for k,v in zip(("x","y","z"),xyz))/(1+r["weight"]),r["key"]))[:limit]
    def compose(self,stages):
        # Closed domain typed chain: no arbitrary operation or run.
        if stages not in (["native_ocr","native_layer"],["native_ocr","native_layer","native_spatial"]):return {"state":"abstain","reason":"typed_order"}
        return {"state":"proposal_only","graph":grafo_receita({"nos":stages,"arestas":[[a,b] for a,b in zip(stages,stages[1:])]}),"executed":False}
    def status(self):
        return {**{t:self.db.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in ("ledger","recognition","nodes","edges","queue","preflight")},"inferences_this_process":self.inferences,"associations_this_process":self.associations,"spatial_this_process":self.spatial_calls,"model_unchanged":engine_identity(self.executable,self.tessdata,self.engine["languages"])==self.engine,"promoted":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--scope",required=True);p.add_argument("--sidecar",required=True);p.add_argument("--tesseract",required=True);p.add_argument("--tessdata",required=True);p.add_argument("--limit",type=int,default=4);p.add_argument("--enqueue",action="store_true");p.add_argument("--experimental",action="store_true",required=True)
    a=p.parse_args();c=CognitiveOCR(a.scope,a.sidecar,a.tesseract,a.tessdata)
    try:
        if a.enqueue:
            for id in c.specs:c.enqueue(c.request(id))
        r=c.pulse(a.limit);print(json.dumps({"status":c.status(),"receipts":[{k:v for k,v in x.items() if k!="result"} for x in r]},sort_keys=True))
    finally:c.close()
if __name__=="__main__":main()

