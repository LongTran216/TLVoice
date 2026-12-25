import numpy as np
import pytest
import soundfile as sf
from threading import Event
from vnvoice.subtitle_dubbing import sparse_output_blocks

@pytest.mark.parametrize('gain',[1.,.37])
def test_sparse_wav(tmp_path,gain):
    track=np.memmap(tmp_path/'track',dtype='float32',mode='w+',shape=(10003,))
    track[:]=np.nan # simulate unspecified unwritten mapped contents
    spans=[(12,123),(123,400),(8023,9900)]
    expected=np.zeros(len(track),np.float32)
    rng=np.random.default_rng(969)
    for a,b in spans:
        expected[a:b]=track[a:b]=rng.uniform(-1,1,b-a).astype(np.float32)
    a,b=tmp_path/'old.wav',tmp_path/'new.wav'
    sf.write(a,expected*gain,24000,subtype='PCM_16')
    with sf.SoundFile(b,'w',samplerate=24000,channels=1,subtype='PCM_16') as f:
        for block in sparse_output_blocks(track,spans,len(track),137,gain): f.write(block)
    assert a.read_bytes()==b.read_bytes()
    track._mmap.close()

def test_cancel_and_invalid():
    e=Event(); e.set()
    with pytest.raises(InterruptedError): list(sparse_output_blocks(np.zeros(10),[],10,3,1,e))
    with pytest.raises(ValueError): list(sparse_output_blocks(np.zeros(10),[(2,5),(4,6)],10,3,1))

def test_all_silence():
    out=np.concatenate(list(sparse_output_blocks(np.full(17,np.nan),[],17,4,1)))
    assert np.array_equal(out,np.zeros(17))

def test_long_render(tmp_path,monkeypatch):
    from vnvoice import service
    from vnvoice.video_tools import Cue
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw: sf.write(out,np.full(2400,.1,np.float32),24000))
    report={}
    out=tmp_path/'long.wav'
    render_subtitle_dubbing([Cue(1000,2000,'first'),Cue(600000,601000,'last')],str(out),target_duration_ms=602000,alignment_mode='strict',timing_out=report)
    with sf.SoundFile(out) as f:
        assert f.frames==602*24000
        assert not np.any(f.read(24000,dtype='int16'))
        assert np.any(f.read(2400,dtype='int16'))
        f.seek(300*24000); assert not np.any(f.read(2400,dtype='int16'))
        f.seek(600*24000); assert np.any(f.read(2400,dtype='int16'))
    assert report['mix_zero_init_frames_saved']==602*24000
