"""Generate blinded text sheets for the frozen orientation ablation.

Read-only font inputs; output sheets and answer key into a separate directory.
"""
import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

from experiments.font_benchmark import loss, render_pair
from experiments.orientation_ablation import curves, synthetic_calibration
from optikern.directional_field import Config, PairModel

TEXTS = (
    'AVATAR', 'ATLAS', 'AVENUE', 'Today', 'TOTAL',
    'AVATAR ATLAS AVENUE',
    'Today, the AVATAR travels to ATLAS.',
)
SIZES = (40, 64)
COMPARISONS = (('angular', 'directed', 'uniform_aligned'),
               ('current', 'directed', 'current'))
SEED = 20261211
MODEL_SIZE = 80
SHIFTS = list(range(-19, 13))


def pairs(text):
    return [a+b for a,b in zip(text,text[1:]) if not a.isspace() and not b.isspace()]


def analyze_font(path, delta):
    data = path.read_bytes()
    with TTFont(path) as tt:
        upm = tt['head'].unitsPerEm
        cmap = tt.getBestCmap()
    hfont = hb.Font(hb.Face(data)); hfont.scale = (upm, upm)
    def width(text):
        buf=hb.Buffer();buf.add_str(text);buf.guess_segment_properties()
        hb.shape(hfont,buf,{'kern':False,'liga':False,'clig':False})
        return sum(x.x_advance for x in buf.glyph_positions)/upm
    font = ImageFont.truetype(str(path), MODEL_SIZE, layout_engine=ImageFont.Layout.BASIC)
    def render(pair):
        return render_pair(font,pair,MODEL_SIZE,advance=width(pair[0])*MODEL_SIZE,raqm=False)
    hh,_=render('HH')
    a,b=hh
    common=a.any(axis=1)&b.any(axis=1)
    right_a=a.shape[1]-1-a[:,::-1].argmax(axis=1)
    left_b=b.argmax(axis=1)
    d0=max(1.,float(np.median((left_b-right_a-1)[common])))
    cfg=Config(sigmas=(5.,10.))
    references={}
    for key in ('HH','nn'):
        masks,band=render(key)
        references[key]=PairModel(*masks,band,[0],cfg).measure(0)
    inventory=sorted(set(pair for text in TEXTS for pair in pairs(text)))
    if any(ord(ch) not in cmap for pair in inventory for ch in pair):
        raise ValueError(f'Unsupported glyph in {path.name}')
    table={}
    for i,pair in enumerate(inventory,1):
        masks,band=render(pair)
        ref=references['nn' if pair.islower() else 'HH']
        model=PairModel(*masks,band,SHIFTS,cfg)
        scores=[]
        for k in SHIFTS:
            measure=model.measure(k)
            if measure is not None:
                scores.append((loss(measure,ref,cfg,'directional')
                               +2*abs(k)/model.height,abs(k),k))
        current=min(scores)[2] if scores else 0
        coarse=curves(*masks,SHIFTS,2,8,d0,d0+delta)
        roots=[coarse['directed_root_px'],coarse['uniform_root_px']]
        if any(root is not None for root in roots):
            lo=max(-19,int(np.floor(min(root for root in roots if root is not None)))-1)
            hi=min(12,int(np.ceil(max(root for root in roots if root is not None)))+1)
            fine=curves(*masks,np.arange(lo,hi+.001,.25),2,8,d0,d0+delta)
        else:
            fine=coarse
        directed=fine['directed_root_px']
        uniform=fine['uniform_root_px']
        # Save integer font-unit values; None is an explicit fallback request.
        table[pair]={'current':round(current*1000/MODEL_SIZE),
                     'directed_raw':None if directed is None else round(directed*1000/MODEL_SIZE),
                     'uniform_aligned_raw':None if uniform is None else round(uniform*1000/MODEL_SIZE)}
        table[pair]['directed']=table[pair]['current'] if directed is None else table[pair]['directed_raw']
        table[pair]['uniform_aligned']=table[pair]['current'] if uniform is None else table[pair]['uniform_aligned_raw']
        print(path.name,i,'/',len(inventory),pair,flush=True)
    return {'font':path.name,'sha256':hashlib.sha256(data).hexdigest(),'upm':upm,
            'd0_px':d0,'pairs':table},width


def render_line(draw, text, y, font, width, values, canvas_width):
    x=180.
    size=font.size
    for i,ch in enumerate(text):
        if ch!=' ':
            draw.text((round(x),round(y)),ch,font=font,fill=(16,18,22),anchor='ls')
        x+=width(ch)*size
        if i<len(text)-1 and not ch.isspace() and not text[i+1].isspace():
            x+=values[ch+text[i+1]]*size/1000
    if x>canvas_width-30:
        raise ValueError(f'Specimen exceeds fixed width: {text}')


def fallback_stats(text, table, arm):
    occurrences=Counter(pairs(text))
    affected={pair:n for pair,n in occurrences.items() if table[pair][arm+'_raw'] is None}
    return {'unique_pairs':len(affected),'pair_occurrences':sum(affected.values()),
            'total_unique_pairs':len(occurrences),'total_pair_occurrences':sum(occurrences.values())}


def review_page(cards):
    public = [{'file':card['file'],'font':card['font'],'size_px':card['size_px'],
               'comparison':card['comparison'],'texts':TEXTS} for card in cards]
    data=json.dumps(public,ensure_ascii=False)
    return '''<!doctype html><html lang="ru"><meta charset="utf-8"><title>OptiKern — слепое сравнение</title>
<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#222}
img{width:100%;height:auto;border:1px solid #ddd}section{margin:2rem 0 4rem}
.rating{display:flex;gap:1.2rem;align-items:center;margin:.45rem 0}
button{font:inherit;padding:.6rem 1rem}header{position:sticky;top:0;background:#fff;padding:.6rem 0;border-bottom:1px solid #ddd}</style>
<header><strong>В каком варианте интервалы меньше выбиваются из ритма?</strong>
 Выбирайте A, B или «разницы не вижу» для каждой строки. <span id="progress"></span>
 <button id="export">Скачать ответы</button></header><main id="cards"></main>
<script>const cards=DATA;const root=document.getElementById('cards');
const key='optikern-blind-orientation-20261211';let saved={};
try{saved=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
for(const card of cards){const section=document.createElement('section');
const title=document.createElement('h2');title.textContent=card.font+' · '+card.size_px+' px · '+(card.comparison==='angular'?'Сравнение 1':'Сравнение 2');section.append(title);
const img=document.createElement('img');img.src=card.file;img.alt='Слепые варианты A и B';section.append(img);
card.texts.forEach((text,i)=>{const row=document.createElement('div');row.className='rating';
const label=document.createElement('span');label.textContent=(i+1)+'. '+text;label.style.minWidth='25rem';row.append(label);
for(const value of ['A','B','same']){const control=document.createElement('label');
const radio=document.createElement('input');radio.type='radio';radio.name=card.file+':'+(i+1);radio.value=value;
radio.checked=saved[radio.name]===value;radio.onchange=()=>{saved[radio.name]=value;try{localStorage.setItem(key,JSON.stringify(saved))}catch(e){}progress()};
control.append(radio,document.createTextNode(value==='same'?'разницы не вижу':value));row.append(control)}section.append(row)});root.append(section)}
function progress(){document.getElementById('progress').textContent=Object.keys(saved).length+' / '+(cards.length*cards[0].texts.length)}progress();
document.getElementById('export').onclick=()=>{const blob=new Blob([JSON.stringify({protocol:key,answers:saved},null,2)],{type:'application/json'});
const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='optikern-blind-answers.json';a.click();URL.revokeObjectURL(url)};
</script></html>'''.replace('DATA',data)


def make_sheets(font_dir, manifest, output, key_path):
    rng=random.Random(SEED)
    delta=synthetic_calibration()['uniform_d0_delta']
    output.mkdir(parents=True,exist_ok=True)
    answer={'protocol':'fixed frozen orientation ablation; before preference collection',
            'seed':SEED,'texts':TEXTS,'sizes':SIZES,'synthetic_uniform_d0_delta_px':delta,
            'fallback':'current OptiKern in both force arms for undefined pair',
            'fonts':[],'cards':[]}
    expected={r['file']:r['sha256'] for r in json.loads(manifest.read_text())}
    label_font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
    for name in expected:
        path=font_dir/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=expected[name]:
            raise ValueError(f'Font hash mismatch: {name}')
        record,width=analyze_font(path,delta)
        answer['fonts'].append(record)
        table=record['pairs']
        for size in SIZES:
            font=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
            for comparison,first,second in COMPARISONS:
                height=160+len(TEXTS)*(size*2+86)
                image=Image.new('RGB',(1800,height),(255,255,255))
                draw=ImageDraw.Draw(image)
                study_number = 1 if comparison == 'angular' else 2
                draw.text((50,30),f'{name}   {size} px   Study {study_number}',font=label_font,fill=(40,40,40))
                draw.text((50,64),'Which version has fewer disruptive gaps? A / B / cannot tell',font=label_font,fill=(80,80,80))
                card={'file':f'{Path(name).stem}-{size}-study{study_number}.png','font':name,
                      'size_px':size,'comparison':comparison,'rows':[]}
                for i,text in enumerate(TEXTS):
                    y=125+i*(size*2+86)
                    order=(first,second) if rng.randrange(2)==0 else (second,first)
                    draw.text((50,y),f'{i+1}. {text}',font=label_font,fill=(95,95,95))
                    for j,arm in enumerate(order):
                        baseline=y+45+j*(size+22)+size
                        draw.text((75,baseline),('A' if j==0 else 'B'),font=label_font,fill=(50,50,50),anchor='ls')
                        render_line(draw,text,baseline,font,width,
                                    {p:v[arm] for p,v in table.items()},image.width)
                    card['rows'].append({'text':text,'A':order[0],'B':order[1],
                                         'identical_after_fallback':all(table[p][first]==table[p][second] for p in pairs(text)),
                                         'directed_fallback':fallback_stats(text,table,'directed'),
                                         'uniform_fallback':fallback_stats(text,table,'uniform_aligned')})
                image.save(output/card['file'])
                answer['cards'].append(card)
    key_path.parent.mkdir(parents=True,exist_ok=True)
    key_path.write_text(json.dumps(answer,indent=2,ensure_ascii=False)+'\n')
    (output/'review.html').write_text(review_page(answer['cards']))
    return answer


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--font-dir',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--key-path',type=Path,required=True,
                   help='Separate private answer-key location outside the review directory')
    a=p.parse_args()
    result=make_sheets(a.font_dir,a.manifest,a.output_dir,a.key_path)
    print('cards',len(result['cards']),'output',a.output_dir)


if __name__=='__main__':main()
