"""Optional conservative cell guard for visible-depth meshing, no hidden-surface inference."""
import numpy as np
try:
    from .malha3d import build_mesh
except ImportError:
    from malha3d import build_mesh


def build_mesh_strict(rgb, depth, mask, fx, fy, cx, cy, step=2, jump_m=.03, jump_rel=.03):
    """Reject triangles if any pixel in their sampled cell is invalid or crosses layers.

    Checks the full rectangular cell, not merely its three sampled vertices.
    This intentionally can leave larger holes near boundaries; it does not fill them.
    Coordinates and threshold units remain those of the original calibrated-depth API.
    """
    if type(step) is not int or not 1 <= step <= 32:
        raise ValueError('Strict sampling step must be an integer from 1 to 32.')
    xyz, colors, labels, faces, stats = build_mesh(rgb, depth, mask, fx, fy, cx, cy, step, jump_m, jump_rel)
    stats = dict(stats, strict_cell_guard=True, strict_rejected_invalid_or_layer=0, strict_rejected_depth=0)
    if not len(faces):
        return xyz, colors, labels, faces, stats
    sampled = depth[::step, ::step]
    layers = mask[::step, ::step]
    valid = np.isfinite(sampled) & (sampled > 0) & (layers != 127)
    y, x = np.where(valid)
    ny, nx = sampled.shape[0]-1, sampled.shape[1]-1
    reference = layers[:-1, :-1]
    good = np.ones((ny,nx), dtype=bool)
    lo = np.full((ny,nx), np.inf)
    hi = np.full((ny,nx), -np.inf)
    for dy in range(step+1):
        for dx in range(step+1):
            z = depth[dy:dy+ny*step:step, dx:dx+nx*step:step].astype(np.float64)
            layer = mask[dy:dy+ny*step:step, dx:dx+nx*step:step]
            ok = np.isfinite(z) & (z > 0) & (layer == reference) & (layer != 127)
            good &= ok
            lo = np.minimum(lo, np.where(ok,z,np.inf))
            hi = np.maximum(hi, np.where(ok,z,-np.inf))
    cell_y = y[faces].min(axis=1)
    cell_x = x[faces].min(axis=1)
    layer_ok = good[cell_y,cell_x]
    # Only evaluate depth spread on cells with fully valid, consistent samples.
    depth_ok = np.zeros(len(faces), dtype=bool)
    a, b = cell_y[layer_ok], cell_x[layer_ok]
    depth_ok[layer_ok] = hi[a,b]-lo[a,b] <= jump_m+jump_rel*lo[a,b]
    filtered = faces[layer_ok & depth_ok]
    stats.update(strict_rejected_invalid_or_layer=int((~layer_ok).sum()),
                 strict_rejected_depth=int((layer_ok & ~depth_ok).sum()),
                 faces=len(filtered), foreground_faces=int((labels[filtered[:,0]]==255).sum()))
    return xyz, colors, labels, filtered, stats
