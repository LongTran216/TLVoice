"""Versioned timing evidence, without conflating display and speech clocks."""
from collections import Counter


def span(start, end, source):
    return {'start_ms':int(start),'end_ms':int(end),'source':source}


def hybrid_timing(report, *, threshold_ms=150):
    """Report only unambiguous, exact-text matches; no timestamp correction."""
    speech=report['speech_original']; visual=report['visual_original']
    comparisons=report['comparisons']
    uses=Counter(i for c in comparisons for i in c['speech_indices'])
    rows=[]
    for c in comparisons:
        ids=c['speech_indices']; j=c['visual_index']; v=visual[j]
        display=span(v['start_ms'],v['end_ms'],'ocr_display')
        row=dict(visual_index=j,speech_indices=list(ids),display=display,acoustic=None,dubbing=None,status='unresolved')
        if (ids and c['exact'] and not c.get('needs_review',True)
                and all(uses[i]==1 for i in ids)):
            a=span(min(speech[i]['start_ms'] for i in ids),max(speech[i]['end_ms'] for i in ids),'asr_estimate')
            row.update(acoustic=a,start_delta_ms=a['start_ms']-display['start_ms'],end_delta_ms=a['end_ms']-display['end_ms'])
            row['status']='timing_difference' if max(abs(row['start_delta_ms']),abs(row['end_delta_ms']))>threshold_ms else 'nearby'
        rows.append(row)
    return dict(schema=1,unit='ms',threshold_ms=threshold_ms,rows=rows,counts=dict(Counter(r['status'] for r in rows)),scope='ASR estimates are not ground truth; display and acoustic times remain independent.')


def dubbing_timing(row,cue,*,verified=False,occupied_ms=None):
    """Input cue provenance is unknown: do not label it acoustic or visual."""
    start=row.get('start_ms',cue.start_ms)
    fitted=row.get('fitted_ms')
    if occupied_ms is not None: fitted=occupied_ms
    return dict(schema=1,unit='ms',input=span(cue.start_ms,cue.end_ms,'input_subtitle'),display=None,acoustic=None,
                dubbing=span(start,start+fitted,'measured_tts') if verified and fitted is not None else None,
                planned_start_ms=start,verified=bool(verified and fitted is not None))
