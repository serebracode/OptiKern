"""Read-only worker for Glyphs raster export. Run in external venv."""
import argparse,json,math,sys
from pathlib import Path
from optikern.directional_field import Config, PairModel, PairInputError, NoSafePlacementError
from optikern.strength import blend
from optikern.settings import MOVEMENT_WEIGHT
from optikern.progress import ProgressEmitter


def solve(data, progress=None):
    size=float(data['size']); cfg=Config(sigmas=(size/16,size/8),movement_weight=float(data.get('movement_weight',MOVEMENT_WEIGHT)))
    strength=float(data.get('strength',35)); blend(0,strength)
    cap=data['references']['cap']; lower=data['references'].get('lower',cap)
    def model(item,shifts):
        if len(item['masks'])!=2:raise PairInputError('Expected two pair silhouettes')
        a,b=item['masks']
        return PairModel(a,b,tuple(item['band']),shifts,cfg)
    refs={}
    for index,(key,item) in enumerate((('cap',cap),('lower',lower))):
        if progress:progress({'stage':'calibration','completed':index,'total':2})
        refs[key]=model(item,[0]).measure(0)
    if progress:progress({'stage':'calibration','completed':2,'total':2})
    if any(v is None or v.energy<=1e-12 for v in refs.values()):
        raise ValueError('Invalid reference: touching or empty field')
    results=[]; shifts=range(round(-.24*size),round(.15*size)+1)
    total=len(data['pairs'])
    for index,item in enumerate(data['pairs']):
        def emit(event):
            if progress:progress({**event,'pair_index':index,'pair_total':total,'pair_work_total':2*len(shifts)+2,'names':item['names']})
        emit({'stage':'pair_start','fraction':0})
        row={'names':item['names']}
        try:
            if item['reference'] not in refs:raise PairInputError('Unknown reference: '+str(item['reference']))
            ref=refs[item['reference']]; p=model(item,shifts)
            def on_search(event):
                emit({**event,'fraction':event['fraction']*(2*len(shifts))/(2*len(shifts)+2)})
            k,m,err=p.fit(ref,progress=on_search if progress else None)
            raw=k*float(data['upm'])/size
            try:baseline=float(item.get('baseline',0))
            except (ValueError,TypeError) as exc:
                raise PairInputError('Baseline must be finite') from exc
            if not math.isfinite(baseline):raise PairInputError('Baseline must be finite')
            value=blend(raw,strength,baseline)
            # Check neighboring sampled placements, not a continuous-outline guarantee.
            pixel=value*size/float(data['upm'])
            neighbors={math.floor(pixel+1e-9),math.ceil(pixel-1e-9)}
            emit({'stage':'validation','fraction':(2*len(shifts))/(2*len(shifts)+2)})
            safe=all(d in shifts and p.measure(d) is not None for d in neighbors)
            row.update(value=round(value,2),raw_value=round(raw,2),baseline=baseline,
                       strength=strength,search_stats=dict(p.search_stats),scaled_raster_check=safe,energy_ratio=m.energy/ref.energy,
                       clearance=m.clearance,objective=float(err),boundary=k in (shifts.start,shifts.stop-1))
        # Expected geometry/data problems stay per-pair rows; anything else is a
        # bug and aborts the worker with its traceback.
        except (PairInputError,NoSafePlacementError) as e:row['error']=str(e)
        results.append(row)
        emit({'stage':'pair_complete','fraction':1})
    if progress:progress({'stage':'finishing','completed':total,'total':total})
    return {'model':{'revision':'directional-field-regularized-v1','search':'exact-staged-bounds-v1','movement_weight':cfg.movement_weight,'sigmas':cfg.sigmas,'directions':cfg.directions},'upm':data['upm'],'master':data.get('master'),'target':data.get('target'),'strength':strength,'pairs':results,'skipped':data.get('skipped',[])}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    data=json.loads(Path(a.input).read_text());emit=ProgressEmitter(sys.stdout)
    Path(a.output).write_text(json.dumps(solve(data,progress=emit),ensure_ascii=False,indent=2))
    emit({'stage':'complete','completed':len(data['pairs']),'total':len(data['pairs'])})
