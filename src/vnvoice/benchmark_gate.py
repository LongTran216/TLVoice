"""Strict recognition evidence gate; relative quality is not release certification."""
import math
import re


def production_gate(a, b, comparisons, clips):
    issues = []
    def check(ok, label):
        if not ok: issues.append(label)
    def number(x, positive=False):
        return type(x) in (int, float) and math.isfinite(x) and (x > 0 if positive else x >= 0)
    def integer(x, positive=False):
        return type(x) is int and (x > 0 if positive else x >= 0)
    def digest(x):
        return isinstance(x, str) and re.fullmatch('[0-9a-f]{64}', x) is not None
    def equal(x,y):
        return number(x) and number(y) and math.isclose(x,y,rel_tol=1e-9,abs_tol=1e-9)
    for label, rows in (('base', a), ('candidate', b)):
        sources = set()
        for key,r in rows.items():
            prefix=f'{label}:{key[0]}:{key[1]}'
            try:
                i,m,t=r['identity'],r['metrics'],r['telemetry']
                c,d,z=m['coverage'],m['recognition_diagnostics'],m['boundaries']
                check(digest(i['source_sha256']) and digest(i['reference_sha256']),prefix+':identity')
                sources.add(i['source_sha256'])
                check(integer(i['duration_ms'],True) and equal(t['rtf'],t['elapsed_seconds']/(i['duration_ms']/1000)),prefix+':rtf')
                check(number(t.get('sampled_peak_tree_rss_mib'),True),prefix+':ram')
                check(integer(m['reference_chars'],True) and integer(m['edits']) and equal(m['cer'],m['edits']/m['reference_chars']),prefix+':cer')
                check(all(integer(c[k]) for k in ('reference_ms','prediction_ms','overlap_ms','missed_ms','extra_ms')) and c['reference_ms']>0 and c['reference_ms']==c['overlap_ms']+c['missed_ms'] and c['prediction_ms']==c['overlap_ms']+c['extra_ms'],prefix+':coverage')
                for side in ('reference','prediction'):
                    n=m[side+'_cues']; low=d['under_half_'+side+'_cues']; zero=d['uncovered_'+side+'_cues']
                    check(all(integer(x) for x in (n,low,zero)) and 0<=zero<=low<=n,prefix+':'+side+'_cues')
                check(integer(z['matched']) and z['matched']<=min(m['reference_cues'],m['prediction_cues']) and z['reference_cues']==m['reference_cues'] and z['prediction_cues']==m['prediction_cues'],prefix+':boundaries')
                ids=z.get('matched_reference_ids')
                check(isinstance(ids,list) and len(ids)==z['matched'] and all(digest(x) for x in ids) and len(set(ids))==len(ids),prefix+':boundary_subset_identity')
                from .recognition_benchmark_metrics import SPACE_LANGUAGES
                if r['config']['options'].get('language') in SPACE_LANGUAGES:
                    check(integer(d['reference_word_units'],True) and integer(d['word_edits']) and equal(d['wer'],d['word_edits']/d['reference_word_units']),prefix+':wer')
                else:
                    check(all(d.get(k) is None for k in ('wer','word_edits','reference_word_units')),prefix+':wer_policy')
                check(bool(r['environment'].get('platform')) and bool(r['environment'].get('python')) and bool(r['environment'].get('packages')),prefix+':environment')
                if r['config']['method']!='ocr':
                    w=r['primary_weights']; check(isinstance(w,dict) and bool(w) and all(digest(v) for v in w.values()),prefix+':weights')
            except (KeyError,TypeError,ValueError,ZeroDivisionError,AttributeError,OverflowError):
                issues.append(prefix+':missing_or_invalid_evidence')
        check(len(sources)>=3,label+':distinct_sources')
    check(all(c['repeats']>=3 for c in clips),'minimum_repeats')
    quality_failed=any(r['quality_gate']=='failed' for r in comparisons)
    quality_complete=all(r['quality_gate']=='passed' for r in comparisons)
    speed_ok=all(c['speedup']>=1.10 for c in clips)
    ram=[r['ram_peak_delta_mib'] for r in comparisons]
    ram_ok=all(type(x) in (int,float) and math.isfinite(x) and x<=256 for x in ram)
    regression=quality_failed or not speed_ok or any(x is not None and x>256 for x in ram)
    return dict(status='failed' if regression else 'inconclusive' if issues or not quality_complete or not ram_ok else 'passed_for_review',issues=issues,quality_complete=quality_complete,speed_ok=speed_ok,ram_ok=ram_ok,min_speedup=1.10,min_distinct_sources=3,min_repeats=3,max_extra_sampled_rss_mib=256,auto_release=False)
