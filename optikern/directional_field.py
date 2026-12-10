"""Experimental oriented contour fields. No Glyphs dependency."""
from dataclasses import dataclass
import math
from collections import OrderedDict
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.signal import fftconvolve


class PairInputError(ValueError):
    """An invalid pair silhouette/band/search supplied by the adapter."""


class NoSafePlacementError(ValueError):
    """Every registered displacement violates the geometry constraints."""


@dataclass(frozen=True)
class Config:
    sigmas: tuple = (3.0, 6.0)
    directions: int = 8
    normal_spread: float = 1.5
    directional: bool = True
    balance_weight: float = 0.15
    profile_weight: float = 0.05
    clearance_weight: float = 0.5
    min_clearance: float = 1.0
    movement_weight: float = 0.0


@dataclass(frozen=True)
class Metrics:
    energy: float
    residual: float
    vertical: tuple
    orientations: tuple
    clearance: float


def _validate(cfg):
    if (not cfg.sigmas or any(not math.isfinite(s) or s < 1 for s in cfg.sigmas)
            or cfg.directions < 4 or cfg.directions % 2
            or not math.isfinite(cfg.normal_spread) or cfg.normal_spread < 1
            or not math.isfinite(cfg.balance_weight) or cfg.balance_weight < 0
            or not math.isfinite(cfg.profile_weight) or cfg.profile_weight < 0
            or not math.isfinite(cfg.clearance_weight) or cfg.clearance_weight < 0
            or not math.isfinite(cfg.movement_weight) or cfg.movement_weight < 0
            or not math.isfinite(cfg.min_clearance) or cfg.min_clearance < 0):
        raise ValueError('Invalid field configuration')


def _normals(cfg):
    theta = np.arange(cfg.directions) * (2 * np.pi / cfg.directions)
    return np.stack((np.cos(theta), np.sin(theta)), axis=1)


def _uncached_field(mask, cfg, normals):
    """Boundary gradient votes into outward normal channels (x right, y down)."""
    gy, gx = np.gradient(gaussian_filter(mask.astype(float), 0.8))
    gx, gy = -gx, -gy
    strength = np.hypot(gx, gy)
    votes = np.maximum(0, normals[:, 0, None, None] * gx +
                       normals[:, 1, None, None] * gy) ** 4
    votes *= np.divide(strength, votes.sum(axis=0),
                       out=np.zeros_like(strength), where=votes.sum(axis=0) > 0)
    fields = []
    for sigma in cfg.sigmas:
        spread = cfg.normal_spread if cfg.directional else 1.0
        r = math.ceil(4 * sigma * spread)
        y, x = np.mgrid[-r:r+1, -r:r+1]
        channels = []
        for (nx, ny), source in zip(normals, votes):
            u, v = x*nx + y*ny, -x*ny + y*nx
            kernel = np.exp(-0.5*((u/(sigma*spread))**2+(v/sigma)**2))/sigma
            if cfg.directional:
                kernel *= (u >= -1e-10)
            channels.append(np.maximum(0, fftconvolve(source, kernel, mode='same')))
        fields.append(np.stack(channels))
    return fields



# Exact registered-silhouette reuse, per process; independent of glyph names.
# Cache bounded by bytes rather than glyph count (large glyphs can be costly).
_FIELD_CACHE = OrderedDict()
_FIELD_CACHE_BYTES = 0
_FIELD_CACHE_LIMIT = 64 * 1024 * 1024


def clear_field_cache():
    global _FIELD_CACHE_BYTES
    _FIELD_CACHE.clear()
    _FIELD_CACHE_BYTES = 0


def _field(mask, cfg, normals):
    """Cache full local fields; retain all internal ink and disconnected marks.

    This is exact translation reuse, not reuse based on approximate side classes.
    The local canvas includes the finite kernel support and gradient halo.
    """
    global _FIELD_CACHE_BYTES
    yy, xx = np.where(mask)
    top, bottom, left, right = yy.min(), yy.max()+1, xx.min(), xx.max()+1
    # Reflecting Gaussian boundary conditions matter if callers supply ink at
    # the canvas edge. PairModel pads its inputs, but preserve the private
    # helper's behavior for an unpadded mask too.
    if min(top, left, mask.shape[0]-bottom, mask.shape[1]-right) < 4:
        return _uncached_field(mask, cfg, normals)
    if mask.dtype==np.bool_:
        ink=np.ascontiguousarray(mask[top:bottom,left:right],dtype=bool)
        content=np.packbits(ink).tobytes()
    else:
        ink=np.ascontiguousarray(mask[top:bottom,left:right],dtype=np.float64)
        content=('coverage-f64',ink.tobytes())
    key = (ink.shape, content, tuple(cfg.sigmas),
           cfg.directions, cfg.normal_spread, cfg.directional)
    cached = _FIELD_CACHE.get(key)
    halo = math.ceil(4 * max(cfg.sigmas) * (cfg.normal_spread if cfg.directional else 1.0)) + 6
    if cached is None:
        cached = _uncached_field(np.pad(ink, halo), cfg, normals)
        size = sum(a.nbytes for a in cached)+len(content if isinstance(content,bytes) else content[1])
        if size <= _FIELD_CACHE_LIMIT:
            while _FIELD_CACHE and _FIELD_CACHE_BYTES + size > _FIELD_CACHE_LIMIT:
                previous_key, previous = _FIELD_CACHE.popitem(last=False)
                previous_content=previous_key[1]
                _FIELD_CACHE_BYTES -= sum(a.nbytes for a in previous)+len(previous_content if isinstance(previous_content,bytes) else previous_content[1])
            for a in cached: a.setflags(write=False)
            _FIELD_CACHE[key] = cached
            _FIELD_CACHE_BYTES += size
    else:
        _FIELD_CACHE.move_to_end(key)
    y0, x0 = top-halo, left-halo
    sy, sx = max(0,-y0), max(0,-x0)
    dy, dx = max(0,y0), max(0,x0)
    height = min(mask.shape[0]-dy, cached[0].shape[1]-sy)
    width = min(mask.shape[1]-dx, cached[0].shape[2]-sx)
    fields = []
    for local in cached:
        field = np.zeros((cfg.directions, *mask.shape))
        field[:, dy:dy+height, dx:dx+width] = local[:, sy:sy+height, sx:sx+width]
        fields.append(field)
    return fields


def _shift(a, dx):
    """Zero-fill horizontal translation, never wrap."""
    b = np.zeros_like(a)
    if dx == 0:
        return a
    if abs(dx) >= a.shape[-1]:
        return b
    if dx > 0:
        b[..., dx:] = a[..., :-dx]
    else:
        b[..., :dx] = a[..., -dx:]
    return b


class PairModel:
    """Binary glyph masks on one registered raster (same scale and baseline).

    Positive shift opens the pair. band=(top,bottom) is the common reference
    height, e.g. x-height, in raster rows; all outside energy is retained.
    Integer shifts only. No font mutation or implicit collision allowance.
    """
    def __init__(self, left, right, band, shifts, cfg=Config()):
        _validate(cfg)
        try:
            left, right = np.asarray(left, bool), np.asarray(right, bool)
        except (ValueError,TypeError) as exc:
            raise PairInputError('Expected rectangular binary silhouettes') from exc
        if left.ndim != 2 or left.shape != right.shape or not left.any() or not right.any():
            raise PairInputError('Expected two nonempty, equally sized 2D masks')
        if len(band)!=2:raise PairInputError('Invalid reference band')
        top, bottom = band
        if not (0 <= top < bottom <= left.shape[0]):
            raise PairInputError('Invalid reference band')
        self.shifts = tuple(shifts)
        if not self.shifts or any(not isinstance(s, (int, np.integer)) for s in self.shifts):
            raise PairInputError('Provide integer shift candidates')
        self.cfg = cfg
        self.height = bottom - top
        p = math.ceil(4 * max(cfg.sigmas) * cfg.normal_spread) + max(map(abs, self.shifts)) + 6
        self.left, self.right = np.pad(left, p), np.pad(right, p)
        self.distance = distance_transform_edt(~self.left)
        self.splits = (p+top+self.height/3, p+top+2*self.height/3)
        self.normals = _normals(cfg)
        dot = self.normals @ self.normals.T
        self.weights = ((1-np.clip(dot, -1, 1))/2)**2 if cfg.directional else np.ones_like(dot)
        # Geometry can reject an entire pair without constructing any fields.
        self.a = self.b = None
        self._clearances = {}
        self.search_stats = {}

    def _placement(self, dx):
        if dx not in self.shifts:
            raise ValueError('Shift not registered')
        if dx in self._clearances and self._clearances[dx] is None:
            return None
        right = _shift(self.right, dx)
        if dx not in self._clearances:
            if np.any(self.left & right):
                self._clearances[dx] = None
                return None
            clearance = float(self.distance[right].min() - 1)
            self._clearances[dx] = clearance if clearance >= self.cfg.min_clearance else None
        clearance = self._clearances[dx]
        return None if clearance is None else (right, clearance)

    def _interaction(self, dx):
        placement = self._placement(dx)
        if placement is None:
            return None
        right, clearance = placement
        if self.a is None:
            self.a = _field(self.left, self.cfg, self.normals)
            self.b = _field(self.right, self.cfg, self.normals)
        white = ~(self.left | right)
        energy, raw = 0., 0.
        vertical = np.zeros(3)
        zones = np.digitize(np.arange(white.shape[0]), self.splits)
        parts = []
        for sigma, a, b0 in zip(self.cfg.sigmas, self.a, self.b):
            b = _shift(b0, dx)
            ca = a * np.einsum('ij,jyx->iyx', self.weights, b, optimize=True) * white
            m = ca.sum(axis=0)
            norm = self.height * sigma * len(self.cfg.sigmas)
            raw += m.sum()/norm
            attention = np.sqrt(m).sum()
            energy += (m.sum()/attention if attention > 1e-12 else 0.)/len(self.cfg.sigmas)
            vertical += np.bincount(zones, weights=m.sum(axis=1)/norm, minlength=3)
            # Reuse this exact interaction in refinement; no recomputation or
            # resolution change. Retained only for the current candidate.
            parts.append((a, b, ca, norm))
        if raw <= 1e-12:
            return (0., 0., np.zeros(3), clearance, white, [])
        return (float(energy), float(raw), vertical/raw, clearance, white, parts)

    def _complete(self, partial):
        energy, raw, vertical, clearance, white, parts = partial
        if raw <= 1e-12:
            return Metrics(0., 0., (0.,)*3, (0.,)*self.cfg.directions, clearance)
        imbalance = 0.
        orientations = np.zeros(self.cfg.directions)
        for a, b, ca, norm in parts:
            cb = b * np.einsum('ij,iyx->jyx', self.weights, a, optimize=True) * white
            net = np.einsum('ic,iyx->cyx', self.normals, ca+cb, optimize=True)
            imbalance += np.hypot(net[0], net[1]).sum()/(2*norm)
            orientations += (ca+cb).sum(axis=(1,2))/(2*norm)
        return Metrics(energy, float(imbalance/raw), tuple(vertical),
                       tuple(orientations/raw), clearance)

    def measure(self, dx):
        partial = self._interaction(dx)
        return None if partial is None else self._complete(partial)

    def _placement_penalty(self, dx, clearance):
        return (self.cfg.clearance_weight * max(0., 1-clearance/min(self.cfg.sigmas))**2
                + self.cfg.movement_weight * abs(dx) / self.height)

    def _objective(self, m, reference, dx):
        # Keep the original addition order for comparison with old experiments.
        error = abs(math.log(max(m.energy, 1e-12)/reference.energy))
        error += self.cfg.balance_weight * m.residual
        error += self.cfg.profile_weight * sum(abs(a-b) for a,b in zip(m.vertical, reference.vertical))
        error += self.cfg.clearance_weight * max(0., 1-m.clearance/min(self.cfg.sigmas))**2
        error += self.cfg.movement_weight * abs(dx) / self.height
        return error

    @staticmethod
    def _cannot_improve(bound, best):
        # Preserve ties and leave a conservative margin for floating arithmetic.
        margin = 64*np.finfo(float).eps*max(1., abs(bound), abs(best))
        return bound > best + margin

    def fit(self, reference, staged=True, progress=None):
        """Exact discrete minimization with optional lower-bound pruning.

        No unimodality assumption, coarse raster or restricted search window.
        All objective terms are nonnegative, so partial sums bound the final
        objective below. Equal bounds are retained for deterministic tie breaks.
        State exists only during this in-memory calculation, with no checkpoints.
        """
        if reference.energy <= 1e-12 or not math.isfinite(reference.energy):
            raise ValueError('Reference must have positive finite interaction')
        stats = dict(candidates=len(self.shifts), geometry_rejected=0,
                     placement_pruned=0, energy_evaluated=0,
                     energy_pruned=0, balance_evaluated=0)
        self.search_stats = stats
        candidates = []
        work_total = 2*len(self.shifts)
        def notify(stage, completed, total, work_done):
            if progress is not None:
                progress({'stage':stage,'completed':completed,'total':total,
                          'fraction':work_done/work_total})
        for position, dx in enumerate(self.shifts,1):
            placement = self._placement(dx)
            if placement is None:
                stats['geometry_rejected'] += 1
                notify('geometry',position,len(self.shifts),position+stats['geometry_rejected'])
                continue
            bound = self._placement_penalty(dx, placement[1])
            candidates.append((bound, abs(dx), dx))
            notify('geometry',position,len(self.shifts),position+stats['geometry_rejected'])
        # Lower-bound-first order tends to establish a useful incumbent early.
        # It never excludes a position by proximity to a guessed minimum.
        if staged:
            candidates.sort()
        best = None
        geometry_work = len(self.shifts)+stats['geometry_rejected']
        for position, (placement_bound, _, dx) in enumerate(candidates,1):
            try:
                if staged and best is not None and self._cannot_improve(placement_bound, best[0][0]):
                    stats['placement_pruned'] += 1
                    continue
                notify('fields' if self.a is None else 'interaction',position-1,len(candidates),geometry_work+position-1)
                partial = self._interaction(dx)
                stats['energy_evaluated'] += 1
                energy, _, vertical, clearance, _, _ = partial
                bound = abs(math.log(max(energy, 1e-12)/reference.energy))
                bound += self.cfg.profile_weight * sum(abs(a-b) for a,b in zip(vertical, reference.vertical))
                bound += self._placement_penalty(dx, clearance)
                if staged and best is not None and self._cannot_improve(bound, best[0][0]):
                    stats['energy_pruned'] += 1
                    continue
                notify('balance',position-1,len(candidates),geometry_work+position-1)
                m = self._complete(partial)
                stats['balance_evaluated'] += 1
                error = self._objective(m, reference, dx)
                rank = (error, abs(dx), dx)
                if best is None or rank < best[0]:
                    best = (rank, dx, m, error)
            finally:
                notify('interaction',position,len(candidates),geometry_work+position)
        if best is None:
            raise NoSafePlacementError('All candidates collide')
        notify('search_complete',len(self.shifts),len(self.shifts),work_total)
        return best[1:]
