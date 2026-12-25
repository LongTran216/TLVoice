import os
import pytest
from vnvoice import narration_content_cache as c, pipeline
from test_rc162_document_production import write_wav
from test_rc598_tts_reference_reuse import fake


def test_lru_preserves_recent_and_unknown(tmp_path):
    src=tmp_path/'source.wav'; write_wav(src)
    cache=c.ContentAudioCache(tmp_path/'cache',max_entries=2,max_bytes=3*src.stat().st_size,evict=True)
    a,b,d=[c.content_key(x,'','','profile') for x in 'abd']
    assert cache.publish(a,src) and cache.publish(b,src)
    os.utime(cache.root/(a+'.json'),ns=(1,1))
    os.utime(cache.root/(b+'.json'),ns=(2,2))
    assert cache.fetch(a,tmp_path/'output.wav',pipeline._valid_wav)
    unknown=cache.root/'notes.txt'; unknown.write_text('keep')
    assert cache.publish(d,src)
    assert not (cache.root/(b+'.wav')).exists()
    assert (cache.root/(a+'.wav')).exists() and unknown.read_text()=='keep'
    assert src.exists()


def test_unknown_wav_prevents_eviction_without_destroying_entries(tmp_path):
    src=tmp_path/'source.wav'; write_wav(src)
    cache=c.ContentAudioCache(tmp_path/'cache',max_entries=2,max_bytes=3*src.stat().st_size,evict=True)
    a,b=[c.content_key(x,'','','profile') for x in 'ab']
    assert cache.publish(a,src)
    for name in ('external.wav','other.wav'): (cache.root/name).write_bytes(src.read_bytes())
    assert not cache.publish(b,src)
    assert (cache.root/(a+'.wav')).exists()
    assert (cache.root/'external.wav').exists()


def test_reference_optional_adapter_error_falls_back(fake, monkeypatch):
    from vnvoice.engine import VieNeuEngine
    state,ref,out=fake
    e=VieNeuEngine(reference_reuse=True)
    def fail(*args): raise TypeError('unsupported optional route')
    monkeypatch.setattr(e,'_prepared_reference',fail)
    e.synthesize('text',str(out),reference_audio=str(ref))
    e.synthesize('text',str(out),reference_audio=str(ref))
    assert state['file_calls']==2 and not e._reference_capable


def test_bytes_pressure_and_cancel(tmp_path):
    import threading
    src=tmp_path/'source.wav'; write_wav(src)
    cache=c.ContentAudioCache(tmp_path/'cache',max_entries=10,max_bytes=src.stat().st_size,evict=True)
    a,b=[c.content_key(x,'','','profile') for x in 'ab']
    assert cache.publish(a,src)
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): cache.publish(b,src,cancel=stop)
    assert (cache.root/(a+'.wav')).exists()
    assert cache.publish(b,src)
    assert not (cache.root/(a+'.wav')).exists()
    assert sum(p.stat().st_size for p in cache.root.glob('*.wav')) <= cache.max_bytes


def test_replacing_corrupt_pair_preserves_other_pair(tmp_path):
    src=tmp_path/'source.wav'; write_wav(src)
    cache=c.ContentAudioCache(tmp_path/'cache',max_entries=2,max_bytes=2*src.stat().st_size,evict=True)
    a,b=[c.content_key(x,'','','profile') for x in 'ab']
    assert cache.publish(a,src) and cache.publish(b,src)
    wav=cache.root/(a+'.wav'); data=wav.read_bytes(); wav.write_bytes(data[:-1]+bytes([data[-1]^1]))
    assert cache.publish(a,src)
    assert (cache.root/(b+'.wav')).exists() and wav.read_bytes()==src.read_bytes()
    assert not cache.publish(c.content_key('other','','','profile'),wav)
