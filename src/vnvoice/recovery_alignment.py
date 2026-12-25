"""Conservative acoustic timing and speaker checks for approved recovery candidates."""
from .video_tools import Cue
from .speaker_quality import assess_cues


def guard_speakers(candidates, turns):
    windows=[Cue(p['start_ms'],p['end_ms'],p['text']) for p in candidates]
    assessments=assess_cues(windows,turns,conservative=True)
    result=[]
    for p,a in zip(candidates,assessments):
        safe=not a.ambiguous and not a.overlap and not a.alternatives and a.score is not None and a.score>=.70
        result.append(dict(p,speaker_check='consistent' if safe else 'uncertain',speaker_support=a.score,accepted=p['accepted'] and safe))
    return result


def align_candidates(candidates, wav, aligner, *, cancel=None):
    import soundfile as sf
    out=[]
    with sf.SoundFile(str(wav)) as f:
        if f.samplerate!=16000 or f.channels!=1: raise ValueError('CTC cần PCM mono 16 kHz')
        for p in candidates:
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy CTC')
            q=dict(p,timing_status='provisional' if p['output_index'] is None else 'original_asr')
            lo,hi=p['start_ms'],p['end_ms']
            if p['accepted'] and 0<=lo<hi<=len(f)//16 and 600<=hi-lo<=6000:
                f.seek(lo*16); bounds=aligner(f.read((hi-lo)*16,dtype='float32'),p['text'])
                if bounds is not None:
                    a,b=bounds
                    if type(a) is int and type(b) is int and 0<=a<b<=hi-lo and b-a>=300:
                        group=p.get('original_group',[p['original']])
                        # Preserve old speech coverage; never shrink away known fragments.
                        if p['output_index'] is None or (group and lo+a<=min(c['start_ms'] for c in group) and lo+b>=max(c['end_ms'] for c in group)):
                            q.update(aligned_start_ms=lo+a,aligned_end_ms=lo+b,timing_status='ctc_supported')
            out.append(q)
    return out
