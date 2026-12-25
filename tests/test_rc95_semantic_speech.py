from types import SimpleNamespace as S
from vnvoice.semantic_speech import reconstruct
from vnvoice.speaker_diarization import SpeakerTurn

def row(*items):
    words=[S(start=a,end=b,word=t) for a,b,t in items]
    return S(start=words[0].start,end=words[-1].end,text=''.join(w.word for w in words),words=words,avg_logprob=-.2,no_speech_prob=.1)

def test_punctuation():
    r=row((0,1,'你好。'),(1.1,2,'再见！'))
    out,report=reconstruct([r]); assert [x.text for x in out]==['你好。','再见！']; assert report['split_boundaries']==1

def test_speaker_change():
    r=row((0,1,'你是谁'),(1.2,2,'我是青儿'))
    out,_=reconstruct([r],[SpeakerTurn(0,1000,'A'),SpeakerTurn(1200,2000,'B')]); assert len(out)==2

def test_merge_with_evidence():
    rows=[row((0,.3,'我男')),row((.4,1.8,'朋友就在外面'))]
    out,report=reconstruct(rows,[SpeakerTurn(0,1800,'A')]); assert len(out)==1 and out[0].text=='我男朋友就在外面' and report['merged_fragments']==1
    assert len(reconstruct(rows)[0])==2

def test_interjection_and_overlap():
    rows=[row((0,.3,'啊')),row((.4,1.8,'你来了'))]
    assert len(reconstruct(rows,[SpeakerTurn(0,1800,'A')])[0])==2
    rows[0]=row((0,.3,'我男'))
    assert len(reconstruct(rows,[SpeakerTurn(0,1800,'A'),SpeakerTurn(200,600,'B')])[0])==2

def test_incomplete_words():
    r=row((0,1,'你好。'),(1.1,2,'再见')); r.text+='朋友'
    assert reconstruct([r])[0]==[r]

def test_guard_alignment():
    from vnvoice.semantic_speech import guard_alignment
    from vnvoice.video_tools import Cue
    old=[Cue(1000,2000,'你好')]; new=[Cue(1000,2300,'你好')]
    assert guard_alignment(old,new,[SpeakerTurn(1000,2000,'A'),SpeakerTurn(2100,2500,'B')])==(old,1)

def test_unknown_turn_blocks_merge():
    rows=[row((0,.3,'我男')),row((.4,1.8,'朋友就在外面'))]
    assert len(reconstruct(rows,[SpeakerTurn(0,1800,'A'),SpeakerTurn(300,500,'Chưa rõ')])[0])==2

def test_region_absolute(tmp_path,monkeypatch):
    import sys,wave
    from vnvoice import model_manager,decoded_audio_cache,production_runtime
    from vnvoice.region_asr import recognize_region
    source=tmp_path/'source.mp4'; source.write_bytes(b'fake')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':'fake'})
    monkeypatch.setattr(production_runtime,'release_tts',lambda:None)
    def prepare(source,target,**kw):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*4))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    class Model:
        def __init__(self,*a,**kw): assert kw['local_files_only']
        def transcribe(self,x,**kw):
            assert len(x)==16000 and kw['language']=='zh' and not kw['vad_filter']
            return iter([row((.1,.8,'你好'))]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    assert recognize_region(source,2000,3000,'zh','medium')=='你好'

def test_region_worker_wiring():
    from pathlib import Path
    import ast
    tree=ast.parse((Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8'))
    method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_launch_worker')
    code=ast.unparse(method)
    assert 'fn in (transcribe_video, recognize_region)' in code
    assert "kwargs['cancel'] = self.cancel_event" in code
    assert "kwargs['progress'] = lambda done, total, stage: self.progress_signal.emit(done, total, stage)" in code
