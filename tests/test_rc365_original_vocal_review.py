import wave
from vnvoice import music_subtitles as m, model_manager, region_asr
from test_rc356_deep_recall import Model,row,wav

def test_original_review_is_optional_and_cached(tmp_path,monkeypatch):
    p=wav(tmp_path/'source.wav'); stem=wav(tmp_path/'stem.wav'); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    model=Model([[row(0,2,'first'),row(4,10,'last')],[row(.8,1.2,'missing')]])
    model.close=lambda retain:None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:model)
    coverage={}; progress=[]
    args=dict(vocal_stem=stem,checkpoint_dir=tmp_path/'cache',coverage_out=coverage,progress=lambda a,b,c:progress.append(a/b))
    def run(**kw): return m.transcribe_lyrics(p,'zh','small',5,'manual','music',**args,**kw)
    first=run(); assert len(model.calls)==1
    assert 'lyrics_original_proposals' not in coverage
    progress.clear(); assert run(vocal_verify=True)==first
    assert coverage['lyrics_original_proposals']==[(2200,2600,'missing')]
    assert coverage['lyrics_original_review']['calls']==1
    assert progress==sorted(progress) and progress[-1]==1
    assert run(vocal_verify=True)==first and len(model.calls)==2
    assert coverage['lyrics_original_review']['reused']==1

def test_original_review_no_stem(tmp_path,monkeypatch):
    p=wav(tmp_path/'source.wav'); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    model=Model([[row(1,2,'first')]]); model.close=lambda retain:None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:model)
    coverage={}; m.transcribe_lyrics(p,'zh','small',5,'manual','music',vocal_verify=True,coverage_out=coverage)
    assert len(model.calls)==1 and 'lyrics_original_proposals' not in coverage
