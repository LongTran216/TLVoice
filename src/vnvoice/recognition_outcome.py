"""Source-bound recognition result; no claim of transcript correctness."""
import inspect
from functools import wraps
from .task_outcome import LABELS

SCHEMA='vnvoice.recognition-outcome.v1'
class InternalCoverage(dict):
    """Status evidence for callers without an explicit diagnostics request."""

class RecognitionCues(list):
    """List-compatible result with bounded, non-content status metadata."""

def outcome(state, reasons=(), count=0, *, published=None):
    return dict(outcome_schema=SCHEMA,outcome=state,outcome_label=LABELS[state],
                reason_codes=list(reasons),cue_count=count,published=published)

def classify(cues, coverage):
    m=lambda v:v if isinstance(v,dict) else {}
    c=m(coverage);p=m(c.get('recognition_performance'));a=m(c.get('recall_audit'))
    gap=m(p.get('gap_recovery'));retry=m(p.get('retry_selection'));ver=m(p.get('gap_verifier'))
    scan=m(c.get('gap_scan'));timing=m(m(c.get('timecode_intelligence')).get('final_timing_audit'))
    stages=m(m(c.get('unified_verification')).get('stages'))
    from .recognition_quality_controller import final_quality
    quality=final_quality(cues,c)
    if isinstance(coverage,dict): coverage['quality_control']=quality
    reasons=list(quality['reason_codes'])
    if not cues:reasons.append('no_cues')
    if c.get('recovered_audio'):reasons.append('recovered_audio')
    if scan.get('status')=='failed':reasons.append('rescan_failed')
    # Independent reservations are historical once the convergence controller
    # supplies the actual outstanding windows. Other verification stages retain
    # their original conservative status rules.
    live_independent=type(a.get('independent_budget_remaining')) is int and isinstance(a.get('convergence'),dict)
    stage_deferred=any(m(v).get('deferred') for k,v in stages.items() if not (live_independent and k=='independent'))
    if live_independent and type(quality.get('independent_budget_remaining')) is int and quality['independent_budget_remaining']>0:stage_deferred=True
    if retry.get('deferred') or retry.get('budget_denied') or gap.get('deferred') or ver.get('budget_denied') or a.get('short_context_deferred') or a.get('completeness_deferred') or a.get('predicted_budget_denials') or stage_deferred:reasons.append('deferred')
    if gap.get('unresolved') or ver.get('unresolved') or ver.get('status')=='unavailable' or a.get('unresolved') or a.get('uncertain_existing') or a.get('possible_omissions'):reasons.append('unresolved')
    if c.get('uncovered'):reasons.append('uncovered')
    if timing.get('status') in ('partial','unavailable'):reasons.append('timing_pending')
    if scan.get('local_quiet_deferred'):reasons.append('rescan_deferred')
    if not cues or 'recovered_audio' in reasons or 'rescan_failed' in reasons or 'uncovered' in reasons or 'unresolved' in reasons or 'final_uncovered' in reasons or 'vad_pcm_conflict' in reasons:state='incomplete'
    elif 'deferred' in reasons or 'rescan_deferred' in reasons or 'verification_pending' in reasons:state='paused'
    else:state='needs_review' # ASR without human reference is never verified.
    actions=list(quality['next_actions'])
    def add(action):
        if action not in actions: actions.append(action)
    if 'no_cues' in reasons or 'recovered_audio' in reasons: add('review_source_audio')
    if 'rescan_failed' in reasons or 'rescan_deferred' in reasons: add('review_speech_map')
    if 'deferred' in reasons: add('continue_verified_checkpoint')
    if 'unresolved' in reasons or 'uncovered' in reasons: add('review_unresolved_regions')
    result=outcome(state,reasons,len(cues))
    result['next_actions']=actions
    recommended=quality['recommended_action']
    if 'recovered_audio' in reasons or 'no_cues' in reasons:recommended='review_source_audio'
    elif 'rescan_failed' in reasons:recommended='review_speech_map'
    elif recommended=='review_original_audio' and 'deferred' in reasons:recommended='continue_verified_checkpoint'
    result['recommended_action']=recommended
    return result

def recognition_outcome(value):
    candidate=(value if value.get('outcome_schema')==SCHEMA else value.get('recognition_outcome')) if isinstance(value,dict) else getattr(value,'recognition_outcome',None)
    if isinstance(candidate,dict) and candidate.get('outcome_schema')==SCHEMA and candidate.get('outcome') in LABELS:return candidate
    return None

def guarded_recognition(fn):
    sig=inspect.signature(fn)
    @wraps(fn)
    def wrapped(*args,**kwargs):
        from .decoded_audio_cache import source_signature,source_unchanged,check
        b=sig.bind(*args,**kwargs);b.apply_defaults()
        source=b.arguments['video_path'];cancel=b.arguments.get('cancel')
        check(cancel);stamp=source_signature(source)
        if 'coverage_out' in b.arguments and b.arguments['coverage_out'] is None and not b.arguments.get('return_words'):
            b.arguments['coverage_out']=InternalCoverage()
        result=fn(*b.args,**b.kwargs)
        check(cancel)
        if not source_unchanged(source,stamp):raise RuntimeError('Nguồn đã thay đổi trong khi nhận dạng; không công bố kết quả.')
        if b.arguments.get('return_words'):return result
        if not isinstance(result,list):return result
        c=b.arguments.get('coverage_out')
        original=result;result=RecognitionCues(original)
        if hasattr(original,'__dict__'):result.__dict__.update(original.__dict__)
        result.recognition_outcome=classify(result,c)
        if isinstance(c,dict):c['recognition_outcome']=result.recognition_outcome
        return result
    return wrapped
