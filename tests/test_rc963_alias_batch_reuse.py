import os
import numpy as np
import soundfile as sf
import pytest
from vnvoice import service, db, subtitle_dubbing as d
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('same_reference,expected',[(True,1),(False,2)])
def test_alias_reuse(tmp_path, monkeypatch, same_reference, expected):
    a=tmp_path/'a.wav'; b=a if same_reference else tmp_path/'b.wav'
    a.write_bytes(b'a'); b.write_bytes(b'a')
    monkeypatch.setattr(db,'get_voice',lambda v:{'reference_path':str({'A':a,'B':b}[v])})
    calls=[]
    def synth(text,out,**kw):
        calls.append(kw['voice']); sf.write(out,np.full(4800,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    report=d.render_subtitle_dubbing([Cue(0,1000,'same',speaker='A'),Cue(1000,2000,'same',speaker='B')],str(tmp_path/'out.wav'),voice_map={'A':'A','B':'B'},target_duration_ms=2000,review_only=True)
    assert len(calls)==expected
    assert report['alias_task_reuses']==2-expected
    assert report['rows'][0]['audio_ms']==report['rows'][1]['audio_ms']

def test_alias_reference_mutation_blocks_output(tmp_path, monkeypatch):
    ref=tmp_path/'ref.wav'; ref.write_bytes(b'aaaa'); stamp=ref.stat()
    monkeypatch.setattr(db,'get_voice',lambda v:{'reference_path':str(ref)})
    def synth(text,out,**kw):
        sf.write(out,np.full(4800,.2),24000)
        ref.write_bytes(b'bbbb'); os.utime(ref,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
    monkeypatch.setattr(service,'synthesize',synth)
    out=tmp_path/'out.wav'; out.write_bytes(b'old')
    with pytest.raises(RuntimeError,match='(?:Nội dung mẫu giọng|Mẫu giọng)'):
        d.render_subtitle_dubbing([Cue(0,1000,'same',speaker='A'),Cue(1000,2000,'same',speaker='B')],str(out),voice_map={'A':'A','B':'B'})
    assert out.read_bytes()==b'old'

def test_presets_not_merged(tmp_path,monkeypatch):
    monkeypatch.setattr(db,'get_voice',lambda v:None)
    calls=[]
    def synth(text,out,**kw):
        calls.append(kw['voice']); sf.write(out,np.full(4800,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    report=d.render_subtitle_dubbing([Cue(0,1000,'same',speaker='A'),Cue(1000,2000,'same',speaker='B')],str(tmp_path/'out.wav'),voice_map={'A':'A','B':'B'},target_duration_ms=2000,review_only=True)
    assert calls==['A','B'] and report['alias_task_reuses']==0
