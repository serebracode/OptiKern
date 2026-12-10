"""Research-only E13: equidistance and opposing distance gradients."""
import numpy as np
from optikern.equidistant_field import EquidistantFieldPairModel


class OpposingGradientFieldPairModel(EquidistantFieldPairModel):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._left_gradient=np.gradient(self._dleft)
        self._right_gradient=np.gradient(self._dright)

    def interaction_white(self,white,x0,y0,dx):
        base=super().interaction_white(white,x0,y0,dx)
        yy=slice(y0,y0+white.shape[0]);xx=slice(x0,x0+white.shape[1])
        rx=slice(x0-dx,x0-dx+white.shape[1])
        ly,lx=(a[yy,xx] for a in self._left_gradient)
        ry,rx_field=(a[yy,rx] for a in self._right_gradient)
        cosine=(ly*ry+lx*rx_field)/np.maximum(np.hypot(ly,lx)*np.hypot(ry,rx_field),1e-12)
        return base*np.clip((1-cosine)/2,0,1)
