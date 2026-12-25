from vnvoice import timeline_media as tm


def test_audio_equivalent_requests_share_memory_and_disk(tmp_path, monkeypatch):
    p = str(tmp_path / 'source'); open(p, 'wb').close()
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE', str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE', raising=False)
    calls=[]
    monkeypatch.setattr(tm, '_stream_peaks', lambda *a: calls.append(a) or [.2]*a[3])
    tm.viewport_audio.cache_clear()
    try:
        assert tm.viewport_audio(p,1,0,1000)==tm.viewport_audio(path=p,stamp=1,start=0,end=1000,bins=512)
        assert len(calls)==1
        tm.viewport_audio.cache_clear()
        assert len(tm.viewport_audio(p,1,0,1000,bins=512))==512
        assert len(calls)==1
        assert len(tm.viewport_audio(p,1,0,1000,9999))==4096
        assert len(tm.viewport_audio(p,1,0,1000,4096))==4096
        assert len(calls)==2
        assert len(list((tmp_path/'cache').glob('*.json')))==2
    finally: tm.viewport_audio.cache_clear()


def test_thumbnail_equivalent_requests_share_aggregate(tmp_path, monkeypatch):
    p = str(tmp_path/'source'); open(p,'wb').close()
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE', str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE', raising=False)
    calls=[]
    monkeypatch.setattr(tm,'_viewport_frame',lambda *a: calls.append(a) or b'\xff\xd8frame')
    tm.viewport_thumbnails.cache_clear()
    try:
        a=tm.viewport_thumbnails(p,1,0,32000,100)
        assert a==tm.viewport_thumbnails(path=p,stamp=1,start=0,end=32000,count=32)
        assert len(calls)==32
        tm.viewport_thumbnails.cache_clear()
        assert a==tm.viewport_thumbnails(p,1,0,32000,count=32)
        assert len(calls)==32
        assert len(list((tmp_path/'cache').glob('*.json')))==1
    finally: tm.viewport_thumbnails.cache_clear()
