"""Research model of visible side space, inspired by Hersch et al. (1995).

Not a reproduction of their complete rasterizer or a validated vision law.
Only exterior envelopes enter this descriptor; full masks still guard safety.
"""
import math
import numpy as np


def perceived_space(left,right,band,depth=.15,geometry="hull"):
    """Return normalized gap, coverage; translation adds dx/body_height.

    Fill side concavities with a 45-degree envelope, then bound visible depth
    relative to body height. Reflection swaps the left/right construction.
    No glyph names, kerning tables, or case-specific pair exceptions are used.
    """
    if geometry not in ('hull','global'):raise ValueError('Unknown geometry')
    if not math.isfinite(depth) or depth<=0:raise ValueError('Positive finite depth required')
    a,b=np.asarray(left,bool),np.asarray(right,bool)
    if a.ndim!=2 or a.shape!=b.shape:raise ValueError('Registered 2D masks required')
    top,bottom=band
    if not (0<=top<bottom<=len(a)):raise ValueError('Invalid body band')
    a,b=a[top:bottom],b[top:bottom];height=bottom-top
    av,bv=a.any(1),b.any(1)
    coverage=float((av&bv).mean())
    if not av.any() or not bv.any():return 0.,0.
    rows=np.arange(height)
    r=a.shape[1]-1-a[:,::-1].argmax(1);l=b.argmax(1)
    # Missing rows are linearly continued only inside this descriptor. Their
    # confidence remains accounted for by coverage; no synthetic ink is made.
    r=np.interp(rows,rows[av],r[av]);l=np.interp(rows,rows[bv],l[bv])
    def visible(profile):
        profile=profile.copy()
        for i in range(1,len(profile)):profile[i]=max(profile[i],profile[i-1]-1)
        for i in range(len(profile)-2,-1,-1):profile[i]=max(profile[i],profile[i+1]-1)
        if geometry=='global':return np.maximum(profile,profile.max()-depth*height)
        # A concavity is measured against a chord/hull, not the global side
        # extremum: clipping against the latter destroys genuine diagonals.
        hull=[]
        for i,value in enumerate(profile):
            while len(hull)>=2:
                x0,y0=hull[-2];x1,y1=hull[-1]
                if (y1-y0)/(x1-x0)>(value-y1)/(i-x1):break
                hull.pop()
            hull.append((i,value))
        ceiling=np.interp(rows,[v[0] for v in hull],[v[1] for v in hull])
        return np.maximum(profile,ceiling-depth*height)
    r=visible(r);l=-visible(-l)
    return float((l-r-1).mean()/height),coverage
