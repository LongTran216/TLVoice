import numpy as np
import pytest
import soundfile as sf
from threading import Event
from vnvoice.subtitle_dubbing import CompactPCMSpool, sparse_output_blocks

@pytest.mark.parametrize('gain',[1.,.37])
def test_compact_equivalence(tmp_path,gain):
    spans=[(12,123),(123,400),(8023,9900)]
    track=np.zeros(10003,np.float32)
    spool=CompactPCMSpool(tmp_path/'track.dat')
    try:
        rng=np.random.default_rng(970)
        for a,b in spans:
            track[a:b]=rng.uniform(-1,1,b-a).astype(np.float32)
            spool.append(track[a:b])
        a,b=tmp_path/'old.wav',tmp_path/'new.wav'
        for path,blocks in [(a,sparse_output_blocks(track,spans,len(track),137,gain)),(b,spool.blocks(spans,len(track),137,gain))]:
            with sf.SoundFile(path,'w',samplerate=24000,channels=1,subtype='PCM_16') as f:
                for block in blocks: f.write(block)
        assert a.read_bytes()==b.read_bytes()
        assert (tmp_path/'track.dat').stat().st_size==sum(y-x for x,y in spans)*4
    finally: spool.close()

def test_invalid_spool(tmp_path):
    spool=CompactPCMSpool(tmp_path/'track.dat')
    try:
        spool.append(np.ones(5,np.float32))
        with pytest.raises(OSError): list(spool.blocks([(0,6)],10,3,1))
        with pytest.raises(ValueError): list(spool.blocks([(0,4)],10,3,1))
        with pytest.raises(ValueError): list(spool.blocks([(0,3),(2,4)],10,3,1))
        e=Event();e.set()
        with pytest.raises(InterruptedError): list(spool.blocks([(0,5)],10,3,1,e))
    finally: spool.close()

def test_long_render_storage(tmp_path,monkeypatch):
    from vnvoice import service
    from vnvoice.video_tools import Cue
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw: sf.write(out,np.full(2400,.1,np.float32),24000))
    report={}; out=tmp_path/'long.wav'
    render_subtitle_dubbing([Cue(1000,2000,'first'),Cue(600000,601000,'last')],str(out),target_duration_ms=602000,alignment_mode='strict',timing_out=report)
    assert report['mix_intermediate_bytes_saved']==(602*24000-4800)*4
    with sf.SoundFile(out) as f:
        assert f.frames==602*24000
        f.seek(300*24000); assert not np.any(f.read(2400,dtype='int16'))
        f.seek(600*24000); assert np.any(f.read(2400,dtype='int16'))
