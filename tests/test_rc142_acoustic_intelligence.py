import wave
import numpy as np
from types import SimpleNamespace as S
from vnvoice.acoustic_intelligence import describe, regional_beam, rescue_regions
from vnvoice.speech_first import scan, transcribe, RATE


def test_acoustic_classes():
    assert describe(np.zeros(3200))['kind']=='digital_silence'
    assert describe(np.full(3200,.001))['kind']=='quiet'
    assert describe(np.full(3200,.2))['kind']=='steady_energy'
    assert describe(np.ones(3200))['kind']=='clipped'
    assert regional_beam(3,describe(np.full(3200,.001)))==5
    assert regional_beam(3,describe(np.zeros(3200)))==3


def test_rescue_preserves_coordinates_and_budget():
    x=np.full(60*RATE,.003,dtype=np.float32); calls=[]
    def detect(a,t):
        calls.append((len(a),t)); return [(100,200)]
    extra,n=rescue_regions(x,[(0,RATE)],.5,detect)
    assert n==3 and sum(c[0] for c in calls)<=12*RATE
    assert all(a>=RATE and b<=len(x) for a,b in extra)
    assert rescue_regions(np.zeros(60*RATE),[],.5,detect)==([],0)


def test_scan_and_chunk_integration(tmp_path):
    p=tmp_path/'x.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','')); f.writeframes(np.full(2*RATE,100,dtype='<i2').tobytes())
    report={}
    spans,total=scan(p,{'threshold':.5},gate=lambda x:[(0,8000)],acoustic_report=report,rescue_gate=lambda x,t:[(0,8000)])
    assert spans==[(0,16000)] and total==32000
    assert report['vad_rescue_calls']==1
    class Model:
        def transcribe(self,a,**kw):
            assert kw['beam_size']==5
            return iter([S(start=.1,end=.3,text='好',words=[])]),S(language='zh')
    rows,_=transcribe(Model(),p,[(0,16000)],'zh',{'beam_size':3,'patience':1},{},acoustic_report=report)
    assert rows[0].text=='好' and report['beam_counts']=={'5':1}


def test_region_model_reuse(tmp_path,monkeypatch):
    from vnvoice import region_model_cache as c
    c.release(); (tmp_path/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(c,'memory_snapshot',lambda:{'available':8*2**30})
    calls=[]
    def factory(*a,**kw): calls.append(1); return object()
    try:
        a,hit=c.acquire(factory,str(tmp_path),2); assert not hit
        b,hit=c.acquire(factory,str(tmp_path),2); assert hit and a is b
        (tmp_path/'model.bin').write_bytes(b'new')
        _,hit=c.acquire(factory,str(tmp_path),2); assert not hit
        monkeypatch.setattr(c,'memory_snapshot',lambda:{'available':2**30})
        _,hit=c.acquire(factory,str(tmp_path),2); assert not hit and c._entry is None
        assert len(calls)==3
    finally: c.release()


def test_source_advisory():
    from vnvoice.recognition_source import classify
    assert classify([{'codec_type':'audio'}])['recommendation']=='asr'
    assert classify([{'codec_type':'video'}])['hard_subtitles']=='unknown'
    assert classify([{'codec_type':'subtitle','codec_name':'ass'}])['recommendation']=='soft'
    assert classify([{'codec_type':'subtitle','codec_name':'hdmv_pgs_subtitle'}])['text_streams']==0


def test_verification_priority_preserves_all_regions():
    from vnvoice.verification_priority import VerificationPriority
    p=VerificationPriority([(RATE,2*RATE),(3*RATE,4*RATE)])
    items=[(0,.5),(.5,1.5),(2,2.5),(3,4)]
    assert p.ordered(items)==[(3,4),(.5,1.5),(0,.5),(2,2.5)]
    assert sorted(p.ordered(items))==sorted(items)
