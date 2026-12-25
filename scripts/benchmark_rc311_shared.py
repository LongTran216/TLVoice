"""Repeatable CPU microbenchmarks; not an end-to-end ASR/OCR/TTS test.
Run from repository root: python scripts/benchmark_rc311_shared.py path/to/story.docx
Use the same script with PYTHONPATH pointing at the baseline src to compare.
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

if not any(Path(p, 'vnvoice', '__init__.py').is_file() for p in sys.path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from vnvoice.character_director import parse_story, read_story_source, to_turns
from vnvoice.video_ocr import build_cues


def benchmark(fn):
    fn()
    timings=[]
    for _ in range(7):
        start=time.perf_counter(); fn(); timings.append(time.perf_counter()-start)
    return statistics.median(timings)


def digest(rows):
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False).encode()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('story', type=Path)
    args=parser.parse_args()
    text=read_story_source(args.story)
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert ''.join(''.join(t.text.split()) for t in to_turns(rows,{}))==''.join(text.split())
    print('story digest',digest([vars(r) for r in rows]))
    print('story median',benchmark(lambda:parse_story(text)))
    samples=[(i,['你好世界今天很好','你好世界明天很好'][i//100%2],.98) for i in range(30000)]
    ocr_rows=build_cues(samples,10,3000)
    print('ocr digest',digest(ocr_rows),'rows',len(ocr_rows))
    print('ocr median',benchmark(lambda:build_cues(samples,10,3000)))


if __name__=='__main__': main()
