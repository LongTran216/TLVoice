"""Prepare real long-media selected recovery corpus from checked local SRT.
No upload, no invented references, no unreported skipped/merged cues.
"""
import argparse,json,wave
from pathlib import Path
from vnvoice.video_tools import parse_srt
from vnvoice.decoded_audio_cache import prepare_audio

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video',required=True,type=Path);p.add_argument('--srt',required=True,type=Path)
    p.add_argument('--language',required=True,choices=['zh','vi','en']);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    wav=args.output/'source.wav'
    result=prepare_audio(args.video,wav)
    if isinstance(result,dict) and result.get('recovered'):raise RuntimeError('Decoded media requires audio repair')
    with wave.open(str(wav),'rb') as f:duration=f.getnframes()*1000//f.getframerate()
    cues=sorted(parse_srt(args.srt.read_text(encoding='utf-8-sig')),key=lambda c:c.start_ms)
    if not cues or any(not 0<=c.start_ms<c.end_ms<=duration or not 100<=c.end_ms-c.start_ms<=25000 or not c.text.strip() for c in cues):
        raise ValueError('Reference contains invalid timing or text; repair SRT explicitly')
    if any(c.end_ms>n.start_ms for c,n in zip(cues,cues[1:])):raise ValueError('Reference overlaps; resolve overlapping speech before this disjoint-region benchmark')
    regions=[]
    for i,c in enumerate(cues):
        left=max(0,c.start_ms-250, (cues[i-1].end_ms+c.start_ms)//2 if i else 0)
        right=min(duration,c.end_ms+250,(c.end_ms+cues[i+1].start_ms)//2 if i+1<len(cues) else duration)
        if right-left>25000:left,right=c.start_ms,c.end_ms
        regions.append(dict(start_ms=left,end_ms=right,text=c.text,speech_start_ms=c.start_ms,speech_end_ms=c.end_ms))
    manifest=[dict(id=args.video.stem,language=args.language,audio=wav.name,regions=regions)]
    (args.output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(regions)} labelled regions / {duration/1000:.2f}s; verify reference text and timecodes before measuring')
if __name__=='__main__':main()
