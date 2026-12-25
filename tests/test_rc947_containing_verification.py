import wave
from test_rc945_verification_quality import CountStream
from test_rc940_conflict_verification import hypothesis, Model, wav, Cue, DecodeBudget, verify_conflicts


def test_containing_context_preserves_original_origin(tmp_path):
    # First group has two distinct alternatives, so ranks ahead of the second.
    # Context [400,3100] contains [1400,3000], with a different origin.
    conflicts={(1000,1400,1000,2500,'A','X'),(1000,1400,1000,1400,'A','Z'),(2000,2400,2000,2400,'B','Y')}
    cues=[Cue(1000,1400,'A'),Cue(2000,2400,'B')]
    m=Model([[hypothesis(1.6,2.0,'Y',.95)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        stream=CountStream(f)
        r=verify_conflicts(m,stream,conflicts,cues,'zh',DecodeBudget(1,3))
    assert stream.reads==1 and r['calls']==1 and r['containing_hits']==1
    e=r['examples'][1]
    assert e['source']=='memory_containing' and e['status']=='supports_alternative'
    assert (e['matched_start_ms'],e['matched_end_ms'])==(2000,2400)
    assert [c.text for c in cues]==['A','B']


def test_partial_overlap_is_not_containment(tmp_path):
    conflicts={(1000,1400,1000,2000,'A','X'),(1000,1400,1000,1400,'A','Z'),(2000,2400,2000,2400,'B','Y')}
    m=Model([[hypothesis(.6,1.0,'X',.95)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(m,f,conflicts,[Cue(1000,1400,'A'),Cue(2000,2400,'B')],'zh',DecodeBudget(1,3))
    assert r['calls']==1 and r['containing_hits']==0 and r['deferred']==1
