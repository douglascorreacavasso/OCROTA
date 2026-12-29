"""Conservative optical appearance candidates from registered controlled image pairs."""
import math
import cv2
import numpy as np

def _check(a,b):
    a,b=np.asarray(a),np.asarray(b)
    if a.dtype!=np.uint8 or b.dtype!=np.uint8 or a.shape!=b.shape or a.ndim!=3 or a.shape[2]!=3 or min(a.shape[:2])<16 or a.shape[0]*a.shape[1]>1920*1080:
        raise ValueError("Matching aligned RGB uint8 images within 1080p required")
    return a,b

def inspect(reference, observed, *, protocol, min_delta=20, min_area=16):
    """Protocol is supplied by caller, not verified. No inference of material identity."""
    a,b=_check(reference,observed)
    if protocol not in ("fixed_view_lighting_change","fixed_view_polarization_change","known_background_change"):
        raise ValueError("Explicit controlled capture protocol required")
    if type(min_delta) is not int or not 5<=min_delta<=100 or type(min_area) is not int or min_area<1:
        raise ValueError("Invalid optical thresholds")
    x=a.astype(np.float32);y=b.astype(np.float32)
    la=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).astype(np.float32)
    lb=cv2.cvtColor(b,cv2.COLOR_RGB2GRAY).astype(np.float32)
    valid=(a.max(2)<250)&(b.max(2)<250)&(a.min(2)>8)&(b.min(2)>8)
    # RGB direction is a simple chromaticity proxy, not illumination invariance.
    chroma=np.linalg.norm(x/np.maximum(x.sum(2,keepdims=True),1)-y/np.maximum(y.sum(2,keepdims=True),1),axis=2)
    if protocol=="fixed_view_lighting_change":
        mask=valid&(la-lb>=min_delta)&(chroma<.035)
        label="shadow_like_attenuation_candidate"
    elif protocol=="fixed_view_polarization_change":
        mask=valid&(la-lb>=min_delta)
        label="polarization_sensitive_reflection_candidate"
    else:
        mask=valid&(np.max(np.abs(x-y),axis=2)>=min_delta)
        label="background_sensitive_appearance_candidate"
    n,_,stats,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8),connectivity=8)
    regions=[{"box_xyxy":[int(u),int(v),int(u+w),int(v+h)],"pixels":int(area),"kind":label}
             for u,v,w,h,area in stats[1:] if area>=min_area]
    regions.sort(key=lambda r:(-r["pixels"],r["box_xyxy"]))
    return {"schema":"ocrota.optical-evidence.v1","protocol_declared":protocol,"valid_fraction":float(valid.mean()),
            "candidate_fraction":float(mask.mean()),"regions":regions[:256],"regions_truncated":len(regions)>256,
            "capture_protocol_verified":False,"alignment_verified":False,"shadow_verified":False,
            "reflection_verified":False,"transparency_verified":False,"requires_review":True}
