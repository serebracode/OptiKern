"""Read-only worker for Glyphs raster export. Run in external venv."""
import argparse,json,math
from pathlib import Path
import numpy as np
from optikern.directional_field import Config, PairModel
from optikern.strength import blend
from optikern.settings import MOVEMENT_WEIGHT


def solve(data):
    size=float(data['size']); cfg=Config(sigmas=(size/16,size/8),movement_weight=float(data.get('movement_weight',MOVEMENT_WEIGHT)))
    strength=float(data.get('strength',35)); blend(0,strength)
    cap=data['references']['cap']; lower=data['references'].get('lower',cap)
    def model(item,shifts):
        a,b=[np.asarray(m,bool) for m in item['masks']]
        return PairModel(a,b,tuple(item['band']),shifts,cfg)
    refs={'cap':model(cap,[0]).measure(0),'lower':model(lower,[0]).measure(0)}
    if any(v is None or v.energy<=1e-12 for v in refs.values()):
        raise ValueError('Invalid reference: touching or empty field')
    results=[]; shifts=range(round(-.24*size),round(.15*size)+1)
    for item in data['pairs']:
        row={'names':item['names']}
        try:
            ref=refs[item['reference']]; p=model(item,shifts); candidates=[]
            for k in shifts:
                m=p.measure(k)
                if m is None:continue
                err=abs(math.log(max(m.energy,1e-12)/ref.energy))+cfg.balance_weight*m.residual+cfg.profile_weight*sum(abs(a-b) for a,b in zip(m.vertical,ref.vertical))+cfg.clearance_weight*max(0.,1-m.clearance/min(cfg.sigmas))**2
                err+=cfg.movement_weight*abs(k)/p.height
                candidates.append((err,abs(k),k,m))
            if not candidates:raise ValueError('No safe candidate')
            err,_,k,m=min(candidates,key=lambda x:x[:3])
            raw=k*float(data['upm'])/size
            baseline=float(item.get('baseline',0))
            value=blend(raw,strength,baseline)
            # Check neighboring sampled placements, not a continuous-outline guarantee.
            pixel=value*size/float(data['upm'])
            neighbors={math.floor(pixel+1e-9),math.ceil(pixel-1e-9)}
            safe=all(d in shifts and p.measure(d) is not None for d in neighbors)
            row.update(value=round(value,2),raw_value=round(raw,2),baseline=baseline,
                       strength=strength,scaled_raster_check=safe,energy_ratio=m.energy/ref.energy,
                       clearance=m.clearance,objective=float(err),boundary=k in (shifts.start,shifts.stop-1))
        except Exception as e:row['error']=str(e)
        results.append(row)
    return {'model':{'revision':'directional-field-regularized-v1','movement_weight':cfg.movement_weight,'sigmas':cfg.sigmas,'directions':cfg.directions},'upm':data['upm'],'master':data.get('master'),'target':data.get('target'),'strength':strength,'pairs':results}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    data=json.loads(Path(a.input).read_text());Path(a.output).write_text(json.dumps(solve(data),ensure_ascii=False,indent=2))
