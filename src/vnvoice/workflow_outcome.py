"""Versioned workflow receipts. No text, paths, credentials or raw exceptions."""
from .task_outcome import LABELS
SCHEMA='vnvoice.workflow-outcome.v1'
KINDS={'unverified','translation','dubbing','dubbing_review','session','render','batch','tts','recognition_review'}
DISPOSITIONS={'pending','applied','not_applied','partial','reported'}
REASONS={'missing_receipt','stale_request','invalid_result','lock_save_failed','export_failed','session_save_failed',
         'semantic_review','review_findings','metadata_unavailable','batch_failed','batch_remaining',
         'batch_cancelled','quality_unknown','quality_warning','memory_pause','unresolved_review','review_declined','review_required'}

def receipt(kind,state,disposition,*,total=0,done=0,review=0,reasons=()):
    if kind not in KINDS or state not in LABELS or disposition not in DISPOSITIONS:
        raise ValueError('Invalid workflow outcome')
    if any(type(n) is not int or n<0 for n in (total,done,review)) or done>total or review>done:
        raise ValueError('Invalid workflow accounting')
    reasons=list(dict.fromkeys(reasons))
    if any(r not in REASONS for r in reasons):
        raise ValueError('Unknown workflow reason')
    if state=='completed' and (done!=total or review or disposition in {'not_applied','partial'}):
        raise ValueError('Incomplete workflow cannot be completed')
    return dict(outcome_schema=SCHEMA,kind=kind,outcome=state,outcome_label=LABELS[state],
                disposition=disposition,total=total,done=done,review=review,reason_codes=reasons)

def workflow_outcome(value):
    if not isinstance(value,dict): return None
    candidate=value if value.get('outcome_schema')==SCHEMA else value.get('workflow_outcome')
    if not isinstance(candidate,dict) or candidate.get('outcome_schema')!=SCHEMA: return None
    # Explicit schema errors fail closed; never fall back to completed.
    return receipt(candidate['kind'],candidate['outcome'],candidate['disposition'],
                   total=candidate['total'],done=candidate['done'],review=candidate['review'],
                   reasons=candidate['reason_codes'])

def display_progress(status):
    if status['outcome']=='completed': return 100
    if status['disposition']=='not_applied': return 0
    return min(99, int(100*status['done']/status['total'])) if status['total'] else 0
