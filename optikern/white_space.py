"""Experimental rhythm term: height-wise facing-envelope white corridors.

This is a numerical perception hypothesis, not an Arnheim formula. The field
model and collision constraints remain authoritative for unsupported geometry.
"""
from dataclasses import dataclass
import math
import numpy as np
from optikern.directional_field import Metrics
from optikern.scope_model import ScopePairModel
from optikern.settings import WHITE_SPACE_WEIGHT


@dataclass(frozen=True)
class WhiteSpaceMetrics(Metrics):
    white_gap: float
    white_coverage: float
    white_spread: float


class WhiteSpacePairModel(ScopePairModel):
    def __init__(self,*args,white_space_weight=WHITE_SPACE_WEIGHT,**kwargs):
        super().__init__(*args,**kwargs)
        if not math.isfinite(white_space_weight) or white_space_weight<0:
            raise ValueError('White-space weight must be nonnegative and finite')
        self.white_space_weight=white_space_weight
        self._white_reference=None
        # Recover the registered band from PairModel's padded split positions.
        top=round(self.splits[0]-self.height/3);bottom=top+self.height
        a=self.left[top:bottom];b=self.right[top:bottom]
        valid=a.any(axis=1)&b.any(axis=1)
        self._white_gaps=(b.argmax(axis=1)-(a.shape[1]-1-a[:,::-1].argmax(axis=1))-1)[valid]
        self._white_coverage=float(valid.mean())
        self._white_spread=float(np.ptp(np.percentile(self._white_gaps,[25,75]))) if len(self._white_gaps) else 0.
        self._white_values={}
        # A horizontal corridor does not describe interleaved flourishes. Keep
        # one confidence for the entire search, so candidates cannot turn the
        # term off by crossing a threshold. Geometry is already needed by fit.
        safe=[dx for dx in self.shifts if self._placement(dx) is not None]
        if not safe or not len(self._white_gaps) or self._white_gaps.min()+min(safe)<0:
            self._white_coverage=0.

    def white_space(self,dx):
        if not self._white_coverage:return (0.,0.)
        # One raster pixel regularizes reciprocal width. No minimum-distance
        # equalization: the harmonic mean retains the distribution over height.
        if dx not in self._white_values:
            self._white_values[dx]=float(1/np.mean(1/(self._white_gaps+dx+1)))
        gap=self._white_values[dx]
        return gap,self._white_coverage

    def rhythm_supported(self,reference):
        return (min(self._white_coverage,getattr(reference,'white_coverage',0.))>=.75
                and self._white_spread<=max(getattr(reference,'white_spread',0.),min(self.cfg.sigmas)/2))

    def white_penalty(self,dx,reference):
        gap,coverage=self.white_space(dx)
        ref_gap=getattr(reference,'white_gap',0.)
        ref_coverage=getattr(reference,'white_coverage',0.)
        if not coverage or not ref_coverage or not self.rhythm_supported(reference):return 0.
        return self.white_space_weight*min(coverage,ref_coverage)*abs(math.log(gap/ref_gap))

    def _placement_penalty(self,dx,clearance):
        penalty=super()._placement_penalty(dx,clearance)
        if self._white_reference is not None:penalty+=self.white_penalty(dx,self._white_reference)
        return penalty

    def _objective(self,metrics,reference,dx):
        return super()._objective(metrics,reference,dx)+self.white_penalty(dx,reference)

    def _with_white(self,metrics,dx):
        if metrics is None:return None
        return WhiteSpaceMetrics(metrics.energy,metrics.residual,metrics.vertical,
                                 metrics.orientations,metrics.clearance,*self.white_space(dx),
                                 self._white_spread)

    def measure(self,dx):
        return self._with_white(super().measure(dx),dx)

    def fit(self,reference,staged=True,progress=None):
        # First establish the field optimum. A corridor is only a local rhythm
        # correction, never a replacement for the nonlocal directional fields.
        previous=self._white_reference
        self._white_reference=None
        active=self.white_space_weight
        self.white_space_weight=0.
        try:baseline=super().fit(reference,staged,progress)
        finally:self.white_space_weight=active
        if not active or not self.rhythm_supported(reference):
            self._white_reference=previous
            dx,metrics,error=baseline
            return dx,self._with_white(metrics,dx),error
        field_stats=dict(self.search_stats)
        original=self.shifts
        radius=math.ceil(min(self.cfg.sigmas)/2)
        self.shifts=tuple(dx for dx in original if abs(dx-baseline[0])<=radius)
        self._white_reference=reference
        # The local pass is at most 2*radius+1 positions; it emits no backward
        # progress after the field pass has finished. The outer worker still
        # performs validation before declaring this pair complete.
        try:
            dx,metrics,error=super().fit(reference,staged,None)
            local_stats=dict(self.search_stats)
            self.search_stats={key:field_stats[key]+local_stats[key] for key in field_stats}
            self.search_stats['rhythm_candidates']=len(self.shifts)
            self.search_stats['field_shift']=baseline[0]
            return dx,self._with_white(metrics,dx),error
        finally:
            self.shifts=original
            self._white_reference=previous
