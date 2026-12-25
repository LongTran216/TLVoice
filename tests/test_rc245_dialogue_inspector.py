from vnvoice.speech_workspace import navigate_gap,evidence_coverage


def test_navigation_wrap_and_current():
    spans=[(100,200),(300,400),(500,600)]
    assert navigate_gap(spans,150,1)==(100,200)
    assert navigate_gap(spans,150,1,(100,200))==(300,400)
    assert navigate_gap(spans,550,1,(500,600))==(100,200)
    assert navigate_gap(spans,150,-1,(100,200))==(500,600)
    assert navigate_gap(spans,200,1)==(300,400)
    assert navigate_gap(spans,200,-1)==(100,200)
    assert navigate_gap([],0,1) is None


def test_navigation_after_edit():
    assert navigate_gap([(300,400)],100,1,(100,200))==(300,400)


def test_coverage_is_evidence_not_accuracy():
    assert evidence_coverage([],[]) is None
    assert evidence_coverage([(0,1000)],[(0,250)])==75
    assert evidence_coverage([(0,1000)],[])==100


def test_zero_filtered_retry(monkeypatch):
    import numpy as np
    from vnvoice import dialogue_recovery, background_intelligence
    monkeypatch.setattr(background_intelligence,'speech_band_view',lambda x:np.zeros_like(x))
    class Model:
        def transcribe(self,*a,**kw): raise AssertionError('zero signal must not reach ASR')
    assert dialogue_recovery.retry_empty_region(Model(),np.ones(16000),0,1000,'zh',{})==[]


def test_scan_reuses_only_matching_source(tmp_path, monkeypatch):
    import wave
    from vnvoice import dialogue_recovery as r, decoded_audio_cache
    from vnvoice.media_integrity import source_signature
    source=tmp_path/'source.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*16000*3)
    def prepare(src,dst,**kw):
        dst.write_bytes(source.read_bytes()); return {}
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    real=r.scan_gaps_pcm
    monkeypatch.setattr(r,'scan_gaps_pcm',lambda wav,cues,**kw:real(wav,cues,gate=lambda x,t:[(0,len(x))],**kw))
    identity=source_signature(source)
    result=r.scan_uncovered_audio.__wrapped__(source,[],None,[(0,1000)],identity)
    assert result['speech_spans']==[(16000,48000)]
    assert result['reused_evidence_samples']==16000
    assert result['gap_samples']==32000
    result=r.scan_uncovered_audio.__wrapped__(source,[],None,[(0,1000)],('stale',))
    assert result['speech_spans']==[(0,48000)]
    assert result['reused_evidence_samples']==0


def test_gui_actions_wired():
    from pathlib import Path
    code=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'self._video_navigate_gap(d)' in code
    assert 'self.pro_timeline.reveal_time(target[0])' in code
    assert 'self._video_gap_all_btn.clicked.connect(self._video_recognize_all_missing)' in code
