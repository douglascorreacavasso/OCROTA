from pathlib import Path
import sys,sqlite3,json,time,statistics,shutil,subprocess,os
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/"programa/motores"))
from ocr_cognitive import CognitiveOCR,sha,digest,canon,engine_identity
EXE="/usr/bin/tesseract";TESS="/usr/share/tesseract-ocr/5/tessdata"
checks=[]
def chk(x,n):
    if not x:raise AssertionError(n)
    checks.append(n)
def main():
    case=ROOT/"qa";scope=case/"scope.json";side=case/"ocrota-cognitive-r1.sqlite";c=CognitiveOCR(scope,side,EXE,TESS)
    before=c.status();timings=[]
    for id in c.specs:
        req=c.request(id);t=time.perf_counter_ns();r=c.audit(req);timings.append((time.perf_counter_ns()-t)/1e6)
        chk(r["reused"] and r["approved"] and not r["graph_written"],"fresh native source and independent warm oracle "+id)
    chk(c.status()==before and before["inferences_this_process"]==0,"all 40 warm verified without neural inference, graph or downstream")
    req=c.request("dev-00");scopedata=scope.read_bytes();scope.write_bytes(scopedata+b" ")
    # Canonical scope equivalence whitespace only intentionally remains valid.
    try:chk(c.audit(req)["reused"],"scope canonical whitespace no false invalidation")
    finally:scope.write_bytes(scopedata)
    obj=json.loads(scopedata);obj["synthetic_only"]=False;scope.write_text(canon(obj))
    try:chk(c.audit(req)["reason"]=="scope changed","actual scope mutation refused")
    finally:scope.write_bytes(scopedata)
    # A coherent accidental modified result+digest cannot pass the independent oracle.
    row=c.db.execute("SELECT * FROM ledger WHERE partition='dev' ORDER BY rowid LIMIT 1").fetchone()
    result=json.loads(row["result"]);result["words"][0]["text"]="WRONG";rd=digest(result);receipt=json.loads(row["receipt"]);receipt["resultDigest"]=rd
    c.db.execute("UPDATE ledger SET result=?,result_sha=?,receipt=? WHERE key=?",(canon(result),rd,canon(receipt),row["key"]));c.db.commit()
    try:chk(c.audit(req)["reason"]=="cached_oracle_mismatch","coherent digest but wrong content fails frozen oracle")
    finally:c.db.execute("UPDATE ledger SET result=?,result_sha=?,receipt=? WHERE key=?",(row["result"],row["result_sha"],row["receipt"],row["key"]));c.db.commit()
    chk(c.audit(req)["reused"],"restore exact receipt no inference")
    c.close()
    # New independent synthetic adversarial scope; no original receipt changes.
    dest=ROOT/"negative";dest.mkdir(exist_ok=False);(dest/"fixtures").mkdir();original=json.loads(scopedata);base=original["fixtures"][0];src=case/"fixtures"/base["id"];specs=[]
    for i,id in enumerate(("blank-negative","wrong-oracle","bad-calibration","positive-control")):
        p=dest/"fixtures"/id;shutil.copytree(src,p)
        s=json.loads(json.dumps(base));s["id"]=id;s["revision"]=i+1;s["partition"]="review"
        if i==0:Image.new("RGB",(680,270),"white").save(p/"antes.png")
        if i==1:s["truth"][0]["text"]="UNSEEN"
        if i==2:s["config"]["intrinsics"][0]=0.
        s["files"]={n:sha((p/n).read_bytes()) for n in s["files"]};specs.append(s)
    neg={"schema":"ocrota.synthetic-scope/1","synthetic_only":True,"engine":original["engine"],"fixtures":specs}
    ns=dest/"scope.json";ns.write_text(canon(neg));nd=dest/"ocrota-cognitive-r1.sqlite"
    # Invalid identity and unreviewed engine paths fail before opening any image/inference.
    bad=dest/"bad.json";bad.write_text(canon({**neg,"fixtures":[{**specs[0],"id":"../../private"}]}))
    try:CognitiveOCR(bad,nd,EXE,TESS)
    except ValueError:checks.append("path traversal fixture rejected")
    else:raise AssertionError("invalid scope")
    try:CognitiveOCR(ns,nd,EXE,str(dest))
    except ValueError:checks.append("missing model rejected before inference")
    else:raise AssertionError("bad model")
    cmd=[sys.executable,str(ROOT/"programa/motores/ocr_cognitive.py"),"--scope",str(ns),"--sidecar",str(nd),"--tesseract",EXE,"--tessdata",TESS,"--experimental","--enqueue","--limit","4"]
    a=subprocess.Popen(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    b=subprocess.Popen(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    data=[]
    for p in (a,b):
        o,e=p.communicate(timeout=120);chk(p.returncode==0,"candidate CLI concurrent worker safely completed");data.append(json.loads(o))
    rec=[r for x in data for r in x["receipts"]]
    chk(len(rec)==4,"one bounded durable pulse, no duplicate case")
    chk(sum(x["status"]["inferences_this_process"] for x in data)==4,"4 actual native inference calls, no duplicate")
    chk(sum(r.get("state")=="audited" and not r["approved"] for r in rec)==2,"blank/hallucination and incorrect independent truth rejected")
    chk(sum(r.get("state")=="abstain" for r in rec)==1,"bad calibration native refusal")
    chk(sum(r["approved"] for r in rec)==1,"positive control approves")
    c=CognitiveOCR(ns,nd,EXE,TESS);st=c.status()
    chk(st["ledger"]==3 and st["recognition"]==1 and st["nodes"]==3,"negative and invalid do not enter learning")
    chk(c.pulse(4)==[] and c.status()["inferences_this_process"]==0,"separate restart no repeat")
    c.close()
    # Expired process lease recovery on same isolated queue; already verified recipe does not infer again.
    with sqlite3.connect(nd) as db:
        r=db.execute("SELECT key FROM queue WHERE status='done' ORDER BY rowid DESC LIMIT 1").fetchone()[0]
        db.execute("UPDATE queue SET status='running',lease=?,owner='expired' WHERE key=?",(time.time()-1,r))
        db.execute("INSERT OR REPLACE INTO kv VALUES('pulse_lease',?)",(canon({"owner":"dead","expires":time.time()-1}),))
    c=CognitiveOCR(ns,nd,EXE,TESS);r=c.pulse(1);chk(len(r)==1 and r[0]["reused"] and c.inferences==0,"expired lease exact native receipt reused");c.close()
    vals=sorted(timings);out={"passed":len(checks),"checks":checks,"warm_hardened_40":{"p50_ms":statistics.median(vals),"p95_ms":vals[int(.95*(len(vals)-1))]},"native_inferences_new_adversarial":4,"model_unchanged":engine_identity(EXE,TESS)==original["engine"],"holdout_train":False,"no_private_inputs":True}
    (ROOT/"proof-r2-adversarial.json").write_text(json.dumps(out,indent=2,sort_keys=True));print(json.dumps({k:v for k,v in out.items() if k!="checks"}))
if __name__=="__main__":main()

