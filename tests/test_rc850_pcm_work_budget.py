from vnvoice.dialogue_recovery import scan_gaps_pcm
from test_rc849_overlap_recovery import wav

def test_covered_tail_skips_pcm_read(tmp_path,monkeypatch):
    import vnvoice.dialogue_recovery as d
    original=d._pcm
    reads=[]
    def read(f,a,b):
        reads.append((a,b)); return original(f,a,b)
    monkeypatch.setattr(d,'_pcm',read)
    result=scan_gaps_pcm(wav(tmp_path,15.25),[],gate=lambda x,t:[(0,len(x))])
    assert reads==[(0,244000)]
    assert result['scanned_samples']==244000
    assert result['avoided_pcm_samples']==12000
    assert result['speech_spans']==[(0,244000)]

def test_partial_overlap_preserves_reads(tmp_path):
    r=scan_gaps_pcm(wav(tmp_path,20),[],gate=lambda x,t:[(0,len(x))])
    assert r['scanned_samples']==336000
    assert r['avoided_pcm_samples']==0
    assert r['speech_spans']==[(0,320000)]
    assert r['pcm_read_samples']==320000
    assert r['overlap_pcm_reused_samples']==16000

def test_overlap_pcm_exact_and_reset_between_free_ranges(tmp_path,monkeypatch):
    import numpy as np
    import wave
    from vnvoice.video_tools import Cue
    p=tmp_path/'varied.wav'
    data=(np.arange(40*16000,dtype=np.int64)%20000+1).astype('<i2')
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(data.tobytes())
    expected=[(0,248000),(232000,320000),(336000,584000),(568000,640000)]
    seen=[]
    def gate(x,t):
        a,b=expected[len(seen)]; np.testing.assert_array_equal(x,data[a:b].astype(np.float32)/32768)
        seen.append((a,b)); return [(0,len(x))]
    r=scan_gaps_pcm(p,[Cue(20000,21000,'existing')],gate=gate)
    assert seen==expected
    assert r['pcm_read_samples']==624000
    assert r['overlap_pcm_reused_samples']==32000
