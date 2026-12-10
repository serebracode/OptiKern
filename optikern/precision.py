"""A posteriori sampling consistency, deliberately not a certified error bound."""
import math


def sampling_review(estimates,tolerance=1.,required_levels=(4,8,16)):
    if not math.isfinite(tolerance) or tolerance<0:raise ValueError('Finite nonnegative tolerance required')
    values={int(k):float(v) for k,v in estimates.items()}
    finite=all(math.isfinite(v) for v in values.values())
    if not finite:raise ValueError('Finite numerical estimates required')
    complete=all(level in values for level in required_levels)
    selected=[values[k] for k in required_levels if k in values]
    spread=max(selected)-min(selected) if finite and selected else None
    consistent=bool(complete and finite and spread<=tolerance)
    return {'estimates':{str(k):v for k,v in sorted(values.items())},'tolerance_font_units':tolerance,
            'required_levels':list(required_levels),'tested_levels':sorted(values),'consistent_at_tested_levels':consistent,
            'requires_review':not consistent,'spread_font_units':spread,'not_an_error_bound':True}
