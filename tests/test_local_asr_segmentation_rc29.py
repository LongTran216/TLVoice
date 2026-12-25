import numpy as np
from vnvoice.local_asr_segmentation import split_long_span, accept_children

def test_acoustic_valley():
    x=np.full(16000*9,.1,dtype=np.float32)
    x[16000*3:16000*3+2400]=0
    x[16000*6:16000*6+2400]=0
    spans=split_long_span(x,0,len(x))
    assert len(spans)==3 and spans[0][0]==0 and spans[-1][1]==len(x)
    assert all(a[1]==b[0] for a,b in zip(spans,spans[1:]))
    assert 3*16000 <= spans[0][1] <= 3*16000+2400

def test_no_evidence_no_cut():
    x=np.full(16000*9,.1,dtype=np.float32)
    assert split_long_span(x,0,len(x))==[(0,len(x))]

def test_text_guard():
    assert accept_children('你好，今天去哪里？',['你好','今天去哪里？'])
    assert not accept_children('你好，今天去哪里？',['你好',''])
    assert not accept_children('你好，今天去哪里？',['你好','完全不同的话'])

def test_decode_integration(tmp_path):
    import soundfile as sf
    from types import SimpleNamespace as S
    from vnvoice.chinese_asr import decode_wav
    x=np.full(16000*7,.1,dtype=np.float32); x[48000:50400]=0
    p=tmp_path/'x.wav'; sf.write(p,x,16000)
    class R:
        calls=0
        def create_stream(self): return S(accept_waveform=lambda *args:None,result=S(text=''))
        def decode_stream(self,s):
            s.result.text=['你好，今天去哪里？','你好','今天去哪里？'][self.calls]; self.calls+=1
    out=decode_wav(p,R(),lambda x:[(0,len(x))])
    assert len(out)==2 and out[0].end_ms==out[1].start_ms and out[-1].end_ms==7000

def test_redecode_reject_keeps_parent(tmp_path):
    import soundfile as sf
    from types import SimpleNamespace as S
    from vnvoice.chinese_asr import decode_wav
    x=np.full(16000*7,.1,dtype=np.float32); x[48000:50400]=0
    p=tmp_path/'x.wav'; sf.write(p,x,16000)
    class R:
        calls=0
        def create_stream(self): return S(accept_waveform=lambda *args:None,result=S(text=''))
        def decode_stream(self,s):
            s.result.text=['你好，今天去哪里？','你好',''][self.calls]; self.calls+=1
    out=decode_wav(p,R(),lambda x:[(0,len(x))])
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(0,7000,'你好，今天去哪里？')]
