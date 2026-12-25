import pytest
from vnvoice.speech_verification import adjacent_repeat_profile, repeat_regression, recovery_content_guard, compare_transcript

@pytest.mark.parametrize('text,phrase,count',[
 ('xin chào xin chào', ('xin','chào'),1),
 ('đi đi đi', ('đi',),2),
 ('XIN CHÀO, xin chào!', ('xin','chào'),1),
 ('đi đi đi đi', ('đi',),3),
])
def test_profiles(text,phrase,count):
    assert adjacent_repeat_profile(text)[phrase]==count

def test_reference_repetition_is_not_error():
    assert not repeat_regression('đi đi đi','đi','đi đi đi')
    assert not repeat_regression('xin chào xin chào','xin chào','xin chào xin chào')

def test_old_repetition_is_not_new_regression():
    assert not repeat_regression('xin chào','xin chào xin chào','xin chào xin chào')
    assert not repeat_regression('đi','đi','đi đi')

def test_new_repetition():
    assert repeat_regression('xin chào mọi người','xin chào mọi người','xin chào xin chào mọi người')
    assert repeat_regression('đi thôi','đi thôi','đi đi đi thôi')

def test_bounded_and_unicode():
    assert adjacent_repeat_profile('a '*4097) is None
    assert adjacent_repeat_profile('a'*65537) is None
    assert adjacent_repeat_profile('chào cha\u0300o')[('chào',)]==1
    assert not repeat_regression('a '*4097,'a','a a a')

def test_guard_detects_short_repeat_below_character_threshold():
    expected='Tôi đang đi qua đường rồi về nhà để nghỉ ngơi sau một ngày dài làm việc rất mệt mỏi và bận rộn.'
    old=compare_transcript(expected,'x'*len(expected))
    new=compare_transcript(expected,expected.replace('đi qua','đi qua đi qua'))
    assert new['cer']<old['cer']
    assert 'repetition' in recovery_content_guard(expected,old,new)
    assert recovery_content_guard(expected,old,compare_transcript(expected,expected)) is None

@pytest.mark.parametrize('mode',['narration','dubbing'])
def test_integrated_repeat_guard(mode,tmp_path,monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace
    import numpy as np
    import soundfile as sf
    from vnvoice.speech_verification import retry_reviewed_chunks
    from vnvoice.dubbing_quality import review_dubbing
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    text='Tôi đang đi qua đường rồi về nhà để nghỉ ngơi sau một ngày dài làm việc rất mệt mỏi và bận rộn.'
    old=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(text,'x'*len(text)))])
    new=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(text,text.replace('đi qua','đi qua đi qua')))])
    p=tmp_path/'old.wav'; sf.write(p,np.ones(2400)*.1,24000); original=p.read_bytes()
    def synth(t,path,**kw): sf.write(path,np.ones(2000)*.2,24000)
    if mode=='narration':
        report=retry_reviewed_chunks([text],[p],old,synthesize=synth,acceptable=lambda q:True,reviewer=lambda *a,**kw:new)
    else:
        calls=iter([old,new])
        out,report=review_dubbing([SimpleNamespace(text=text)],[p],['voice'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda q:None,retry=True,reviewer=lambda *a,**kw:next(calls))
        assert out[0]==p
    assert p.read_bytes()==original
    assert 'repetition' in report['chunks'][0]['retry_guard']
