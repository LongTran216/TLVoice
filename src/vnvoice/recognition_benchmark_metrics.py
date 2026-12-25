"""Additional recognition diagnostics; coverage is temporal, not proof of speech."""
from bisect import bisect_right
from statistics import median
from .subtitle_benchmark import edit_distance
from .speech_benchmark import words

# Whitespace units are language-dependent (Vietnamese units may be syllables).
SPACE_LANGUAGES = frozenset('vi en fr de es it pt ru uk id ms nl sv da no fi pl cs tr ro hu'.split())


def cue_coverage(reference, prediction):
    """Count entirely uncovered cues and cues with less than half time coverage."""
    def union(cues):
        out = []
        for a,b in sorted((c.start_ms,c.end_ms) for c in cues):
            if not 0 <= a < b: raise ValueError('Timecode không hợp lệ')
            if out and a <= out[-1][1]: out[-1] = (out[-1][0], max(b,out[-1][1]))
            else: out.append((a,b))
        return out
    def counts(cues, others):
        intervals = union(others)
        starts = [a for a,b in intervals]; ends = [b for a,b in intervals]
        prefix = [0]
        for a,b in intervals: prefix.append(prefix[-1]+b-a)
        def covered(t):
            i = bisect_right(ends,t)
            return prefix[i] + (max(0,t-starts[i]) if i<len(starts) else 0)
        zeros=low=0
        for c in cues:
            a,b=c.start_ms,c.end_ms
            if not 0 <= a < b: raise ValueError('Timecode không hợp lệ')
            shared=covered(b)-covered(a)
            zeros+=shared==0; low+=2*shared<b-a
        return zeros,low
    missed,low=counts(reference,prediction)
    extra,extra_low=counts(prediction,reference)
    return dict(uncovered_reference_cues=missed,under_half_reference_cues=low,
                uncovered_prediction_cues=extra,under_half_prediction_cues=extra_low)


def strict_content(reference, prediction):
    """Complement legacy CER: preserve punctuation, case and word boundaries.

    Cue boundaries are joined by a space; splitting inside a word is penalized.
    NFC preserves compatibility distinctions (e.g. superscript digits).
    """
    import unicodedata
    def text(cues):
        return ' '.join(unicodedata.normalize('NFC', ' '.join(c.text for c in cues)).split())
    a, b = text(reference), text(prediction)
    edits = edit_distance(a, b)
    return dict(policy='nfc_case_punctuation_whitespace_v1', reference_chars=len(a),
                edits=edits, cer=edits/len(a) if a else None)


def evaluate(reference,prediction,language):
    result=cue_coverage(reference,prediction)
    result['strict_content']=strict_content(reference,prediction)
    from .precision_content import temporal_content
    result['temporal_content']=temporal_content(reference,prediction)
    result.update(wer=None,reference_word_units=None,word_edits=None,
                  word_policy='Whitespace units after Unicode normalization; Vietnamese units may be syllables; unsupported/auto language not scored.')
    if language in SPACE_LANGUAGES:
        a=words(' '.join(c.text for c in reference)); b=words(' '.join(c.text for c in prediction))
        if a:
            edits=edit_distance(a,b)
            result.update(wer=edits/len(a),reference_word_units=len(a),word_edits=edits)
    return result


def suite_summary(rows):
    """One median per clip so repeated runs do not overweight a source."""
    clips=[]
    grouped = {}
    for key, report in rows.items():
        grouped.setdefault(key[0], []).append(report)
    for name in sorted(grouped):
        reports = grouped[name]
        if any('recognition_diagnostics' not in r['metrics'] for r in reports): return None
        m=[r['metrics'] for r in reports]; d=[x['recognition_diagnostics'] for x in m]
        def med(values): return median(values) if all(v is not None for v in values) else None
        clips.append(dict(id=name,reference_chars=m[0]['reference_chars'],
            edits=med([x['edits'] for x in m]), reference_ms=m[0]['coverage']['reference_ms'],
            missed_ms=med([x['coverage']['missed_ms'] for x in m]), extra_ms=med([x['coverage']['extra_ms'] for x in m]),
            reference_word_units=d[0]['reference_word_units'],word_edits=med([x['word_edits'] for x in d]),
            uncovered_reference_cues=med([x['uncovered_reference_cues'] for x in d]),
            uncovered_prediction_cues=med([x['uncovered_prediction_cues'] for x in d]),
            seconds=med([r['telemetry']['elapsed_seconds'] for r in reports]),
            audio_seconds=reports[0]['identity']['duration_ms']/1000,
            peak_rss_mib=max((r['telemetry'].get('sampled_peak_tree_rss_mib') or 0 for r in reports))))
        strict=[x.get('strict_content') for x in d]
        if all(isinstance(x,dict) and x.get('policy')=='nfc_case_punctuation_whitespace_v1' and x.get('reference_chars') for x in strict) and len({x['reference_chars'] for x in strict})==1:
            clips[-1].update(strict_reference_chars=strict[0]['reference_chars'],strict_edits=median(x['edits'] for x in strict))
    def total(k): return sum(c[k] for c in clips)
    strict_complete=bool(clips) and all('strict_reference_chars' in c for c in clips)
    eligible=[c for c in clips if c['reference_word_units'] and c['word_edits'] is not None]
    return dict(clips=clips,cer=total('edits')/total('reference_chars'),
                strict_cer=total('strict_edits')/total('strict_reference_chars') if strict_complete else None,
                strict_cer_clips=sum('strict_reference_chars' in c for c in clips),
                wer=sum(c['word_edits'] for c in eligible)/sum(c['reference_word_units'] for c in eligible) if eligible else None,
                wer_clips=len(eligible),missed_ms=total('missed_ms'),extra_ms=total('extra_ms'),
                missed_time_rate=total('missed_ms')/total('reference_ms'),
                uncovered_reference_cues=total('uncovered_reference_cues'),uncovered_prediction_cues=total('uncovered_prediction_cues'),
                median_clip_time_sum=total('seconds'),rtf=total('seconds')/total('audio_seconds'),
                max_sampled_rss_mib=max(c['peak_rss_mib'] for c in clips) or None,
                scope='Aggregated per-clip medians; time coverage is not textual correctness; sampled RSS, not exact peak.')
