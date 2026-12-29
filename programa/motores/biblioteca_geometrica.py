"""Reviewed silhouette reference library using OpenCV Hu moments and SQLite."""
import hashlib
import json
import sqlite3
from pathlib import Path
import cv2
import numpy as np

DESCRIPTOR="hu-log-silhouette-v1"

def describe(mask):
    a=np.asarray(mask)
    if a.dtype!=bool or a.ndim!=2 or min(a.shape)<8 or a.size>1_000_000 or a.sum()<64:
        raise ValueError("Bounded binary silhouette required")
    if a[0].any() or a[-1].any() or a[:,0].any() or a[:,-1].any():
        raise ValueError("Clipped silhouette not eligible for reference")
    hu=cv2.HuMoments(cv2.moments(a.astype(np.uint8),binaryImage=True)).ravel()
    # Ignore tiny numerical residuals from symmetric shapes.
    v=np.zeros(7,float);keep=np.abs(hu)>1e-14
    v[keep]=-np.sign(hu[keep])*np.log10(np.abs(hu[keep]))
    return v

class ShapeLibrary:
    def __init__(self,path,*,max_items=5000):
        if type(max_items) is not int or not 1<=max_items<=20000:raise ValueError("Invalid reference budget")
        self.limit=max_items;self.db=sqlite3.connect(Path(path))
        self.db.execute("CREATE TABLE IF NOT EXISTS shapes (digest TEXT PRIMARY KEY,label TEXT NOT NULL, descriptor TEXT NOT NULL, vector TEXT NOT NULL)")
        self.db.commit()
    def add(self,mask,label,*,reviewed):
        if reviewed is not True or not isinstance(label,str) or not 1<=len(label.strip())<=120:
            raise ValueError("Explicit reviewed label required")
        a=np.asarray(mask);v=describe(a)
        digest=hashlib.sha256(str(a.shape).encode()+b"\0"+np.packbits(a).tobytes()).hexdigest()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            old=self.db.execute("SELECT label FROM shapes WHERE digest=?",(digest,)).fetchone()
            if old is not None:
                if old[0]!=label:raise ValueError("Conflicting reference label")
                return digest
            if self.db.execute("SELECT COUNT(*) FROM shapes").fetchone()[0]>=self.limit:raise ValueError("Reference budget exceeded")
            self.db.execute("INSERT INTO shapes VALUES (?,?,?,?)",(digest,label,DESCRIPTOR,json.dumps(v.tolist(),allow_nan=False)))
        return digest
    def query(self,mask,*,k=5):
        if type(k) is not int or not 1<=k<=100:raise ValueError("Invalid query limit")
        v=describe(mask)
        rows=self.db.execute("SELECT digest,label,descriptor,vector FROM shapes LIMIT ?",(self.limit+1,)).fetchall()
        if len(rows)>self.limit:raise ValueError("Reference budget exceeded")
        result=[]
        for digest,label,kind,vec in rows:
            u=np.asarray(json.loads(vec),float)
            if kind!=DESCRIPTOR or u.shape!=(7,) or not np.isfinite(u).all():raise ValueError("Invalid stored descriptor")
            # First six Hu moments are reflection invariant; seventh carries chirality.
            distance=float(np.linalg.norm((v-u)/np.array([1,2,4,4,8,6,8])))
            result.append({"digest":digest,"label":label,"descriptor_distance":distance})
        result.sort(key=lambda r:(r["descriptor_distance"],r["digest"]))
        return {"schema":"ocrota.shape-library.v1","matches":result[:k],"descriptor":DESCRIPTOR,
                "physical_identity_verified":False,"hidden_geometry_verified":False,"neural_training_performed":False}
    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
