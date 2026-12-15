"""Multi-scale stereo verification: preserve primary disparity, never fill holes."""
import numpy as np
from consenso3d import block_disparity


def vote(primary, alternatives, tolerance=1.5, min_votes=2):
    if primary.ndim != 2 or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Invalid primary map or tolerance.')
    alternatives = tuple(alternatives)
    if not isinstance(min_votes, int) or not 1 <= min_votes <= len(alternatives) <= 255:
        raise ValueError('Invalid vote count.')
    valid = np.isfinite(primary) & (primary > 0)
    votes = np.zeros(primary.shape, np.uint8)
    for alt in alternatives:
        if alt.shape != primary.shape:
            raise ValueError('Disparity map shape mismatch.')
        with np.errstate(invalid='ignore'):
            agree = valid & np.isfinite(alt) & (alt > 0) & (np.abs(primary-alt) <= tolerance)
        votes += agree.astype(np.uint8)
    return np.where(votes >= min_votes, primary, np.nan).astype(np.float32), votes


def multiscale(left, right, checked, disparities=96, blocks=(9,15,21), tolerance=1.5, min_votes=2):
    if len(set(blocks)) != len(blocks) or checked.shape != left.shape[:2]:
        raise ValueError('Distinct blocks and aligned primary map required.')
    return vote(checked, (block_disparity(left,right,disparities,b) for b in blocks), tolerance, min_votes)
