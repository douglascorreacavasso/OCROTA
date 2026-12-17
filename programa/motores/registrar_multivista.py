"""Register ordered overlapping metric views and write a fusion-ready manifest."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from fusao_multivista import Camera
from registro_relativo import RelativePose


def register(spec_path,out):
    spec_path=Path(spec_path).resolve();out=Path(out).resolve()
    if out.exists():raise FileExistsError(out)
    spec=json.loads(spec_path.read_text(encoding="utf-8"))
    if spec.get("units")!="m" or spec.get("static_scene_declared") is not True:
        raise ValueError("Metric static scene declaration required")
    views=spec["views"]
    if not isinstance(views,list) or not 2<=len(views)<=100:raise ValueError("2–100 ordered views required")
    tracker=RelativePose();world=np.eye(4);rows=[];checks=[];sources=set();ids=set()
    for i,view in enumerate(views):
        src=(spec_path.parent/view["source"]).resolve()
        ident=view["id"]
        if not isinstance(ident,str) or not ident or ident in ids or src in sources:raise ValueError("Duplicate or invalid source/ID")
        ids.add(ident);sources.add(src)
        meta=json.loads((src/"resultado.json").read_text(encoding="utf-8"))
        if meta.get("distance_kind")!="calibrated_stereo_m":raise ValueError("Metric stereo required")
        with Image.open(src/"antes.png") as im:rgb=np.asarray(im.convert("RGB"))
        with Image.open(src/"mascara.png") as im:mask=np.asarray(im.convert("L"))
        z=np.load(src/"distancia_m.npy",allow_pickle=False)
        if z.shape!=rgb.shape[:2] or mask.shape!=z.shape or not np.isin(mask,[0,127,255]).all():
            raise ValueError("Invalid depth/mask")
        z=np.where((mask!=127)&np.isfinite(z)&(z>0),z,np.nan)
        if np.isfinite(z).mean()<.15:raise ValueError("Insufficient metric coverage")
        cam=Camera(*view["intrinsics"])
        r=tracker.update(rgb,z,cam,i)
        if i:
            if r.get("status")!="candidate_relative_pose":
                raise ValueError("View "+ident+" rejected: "+str(r.get("reason")))
            world=world@np.asarray(r["reference_from_current"])
            checks.append(dict(view=ident,diagnostic=r))
        rows.append(dict(id=ident,source=str(src),intrinsics=view["intrinsics"],world_from_camera=world.tolist()))
    result=dict(units="m",static_scene_declared=True,views=rows,
                registration_basis="ordered_adjacent_metric_pose",checks=checks,
                global_drift="unmeasured",loop_closure=False)
    with out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest");p.add_argument("--out",required=True)
    a=p.parse_args();print(json.dumps(register(a.manifest,a.out),indent=2))

if __name__=="__main__":main()
