import numpy as np
from vnvoice.background_intelligence import profile, speech_band_view, rank_remaining
from vnvoice.acoustic_intelligence import rescue_regions
from vnvoice.unified_verification import VerificationDirector
from vnvoice.speech_first import RATE


def tone(freq,seconds=1):
    return np.sin(2*np.pi*freq*np.arange(int(seconds*RATE))/RATE).astype(np.float32)


def test_spectral_evidence_and_local_filter():
    x=.3*tone(25)+.02*tone(500)
    assert profile(x)['kind']=='out_of_band'
    y=speech_band_view(x)
    assert y.shape==x.shape and y.dtype==np.float32
    assert np.std(y)<np.std(x)/5
    assert np.dot(y,tone(500))/len(y)>.008
    assert profile(np.zeros(RATE))['kind']=='unknown'
    assert profile(tone(500))['kind']=='stable_spectrum'


def test_rescue_background_is_bounded_and_preserves_offsets():
    x=.3*tone(25,20)+.02*tone(500,20)
    report={}; seen=[]
    def detect(a,t):
        seen.append(a.copy()); return [(100,400)]
    extra,calls=rescue_regions(x,[(0,RATE)],.5,detect,background_report=report)
    assert calls==3 and report['background_rescue_calls']==3
    assert all(a>=RATE and b<=len(x) for a,b in extra)
    assert all(len(a)<=4*RATE for a in seen)
    assert np.max(np.abs(x))>.25


def test_context_budget_reserves_downstream_capacity():
    d=VerificationDirector(60,True)
    chosen,deferred=d.select('whisper_context',[(i,i+5) for i in range(10)],lambda x:x)
    assert len(chosen)==3 and len(deferred)==7
    assert d.report['reserved_seconds']==15
    assert len(d.select('independent',[(i,i+1) for i in range(10)],lambda x:x)[0])==6
    assert len(d.select('ctc',[(i,i+1) for i in range(10)],lambda x:x)[0])==3


def test_routing_never_discards_views():
    views=['channel0','bandpass','channel1']
    assert rank_remaining(views,{'kind':'out_of_band'})==['bandpass','channel0','channel1']
    assert rank_remaining(views,{'kind':'stable_spectrum'})==views


def test_coverage_budget_defers_context_not_isolated_gap(tmp_path):
    import wave
    from test_rc121_coverage import row, Model
    from vnvoice.coverage_asr import audit_coverage
    p=tmp_path/'audio.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE',''))
        f.writeframes((tone(500,3)*1000).astype('<i2').tobytes())
    d=VerificationDirector(3,True)
    d.select('whisper_context',[(0,5)]*3,lambda x:x)
    old=row(1,2,'原文')
    m=Model(['好','好']+['']*20)
    result,report=audit_coverage(m,p,p,[old],'zh',3,{'beam_size':6},contextual=True,adaptive=True,selective=True,verification=d)
    assert report['deferred_context_groups']
    assert report['scanned']==2
    assert old in result and report['recovered']==1
    assert d.report['stages']['whisper_context']['deferred']>0
