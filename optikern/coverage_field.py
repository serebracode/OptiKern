"""Research cell-coverage discretization; binary model remains unchanged.

Vector raster sampling is separate from the coarser Gaussian-field grid.
Fractional coverage is retained, never silently cast to binary field input.
"""
import numpy as np
from optikern.directional_field import _field,PairInputError
from optikern.scope_model import ScopePairModel


class CoveragePairModel(ScopePairModel):
    def __init__(self,left,right,*args,**kwargs):
        a,b=np.asarray(left,float),np.asarray(right,float)
        if a.shape!=b.shape or a.ndim!=2 or a.size==0 or not np.isfinite(a).all() or not np.isfinite(b).all() or min(a.min(),b.min())<0 or max(a.max(),b.max())>1:
            raise PairInputError('Finite registered coverage in [0,1] required')
        super().__init__(a>0,b>0,*args,**kwargs)
        p=(self.left.shape[0]-a.shape[0])//2
        self.coverage_a=np.pad(a,p);self.coverage_b=np.pad(b,p)

    def build_fields(self):
        # Cache keys preserve every coverage value; geometry guards support
        # of all nonzero coverage. Binary and coverage cache entries are distinct.
        return (_field(self.coverage_a,self.cfg,self.normals),
                _field(self.coverage_b,self.cfg,self.normals))

    def interaction_white(self,white,x0,y0,dx):
        y1=y0+white.shape[0];x1=x0+white.shape[1]
        a=self.coverage_a[y0:y1,x0:x1]
        b=self.coverage_b[y0:y1,x0-dx:x1-dx]
        return (1-a)*(1-b)

    def fractional_measure(self,dx):
        """Linear field/coverage translation with conservative endpoint safety.

        Integer positions agree with measure(). This evaluates a declared
        reconstruction between cells, not exact vector-contour integration.
        """
        import math
        from optikern.directional_field import Metrics
        lo,hi=math.floor(dx),math.ceil(dx)
        if lo not in self.shifts or hi not in self.shifts:return None
        if lo==hi:return self.measure(lo)
        p0,p1=self._placement(lo),self._placement(hi)
        if p0 is None or p1 is None:return None
        if self.a is None:self._interaction(lo)
        t=dx-lo
        ay0,ay1,ax0,ax1=self._a_box;by0,by1,bx0,bx1=self._b_box
        y0=max(ay0,by0);y1=min(ay1,by1)
        x0=max(ax0,bx0+lo,0);x1=min(ax1,bx1+hi,self.left.shape[1])
        clearance=min(p0[1],p1[1])
        if x1<=x0 or y1<=y0:return Metrics(0.,0.,(0.,)*3,(0.,)*self.cfg.directions,clearance)
        def blend(array):
            return (1-t)*array[...,y0:y1,x0-lo:x1-lo]+t*array[...,y0:y1,x0-hi:x1-hi]
        white=(1-self.coverage_a[y0:y1,x0:x1])*(1-blend(self.coverage_b))
        energy=raw=0.;vertical=np.zeros(3);parts=[]
        zones=np.digitize(np.arange(y0,y1),self.splits)
        for sigma,a0,b0,wa0,wb0 in zip(self.cfg.sigmas,self.a,self.b,self._weighted_a,self._weighted_b):
            a=a0[:,y0:y1,x0:x1];wa=wa0[:,y0:y1,x0:x1]
            b=blend(b0);wb=blend(wb0)
            density=np.einsum('iyx,iyx->yx',a,wb,optimize=False)*white
            norm=self.height*sigma*len(self.cfg.sigmas);mass=density.sum();attention=np.sqrt(density).sum()
            raw+=mass/norm
            energy+=(mass/attention if attention>1e-12 else 0.)/len(self.cfg.sigmas)
            vertical+=np.bincount(zones,weights=density.sum(axis=1)/norm,minlength=3)
            parts.append((a,b,wa,wb,norm))
        return self._complete((float(energy),float(raw),vertical/raw if raw>1e-12 else vertical,clearance,white,parts if raw>1e-12 else []))

    def fit_units(self,reference,units_per_pixel,progress=None):
        """Exact coarse fit, then local font-unit refinement within one cell.

        This is not a certified global minimum over all fractional positions.
        """
        import math
        if not math.isfinite(units_per_pixel) or units_per_pixel<=0:raise ValueError('Positive finite unit scale required')
        def coarse(event):
            if progress:progress({**event,'fraction':.85*event['fraction']})
        dx,m,error=self.fit(reference,progress=coarse if progress else None)
        best=None
        values=list(range(math.ceil((dx-1)*units_per_pixel),math.floor((dx+1)*units_per_pixel)+1))
        self.search_stats['refinement_candidates']=len(values)
        self.search_stats['refinement_evaluated']=0
        for index,value in enumerate(values,1):
            if progress:progress({'stage':'refinement','completed':index,'total':len(values),'fraction':.85+.15*index/len(values)})
            position=value/units_per_pixel;metrics=self.fractional_measure(position)
            if metrics is None:continue
            self.search_stats['refinement_evaluated']+=1
            score=self._objective(metrics,reference,position)
            candidate=(score,abs(value),value,metrics)
            if best is None or candidate[:3]<best[:3]:best=candidate
        if best is None:
            from optikern.directional_field import NoSafePlacementError
            raise NoSafePlacementError('No safe integer-unit position in the local refinement')
        return {'value':best[2],'metrics':best[3],'objective':best[0],'coarse_shift':dx,
                'local_only':True,'interpolated_fields':True}
