import wave
from test_rc945_verification_quality import CountStream
from test_rc940_conflict_verification import hypothesis, Model, wav, Cue, DecodeBudget, verify_conflicts


def test_same_context_reuses_raw_rows_without_checkpoint(tmp_path):
    # Both padded contexts are [0, 1600]; targets are classified separately.
    c={(100,500,100,1000,'A','X'),(600,1000,600,1000,'B','Y')}
    # Second target starts at 600 so its padded context also begins at zero.
    m=Model([[hypothesis(.6,1.,'Y',.95)]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        counted=CountStream(f)
        r=verify_conflicts(m,counted,c,[Cue(100,500,'A'),Cue(600,1000,'B')],'zh',DecodeBudget(1,2))
    assert counted.reads==1 and r['calls']==1 and r['memory_hits']==1
    assert len(r['examples'])==2 and r['examples'][1]['source']=='memory'
    assert r['examples'][1]['status']=='supports_alternative'


def test_optional_pcm_error_does_not_abort_review(tmp_path):
    class Broken(CountStream):
        def readframes(self,n): return b''
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=verify_conflicts(Model([]),Broken(f),{(1000,1500,1000,1500,'A','B')},[Cue(1000,1500,'A')],'zh',DecodeBudget(1,2))
    assert r['calls']==0 and r['examples'][0]['status']=='decode_error'
