from types import SimpleNamespace as S
import wave
import threading
import pytest
from vnvoice.speech_first import RATE, scan, plan, uncovered, transcribe


def wav(path, seconds):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','')); f.writeframes(bytes(seconds*RATE*2))
    return path


def test_plan_context_and_limit():
    spans=[(RATE,2*RATE),(3*RATE,4*RATE),(10*RATE,70*RATE)]
    chunks=plan(spans,80*RATE)
    assert chunks[0]==(12000,68000)
    assert all(0<b-a<=25*RATE for a,b in chunks)
    assert all(b<=c for (a,b),(c,d) in zip(chunks,chunks[1:]))
    assert chunks[-1][1]==70*RATE+4000


def test_scan_overlap(tmp_path):
    p=wav(tmp_path/'a.wav',65)
    count=[]
    def gate(x):
        count.append(len(x)); return [(0,len(x))]
    spans,total=scan(p,{},gate=gate)
    assert len(count)==2 and spans==[(0,total)] and total==65*RATE


def test_absolute_words(tmp_path):
    p=wav(tmp_path/'a.wav',20)
    calls=[]
    class Model:
        def transcribe(self,x,**kw):
            calls.append(kw)
            return iter([S(start=.2,end=.9,text='好',words=[S(start=.2,end=.9,word='好',probability=.9)])]),S(language='zh')
    rows,lang=transcribe(Model(),p,[(2*RATE,4*RATE),(12*RATE,15*RATE)],'auto',{'beam_size':5,'patience':1}, {})
    assert lang=='zh' and [r.start for r in rows]==[2.2,12.2]
    assert rows[1].words[0].end==12.9
    assert calls[0]['language'] is None and calls[1]['language']=='zh' and not calls[0]['vad_filter']


def test_missing():
    assert uncovered([(0,4*RATE)], [S(start=1,end=2,text='好'),S(start=1.5,end=3,text='啊')])==[(0,RATE),(3*RATE,4*RATE)]


def test_cancel(tmp_path):
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): scan(wav(tmp_path/'a.wav',1),{},cancel=event,gate=lambda x:[])


def test_empty_and_short():
    assert plan([],RATE)==[]
    assert plan([(0,1600)],RATE)==[(0,5600)]


def test_entrypoint(tmp_path,monkeypatch):
    import sys
    from vnvoice import subtitle_ai, speech_first, model_manager, asr_runtime, adaptive_asr, production_runtime
    source=tmp_path/'source.mp4'; source.write_bytes(b'fake')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(model),'missing':[]})
    monkeypatch.setattr(production_runtime,'release_tts',lambda:None)
    monkeypatch.setattr(asr_runtime,'extract_audio',lambda source,target,cancel=None: wav(target,10) and {})
    monkeypatch.setattr(speech_first,'scan',lambda *a: ([(2*RATE,4*RATE)],10*RATE))
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda model,wav,rows,*args,**kwargs:rows)
    calls=[]
    class Model:
        def __init__(self,*a,**kw): pass
        def transcribe(self,x,**kw):
            calls.append(kw)
            return iter([S(start=.5,end=1.5,text='你好',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    opts=dict(language='zh',recognition_mode='speech_first',gap_recovery=False,alignment_mode='fast',checkpoint_dir=tmp_path/'cache')
    first=subtitle_ai.transcribe_video(str(source),**opts)
    second=subtitle_ai.transcribe_video(str(source),**opts)
    assert first==second and first[0].start_ms==2250 and len(calls)==1


def test_speaker_boundaries():
    from vnvoice.speech_first import speaker_evidence
    from vnvoice.speaker_diarization import SpeakerTurn
    turns=[SpeakerTurn(0,19000,'A'),SpeakerTurn(20000,41000,'B'),SpeakerTurn(40000,45000,'C')]
    spans,cuts=speaker_evidence(turns,50*RATE)
    assert cuts==[19500*16]
    assert spans==[(0,19000*16),(20000*16,45000*16)]
    assert plan([(0,45*RATE)],50*RATE,boundaries=cuts)[0][1]==19500*16


def test_recovery_reuses_map(tmp_path):
    from vnvoice.asr_recovery import recover_gaps
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','')); f.writeframes(b'\x01\x00'*20*RATE)
    class Model:
        def transcribe(self,x,**kw):
            return iter([S(start=.1,end=.8,text='你好',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),None
    def forbidden(x): pytest.fail('must not rerun VAD')
    rows=recover_gaps(Model(),p,[],'zh',20,{'beam_size':4},gate=forbidden,speech_spans=[(5*RATE,6*RATE)],fraction=.5)
    assert len(rows)==1 and rows[0].start==5.1


def test_speaker_mode_entrypoint(tmp_path,monkeypatch):
    import sys, json
    from vnvoice import subtitle_ai, speech_first, model_manager, asr_runtime, adaptive_asr, production_runtime, speaker_diarization
    source=tmp_path/'source.mp4'; source.write_bytes(b'fake')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(model),'missing':[]})
    monkeypatch.setattr(production_runtime,'release_tts',lambda:None)
    monkeypatch.setattr(asr_runtime,'extract_audio',lambda source,target,cancel=None: wav(target,10) and {})
    monkeypatch.setattr(speech_first,'scan',lambda *a: ([(2*RATE,4*RATE)],10*RATE))
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda model,wav,rows,*args,**kwargs:rows)
    calls=[]
    def diarize(path, **kw):
        assert path.endswith('speech.wav')
        calls.append('speaker')
        return [speaker_diarization.SpeakerTurn(6000,8000,'Speaker 1')]
    monkeypatch.setattr(speaker_diarization,'diarize_video',diarize)
    class Model:
        def __init__(self,*a,**kw): calls.append('whisper')
        def transcribe(self,x,**kw):
            return iter([S(start=.5,end=1.5,text='你好',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    opts=dict(language='zh',recognition_mode='speech_first_speaker',gap_recovery=False,alignment_mode='fast',checkpoint_dir=tmp_path/'cache')
    subtitle_ai.transcribe_video(str(source),**opts)
    assert calls==['speaker','whisper']
    report=json.loads(next((tmp_path/'cache').rglob('coverage.json')).read_text())
    assert report['speech_spans']==[[32000,64000],[96000,128000]]
    assert report['speaker_turns'][0]['speaker']=='Speaker 1'


def test_resume_completed_chunk_after_cancel(tmp_path):
    p=wav(tmp_path/'a.wav',10)
    cache=tmp_path/'cache'; event=threading.Event(); calls=[]
    class Model:
        def transcribe(self,x,**kw):
            calls.append(1)
            if len(calls)==2: event.set()
            return iter([S(start=.2,end=.8,text='你好',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='zh')
    model=Model(); chunks=[(0,2*RATE),(5*RATE,7*RATE)]
    with pytest.raises(InterruptedError):
        transcribe(model,p,chunks,'zh',{'beam_size':4,'patience':1},{},cancel=event,checkpoint_folder=cache)
    assert len(list(cache.glob('speech-*.json')))==1
    event.clear()
    rows,lang=transcribe(model,p,chunks,'zh',{'beam_size':4,'patience':1},{},cancel=event,checkpoint_folder=cache)
    assert len(rows)==2 and len(calls)==3 and lang=='zh'
