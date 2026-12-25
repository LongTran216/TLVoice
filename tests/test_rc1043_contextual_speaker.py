"""Exact PCM independence for combined and contextual voice-group profiles."""
import wave
from threading import Event
import numpy as np
import pytest
from vnvoice.voice_classifier import CueResults, LABELS, UNKNOWN, analyze_cues
from vnvoice.speaker_quality import CueAssessment
from vnvoice.speech_timing import SpeechTiming
from vnvoice.speaker_identity import reconcile_groups, binary_context_decisions


def fixture(digests, *, binary=False, rival=False):
    regions = [(0,1500),(2000,3500),(4000,4700),(5000,6500)]
    assessments = [CueAssessment('A',.96,False,False)]*4
    results = CueResults()
    results.extend([(LABELS[0],.97),(LABELS[0],.96),
                    (LABELS[0],.81) if binary else (UNKNOWN,.6),(LABELS[0],.98)])
    if rival:
        regions.append((7000,8500)); assessments.append(CueAssessment('B',.96,False,False)); results.append((LABELS[1],.97))
    results.region_digests = digests
    timing = [SpeechTiming(a,b,b-a,1,()) for a,b in regions]
    return regions,assessments,results,timing


@pytest.mark.parametrize('binary',[False,True])
@pytest.mark.parametrize('digests,rival,profile,recovered',[
    (['a','a','t','c'],False,False,False),
    (['a',None,'t','c'],False,False,False),
    (['a','b','t','c','a'],True,False,False),
    (['a','b','a','c'],False,True,False),
    (['a','b',None,'c'],False,True,False),
    (['a','b','t','c','t'],True,True,False),
    (['a','b','t','c'],False,True,True),
])
def test_pcm_profile_admission(binary,digests,rival,profile,recovered):
    args=fixture(digests,binary=binary,rival=rival)
    if binary:
        decisions,profiles=binary_context_decisions(*args)
        out=[x[0] for x in decisions]
    else:
        out,profiles=reconcile_groups(*args)
    assert ('A' in profiles)==profile
    assert (out[2][0]!=UNKNOWN)==recovered
    # Independently accepted direct classifications are not revoked.
    assert out[0]==args[2][0] and out[3]==args[2][3]


@pytest.mark.parametrize('policy',[reconcile_groups,binary_context_decisions])
def test_malformed_digest_count(policy):
    with pytest.raises(ValueError,match='PCM'):
        policy(*fixture(['a']))


def write_pcm(path):
    samples=(np.sin(np.arange(24000)*.1)*10000).astype('<i2')
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed'))
        w.writeframes(samples.tobytes()*2)


def test_worker_collects_context_digests_on_cache_hit(tmp_path,monkeypatch):
    p=tmp_path/'same.wav'; write_pcm(p)
    monkeypatch.setattr('vnvoice.speaker_identity_verify.verify_with_local_model',lambda *a,**k:{})
    regions=[(0,1500),(1500,3000),(0,1500)]
    r=analyze_cues(p,regions,classifier=lambda x:[.97,.03],gate=lambda x:[(0,len(x))],identity_assessments=[CueAssessment('A',.96,False,False)]*3)
    assert len(r.region_digests)==3 and len(set(r.region_digests))==1 and r.region_digests[0]
    assert r.timing[1].start_ms==1500


def test_cancel_final_callback(tmp_path):
    p=tmp_path/'same.wav';write_pcm(p);event=Event()
    with pytest.raises(InterruptedError):
        analyze_cues(p,[(0,1500)],classifier=lambda x:[.97,.03],gate=lambda x:[(0,len(x))],progress=lambda *a:event.set(),cancel=event)


def test_ui_and_production_request_pcm_identity():
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]/'src/vnvoice'
    for name in ('main.py','autonomous.py'):
        source=(root/name).read_text(encoding='utf8')
        assert 'collect_pcm_identity=True, identity_assessments=assessments if ' in source
