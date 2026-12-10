"""Research ablation: soft attention near the equidistant contour locus.

This borrows one stated idea from ElectricBubble, not its complete algorithm.
The field generator, reference protocol and safety rules remain unchanged.
"""
import numpy as np
from scipy.ndimage import distance_transform_edt
from optikern.scope_model import ScopePairModel


class EquidistantFieldPairModel(ScopePairModel):
    attention_sharpness = 4.0  # Fixed before corpus evaluation; no fit.

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._dleft=distance_transform_edt(~self.left)
        self._dright=distance_transform_edt(~self.right)

    def interaction_white(self,white,x0,y0,dx):
        yy=slice(y0,y0+white.shape[0]);xx=slice(x0,x0+white.shape[1])
        right_x=slice(x0-dx,x0-dx+white.shape[1])
        a=self._dleft[yy,xx];b=self._dright[yy,right_x]
        contrast=(a-b)/np.maximum(a+b,1e-12)
        return white*np.exp(-self.attention_sharpness*contrast**2)
