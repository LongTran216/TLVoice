"""Score reviewed rows against a human-labelled, exact-source reference.
No claim of acoustic accuracy; unreviewed rows are reported separately.
"""
import argparse
import json
from pathlib import Path


def evaluate(reference, report):
    mode = reference['mode']
    if mode not in ('subtitle', 'speaker'): raise ValueError('Unsupported mode')
    labels = {}
    for row in reference['rows']:
        i = row['row']
        if type(i) is not int or i < 1 or i in labels: raise ValueError('Invalid reference row')
        expected = row['expected']
        if mode == 'subtitle' and not isinstance(expected, str): raise ValueError('Expected complete corrected text')
        if mode == 'speaker' and expected not in ('none','turn_change','narration'): raise ValueError('Invalid reference flag')
        if not isinstance(row['text'], str): raise ValueError('Invalid reference text')
        labels[i] = row
    reviewed = report['reviewed_rows']
    if any(type(i) is not int for i in reviewed) or len(set(reviewed)) != len(reviewed) or len(reviewed) != report['reviewed'] or not set(reviewed) <= labels.keys(): raise ValueError('Invalid or unlabelled reviewed rows')
    source = report['reviewed_source']
    if len(source) != len(reviewed) or {r['row'] for r in source} != set(reviewed): raise ValueError('Missing source snapshot')
    for r in source:
        if any(r[k] != labels[r['row']][k] for k in ('text','start_ms','end_ms')): raise ValueError('Source mismatch')
    proposals = {}
    for s in report['suggestions']:
        i = s['id' if mode == 'subtitle' else 'row']
        if i not in reviewed or i in proposals: raise ValueError('Invalid suggestion row')
        r = labels[i]
        if s['start_ms'] != r['start_ms'] or s['end_ms'] != r['end_ms']: raise ValueError('Timecode mismatch')
        if mode == 'speaker':
            if s['text'] != r['text'] or s['quote'] not in r['text'] or s['kind'] not in ('turn_change','narration'): raise ValueError('Source mismatch')
            proposals[i] = s['kind']
        else:
            if r['text'].count(s['quote']) != 1: raise ValueError('Source mismatch')
            proposals[i] = r['text'].replace(s['quote'],s['replacement'],1)
    counts = dict(correct_changes=0,wrong_changes=0,regressions=0,missed_changes=0,correct_unchanged=0)
    for i in reviewed:
        r = labels[i]; baseline = r['text'] if mode=='subtitle' else 'none'; expected=r['expected']; actual=proposals.get(i,baseline)
        if actual == baseline: counts['correct_unchanged' if actual==expected else 'missed_changes']+=1
        elif actual == expected: counts['correct_changes']+=1
        else: counts['regressions' if baseline==expected else 'wrong_changes']+=1
    def ratio(a,b): return a/b if b else None
    n=len(reviewed); changes=sum(counts[k] for k in ('correct_changes','wrong_changes','regressions'))
    return dict(mode=mode,reference_rows=len(labels),reviewed_rows=n,unreviewed_rows=len(labels)-n,coverage=ratio(n,len(labels)),**counts,
        baseline_exact=ratio(counts['correct_unchanged']+counts['regressions'],n), proposed_exact=ratio(counts['correct_unchanged']+counts['correct_changes'],n),
        change_precision=ratio(counts['correct_changes'],changes),calls=report['calls'],scope='Human-labelled reviewed subset; speaker flags are listening priorities, not speaker identity accuracy.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reference',type=Path);p.add_argument('report',type=Path);a=p.parse_args()
    print(json.dumps(evaluate(json.loads(a.reference.read_text(encoding='utf-8-sig')),json.loads(a.report.read_text(encoding='utf-8-sig'))),ensure_ascii=False,indent=2))

if __name__=='__main__': main()
