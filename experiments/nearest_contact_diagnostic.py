"""Equal-minimum-gap synthetic check: parallel and sloped facing edges.

This isolates a geometric distinction. It does not validate perceptual
quality or propose a replacement for the existing optical-field objective.
"""

import json

import numpy as np

from optikern.directional_field import Config
from optikern.scope_model import ScopePairModel


def main():
    height, width = 85, 150
    left = np.zeros((height, width), dtype=bool)
    left[10:71, 30:35] = True
    for slope in (0., .25, .5):
        right = np.zeros_like(left)
        for y in range(10, 71):
            x = 45 + round(slope * (y - 10))
            right[y, x:x+5] = True
        model = ScopePairModel(left, right, (10, 71), (0,), Config(sigmas=(5., 10.)))
        metrics = model.measure(0)
        gaps = np.array([np.flatnonzero(right[y])[0] - np.flatnonzero(left[y])[-1] - 1
                         for y in range(10, 71)])
        print(json.dumps({
            'slope_dx_per_dy': slope,
            'nearest_clearance_px': metrics.clearance,
            'field_energy': metrics.energy,
            'near_minimum_rows_at_plus_2px': int(np.count_nonzero(gaps <= gaps.min()+2)),
            'total_rows': len(gaps),
        }))


if __name__ == '__main__':
    main()
