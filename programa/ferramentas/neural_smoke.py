"""Real monocular checkpoint smoke test; public bundled photograph."""
import json
import numpy as np
import torch
from skimage import data
from visao3d import monocular, layers, save_report
from pathlib import Path

def main():
    torch.set_num_threads(2)
    rgb=data.astronaut()
    z=monocular(rgb,offline=False)
    assert z.shape==rgb.shape[:2] and np.isfinite(z).all() and np.ptp(z)>1e-6
    score,mask=layers(z)
    assert np.isfinite(score).all() and np.min(score)>=0 and np.max(score)<=1
    assert (mask==255).any() and (mask==0).any()
    out=Path("neural-smoke-output")
    save_report(rgb,z,out)
    report=json.loads((out/"resultado.json").read_text())
    assert report["distance_kind"]=="relative_nearness_0_far_1_near"
    assert report["foreground_median_m"] is None and not (out/"distancia_m.npy").exists()
    result=dict(fixture="skimage.data.astronaut",device="cpu",model="Depth Anything V2 Small",
                relative_range=[float(z.min()),float(z.max())],foreground_fraction=float((mask==255).mean()),
                metric_accuracy="not_evaluated")
    print(json.dumps(result,indent=2,allow_nan=False))
    (out/"neural-smoke.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")

if __name__=="__main__":main()
