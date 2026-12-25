import pytest
from test_rc139_verification_cache import fake
from vnvoice.speech_verification import review_chunks

def test_identical_audio_reuses_transcript_not_score(tmp_path,fake):
    audio,model,c=fake
    copy=tmp_path/'copy.wav'; copy.write_bytes(audio.read_bytes())
    report=review_chunks(['Xin chào','Tạm biệt'],[audio,copy])
    assert c=={'load':1,'calls':1}
    assert report['session_hits']==1 and report['inference_calls']==1
    assert [r['review'] for r in report['chunks']]==[False,True]

def test_different_audio_not_reused(tmp_path,fake):
    audio,model,c=fake
    copy=tmp_path/'copy.wav'; copy.write_bytes(b'different')
    report=review_chunks(['Xin chào']*2,[audio,copy])
    assert report['session_hits']==0 and c['calls']==2

def test_cache_hit_reused_in_session(tmp_path,fake):
    audio,model,c=fake
    review_chunks(['Xin chào'],[audio],checkpoint_dir=tmp_path)
    report=review_chunks(['Xin chào']*3,[audio]*3,checkpoint_dir=tmp_path)
    assert report['cache_hits']==1 and report['session_hits']==2 and report['inference_calls']==0
    assert c['calls']==1

def test_changed_audio_not_reused(tmp_path,fake):
    audio,model,c=fake
    def progress(i,n,msg):
        if i==1: audio.write_bytes(b'changed')
    with pytest.raises(ValueError,match='Audio đã thay đổi'):
        review_chunks(['Xin chào']*2,[audio]*2,progress=progress)
    assert c['calls']==1
    report=review_chunks(['Xin chào']*2,[audio]*2)
    assert report['inference_calls']==1 and c['calls']==2
    assert report['session_hits']==1 and c['calls']==2
