"""Finite-support interaction crops and lazy channel products, on the same grid."""
import math
import numpy as np
from optikern.directional_field import PairModel,_field,Metrics


class ScopePairModel(PairModel):
    def interaction_white(self,white,x0,y0,dx):
        """Interaction-domain hook; the default preserves the complete field."""
        return white

    def build_fields(self):
        return _field(self.left,self.cfg,self.normals),_field(self.right,self.cfg,self.normals)

    def _support_box(self,mask):
        yy,xx=np.where(mask)
        halo=math.ceil(4*max(self.cfg.sigmas)*(self.cfg.normal_spread if self.cfg.directional else 1.0))+6
        return (max(0,int(yy.min())-halo),min(mask.shape[0],int(yy.max())+1+halo),
                max(0,int(xx.min())-halo),min(mask.shape[1],int(xx.max())+1+halo))

    def _interaction(self,dx):
        placement=self._placement(dx)
        if placement is None:return None
        right,clearance=placement
        if self.a is None:
            self.a,self.b=self.build_fields()
            self._weighted_a=[np.einsum('ij,jyx->iyx',self.weights,a,optimize=True) for a in self.a]
            self._weighted_b=[np.einsum('ij,jyx->iyx',self.weights,b,optimize=True) for b in self.b]
            self._a_box=self._support_box(self.left);self._b_box=self._support_box(self.right)
        ay0,ay1,ax0,ax1=self._a_box;by0,by1,bx0,bx1=self._b_box
        y0=max(ay0,by0);y1=min(ay1,by1)
        x0=max(ax0,bx0+dx,0);x1=min(ax1,bx1+dx,self.left.shape[1])
        if y1<=y0 or x1<=x0:return (0.,0.,np.zeros(3),clearance,None,[])
        white=~(self.left[y0:y1,x0:x1]|right[y0:y1,x0:x1])
        white=self.interaction_white(white,x0,y0,dx)
        energy=0.;raw=0.;vertical=np.zeros(3)
        zones=np.digitize(np.arange(y0,y1),self.splits);parts=[]
        for sigma,a0,b0,wa0,wb0 in zip(self.cfg.sigmas,self.a,self.b,self._weighted_a,self._weighted_b):
            a=a0[:,y0:y1,x0:x1];b=b0[:,y0:y1,x0-dx:x1-dx]
            wa=wa0[:,y0:y1,x0:x1];wb=wb0[:,y0:y1,x0-dx:x1-dx]
            # Outside this rectangle at least one full local field is exactly
            # zero by _field's finite canvas, including its Gaussian/FFT halo.
            # No numerical threshold or outline detail is discarded.
            m=np.einsum('iyx,iyx->yx',a,wb,optimize=False)*white
            norm=self.height*sigma*len(self.cfg.sigmas)
            raw+=m.sum()/norm;attention=np.sqrt(m).sum()
            energy+=(m.sum()/attention if attention>1e-12 else 0.)/len(self.cfg.sigmas)
            vertical+=np.bincount(zones,weights=m.sum(axis=1)/norm,minlength=3)
            # Eight-channel products are needed only if refinement survives.
            parts.append((a,b,wa,wb,norm))
        if raw<=1e-12:return (0.,0.,np.zeros(3),clearance,white,[])
        return (float(energy),float(raw),vertical/raw,clearance,white,parts)

    def _complete(self,partial):
        energy,raw,vertical,clearance,white,parts=partial
        if raw<=1e-12:return Metrics(0.,0.,(0.,)*3,(0.,)*self.cfg.directions,clearance)
        imbalance=0.;orientations=np.zeros(self.cfg.directions)
        for a,b,wa,wb,norm in parts:
            ca=a*wb*white;cb=b*wa*white
            net=np.einsum('ic,iyx->cyx',self.normals,ca+cb,optimize=True)
            imbalance+=np.hypot(net[0],net[1]).sum()/(2*norm)
            orientations+=(ca+cb).sum(axis=(1,2))/(2*norm)
        return Metrics(energy,float(imbalance/raw),tuple(vertical),tuple(orientations/raw),clearance)
