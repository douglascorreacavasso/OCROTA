"""Optional independent RapidOCR comparison, preserving disagreements and segmentation."""
import math
import numpy as np
from PIL import Image
from ocr_camadas import recognize
from ocr_multipasse import _iou

def rapid_lines(image, engine=None):
    if engine is None:
        from rapidocr_onnxruntime import RapidOCR
        engine=RapidOCR()
    # Legacy 1.4.4 ndarray input is BGR, results are line polygons/text/scores.
    rows,_=engine(np.asarray(image.convert("RGB"))[:,:,::-1].copy())
    output=[]
    for quad,text,score in ([] if rows is None else rows):
        p=np.asarray(quad,dtype=float)
        score=float(score)
        if p.shape!=(4,2) or not np.isfinite(p).all() or not isinstance(text,str) or not text.strip() or not 0<=score<=1:
            raise ValueError("Invalid RapidOCR row")
        w,h=image.size
        x0,y0=np.floor(p.min(axis=0)).astype(int)
        x1,y1=np.ceil(p.max(axis=0)).astype(int)
        b=[max(0,int(x0)),max(0,int(y0)),min(w,int(x1)),min(h,int(y1))]
        if b[0]>=b[2] or b[1]>=b[3]:
            raise ValueError("RapidOCR box outside image")
        output.append({"text":text,"box":b,"score":score,"granularity":"line"})
    return output

def run(image, *, lang="por+eng", tesseract=None, rapid_engine=None):
    if not isinstance(image,Image.Image) or image.width*image.height>8_000_000:
        raise ValueError("PIL image within 8 MP required")
    results={}; errors={}
    # Confidence scales are engine-specific, not comparable probabilities.
    for name,reader in (("tesseract",lambda: (tesseract or recognize)(image,lang=lang,psm=11)),
                        ("rapidocr",lambda: rapid_lines(image,rapid_engine))):
        try:
            rows=reader()
            clean=[]
            for r in rows:
                b=r["box"]; t=r["text"]
                if len(b)!=4 or any(type(v)!=int for v in b) or not (0<=b[0]<b[2]<=image.width and 0<=b[1]<b[3]<=image.height) or not isinstance(t,str) or not t.strip():
                    raise ValueError("Invalid OCR box/text")
                s=float(r["confidence"] if name=="tesseract" else r["score"])
                if not math.isfinite(s) or not 0<=s<=(100 if name=="tesseract" else 1):
                    raise ValueError("Invalid OCR score")
                clean.append({"text":t,"box":b,"raw_score":s,"granularity":"word" if name=="tesseract" else "line"})
            results[name]=clean
        except Exception as exc:
            errors[name]={"type":type(exc).__name__,"message":str(exc)[:300]}
    a=results.get("tesseract",[]); b=results.get("rapidocr",[])
    # Only mutually unique spatial matches: never force word-to-line agreement.
    edges=[(i,j) for i,x in enumerate(a) for j,y in enumerate(b) if _iou(x["box"],y["box"])>=.5]
    pairs=[(i,j) for i,j in edges if sum(x==i for x,_ in edges)==1 and sum(y==j for _,y in edges)==1]
    matched_a={i for i,_ in pairs}; matched_b={j for _,j in pairs}
    comparisons=[]
    for i,j in pairs:
        equal=a[i]["text"]==b[j]["text"]
        comparisons.append({"tesseract_index":i,"rapidocr_index":j,"status":"exact_agreement" if equal else "conflict",
                            "text":a[i]["text"] if equal else None,"requires_review":True})
    return {"schema":"ocrota.hybrid-ocr.v1","status":"complete" if len(results)==2 else ("partial" if results else "failed"),
            "engines":results,"errors":errors,"comparisons":comparisons,
            "unmatched":{"tesseract":[i for i in range(len(a)) if i not in matched_a],
                         "rapidocr":[j for j in range(len(b)) if j not in matched_b]},"requires_review":True}
