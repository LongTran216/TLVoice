import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('model_manager_13_3',Path(__file__).resolve().parents[1]/'scripts'/'model_manager_13_3.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def test_missing_model(tmp_path):
 assert m.model_state('speechbrain',tmp_path/'missing')=='not_downloaded'
def test_empty_model(tmp_path):
 assert m.model_state('speechbrain',tmp_path)=='empty_directory'
def test_incomplete_model(tmp_path):
 (tmp_path/'random.txt').write_text('x')
 assert m.model_state('speechbrain',tmp_path)=='incomplete_or_unrecognized'
def test_files_present_not_inference(tmp_path):
 (tmp_path/'hyperparams.yaml').write_text('test')
 assert m.model_state('speechbrain',tmp_path)=='files_present_unverified'
def test_isolated_env_missing(tmp_path):
 assert m.check_subprocess(tmp_path/'missing-python','pass')['ok'] is False
