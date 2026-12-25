"""Read-only final speech timing audit; acoustic evidence is not lexical proof."""
import wave
from .speech_boundary_precision import refine_boundaries


def audit_final_timing(cues, wav, speech_spans, *, cancel=None):
    """Recheck final rows after alignment and recovery, never apply proposed edits."""
    rows = list(cues)
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy kiểm chứng biên cuối')
    try:
        with wave.open(str(wav), 'rb') as source:
            duration=source.getnframes()//16
            if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, 16000):
                return {'status': 'unavailable', 'rows': len(rows)}
        proposed, evidence = refine_boundaries(rows, wav, speech_spans, cancel=cancel, trim_tails=True)
    except (OSError, EOFError, wave.Error) as exc:
        if isinstance(exc, InterruptedError):
            raise
        return {'status': 'unavailable', 'rows': len(rows)}
    from .cue_timing_evidence import boundary_targets
    return {
        **boundary_targets(rows, proposed, evidence, duration),
        'status': 'partial' if evidence['incomplete_reads'] or any(evidence[k] for k in ('skipped_invalid','skipped_overlap','skipped_karaoke')) else 'completed',
        **{k: evidence[k] for k in ('checked_rows','skipped_empty','skipped_invalid','skipped_overlap','skipped_karaoke','incomplete_reads')},
        'vad_available': int(bool(speech_spans)),
        'scope': 'final PCM/VAD evidence, not verified word alignment',
        'rows': len(rows),
        'onset_candidates': sum(a.start_ms != b.start_ms for a,b in zip(rows, proposed)),
        'tail_candidates': sum(a.end_ms != b.end_ms for a,b in zip(rows, proposed)),
        'digital_tail_candidates': evidence['digital_tail_trimmed'],
        'unresolved_onset_count': evidence['unresolved_onset_count'],
        'unresolved_tail_count': evidence['unresolved_tail_count'],
        'unresolved_onsets': evidence['unresolved_onsets'],
        'unresolved_tails': evidence['unresolved_tails'],
    }
