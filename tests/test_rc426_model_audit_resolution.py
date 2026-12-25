from types import SimpleNamespace
import sys
import pytest
from vnvoice.model_cache_audit import audit_cache, classify, format_report
from vnvoice.story_resolution import resolve_before
from vnvoice.story_unified import CharacterIndex

@pytest.mark.parametrize('text', ['Thiếu nữ tên là Tiểu Hi khẽ hỏi:', 'Nha hoàn có tên là Tiểu Hi xua tay:'])
def test_explicit_descriptor_name(text):
    idx=CharacterIndex([],{'tiểu hi':'Tiểu Hi'})
    assert resolve_before(text,idx).speaker=='Tiểu Hi'

@pytest.mark.parametrize('text',['Thiếu nữ tên là Tiểu Hi định nói:', 'Thiếu nữ tên là Tiểu Hi nhìn Tần Dịch nói:', 'Thiếu nữ tên là Tiểu Hi không nói:'])
def test_descriptor_abstain(text):
    idx=CharacterIndex([],{'tiểu hi':'Tiểu Hi','tần dịch':'Tần Dịch'})
    assert resolve_before(text,idx) is None

def test_read_only_cache(tmp_path,monkeypatch):
    repo=SimpleNamespace(repo_id='speechbrain/spkrec-ecapa-voxceleb',repo_type='model',size_on_disk=123,repo_path=tmp_path/'repo')
    info=SimpleNamespace(repos=[repo],size_on_disk=123,warnings=['partial'])
    monkeypatch.setitem(sys.modules,'huggingface_hub',SimpleNamespace(scan_cache_dir=lambda p:info,constants=SimpleNamespace(HF_HUB_CACHE=str(tmp_path))))
    result=audit_cache()
    assert result['bytes']==123 and result['warnings']==['partial']
    assert 'Tùy chọn' in result['repos'][0]['status']
    assert 'Không tự động xóa' in format_report({'cache':result,'packages':[]})
    assert list(tmp_path.iterdir())==[]

def test_missing_cache(tmp_path,monkeypatch):
    monkeypatch.setitem(sys.modules,'huggingface_hub',SimpleNamespace(scan_cache_dir=lambda p:pytest.fail('unexpected scan'),constants=SimpleNamespace(HF_HUB_CACHE=str(tmp_path/'missing'))))
    assert audit_cache()['repos']==[]

def test_protected():
    assert 'Bảo vệ' in classify('pnnbao-ump/VieNeu-TTS-v3-Turbo')
    assert 'Chưa rõ' in classify('OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX')
