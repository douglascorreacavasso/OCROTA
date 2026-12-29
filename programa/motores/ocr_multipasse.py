"""Optional OCR multipass: exact-text agreement, original-coordinate evidence."""
import math
import subprocess
from PIL import Image, ImageOps
from ocr_camadas import recognize

def _iou(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    return inter/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter)

def run(image, *, lang="por+eng", executable="tesseract", recognizer=None):
    """Return candidate observations, not calibrated probabilities or corrected text."""
    if not isinstance(image,Image.Image) or image.width*image.height>8_000_000:
        raise ValueError("PIL image within 8 MP required")
    read=recognizer or recognize
    original=image.convert("RGB")
    w,h=original.size
    variants=[("original",original,11),("contrast",ImageOps.autocontrast(ImageOps.grayscale(original)),11),
              ("enlarged",original.resize((w*2,h*2),Image.Resampling.LANCZOS),11)]
    groups=[]; errors=[]; completed=[]
    for name,frame,psm in variants:
        try:
            words=read(frame,lang=lang,psm=psm,executable=executable)
            rows=[]
            for word in words:
                text=word["text"]; score=float(word["confidence"]); box=word["box"]
                if not isinstance(text,str) or not text.strip() or not math.isfinite(score) or not 0<=score<=100:
                    continue
                x0,y0,x1,y1=map(float,box)
                if not (0<=x0<x1<=frame.width and 0<=y0<y1<=frame.height):
                    continue
                b=[math.floor(x0*w/frame.width),math.floor(y0*h/frame.height),
                   math.ceil(x1*w/frame.width),math.ceil(y1*h/frame.height)]
                rows.append({"text":text,"confidence":score,"box":b,"pass":name})
        except (RuntimeError,ValueError,KeyError,TypeError,TimeoutError,OSError,subprocess.TimeoutExpired) as exc:
            errors.append({"pass":name,"error":str(exc)}); continue
        completed.append(name)
        for row in rows:
            candidates=[(_iou(g["anchor"],row["box"]),i) for i,g in enumerate(groups)
                        if name not in {r["pass"] for r in g["observations"]}]
            matches=[(v,i) for v,i in candidates if v>=.5]
            if matches:
                _,i=max(matches); groups[i]["observations"].append(row)
            else:
                groups.append({"anchor":row["box"],"observations":[row]})
    output=[]
    for g in groups:
        obs=g["observations"]; alternatives={}
        for r in obs:
            alternatives.setdefault(r["text"],[]).append(r["pass"])
        ranked=sorted(alternatives.items(),key=lambda item:(-len(item[1]),item[0]))
        text,votes=ranked[0]
        status="agreement" if len(votes)>=2 and len(ranked)==1 else ("conflict" if len(ranked)>1 else "single_pass")
        output.append({"box":g["anchor"],"text":text if status=="agreement" else None,
                       "status":status,"alternatives":[{"text":t,"passes":p} for t,p in ranked],
                       "observations":obs,"requires_review":True})
    output.sort(key=lambda r:(r["box"][1],r["box"][0]))
    return {"schema":"ocrota.ocr-multipass.v1","size_px":[w,h],"completed_passes":completed,
            "errors":errors,"regions":output,"status":"complete" if len(completed)==3 else ("partial" if completed else "failed")}
