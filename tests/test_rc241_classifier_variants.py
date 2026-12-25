import hashlib
import importlib.util
from pathlib import Path
import pytest
from vnvoice import voice_classifier as v


def test_variant_paths_and_hashes(monkeypatch,tmp_path):
    monkeypatch.delenv('VNVOICE_VOICE_CLASSIFIER',raising=False)
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); monkeypatch.delenv('VNVOICE_PORTABLE_ROOT',raising=False)
    monkeypatch.delenv('VNVOICE_VOICE_CLASSIFIER_VARIANT',raising=False)
    assert v.model_path().name=='model_quantized.onnx'
    assert v.model_path('v2').name=='model_quantized_v2.onnx'
    assert v.model_spec('v1')[1]!=v.model_spec('v2')[1]
    with pytest.raises(ValueError): v.model_spec('invalid')
    monkeypatch.setenv('VNVOICE_VOICE_CLASSIFIER_VARIANT','v2')
    assert v.model_path().name=='model_quantized_v2.onnx'


def test_install_does_not_replace_other_file(monkeypatch,tmp_path):
    path=tmp_path/'voice.onnx'; path.write_bytes(b'old')
    monkeypatch.setenv('VNVOICE_VOICE_CLASSIFIER',str(path))
    with pytest.raises(RuntimeError,match='tồn tại'): v.install_model('v2')
    assert path.read_bytes()==b'old'


def test_verified_install(monkeypatch,tmp_path):
    import vnvoice.sherpa_models as sm
    path=tmp_path/'voice.onnx'; monkeypatch.setenv('VNVOICE_VOICE_CLASSIFIER',str(path))
    monkeypatch.setattr(v,'V2_SHA256',hashlib.sha256(b'model').hexdigest())
    monkeypatch.setattr(sm,'download',lambda url,p:p.write_bytes(b'model'))
    assert v.install_model('v2')==path
    assert v.valid_model(path,'v2') and not v.valid_model(path,'v1')


def test_metrics_tracks_abstention(tmp_path):
    spec=importlib.util.spec_from_file_location('voice_bench',Path(__file__).resolve().parents[1]/'scripts'/'benchmark_voice_classifier.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    a,b=v.LABELS
    r=m.metrics([a,a,b,b],[a,v.UNKNOWN,a,b]); assert r['correct']==2 and r['wrong']==1 and r['unknown']==1
    assert r['accuracy']==.5 and r['coverage']==.75
    p=tmp_path/'r.csv';p.write_text('start_ms,end_ms,label\n0,1000,male\n500,1500,female\n')
    with pytest.raises(ValueError): m.read_reference(p)
