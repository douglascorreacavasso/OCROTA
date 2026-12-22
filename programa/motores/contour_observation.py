"""OCROTA: visible silhouette and depth prior, not metric reconstruction."""
import cv2
import numpy as np

def observe_shape(rgb, mode='object',polygons=None, *, neural_weights=None):
    if rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3 or min(rgb.shape[:2])<24:
        raise ValueError('RGB crop required')
    h,w=rgb.shape[:2]; pad=max(2,min(h,w)//35)
    neural_error=None
    neural_result=None
    if neural_weights is not None and not polygons and mode=='object':
        try:
            from neural_contour import candidate
            neural_result=candidate(rgb,neural_weights)
        except (ImportError, OSError, ValueError, KeyError, TypeError, OverflowError, cv2.error) as exc:
            neural_error=type(exc).__name__
    if polygons:
        m=np.zeros((h,w),np.uint8)
        for i,poly in enumerate(polygons):
            pts=np.rint(np.asarray(poly)*[w-1,h-1]).astype(np.int32)
            cv2.fillPoly(m,[pts],1 if i==0 else 0)
        mask=m.astype(bool)
    elif mode=='plane': mask=np.ones((h,w),bool)
    else:
        labels=np.zeros((h,w),np.uint8)
        cv2.grabCut(rgb,labels,(pad,pad,w-2*pad,h-2*pad),np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_RECT)
        mask=(labels==1)|(labels==3)
        n,lab,stats,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8)
        if n>1:
            keep=np.flatnonzero(stats[1:,4]>=max(12,mask.sum()*.015))+1
            mask=np.isin(lab,keep)
        if mask.sum()<.025*h*w: raise ValueError('Silhouette not resolved')
    dist=cv2.distanceTransform(mask.astype(np.uint8),cv2.DIST_L2,5)
    prior=np.sqrt(dist/max(float(dist.max()),1e-6))
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    out=dict(mask=mask,prior=prior,gray=gray,depth_kind='visible_silhouette_prior_not_measured',segmentation='manual_polygon' if polygons else ('full_plane' if mode=='plane' else 'grabcut'))
    if neural_result is not None:
        out.update(neural_candidate=neural_result[0],candidate_model_mean_score=neural_result[1])
    if neural_error is not None: out['neural_fallback']=neural_error
    return out
