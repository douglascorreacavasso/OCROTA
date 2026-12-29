"""Visible 2D geometry from OpenCV and scikit-image, never physical thickness."""
import math
import cv2
import numpy as np
from skimage.morphology import medial_axis

def analyze(mask, *, epsilon_px=1.5,max_pixels=1_000_000,max_contour_points=20000):
    a=np.asarray(mask)
    if a.dtype!=bool or a.ndim!=2 or min(a.shape)<3 or a.size>max_pixels or not a.any():
        raise ValueError("Nonempty bounded boolean silhouette required")
    if type(max_pixels) is not int or not 9<=max_pixels<=4_000_000 or not math.isfinite(epsilon_px) or not .1<=epsilon_px<=20 or type(max_contour_points) is not int or not 1<=max_contour_points<=100000:
        raise ValueError("Invalid geometry budget")
    # Padding explicitly models outside as unknown when the object touches the image.
    clipped=bool(a[0].any() or a[-1].any() or a[:,0].any() or a[:,-1].any())
    contours,hierarchy=cv2.findContours(a.astype(np.uint8),cv2.RETR_TREE,cv2.CHAIN_APPROX_SIMPLE)
    if sum(len(c) for c in contours)>max_contour_points:raise ValueError("Contour budget exceeded")
    rows=[]
    for i,c in enumerate(contours):
        approx=cv2.approxPolyDP(c,epsilon_px,True).reshape(-1,2)
        parent=int(hierarchy[0,i,3]); depth=0;j=parent
        while j!=-1:
            depth+=1;j=int(hierarchy[0,j,3])
        rows.append({"index":i,"parent":parent if parent>=0 else None,"hole_candidate":bool(depth%2),
                     "perimeter_px":float(cv2.arcLength(c,True)),"polygon_px":approx.tolist()})
    padded=np.pad(a,1,constant_values=False)
    # The medial-axis algorithm and Euclidean distances are provided by scikit-image.
    skeleton,distance=medial_axis(padded,return_distance=True,rng=0)
    skeleton=skeleton[1:-1,1:-1];distance=distance[1:-1,1:-1]
    widths=2*distance[skeleton]
    stats=None
    if not clipped and widths.size:
        stats={"p10":float(np.percentile(widths,10)),"median":float(np.median(widths)),
               "p90":float(np.percentile(widths,90)),"max":float(widths.max())}
    return {"schema":"ocrota.silhouette-medial.v1","size_px":[a.shape[1],a.shape[0]],
            "visible_area_px":int(a.sum()),"contours":rows,"medial_axis":skeleton,
            "local_diameter_px":np.where(skeleton,2*distance,0).astype(np.float32),
            "diameter_summary_px":stats,"touches_image_boundary":clipped,
            "physical_thickness_verified":False,"hidden_geometry_verified":False}
