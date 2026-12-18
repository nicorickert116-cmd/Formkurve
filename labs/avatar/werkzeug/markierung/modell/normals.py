import numpy as np
from scipy import ndimage as nd
_G = None
GRID = (-170, 170, -40, 760, -170, 170); VS = 2.0
def smooth_normals(P):
    """Normalen aus dem stark geglätteten Feld (für Gewichte), P: n x 3."""
    global _G
    if _G is None: _G = np.load('grad_ts.npy').astype(np.float32)
    fx = (P[:, 0] - GRID[0]) / VS - 0.5; fy = (P[:, 1] - GRID[2]) / VS - 0.5; fz = (P[:, 2] - GRID[4]) / VS - 0.5
    c = np.stack([fy, fz, fx])
    gy = nd.map_coordinates(_G[0], c, order=1); gz = nd.map_coordinates(_G[1], c, order=1); gx = nd.map_coordinates(_G[2], c, order=1)
    n = -np.stack([gx, gy, gz], 1)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
