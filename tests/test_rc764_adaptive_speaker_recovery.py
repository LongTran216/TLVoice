import numpy as np
import pytest
from test_rc250_identity_verification import fixture
from vnvoice.speaker_identity_verify import verify_context

@pytest.mark.parametrize('kind',['duplicate','silent','all_duplicate'])
def test_impossible_anchor_bank_spends_no_inference(kind):
    r,a,v,t,pcm=fixture()
    if kind=='duplicate': pcm[2000*16:3500*16]=pcm[:1500*16]
    elif kind=='silent': pcm[5000*16:6500*16]=0
    else:
        # all three anchors have the same PCM fingerprint
        pcm[2000*16:3500*16]=pcm[:1500*16]
        pcm[5000*16:6500*16]=pcm[:1500*16]
    calls=[]
    assert verify_context(r,a,v,t,pcm,lambda x: calls.append(x) or [1,0])=={2:'identity_missing_anchors'}
    assert not calls

def test_valid_bank_preserves_verification_and_budget():
    calls=[]
    assert verify_context(*fixture(),lambda x: calls.append(len(x)) or [1,0],budget=4)=={2:'identity_verified'}
    assert len(calls)==4
