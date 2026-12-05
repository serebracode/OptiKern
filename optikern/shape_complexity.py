"""Experimental multiscale geometry; no glyph names or typographic zones."""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, convolve, label
from skimage.morphology import skeletonize


@dataclass(frozen=True)
class ShapeMaps:
    curvature: np.ndarray
    density: np.ndarray
    disorder: np.ndarray
    width: np.ndarray
    junction: np.ndarray
    skeleton: np.ndarray
    endpoints: int
    junction_regions: int


def _mask(mask):
    a = np.asarray(mask, dtype=bool)
    if a.ndim != 2 or not a.any() or min(a.shape) < 3:
        raise ValueError('Expected nonempty 2D silhouette')
    return a


def describe(mask, scale):
    """Scale in pixels; maps of same size as input. Width is a skeleton proxy."""
    ink = _mask(mask)
    if not np.isfinite(scale) or scale < 1:
        raise ValueError('Expected finite scale >= 1 pixel')
    pad = int(np.ceil(4*scale))+3
    a = np.pad(ink, pad)
    inside = distance_transform_edt(a)
    signed = gaussian_filter(distance_transform_edt(~a)-inside, scale)
    gy, gx = np.gradient(signed)
    mag = np.maximum(np.hypot(gx, gy), 1e-12)
    nx, ny = gx/mag, gy/mag
    curvature = scale*np.abs(np.gradient(nx, axis=1)+np.gradient(ny, axis=0))
    # Normalized orientation disorder from the local structure tensor of ink.
    dy, dx = np.gradient(gaussian_filter(a.astype(float), max(.8,scale/2)))
    xx, xy, yy = [gaussian_filter(v, scale) for v in (dx*dx,dx*dy,dy*dy)]
    trace = xx+yy
    coherence = np.divide(np.hypot(xx-yy,2*xy),trace,
                          out=np.ones_like(trace),where=trace>1e-12)
    skeleton = skeletonize(a)
    kernel = np.ones((3,3),int); kernel[1,1]=0
    degree = convolve(skeleton.astype(int),kernel,mode='constant')
    nodes = skeleton & (degree>=3)
    _, regions = label(nodes,np.ones((3,3),int))
    # Nearest skeleton radius propagated to the rest of the silhouette.
    indices = distance_transform_edt(~skeleton,return_distances=False,return_indices=True)
    width = np.where(a,2*inside[tuple(indices)],0.)
    junction = gaussian_filter(nodes.astype(float),scale)
    crop = np.s_[pad:-pad,pad:-pad]
    return ShapeMaps(curvature[crop],gaussian_filter(a.astype(float),scale)[crop],
                     np.clip(1-coherence[crop],0,1),width[crop],junction[crop],
                     skeleton[crop],int(np.count_nonzero(skeleton & (degree==1))),int(regions))


def gap_samples(left,right,reach,tolerance=0.75,min_opposition=0.5):
    """Two-owner distance bisector samples in white, bounded by reach.

    This is not a full medial axis or a visibility-aware negative-space model.
    Width is center-to-center raster distance, not outline clearance.
    """
    a,b = _mask(left),_mask(right)
    if a.shape!=b.shape or np.any(a&b):
        raise ValueError('Require disjoint registered silhouettes')
    if not np.isfinite(reach) or reach<=0 or not np.isfinite(tolerance) or tolerance<=0 or not 0<=min_opposition<=1:
        raise ValueError('Invalid gap parameters')
    da,ia=distance_transform_edt(~a,return_indices=True)
    db,ib=distance_transform_edt(~b,return_indices=True)
    yy,xx=np.indices(a.shape)
    dot=((ia[0]-yy)*(ib[0]-yy)+(ia[1]-xx)*(ib[1]-xx))/np.maximum(da*db,1e-12)
    opposition=(1-np.clip(dot,-1,1))/2
    valid=~(a|b)&(da<=reach)&(db<=reach)&(np.abs(da-db)<=tolerance)&(opposition>=min_opposition)
    return {'mask':valid,'width':(da+db)[valid], 'opposition':opposition[valid],
            'left_indices':ia[:,valid], 'right_indices':ib[:,valid]}


def gap_signature(left,right,reach,scales=(2.,4.)):
    """Continuous negative-space statistics; no assumed complexity penalty."""
    scales=tuple(scales)
    if not scales or not np.isfinite(reach) or reach<=0:
        raise ValueError('Require positive reach and at least one scale')
    # Preserve exterior space even for tightly cropped source masks.
    pad=int(np.ceil(reach))+2
    a,b=np.pad(_mask(left),pad),np.pad(_mask(right),pad)
    s=gap_samples(a,b,reach)
    w=s['opposition']; width=s['width']
    if not len(w):
        return None
    mean=lambda x: float(np.average(x,weights=w))
    mu=mean(width)
    result={'width':mu/reach,'width_variation':float(np.sqrt(mean((width-mu)**2))/mu),
            'opposition':float(w.mean()),'samples':len(w),'scales':[]}
    for scale in scales:
        maps=[describe(a,scale),describe(b,scale)]
        li,ri=tuple(s['left_indices']),tuple(s['right_indices'])
        item={'scale':float(scale)}
        for name in ('curvature','density','disorder','width','junction'):
            x,y=getattr(maps[0],name)[li],getattr(maps[1],name)[ri]
            item[name]=mean((x+y)/2)/(scale if name=='width' else 1)
            item[name+'_contrast']=mean(np.abs(x-y))/(scale if name=='width' else 1)
        result['scales'].append(item)
    return result


def gap_loss(candidate, reference, weights):
    """Explicit, nonnegative feature weights; no universal perceptual priors."""
    if candidate is None or reference is None or not weights:
        raise ValueError('Require signatures and explicit weights')
    if not any(w>0 for w in weights.values()) or any(not np.isfinite(w) or w<0 for w in weights.values()):
        raise ValueError('Require finite nonnegative weights, at least one positive')
    if [v['scale'] for v in candidate['scales']] != [v['scale'] for v in reference['scales']]:
        raise ValueError('Reference scales must match')
    loss=0.
    for key, weight in weights.items():
        if key in ('width','width_variation','opposition'):
            loss+=weight*abs(candidate[key]-reference[key])
        elif key in reference['scales'][0] and key!='scale':
            loss+=weight*np.mean([abs(a[key]-b[key]) for a,b in zip(candidate['scales'],reference['scales'])])
        else:
            raise ValueError('Unknown feature: '+key)
    return float(loss)
