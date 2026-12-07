"""Family-held-out comparison of a research descriptor, with zero as a candidate."""
import argparse,json,statistics
from pathlib import Path


def evaluate(data):
    fonts=[f for f in data['fonts'] if f['mode']=='proportional']
    weights=list(data['strengths']['35'])
    def error(font,w,strength):
        rows=[r for r in font['rows'] if not r['control']]
        return statistics.mean(abs(r['predictions'][w]['raw']*strength/100-r['native']) for r in rows)
    def objective(fs,w):
        families=sorted({f['family'] for f in fs})
        return statistics.mean(statistics.mean(error(f,w,s) for f in fs if f['family']==family for s in (35,89,100)) for family in families)
    folds=[]
    for family in sorted({f['family'] for f in fonts}):
        train=[f for f in fonts if f['family']!=family];test=[f for f in fonts if f['family']==family]
        selected=min(weights,key=lambda w:(objective(train,w),float(w)))
        folds.append({'family':family,'selected_weight':float(selected),'baseline':objective(test,'0.0'),'selected':objective(test,selected)})
    return {'criterion':'Family-balanced mean author MAE over Strength 35/89/100; controls, mono and Latin subsets excluded',
            'family_folds':folds,'baseline':statistics.mean(r['baseline'] for r in folds),
            'selected':statistics.mean(r['selected'] for r in folds),
            'per_font':[{ 'font':f['historical_label'],'strengths':{str(s):{w:error(f,w,s) for w in weights} for s in (35,89,100)}} for f in fonts],
            'limits':['Same repeated pair inventory; not held-out pair geometries.',
                      'Movement weight 2 was previously tuned on this corpus at 35%; this is not fully independent model validation.',
                      'Author spacing is not perceptual ground truth.']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=evaluate(json.loads(a.input.read_text()));a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print({k:v for k,v in result.items() if k not in ('per_font','family_folds')})
    print('fold weights:',[r['selected_weight'] for r in result['family_folds']])
