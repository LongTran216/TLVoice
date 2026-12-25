import json
import os
import wave
import numpy as np
import pytest
from vnvoice import speaker_embedding_cache as ec, speaker_result_cache as sc, ocr_region_memory as om
from vnvoice.asr_checkpoint import _checksum

@pytest.mark.parametrize('payload', ['deep','string','bool'])
def test_embedding_bad_cache(tmp_path, monkeypatch, payload):
    monkeypatch.setattr(ec,'version',lambda _: 'test')
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE',raising=False)
    model=tmp_path/'model'; model.write_bytes(b'model')
    calls=[]
    def run(x): calls.append(1); return [1.,2.]
    def new(): return ec.EmbeddingCache(tmp_path/'cache',model,16000,1,lambda _:run)
    x=np.ones(10); a=new(); a(x); a.close()
    p=next((tmp_path/'cache').glob('*/evidence.json'))
    if payload=='deep': p.write_text('['*2000+'0'+']'*2000)
    else:
        v=['1','2'] if payload=='string' else [True,2]
        p.write_text(json.dumps(dict(vector=v,checksum=_checksum([p.parent.name,v]))))
    b=new(); assert b(x)==[1.,2.]; assert len(calls)==2; b.close()
    c=new(); assert c(x)==[1.,2.]; assert len(calls)==2; c.close()

@pytest.mark.parametrize('mutation',['earlier_model','optional_model','audio'])
def test_identity_rejects_changed_inputs(tmp_path,monkeypatch,mutation):
    wav=tmp_path/'a.wav'
    with wave.open(str(wav),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed')); w.writeframes(b'\0\0'*16000)
    seg=tmp_path/'segmentation.onnx'; seg.write_bytes(b'aaa')
    emb=tmp_path/'embedding.onnx'; emb.write_bytes(b'bbb')
    monkeypatch.setattr(sc,'version',lambda _: 'test')
    from vnvoice import speech_pcm_identity as pcm
    digest=pcm.soundfile_digest
    def changed(p,cancel):
        result=digest(p,cancel)
        if p==wav:
            if mutation=='optional_model': (tmp_path/'embedding_verify.onnx').write_bytes(b'new')
            else:
                target=seg if mutation=='earlier_model' else wav
                st=target.stat()
                with target.open('r+b') as f: f.seek(-1,2); f.write(b'z')
                os.utime(target,ns=(st.st_atime_ns,st.st_mtime_ns))
        return result
    monkeypatch.setattr(pcm,'soundfile_digest',changed)
    assert sc.identity(wav,tmp_path,0) is None

class Settings(dict):
    def value(self,k,d): return self.get(k,d)
    def setValue(self,k,v): self[k]=v

@pytest.mark.parametrize('bad',['null','{}','['*2000+'0'+']'*2000])
def test_region_recovery(tmp_path,bad):
    p=tmp_path/'video';p.write_bytes(b'abc'); s=Settings({'ocr/region_history':bad})
    assert om.lookup(s,p) is None
    om.remember(s,p,(0,.7,1,.2)); assert om.lookup(s,p)==(0,.7,1,.2)

@pytest.mark.parametrize('bad',['0001',[False,0,1,1],['0',0,1,1]])
def test_invalid_region(bad): assert om.valid_region(bad) is None
