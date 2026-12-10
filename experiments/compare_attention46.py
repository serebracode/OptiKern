"""Matched 46-font comparison of the three research attention operators."""
import json,statistics
from collections import defaultdict
from pathlib import Path
from optikern.strength import quantize_kerning

ROOT=Path(__file__).resolve().parents[1]/'docs/research'
INPUTS={
    'equidistant':'equidistant-attention46.json',
    'joint':'opposing-gradient46.json',
    'gradient':'gradient-only46.json',
}
STRENGTHS=(35,89,100)
REFERENCES={'HH','nn','НН'}


def script(pair):
    if any('\u0400'<=c<='\u052f' for c in pair):return 'Cyrillic'
    if all(ord(c)<128 for c in pair):return 'ASCII Latin'
    return 'other'


def main():
    reports={key:json.loads((ROOT/name).read_text()) for key,name in INPUTS.items()}
    source={key:{(font['name'],row['pair']):(font,row) for font in report['fonts'] for row in font['rows']}
            for key,report in reports.items()}
    inventories=[set(table) for table in source.values()]
    if any(table!=inventories[0] for table in inventories[1:]):raise ValueError('Pair inventories differ')
    for cell in inventories[0]:
        observations=[source[key][cell] for key in INPUTS]
        if any((f['family'],f['mode'],f['upm'],r['author'],r['old']) !=
               (observations[0][0]['family'],observations[0][0]['mode'],observations[0][0]['upm'],observations[0][1]['author'],observations[0][1]['old'])
               for f,r in observations[1:]):raise ValueError('Baseline mismatch: '+str(cell))
    eligible=[]
    for cell in sorted(inventories[0]):
        font,row=source['equidistant'][cell]
        if font['mode']=='proportional' and row['pair'] not in REFERENCES:
            eligible.append((cell,font,row))
    result={'font_count':len(reports['equidistant']['fonts']),'matched_rows':len(inventories[0]),
            'eligible_rows':len(eligible),'family_count':len({f['family'] for _,f,_ in eligible}),
            'source_reports':INPUTS,'strengths':{},'limits':[
                'Existing development corpus and authored kerning proxy, not independent perceptual validation.',
                'Cyrillic identification uses pair code points; no shaping or native editing-window review.',
                'Monospaced samples excluded from author-error scoring.']}
    for strength in STRENGTHS:
        summary={}
        for variant in ('baseline',*INPUTS):
            errors=[];by_family=defaultdict(list);by_script=defaultdict(list);by_font=defaultdict(list)
            boundary=0
            for cell,font,row in eligible:
                record=row['old'] if variant=='baseline' else source[variant][cell][1]['new']
                correction=quantize_kerning(record['raw']*font['upm']/1000*strength/100)
                error=abs(correction*1000/font['upm']-row['author'])
                errors.append(error);by_family[font['family']].append(error)
                by_script[script(row['pair'])].append(error);by_font[font['name']].append(error)
                boundary+=bool(record['boundary'])
            summary[variant]={'pooled_mae':statistics.mean(errors),
                'family_balanced_mae':statistics.mean(statistics.mean(v) for v in by_family.values()),
                'boundary_rows':boundary,
                'scripts':{key:{'rows':len(v),'mae':statistics.mean(v)} for key,v in sorted(by_script.items())},
                'families':{key:{'rows':len(v),'mae':statistics.mean(v)} for key,v in sorted(by_family.items())},
                'fonts':{key:{'rows':len(v),'mae':statistics.mean(v)} for key,v in sorted(by_font.items())}}
        baseline=summary['baseline']['families']
        for variant in INPUTS:
            compared=summary[variant]['families']
            summary[variant]['families_better']=sum(compared[k]['mae']<v['mae'] for k,v in baseline.items())
            summary[variant]['families_worse']=sum(compared[k]['mae']>v['mae'] for k,v in baseline.items())
            summary[variant]['worst_family_regression']=max(
                ({'family':k,'delta_mae':compared[k]['mae']-v['mae']} for k,v in baseline.items()),
                key=lambda x:x['delta_mae'])
        result['strengths'][str(strength)]=summary
    (ROOT/'attention46-comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    for strength,summary in result['strengths'].items():
        print(strength,[(k,round(v['pooled_mae'],2),round(v['family_balanced_mae'],2),v.get('families_better'))
                        for k,v in summary.items()])


if __name__=='__main__':main()
