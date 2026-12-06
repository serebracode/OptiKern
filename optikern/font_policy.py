"""Layout policies independent of glyph identity and optical model tuning."""
import math


def fixed_pitch(widths, declared=False):
    """Preserve intentional equal advances; zero-advance marks do not count.

    Four positive advances are required for inference. Use all eligible glyphs,
    never only a selected pair. Invalid widths prevent geometric inference.
    """
    if declared is True or declared == 1:
        return True
    values=[]
    for width in widths:
        value=float(width)
        if not math.isfinite(value) or value<0:
            return False
        if value>0:values.append(value)
    return len(values)>=4 and max(values)-min(values)<=1e-6
