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
    raster_kind=data.get('raster_kind','binary')
    if raster_kind not in ('binary','coverage'):raise ValueError('Unknown raster representation')
    if data.get('verify_precision') and (raster_kind!='coverage' or data.get('coverage_samples')!=8):
        raise ValueError('Precision verification requires primary 8x coverage.')
    model_class=PairModel
    if raster_kind=='coverage':
        from optikern.coverage_field import CoveragePairModel
        model_class=CoveragePairModel
    size=float(data['size']); cfg=Config(sigmas=(size/16,size/8),movement_weight=float(data.get('movement_weight',MOVEMENT_WEIGHT)))
    strength=float(data.get('strength',35)); blend(0,strength)
    cap=data['references']['cap']; lower=data['references'].get('lower',cap)
    def model(item,shifts):
        if len(item['masks'])!=2:raise PairInputError('Expected two pair silhouettes')
        a,b=item['masks']
        return model_class(a,b,tuple(item['band']),shifts,cfg)
    refs={}
    for index,(key,item) in enumerate((('cap',cap),('lower',lower))):
        if progress:progress({'stage':'calibration','completed':index,'total':2})
        refs[key]=model(item,[0]).measure(0)
    if progress:progress({'stage':'calibration','completed':2,'total':2})
    if any(v is None or v.energy<=1e-12 for v in refs.values()):
        raise ValueError('Invalid reference: touching or empty field')
    precision_refs={}
    if raster_kind=='coverage' and data.get('verify_precision'):
        for level in ('4','16'):
            precision_refs[level]={}
            for key,reference_item in (('cap',cap),('lower',lower)):
                if level not in reference_item.get('coverage_levels',{}):raise ValueError('Missing reference coverage levels. Calculate again.')
                precision_refs[level][key]=model({**reference_item,'masks':reference_item['coverage_levels'][level]},[0]).measure(0)
                if precision_refs[level][key] is None or precision_refs[level][key].energy<=1e-12:
                    raise ValueError('Invalid reference at coverage level '+level)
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
            if raster_kind=='coverage':
                refined=p.fit_units(ref,float(data['upm'])/size,progress=(lambda e:on_search({**e,'fraction':e['fraction']/3})) if progress and data.get('verify_precision') else on_search if progress else None)
                raw=float(refined['value']);k=raw*size/float(data['upm']);m=refined['metrics'];err=refined['objective']
            else:
                k,m,err=p.fit(ref,progress=on_search if progress else None)
                raw=k*float(data['upm'])/size
            precision=None
            if raster_kind=='coverage' and data.get('verify_precision'):
                estimates={'8':raw};precision_boundary=False
                for pass_index,level in enumerate(('4','16'),1):
                    candidate=model({**item,'masks':item['coverage_levels'][level]},shifts)
                    candidate_fit=candidate.fit_units(precision_refs[level][item['reference']],float(data['upm'])/size,
                        progress=(lambda e,pass_index=pass_index:on_search({**e,'fraction':(pass_index+e['fraction'])/3})) if progress else None)
                    estimates[level]=candidate_fit['value']
                    precision_boundary|=candidate_fit['coarse_shift'] in (shifts.start,shifts.stop-1)
                from optikern.precision import sampling_review
                precision=sampling_review(estimates)
                precision['requires_review']|=precision_boundary
                row['precision']=precision
            try:baseline=float(item.get('baseline',0))
            except (ValueError,TypeError) as exc:
                raise PairInputError('Baseline must be finite') from exc
            if not math.isfinite(baseline):raise PairInputError('Baseline must be finite')
            value=quantize_kerning(blend(raw,strength,baseline))
            # Check neighboring sampled placements, not a continuous-outline guarantee.
            pixel=value*size/float(data['upm'])
            neighbors={math.floor(pixel+1e-9),math.ceil(pixel-1e-9)}
            emit({'stage':'validation','fraction':(2*len(shifts))/(2*len(shifts)+2)})
            safe=all(d in shifts and p._placement(d) is not None for d in neighbors)
            if precision is not None:safe=safe and not precision['requires_review']
            row.update(value=value,raw_value=raw,raw_shift=k,baseline=baseline,
                       strength=strength,search_stats=dict(p.search_stats),scaled_raster_check=safe,energy_ratio=m.energy/ref.energy,
                       clearance=m.clearance,white_space={'supported':getattr(p,'rhythm_supported',lambda r:False)(ref),'gap':getattr(m,'white_gap',None),'reference_gap':getattr(ref,'white_gap',None),'coverage':getattr(m,'white_coverage',None),'field_shift':p.search_stats.get('field_shift',k)},objective=float(err),boundary=(refined['coarse_shift'] if raster_kind=='coverage' else k) in (shifts.start,shifts.stop-1))
        # Expected geometry/data problems stay per-pair rows; anything else is a
        # bug and aborts the worker with its traceback.
        except (PairInputError,NoSafePlacementError) as e:row['error']=str(e)
        results.append(row)
        emit({'stage':'pair_complete','fraction':1})
    if progress:progress({'stage':'finishing','completed':total,'total':total})
    return {'model':{'revision':MODEL_REVISION,'raster_kind':raster_kind,'coverage_samples':data.get('coverage_samples') if raster_kind=='coverage' else None,'verify_precision':bool(data.get('verify_precision')),'coverage_antialias':data.get('coverage_antialias',False) if raster_kind=='coverage' else None,'local_unit_refinement':raster_kind=='coverage','white_space_weight':WHITE_SPACE_WEIGHT,'output_quantization':'nearest-font-unit-half-away-from-zero','search':'coarse-staged-plus-local-unit-refinement' if raster_kind=='coverage' else 'exact-staged-bounds-v1','movement_weight':cfg.movement_weight,'sigmas':cfg.sigmas,'directions':cfg.directions},'upm':data['upm'],'master':data.get('master'),'target':data.get('target'),'strength':strength,'pairs':results,'skipped':data.get('skipped',[]),'proof_text':data.get('proof_text')}


def rescale(data,previous,progress=None):
    """Reuse a frozen raw optimum; recheck every newly scaled placement."""
    if previous.get('model',{}).get('revision')!=MODEL_REVISION:
        raise ValueError('Model changed. Calculate again before changing Strength.')
    raster_kind=data.get('raster_kind','binary')
    if previous['model'].get('raster_kind','binary')!=raster_kind or previous['model'].get('verify_precision',False)!=bool(data.get('verify_precision')):raise ValueError('Raster verification changed. Calculate again.')
    if raster_kind=='coverage' and (previous['model'].get('coverage_samples')!=data.get('coverage_samples') or previous['model'].get('coverage_antialias',False)!=data.get('coverage_antialias',False)):
        raise ValueError('Coverage sampling changed. Calculate again.')
    model_class=PairModel
    if raster_kind=='coverage':
        from optikern.coverage_field import CoveragePairModel
        model_class=CoveragePairModel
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
            raw=float(row['raw_value']) if raster_kind=='coverage' else int(row['raw_shift'])*upm/size
            value=quantize_kerning(blend(raw,strength,row['baseline']))
            pixel=value*size/upm
            neighbors={math.floor(pixel+1e-9),math.ceil(pixel-1e-9)}
            model=model_class(*item['masks'],tuple(item['band']),shifts,cfg)
            safe=all(d in shifts and model._placement(d) is not None for d in neighbors)
            if row.get('precision',{}).get('requires_review'):safe=False
            row.update(value=value,strength=strength,scaled_raster_check=safe)
        rows.append(row)
        if progress:progress({'stage':'pair_complete','pair_index':index,'pair_total':total,'fraction':1,'names':item['names']})
    return {**previous,'strength':strength,'pairs':rows}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
    data=json.loads(Path(a.input).read_text());emit=ProgressEmitter(sys.stdout)
    Path(a.output).write_text(json.dumps(solve(data,progress=emit),ensure_ascii=False,indent=2))
    emit({'stage':'complete','completed':len(data['pairs']),'total':len(data['pairs'])})
