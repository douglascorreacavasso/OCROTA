"""Reviewed local multimodal reference library using existing Hu and OpenCV features."""
import hashlib
import json
import sqlite3
from pathlib import Path
import cv2
import numpy as np
from biblioteca_geometrica import describe as shape_descriptor

VERSION="hu-lab-lbp-like-gradient-v1"

def describe(rgb,mask):
    a=np.asarray(rgb);m=np.asarray(mask)
    if a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=3 or a.shape[:2]!=m.shape:
        raise ValueError("Matching RGB image and boolean silhouette required")
    shape=shape_descriptor(m)
    interior=cv2.erode(m.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
    if interior.sum()<64:raise ValueError("Insufficient visible interior")
    lab=cv2.cvtColor(a,cv2.COLOR_RGB2LAB)
    color=[]
    for channel in range(3):
        h=np.bincount(lab[:,:,channel][interior]//16,minlength=16).astype(float)
        color.extend(h/h.sum())
    gray=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).astype(np.float32)
    x=cv2.Sobel(gray,cv2.CV_32F,1,0);y=cv2.Sobel(gray,cv2.CV_32F,0,1)
    angle=np.mod(np.arctan2(y,x),np.pi);mag=np.hypot(x,y)
    hist=np.histogram(angle[interior],bins=8,range=(0,np.pi),weights=mag[interior])[0]
    hist=hist/max(float(hist.sum()),1e-8)
    bands=[float(np.std((cv2.GaussianBlur(gray,(0,0),s)-cv2.GaussianBlur(gray,(0,0),s*2))[interior]))/255 for s in (.7,1.5,3.)]
    return {"shape":(shape/np.array([1,2,4,4,8,6,8])).tolist(),
            "appearance":color,"texture":np.r_[hist,bands].tolist()}

class SurfaceMemory:
    def __init__(self,path,*,max_items=5000):
        if type(max_items) is not int or not 1<=max_items<=20000:raise ValueError("Invalid reference budget")
        self.limit=max_items;self.db=sqlite3.connect(Path(path))
        self.db.execute("CREATE TABLE IF NOT EXISTS surface_refs (digest TEXT PRIMARY KEY,label TEXT NOT NULL,version TEXT NOT NULL,features TEXT NOT NULL)")
        self.db.commit()

    def add(self,rgb,mask,label,*,reviewed):
        if reviewed is not True or not isinstance(label,str) or not 1<=len(label.strip())<=120:
            raise ValueError("Reviewed reference label required")
        v=describe(rgb,mask);a=np.asarray(rgb);m=np.asarray(mask)
        # Include only observed foreground in fingerprint.
        digest=hashlib.sha256(str(a.shape).encode()+b"\0"+np.packbits(m).tobytes()+np.ascontiguousarray(a[m]).tobytes()).hexdigest()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old=self.db.execute("SELECT label FROM surface_refs WHERE digest=?",(digest,)).fetchone()
            if old:
                if old[0]!=label:raise ValueError("Conflicting reference label")
                return digest
            if self.db.execute("SELECT COUNT(*) FROM surface_refs").fetchone()[0]>=self.limit:raise ValueError("Reference budget exceeded")
            self.db.execute("INSERT INTO surface_refs VALUES (?,?,?,?)",(digest,label,VERSION,json.dumps(v,allow_nan=False)))
        return digest

    def query(self,rgb,mask,*,k=5):
        if type(k) is not int or not 1<=k<=100:raise ValueError("Invalid result budget")
        q=describe(rgb,mask)
        rows=self.db.execute("SELECT digest,label,version,features FROM surface_refs LIMIT ?",(self.limit+1,)).fetchall()
        if len(rows)>self.limit:raise ValueError("Reference budget exceeded")
        hits=[]
        for digest,label,version,raw in rows:
            if version!=VERSION:raise ValueError("Incompatible reference features")
            r=json.loads(raw);dist={}
            for field in ("shape","appearance","texture"):
                a,b=np.asarray(q[field],float),np.asarray(r[field],float)
                if a.shape!=b.shape or not np.isfinite(b).all():raise ValueError("Invalid stored features")
                dist[field]=float(np.sqrt(np.mean((a-b)**2)))
            hits.append({"digest":digest,"label":label,"distances":dist,"distance":float(np.mean(list(dist.values())))})
        hits.sort(key=lambda h:(h["distance"],h["digest"]))
        return {"schema":"ocrota.surface-memory.v1","matches":hits[:k],"material_identity_verified":False,
                "intrinsic_optics_verified":False,"neural_training_performed":False}
    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
