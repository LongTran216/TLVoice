import wave
import pytest
from test_rc841_selective_evidence import row
from test_rc121_coverage import Model
from vnvoice.coverage_asr import audit_coverage

@pytest.mark.parametrize('strong',[True,False])
@pytest.mark.parametrize('nonzero',[True,False])
def test_silent_existing(tmp_path,strong,nonzero):
    p=tmp_path/'a.wav'; r=row()
    if not strong: r.avg_logprob=-1.0
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes((b'\x01\x00' if nonzero else b'\x00\x00')*48000)
    m=Model(['']*5)
    out,rep=audit_coverage(m,p,p,[r],'zh',3,{'beam_size':5},contextual=True,selective=True,adaptive=True)
    assert out==[r]
    assert bool(rep['silent_existing']) is (not nonzero)
    if not nonzero:
        assert m.calls==0 and not rep['deferred_confident'] and rep['uncertain_existing'][0]['reason']=='exact_zero_pcm'
    elif strong:
        assert m.calls==0 and rep['deferred_confident']
    else:
        assert m.calls>=2

def test_nonzero_alternate_view_preserved(tmp_path):
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'
    for p,v in [(a,0),(b,1)]:
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes([v,0])*48000)
    _,rep=audit_coverage(Model([]),a,b,[row()],'zh',3,{'beam_size':5},contextual=True,selective=True)
    assert not rep['silent_existing'] and rep['deferred_confident']
