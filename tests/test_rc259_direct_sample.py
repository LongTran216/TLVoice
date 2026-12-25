import numpy as np
import pytest
from vnvoice.voice_classifier import direct_sample_usable, vote_windows, UNKNOWN, LABELS

@pytest.mark.parametrize('x',[np.zeros(16000),np.ones(16000),np.full(16000,np.nan),np.zeros(5000)])
def test_unusable(x):
    assert not direct_sample_usable(x)
    flags=[]
    assert vote_windows([x],lambda _:pytest.fail('unexpected inference'),diagnostics=flags,check_quality=True)==(UNKNOWN,0.)
    assert flags==['unusable_voice_sample']

def test_partial_vote_cannot_claim_consensus():
    flags=[]
    result=vote_windows([np.full(16000,.04),np.zeros(16000),np.full(16000,.04)],lambda _:[.99,.01],diagnostics=flags,check_quality=True)
    assert result[0]==UNKNOWN
    assert flags==['unusable_voice_sample']

def test_short_valid_sample():
    assert direct_sample_usable(np.full(5600,.04))
    assert vote_windows([np.full(5600,.04)],lambda _:[.99,.01],check_quality=True)[0]==LABELS[0]

def test_stream_hash(tmp_path,monkeypatch):
    import hashlib
    from pathlib import Path
    from vnvoice import voice_classifier as vc
    data=b'a'*2000000
    p=tmp_path/'model'; p.write_bytes(data)
    monkeypatch.setattr(vc,'model_spec',lambda _:('',hashlib.sha256(data).hexdigest(),''))
    monkeypatch.setattr(Path,'read_bytes',lambda _:pytest.fail('full file read'))
    assert vc.valid_model(p)
    p.write_bytes(b'wrong'); assert not vc.valid_model(p)
