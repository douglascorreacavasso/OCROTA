"""Bounded, explicit local U²-NetP comparison; never replaces OCROTA mask."""
import hashlib
from pathlib import Path
import cv2
import numpy as np

WEIGHTS_SHA256="309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"
URL="https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"

class U2NetP:
    def __init__(self, local_model):
        import onnxruntime as ort
        p=Path(local_model)
        if not 0<p.stat().st_size<6_000_000 or hashlib.sha256(p.read_bytes()).hexdigest()!=WEIGHTS_SHA256:
            raise ValueError("Modelo local não corresponde aos pesos auditados")
        opts=ort.SessionOptions(); opts.intra_op_num_threads=2; opts.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(p),sess_options=opts,providers=["CPUExecutionProvider"])

    def probability(self,rgb):
        if rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[-1]!=3 or min(rgb.shape[:2])<24:
            raise ValueError("Forneça recorte RGB uint8")
        inp=cv2.resize(rgb,(320,320),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        inp=(inp/max(1,float(inp.max()))-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32)
        pred=self.session.run([self.session.get_outputs()[0].name],{self.session.get_inputs()[0].name:inp.transpose(2,0,1)[None]})[0][0,0]
        if not np.isfinite(pred).all() or np.ptp(pred)<1e-6: raise ValueError("Mapa saliente indeterminado")
        return cv2.resize((pred-pred.min())/np.ptp(pred),(rgb.shape[1],rgb.shape[0]),interpolation=cv2.INTER_LINEAR)

    def compare(self,rgb):
        from contour_observation import observe_shape
        from contour_v13 import track
        base=observe_shape(rgb)
        pb=self.probability(rgb)
        proposal=pb>=.5
        if not .025<=proposal.mean()<=.90: raise ValueError("Área do candidato fora dos limites")
        return base,track(rgb,base["mask"],4),proposal,track(rgb,proposal,4)
