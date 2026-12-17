"""Opt-in rectification of a user-specified text plane; retain source geometry."""
import math
import cv2
import numpy as np
from PIL import Image
from ocr_camadas import recognize

def rectify(image, corners, *, max_pixels=8_000_000):
    if not isinstance(image,Image.Image) or image.width*image.height>8_000_000:
        raise ValueError("PIL source within 8 MP required")
    if type(max_pixels) is not int or not 64<=max_pixels<=8_000_000:
        raise ValueError("Invalid output budget")
    p=np.asarray(corners,dtype=np.float64)
    w,h=image.size
    if p.shape!=(4,2) or not np.isfinite(p).all() or np.any(p<0) or np.any(p>[w-1,h-1]):
        raise ValueError("Four source corners within the image required")
    # Caller supplies clockwise TL, TR, BR, BL in intended reading orientation.
    d=np.roll(p,-1,axis=0)-p
    cross=d[:,0]*np.roll(d[:,1],-1)-d[:,1]*np.roll(d[:,0],-1)
    if np.any(cross<=1) or not cv2.isContourConvex(p.astype(np.float32)):
        raise ValueError("Clockwise convex nondegenerate quadrilateral required")
    lengths=np.linalg.norm(d,axis=1)
    if min(lengths)<8 or float(cv2.contourArea(p.astype(np.float32)))<64:
        raise ValueError("Text plane too small")
    ow=int(math.ceil(max(lengths[0],lengths[2])))+1
    oh=int(math.ceil(max(lengths[1],lengths[3])))+1
    if ow*oh>max_pixels:
        raise ValueError("Rectified image exceeds output budget")
    dst=np.array([[0,0],[ow-1,0],[ow-1,oh-1],[0,oh-1]],np.float32)
    matrix=cv2.getPerspectiveTransform(p.astype(np.float32),dst)
    if not np.isfinite(matrix).all() or np.linalg.cond(matrix)>1e10:
        raise ValueError("Unstable perspective transform")
    inverse=np.linalg.inv(matrix)
    out=cv2.warpPerspective(np.asarray(image.convert("RGB")),matrix,(ow,oh),flags=cv2.INTER_LINEAR)
    return Image.fromarray(out),inverse

def run(image,corners,*,lang="por+eng",psm=11,recognizer=None):
    plane,inv=rectify(image,corners)
    words=(recognizer or recognize)(plane,lang=lang,psm=psm)
    output=[]
    w,h=plane.size
    for word in words:
        x,y,u,v=word["box"]
        score=float(word["confidence"])
        if not (0<=x<u<=w and 0<=y<v<=h) or not math.isfinite(score) or not 0<=score<=100:
            raise ValueError("Invalid rectified OCR observation")
        # OCR boxes are half-open; project the boundary of the final included pixel.
        q=np.array([[[x,y],[u-1,y],[u-1,v-1],[x,v-1]]],np.float64)
        mapped=cv2.perspectiveTransform(q,inv)[0]
        if not np.isfinite(mapped).all() or np.any(mapped< -1e-5) or np.any(mapped>np.array(image.size)-1+1e-5):
            raise ValueError("Invalid inverse projection")
        output.append({"text":word["text"],"raw_confidence":score,"rectified_box":list(word["box"]),
                       "source_polygon_px":mapped.tolist(),"requires_review":True})
    return {"schema":"ocrota.ocr-perspective.v1","source_size_px":list(image.size),
            "rectified_size_px":list(plane.size),"source_corners_px":np.asarray(corners).tolist(),
            "inverse_homography":inv.tolist(),"words":output,"orientation_verified":False,"requires_review":True}
