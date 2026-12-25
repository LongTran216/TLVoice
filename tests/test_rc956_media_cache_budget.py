from vnvoice import timeline_media as tm
from threading import Event
from concurrent.futures import ThreadPoolExecutor


def test_byte_budget_lru_and_oversize(tmp_path):
    p = str(tmp_path/'source'); open(p,'wb').close()
    calls=[]
    @tm._successful_cache(10, lambda *a: True, maxbytes=600)
    def get(path, size, key):
        calls.append(key)
        return [bytes(size)]
    get(p,200,1); get(p,200,2); get(p,200,1); get(p,200,3)
    get(p,200,1); get(p,200,2)
    assert calls == [1,2,3,2]
    get(p,1000,4); get(p,1000,4)
    assert calls[-2:]==[4,4]


def test_clear_during_inflight_does_not_repopulate(tmp_path):
    p=str(tmp_path/'source'); open(p,'wb').close()
    started=Event(); release=Event(); calls=[]
    @tm._successful_cache(2,lambda *a:True)
    def get(path):
        calls.append(1); started.set(); assert release.wait(5); return [1]
    with ThreadPoolExecutor(1) as pool:
        future=pool.submit(get,p)
        try:
            assert started.wait(5); get.cache_clear()
        finally: release.set()
        assert future.result(timeout=5)==[1]
    assert get(p)==[1] and len(calls)==2


def test_repeated_times_persist_and_preserve_slots(tmp_path,monkeypatch):
    p=str(tmp_path/'source'); open(p,'wb').close()
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    calls=[]
    monkeypatch.setattr(tm,'_viewport_frame',lambda p,s,t: calls.append(t) or b'\xff\xd8frame')
    tm.viewport_thumbnails.cache_clear()
    try:
        a=tm.viewport_thumbnails(p,1,0,2,32)
        assert len(a)==32 and len(calls)==3
        tm.viewport_thumbnails.cache_clear()
        assert tm.viewport_thumbnails(p,1,0,2,32)==a and len(calls)==3
    finally: tm.viewport_thumbnails.cache_clear()


def test_wrong_timestamp_disk_cache_rebuilt(tmp_path,monkeypatch):
    import json
    p=str(tmp_path/'source'); open(p,'wb').close()
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    calls=[]
    monkeypatch.setattr(tm,'_viewport_frame',lambda p,s,t: calls.append(t) or b'\xff\xd8frame')
    tm.viewport_thumbnails.cache_clear()
    try:
        a=tm.viewport_thumbnails(p,1,0,1000,2)
        target=next((tmp_path/'cache').glob('*.json'))
        data=json.loads(target.read_text()); data[0][0]=123; target.write_text(json.dumps(data))
        tm.viewport_thumbnails.cache_clear()
        assert tm.viewport_thumbnails(p,1,0,1000,2)==a and len(calls)==4
    finally: tm.viewport_thumbnails.cache_clear()
