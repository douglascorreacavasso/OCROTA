"""Two actual registered Middlebury views; compare support and reference depth."""
import argparse
import json
from pathlib import Path
import numpy as np
from skimage import data
from stereo_quality import consistent_disparity
from visao3d import metric_depth, save_report
from multivista import run

def benchmark(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    left,right,gt=data.stereo_motorcycle()
    fx,cx,cy,offset,baseline=994.978,311.193,254.877,31.086,.193001
    a=consistent_disparity(left,right)
    b=consistent_disparity(right[:,::-1].copy(),left[:,::-1].copy())[:,::-1].copy()
    za=metric_depth(a,fx,baseline,offset)
    zb=metric_depth(b,fx,baseline,offset)
    save_report(left,a,out/"left",za,3.)
    save_report(right,b,out/"right",zb,3.)
    p=np.eye(4);p[0,3]=baseline
    # Middlebury convention: d + doffs, with right principal point = left + doffs.
    manifest=dict(units="m",static_scene_declared=True,views=[
        dict(id="left",source="left",intrinsics=[fx,fx,cx,cy],world_from_camera=np.eye(4).tolist()),
        dict(id="right",source="right",intrinsics=[fx,fx,cx+offset,cy],world_from_camera=p.tolist())])
    (out/"views.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    report=run(out/"views.json",out/"fusion",voxel_m=.05,step=3)
    truth=metric_depth(gt,fx,baseline,offset)
    valid=np.isfinite(za)&np.isfinite(truth)
    mae=float(np.abs(za[valid]-truth[valid]).mean())
    result=dict(scene="Middlebury Motorcycle",left_depth_mae_m=mae,
        left_depth_coverage=float(valid.sum()/np.isfinite(truth).sum()),
        observed_voxels=report["observed_voxels"],multiple_view_voxels=report["multiple_view_voxels"],
        fused_surface_accuracy="not_measured",voxel_m=.05)
    assert result["observed_voxels"]>100 and result["multiple_view_voxels"]>100
    assert result["left_depth_coverage"]>.5 and mae<.2
    (out/"metricas.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True)
    benchmark(p.parse_args().out)
