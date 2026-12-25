import sys
import types
import wave
from dataclasses import dataclass
from threading import Event

import numpy as np
import pytest

from vnvoice import acoustic_intelligence as ai
from vnvoice.speech_first import RATE, scan
from vnvoice.recognition_report import recognition_diagnostics

BLOCK = 4 * RATE


def blocks():
    # Constant absolute amplitude gives identical RMS/contrast and no dependence
    # on a mocked acoustic ranker. Earlier region has different waveform.
    a = np.resize(np.array([100, 100, -100, -100], dtype='<i2'), BLOCK)
    b = np.resize(np.array([100, -100], dtype='<i2'), BLOCK)
    return a, b


def test_repeated_pcm_releases_budget_and_projects_offsets():
    a, b = blocks()
    x = np.concatenate([a, b, b, b]).astype(np.float32)/32768
    calls = []
    def detect(view, threshold):
        calls.append(view.copy())
        return [(100, 400)]
    report = {}
    spans, n = ai.rescue_regions(x, [], .5, detect, background_report=report, reuse_exact=True)
    assert n == len(calls) == 2
    assert spans == [(i*BLOCK+100, i*BLOCK+400) for i in range(4)]
    assert report['vad_rescue_exact_hits'] == 2
    assert report['vad_rescue_exact_samples'] == 2*BLOCK
    assert not np.array_equal(calls[0], calls[1])
    np.testing.assert_array_equal(x, np.concatenate([a,b,b,b]).astype(np.float32)/32768)


def test_empty_results_replay_without_claiming_speech():
    a, b = blocks(); x = np.concatenate([a,b,b,b]).astype('f')/32768
    calls=[]; report={}
    def detect(view, threshold):
        calls.append(1)
        return []
    spans,n=ai.rescue_regions(x,[],.5,detect,background_report=report,reuse_exact=True)
    assert spans == [] and n == len(calls) == 2 and report['vad_rescue_exact_hits']==2


def test_custom_detector_preserves_previous_contract():
    _,b=blocks(); x=np.tile(b,4).astype('f')/32768
    calls=[]; report={}
    def detect(view, threshold):
        calls.append(1); return [(100,400)]
    spans,n=ai.rescue_regions(x,[],.5,detect,background_report=report)
    assert n==len(calls)==3 and len(spans)==3 and not report.get('vad_rescue_exact_hits')


def test_invalid_results_not_replayed():
    _,b=blocks(); x=np.tile(b,4).astype('f')/32768
    report={}
    spans,n=ai.rescue_regions(x,[],.5,lambda *_:[(-1,400)],background_report=report,reuse_exact=True)
    assert n==3 and len(spans)==3 and not report.get('vad_rescue_exact_hits')


def test_mutated_input_not_replayed():
    _,b=blocks(); x=np.tile(b,4).astype('f')/32768
    report={}
    def detect(view, threshold):
        view[0]=0
        return [(100,400)]
    _,n=ai.rescue_regions(x,[],.5,detect,background_report=report,reuse_exact=True)
    assert n==3 and not report.get('vad_rescue_exact_hits')


def test_cancel_at_last_detector_return():
    _,b=blocks(); x=b.astype('f')/32768; cancel=Event()
    def detect(view, threshold):
        cancel.set(); return []
    with pytest.raises(InterruptedError):
        ai.rescue_regions(x,[],.5,detect,cancel,reuse_exact=True)


@pytest.mark.parametrize('disable_cache',[False,True])
def test_builtin_scan_reuses_budget(tmp_path,monkeypatch,disable_cache):
    from vnvoice import speech_evidence
    speech_evidence.clear()
    if disable_cache: monkeypatch.setenv('VNVOICE_DISABLE_VAD_CACHE','1')
    else: monkeypatch.delenv('VNVOICE_DISABLE_VAD_CACHE',raising=False)
    a,b=blocks(); p=tmp_path/'audio.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','')); f.writeframes(np.concatenate([a,b,b,b]).tobytes())
    @dataclass(frozen=True)
    class VadOptions:
        threshold: float=.5
        speech_pad_ms: int=0
        min_speech_duration_ms: int=180
        min_silence_duration_ms: int=450
    rescue_calls=[]
    def get_speech_timestamps(x,options,sampling_rate):
        if options.threshold>=.5: return []
        rescue_calls.append(x.copy()); return [{'start':100,'end':400}]
    vad=types.ModuleType('faster_whisper.vad'); vad.VadOptions=VadOptions; vad.get_speech_timestamps=get_speech_timestamps
    package=types.ModuleType('faster_whisper'); package.vad=vad
    monkeypatch.setitem(sys.modules,'faster_whisper',package)
    monkeypatch.setitem(sys.modules,'faster_whisper.vad',vad)
    report={}
    try:
        spans,total=scan(p,{'threshold':.5},acoustic_report=report)
        assert total==4*BLOCK
        if disable_cache:
            assert spans==[(i*BLOCK+100,i*BLOCK+400) for i in range(1,4)]
            assert report['vad_rescue_calls']==len(rescue_calls)==3
            assert not report.get('vad_rescue_exact_hits')
            assert report['vad_rescue_samples']==900
        else:
            assert spans==[(i*BLOCK+100,i*BLOCK+400) for i in range(4)]
            assert report['vad_rescue_calls']==len(rescue_calls)==2
            assert report['vad_rescue_exact_hits']==2
            assert report['vad_rescue_samples']==1200
    finally: speech_evidence.clear()


def test_diagnostics_exposes_reused_samples():
    out=recognition_diagnostics({'acoustic_intelligence':{'vad_rescue_exact_hits':2,'vad_rescue_exact_samples':2*BLOCK}})
    assert out['acoustic_intelligence']['vad_rescue_exact_hits']==2
    assert out['acoustic_intelligence']['vad_rescue_exact_samples']==2*BLOCK


@pytest.mark.parametrize('kind',['quiet','clipped','steady_energy'])
@pytest.mark.parametrize('beam',[7,8,10])
def test_high_quality_beam_never_reduced(kind,beam):
    assert ai.regional_beam(beam,{'kind':kind})==beam

def test_low_beam_adapts_but_stays_bounded():
    assert ai.regional_beam(3,{'kind':'quiet'})==5
    assert ai.regional_beam(5,{'kind':'quiet'})==6
    assert ai.regional_beam(8,{'kind':'dynamic'})==8
