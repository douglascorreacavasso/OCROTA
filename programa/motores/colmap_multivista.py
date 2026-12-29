"""Reuse PyCOLMAP SfM on local photographs, with explicit unknown scale and coverage."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

def reconstruct(images, output, *, max_images=80):
    if type(max_images) is not int or not 3<=max_images<=200:raise ValueError("Invalid image budget")
    source=Path(images).resolve()
    if not source.is_dir():raise ValueError("Local image directory required")
    paths=sorted(p for p in source.iterdir() if p.suffix.lower() in (".jpg",".jpeg",".png"))
    if not 3<=len(paths)<=max_images:raise ValueError("Provide 3 to max_images photographs")
    manifest=[]
    for p in paths:
        if not p.is_file() or p.is_symlink() or p.stat().st_size>32*1024*1024:raise ValueError("Invalid source image")
        with Image.open(p) as im:
            w,h=im.size
            if min(w,h)<64 or w*h>12_000_000:raise ValueError("Unsupported image dimensions")
        with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
        manifest.append({"name":p.name,"size_px":[w,h],"sha256":digest})
    import pycolmap as col
    out=Path(output).resolve()
    if out==source or source in out.parents or out in source.parents:raise ValueError("Output must be separate from image directory")
    out.mkdir(parents=True,exist_ok=False)
    models=out/"models";models.mkdir()
    db=str(out/"features.db")
    names=[p.name for p in paths]
    col.extract_features(db,str(source),image_names=names,device=col.Device.cpu)
    col.match_exhaustive(db,device=col.Device.cpu)
    opts=col.IncrementalPipelineOptions()
    opts.min_model_size=3
    maps=col.incremental_mapping(db,str(source),str(models),options=opts)
    candidates=[]
    for i,m in sorted(maps.items()):
        registered=sorted(m.image(j).name for j in m.reg_image_ids())
        points=int(m.num_points3D())
        if points==0:continue
        error=float(m.compute_mean_reprojection_error())
        name=f"cloud-{i}.ply";m.export_PLY(str(out/name))
        candidates.append({"model_id":int(i),"registered_images":registered,
                           "registered_fraction":len(registered)/len(names),
                           "points3d":points,"mean_reprojection_error_px":error if math.isfinite(error) else None,"cloud":name})
    report={"schema":"ocrota.colmap-multiview.v1","images":manifest,"models":candidates,
            "status":"sparse_reconstruction_candidate" if candidates else "no_model",
            "metric_scale_verified":False,"full_360_coverage_verified":False,"dense_mesh_created":False}
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    return report
