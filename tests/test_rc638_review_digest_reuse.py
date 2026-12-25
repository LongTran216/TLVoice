import pytest
from test_rc139_verification_cache import fake
from vnvoice.speech_verification import review_chunks


def test_same_audio_hash_once_plus_verification(tmp_path,fake):
    audio,model,c=fake
    report=review_chunks(['Xin chào','Tạm biệt']*5,[audio]*10)
    assert report['audio_hash_reads']==2
    assert report['digest_reuses']==9
    assert report['inference_calls']==1
    assert [r['review'] for r in report['chunks']]==[False,True]*5


def test_distinct_paths_still_content_matched(tmp_path,fake):
    audio,model,c=fake
    other=tmp_path/'copy.wav'; other.write_bytes(audio.read_bytes())
    report=review_chunks(['Xin chào']*4,[audio,other,audio,other])
    assert report['audio_hash_reads']==3
    assert report['digest_reuses']==2
    assert report['inference_calls']==1


def test_mutation_invalidates_digest(tmp_path,fake):
    audio,model,c=fake
    def progress(i,n,msg):
        if i==1: audio.write_bytes(b'changed')
    with pytest.raises(ValueError,match='Audio đã thay đổi'):
        review_chunks(['Xin chào']*3,[audio]*3,progress=progress)
    assert c['calls']==1
    report=review_chunks(['Xin chào']*3,[audio]*3)
    assert report['inference_calls']==1 and c['calls']==2
    assert report['audio_hash_reads']==2
    assert report['digest_reuses']==2


def test_persistent_hit_no_model_and_one_hash(tmp_path,fake):
    audio,model,c=fake
    review_chunks(['Xin chào'],[audio],checkpoint_dir=tmp_path)
    report=review_chunks(['Xin chào']*12,[audio]*12,checkpoint_dir=tmp_path)
    assert report['audio_hash_reads']==1
    assert report['digest_reuses']==11
    assert report['inference_calls']==0
    assert c=={'load':1,'calls':1}
