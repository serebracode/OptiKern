"""Family-held-out selection of a movement penalty on frozen pair predictions.

The candidate grid is measured once; tuning never recomputes raster fields.
Author kerning is the target. This estimates model prediction, not perception.
"""
import argparse,json,statistics
from pathlib import Path

CONTROLS={'HH','nn','НН'}


def evaluate(manifest, results):
    labels={e['historical_label']:e for e in manifest}
    if len(labels)!=len(manifest) or len(results)!=len(manifest) or {x['historical_label'] for x in results}!=set(labels):
        raise ValueError('Require every manifest sample exactly once')
    rows=[];statuses=[]
    for font in results:
        if font['status']!='ok':raise ValueError('Incomplete font: '+font['historical_label'])
        entry=labels[font['historical_label']]
        if font['sha256']!=entry['sha256']:raise ValueError('Hash mismatch')
        statuses.append({'label':font['historical_label'],'measured':len(font['rows']),
                         'unsupported_pairs':font['skipped'],'mode':entry['historical_mode']})
        for r in font['rows']:
            if r['pair'] in CONTROLS:continue
            if 'movement_trials' not in r:continue
            rows.append({**r,'family':entry['family_key'],'label':entry['historical_label'],
                         'mode':entry['historical_mode']})
    proportional=[r for r in rows if r['mode']=='proportional']
    weights=sorted(proportional[0]['movement_trials'],key=float)
    def error(row,weight):return abs(.35*row['movement_trials'][weight]['raw']-row['native'])
    def family_error(rs,weight):
        families={r['family'] for r in rs}
        return statistics.mean(statistics.mean(error(r,weight) for r in rs if r['family']==f) for f in families)
    folds=[]
    for family in sorted({r['family'] for r in proportional}):
        train=[r for r in proportional if r['family']!=family]
        test=[r for r in proportional if r['family']==family]
        selected=min(weights,key=lambda w:(family_error(train,w),float(w)))
        folds.append({'family':family,'selected_weight':float(selected),'pairs':len(test),
                      'zero':statistics.mean(abs(r['native']) for r in test),
                      'original':statistics.mean(error(r,'0.0') for r in test),
                      'regularized':statistics.mean(error(r,selected) for r in test)})
    full=min(weights,key=lambda w:(family_error(proportional,w),float(w)))
    def metrics(rs):
        return {'pairs':len(rs),'zero':statistics.mean(abs(r['native']) for r in rs),
                'directional_35':statistics.mean(error(r,'0.0') for r in rs),
                'isotropic_35':statistics.mean(abs(.35*r['isotropic']-r['native']) for r in rs),
                'isotropic_matched_35':statistics.mean(abs(.35*r['isotropic_matched']-r['native']) for r in rs),
                'regularized_35':statistics.mean(error(r,full) for r in rs)} if rs else None
    per_font={f['historical_label']:metrics([r for r in rows if r['label']==f['historical_label']]) for f in results}
    proportional_fonts={r['label'] for r in proportional}
    # Pooled averages hide per-family regressions, so name the samples where
    # the regularized model does not beat a simpler alternative.
    def worse(model,baseline):
        return sorted(label for label,m in per_font.items() if label in proportional_fonts and m[model]>m[baseline])
    return {'samples':len(results),'control_excluded_observations':len(rows),
            'selected_full_data_weight':float(full),'strength':35,
            'proportional':metrics(proportional),
            'proportional_cyrillic':metrics([r for r in proportional if any('\u0400'<=c<='\u052f' for c in r['pair'])]),
            'mono':metrics([r for r in rows if r['mode']=='mono']),
            'latin_subsets':metrics([r for r in rows if r['mode']=='latin subset']),
            'family_held_out':{'families':len(folds),'original_family_mae':statistics.mean(x['original'] for x in folds),
                               'regularized_family_mae':statistics.mean(x['regularized'] for x in folds),'folds':folds},
            'per_font':[{'font':label,'metrics':m} for label,m in per_font.items()],
            'proportional_regressions':{'fonts':len(proportional_fonts),
                                        'worse_than_zero':worse('regularized_35','zero'),
                                        'worse_than_isotropic':worse('regularized_35','isotropic_35')},
            'coverage':statuses,
            'weight_sweep':[{'weight':float(w),'proportional_family_mae':family_error(proportional,w)} for w in weights],
            'limits':['Same curated pair inventory across families; not held-out pair geometries.',
                      'Font binaries differ from historical corpus; this is a frozen new baseline.',
                      'Selected full-data weight is fitted; family-held-out score evaluates fold-specific tuning.',
                      'Movement weight is tuned at a fixed 35% strength; both shrink predictions toward zero.',
                      'Author kern is a reference, not perceptual ground truth.']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('results',type=Path)
    p.add_argument('--output',type=Path,default=Path('evaluation.json'));a=p.parse_args()
    result=evaluate(json.loads(a.manifest.read_text()),json.loads(a.results.read_text()))
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:result[k] for k in ('samples','control_excluded_observations','selected_full_data_weight','proportional','proportional_cyrillic')},indent=2))
