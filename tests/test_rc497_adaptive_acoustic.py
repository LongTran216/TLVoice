import numpy as np
import pytest
from vnvoice.speaker_speech_quality import speech_quality, quiet_candidate
from vnvoice.speaker_signal_quality import signal_quality
from vnvoice.speaker_acoustic_fusion import propose
from test_rc482_acoustic_fusion import fixture
from test_rc489_replacement import setup


def test_contrast_known_ratio_and_dc():
    t=np.sin(np.arange(8000)*.2)
    x=np.r_[.1*t+.2,.01*t-.1]
    q=speech_quality(x,lambda _: [(0,8000)])
    assert q['speech_background_contrast_db']==pytest.approx(20)

@pytest.mark.parametrize('spans',[[(0,16000)],[(0,14000)],[]])
def test_contrast_unknown_without_enough_both_regions(spans):
    assert speech_quality(np.ones(16000),lambda _:spans)['speech_background_contrast_db'] is None

@pytest.mark.parametrize('amplitude,eligible',[(.001,True),(0,False),(.00001,False),(.1,False)])
def test_quiet_candidate(amplitude,eligible):
    assert quiet_candidate(signal_quality(.1+amplitude*np.sin(np.arange(16000)*.1)))==eligible

@pytest.mark.parametrize('coverage,calls',[(1,5),(.4,4),(0,4)])
def test_quiet_target_conditional_vad_preserves_input(coverage,calls):
    f=fixture();seen=[]
    def read(a,b):
        x=f[3](a,b)
        return (.1+.001*np.sin(np.arange(len(x))*.1)).astype(np.float32) if a==10000 else x
    def extract(x):
        seen.append(x.copy());return f[4](x)
    out=propose(*f[:3],read,extract,speech_gate=lambda x: [(0,int(len(x)*coverage))] if x[0]>.09 and coverage else [] if x[0]>.09 else [(0,len(x))])
    assert out['calls']==calls
    assert (5 in out['quiet_speech_rows'])==(coverage==1)
    if coverage==1: np.testing.assert_array_equal(seen[-1],read(10000,11000))


def test_quiet_target_no_vad_or_budget():
    f=fixture()
    def read(a,b):return (.1+.001*np.sin(np.arange((b-a)*16)*.1)).astype(np.float32) if a==10000 else f[3](a,b)
    assert propose(*f[:3],read,f[4])['calls']==4
    out=propose(*f[:3],read,f[4],budget=4,speech_gate=lambda x: [(0,len(x))])
    assert out['speech_quality_checks']==4 and not out['quiet_speech_rows']


def test_replacement_contrast_ranking():
    f,read0=setup()
    def read(a,b):
        if a in (14000,16000):
            t=np.sin(np.arange((b-a)*8)*.1)
            return np.r_[t*(.01 if a==14000 else .1),t*(.1 if a==14000 else .01)].astype(np.float32)
        return read0(a,b)
    out=propose(*f[:3],read,f[4],speech_gate=lambda x: [(0,len(x)//2)])
    ids=[v['row'] for v in out['replacement_candidates']['A']]
    assert ids.index(8)<ids.index(7)
    assert out['calls']==3
