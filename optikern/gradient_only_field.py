"""Research-only E14: opposing distance gradients without E12 weighting."""
import numpy as np
from scipy.ndimage import distance_transform_edt
from optikern.scope_model import ScopePairModel


class GradientOnlyFieldPairModel(ScopePairModel):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._left_gradient=np.gradient(distance_transform_edt(~self.left))
        self._right_gradient=np.gradient(distance_transform_edt(~self.right))

    def interaction_white(self,white,x0,y0,dx):
        yy=slice(y0,y0+white.shape[0]);xx=slice(x0,x0+white.shape[1])
        rx=slice(x0-dx,x0-dx+white.shape[1])
        ly,lx=(a[yy,xx] for a in self._left_gradient)
        ry,rx_field=(a[yy,rx] for a in self._right_gradient)
        cosine=(ly*ry+lx*rx_field)/np.maximum(np.hypot(ly,lx)*np.hypot(ry,rx_field),1e-12)
        return white*np.clip((1-cosine)/2,0,1)
