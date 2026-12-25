import importlib.util
from pathlib import Path
import sys
import os
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('production_acceptance', ROOT/'scripts/production_acceptance.py')
acceptance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acceptance)


def test_probe_exit_and_timeout(tmp_path):
    for name, code, expected in [('ok','print(123)','passed'),('failure','raise SystemExit(7)','failed'),('slow','import time; time.sleep(10)','timeout')]:
        result = acceptance.run_probe(name,[sys.executable,'-c',code],os.environ.copy(),0.3 if name=='slow' else 5,tmp_path)
        assert result['status'] == expected
        assert (tmp_path/result['log']).is_file()
    assert acceptance.status([{'status':'passed'}]) == 'passed'
    assert acceptance.status([{'status':'passed'},{'status':'not_run'}]) == 'incomplete'
    assert acceptance.status([]) == 'incomplete'


def test_batch_partial_and_invalid_roi():
    from vnvoice.batch_settings import validate_options
    assert validate_options({'burn':True}) == {'burn':True}
    for region in ([], '1,2,3,4', [1,2,3,'4'],[1,2,0,4], [True,2,3,4]):
        with pytest.raises(ValueError,match='Vùng phụ đề'):
            validate_options({'burn':True,'region':region})


def test_ffmpeg_path_idempotent(monkeypatch,tmp_path):
    from vnvoice import runtime_diagnostics as r
    monkeypatch.setattr(r,'validated_ffmpeg_folder',lambda:tmp_path)
    monkeypatch.setenv('PATH',os.pathsep.join([str(tmp_path),'other',str(tmp_path)]))
    monkeypatch.delenv('VNVOICE_FFMPEG_BIN',raising=False)
    r.configure_ffmpeg(); r.configure_ffmpeg()
    assert os.environ['PATH'].split(os.pathsep)==[str(tmp_path),'other']


def test_portable_build_name_matches_verifier():
    builder=(ROOT/'portable_build/build_portable.ps1').read_text(encoding='utf-8-sig')
    verifier=(ROOT/'portable_build/verify_portable.py').read_text(encoding='utf-8')
    from vnvoice import __version__
    name = 'VNVoice_Studio_18_RC' + __version__.split('rc')[-1]
    import subprocess, sys
    assert subprocess.check_output([sys.executable, str(ROOT/'portable_build/verify_portable.py'), '--name'], text=True).strip() == name
    assert "'--name',$portableName" in builder
    assert 'verify_portable.py --name' in builder
    assert "$portableName + '.exe'" in builder
    assert "portable_name()+'.exe'" in verifier
