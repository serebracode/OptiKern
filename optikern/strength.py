"""Linear optical correction blend, in consistent font units."""
import math


def blend(model, strength=35, baseline=0):
    """0% preserves baseline; 100% returns the absolute model value."""
    model, strength, baseline = map(float, (model, strength, baseline))
    if not all(map(math.isfinite, (model, strength, baseline))) or not 0 <= strength <= 100:
        raise ValueError('Finite values and strength in [0,100] required')
    if strength == 0:
        return baseline
    if strength == 100:
        return model
    return baseline + (model - baseline) * strength / 100


def quantize_kerning(value):
    """Nearest font unit; exact halves away from zero, symmetrically."""
    value=float(value)
    if not math.isfinite(value):raise ValueError('Finite kerning required')
    return int(math.copysign(math.floor(abs(value)+.5),value))
