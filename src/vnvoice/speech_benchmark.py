"""Compare full transcripts and mapped speaker turns on identical labeled clips."""
import argparse
import json
import math
import unicodedata
from pathlib import Path
from .acceptance_metrics import distance
from .cue_alignment import normalized
from .speaker_acceptance import diarization_error


def words(text):
    # Whitespace WER is not appropriate for unsegmented Chinese.
    return ''.join(c if unicodedata.category(c)[0] in 'LNM' else ' '
                   for c in unicodedata.normalize('NFKC', text).casefold()).split()


def evaluate(clips):
    if not isinstance(clips, list) or not clips:
        raise ValueError('Cần ít nhất một clip có nhãn')
    totals = {}; ids = set(); versions = None
    for clip in clips:
        ident = clip['id']; duration = float(clip['duration_ms'])
        if not isinstance(ident,str) or not ident.strip() or ident in ids or not math.isfinite(duration) or duration <= 0:
            raise ValueError('ID hoặc thời lượng clip không hợp lệ')
        ids.add(ident)
        ref = clip['reference']; predictions = clip['predictions']
        if not predictions or (versions is not None and set(predictions) != versions):
            raise ValueError('Mọi phiên bản phải có kết quả trên cùng tập clip')
        versions = set(predictions)
        a = normalized(ref['text']); aw = words(ref['text']); use_wer = clip.get('language') not in ('zh','ja','th','lo','km','my','auto',None)
        for name,p in predictions.items():
            t = totals.setdefault(name, dict(chars=0,char_errors=0,words=0,word_errors=0,reference_speaker_ms=0,missed_ms=0,false_alarm_ms=0,confusion_ms=0,elapsed_seconds=0,audio_seconds=0,peak_rss_mib=None,wer_clips=0))
            for turn in ref['turns']+p['turns']:
                if turn['end_ms']>duration: raise ValueError('Timecode vượt clip')
            d=diarization_error(ref['turns'],p['turns'])
            for k in ('reference_speaker_ms','missed_ms','false_alarm_ms','confusion_ms'): t[k]+=d[k]
            t['chars']+=len(a); t['char_errors']+=distance(a,normalized(p['text']))
            if use_wer:
                t['words']+=len(aw); t['word_errors']+=distance(aw,words(p['text'])); t['wer_clips']+=1
            elapsed=float(p['elapsed_seconds']); rss=p.get('peak_rss_mib')
            if not math.isfinite(elapsed) or elapsed<0 or (rss is not None and (not math.isfinite(rss) or rss<0)): raise ValueError('Telemetry không hợp lệ')
            t['elapsed_seconds']+=elapsed; t['audio_seconds']+=duration/1000
            if rss is not None: t['peak_rss_mib']=max(t['peak_rss_mib'] or 0,rss)
    for t in totals.values():
        t['cer']=t['char_errors']/t['chars'] if t['chars'] else None
        t['wer']=t['word_errors']/t['words'] if t['words'] else None
        t['der']=sum(t[k] for k in ('missed_ms','false_alarm_ms','confusion_ms'))/t['reference_speaker_ms'] if t['reference_speaker_ms'] else None
        t['rtf']=t['elapsed_seconds']/t['audio_seconds']
    return dict(clips=len(ids),versions=totals,scope='Full transcripts; normalized CER; whitespace WER on supported labeled languages; shared speaker labels, zero collar, overlap included; telemetry supplied by operator, not measured by this scorer.')


def main(argv=None):
    parser=argparse.ArgumentParser(description='So sánh ASR và phân vai trên cùng bộ clip có nhãn')
    parser.add_argument('input',type=Path)
    args=parser.parse_args(argv)
    print(json.dumps(evaluate(json.loads(args.input.read_text(encoding='utf-8-sig'))),ensure_ascii=False,indent=2,allow_nan=False))
    return 0

if __name__=='__main__': raise SystemExit(main())
