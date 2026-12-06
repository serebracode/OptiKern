"""Layout policies independent of glyph identity and optical model tuning."""
import math


def fixed_pitch(widths, declared=False):
    """Preserve intentional equal advances; zero-advance marks do not count.

    Four positive advances are required for inference. Use all eligible glyphs,
    never only a selected pair. Invalid widths prevent geometric inference.
    """
    return fixed_pitch_reason(widths,declared) is not None


def fixed_pitch_reason(widths, declared=False):
    """Why advances are preserved: the font's declaration or N equal advances.

    None when the font is not treated as fixed-pitch. The reason separates
    declared intent from inference, so an unexpected refusal can be understood.
    """
    if declared is True or declared == 1:
        return 'declared by the font'
    values=[]
    for width in widths:
        value=float(width)
        if not math.isfinite(value) or value<0:
            return None
        if value>0:values.append(value)
    if len(values)>=4 and max(values)-min(values)<=1e-6:
        return 'inferred from %d equal advances'%len(values)
    return None
