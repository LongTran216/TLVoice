import itertools
import pytest
from vnvoice.speech_verification import transcript_edit_profile, recovery_content_guard, compare_transcript
from vnvoice.subtitle_benchmark import edit_distance


def test_profiles_match_levenshtein_exhaustively():
    words=[''.join(s) for n in range(5) for s in itertools.product('ab', repeat=n)]
    for a,b in itertools.product(words,repeat=2):
        p=transcript_edit_profile(a,b)
        assert sum(p.values())==edit_distance(a,b)
        assert len(a)-p['deletions']+p['insertions']==len(b)
        assert min(p.values())>=0


def test_equal_length_shift_can_conceal_missing_and_extra_content():
    expected='abcdefghijklmno'
    old=compare_transcript(expected,'xxxxxxxxijklmno')
    new=compare_transcript(expected,'defghijklmnoabc')
    assert new['cer']<old['cer']
    assert new['missing_length']==new['excess_length']==0
    assert transcript_edit_profile(expected,new['observed'])==dict(deletions=3,insertions=3,substitutions=0)
    assert 'deletions' in recovery_content_guard(expected,old,new)
    assert recovery_content_guard(expected,old,compare_transcript(expected,expected)) is None


def test_ties_prefer_substitution():
    assert transcript_edit_profile('ab','ba')==dict(deletions=0,insertions=0,substitutions=2)


def test_work_limit_falls_back_to_length_guard():
    assert transcript_edit_profile('a'*501,'b'*501) is None
    assert recovery_content_guard('a'*600,dict(observed='b'*600),dict(observed='a'*599+'b')) is None

@pytest.mark.parametrize('mode',['narration','dubbing'])
def test_integration(mode,tmp_path,monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace
    import numpy as np
    import soundfile as sf
    from vnvoice.speech_verification import retry_reviewed_chunks
    from vnvoice.dubbing_quality import review_dubbing
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    text='abcdefghijklmno'
    old=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(text,'xxxxxxxxijklmno'))])
    new=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(text,'defghijklmnoabc'))])
    p=tmp_path/'old.wav'; sf.write(p,np.ones(2400)*.1,24000); original=p.read_bytes()
    def synth(t,path,**kw): sf.write(path,np.ones(2000)*.2,24000)
    if mode=='narration':
        report=retry_reviewed_chunks([text],[p],old,synthesize=synth,acceptable=lambda q:True,reviewer=lambda *a,**kw:new)
    else:
        calls=iter([old,new])
        out,report=review_dubbing([SimpleNamespace(text=text)],[p],['voice'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda q:None,retry=True,reviewer=lambda *a,**kw:next(calls))
        assert out[0]==p
    assert p.read_bytes()==original
    assert 'deletions' in report['chunks'][0]['retry_guard']
