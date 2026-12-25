"""Score manually aligned labeled outputs; no automatic model certification."""
import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unicodedata

from .acceptance_metrics import score, distance, validate_cue, speaker_label
from .cue_alignment import normalized


def strict_text(text):
    """Same NFC/case/punctuation/whitespace policy as recognition diagnostics."""
    return ' '.join(unicodedata.normalize('NFC', text).split())


def evaluate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError('Cần dữ liệu có nhãn')
    paired = []
    refs, preds = [], []
    edits = chars = miss = extra = strict_edits = strict_chars = 0
    labeled = correct = unknown = missing = disjoint = wrong = 0
    early, late_start, early_end, late_end = [], [], [], []
    for row in rows:
        if not isinstance(row, dict) or not {'reference', 'prediction'} <= row.keys():
            raise ValueError('Cặp cần có reference và prediction (null nếu thiếu)')
        r, p = row['reference'], row['prediction']
        if r is None and p is None:
            raise ValueError('Cặp rỗng')
        for item, group in ((r, refs), (p, preds)):
            if item is not None:
                validate_cue(item)
                group.append(SimpleNamespace(start_ms=item['start_ms'], end_ms=item['end_ms'], text=item['text']))
        a = normalized(r['text']) if r is not None else ''
        b = normalized(p['text']) if p is not None else ''
        chars += len(a)
        edits += distance(a, b)
        a = strict_text(r['text']) if r is not None else ''
        b = strict_text(p['text']) if p is not None else ''
        strict_chars += len(a)
        strict_edits += distance(a, b)
        overlap = False
        if r is None:
            extra += 1
        elif p is None:
            miss += 1
        else:
            paired.append(row)
            overlap = max(r['start_ms'], p['start_ms']) < min(r['end_ms'], p['end_ms'])
            disjoint += not overlap
            early.append(max(0, r['start_ms'] - p['start_ms']))
            late_start.append(max(0, p['start_ms'] - r['start_ms']))
            early_end.append(max(0, r['end_ms'] - p['end_ms']))
            late_end.append(max(0, p['end_ms'] - r['end_ms']))
        if speaker_label(r) is not None:
            labeled += 1
            if p is None:
                missing += 1
            elif not overlap:
                wrong += 1
            elif speaker_label(p) is None:
                unknown += 1
            elif speaker_label(r) == speaker_label(p):
                correct += 1
            else:
                wrong += 1
    from .subtitle_benchmark import coverage
    from .recognition_benchmark_metrics import cue_coverage
    return {'pairs': len(paired), 'missed': miss, 'extra': extra,
            'cer_including_unpaired': edits/chars if chars else None,
            'max_early_ms': max(early, default=None),
            'paired_metrics': score(paired) if paired else None,
            'strict_content_including_unpaired': {
                'policy': 'nfc_case_punctuation_whitespace_per_pair_v1',
                'reference_chars': strict_chars, 'edits': strict_edits,
                'cer': strict_edits/strict_chars if strict_chars else None},
            'legacy_content_counts': {'reference_chars': chars, 'edits': edits},
            'time_coverage': coverage(refs, preds),
            'cue_coverage': cue_coverage(refs, preds),
            'paired_boundaries': {'disjoint_pairs': disjoint,
                                  'max_late_start_ms': max(late_start, default=None),
                                  'max_early_end_ms': max(early_end, default=None),
                                  'max_late_end_ms': max(late_end, default=None)},
            'speaker_including_missed': {'labeled': labeled, 'correct_overlapping': correct,
                                         'incorrect_or_disjoint': wrong, 'unknown_overlapping': unknown,
                                         'missing_prediction': missing,
                                         'accuracy': correct/labeled if labeled else None},
            'scope': 'Manually aligned cues, not DER; labels must share mapping; union coverage is not proof of speech; no automatic certification'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    if args.output and (args.output.resolve() == args.input.resolve() or
                        (args.output.exists() and args.output.samefile(args.input))):
        parser.error('Output must not overwrite reference data')
    raw = args.input.read_bytes()
    data = json.loads(raw.decode('utf-8-sig'))
    if isinstance(data, dict):
        from .speaker_acceptance import diarization_error
        result = {'diarization': diarization_error(data['reference_segments'], data['prediction_segments'])}
        if 'cues' in data:
            result['cues'] = evaluate(data['cues'])
    else:
        result = evaluate(data)
    from . import __version__
    result['report_provenance'] = {'schema': 2, 'source_version': __version__,
                                   'input_sha256': hashlib.sha256(raw).hexdigest(),
                                   'release_certified': False}
    s = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        from .atomic_storage import write_text
        write_text(args.output, s, create_parent=True, durable=True)
    print(s)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
