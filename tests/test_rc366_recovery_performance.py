import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.music_subtitles import review_music_regions
from vnvoice.gap_batch_asr import recognize_packed
from vnvoice.recovery_policy import context_groups,DecodeBudget
from vnvoice import dialogue_recovery as recovery
from test_rc356_deep_recall import Model,row,wav

OPTS={'beam_size':5,'patience':1}

def long_pcm(path,seconds=180):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(np.full(seconds*16000,1200,dtype='<i2').tobytes())
    return path

def test_real_context_grouping_and_projection(tmp_path):
    p=wav(tmp_path/'a.wav'); regions=[(1000,1500),(2000,2500),(3000,3500)]
    # One real contiguous clip, origin .4; existing context between targets rejected.
    model=Model([[row(.7,1.,'a'),row(1.2,1.4,'old'),row(1.7,2.,'b'),row(2.7,3.,'c')]])
    with wave.open(str(p),'rb') as f: out=recover_residual(model,f,regions,[],'zh',OPTS,mode='balanced')
    assert len(model.calls)==1 and [c.text for c in out]==['a','b','c']
    assert out.deep_report['checked']==3 and out.deep_report['calls']==1
    assert model.calls[0][1]['beam_size']==5

def test_balanced_budget_and_resume(tmp_path):
    p=long_pcm(tmp_path/'a.wav'); regions=[(i*3000,i*3000+500) for i in range(40)]
    model=Model([[] for _ in range(40)]); cache=tmp_path/'cache'; counts=[]
    for _ in range(4):
        with wave.open(str(p),'rb') as f: out=recover_residual(model,f,regions,[],'zh',OPTS,mode='balanced',checkpoint=cache)
        counts.append(out.deep_report['calls']); assert out.deep_report['audio_seconds']<=60
    assert counts==[12,12,12,4] and out.deep_report['deferred']==0
    assert len(model.calls)==40 and out.deep_report['remaining']==40

def test_music_grouping_keeps_repeated_lyrics(tmp_path):
    p=wav(tmp_path/'a.wav'); regions=[(1000,1500),(2000,2500)]
    m=Model([[row(.7,1.,'唱'),row(1.7,2.,'唱')]])
    with wave.open(str(p),'rb') as f: out=review_music_regions(m,f,regions,'zh',OPTS,mode='fast',enhance=True)
    assert [c.text for c in out]==['唱','唱'] and len(m.calls)==1
    assert out.deep_report['alternate_calls']==0
    assert not m.calls[0][1]['vad_filter']

def test_music_budget_primary_before_alternate(tmp_path):
    p=long_pcm(tmp_path/'a.wav'); regions=[(i*3000,i*3000+500) for i in range(12)]
    m=Model([[] for _ in range(24)]); cache=tmp_path/'cache'
    with wave.open(str(p),'rb') as f: first=review_music_regions(m,f,regions,'zh',OPTS,mode='balanced',enhance=True,checkpoint=cache)
    assert first.deep_report['checked']==12 and first.deep_report['alternate_deferred']==12
    assert first.deep_report['calls']==12
    with wave.open(str(p),'rb') as f: second=review_music_regions(m,f,regions,'zh',OPTS,mode='balanced',enhance=True,checkpoint=cache)
    assert second.deep_report['reused']==12 and second.deep_report['alternate_calls']==12
    with wave.open(str(p),'rb') as f: third=review_music_regions(m,f,regions,'zh',OPTS,mode='balanced',enhance=True,checkpoint=cache)
    assert third.deep_report['calls']==0 and len(m.calls)==24

def test_fast_skip_alternate_and_accept_short(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache,model_manager,region_asr
    p=wav(tmp_path/'a.wav'); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(p.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    m=Model([[row(.01,.12,'啊')]]); m.close=lambda retain:None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:m)
    out=recovery.recognize_timeline_regions.__wrapped__(p,[(1000,1150)],'zh','small',packed=True,deep=True,recovery_mode='fast')
    assert len(m.calls)==1 and len(out)==1 and out[0].text=='啊'

def test_fast_no_retry(tmp_path):
    p=wav(tmp_path/'a.wav'); m=Model([[]]); progress=[]
    with wave.open(str(p),'rb') as f: assert recognize_packed(m,f,[(1000,2000)],'zh',OPTS,retry=False,progress=lambda a,b,c:progress.append(a/b))==[]
    assert len(m.calls)==1 and progress==sorted(progress) and progress[-1]==1

def test_groups_cap_and_budget():
    groups=list(context_groups([(i*600,i*600+500) for i in range(65)],40000,1200))
    assert len(groups)==2 and all(hi-lo<=25000 for lo,hi,_ in groups)
    assert sum(len(g) for _,_,g in groups)==65
    b=DecodeBudget(2,5); assert b.claim(3) and not b.claim(3) and b.claim(2) and not b.claim(.1)
