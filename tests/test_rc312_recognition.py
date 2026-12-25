import numpy as np
import pytest
from vnvoice.video_ocr import ExactFrameCache
from vnvoice.dynamic_visual import uniform_light_shift

def test_flat_skip_only_when_enabled():
    calls=[]
    def read(x):
        calls.append(1); return 'text',.9
    c=ExactFrameCache(read); img=np.zeros((30,60),np.uint8)
    assert c(img)==('text',.9)
    c=ExactFrameCache(read); c.skip_flat=True
    assert c(img)==('',0.) and c.calls==0
    img[0,0]=1
    assert c(img)==('text',.9) and c.calls==1

def test_prefetch_flat_and_requested_capacity():
    class Reader:
        def batch(self,imgs,cancel=None): return [('text',.9)]*len(imgs)
        def __call__(self,img): return 'text',.9
    c=ExactFrameCache(Reader(),capacity=2); c.skip_flat=True
    a=np.zeros((10,10),np.uint8); b=a.copy(); b[0,0]=2; d=b.copy();d[0,0]=3
    c(b);c(d);c.prefetch([b,a]); assert c(b)==('text',.9) and c(a)==('',0.) and c.calls==2
    with pytest.raises(ValueError): c.prefetch([a,b,d])

def test_light_parity():
    rng=np.random.default_rng(312)
    for _ in range(100):
        a=rng.integers(10,240,(24,32),dtype=np.uint8);b=(a.astype(int)+rng.integers(-5,6)).astype(np.uint8)
        if rng.random()<.5:b[4,5]^=1
        delta=a.astype(np.int16)-b.astype(np.int16)
        assert uniform_light_shift(a,b)==(delta.min()==delta.max() and abs(delta.min())<=3)

def test_consensus_no_model_discovery(tmp_path,monkeypatch):
    from vnvoice import chinese_asr
    from vnvoice.asr_consensus import apply_consensus
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda *a:pytest.fail('model discovery unnecessary'))
    assert apply_consensus('fake',[],'zh',tmp_path/'report.json')==[]

def test_evidence_reuses_fingerprint(tmp_path,monkeypatch):
    from vnvoice import asr_evidence_cache as m, resource_runtime as r
    from vnvoice.video_tools import Cue
    from vnvoice.asr_checkpoint import AudioFingerprintSession
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    reports=[]; original=AudioFingerprintSession.digest
    def count(self,*a,**kw):
        value=original(self,*a,**kw); reports.append(dict(self.report)); return value
    monkeypatch.setattr(AudioFingerprintSession,'digest',count)
    wav=tmp_path/'a.wav';wav.write_bytes(b'pcm'); model=tmp_path/'model';model.write_bytes(b'model')
    rows=[dict(row=1,reference_text='x',event='speech')]
    assert m.evidence(wav,[Cue(0,1000,'x')],[0],'sensevoice','zh',model,lambda:rows,checkpoint_dir=tmp_path/'cache')==rows
    assert reports[-1]['pcm_hash_reads']==1 and reports[-1]['pcm_hash_hits']>=2

def test_speaker_metadata_same_size_mtime(tmp_path,monkeypatch):
    import os
    from vnvoice import speaker_embedding_cache as m
    monkeypatch.setattr(m,'version',lambda _: 'test')
    model=tmp_path/'model';model.write_bytes(b'old'); st=model.stat()
    cache=m.EmbeddingCache(tmp_path/'cache',model,16000,1,lambda _: lambda x:[1.,2.])
    cache(np.ones(10));model.write_bytes(b'new');os.utime(model,ns=(st.st_atime_ns,st.st_mtime_ns))
    with pytest.raises(RuntimeError): cache(np.ones(10))

def test_native_single_file_no_stdin(monkeypatch):
    import shutil, subprocess
    from vnvoice import video_ocr
    if not shutil.which('tesseract'): pytest.skip('native OCR unavailable')
    original=subprocess.Popen; calls=[]
    def launch(args,*a,**kw):
        if '-l' in args and '--psm' in args:
            calls.append(args[1]); assert kw.get('stdin')==subprocess.DEVNULL
        return original(args,*a,**kw)
    monkeypatch.setattr(video_ocr.subprocess,'Popen',launch)
    assert video_ocr.tesseract_reader('eng')(np.full((80,420),255,np.uint8))==('',0.)
    assert calls and all(p!='stdin' for p in calls)
