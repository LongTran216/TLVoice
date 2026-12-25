"""Read-only production diagnostics and persistent dubbing provenance."""
import argparse
import json
from pathlib import Path
from .media_integrity import source_signature


def make_stamp(source, audio, fingerprint):
    return {'schema': 1, 'source': list(source_signature(source)),
            'audio': list(source_signature(audio)), 'fingerprint': fingerprint}


def stamp_status(stamp, source, audio, fingerprint):
    """Unknown is distinct from stale; never certify external audio."""
    if not isinstance(stamp, dict) or stamp.get('schema') != 1:
        return 'unknown'
    if not isinstance(stamp.get('audio'), list) or not stamp['audio']:
        return 'unknown'
    try:
        current = make_stamp(source, audio, fingerprint)
        if current['audio'][0] != stamp['audio'][0]:
            return 'unknown'
        return 'current' if current == stamp else 'stale'
    except (OSError, ValueError, TypeError):
        return 'unknown'


def audit(cues, duration_ms=None):
    from .subtitle_quality import asr_review
    from .cue_alignment import normalized
    cues = list(cues)
    issues = asr_review(cues, duration_ms=duration_ms)
    intervals = []
    short = fragments = 0
    for row, cue in enumerate(cues, 1):
        a, b = cue.start_ms, cue.end_ms
        if not 0 <= a < b:
            continue
        intervals.append((a, b, row))
        short += b-a < 1000
        text = normalized(cue.text)
        if 0 < len(text) <= 2:
            fragments += 1
            if len(text) == 2:
                issues.append((row, 'info', 'Hai ký tự: kiểm tra ngắt câu, có thể là câu hợp lệ'))
    end = covered = overlap = gaps = 0
    for a,b,row in sorted(intervals):
        overlap += max(0, min(end,b)-a)
        covered += max(0,b-max(a,end))
        if end and a-end >= 2000:
            gaps += 1
            issues.append((row,'info',f'Khoảng không có phụ đề {a-end} ms; chưa xác định có lời nói'))
        end = max(end,b)
    return {'cue_count':len(cues),'short_under_1s':short,'one_two_chars':fragments,
            'caption_union_ms':covered,'overlap_excess_ms':overlap,'internal_gaps_2s':gaps,
            'issues':issues,'scope':'Subtitle structure only; gaps are not evidence of missed speech.'}


def main():
    from .video_tools import read_subtitles
    p=argparse.ArgumentParser(); p.add_argument('subtitle',type=Path); p.add_argument('--duration-ms',type=int)
    args=p.parse_args(); print(json.dumps(audit(read_subtitles(args.subtitle),args.duration_ms),ensure_ascii=False,indent=2))

if __name__=='__main__': main()
