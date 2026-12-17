"""Reuse COLMAP's undistortion, CUDA PatchMatch and stereo fusion, with explicit scale."""
from pathlib import Path
import json
import math

def prepare(images, sparse_model, workspace, *, max_side=1600, max_images=80):
    if type(max_side) is not int or not 128<=max_side<=3200 or type(max_images) is not int or not 3<=max_images<=200:
        raise ValueError("Invalid dense reconstruction budget")
    source=Path(images).resolve(); model=Path(sparse_model).resolve(); out=Path(workspace).resolve()
    if not source.is_dir() or not model.is_dir() or out.exists() or any(out==p or p in out.parents or out in p.parents for p in (source,model)):
        raise ValueError("Separate new workspace and existing source/model directories required")
    import pycolmap as col
    rec=col.Reconstruction(str(model))
    ids=list(rec.reg_image_ids())
    if not 3<=len(ids)<=max_images or rec.num_points3D()==0:
        raise ValueError("A registered sparse reconstruction with sufficient images and points is required")
    names=[]
    from PIL import Image
    for i in ids:
        name=rec.image(i).name
        p=(source/name).resolve()
        if source not in p.parents or not p.is_file() or p.stat().st_size>32*1024*1024:
            raise ValueError("Missing or invalid registered photograph")
        with Image.open(p) as im:
            if im.width*im.height>12_000_000:raise ValueError("Image exceeds pixel budget")
        names.append(name)
    opts=col.UndistortCameraOptions()
    opts.max_image_size=max_side
    out.mkdir(parents=True,exist_ok=False)
    col.undistort_images(str(out),str(model),str(source),image_names=sorted(names),
                         num_patch_match_src_images=min(12,len(ids)-1),undistort_options=opts)
    if not (out/"sparse").is_dir() or not (out/"stereo"/"patch-match.cfg").is_file():
        raise RuntimeError("Incomplete COLMAP workspace")
    result={"schema":"ocrota.colmap-dense.v1","status":"prepared","registered_images":sorted(names),
            "max_image_side":max_side,"metric_scale_verified":False,"complete_360_verified":False,
            "dense_cloud_created":False,"mesh_created":False}
    (out/"ocrota_dense.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

def densify(workspace, *, gpu_index=0):
    if type(gpu_index) is not int or not 0<=gpu_index<=15:raise ValueError("Explicit GPU index required")
    out=Path(workspace).resolve()
    manifest=out/"ocrota_dense.json"
    if not manifest.is_file():raise ValueError("Prepared workspace required")
    report=json.loads(manifest.read_text(encoding="utf-8"))
    if report.get("schema")!="ocrota.colmap-dense.v1" or report.get("status")!="prepared":
        raise ValueError("Fresh prepared workspace required")
    import pycolmap as col
    if not getattr(col,"has_cuda",False):
        return {**report,"status":"cuda_unavailable","reason":"Use a CUDA-enabled COLMAP build; no fabricated dense cloud"}
    opts=col.PatchMatchOptions();opts.gpu_index=str(gpu_index);opts.max_image_size=report["max_image_side"]
    opts.geom_consistency=True;opts.cache_size=2.
    if (out/"dense.ply").exists():raise ValueError("Dense output already exists")
    col.patch_match_stereo(str(out),options=opts)
    fusion=col.StereoFusionOptions();fusion.max_image_size=report["max_image_side"];fusion.cache_size=2.;fusion.num_threads=4
    rec=col.stereo_fusion(str(out/"dense.ply"),str(out),options=fusion)
    n=int(rec.num_points3D())
    if n==0:raise RuntimeError("No dense points fused")
    report.update(status="dense_cloud_candidate",dense_cloud_created=True,points3d=n,cloud="dense.ply")
    manifest.write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report
