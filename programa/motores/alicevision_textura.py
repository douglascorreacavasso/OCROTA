"""Optional AliceVision 3.x CLI integration for calibrated multi-view texture baking."""
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image

def bake(executable,sfm_data,mesh,output,*,texture_side=2048,timeout_s=1800):
    if type(texture_side) is not int or texture_side not in (512,1024,2048,4096) or type(timeout_s) is not int or not 1<=timeout_s<=7200:
        raise ValueError("Invalid texture budget")
    exe,scene,obj,out=map(lambda p:Path(p).resolve(),(executable,sfm_data,mesh,output))
    if not exe.is_file() or exe.name.lower() not in ("alicevision_texturing","alicevision_texturing.exe"):
        raise ValueError("Explicit installed AliceVision texturing executable required")
    if not scene.is_file() or scene.suffix.lower() not in (".abc",".sfm",".json") or not obj.is_file() or obj.suffix.lower()!=".obj":
        raise ValueError("AliceVision dense SfMData and registered OBJ required")
    if out.exists() or any(out in p.parents for p in (exe,scene,obj)):
        raise ValueError("New separate output directory required")
    # The scene must already contain registered cameras, visibility and image paths.
    # Do not pretend that arbitrary OBJ or COLMAP sparse data supplies this.
    out.mkdir(parents=True,exist_ok=False)
    cmd=[str(exe),"--input",str(scene),"--inputMesh",str(obj),"--output",str(out),
         "--textureSide",str(texture_side),"--downscale","1","--outputMeshFileType","obj",
         "--colorMappingFileType","png","--fillHoles","false"]
    with (out/"alicevision.log").open("wb") as log:
        subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=timeout_s,cwd=out)
    assets=[]
    for p in sorted(out.iterdir()):
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in (".obj",".mtl",".png"):
            with p.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
            item={"name":p.name,"sha256":digest,"bytes":p.stat().st_size}
            if p.suffix.lower()==".png":
                with Image.open(p) as im:
                    if max(im.size)>texture_side:raise RuntimeError("Unexpected texture size")
                    item["size_px"]=list(im.size);im.verify()
            assets.append(item)
    if not all(any(a["name"].lower().endswith(ext) and a["bytes"]>0 for a in assets) for ext in (".obj",".mtl",".png")):
        raise RuntimeError("Missing mesh, material or texture output")
    report={"schema":"ocrota.alicevision-texture.v1","status":"texture_assets_created",
            "assets":assets,"texture_side":texture_side,"hole_filling_requested":False,
            "coverage_verified":False,"photometric_accuracy_verified":False,"intrinsic_material_verified":False}
    (out/"ocrota_texture.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report
