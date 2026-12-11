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
    size_groups=defaultdict(Counter)
    for card in key['cards']:
        for i,row in enumerate(card['rows'],1):
            value=answers.get(f"{card['file']}:{i}")
            counters=(groups[(card['comparison'],card['font'])],
                      size_groups[(card['comparison'],card['font'],card['size_px'])])
            for counts in counters:
                counts['total']+=1
                if row['identical_after_fallback']:
                    counts['identical_outputs']+=1
                    continue
                if value is None:
                    counts['unanswered']+=1
                    continue
                chosen='same' if value=='same' else row[value]
                counts[chosen]+=1
                if row['directed_fallback']['unique_pairs']==0 and row['uniform_fallback']['unique_pairs']==0:
                    counts['fully_defined_'+chosen]+=1
                if i>=6:
                    counts['line_'+chosen]+=1
                else:
                    counts['word_'+chosen]+=1
    return {'responses_received':len(answers),'expected_responses':len(expected),
            'groups':[{'comparison':comparison,'font':font,**dict(counts)}
                      for (comparison,font),counts in sorted(groups.items())],
            'size_groups':[{'comparison':comparison,'font':font,'size_px':size,**dict(counts)}
                           for (comparison,font,size),counts in sorted(size_groups.items())]}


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
