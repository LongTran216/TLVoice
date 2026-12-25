import wave
from vnvoice.benchmark_readiness import inspect_jobs, telemetry_summary
from vnvoice.acceptance_suite import plan
from vnvoice.video_tools import Cue,write_srt


def corpus(tmp_path):
    with wave.open(str(tmp_path/'a.wav'),'wb') as f:
        f.setparams((1,2,16000,16000,'NONE','not compressed'));f.writeframes(b'\0'*32000)
    write_srt([Cue(100,800,'hello')],tmp_path/'a.srt')
    return dict(repeats=3,clips=[dict(id='a',source='a.wav',reference='a.srt')])


def test_corpus(tmp_path):
    r=inspect_jobs(plan(corpus(tmp_path),tmp_path))
    assert r['status']=='ready_for_review' and r['planned_jobs']==3 and len(r['clips'])==1 and not r['production_corpus']


def test_outside(tmp_path):
    m=corpus(tmp_path);write_srt([Cue(100,1800,'hello')],tmp_path/'a.srt')
    assert inspect_jobs(plan(m,tmp_path))['status']=='blocked'


def test_duplicates(tmp_path):
    m=corpus(tmp_path);m['clips'].append(dict(m['clips'][0],id='b'))
    r=inspect_jobs(plan(m,tmp_path));assert r['distinct_sources']==1 and r['status']=='blocked'


def test_summary_missing():
    rows={('a',1):dict(evidence=dict(recognition_performance=dict(whisper_calls=2,stage_seconds={'primary':4}))),('a',2):dict(evidence=dict(recognition_performance=dict(whisper_calls=4,stage_seconds={'primary':6,'retry':1})))}
    r=telemetry_summary(rows)['a'];assert r['counters']['whisper_calls']['median']==3 and r['counters']['recall_ctc_calls']['median'] is None
    assert r['stage_seconds']['primary']['median']==5 and r['stage_seconds']['retry']==dict(median=None,measured=1,total=2)


def test_invalid_counter():
    r=telemetry_summary({('a',1):dict(evidence=dict(recognition_performance=dict(whisper_calls=True)))})
    assert r['a']['counters']['whisper_calls']['median'] is None


def test_real_report_paths():
    r=telemetry_summary({('a',1):dict(evidence=dict(recognition_performance=dict(whisper_calls=7,gap_scan={'vad_calls':3},optional_inference={'calls':4,'denied':1}),recall_audit={'ctc_calls':2}))})['a']['counters']
    assert r['gap_scan_vad_calls']['median']==3 and r['optional_inference_calls']['median']==4 and r['recall_ctc_calls']['median']==2
