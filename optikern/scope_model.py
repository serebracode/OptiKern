"""Exact orientation mixing reuse within a pair; no search-grid approximation."""
import numpy as np
from optikern.directional_field import PairModel,_field,_shift,Metrics


class ScopePairModel(PairModel):
    def _interaction(self,dx):
        placement=self._placement(dx)
        if placement is None:return None
        right,clearance=placement
        if self.a is None:
            self.a=_field(self.left,self.cfg,self.normals)
            self.b=_field(self.right,self.cfg,self.normals)
            # A fixed channel matrix commutes with spatial translation.
            self._weighted_a=[np.einsum('ij,jyx->iyx',self.weights,a,optimize=True) for a in self.a]
            self._weighted_b=[np.einsum('ij,jyx->iyx',self.weights,b,optimize=True) for b in self.b]
        white=~(self.left|right);energy=0.;raw=0.;vertical=np.zeros(3)
        zones=np.digitize(np.arange(white.shape[0]),self.splits);parts=[]
        for sigma,a,b0,wb0 in zip(self.cfg.sigmas,self.a,self.b,self._weighted_b):
            b=_shift(b0,dx)
            ca=a*_shift(wb0,dx)*white
            m=ca.sum(axis=0);norm=self.height*sigma*len(self.cfg.sigmas)
            raw+=m.sum()/norm;attention=np.sqrt(m).sum()
            energy+=(m.sum()/attention if attention>1e-12 else 0.)/len(self.cfg.sigmas)
            vertical+=np.bincount(zones,weights=m.sum(axis=1)/norm,minlength=3)
            parts.append((a,b,ca,norm))
        if raw<=1e-12:return (0.,0.,np.zeros(3),clearance,white,[])
        return (float(energy),float(raw),vertical/raw,clearance,white,parts)

    def _complete(self,partial):
        energy,raw,vertical,clearance,white,parts=partial
        if raw<=1e-12:return Metrics(0.,0.,(0.,)*3,(0.,)*self.cfg.directions,clearance)
        imbalance=0.;orientations=np.zeros(self.cfg.directions)
        for (a,b,ca,norm),wa in zip(parts,self._weighted_a):
            cb=b*wa*white
            net=np.einsum('ic,iyx->cyx',self.normals,ca+cb,optimize=True)
            imbalance+=np.hypot(net[0],net[1]).sum()/(2*norm)
            orientations+=(ca+cb).sum(axis=(1,2))/(2*norm)
        return Metrics(energy,float(imbalance/raw),tuple(vertical),tuple(orientations/raw),clearance)
