"""Fuse literal OCR observations from aligned frames without inventing text."""
import math
from ocr_multipasse import _iou

def fuse(frames, size_px, *, min_iou=.6, max_gap_s=2., min_support=2, max_frames=120, max_words=1000):
    w,h=size_px
    if any(type(v) is not int or v<1 for v in (w,h,max_frames,max_words,min_support)) or max_frames>500 or max_words>2000 or min_support<2:
        raise ValueError("Invalid limits")
    if not math.isfinite(min_iou) or not .5<=min_iou<=1 or not math.isfinite(max_gap_s) or max_gap_s<=0:
        raise ValueError("Invalid matching thresholds")
    groups=[]; active=[]; last=None; count=0
    for frame in frames:
        if count>=max_frames: raise ValueError("Frame budget exceeded")
        t=frame["timestamp_s"]
        if isinstance(t,bool) or not isinstance(t,(int,float)) or not math.isfinite(t) or (last is not None and t<=last):
            raise ValueError("Increasing finite timestamps required")
        if frame.get("size_px")!=list(size_px) and frame.get("size_px")!=tuple(size_px): raise ValueError("Aligned viewport required")
        rows=[]
        for i,r in enumerate(frame["words"]):
            if i>=max_words: raise ValueError("Word budget exceeded")
            b=r["box"];text=r["text"];score=r.get("confidence")
            if len(b)!=4 or any(type(v) is not int for v in b) or not (0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h) or not isinstance(text,str) or not text.strip():
                raise ValueError("Invalid word")
            if score is not None and (isinstance(score,bool) or not isinstance(score,(int,float)) or not math.isfinite(score) or not 0<=score<=100):
                raise ValueError("Invalid score")
            rows.append({"frame_index":count,"timestamp_s":float(t),"box":list(b),"text":text,"raw_confidence":score})
        active=[g for g in active if t-g["observations"][-1]["timestamp_s"]<=max_gap_s]
        links=[[j for j,g in enumerate(active) if _iou(g["observations"][-1]["box"],r["box"])>=min_iou] for r in rows]
        new=[]; conflicted=set()
        for i,r in enumerate(rows):
            ids=links[i]
            if len(ids)==1 and sum(ids[0] in v for v in links)==1:
                active[ids[0]]["observations"].append(r)
            else:
                conflicted.update(ids)
                g={"observations":[r],"association_ambiguous":bool(ids)}
                groups.append(g);new.append(g)
        for j in conflicted: active[j]["association_ambiguous"]=True
        active=[g for j,g in enumerate(active) if j not in conflicted]+new
        count+=1;last=t
    regions=[]
    for g in groups:
        obs=g["observations"];variants={}
        for r in obs: variants[r["text"]]=variants.get(r["text"],0)+1
        text=next(iter(variants)) if len(variants)==1 else None
        status="ambiguous_association" if g["association_ambiguous"] else ("text_conflict" if text is None else ("repeated_literal_candidate" if len(obs)>=min_support else "single_observation"))
        regions.append({"box":obs[0]["box"],"text":text if status=="repeated_literal_candidate" else None,"status":status,
                        "variants":[{"text":s,"frame_support":n} for s,n in variants.items()],"observations":obs,"requires_review":True})
    return {"schema":"ocrota.ocr-temporal.v1","frame_count":count,"regions":regions,"alignment_verified":False,"accuracy_verified":False,"requires_review":True}
