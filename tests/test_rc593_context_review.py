from types import SimpleNamespace as S
from vnvoice.cue_review_context import context_windows, core_text


def cue(a,b): return S(start_ms=a,end_ms=b)
def word(a,b,t): return S(start=a,end=b,word=t,probability=.9)
def row(a,b,t,words=(),**kw): return S(start=a,end=b,text=t,words=words,**kw)


def test_context_respects_all_cues_and_divides_gap():
    cues=[cue(0,1000),cue(1600,2600),cue(2800,3800)]
    assert context_windows(cues,[(1,1600,2600),(2,2800,3800)])=={1:(1300,2700),2:(2700,4150)}


def test_long_previous_cue_blocks_left():
    assert context_windows([cue(0,5000),cue(1000,2000),cue(3000,4000)],[(2,3000,4000)])=={2:(3000,4350)}


def test_context_tokens_removed():
    rows=[row(.8,2.2,'before hello after',[word(.8,.9,'before'),word(1.1,1.8,' hello'),word(2.1,2.2,' after')])]
    assert core_text(rows,1000,2000)=='hello'


def test_boundary_word_rejected():
    assert core_text([row(.8,1.8,'hello',[word(.8,1.8,'hello')])],1000,2000)==''


def test_missing_or_incomplete_words_rejected():
    assert core_text([row(.8,1.8,'before hello')],1000,2000)==''
    assert core_text([row(.8,1.8,'before hello',[word(1.1,1.8,'hello')])],1000,2000)==''


def test_full_segment_and_low_confidence():
    assert core_text([row(1.1,1.8,'hello')],1000,2000)=='hello'
    assert core_text([row(1.1,1.8,'hello',avg_logprob=-2)],1000,2000)==''


def test_worker_context_one_inference(tmp_path,monkeypatch):
    import wave, shutil, sys
    from vnvoice import region_asr,model_manager,decoded_audio_cache,region_model_cache
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*16000*4)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *_:dict(ready=True,path=str(tmp_path/'model')))
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    calls=[]
    class Model:
        def transcribe(self,x,**kw):
            calls.append(len(x))
            return iter([row(.1,1.5,'before hello after',[word(.1,.2,'before'),word(.4,1.1,' hello'),word(1.4,1.5,' after')])]),S(language='en')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(Model(),False))
    monkeypatch.setattr(region_model_cache,'touch',lambda:None)
    monkeypatch.setattr(region_model_cache,'reclaim',lambda:None)
    result=region_asr.recognize_cue_regions.__wrapped__(source,[(0,1000,2000)],'en','small',context_bounds={0:(650,2350)})
    assert result==[(0,'hello')]
    assert calls==[27200]


def test_overlapping_rows_and_nonfinite_scores_rejected():
    assert core_text([row(1.1,1.8,'hello'),row(1.5,1.9,'again')],1000,2000)==''
    assert core_text([row(1.1,1.8,'hello',avg_logprob=float('nan'))],1000,2000)==''
