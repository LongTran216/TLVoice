from types import SimpleNamespace as S
import pytest
from vnvoice.completeness_asr import internal_speech_gap
from vnvoice.coverage_asr import audit_coverage
from test_rc121_coverage import row, Model, pcm

@pytest.mark.parametrize('start,end,span',[(1.6,2.,(16000,25600)),(1.,1.4,(22400,32000))])
def test_boundary_speech_retained(start,end,span):
    r=row(1,2,'好'); r.words=[S(start=start,end=end,word='好')]
    assert internal_speech_gap(r,[span])
    assert not internal_speech_gap(r,[])
    r.words[0].word='错'
    assert not internal_speech_gap(r,[span])

def test_no_boundary_trigger_for_short_padding():
    r=row(1,2,'好'); r.words=[S(start=1.15,end=1.85,word='好')]
    assert not internal_speech_gap(r,[(16000,32000)])

def test_substitution_agreement_is_unverified(pcm):
    old=row(0,3,'你走'); out,report=audit_coverage(Model(['他走','他走']),pcm,pcm,[old],'zh',3,{'beam_size':6},contextual=True)
    assert out==[old] and report['completeness_unverified']==1 and not report['possible_omissions']
