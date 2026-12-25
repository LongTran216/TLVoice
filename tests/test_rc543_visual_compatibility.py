from types import SimpleNamespace as NS
import pytest
from vnvoice import visual_model_setup as setup


def cv(version='5.1.0', face=True):
    obj=NS(__version__=version, FaceDetectorYN=NS(create=lambda:None), dnn=NS(DNN_BACKEND_OPENCV=3,DNN_TARGET_CPU=0))
    if face: obj.FaceRecognizerSF=NS(create=lambda:None)
    return obj

@pytest.mark.parametrize('version',['4.14.0','5.1.0'])
def test_capability_not_version(version):
    setup.check_opencv(cv(version),sface=True)


def test_sface_optional():
    setup.check_opencv(cv(face=False))
    with pytest.raises(RuntimeError,match='FaceRecognizerSF.create'): setup.check_opencv(cv(face=False),sface=True)


def test_noncallable_factory():
    obj=cv();obj.FaceDetectorYN.create=1
    with pytest.raises(RuntimeError,match='FaceDetectorYN.create'): setup.check_opencv(obj)


def test_missing_cpu_target():
    obj=cv();del obj.dnn.DNN_TARGET_CPU
    with pytest.raises(RuntimeError,match='DNN_TARGET_CPU'): setup.check_opencv(obj)


def test_diagnose_no_install(monkeypatch,capsys):
    import sys
    monkeypatch.setattr(sys,'argv',['setup','install','--diagnose','--sface'])
    monkeypatch.setattr(setup,'environment_info',lambda:{'sface_api':True})
    monkeypatch.setattr(setup,'install_dependencies',lambda **kw:pytest.fail('install'))
    assert setup.main()==0
    assert 'sface_api' in capsys.readouterr().out


def test_diagnose_failure(monkeypatch):
    import sys
    monkeypatch.setattr(sys,'argv',['setup','verify','--diagnose','--sface'])
    monkeypatch.setattr(setup,'environment_info',lambda:{'yunet_api':True,'sface_api':False})
    assert setup.main()==1
