from vnvoice.coverage_asr import _PCMWindowCache

def test_multiple_windows_and_reader_isolation():
    cache=_PCMWindowCache(12,3)
    cache.put((1,0,2),b'abcd'); cache.put((1,2,4),b'efgh'); cache.put((2,0,2),b'ijkl')
    assert cache.get((1,0,2))==b'abcd'
    assert cache.get((2,0,2))==b'ijkl'
    cache.put((1,4,6),b'mnop')
    assert cache.get((1,2,4)) is None
    assert cache.size==12

def test_byte_limit_and_replacement():
    cache=_PCMWindowCache(8,32)
    cache.put(1,b'1234'); cache.put(2,b'5678'); cache.put(1,b'12')
    assert cache.size==6
    cache.put(3,b'123456789'); assert cache.get(3) is None
    cache.put(4,b'123456'); assert cache.size==8 and cache.get(2) is None

def test_entry_limit():
    cache=_PCMWindowCache(100,2)
    for i in range(5): cache.put(i,b'x')
    assert list(cache.entries)==[3,4] and cache.size==2

def test_silence_cancel_restores_position(tmp_path):
    import wave, pytest
    from vnvoice.recognition_director import digital_silence
    p=tmp_path/'silent.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(96000))
    class Cancel:
        calls=0
        def is_set(self):
            self.calls+=1
            return self.calls>=2
    with wave.open(str(p),'rb') as f:
        f.setpos(17)
        with pytest.raises(InterruptedError): digital_silence(f,0,3,cancel=Cancel())
        assert f.tell()==17
        assert digital_silence(f,0,3)

def test_real_pcm_report(tmp_path):
    import wave
    from vnvoice.coverage_asr import audit_coverage
    p=tmp_path/'audio.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*16000)
    class Model:
        def transcribe(self,audio,**kw): return iter([]),None
    rows,report=audit_coverage(Model(),p,p,[],'en',1,{'beam_size':5},adaptive=True,selective=True)
    assert rows==[] and report['decode_calls']==2
    assert report['pcm_cache_peak_bytes']==64000
    assert report['coverage_wall_seconds']>=report['whisper_inference_seconds']>=0
