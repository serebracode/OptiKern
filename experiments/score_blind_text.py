"""Decode a completed OptiKern blind-study response with the separate key."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def score(key, response):
    answers=response['answers']
    expected={f"{card['file']}:{i+1}" for card in key['cards'] for i in range(len(card['rows']))}
    if set(answers)-expected:
        raise ValueError('Unknown response IDs: '+repr(sorted(set(answers)-expected)))
    if any(v not in ('A','B','same') for v in answers.values()):
        raise ValueError('Choices must be A, B or same')
    groups=defaultdict(Counter)
    for card in key['cards']:
        for i,row in enumerate(card['rows'],1):
            value=answers.get(f"{card['file']}:{i}")
            group=(card['comparison'],card['font'])
            groups[group]['total']+=1
            if row['identical_after_fallback']:
                groups[group]['identical_outputs']+=1
                continue
            if value is None:
                groups[group]['unanswered']+=1
                continue
            chosen='same' if value=='same' else row[value]
            groups[group][chosen]+=1
            if row['directed_fallback']['unique_pairs']==0 and row['uniform_fallback']['unique_pairs']==0:
                groups[group]['fully_defined_'+chosen]+=1
            if i>=6:
                groups[group]['line_'+chosen]+=1
            else:
                groups[group]['word_'+chosen]+=1
    return {'responses_received':len(answers),'expected_responses':len(expected),
            'groups':[{'comparison':comparison,'font':font,**dict(counts)}
                      for (comparison,font),counts in sorted(groups.items())]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--key',type=Path,required=True)
    p.add_argument('--answers',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    result=score(json.loads(a.key.read_text()),json.loads(a.answers.read_text()))
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=='__main__':main()
