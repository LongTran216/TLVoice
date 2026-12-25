"""Offline subtitle timing audit against manually verified intervals (JSON)."""
import argparse
import json
from pathlib import Path
from .video_tools import parse_srt, write_srt
from .timing_precision import compare_speech_intervals, shift_cues

def main(argv=None):
    parser = argparse.ArgumentParser(description='VNVoice 11.5 timing audit')
    parser.add_argument('subtitle', type=Path)
    parser.add_argument('--speech-json', type=Path, help='Verified [[start_ms,end_ms],...] intervals')
    parser.add_argument('--tolerance-ms', type=int, default=120)
    parser.add_argument('--shift-ms', type=int, default=0)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    cues = parse_srt(args.subtitle.read_text(encoding='utf-8-sig'))
    if args.speech_json:
        intervals = json.loads(args.speech_json.read_text(encoding='utf-8'))
        result = compare_speech_intervals(cues, intervals, args.tolerance_ms)
        print(json.dumps({**result, 'findings': [vars(f) for f in result['findings']]}, ensure_ascii=False, indent=2))
    if args.shift_ms:
        if not args.output:
            parser.error('--output is required for --shift-ms')
        write_srt(shift_cues(cues, args.shift_ms), args.output)
        print(f'Written: {args.output}')
    elif args.output:
        parser.error('--output requires --shift-ms')
    if not args.speech_json and not args.shift_ms:
        parser.error('Provide --speech-json or --shift-ms')

if __name__ == '__main__':
    main()
