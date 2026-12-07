"""Class-representative scope solver. Child processes never access Glyphs."""
import argparse,json,math,os,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from optikern.scope import class_plan,group_safe_shift,glyph_envelopes
from optikern.directional_field import Config,PairInputError,NoSafePlacementError
from optikern.white_space import WhiteSpacePairModel as PairModel
from optikern.settings import MOVEMENT_WEIGHT,WHITE_SPACE_WEIGHT,MODEL_REVISION
from optikern.strength import blend,quantize_kerning
from optikern.progress import ProgressEmitter

_STATE={}


def pair_item(glyphs,a,b,size):
    first,second=glyphs[a],glyphs[b];offset=first['advance']
    x0=min(first['x'],second['x']+offset);x1=max(first['x']+len(first['mask'][0]),second['x']+offset+len(second['mask'][0]))
    top=max(round(.7*size)+2,first['top'],second['top'])
    bottom=min(-2,first['top']-len(first['mask']),second['top']-len(second['mask']))
    if (x1-x0)*(top-bottom)>250000:raise PairInputError('Pair raster too large')
    masks=[]
    for g,advance in ((first,0),(second,offset)):
        a=np.asarray(g['mask'],bool);canvas=np.zeros((top-bottom,x1-x0),bool)
        yy=top-g['top'];xx=g['x']+advance-x0
        canvas[yy:yy+len(a),xx:xx+a.shape[1]]=a;masks.append(canvas)
    return masks,(top-round(.7*size),top)


def initialize(data):
    global _STATE
    size=data['size'];cfg=Config(sigmas=(size/16,size/8),movement_weight=MOVEMENT_WEIGHT)
    refs={}
    for kind,name in data['references'].items():
        masks,band=pair_item(data['glyphs'],name,name,size)
        refs[kind]=PairModel(*masks,band,[0],cfg).measure(0)
        if refs[kind] is None or refs[kind].energy<=1e-12:raise ValueError('Invalid spacing reference: '+name)
    _STATE={'data':data,'cfg':cfg,'refs':refs,'plan':data.get('class_plan'),
            'envelopes':glyph_envelopes({n:data['glyphs'][n] for n in data['scope_names']})}


def update_row(row,strength,data):
    row=dict(row)
    if 'error' not in row:
        value=quantize_kerning(blend(row['raw_shift']*data['upm']/data['size'],strength))
        pixel=value*data['size']/data['upm']
        row.update(value=value,strength=strength,scaled_raster_check=math.floor(pixel+1e-9)>=row['minimum_shift'])
    row.pop('force_zero',None)
    return row


def fit_member(ra,lb,minimum):
    data=_STATE['data'];size=data['size'];upm=data['upm']
    shifts=range(round(-.24*size),round(.15*size)+1)
    row={'names':[ra,lb],'minimum_shift':minimum}
    try:
        masks,band=pair_item(data['glyphs'],ra,lb,size)
        model=PairModel(*masks,band,shifts,_STATE['cfg'])
        kind='lower' if data['glyphs'][ra]['lower'] and data['glyphs'][lb]['lower'] else 'cap'
        reference=_STATE['refs'][kind]
        k,metrics,objective=model.fit(reference)
        row.update(raw_shift=k,raw_value=k*upm/size,boundary=k in (shifts.start,shifts.stop-1),objective=objective,
                   white_space={'supported':model.rhythm_supported(reference),'gap':metrics.white_gap,
                                'reference_gap':reference.white_gap,'coverage':metrics.white_coverage,
                                'field_shift':model.search_stats.get('field_shift',k)})
        row=update_row(row,data['strength'],data)
    except (PairInputError,NoSafePlacementError) as exc:row['error']=str(exc)
    return row


def member_minimum(a,b):
    return group_safe_shift(_STATE['envelopes'][a]['right'],_STATE['envelopes'][b]['left'])


def exceptions_for(row,right,left,cache):
    if row.get('error') or row.get('boundary') or not row.get('scaled_raster_check') or not row['value']:return []
    data=_STATE['data'];pixel=row['value']*data['size']/data['upm']
    if math.floor(pixel+1e-9)>=row['group_minimum_shift']:return []
    result=[]
    for a in _STATE['plan']['right'][right]['members']:
        for b in _STATE['plan']['left'][left]['members']:
            minimum=member_minimum(a,b)
            if math.floor(pixel+1e-9)>=minimum:continue
            key=a+'\0'+b
            candidate=update_row(cache[key],data['strength'],data) if key in cache else fit_member(a,b,minimum)
            cache[key]=dict(candidate)
            candidate.update(exception=True,class_keys=[a,b])
            if candidate.get('error') or candidate.get('boundary') or not candidate.get('scaled_raster_check'):
                candidate.update(force_zero=True,value=0)
            result.append(candidate)
    return result


def solve_pair(task):
    right,left,ra,lb,minimum=task;cache={}
    row=fit_member(ra,lb,member_minimum(ra,lb))
    row.update(class_keys=['@MMK_L_'+right,'@MMK_R_'+left],group_minimum_shift=minimum)
    return row,exceptions_for(row,right,left,cache),cache


def solve_scope(data,progress=None,workers=None):
    previous=data.get('rescale_report')
    if previous:
        if previous.get('kernel_revision')!=MODEL_REVISION:
            raise ValueError('Model changed. Calculate again before changing Strength.')
        plan=previous['classes'];initialize({**data,'class_plan':plan})
        rows=[];cache=dict(previous.get('member_results',{}));blend(0,data['strength'])
        bases=[r for r in previous['pairs'] if not r.get('exception')]
        for index,old in enumerate(bases):
            row=update_row(old,data['strength'],data);right,left=row['class_keys']
            rows.append(row)
            rows.extend(exceptions_for(row,right[len('@MMK_L_'):],left[len('@MMK_R_'):],cache))
            if progress:progress({'stage':'validation','completed':index+1,'total':len(bases)+1})
        return {**previous,'strength':data['strength'],'pairs':rows,'member_results':cache}
    selected={n:data['glyphs'][n] for n in data['scope_names']}
    if progress:progress({'stage':'inventory','completed':0,'total':1})
    plan=class_plan(selected,prefix=data.get('prefix','OK_'))
    if progress:progress({'stage':'inventory','completed':1,'total':1})
    tasks=((r,l,a['representative'],b['representative'],group_safe_shift(a,b))
           for r,a in plan['right'].items() for l,b in plan['left'].items())
    rows=[];total=plan['pairs'];cache={};worker_data={**data,'class_plan':plan}
    count=workers or min(8,max(1,(os.cpu_count() or 2)-1))
    def collect(results):
        for index,(row,exceptions,computed) in enumerate(results):
            rows.append(row);rows.extend(exceptions);cache.update(computed)
            if progress:progress({'stage':'interaction','completed':index+1,'total':total+1})
    if count==1:
        initialize(worker_data);collect(map(solve_pair,tasks))
    else:
        with ProcessPoolExecutor(max_workers=count,initializer=initialize,initargs=(worker_data,)) as pool:
            collect(pool.map(solve_pair,tasks,chunksize=8))
    for side in ('left','right'):
        for group in plan[side].values():group.pop('envelope',None)
    return {'classes':plan,'pairs':rows,'member_results':cache,'whole_font':True,'upm':data['upm'],'size':data['size'],'strength':data['strength'],
            'target':data['target'],'skipped':data.get('skipped',[]),'model':'class-representative-v3','kernel_revision':MODEL_REVISION,'white_space_weight':WHITE_SPACE_WEIGHT,'output_quantization':'nearest-font-unit-half-away-from-zero',
            'limits':['Class values are representative estimates, not proven full-field equivalences.',
                      'Full outlines guard all members; unsafe inherited values trigger individual fits or explicit zero exceptions.',
                      'LTR unshaped glyphs only; visual quality requires review.']}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('input');parser.add_argument('output');args=parser.parse_args()
    for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
    data=json.loads(Path(args.input).read_text());emit=ProgressEmitter(sys.stdout)
    report=solve_scope(data,emit)
    Path(args.output).write_text(json.dumps(report,ensure_ascii=False,allow_nan=False))
    emit({'stage':'complete','completed':1,'total':1})
