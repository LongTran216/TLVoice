import sys, types, json
from vnvoice import chinese_asr, asr_setup

def test_paraformer_signature(monkeypatch,tmp_path):
    class R:
        @staticmethod
        def from_paraformer(*,paraformer,tokens,num_threads,provider):
            assert paraformer.endswith('model.int8.onnx') and provider=='cpu'
            return 'ok'
        @staticmethod
        def from_sense_voice(*,model,tokens,num_threads,provider,language,use_itn):
            assert language=='zh' and use_itn
            return 'ok'
    monkeypatch.setitem(sys.modules,'sherpa_onnx',types.SimpleNamespace(OfflineRecognizer=R))
    assert chinese_asr.create_recognizer('paraformer-zh','zh',tmp_path)=='ok'
    assert chinese_asr.create_recognizer('sensevoice','zh',tmp_path)=='ok'

def test_complete_cache(monkeypatch,tmp_path):
    p=tmp_path/'model.part';p.write_bytes(b'abc');url='https://example.com/a'
    p.with_suffix('.json').write_text(json.dumps({'url':url,'total':3}))
    def fail(*a,**kw): raise AssertionError('unexpected network')
    monkeypatch.setattr(asr_setup,'urlopen',fail)
    asr_setup.download(url,p)
    assert p.read_bytes()==b'abc'

def test_legacy_cache(monkeypatch,tmp_path):
    p=tmp_path/'paraformer-zh.part'
    with p.open('wb') as f: f.truncate(77920048)
    url=asr_setup.BASE+asr_setup.RELEASES['paraformer-zh']+'.tar.bz2'
    p.with_suffix('.json').write_text(json.dumps({'url':url,'etag':'"a"'}))
    def fail(*a,**kw): raise AssertionError('unexpected network')
    monkeypatch.setattr(asr_setup,'urlopen',fail)
    asr_setup.download(url,p)

def test_probe_logs(tmp_path,monkeypatch):
    import subprocess, pytest
    real=subprocess.Popen
    def fake(args,**kw): return real([sys.executable,'-c','import sys; print("Sherpa diagnostic",file=sys.stderr); sys.exit(1)'],**kw)
    monkeypatch.setattr(asr_setup.subprocess,'Popen',fake)
    with pytest.raises(RuntimeError,match='Sherpa diagnostic'): asr_setup.probe('paraformer-zh',tmp_path)
