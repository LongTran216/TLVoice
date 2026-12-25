import json
from pathlib import Path
import pytest
from vnvoice.recognition_workspace import normalize_options, hybrid_policy, run_profiled

BASE = dict(model_size='medium', recognition_mode='adaptive', audio_enhancement='recall_auto',
            gap_recovery=True, gap_verifier='sensevoice', independent_report='report.json',
            consensus=True, alignment_mode='precise', beam_size=3)

@pytest.mark.parametrize('mode', ['adaptive','balanced','precise','manual','speech_first','speech_first_speaker'])
def test_preserve_explicit_options(mode):
    options = dict(BASE, recognition_mode=mode)
    assert normalize_options(options) == options


def test_fast_has_no_optional_verifiers():
    options = dict(BASE, recognition_mode='fast')
    result = normalize_options(options)
    assert result['model_size']=='medium' and result['alignment_mode']=='fast'
    assert result['audio_enhancement']=='off' and not result['gap_recovery']
    assert not result['consensus'] and result['independent_report'] is None
    assert options['consensus']

@pytest.mark.parametrize('model',['sensevoice','paraformer-zh'])
def test_local_ignores_hidden_whisper_settings(model):
    result=normalize_options(dict(BASE,model_size=model))
    assert result['audio_enhancement']=='off' and result['recognition_mode']=='manual'
    assert not result['gap_recovery'] and result['gap_verifier']=='none'
    assert not result['consensus'] and result['independent_report'] is None


def test_hybrid_policy():
    assert hybrid_policy('adaptive')==dict(profile='smart_hybrid',refine_timing=True,recover_missing=False)
    assert not hybrid_policy('fast')['refine_timing']
    assert hybrid_policy('precise')['recover_missing']


def test_report_and_callback(tmp_path):
    observed=[]; coverage={}
    def engine(source, *, progress, coverage_out):
        progress(1,5,'decode'); progress(2,5,'decode');progress(5,5,'finish')
        coverage_out['recognition_performance']={'whisper_calls':2}
        return ['cue']
    assert run_profiled(engine, ('source',), dict(progress=lambda *a:observed.append(a),coverage_out=coverage),tmp_path)==['cue']
    report=json.loads(next(tmp_path.glob('*.json')).read_text())
    assert len(observed)==3 and len(report['progress_observations'])==2
    assert report['status']=='completed' and report['asr_performance']['whisper_calls']==2

@pytest.mark.parametrize('error,status', [(ValueError('bad'),'failed'),(InterruptedError('stop'),'cancelled')])
def test_failure_preserved(tmp_path,error,status):
    def engine(*,progress): raise error
    with pytest.raises(type(error)):
        run_profiled(engine, (), {},tmp_path)
    assert json.loads(next(tmp_path.glob('*.json')).read_text())['status']==status


def test_report_write_failure_does_not_destroy_result(tmp_path):
    folder=tmp_path/'file';folder.write_text('x')
    assert run_profiled(lambda *,progress:42,(),{},folder)==42
