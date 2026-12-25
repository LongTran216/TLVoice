import wave
import threading
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice import music_subtitles as m
from vnvoice import dialogue_recovery as r
from vnvoice.video_tools import Cue
from test_rc356_deep_recall import Model,row,wav


def test_music_options():
    assert m.music_content('music') and m.music_content('mixed') and not m.music_content('dialogue')
    with pytest.raises(ValueError): m.music_content('invalid')
    opts=m.lyrics_options('auto',{'beam_size':5,'patience':1})
    assert opts['language'] is None and opts['vad_filter'] is False and opts['hallucination_silence_threshold'] is None


def test_repeat_lyrics_and_sustained_bounds(tmp_path):
    p=wav(tmp_path/'a.wav'); first=row(1,2,'啦啦啦',[S(start=1.3,end=1.7,word='啦啦啦',probability=.9)])
    second=row(2.1,3,'啦啦啦'); second.avg_logprob=-1.2
    assert [(c.start_ms,c.end_ms,c.text) for c in m.lyrics_cues([first,second],p)]==[(1000,2000,'啦啦啦'),(2100,3000,'啦啦啦')]
    assert not m.lyrics_cues([first],wav(tmp_path/'zero.wav',True))


def test_music_scan_nonzero_not_vad(tmp_path):
    p=tmp_path/'mixed.wav'
    x=np.zeros(16000*3,dtype='<i2'); x[16000:32000]=1000
    with wave.open(str(p),'wb') as f: f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    out=m.scan_music_gaps(p,[Cue(1200,1600,'old')]); assert out['mode']=='music_gap_scan'
    assert out['speech_spans']==[(16000,19200),(25600,32000)]
    from vnvoice.media_integrity import source_signature
    from vnvoice.speech_workspace import build_speech_map,validated_spans
    stamp=build_speech_map(out,p,source_signature(p)); assert validated_spans(stamp,p,3000)==((1000,1200),(1600,2000))


def test_music_review_context_and_cache(tmp_path):
    p=wav(tmp_path/'a.wav'); model=Model([[row(.61,.73,'啊')],[row(.7,1.1,'啦啦啦')]])
    opts={'beam_size':5,'patience':1}; regions=[(1000,1150),(3000,4000)]
    with wave.open(str(p),'rb') as f: out=m.review_music_regions(model,f,regions,'zh',opts,checkpoint=tmp_path/'cache')
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1010,1130,'啊'),(3100,3500,'啦啦啦')]
    assert all(not kw['vad_filter'] for _,kw in model.calls)
    assert out.deep_report['remaining']==2 and out.deep_report['remaining_ms']==600
    empty=Model([])
    with wave.open(str(p),'rb') as f: reused=m.review_music_regions(empty,f,regions,'zh',opts,checkpoint=tmp_path/'cache')
    assert reused==out and reused.deep_report['reused']==2 and not empty.calls


def test_music_alternate_filter(tmp_path):
    p=wav(tmp_path/'a.wav'); model=Model([[],[row(.7,1.1,'歌词')]])
    with wave.open(str(p),'rb') as f: out=m.review_music_regions(model,f,[(1000,2000)],'zh',{'beam_size':5,'patience':1},enhance=True)
    assert len(out)==1 and out.deep_report['alternate_calls']==1 and len(model.calls)==2


def test_music_review_budget_resume(tmp_path):
    p=wav(tmp_path/'a.wav'); regions=[(i*200,i*200+100) for i in range(40)]; opts={'beam_size':5,'patience':1}
    model=Model([[] for _ in range(40)]); cache=tmp_path/'cache'
    for n,checked,reused in [(0,32,0),(1,8,32),(2,0,40)]:
        with wave.open(str(p),'rb') as f: out=m.review_music_regions(model,f,regions,'zh',opts,checkpoint=cache)
        assert not out and out.deep_report['checked']==checked and out.deep_report['reused']==reused
    assert len(model.calls)==40


def test_music_primary_worker_real_pcm(tmp_path,monkeypatch):
    from vnvoice import model_manager,region_asr,subtitle_ai
    p=wav(tmp_path/'a.wav'); mp=tmp_path/'model'; mp.mkdir(); (mp/'config.json').write_text('{}')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    model=Model([[row(1,2,'唱'),row(2.1,3,'唱')]]); model.close=lambda retain:None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:model)
    coverage={}; progress=[]
    args=dict(content_type='music',model_size='small',language='zh',coverage_out=coverage,checkpoint_dir=tmp_path/'cache',progress=lambda a,b,c: progress.append(a/b))
    out=subtitle_ai.transcribe_video.__wrapped__(str(p),**args)
    assert [c.text for c in out]==['唱','唱'] and coverage['lyrics_profile']['vad_filter'] is False
    assert progress==sorted(progress) and progress[-1]==1 and len(model.calls)==1
    out2=subtitle_ai.transcribe_video.__wrapped__(str(p),**args)
    assert out==out2 and len(model.calls)==1 and coverage['lyrics_profile']['primary_cache_hit']


def test_music_worker_gap_and_cancel(tmp_path,monkeypatch):
    from vnvoice import model_manager,region_asr,decoded_audio_cache
    p=wav(tmp_path/'a.wav'); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(p.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    model=Model([[row(.61,.73,'啊')]]); model.close=lambda retain:None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:model)
    out=r.recognize_timeline_regions.__wrapped__(p,[(1000,1150)],'zh','small',content_type='mixed')
    assert len(out)==1 and out[0].text=='啊'
    stop=threading.Event(); stop.set()
    with wave.open(str(p),'rb') as f,pytest.raises(InterruptedError): m.review_music_regions(model,f,[(1000,1150)],'zh',{'beam_size':5,'patience':1},cancel=stop)


def test_lyric_projection_repeated_and_boundaries():
    repeated=row(.61,.73,'啦啦啦'); repeated.compression_ratio=4
    assert m.project_lyric_row(repeated,400,1000,1150,1.35).text=='啦啦啦'
    assert m.project_lyric_row(row(.3,.73,'旧啦'),400,1000,1150,1.35) is None


def test_independent_reports_short_remaining(tmp_path):
    from vnvoice.independent_gap_review import independent_review
    p=wav(tmp_path/'a.wav')
    with wave.open(str(p),'rb') as f: out=independent_review(f,[(1000,1150)],[],'zh','sensevoice')
    assert out.independent_report['remaining']==1 and out.independent_report['short_remaining']==1


def test_stem_requires_same_sample_clock(tmp_path,monkeypatch):
    from vnvoice import model_manager,region_asr
    p=wav(tmp_path/'a.wav'); stem=wav(tmp_path/'vocal.wav'); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    model=Model([[row(1,2,'唱')]]); model.close=lambda retain:None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:model)
    coverage={}; assert m.transcribe_lyrics(p,'zh','small',5,'manual','music',vocal_stem=stem,coverage_out=coverage)
    assert coverage['lyrics_profile']['imported_vocal_stem'] and not coverage['lyrics_profile']['source_separation']
    with wave.open(str(stem),'wb') as f: f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*16000)
    with pytest.raises(ValueError,match='số mẫu'): m.transcribe_lyrics(p,'zh','small',5,'manual','music',vocal_stem=stem)


def test_uncertain_lyrics_remain_reviewable(tmp_path):
    p=wav(tmp_path/'a.wav'); weak=row(1,2,'唱'); weak.avg_logprob=-1.2
    flagged=set(); assert len(m.lyrics_cues([weak],p,uncertain=flagged))==1 and flagged=={0}


def test_enhanced_lrc_native_word_evidence_and_fallback(tmp_path):
    from vnvoice.video_tools import parse_lrc
    p=wav(tmp_path/'a.wav'); evidence={}
    w=[S(start=1.2,end=1.5,word='Ánh',probability=.9),S(start=1.6,end=1.9,word=' sao',probability=.9)]
    cues=m.lyrics_cues([row(1,2,'Ánh sao',w),row(2.1,3,'Ánh sao')],p,word_evidence=evidence)
    assert len(evidence)==1
    target=m.write_enhanced_lrc(cues,tmp_path/'lyrics.lrc',evidence)
    text=target.read_text()
    assert text=='[00:01.00]<00:01.20>Ánh <00:01.60>sao<00:01.90>\n[00:02.10]Ánh sao\n'
    assert [c.text for c in parse_lrc(text)]==['Ánh sao','Ánh sao']
    changed=[Cue(1000,2000,'Lời khác'),cues[1]]
    assert '<' not in m.write_enhanced_lrc(changed,target,evidence).read_text()


def test_partial_music_gap_alternate_only_residual(tmp_path):
    p=wav(tmp_path/'a.wav'); opts={'beam_size':5,'patience':1}
    # first: origin 400ms -> 1000-1400ms; second: origin 800ms -> 1550-1850ms
    model=Model([[row(.6,1.,'first')],[row(.75,1.05,'second')]])
    with wave.open(str(p),'rb') as f: out=m.review_music_regions(model,f,[(1000,2000)],'en',opts,enhance=True)
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1000,1400,'first'),(1550,1850,'second')]
    assert out.deep_report['alternate_calls']==1 and model.calls[1][0]<model.calls[0][0]
