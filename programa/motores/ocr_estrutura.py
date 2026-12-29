"""Geometric OCR structure candidates: rows, columns and literal code/formula hints."""
import math
import re
from statistics import median

def analyze(words, size_px, *, column_tolerance_px=12, max_words=2000):
    w,h=size_px
    if any(type(v) is not int or v<1 for v in (w,h,column_tolerance_px,max_words)) or max_words>10000:
        raise ValueError("Invalid geometry limits")
    clean=[]
    for i,r in enumerate(words):
        if i>=max_words: raise ValueError("Word budget exceeded")
        b=r["box"]; t=r["text"]
        if len(b)!=4 or any(type(v) is not int for v in b) or not (0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h) or not isinstance(t,str) or not t.strip():
            raise ValueError("Invalid word")
        score=r.get("confidence")
        if score is not None and (isinstance(score,bool) or not isinstance(score,(int,float)) or not math.isfinite(score) or not 0<=score<=100):
            raise ValueError("Invalid confidence")
        clean.append({"index":i,"box":list(b),"text":t,"raw_confidence":score})
    rows=[]
    for r in sorted(clean,key=lambda q:((q["box"][1]+q["box"][3])/2,q["box"][0])):
        b=r["box"]; center=(b[1]+b[3])/2; height=b[3]-b[1]
        candidates=[]
        for row in rows:
            c=median((q["box"][1]+q["box"][3])/2 for q in row)
            rh=median(q["box"][3]-q["box"][1] for q in row)
            if abs(center-c)<=.45*min(height,rh): candidates.append((abs(center-c),row))
        if len(candidates)==1: candidates[0][1].append(r)
        else: rows.append([r])
    rows.sort(key=lambda row:median((q["box"][1]+q["box"][3])/2 for q in row))
    # Split words into cell candidates only at gaps wider than a typical character group.
    cells=[]
    for row in rows:
        row.sort(key=lambda q:q["box"][0]); groups=[]
        gap=max(column_tolerance_px,1.2*median(q["box"][3]-q["box"][1] for q in row))
        for q in row:
            if groups and q["box"][0]-max(v["box"][2] for v in groups[-1])<=gap: groups[-1].append(q)
            else: groups.append([q])
        cells.append(groups)
    anchors=[]
    for i,groups in enumerate(cells):
        for group in groups:
            x=min(q["box"][0] for q in group)
            matches=[a for a in anchors if abs(x-median(a["xs"]))<=column_tolerance_px and i not in a["rows"]]
            if len(matches)==1: a=matches[0]
            else: a={"xs":[],"rows":[]};anchors.append(a)
            a["xs"].append(x);a["rows"].append(i)
    anchors.sort(key=lambda a:median(a["xs"]))
    result=[]
    for groups in cells:
        entries=[]; line=[]
        for g in groups:
            x=min(q["box"][0] for q in g)
            matches=[i for i,a in enumerate(anchors) if abs(x-median(a["xs"]))<=column_tolerance_px]
            literal=" ".join(q["text"] for q in g);line.append(literal)
            entries.append({"column_candidate":matches[0] if len(matches)==1 else None,"text":literal,"words":g})
        text=" ".join(line)
        code=bool(re.search(r"\b(def|class|return|SELECT|FROM|function|const|import)\b|[{};]",text))
        formula=bool(re.search(r"[=±×÷∑√]|\d\s*[+*/^]\s*\d",text))
        result.append({"cells":entries,"text_candidate":text,"code_hint":code,"formula_hint":formula})
    repeated=sum(len(a["rows"])>=2 for a in anchors)
    return {"schema":"ocrota.ocr-structure.v1","rows":result,
            "columns":[{"x_px":float(median(a["xs"])),"row_support":len(a["rows"])} for a in anchors],
            "table_candidate":len(rows)>=2 and repeated>=2,
            "layout_verified":False,"code_executable":False,"formula_verified":False,"requires_review":True}
