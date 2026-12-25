from pathlib import Path
from types import SimpleNamespace as S
import math
import wave
import threading
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice import dialogue_recovery as r
from vnvoice.speech_workspace import build_speech_map,validated_spans,uncovered_ms
from vnvoice.media_integrity import source_signature


def wav(path, seconds=8, signal=True):
    x=(np.sin(np.arange(seconds*16000)*.07)*1200).astype('<i2') if signal else np.zeros(seconds*16000,dtype='<i2')
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return path


def test_point_and_placeholder():
    cues=[Cue(0,1000,'旧'),Cue(2000,5000,'Phụ đề mới'),Cue(6500,7000,'后')]
    assert r.point_window(cues,2500,8000)==(1000,6500)
    assert r.point_window(cues,1000,8000)==(1000,6500)
    with pytest.raises(ValueError): r.point_window(cues,500,8000)
    with pytest.raises(ValueError): r.point_window(cues,8000,8000)
    assert r.free_ranges(cues,8000)==[(1000,6500),(7000,8000)]
    assert r.free_ranges([Cue(0,1000,'Phụ đề mới',speaker='A')],2000)==[(1000,2000)]


def test_long_gap_does_not_drop_tail():
    assert list(r.split_ranges([(0,50100)]))==[(0,25000),(25000,49900),(49900,50100)]
    a,b=r.point_window([],25000,60000)
    assert a<=25000<b and b-a<=8000


def test_plan_insertions_replace_placeholder_only():
    original=[Cue(0,1000,'old'),Cue(1200,4000,'Phụ đề mới'),Cue(5000,6000,'locked',speaker='A')]
    proposals=[Cue(100,400,'overwrite'),Cue(1300,2000,'啊'),Cue(2100,2700,'好的'),Cue(1900,2200,'overlap'),Cue(5100,5900,'overwrite locked'),Cue(7100,8000,'out of video')]
    removed,new=r.plan_insertions(original,proposals,{2},7500)
    assert removed=={1}; assert [c.text for c in new]==['啊','好的']  # sorted and conflict-free; first overlapping candidate wins
    assert original[1].text=='Phụ đề mới'
    assert r.plan_insertions(original,[Cue(1300,2000,'啊')],{1},7500)==(set(),[])


def test_scan_rescues_only_uncovered_and_excludes_known(tmp_path):
    p=wav(tmp_path/'speech.wav',4); calls=[]
    def gate(x,threshold):
        calls.append((len(x),threshold)); return [] if threshold>.25 else [(0,len(x))]
    report=r.scan_gaps_pcm(p,[Cue(1000,2000,'已有')],gate=gate,exclude_spans=[(48000,64000)])
    assert report['speech_spans']==[(0,16000),(32000,48000)]
    assert report['gap_samples']==32000 and report['vad_calls']==4
    assert all(th in (.35,.25) for _,th in calls)
    stamp=build_speech_map(report,p,source_signature(p))
    assert validated_spans(stamp,p,4000)==((0,1000),(2000,3000))


def test_scan_keeps_first_pass_and_clips_second(tmp_path):
    p=wav(tmp_path/'speech.wav',4)
    def gate(x,threshold): return [(8000,16000)] if threshold>.25 else [(-100,len(x)+100)]
    out=r.scan_gaps_pcm(p,[Cue(0,1000,'x'),Cue(3000,4000,'y')],gate=gate)
    assert out['speech_spans']==[(16000,48000)]
    assert out['scanned_samples']==32000


def test_scan_silence_skips_vad(tmp_path):
    p=wav(tmp_path/'silence.wav',4,False)
    def fail(*args): pytest.fail('digital zero must not invoke VAD')
    assert r.scan_gaps_pcm(p,[],gate=fail)['speech_spans']==[]
    stop=threading.Event();stop.set()
    with pytest.raises(InterruptedError): r.scan_gaps_pcm(p,[],gate=fail,cancel=stop)


def test_scan_long_windows_exact_coverage(tmp_path):
    p=wav(tmp_path/'long.wav',32)
    out=r.scan_gaps_pcm(p,[],gate=lambda x,th:[(0,len(x))])
    assert out['speech_spans']==[(0,32*16000)]
    assert out['vad_calls']==3
    assert out['scanned_samples']==34*16000


def test_timed_rows_native_and_word_bounds():
    rows=[S(start=1.0,end=1.8,text='你好',words=[S(start=1.12,end=1.74,word='你好')]),
          S(start=2.,end=2.4,text='行',words=[]),S(start=3.9,end=4.1,text='outside',words=[])]
    assert [(c.start_ms,c.end_ms,c.text) for c in r.timed_rows(rows,1000,4000)]==[(1120,1740,'你好'),(2000,2400,'行')]


def test_local_worker_one_pcm_model_and_empty_fallback(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache,model_manager,region_asr
    source=wav(tmp_path/'source.wav',6); calls=[]
    def prepare(src,dst,**kwargs):
        calls.append('pcm'); dst.write_bytes(source.read_bytes());return {'recovered':False}
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(tmp_path)})
    class Lazy:
        def __init__(self,*a): calls.append('model')
        def transcribe(self,x,**kw):
            calls.append(('asr',kw['vad_filter'],kw.get('no_speech_threshold')))
            if len([c for c in calls if isinstance(c,tuple)])==1: return iter([]),S(language='zh')
            return iter([S(start=.12,end=.4,text='行',words=[]),S(start=.55,end=.9,text='好的',words=[])]),S(language='zh')
        def close(self,retain=False): calls.append(('close',retain))
    monkeypatch.setattr(region_asr,'_LazyRegionModel',Lazy)
    rows=r.recognize_timeline_regions.__wrapped__(source,[(1000,2200),(3000,4200)],'zh','small')
    assert [(x.start_ms,x.end_ms,x.text) for x in rows]==[(1120,1400,'行'),(1550,1900,'好的'),(3120,3400,'行'),(3550,3900,'好的')]
    assert calls==['model','pcm',('asr',False,None),('asr',False,.8),('asr',False,None),('close',True)]


def test_worker_source_replaced_or_cancelled(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache,model_manager,region_asr
    source=wav(tmp_path/'source.wav',3)
    def prepare(src,dst,**kw): dst.write_bytes(source.read_bytes())
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(tmp_path)})
    class Lazy:
        def __init__(self,*a): pass
        def transcribe(self,x,**kw):
            source.write_bytes(b'changed'); return iter([S(start=.1,end=.8,text='好',words=[])]),S(language='zh')
        def close(self,retain=False): assert not retain
    monkeypatch.setattr(region_asr,'_LazyRegionModel',Lazy)
    with pytest.raises(RuntimeError,match='Nguồn đã thay đổi'): r.recognize_timeline_regions.__wrapped__(source,[(1000,2000)],'auto','small')


def test_gui_wiring_and_speech_map():
    code=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert "recovery_button.setText('Nhận dạng tại điểm')" in code and 'canvas.time(x)' in code
    assert 'recognize_timeline_regions, scan_uncovered_audio' in code
    assert 'rescan_gaps=self.video_asr_gap_rescan' in code
    controller=(Path(__file__).resolve().parents[1]/'src/vnvoice/video_recovery_controller.py').read_text()
    assert 'self._video_apply_missing_regions(approved' in controller
    assert uncovered_ms([(0,5000)],[(0,1000,2000,'Phụ đề mới',''),(1,3000,4000,'已有','A')])==((0,3000),(4000,5000))


def test_adaptive_automatic_rescan_reaches_existing_recovery_queue(tmp_path,monkeypatch):
    import sys
    from vnvoice import subtitle_ai,model_manager,decoded_audio_cache,speech_first,pipeline_recovery,region_model_cache
    source=wav(tmp_path/'source.wav',6)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(tmp_path)})
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(source.read_bytes()) and {})
    monkeypatch.setattr(speech_first,'scan',lambda *a,**kw: ([(16000,32000)],6*16000))
    class Engine:
        def __init__(self,*a,**kw): pass
        def transcribe(self,*a,**kw): return iter([S(start=.25,end=1.25,text='好',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Engine))
    monkeypatch.setattr(region_model_cache,'acquire',lambda *a:(Engine(),False))
    def scan(wav,cues,**kw):
        assert kw['exclude_spans']==[(16000,32000)]
        return {'schema':1,'sample_rate':16000,'mode':'gap_scan','duration_seconds':6.,'speech_spans':[(64000,80000)],'vad_calls':2,'scanned_samples':80000,'gap_samples':80000}
    monkeypatch.setattr(r,'scan_gaps_pcm',scan)
    def recover(model,wav,rows,language,duration,opts,spans,**kwargs):
        assert spans==[(16000,32000),(64000,80000)]
        return rows,dict(unresolved=[],uncertain_existing=[],recovered=0)
    monkeypatch.setattr(pipeline_recovery,'recover_selectively',recover)
    coverage={}
    out=subtitle_ai.transcribe_video(str(source),language='zh',recognition_mode='adaptive',audio_enhancement='recall_auto',alignment_mode='fast',coverage_out=coverage,rescan_gaps=True)
    assert out and coverage['gap_scan']['new_spans']==1 and coverage['gap_scan']['added_seconds']==1.
    assert build_speech_map(coverage,source,source_signature(source)) is not None


def test_short_vad_recovery_preserves_single_chinese_interjection(tmp_path):
    from vnvoice.asr_recovery import recover_gaps
    p=wav(tmp_path/'speech.wav',3)
    class Model:
        def transcribe(self,x,**kw): return iter([S(start=.02,end=.2,text='行',avg_logprob=-.15,no_speech_prob=.1,compression_ratio=1.,words=[])]),None
    out=recover_gaps(Model(),p,[],'zh',3,{'beam_size':4},speech_spans=[(16000,20000)],fraction=.5)
    assert len(out)==1 and out[0].text=='行' and out[0].start==pytest.approx(1.02)


def test_candidate_padding_and_grouping_respects_original_subtitles():
    cues=[Cue(0,1000,'old'),Cue(2000,3000,'other')]
    assert r.candidate_windows(cues,[(1050,1150),(1350,1550),(3100,3210)],4000)==[(1000,1750),(3000,3410)]
    assert r.candidate_windows([Cue(0,1000,'old'),Cue(1150,2000,'next')],[(1000,1150)],2000)==[]


def test_overlap_preserves_distinct_words():
    rows=[S(start=.2,end=1.4,text='甲',words=[]),S(start=.7,end=1.,text='乙',words=[]),S(start=1.3,end=1.9,text='丙',words=[])]
    assert [(c.start_ms,c.end_ms,c.text) for c in r.timed_rows(rows,0,2000)]==[(200,1400,'甲\n乙'),(1400,1900,'丙')]
