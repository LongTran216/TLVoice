import os
import numpy as np
from vnvoice.asr_checkpoint import checkpoint_path
from vnvoice import speaker_embedding_cache as ec

def test_checkpoint_replaced_model_same_metadata(tmp_path):
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'pcm')
    model=tmp_path/'model'; model.mkdir(); p=model/'weights'; p.write_bytes(b'aaa')
    first=checkpoint_path(tmp_path,wav,model,[])
    st=p.stat(); other=model/'new'; other.write_bytes(b'bbb')
    os.utime(other,ns=(st.st_atime_ns,st.st_mtime_ns)); other.replace(p)
    assert checkpoint_path(tmp_path,wav,model,[]) != first

def test_embedding_memory_reuse_isolated_and_bounded(tmp_path,monkeypatch):
    monkeypatch.setattr(ec,'version',lambda _: 'test')
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE',raising=False)
    model=tmp_path/'model'; model.write_bytes(b'model')
    calls=[]
    def run(x):
        calls.append(1); return np.array([.25,.5])
    c=ec.EmbeddingCache(tmp_path/'cache',model,16000,1,lambda _:run)
    x=np.ones(10); c(x)
    monkeypatch.setattr(c,'_read',lambda *_: (_ for _ in ()).throw(AssertionError('disk read')))
    result=c(x); result[0]=999
    assert c(x)==[.25,.5] and c.memory_hits==2 and len(calls)==1
    for i in range(40): c._remember(str(i),[.25,.5])
    assert len(c._recent)==32
    c.close(); assert not c._recent
