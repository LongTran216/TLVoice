from vnvoice.speaker_identity import binary_decision_summary
from vnvoice.voice_classifier import LABELS, UNKNOWN
from test_rc251_turn_context import inputs
from vnvoice.speaker_turn_context import recover_turn_votes
from vnvoice.speaker_identity_verify import verify_context
from test_rc250_identity_verification import fixture


def test_excluded_turn_does_not_infer():
    r,a,v,t,pcm,turns=inputs()
    def fail(x): raise AssertionError('unnecessary inference')
    assert recover_turn_votes(r,a,v,t,pcm,turns,fail,fail,excluded={0,1}) == {}


def test_other_turn_remains_eligible():
    r,a,v,t,pcm,turns=inputs()
    out=recover_turn_votes(r,a,v,t,pcm,turns,lambda x:[.97,.03],lambda x:[(0,len(x))],excluded={0})
    assert list(out)==[1]


def test_summary_counts_rejections_only():
    s=binary_decision_summary([((LABELS[0],.95),'direct'),((UNKNOWN,0),'weak_model'),((UNKNOWN,0),'weak_model')])
    assert s=={'total':3,'unknown':2,'reasons':{'direct':1,'weak_model':2},'rejected':{'weak_model':2}}


def test_failed_embedding_not_repeated():
    r,a,v,t,pcm=fixture(); calls=[]
    def bad(x): calls.append(len(x)); return None
    assert verify_context(r,a,v,t,pcm,bad)[2]=='identity_missing_target'
    assert len(calls)==1
