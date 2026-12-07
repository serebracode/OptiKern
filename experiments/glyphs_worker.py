"""Read-only worker for Glyphs raster export. Run in external venv."""
import argparse,json,math,sys
from pathlib import Path
from optikern.directional_field import Config, PairInputError, NoSafePlacementError
from optikern.strength import blend,quantize_kerning
from optikern.white_space import WhiteSpacePairModel as PairModel
from optikern.settings import MOVEMENT_WEIGHT,WHITE_SPACE_WEIGHT,MODEL_REVISION
from optikern.progress import ProgressEmitter


def solve(data, progress=None):
    if 'rescale_report' in data:
        return rescale(data,data['rescale_report'],progress)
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
            value=quantize_kerning(blend(raw,strength,baseline))
            # Check neighboring sampled placements, not a continuous-outline guarantee.
            pixel=value*size/float(data['upm'])
            neighbors={math.floor(pixel+1e-9),math.ceil(pixel-1e-9)}
            emit({'stage':'validation','fraction':(2*len(shifts))/(2*len(shifts)+2)})
            safe=all(d in shifts and p.measure(d) is not None for d in neighbors)
            row.update(value=value,raw_value=round(raw,2),raw_shift=k,baseline=baseline,
                       strength=strength,search_stats=dict(p.search_stats),scaled_raster_check=safe,energy_ratio=m.energy/ref.energy,
                       clearance=m.clearance,white_space={'supported':p.rhythm_supported(ref),'gap':m.white_gap,'reference_gap':ref.white_gap,'coverage':m.white_coverage,'field_shift':p.search_stats.get('field_shift',k)},objective=float(err),boundary=k in (shifts.start,shifts.stop-1))
        # Expected geometry/data problems stay per-pair rows; anything else is a
        # bug and aborts the worker with its traceback.
        except (PairInputError,NoSafePlacementError) as e:row['error']=str(e)
        results.append(row)
        emit({'stage':'pair_complete','fraction':1})
    if progress:progress({'stage':'finishing','completed':total,'total':total})
    return {'model':{'revision':MODEL_REVISION,'white_space_weight':WHITE_SPACE_WEIGHT,'output_quantization':'nearest-font-unit-half-away-from-zero','search':'exact-staged-bounds-v1','movement_weight':cfg.movement_weight,'sigmas':cfg.sigmas,'directions':cfg.directions},'upm':data['upm'],'master':data.get('master'),'target':data.get('target'),'strength':strength,'pairs':results,'skipped':data.get('skipped',[]),'proof_text':data.get('proof_text')}


def rescale(data,previous,progress=None):
    """Reuse a frozen raw optimum; recheck every newly scaled placement."""
    if previous.get('model',{}).get('revision')!=MODEL_REVISION:
        raise ValueError('Model changed. Calculate again before changing Strength.')
    size=float(data['size']);upm=float(data['upm']);strength=float(data['strength'])
    blend(0,strength)
    cfg=Config(sigmas=(size/16,size/8),movement_weight=float(data.get('movement_weight',MOVEMENT_WEIGHT)))
    shifts=range(round(-.24*size),round(.15*size)+1)
    if len(data['pairs'])!=len(previous['pairs']):raise ValueError('Cached pair count changed')
    rows=[];total=len(data['pairs'])
    for index,(item,old) in enumerate(zip(data['pairs'],previous['pairs'])):
        if item['names']!=old['names']:raise ValueError('Cached pair identity changed')
        if progress:progress({'stage':'validation','pair_index':index,'pair_total':total,'fraction':0,'names':item['names']})
        row=dict(old)
        if 'error' not in row:
            raw=int(row['raw_shift'])*upm/size
            value=quantize_kerning(blend(raw,strength,row['baseline']))
            pixel=value*size/upm
            neighbors={math.floor(pixel+1e-9),math.ceil(pixel-1e-9)}
            model=PairModel(*item['masks'],tuple(item['band']),shifts,cfg)
            safe=all(d in shifts and model.measure(d) is not None for d in neighbors)
            row.update(value=value,strength=strength,scaled_raster_check=safe)
        rows.append(row)
        if progress:progress({'stage':'pair_complete','pair_index':index,'pair_total':total,'fraction':1,'names':item['names']})
    return {**previous,'strength':strength,'pairs':rows}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    data=json.loads(Path(a.input).read_text());emit=ProgressEmitter(sys.stdout)
    Path(a.output).write_text(json.dumps(solve(data,progress=emit),ensure_ascii=False,indent=2))
    emit({'stage':'complete','completed':len(data['pairs']),'total':len(data['pairs'])})
