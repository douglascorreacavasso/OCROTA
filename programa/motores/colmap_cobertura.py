"""Angular camera coverage audit, not proof of surface coverage or 360 reconstruction."""
import math
from pathlib import Path
import numpy as np

def audit(centers, *, object_center, up_axis, bins=24, min_elevation_deg=20.):
    if type(bins) is not int or not 8<=bins<=72 or not math.isfinite(min_elevation_deg) or not 5<=min_elevation_deg<=80:
        raise ValueError("Invalid coverage settings")
    c=np.asarray(object_center,float);up=np.asarray(up_axis,float)
    if c.shape!=(3,) or up.shape!=(3,) or not np.isfinite(c).all() or not np.isfinite(up).all() or not np.isclose(np.linalg.norm(up),1.,atol=1e-6):
        raise ValueError("Explicit center and unit up axis required")
    x=np.asarray(centers,float)
    if x.ndim!=2 or x.shape[1]!=3 or not 3<=len(x)<=200 or not np.isfinite(x).all():
        raise ValueError("3 to 200 finite camera centers required")
    # Build orthonormal frame from caller's up axis; zero azimuth is arbitrary.
    axis=np.eye(3)[int(np.argmin(np.abs(up)))]
    e1=np.cross(up,axis);e1/=np.linalg.norm(e1);e2=np.cross(up,e1)
    d=x-c;radius=np.linalg.norm(d,axis=1)
    if np.any(radius<=1e-9):raise ValueError("Camera at object center")
    d=d/radius[:,None]
    elev=np.degrees(np.arcsin(np.clip(d@up,-1,1)))
    horizontal=np.hypot(d@e1,d@e2)>1e-6
    az=np.mod(np.degrees(np.arctan2(d[horizontal]@e2,d[horizontal]@e1)),360.)
    occupied=np.unique(np.minimum((az*bins/360).astype(int),bins-1))
    gap=None
    if len(az):
        ordered=np.sort(az)
        gap=float(np.diff(np.r_[ordered,ordered[0]+360]).max())
    return {"schema":"ocrota.colmap-angular-coverage.v1","registered_camera_count":len(x),
            "azimuth_bins":bins,"occupied_bins":occupied.tolist(),"missing_bins":sorted(set(range(bins))-set(occupied.tolist())),
            "angular_bin_fraction":len(occupied)/bins,"largest_azimuth_gap_deg":gap,
            "elevation_min_deg":float(elev.min()),"elevation_max_deg":float(elev.max()),
            "upper_view_count":int((elev>=min_elevation_deg).sum()),"lower_view_count":int((elev<=-min_elevation_deg).sum()),
            "near_pole_count":int((~horizontal).sum()),"object_center_declared":c.tolist(),"up_axis_declared":up.tolist(),
            "full_360_coverage_verified":False,"surface_visibility_verified":False,"metric_scale_verified":False}

def audit_model(model_dir, *, object_center, up_axis, bins=24):
    p=Path(model_dir)
    if not p.is_dir():raise ValueError("Local COLMAP model directory required")
    import pycolmap
    rec=pycolmap.Reconstruction(str(p))
    ids=sorted(rec.reg_image_ids())
    report=audit([rec.image(i).projection_center() for i in ids],object_center=object_center,up_axis=up_axis,bins=bins)
    report["registered_image_names"]=[rec.image(i).name for i in ids]
    return report
