"""Reviewable document reconstruction from OCR observations, not original layout recovery."""
import hashlib
import html
import json
import re
from ocr_estrutura import analyze

def reconstruct(pages, *, max_pages=30, max_words=2000):
    if type(max_pages) is not int or not 1<=max_pages<=100 or type(max_words) is not int or not 1<=max_words<=2000:
        raise ValueError("Invalid document limits")
    output=[]; previous=0
    for p in pages:
        if len(output)>=max_pages: raise ValueError("Page budget exceeded")
        number=p["page"]
        if type(number) is not int or number<=previous: raise ValueError("Increasing page numbers required")
        digest=p["source_sha256"]
        if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest): raise ValueError("Source SHA256 required")
        size=p["size_px"]
        words=p["words"]
        if not isinstance(words,list) or len(words)>max_words: raise ValueError("Word budget exceeded")
        layout=analyze(words,size,max_words=max_words)
        rows=[]
        for row in layout["rows"]:
            cells=[]
            for cell in row["cells"]:
                ws=cell["words"]
                box=[min(v["box"][0] for v in ws),min(v["box"][1] for v in ws),
                     max(v["box"][2] for v in ws),max(v["box"][3] for v in ws)]
                cells.append({"text_candidate":cell["text"],"box":box,
                              "column_candidate":cell["column_candidate"],"word_evidence":ws})
            rows.append({"cells":cells,"text_candidate":row["text_candidate"],
                         "code_hint":row["code_hint"],"formula_hint":row["formula_hint"]})
        # Hash the submitted OCR observations, not the underlying source image.
        evidence=hashlib.sha256(json.dumps({"page":number,"size_px":size,"words":words,"source_sha256":digest},
            sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()).hexdigest()
        output.append({"page":number,"size_px":list(size),"source_sha256":digest,
                       "ocr_evidence_sha256":evidence,"rows":rows,"columns":layout["columns"],
                       "table_candidate":layout["table_candidate"],"requires_review":True})
        previous=number
    return {"schema":"ocrota.review-document.v1","pages":output,"page_count":len(output),
            "source_bytes_verified":False,"layout_verified":False,"requires_review":True}

def render_html(report):
    if report.get("schema")!="ocrota.review-document.v1": raise ValueError("Expected reconstructed document")
    out=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Documento OCR - revisão</title>',
         '<body><h1>Documento OCR — revisão necessária</h1><p>Layout aproximado; texto não verificado.</p>']
    for page in report["pages"]:
        out.append("<section><h2>Página "+html.escape(str(page["page"]))+"</h2><p>SHA-256 informado: "+html.escape(page["source_sha256"])+"</p>")
        if not page["rows"]: out.append("<p>Nenhum texto reconhecido.</p>")
        for row in page["rows"]:
            out.append('<div style="white-space:pre-wrap;margin:0.35em 0">')
            out.append(" | ".join(html.escape(cell["text_candidate"]) for cell in row["cells"]))
            out.append("</div>")
        out.append("</section>")
    out.append("</body></html>")
    return "".join(out)
