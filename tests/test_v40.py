from urllib.error import HTTPError
import io
from vnvoice.character_director import Segment, plausible_name, resolve_unknown_with_api, _retry_delay, parse_story
from vnvoice import db
from vnvoice.voice_storage import reconcile_voice_library


def test_generic_phrases_not_characters():
    for name in ('một dị năng giả','một trong số chúng','Đúng như lời cô','vội vàng','hờ hững'):
        assert not plausible_name(name)
    assert plausible_name('Hạ Bình Sinh')


def test_lossless_segmentation():
    source='Hạ Bình Sinh nói: “Xin chào!” Rồi im lặng.'
    assert ''.join(s.text for s in parse_story(source)) == source


def test_ai_batches_without_changing_source(monkeypatch):
    import vnvoice.character_director as cd
    source='Hạ Bình Sinh nói: “Xin chào!” “Tôi đồng ý.”'
    segs=parse_story(source)
    unknown=[i for i,s in enumerate(segs) if s.kind=='dialogue' and s.speaker=='Chưa xác định']
    calls=[]
    def fake(provider,endpoint,model,key,prompt,timeout):
        calls.append(prompt)
        return {'assignments':[{'id':i,'speaker':'Hạ Bình Sinh'} for i in unknown]}
    monkeypatch.setattr(cd,'ai_provider_request',fake)
    resolve_unknown_with_api(source,segs,endpoint='https://example.com',model='x',api_key='x',batch_size=5,min_interval=0)
    assert len(calls)<=1
    assert ''.join(s.text for s in segs)==source


def test_retry_after():
    error=HTTPError('https://example.com',429,'Too many',{'Retry-After':'7'},None)
    assert _retry_delay(error,0)==7


def test_voice_library_scan_and_repair(tmp_path,monkeypatch):
    monkeypatch.setattr(db,'DB_PATH',tmp_path/'db.sqlite3')
    db.init_db()
    voice_dir=tmp_path/'voices';voice_dir.mkdir()
    (voice_dir/'Lan.mp3').write_bytes(b'fake')
    db.add_voice('Lan',str(tmp_path/'old'/'Lan.mp3'))
    result=reconcile_voice_library(voice_dir)
    assert result['updated']==1
    assert db.get_voice('Lan')['reference_path']==str(voice_dir/'Lan.mp3')
    (voice_dir/'Nam.wav').write_bytes(b'fake')
    result=reconcile_voice_library(voice_dir)
    assert result['added']==1
    assert db.get_voice('Nam') is not None
