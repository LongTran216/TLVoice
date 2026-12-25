"""Optional offline evidence and same-character emotional voice selection."""
import json
import os
import re
import tempfile
from pathlib import Path
from difflib import SequenceMatcher

EMOTIONS = {'happy':'happy','sad':'sad','angry':'angry','fearful':'fear','fear':'fear','surprised':'surprise','surprise':'surprise','neutral':'neutral','disgusted':'disgust'}

def label(value):
    return EMOTIONS.get(str(value or '').strip('<|> ').lower(), 'unknown')

def norm(text):
    return ''.join(c.casefold() for c in re.sub(r'<\|[^|]*\|>', '', text) if c.isalnum())

def atomic_json(path, data):
    from .atomic_storage import write_json
    write_json(path, data, indent=2, create_parent=True)

def overlapping_cue_indices(cues):
    """All participants in overlapping half-open cue intervals."""
    order=sorted(range(len(cues)),key=lambda i:cues[i].start_ms)
    overlap=set(); active=None
    for i in order:
        c=cues[i]
        if active is not None and c.start_ms<cues[active].end_ms: overlap.update((i,active))
        if active is None or c.end_ms>cues[active].end_ms: active=i
    return overlap


def analyse(wav, cues, recognizer, *, indices=None, compare=False, cancel=None, progress=None, acoustic=False, inference=None, engine="hybrid_sherpa"):
    import soundfile as sf
    import numpy as np
    rows=[]
    overlap=overlapping_cue_indices(cues)
    indices=list(range(len(cues))) if indices is None else list(indices)
    with sf.SoundFile(str(wav)) as f:
        if f.samplerate!=16000 or f.channels!=1: raise ValueError('Cần WAV mono 16 kHz')
        for k,i in enumerate(indices):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phân tích')
            c=cues[i]; row=dict(row=i+1,start_ms=c.start_ms,end_ms=c.end_ms,text=c.text,speaker=getattr(c,'speaker',''),emotion='unknown',status='review')
            a=round(c.start_ms*16); b=round(c.end_ms*16)
            row['reason']='overlap' if i in overlap else 'invalid_or_unsupported_duration' if not (0<=a<b<=f.frames and 6400<=b-a<=480000) else 'low_energy_or_invalid_audio'
            if i not in overlap and 0<=a<b<=f.frames and 6400<=b-a<=480000:
                f.seek(a); x=f.read(b-a,dtype='float32')
                rms=float(np.sqrt(np.mean(x.astype(np.float64)**2)))
                if np.isfinite(x).all() and rms>=.003:
                    from contextlib import nullcontext
                    with inference.attempt(engine,len(x)/16000) if inference is not None else nullcontext():
                        st=recognizer.create_stream(); st.accept_waveform(16000,x); recognizer.decode_stream(st)
                        r=st.result; other=str(r.text or '').strip(); event=str(getattr(r,'event','') or '').strip('<|> ').lower()
                    row.update(reference_text=other,event=event,rms=rms)
                    if acoustic:
                        from .emotion_features import acoustic_features
                        row['acoustics']=acoustic_features(x,cancel=cancel)
                        features=row['acoustics']; active_seconds=features['duration_ms']*features['active_ratio']/1000
                        features['recognized_chars_per_active_second']=round(len(norm(other))/active_seconds,2) if active_seconds>=.2 and event=='speech' else None
                    if compare:
                        aa,bb=norm(c.text),norm(other)
                        row['similarity']=SequenceMatcher(None,aa,bb,autojunk=False).ratio() if aa and bb else 0.
                        row['status']='agreement' if aa and aa==bb else 'review'
                    if event=='speech' and norm(other): row['emotion']=label(getattr(r,'emotion',''))
                    row['reason']='model_label' if row['emotion']!='unknown' else 'uncertain_or_non_speech'
            rows.append(row)
            if progress: progress(k+1,len(indices),'SenseVoice · phân tích câu thoại')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phân tích')
    if acoustic:
        from .emotion_features import speaker_profiles
        speaker_profiles(rows)
    return rows

def load_bank(path):
    data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict): raise ValueError('Voice bank phải là JSON object')
    from .db import get_voice
    for base, variants in data.items():
        if not base or not isinstance(variants,dict): raise ValueError('Voice bank không hợp lệ')
        for emotion,voice in variants.items():
            if emotion not in set(EMOTIONS.values()) or not isinstance(voice,str) or not voice: raise ValueError('Nhãn hoặc tên giọng không hợp lệ')
            record=get_voice(voice)
            if not record or not Path(record['reference_path']).is_file(): raise ValueError('Thiếu mẫu giọng đã đăng ký: '+voice)
    return data

def select_voice(base, row, bank):
    return bank.get(base,{}).get(row.get('emotion','unknown'),base) if base else base

def review_asr(wav, raw, language, report, *, cancel=None, progress=None):
    from .adaptive_asr import suspicious
    from .chinese_asr import resolve_gap_verifier, create_recognizer
    from .video_tools import Cue
    from .precision_asr import valid_interval
    engine,info,warning=resolve_gap_verifier('sensevoice',language)
    if engine=='none': raise ValueError(warning)
    valid=[s for s in raw if valid_interval(s.start,s.end)]
    cues=[Cue(round(s.start*1000),round(s.end*1000),s.text) for s in valid]
    candidates=[i for i,s in enumerate(valid) if suspicious(s)]
    candidates.sort(key=lambda i:getattr(valid[i],'avg_logprob',0))
    selected=[]; budget=120.
    for i in candidates[:100]:
        duration=valid[i].end-valid[i].start
        if .4<=duration<=30 and duration<=budget: selected.append(i); budget-=duration
    rows=analyse(wav,cues,create_recognizer(engine,language,info['path']),indices=selected,compare=True,cancel=cancel,progress=progress) if selected else []
    atomic_json(report,dict(language=language,checked=len(rows),suspect=len(candidates),rows=rows,scope='Evidence only; original transcript unchanged.'))


from .resource_runtime import coordinated_model

@coordinated_model
def analyse_source(source,cues,language,*,cancel=None,progress=None,checkpoint_dir=None):
    """Independent review, no TTS and no voice bank required."""
    from .decoded_audio_cache import prepare_audio
    from .chinese_asr import resolve_gap_verifier, create_recognizer
    from .media_integrity import source_signature, source_unchanged
    from .emotion_features import speaker_profiles
    signature=source_signature(source)
    engine,info,warning=resolve_gap_verifier('sensevoice',language)
    if engine!='sensevoice': raise ValueError(warning or 'Cần SenseVoice')
    with tempfile.TemporaryDirectory(prefix='vnvoice_emotion_') as folder:
        wav=Path(folder)/'source.wav'
        prepare_audio(source,wav,cancel=cancel,checkpoint_dir=checkpoint_dir)
        recognizer=create_recognizer(engine,language,info['path'])
        try: rows=analyse(wav,cues,recognizer,acoustic=True,cancel=cancel,progress=progress)
        finally: del recognizer
    if not source_unchanged(source,signature): raise ValueError('Nguồn đã thay đổi')
    from .emotion_review import seal
    report = seal(dict(rows=rows,profiles=speaker_profiles(rows),scope='Acoustic evidence only; pitch and low-energy pauses are estimates, not emotion confidence.'),source,cues,language)
    if report['source_signature'] != list(signature): raise ValueError('Nguồn đã thay đổi')
    return report
