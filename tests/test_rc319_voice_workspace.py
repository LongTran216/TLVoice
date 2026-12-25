import os
import shutil
import subprocess
import wave
from pathlib import Path
import pytest
from vnvoice.audio_mixer import mix_audio
from vnvoice.narration_content_cache import ContentAudioCache, content_key
from test_audio_mixer_next import tone


def test_cache_deep_corrupt_metadata(tmp_path):
    src=tmp_path/'a.wav'; tone(src,1)
    c=ContentAudioCache(tmp_path/'cache'); key=content_key('a','v','','m')
    assert c.publish(key,src)
    (c.root/(key+'.json')).write_text('['*1500+']'*1500)
    out=tmp_path/'out.wav'; out.write_bytes(b'old')
    assert not c.fetch(key,out,lambda p:True)
    assert out.read_bytes()==b'old'
    assert c.publish(key,src)
    assert c.fetch(key,out,lambda p:True)
    assert out.read_bytes()==src.read_bytes()


def test_linked_cache_root(tmp_path):
    src=tmp_path/'a.wav'; tone(src,1)
    real=tmp_path/'real'; real.mkdir(); link=tmp_path/'link'
    try: link.symlink_to(real,target_is_directory=True)
    except OSError: pytest.skip('symlink unavailable')
    c=ContentAudioCache(link); key=content_key('a','v','','m')
    assert not c.publish(key,src)
    assert not list(real.iterdir())


def test_mixer_rejects_hardlink(tmp_path):
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'; out=tmp_path/'out.wav'
    tone(a,1); tone(b,1); os.link(a,out)
    with pytest.raises(ValueError,match='nguồn'): mix_audio(a,b,out)


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='ffmpeg required')
def test_truncated_media_preserves_mixer_output(tmp_path):
    source=tmp_path/'source.m4a'; b=tmp_path/'b.wav'; out=tmp_path/'out.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=4','-c:a','aac','-movflags','+faststart',str(source)],check=True)
    data=source.read_bytes(); source.write_bytes(data[:len(data)//2]); tone(b,1); out.write_bytes(b'old')
    with pytest.raises(RuntimeError): mix_audio(source,b,out,normalize=False)
    assert out.read_bytes()==b'old'
    assert not list(tmp_path.glob('.mix-*'))


@pytest.mark.parametrize('rate,channels',[(8000,1),(44100,2),(11025,3)])
def test_preview_envelope_parity(tmp_path,rate,channels):
    np=pytest.importorskip('numpy'); sf=pytest.importorskip('soundfile')
    from array import array
    from vnvoice.preview_duck import narration_envelope
    audio=np.random.default_rng(42).normal(0,.1,(rate*2+77,channels)).astype('float32')
    p=tmp_path/'audio.wav'; sf.write(p,audio,rate,subtype='FLOAT')
    step=round(rate*.05)
    expected=array('f',(float(np.sqrt(np.mean(audio[i:i+step]**2,dtype='float64'))) for i in range(0,len(audio),step)))
    actual,ms=narration_envelope(p)
    assert actual==expected
    assert ms==step*1000/rate
