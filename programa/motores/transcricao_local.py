"""Optional local speech recognition and reviewable audiovisual document."""
import hashlib
import html
import math
from pathlib import Path
import numpy as np
from documento_evidencias import render_html

class LocalTranscriber:
    """Explicit local CTranslate2 model, no automatic model downloads."""
    def __init__(self, model_dir, *, device="cpu", compute_type="int8"):
        p=Path(model_dir)
        if not p.is_dir() or not (p/"model.bin").is_file() or not (p/"tokenizer.json").is_file():
            raise ValueError("Local model.bin and tokenizer.json required")
        if device not in ("cpu","cuda"):raise ValueError("Unsupported device")
        from faster_whisper import WhisperModel
        self.model=WhisperModel(str(p.resolve()),device=device,compute_type=compute_type,local_files_only=True)
    def transcribe(self, audio, language):
        segments,_=self.model.transcribe(audio,language=language,task="transcribe",beam_size=3,
                                         condition_on_previous_text=False,vad_filter=True)
        for s in segments:
            yield {"start_s":s.start,"end_s":s.end,"text":s.text}

def transcribe(audio, backend, *, language="pt", max_seconds=600, max_segments=2000):
    """16 kHz mono float32 PCM, duration bounded before inference. Caller supplies audio."""
    if language not in ("pt","en","es",None) or type(max_seconds) is not int or not 1<=max_seconds<=1800 or type(max_segments) is not int or not 1<=max_segments<=10000:
        raise ValueError("Invalid transcription configuration")
    a=np.asarray(audio)
    if a.dtype!=np.float32 or a.ndim!=1 or not 0<len(a)<=16000*max_seconds or not np.isfinite(a).all() or np.max(np.abs(a))>1:
        raise ValueError("Bounded mono float32 16 kHz PCM required")
    duration=len(a)/16000
    digest=hashlib.sha256(np.ascontiguousarray(a,dtype="<f4").tobytes()).hexdigest()
    rows=[];last=-1.;truncated=False
    for s in backend.transcribe(a.copy(),language):
        if len(rows)>=max_segments:truncated=True;break
        start,end=s["start_s"],s["end_s"];text=s["text"]
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in (start,end)) or not 0<=start<end<=duration+.05 or start<last:
            raise ValueError("Invalid segment timing")
        if not isinstance(text,str) or not text.strip() or len(text)>10000:raise ValueError("Invalid transcription text")
        if start>=duration:raise ValueError("Segment outside audio")
        rows.append({"start_s":float(start),"end_s":min(float(end),duration),"text":text,"requires_review":True})
        last=start
    return {"schema":"perception.transcript.v1","segments":rows,"duration_s":duration,
            "pcm_sha256":digest,"sample_rate_hz":16000,"language_requested":language,
            "truncated":truncated,"accuracy_verified":False,"requires_review":True}

def combine(document,transcript):
    if document.get("schema")!="ocrota.review-document.v1" or transcript.get("schema")!="perception.transcript.v1":
        raise ValueError("Expected document and transcript reports")
    return {"schema":"ocrota.av-document.v1","visual_document":document,"transcript":transcript,
            "clock_alignment_verified":False,"requires_review":True}

def render_av_html(report):
    if report.get("schema")!="ocrota.av-document.v1":raise ValueError("Expected AV document")
    base=render_html(report["visual_document"])
    extra=["<section><h2>Transcrição de áudio — revisão necessária</h2><p>Sem sincronização verificada com as páginas.</p>"]
    for s in report["transcript"]["segments"]:
        extra.append("<p>"+html.escape(str(s["start_s"]))+"–"+html.escape(str(s["end_s"]))+" s: "+html.escape(s["text"])+"</p>")
    extra.append("</section>")
    return base.removesuffix("</body></html>")+"".join(extra)+"</body></html>"
