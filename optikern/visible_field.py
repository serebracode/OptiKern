"""Research ablation: field interaction in horizontally visible white space.

All contours still generate fields and participate in collision checks. Only
where interaction is integrated changes. This is inspired by the distinction
between exterior space and counters in Hersch et al., not their full method.
"""
import numpy as np
from optikern.scope_model import ScopePairModel


class VisibleFieldPairModel(ScopePairModel):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._visible_rows=self.left.any(axis=1)&self.right.any(axis=1)
        self._left_edge=self.left.shape[1]-1-self.left[:,::-1].argmax(axis=1)
        self._right_edge=self.right.argmax(axis=1)

    def interaction_white(self,white,x0,y0,dx):
        yy=slice(y0,y0+white.shape[0]);xx=np.arange(x0,x0+white.shape[1])[None,:]
        corridor=(self._visible_rows[yy,None]
                  &(xx>self._left_edge[yy,None])
                  &(xx<self._right_edge[yy,None]+dx))
        return white&corridor
