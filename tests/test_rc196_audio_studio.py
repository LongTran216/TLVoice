import shutil
import wave
import pytest
from vnvoice import audio_mixer as m


def tone(p):
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,8000,0,'NONE','not compressed'))
        w.writeframes(b'\x01\x10'*8000)


def test_progress_tail(tmp_path):
    p=tmp_path/'progress'
    p.write_bytes(b'old=1\n'*50000+b'out_time_us=123456\nprogress=continue\nout_time_us=999')
    assert m._latest_progress_us(p)==123456
    with p.open('ab') as f: f.write(b'\n')
    assert m._latest_progress_us(p)==999


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='FFmpeg required')
@pytest.mark.parametrize('normalize',[False,True])
def test_source_change_preserves_output(tmp_path,normalize):
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo'];tone(a);tone(b);o.write_bytes(b'old')
    from unittest.mock import patch
    with patch.object(m,'source_unchanged',lambda src,stamp: src!=a):
        with pytest.raises(RuntimeError,match='Nguồn âm thanh đã thay đổi'):
            m.mix_audio(a,b,o,normalize=normalize)
    assert o.read_bytes()==b'old'


def test_truncated_wave(tmp_path):
    a,b,o=[tmp_path/(x+'.wav') for x in 'abo'];tone(a);tone(b);o.write_bytes(b'old')
    a.write_bytes(a.read_bytes()[:-20])
    with pytest.raises(RuntimeError,match='cắt cụt'):m.mix_audio(a,b,o)
    assert o.read_bytes()==b'old'
