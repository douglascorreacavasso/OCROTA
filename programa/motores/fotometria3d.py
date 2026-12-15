"""Optional photometric normalization for stereo matching; never modifies source photos."""
import cv2
import numpy as np


def normalize(rgb, method='percentile'):
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8 or not rgb.size:
        raise ValueError('Expected nonempty RGB uint8 image.')
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if method == 'percentile':
        lo, hi = np.percentile(gray, [2, 98])
        if hi - lo < 8:
            result = gray.copy()
        else:
            result = np.rint(np.clip((gray.astype(np.float32)-lo)*255/(hi-lo),0,255)).astype(np.uint8)
    elif method == 'clahe':
        result = cv2.createCLAHE(clipLimit=2., tileGridSize=(8,8)).apply(gray)
    else:
        raise ValueError('Unknown normalization method.')
    return cv2.cvtColor(result,cv2.COLOR_GRAY2RGB)


def match(left,right,method='none',disparities=96):
    from visao3d import stereo
    from stereo_quality import cross_check
    from multiescala3d import multiscale
    a,b=(left,right) if method=='none' else (normalize(left,method),normalize(right,method))
    f=stereo(a,b,disparities)
    reverse=stereo(np.ascontiguousarray(b[:,::-1]),np.ascontiguousarray(a[:,::-1]),disparities)[:,::-1]
    return multiscale(a,b,cross_check(f,reverse,1.),disparities)[0]
