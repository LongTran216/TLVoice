import os
import shutil
import wave
import pytest
from vnvoice import asr_runtime, decoded_audio_cache as pcm, runtime_diagnostics


def make_wav(p):
    with wave.open(str(p), 'wb') as f:
        f.setparams((1, 2, 16000, 0, 'NONE', ''))
        f.writeframes(bytes(3200))


@pytest.mark.parametrize('cached', [False, True])
def test_hardlink_refused_before_decode(tmp_path, cached):
    src=tmp_path/'source.wav'; make_wav(src)
    dst=tmp_path/'alias.wav'; os.link(src,dst)
    with pytest.raises(ValueError, match='ghi đè'):
        pcm.prepare_audio(src,dst,checkpoint_dir=tmp_path/'cache' if cached else None)
    assert src.samefile(dst)
    assert not (tmp_path/'cache').exists()


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg absent')
def test_direct_decode_same_size_mtime_mutation(tmp_path, monkeypatch):
    src=tmp_path/'source.wav'; make_wav(src)
    dst=tmp_path/'output.wav'; dst.write_bytes(b'previous')
    original=asr_runtime.inspect_log
    before=src.stat()
    def mutate(*args):
        result=original(*args)
        data=bytearray(src.read_bytes()); data[-1]=1; src.write_bytes(data)
        os.utime(src,ns=(before.st_atime_ns,before.st_mtime_ns))
        if src.stat().st_ctime_ns==before.st_ctime_ns:
            pytest.skip('filesystem ctime does not distinguish mutation')
        return result
    monkeypatch.setattr(asr_runtime,'inspect_log',mutate)
    with pytest.raises(RuntimeError, match='đã thay đổi'):
        asr_runtime.extract_audio(src,dst)
    assert dst.read_bytes()==b'previous'


def test_alias_created_during_cached_decode(tmp_path, monkeypatch):
    src=tmp_path/'source.wav'; make_wav(src)
    dst=tmp_path/'output.wav'; exe=tmp_path/'ffmpeg'; exe.write_bytes(b'exe')
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda _:str(exe))
    def decode(s,t,cancel=None):
        make_wav(t); os.link(src,dst)
        return dict(recovered=False,duration_seconds=.1)
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    # Creating a hardlink may change ctime, so either identity or alias guard rejects.
    with pytest.raises((ValueError,RuntimeError)):
        pcm.prepare_audio(src,dst,checkpoint_dir=tmp_path/'cache')
    assert src.samefile(dst)
    assert not list((tmp_path/'cache').rglob('*.zip'))
