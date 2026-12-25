import json
import pytest
from vnvoice import video_session_recovery as r


def snapshot(text='Xin chào'):
    return {'schema':1, 'video':'video.mp4', 'rows':[['00:00:00.000','00:00:01.000',text,'50,90','']], 'position_ms':0}


def test_backup_and_fallback(tmp_path):
    p=tmp_path/'video.json'
    assert r.save_snapshot(p,snapshot())
    assert r.save_snapshot(p,snapshot('Mới'))
    assert r.load_snapshot(p)==(snapshot('Mới'),False)
    p.write_text('{')
    assert r.load_snapshot(p)==(snapshot(),True)
    assert r.save_snapshot(p,snapshot('Khôi phục'))
    assert r.backup_path(p).exists()
    assert json.loads(r.backup_path(p).read_text())==snapshot()


def test_unchanged_timestamp(tmp_path):
    p=tmp_path/'video.json'
    r.save_snapshot(p,dict(snapshot(),saved_at='first'))
    assert not r.save_snapshot(p,dict(snapshot(),saved_at='second'))
    assert not r.backup_path(p).exists()
    assert json.loads(p.read_text())['saved_at']=='first'


@pytest.mark.parametrize('changes',[{'schema':True},{'rows':None},{'rows':[['bad']]},{'position_ms':-1},{'position_ms':'10'},{'video':[]},{'dialogue_ids':42},{'rows':[], 'video':''}])
def test_invalid_keeps_original(tmp_path,changes):
    p=tmp_path/'video.json'; r.save_snapshot(p,snapshot())
    with pytest.raises(ValueError): r.save_snapshot(p,dict(snapshot(),**changes))
    assert r.load_snapshot(p)==(snapshot(),False)


def test_failed_replace_keeps_original(tmp_path,monkeypatch):
    p=tmp_path/'video.json'; r.save_snapshot(p,snapshot())
    original=r.os.replace
    def fail(src,dst):
        if dst==p: raise OSError('disk error')
        original(src,dst)
    monkeypatch.setattr(r.os,'replace',fail)
    with pytest.raises(OSError): r.save_snapshot(p,snapshot('new'))
    assert r.load_snapshot(p)==(snapshot(),False)
    assert not list(tmp_path.glob('*.tmp'))


def test_size_limit(tmp_path,monkeypatch):
    p=tmp_path/'video.json'; r.save_snapshot(p,snapshot())
    monkeypatch.setattr(r,'MAX_BYTES',10)
    with pytest.raises(ValueError): r.load_snapshot(p)
    with pytest.raises(ValueError): r.save_snapshot(p,snapshot())
