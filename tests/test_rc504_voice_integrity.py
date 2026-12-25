import os
import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d, service, db, narration_content_cache as nc
from vnvoice.video_tools import Cue


def test_same_metadata_reference_change_blocks_cache(monkeypatch,tmp_path):
    ref=tmp_path/'ref.wav'; ref.write_bytes(b'aaaa'); stamp=ref.stat()
    monkeypatch.setattr(db,'get_voice',lambda _: {'reference_path':str(ref)})
    monkeypatch.setattr(nc,'local_model_profile',lambda:'model')
    def synth(text,out,**kw):
        sf.write(out,np.full(4800,.2),24000)
        ref.write_bytes(b'bbbb'); os.utime(ref,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
    monkeypatch.setattr(service,'synthesize',synth)
    out=tmp_path/'out.wav'; out.write_bytes(b'old')
    cache=tmp_path/'cache'
    with pytest.raises(RuntimeError,match='Nội dung mẫu giọng'):
        d.render_subtitle_dubbing([Cue(0,1000,'one')],str(out),voice='custom',checkpoint_dir=cache)
    assert out.read_bytes()==b'old' and not list(cache.glob('*.wav'))


def test_profile_telemetry(monkeypatch,tmp_path):
    monkeypatch.setattr(nc,'local_model_profile',lambda:'model')
    monkeypatch.setattr(service,'synthesize',lambda text,out,**kw:sf.write(out,np.full(4800,.2),24000))
    stats={}; args=([Cue(0,1000,'one')],str(tmp_path/'out.wav'))
    d.render_subtitle_dubbing(*args,checkpoint_dir=tmp_path/'cache',timing_out=stats)
    assert stats['model_profile_checks']==3 and stats['model_profile_seconds']>=0
    d.render_subtitle_dubbing(*args,checkpoint_dir=tmp_path/'cache',timing_out=stats)
    assert stats['model_profile_checks']==2 and stats['base_cache_hits']==1


def test_cached_clause_mutation_rejected(monkeypatch,tmp_path):
    import shutil
    text='Xin chào, chúng ta đi thôi!'
    monkeypatch.setattr(nc,'local_model_profile',lambda:'model')
    monkeypatch.setattr(service,'synthesize',lambda t,out,**kw:sf.write(out,np.full(96000 if t==text else 24000,.2),24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,*a,**k:shutil.copyfile(src,dst))
    cache=tmp_path/'cache'; out=tmp_path/'out.wav'
    args=([Cue(0,2500,text)],str(out)); kw=dict(target_duration_ms=2500,alignment_mode='safe',checkpoint_dir=cache,review_only=True,verify_fit=True)
    assert d.render_subtitle_dubbing(*args,**kw)['rows'][0]['clause_recovery']=='shorter'
    alt=next(cache.glob('clauses-*.wav')); original=d.fit_cached_audio
    def mutate(*a,**k):
        result=original(*a,**k)
        sf.write(alt,np.full(48001,.2),24000)
        return result
    monkeypatch.setattr(d,'fit_cached_audio',mutate)
    with pytest.raises(RuntimeError,match='(?:Checkpoint giọng đã thay đổi|Audio đã thay đổi khi căn chỉnh)'):
        d.render_subtitle_dubbing(*args,**kw)
