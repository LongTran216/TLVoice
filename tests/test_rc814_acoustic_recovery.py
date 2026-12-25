import wave
import numpy as np
from vnvoice.recovery_policy import DecodeBudget
from test_rc660_boundary_recovery import run
from test_rc356_deep_recall import Model,row


def signal(path, tail=False):
    t=np.arange(160000)/16000
    x=((.25*np.sin(2*np.pi*30*t)+.20*np.sin(2*np.pi*450*t))*32767).astype('<i2')
    x[22400:32000]=0
    if tail: x[30000]=1 # even one nonzero sample retains the retry
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return path


def test_silent_tail_does_not_spend_decode(tmp_path):
    m=Model([[row(.6,1.,'keep')]])
    out=run(signal(tmp_path/'a.wav'),m,DecodeBudget(2,10))
    assert [c.text for c in out]==['keep']
    assert len(m.calls)==1 and out.deep_report['calls']==1
    assert out.deep_report['raw_retry_silent']==1
    assert out.deep_report['raw_retry_silent_ms']==600
    assert out.deep_report['remaining_ms']==600


def test_nonzero_tail_still_decodes(tmp_path):
    m=Model([[row(.6,1.,'keep')],[row(1.1,1.6,'tail')]])
    out=run(signal(tmp_path/'a.wav',True),m,DecodeBudget(2,10))
    assert len(m.calls)==2 and [c.text for c in out]==['keep','tail']
    assert out.deep_report['raw_retry_silent']==0


def test_silent_tail_with_checkpoint(tmp_path):
    p=signal(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.6,1.,'keep')]]),DecodeBudget(2,10),cp)
    m=Model([]); second=run(p,m,DecodeBudget(0,0),cp)
    assert first==second and not m.calls
    assert second.deep_report['raw_retry_silent_ms']==600
    assert not list(cp.glob('*raw-v1.json'))
