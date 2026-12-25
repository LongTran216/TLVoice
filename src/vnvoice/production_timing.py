"""Source-bound recognition evidence for unattended production and resume."""
import json
from .media_integrity import source_unchanged
from .pre_dub_timing import timing_key, preflight, make_stamp
from .recognition_report import recognition_diagnostics
from .speech_workspace import build_speech_map


def capture(cues, source, signature, coverage):
    if not coverage or not source_unchanged(source, signature):
        return None
    return {'schema': 1, 'signature': list(signature),
            'timing': [list(row) for row in timing_key(cues)],
            'speech_map': build_speech_map(coverage, source, signature),
            'diagnostics': recognition_diagnostics(coverage)}


def production_preflight(cues, source, duration_ms, evidence_path):
    try:
        evidence = json.loads(evidence_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        evidence = None
    stamp = speech_map = None
    if isinstance(evidence, dict) and evidence.get('schema') == 1:
        sig = evidence.get('signature')
        diagnostics = evidence.get('diagnostics')
        if (isinstance(sig, list) and source_unchanged(source, tuple(sig)) and
                evidence.get('timing') == [list(row) for row in timing_key(cues)] and
                isinstance(diagnostics, dict)):
            stamp = make_stamp(cues, source, tuple(sig), diagnostics)
            speech_map = evidence.get('speech_map')
    try:
        result = preflight(cues, source, duration_ms, speech_map=speech_map, audit_stamp=stamp)
    except (TypeError, ValueError, AttributeError):
        if stamp is None:
            raise
        # Corrupt optional diagnostics must not be treated as current evidence.
        stamp = None
        result = preflight(cues, source, duration_ms)
        result['warnings'].append('Báo cáo kiểm chứng đã lưu không hợp lệ.')
    return {'schema': 1, 'evidence_matches': stamp is not None, **result}
