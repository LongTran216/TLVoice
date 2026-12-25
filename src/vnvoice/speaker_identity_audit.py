"""Evaluate acoustic identity proposals against independent human labels, not AI flags."""
import argparse
import json
from pathlib import Path


def evaluate(reference, export, applied=None):
    if export.get('schema') != 2 or reference.get('source') != export.get('source') or not export.get('source'):
        raise ValueError('Source or schema mismatch')
    def index(rows):
        result={}
        for r in rows:
            i=r['row']
            if type(i) is not int or i<1 or i in result: raise ValueError('Invalid row')
            result[i]=r
        return result
    rows=index(export['rows']); labels=index(reference['rows']); review=export['review']; targets=index(review['target_source']); results=index(review['results'])
    if set(labels)!=set(rows) or set(targets)!=set(results) or not set(targets)<=set(rows) or review['targets']!=len(targets): raise ValueError('Incomplete reference or target set')
    for i,r in rows.items():
        if any(r[k]!=labels[i][k] for k in ('text','start_ms','end_ms')): raise ValueError('Reference mismatch')
        if not isinstance(labels[i]['expected'],str) or not labels[i]['expected'].strip(): raise ValueError('Missing human identity')
    if not rows: raise ValueError('Empty reference')
    actual_rows = None
    if applied is not None:
        if applied.get('schema') != 1 or applied.get('source') != export['source']:
            raise ValueError('Applied snapshot source or schema mismatch')
        actual_rows = index(applied['rows'])
        if set(actual_rows) != set(rows): raise ValueError('Incomplete applied snapshot')
        for i, r in rows.items():
            a = actual_rows[i]
            if any(a[k] != r[k] for k in ('text','start_ms','end_ms','locked')):
                raise ValueError('Applied snapshot changed cue or lock')
            if a['label'] != r['label']:
                p = results.get(i, {})
                if r['locked'] or p.get('status') != 'proposed_for_manual_approval' or a['label'] != p.get('identity'):
                    raise ValueError('Applied snapshot contains unrelated edit')
    strata = {k: dict(rows=0, baseline_correct=0, final_correct=0) for k in ('short_under_1s','one_to_three_seconds','over_three_seconds')}
    counts=dict(correct_changes=0,wrong_changes=0,regressions=0,missed_changes=0,correct_unchanged=0)
    before=after=0; changes=0; abstained=0
    for i,r in rows.items():
        old=r['label']; expected=labels[i]['expected']; actual=old
        if i in targets:
            t=targets[i]; p=results[i]
            if any(r[k]!=t[k] for k in ('text','start_ms','end_ms','label','locked')) or p['previous_label']!=old or r['locked']: raise ValueError('Stale or locked target')
            if p['status']=='proposed_for_manual_approval':
                actual=p['identity']
                if not isinstance(actual,str) or not actual.strip(): raise ValueError('Invalid identity')
            else: abstained+=1
        if actual_rows is not None: actual = actual_rows[i]['label']
        duration = r['end_ms'] - r['start_ms']
        if duration <= 0: raise ValueError('Invalid cue duration')
        group = strata['short_under_1s' if duration < 1000 else 'one_to_three_seconds' if duration <= 3000 else 'over_three_seconds']
        group['rows'] += 1; group['baseline_correct'] += old == expected; group['final_correct'] += actual == expected
        before+=old==expected; after+=actual==expected
        if actual==old: counts['correct_unchanged' if old==expected else 'missed_changes']+=1
        else:
            changes+=1
            counts['correct_changes' if actual==expected else 'regressions' if old==expected else 'wrong_changes']+=1
    n=len(rows)
    report = dict(rows=n,targets=len(targets),untargeted=n-len(targets),abstained=abstained,**counts,baseline_accuracy=before/n if n else None,proposed_accuracy=after/n if n else None,change_precision=counts['correct_changes']/changes if changes else None,net_correct=after-before,embedding_requests=review['calls'],scope='All rows; hypothetical application of every proposal, not actual approved changes or calibrated accuracy.')
    report['duration_strata'] = strata
    report['mode'] = 'actual_snapshot' if actual_rows is not None else 'hypothetical'
    if actual_rows is not None:
        report['applied_accuracy'] = report.pop('proposed_accuracy')
        report['scope'] = 'All rows; observed labels in exported post-application snapshot; not DER or calibrated confidence.'
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reference',type=Path);p.add_argument('export',type=Path);p.add_argument('--applied',type=Path);a=p.parse_args()
    load=lambda f:json.loads(f.read_text(encoding='utf-8-sig'))
    print(json.dumps(evaluate(load(a.reference),load(a.export),load(a.applied) if a.applied else None),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
