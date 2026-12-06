"""Geometry-first candidate groups. Physical sides, independent of glyph names.

These approximate classes are NOT exact equivalences for the nonlocal field
solver. Representative results must remain provisional until verified.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Silhouette:
    # Common baseline and pixel scale across all locations. x=0 is advance origin.
    mask: np.ndarray
    origin_x: int
    advance: int


def side_descriptor(glyph, side, depth=12):
    """Full-height ink occupancy within depth pixels of the facing envelope.

    Store the envelope relative to the advance boundary AND the local filled
    intervals. Interior changes beyond depth do not split candidate classes.
    Missing ink is explicit; nothing is cropped to cap/x-height.
    """
    a = np.asarray(glyph.mask, dtype=bool)
    if a.ndim != 2 or not a.any() or side not in ('left', 'right') or depth < 1:
        raise ValueError('Require nonempty silhouette, physical side and positive depth')
    present = a.any(axis=1)
    edge = np.argmax(a if side == 'left' else a[:, ::-1], axis=1)
    if side == 'right':
        edge = a.shape[1] - 1 - edge
    boundary = 0 if side == 'left' else glyph.advance
    positions = edge + glyph.origin_x - boundary
    offsets = np.arange(depth) * (1 if side == 'left' else -1)
    indices = edge[:, None] + offsets
    valid = (indices >= 0) & (indices < a.shape[1]) & present[:, None]
    ink = a[np.arange(len(a))[:, None], np.clip(indices, 0, a.shape[1]-1)] & valid
    return present, np.where(present, positions, 0), ink


def compatible(a, b, tolerance):
    # Complete-height presence guard preserves accents, descenders and punctuation.
    return (np.array_equal(a[0], b[0])
            and np.max(np.abs(a[1]-b[1])) <= tolerance
            and np.mean(a[2] != b[2]) <= min(.25, tolerance / a[2].shape[1]))


def build_side_groups(locations, tolerance=0, depth=12):
    """locations: {location: {glyph_name: Silhouette}}, common membership.

    Complete linkage: every member must agree with every other member at every
    location. Deterministic ordering; no forced count limit that merges outliers.
    All glyphs must exist at every requested location; reject missing data.
    """
    if not locations or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Require locations and finite nonnegative tolerance')
    fonts = list(locations.values())
    names = set(fonts[0])
    if not names or any(set(f) != names for f in fonts):
        raise ValueError('Locations must contain the same nonempty glyph inventory')
    heights = {np.asarray(g.mask).shape[0] for f in fonts for g in f.values()}
    if len(heights) != 1:
        raise ValueError('Register masks to a common baseline and height first')
    result = {}
    for side in ('left', 'right'):
        descriptors = {n: [side_descriptor(f[n], side, depth) for f in fonts] for n in names}
        groups = []
        buckets = {}
        for name in sorted(names):
            # Exact descriptors use hash buckets rather than quadratic comparisons.
            if tolerance == 0:
                key = tuple(tuple(x.tobytes() for x in d) for d in descriptors[name])
                if key not in buckets:
                    buckets[key] = []
                    groups.append(buckets[key])
                buckets[key].append(name)
                continue
            for members in groups:
                if all(all(compatible(a,b,tolerance) for a,b in zip(descriptors[name],descriptors[m]))
                       for m in members):
                    members.append(name)
                    break
            else:
                groups.append([name])
        result[side] = {members[0]: members for members in groups}
    n = len(names)
    count = len(result['right']) * len(result['left'])
    result['summary'] = {'glyphs': n, 'logical_pairs': n*n,
                         'left_groups': len(result['left']), 'right_groups': len(result['right']),
                         'representative_pairs': count, 'reduction': 1-count/(n*n),
                         'status': 'geometry_candidates_not_solver_equivalence',
                         'tolerance_pixels': tolerance, 'depth_pixels': depth}
    return result


def representative_pairs(plan):
    """LTR pair: outgoing physical right side, incoming physical left side."""
    for outgoing in plan['right']:
        for incoming in plan['left']:
            yield outgoing, incoming
