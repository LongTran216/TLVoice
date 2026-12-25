import io,json
import pytest
from vnvoice import gemini_quota as q, gemini_adaptive as a

def test_usage_and_daily(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); monkeypatch.setenv('VNVOICE_GEMINI_RPD','1')
    row=q.reserve('key','model',100)
    q.finish(row,{'promptTokenCount':90,'candidatesTokenCount':30,'thoughtsTokenCount':5,'totalTokenCount':125},'received')
    assert q.summary('key','model')==(1,90,30,5,125)
    with pytest.raises(RuntimeError,match='RPD'): q.reserve('key','model',100)

def test_count(monkeypatch):
    def fake(req,**kwargs):
        assert json.loads(req.data)['generateContentRequest']['model']=='models/gemini-test'
        return io.BytesIO(b'{"totalTokens":123}')
    monkeypatch.setattr(a,'urlopen',fake)
    assert a.count_tokens({'contents':[]},'key','gemini-test')==123

def test_tpm_guard(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); monkeypatch.setenv('VNVOICE_GEMINI_TPM','10')
    with pytest.raises(RuntimeError,match='TPM'): q.reserve('key','model',11)
