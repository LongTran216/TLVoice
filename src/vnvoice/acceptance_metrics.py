"""Offline scoring of manually paired, labeled subtitle/speaker samples."""
import argparse
import json
import math
from pathlib import Path
from statistics import median
from .cue_alignment import normalized


def validate_interval(item):
    if not isinstance(item, dict):
        raise ValueError("Khoảng thời gian phải là object")
    a, b = item.get("start_ms"), item.get("end_ms")
    if not all(type(v) in (int, float) and math.isfinite(v) for v in (a, b)) or not 0 <= a < b:
        raise ValueError("Timecode không hợp lệ")
    return a, b


def validate_cue(item):
    validate_interval(item)
    if not isinstance(item.get("text"), str):
        raise ValueError("Nội dung phụ đề phải là chuỗi")
    if item.get("speaker") is not None and not isinstance(item["speaker"], str):
        raise ValueError("Nhãn người nói phải là chuỗi hoặc null")
    return item


def speaker_label(item):
    if item is None:
        return None
    value = item.get("speaker")
    return value if value and value.strip() else None


def distance(a, b):
    # Reuse the exact bit-vector implementation already used for subtitle CER.
    # Strip equal edges first; common in nearly correct transcriptions.
    if a == b:
        return 0
    from .subtitle_benchmark import edit_distance
    prefix = 0
    limit = min(len(a), len(b))
    while prefix < limit and a[prefix] == b[prefix]:
        prefix += 1
    suffix = 0
    while suffix < limit - prefix and a[-1-suffix] == b[-1-suffix]:
        suffix += 1
    return edit_distance(a[prefix:len(a)-suffix], b[prefix:len(b)-suffix])


def score(rows):
    if not isinstance(rows,list) or not rows: raise ValueError('Cần dữ liệu đối chiếu có nhãn')
    starts=[]; ends=[]; edits=chars=correct=labeled=unknown=0
    for row in rows:
        ref,pred=row['reference'],row['prediction']
        for item in (ref,pred):
            validate_cue(item)
        starts.append(abs(ref['start_ms']-pred['start_ms'])); ends.append(abs(ref['end_ms']-pred['end_ms']))
        a,b=normalized(ref['text']),normalized(pred['text']); edits+=distance(a,b); chars+=len(a)
        if speaker_label(ref):
            labeled+=1; correct+=speaker_label(ref)==speaker_label(pred); unknown+=speaker_label(pred) is None
    return {'paired_cues':len(rows),'normalized_cer':edits/chars if chars else None,'median_start_error_ms':median(starts),'median_end_error_ms':median(ends),'speaker_label_accuracy':correct/labeled if labeled else None,'unknown_labels':unknown,'scope':'Manually paired cues; speaker labels must share mapping. Not DER; excludes unpaired cues.'}


def score_casting(sample):
    """Score overlap in speaker-time and acoustic presentation per labeled cue."""
    from .speaker_acceptance import diarization_error
    diarization = diarization_error(sample['reference_turns'], sample['predicted_turns'])
    labeled = correct = unknown = 0
    for cue in sample['voice_groups']:
        reference = cue['reference']
        prediction = cue.get('prediction')
        if reference not in ('male', 'female') or prediction not in ('male', 'female', 'unknown', None):
            raise ValueError('Nhãn nhóm giọng cần dùng male, female hoặc unknown cho dự đoán.')
        labeled += 1
        correct += prediction == reference
        unknown += prediction in ('unknown', None)
    return {'diarization': diarization, 'voice_groups': {
        'labeled': labeled, 'correct': correct, 'incorrect': labeled - correct - unknown,
        'unknown': unknown, 'accuracy': correct / labeled if labeled else None}}


def main(argv=None):
    parser=argparse.ArgumentParser(description='Đánh giá phụ đề và nhãn vai từ dữ liệu đối chiếu thủ công')
    parser.add_argument('input',type=Path)
    parser.add_argument('--casting', action='store_true', help='Chấm riêng DER và nhãn nhóm giọng')
    args=parser.parse_args(argv)
    scorer = score_casting if args.casting else score
    print(json.dumps(scorer(json.loads(args.input.read_text(encoding='utf-8-sig'))),ensure_ascii=False,indent=2))
    return 0

if __name__=='__main__': raise SystemExit(main())
