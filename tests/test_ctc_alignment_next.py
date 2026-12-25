import numpy as np
import wave
from vnvoice.ctc_alignment import align_logits, refine_ctc, text_tokens
from vnvoice.video_tools import Cue

def logits(sequence):
    x=np.full((len(sequence),4),-8.0)
    x[np.arange(len(sequence)),sequence]=8
    return x

def test_ctc_blank_and_repeated():
    x=logits([0,1,1,0,1,2,0]); old=x.copy()
    assert align_logits(x,[1,1,2],0)==(1,6)
    assert np.array_equal(x,old)
    assert align_logits(logits([1,1]),[1,1],0) is None
    assert align_logits(logits([0,1,0]),[2],0) is None
    assert align_logits(logits([0,1,0]),[0],0) is None

def test_bad_logits():
    assert align_logits(np.array([[np.nan,1]]),[1],0) is None
    assert align_logits(logits([0,1]),[],0) is None
    assert text_tokens('你，好！')==['你','好']

def test_refine_preserves_metadata_and_rejects_bounds(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','')); w.writeframes(bytes(16000*2*4))
    cues=[Cue(500,1500,'你好',speaker='A'),Cue(2000,3000,'世界',speaker='B')]
    out=refine_ctc(cues,p,lambda pcm,text:(600,1300) if text=='你好' else (-5,900))
    assert (out[0].start_ms,out[0].end_ms,out[0].speaker)==(600,1300,'A')
    assert out[1]==cues[1]

def test_cancellation(tmp_path):
    import threading,pytest
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','')); w.writeframes(bytes(32000))
    cancel=threading.Event();cancel.set()
    with pytest.raises(InterruptedError): refine_ctc([Cue(0,900,'你好')],p,lambda *_:None,cancel=cancel)

def test_model_preflight(tmp_path):
    import pytest
    from vnvoice.ctc_alignment import require_model
    with pytest.raises(RuntimeError,match='alignment.json'): require_model(tmp_path)
    (tmp_path/'alignment.json').write_text('{}')
    with pytest.raises(RuntimeError,match='model.onnx'): require_model(tmp_path)

def test_speaker_independent_samples():
    from vnvoice.speaker_refinement import sample_regions, refine
    turns=[[0,2500,'A'],[0,2500,'A'],[3000,5500,'B'],[6000,8500,'B']]
    assert 'A' not in sample_regions(turns,16000,160000)
    calls=[]
    turns=[[0,2000,'A'],[2200,4200,'A'],[4400,6400,'B'],[6600,8600,'B']]
    assert refine(turns,np.ones(160000),16000,lambda x:calls.append(x) or [1,0])[1]==0
    assert not calls
