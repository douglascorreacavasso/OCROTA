"""Fuse registered calibrated stereo outputs; never infer hidden surfaces or poses."""
import argparse
import json
from pathlib import Path
import tempfile
import shutil
import numpy as np
from PIL import Image
from fusao_multivista import Camera, SceneFusion


def run(manifest,out,voxel_m=.025,step=2,max_voxels=250000):
    manifest=Path(manifest).resolve();out=Path(out).resolve()
    spec=json.loads(manifest.read_text(encoding="utf-8"))
    if spec.get("units")!="m" or spec.get("static_scene_declared") is not True:
        raise ValueError("Explicit static scene and metric coordinate system required")
    views=spec["views"]
    if not isinstance(views,list) or not 2<=len(views)<=100:
        raise ValueError("2–100 registered views required")
    if out.exists():raise FileExistsError(out)
    fusion=SceneFusion(voxel_m,max_voxels,100)
    rows=[];sources=set()
    for view in views:
        src=(manifest.parent/view["source"]).resolve()
        if src in sources:raise ValueError("Repeated source directory")
        sources.add(src)
        meta=json.loads((src/"resultado.json").read_text(encoding="utf-8"))
        if meta.get("distance_kind")!="calibrated_stereo_m":
            raise ValueError("Only calibrated metric stereo reports")
        with Image.open(src/"antes.png") as im:rgb=np.asarray(im.convert("RGB"))
        with Image.open(src/"mascara.png") as im:mask=np.asarray(im.convert("L"))
        depth=np.load(src/"distancia_m.npy",allow_pickle=False)
        if mask.shape!=depth.shape or not np.isin(mask,[0,127,255]).all():
            raise ValueError("Invalid mask")
        if not np.any(np.isfinite(depth)&(depth>0)&(mask!=127)):
            raise ValueError("View has no metric support")
        stats=fusion.add(rgb,depth,Camera(*view["intrinsics"]),view["world_from_camera"],
                         view["id"],stride=step,static_mask=(mask!=127))
        if stats["sampled_valid"]==0:raise ValueError("No sampled valid points; reduce step")
        rows.append(dict(id=view["id"],source=str(src),stats=stats))
    out.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix=".multiview-",dir=out.parent))
    try:
        total=fusion.export_ply(staging/"observados.ply")
        shared=fusion.export_ply(staging/"multivista.ply",2)
        report=dict(units="m",pose_basis="manifest_supplied_world_from_camera",
                    registration_basis_declared=spec.get("registration_basis","external_or_manual"),
                    static_scene_declared=True,voxel_m=voxel_m,views=rows,
                    observed_voxels=total,multiple_view_voxels=shared,
                    hidden_surfaces="not_reconstructed",registration_accuracy="not_established")
        (staging/"multivista.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
        if out.exists():raise FileExistsError(out)
        staging.rename(out)
        return report
    finally:
        if staging.exists():shutil.rmtree(staging)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest");p.add_argument("--out",required=True)
    p.add_argument("--voxel-m",type=float,default=.025);p.add_argument("--step",type=int,default=2)
    a=p.parse_args();print(json.dumps(run(a.manifest,a.out,a.voxel_m,a.step),indent=2))

if __name__=="__main__":main()
