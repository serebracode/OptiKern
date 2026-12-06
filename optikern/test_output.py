"""Apply measured, eligible pair results to a disposable Glyphs test font.

No Glyphs import: transactional pair writes are testable without the app.
Values are absolute LTR glyph exceptions; source groups remain untouched.
"""
import math


def eligible_rows(report):
    rows = []
    seen = set()
    for row in report['pairs']:
        if row.get('error') or not row.get('scaled_raster_check') or row.get('boundary'):
            continue
        names = tuple(row['names'])
        value = float(row['value'])
        if len(names) != 2 or not all(isinstance(n, str) and n for n in names) or not math.isfinite(value):
            raise ValueError('Invalid pair result')
        if names in seen:
            raise ValueError('Duplicate pair result')
        seen.add(names)
        rows.append((names[0], names[1], value))
    if not rows:
        raise ValueError('No safe interior-search results to preview')
    return rows


class TestOutput:
    def __init__(self, font, master_id, report):
        self.font, self.master_id = font, master_id
        self.rows = eligible_rows(report)
        self.original = []
        for left, right, _ in self.rows:
            if font.glyphs[left] is None or font.glyphs[right] is None:
                raise ValueError('Missing result glyph')
            value = font.kerningForPair(master_id, left, right)
            # Glyphs returns NSNotFound/max-float for an absent explicit pair.
            value = float(value) if value is not None else None
            if value is not None and (not math.isfinite(value) or abs(value) > 1e10):
                value = None
            self.original.append((left, right, value))

    def restore(self):
        for left, right, value in self.original:
            if value is None:
                self.font.removeKerningForPair(self.master_id, left, right)
            else:
                self.font.setKerningForPair(self.master_id, left, right, value)

    def apply(self):
        try:
            for left, right, value in self.rows:
                self.font.setKerningForPair(self.master_id, left, right, value)
        except Exception:
            self.restore()
            raise
