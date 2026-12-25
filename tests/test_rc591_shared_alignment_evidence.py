from types import SimpleNamespace as NS
import sys
import pytest
from vnvoice import shared_alignment_evidence as ev
from vnvoice.vietnamese_alignment import AlignedWord
from vnvoice.subtitle_ai import transcribe_video

@pytest.fixture
def inputs(tmp_path, monkeypatch):
    source=tmp_path/'video.mp4'; source.write_bytes(b'video')
    model=tmp_path/'model'; model.mkdir()
    for n in ('model.bin','config.json','tokenizer.json'): (model/n).write_bytes(b'model')
    monkeypatch.setattr(ev,'model_path',lambda name:model)
    return source,model

def test_session_hit_skips_decode(inputs, monkeypatch):
    source,_=inputs
    key=ev.evidence_key(source,'zh','small',5,'balanced')
    words=(AlignedWord('你好',100,700),)
    monkeypatch.setitem(sys.modules,'faster_whisper',NS(WhisperModel=lambda *a,**k:pytest.fail('model loaded')))
    import vnvoice.decoded_audio_cache as pcm
    monkeypatch.setattr(pcm,'prepare_audio',lambda *a,**k:pytest.fail('audio decoded'))
    assert transcribe_video(str(source),'zh','small',return_words=True,checkpoint_dir=source.parent,alignment_evidence={'key':key,'words':words})==list(words)

def test_source_and_model_invalidation(inputs):
    source,model=inputs
    key=ev.evidence_key(source,'zh','small',5,'balanced'); data={'key':key,'words':(AlignedWord('你好',100,700),)}
    assert ev.reuse_words(data,key)
    assert ev.reuse_words(data,ev.evidence_key(source,'en','small',5,'balanced')) is None
    assert ev.reuse_words(data,ev.evidence_key(source,'zh','small',1,'balanced')) is None
    (model/'model.bin').write_bytes(b'updated')
    assert ev.reuse_words(data,ev.evidence_key(source,'zh','small',5,'balanced')) is None
    new_key=ev.evidence_key(source,'zh','small',5,'balanced')
    data['key']=new_key
    source.write_bytes(b'new video')
    assert ev.reuse_words(data,ev.evidence_key(source,'zh','small',5,'balanced')) is None

def test_capture_confidence_and_limit(monkeypatch):
    good=NS(avg_logprob=-.3,no_speech_prob=.1,words=[NS(start=.1,end=.7,word='你好')])
    weak=NS(avg_logprob=-1.2,no_speech_prob=.1,words=good.words)
    assert ev.capture_words([good,weak])==(AlignedWord('你好',100,700),)
    monkeypatch.setattr(ev,'MAX_WORDS',1)
    assert ev.capture_words([good,good])==()

def test_cancelled_hit(inputs,monkeypatch):
    source,_=inputs
    monkeypatch.setitem(sys.modules,'faster_whisper',NS(WhisperModel=None))
    with pytest.raises(InterruptedError):
        transcribe_video(str(source),'zh','small',return_words=True,checkpoint_dir=source.parent,alignment_evidence={},cancel=NS(is_set=lambda:True))

@pytest.mark.parametrize("resume,language,enhancement", [(False,'zh','off'),(True,'en','off'),(True,'zh','noise_light')])
def test_cache_miss_uses_normal_decode(inputs,monkeypatch,resume,language,enhancement):
    source,_=inputs
    data={'key':ev.evidence_key(source,'zh','small',5,'balanced'),'words':(AlignedWord('你好',100,700),)}
    monkeypatch.setitem(sys.modules,'faster_whisper',NS(WhisperModel=None))
    import vnvoice.decoded_audio_cache as pcm
    def decode(*a,**k): raise RuntimeError('fresh decode')
    monkeypatch.setattr(pcm,'prepare_audio',decode)
    with pytest.raises(RuntimeError,match='fresh decode'):
        transcribe_video(str(source),language,'small',return_words=True,checkpoint_dir=source.parent if resume else None,alignment_evidence=data,audio_enhancement=enhancement)
