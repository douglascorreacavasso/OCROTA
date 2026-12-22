"""OCROTA candidate segmentation from synthetic training. No metric depth."""
from pathlib import Path
import json
import cv2
import numpy as np

SCHEMA = "ocrota-contour-mlp/1"
SHAPES = {"w1": (9, 16), "b1": (16,), "w2": (16,), "b2": (1,)}

def features(rgb):
    raw=rgb.astype(np.float32)/255
    smooth=cv2.GaussianBlur(raw,(0,0),2)
    bg=np.median(np.concatenate((raw[0],raw[-1],raw[:,0],raw[:,-1])),axis=0)
    h,w=raw.shape[:2]
    y,x=np.mgrid[-1:1:complex(0,h),-1:1:complex(0,w)].astype(np.float32)
    return np.concatenate((raw,smooth-bg,abs(x)[...,None],abs(y)[...,None],(x*x+y*y)[...,None]),axis=2)

def read_weights(path):
    file=Path(path)
    if not 0<file.stat().st_size<32768: raise ValueError("Tamanho de pesos inválido")
    doc=json.loads(file.read_text(encoding="utf8"))
    if not isinstance(doc,dict) or doc.get("schema")!=SCHEMA: raise ValueError("Esquema de pesos inválido")
    p={k:np.asarray(doc[k],dtype=np.float32) for k in SHAPES}
    if any(p[k].shape!=SHAPES[k] or not np.isfinite(p[k]).all() or np.max(abs(p[k]))>100 for k in p):
        raise ValueError("Pesos inválidos")
    return p

def probability(rgb, weights):
    h,w=rgb.shape[:2]; scale=min(1,384/max(h,w))
    small=cv2.resize(rgb,(round(w*scale),round(h*scale)),interpolation=cv2.INTER_AREA) if scale<1 else rgb
    if min(small.shape[:2])<12: raise ValueError("Imagem excessivamente alongada")
    p=read_weights(weights)
    z=np.tanh(features(small)@p["w1"]+p["b1"])@p["w2"]+p["b2"][0]
    result=1/(1+np.exp(-np.clip(z,-45,45)))
    return cv2.resize(result,(w,h),interpolation=cv2.INTER_LINEAR) if scale<1 else result

def candidate(rgb, weights):
    prob=probability(rgb,weights)
    mask=(prob>=.5).astype(np.uint8)
    n,lab,stats,_=cv2.connectedComponentsWithStats(mask,8)
    if n<2: raise ValueError("Rede não encontrou região")
    keep=1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]))
    mask=lab==keep
    area=float(mask.mean())
    border=np.concatenate((mask[0],mask[-1],mask[:,0],mask[:,-1]))
    confidence=float(np.mean(prob[mask]))
    if not .035<=area<=.82 or border.mean()>.04 or confidence<.60:
        raise ValueError("Candidato fora dos limites de área, borda ou confiança")
    return mask, confidence
