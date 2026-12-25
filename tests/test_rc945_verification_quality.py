import wave
from test_rc940_conflict_verification import hypothesis, Model, wav, Cue, DecodeBudget, verify_conflicts

class CountStream:
    def __init__(self, stream):
        self.stream=stream
        self.reads=0
    def __getattr__(self, name):
        return getattr(self.stream,name)
    def readframes(self,n):
        self.reads+=1
        return self.stream.readframes(n)

def run_review(model, stream):
    return verify_conflicts(model,stream,{(1000,1500,1000,1500,'甲','乙')},[Cue(1000,1500,'甲')],'zh',DecodeBudget(1,2))

def test_single_read(tmp_path):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        counted=CountStream(f)
        r=run_review(Model([[hypothesis(.6,1.1,'乙',.95)]]),counted)
        assert counted.reads==1
        assert r['examples'][0]['status']=='supports_alternative'

def test_low_confidence_competitor_blocks_support(tmp_path):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=run_review(Model([[hypothesis(.6,1.1,'乙',.95),hypothesis(.6,1.1,'甲',.5)]]),f)
        assert r['examples'][0]['status']=='inconclusive'

def test_duplicate_same_content_does_not_block(tmp_path):
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        r=run_review(Model([[hypothesis(.6,1.1,'乙',.95),hypothesis(.6,1.1,'乙',.5)]]),f)
        assert r['examples'][0]['status']=='supports_alternative'
