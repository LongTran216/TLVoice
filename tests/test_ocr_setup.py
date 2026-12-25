import io
from unittest.mock import patch
import pytest
from vnvoice import ocr_setup as m


def test_profile_isolation_and_validation(tmp_path):
    assert m.data_dir('fast',tmp_path)!=m.data_dir('best',tmp_path)
    with pytest.raises(ValueError): m.language_codes('../eng')
    with pytest.raises(ValueError): m.data_dir('../x',tmp_path)


def test_offline_missing_never_downloads(tmp_path):
    with patch.object(m,'resolve_tesseract',return_value='dummy'), patch('vnvoice.secure_http.urlopen') as fetch:
        with pytest.raises(RuntimeError,match='Offline'): m.prepare_ocr('eng',root=tmp_path,offline=True)
        fetch.assert_not_called()


def test_download_then_reuse(tmp_path, monkeypatch):
    # Explicitly allow the mocked online branch, even under production_acceptance's offline profile.
    monkeypatch.delenv('VNVOICE_INSTALL_OFFLINE', raising=False)
    monkeypatch.delenv('UV_OFFLINE', raising=False)
    with patch.object(m,'resolve_tesseract',return_value='dummy'), patch.object(m,'verify_model') as verify, patch('vnvoice.secure_http.urlopen',return_value=io.BytesIO(b'x'*2048)) as fetch:
        result=m.prepare_ocr('eng','best',root=tmp_path)
        assert result['languages']==['eng']
        assert (m.data_dir('best',tmp_path)/'eng.traineddata').stat().st_size==2048
        m.prepare_ocr('eng','best',root=tmp_path,offline=True)
        assert fetch.call_count==1 and verify.call_count==2


@pytest.mark.parametrize('key,value',[('VNVOICE_INSTALL_OFFLINE','1'),('UV_OFFLINE','true')])
def test_offline_environment_never_downloads(tmp_path, monkeypatch, key, value):
    monkeypatch.setenv(key,value)
    with patch.object(m,'resolve_tesseract',return_value='dummy'), patch('vnvoice.secure_http.urlopen') as fetch:
        with pytest.raises(RuntimeError,match='Offline'): m.prepare_ocr('eng',root=tmp_path)
        fetch.assert_not_called()


def test_failed_validation_never_replaces_existing(tmp_path):
    folder=m.data_dir('fast',tmp_path);folder.mkdir(parents=True);target=folder/'eng.traineddata';target.write_bytes(b'old')
    with patch.object(m,'resolve_tesseract',return_value='dummy'),patch.object(m,'verify_model',side_effect=RuntimeError('bad')),patch('vnvoice.secure_http.urlopen',return_value=io.BytesIO(b'x'*2048)):
        with pytest.raises(RuntimeError): m.prepare_ocr('eng',root=tmp_path)
    assert target.read_bytes()==b'old'
