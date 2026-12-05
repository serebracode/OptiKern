"""Script-neutral local geometry of a visible, already composed ink mask."""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import gaussian_filter, label, generate_binary_structure


@dataclass(frozen=True)
class LocalGeometry:
    density: np.ndarray
    edge_strength: np.ndarray
    normal_x: np.ndarray
    normal_y: np.ndarray
    coherence: np.ndarray
    components: int
    counters: int


def describe(mask, scale):
    """Pixel-scale descriptors, not a perceptual law or stroke segmentation.

    Use a common raster scale, origin and baseline for every shape. Input is
    the final filled silhouette, with overlaps resolved and holes preserved.
    Arrays are in raster coordinates (x right, y down).
    """
    ink = np.asarray(mask, dtype=bool)
    if ink.ndim != 2 or not ink.any() or min(ink.shape) < 3:
        raise ValueError('Expected nonempty 2D silhouette')
    if not np.isfinite(scale) or scale < 1:
        raise ValueError('scale must be finite and >= 1 pixel')
    p = int(np.ceil(4 * scale)) + 3
    a = np.pad(ink, p).astype(float)
    gy, gx = np.gradient(gaussian_filter(a, 0.8))
    gx, gy = -gx, -gy
    strength = np.hypot(gx, gy)
    nx = np.divide(gx, strength, out=np.zeros_like(gx), where=strength > 1e-12)
    ny = np.divide(gy, strength, out=np.zeros_like(gy), where=strength > 1e-12)
    xx, xy, yy = [gaussian_filter(v, scale) for v in (gx*gx, gx*gy, gy*gy)]
    trace = xx+yy
    coherence = np.divide(np.hypot(xx-yy, 2*xy), trace,
                          out=np.zeros_like(trace), where=trace > 1e-12)
    _, components = label(a > 0, generate_binary_structure(2, 2))
    _, background = label(a == 0, generate_binary_structure(2, 1))
    crop = np.s_[p:-p, p:-p]
    return LocalGeometry(gaussian_filter(a, scale)[crop], strength[crop],
                         nx[crop], ny[crop], np.clip(coherence[crop], 0, 1),
                         components, background-1)
