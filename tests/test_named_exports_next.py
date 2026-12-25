from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pytest
from vnvoice.export_names import suggested_path, available_path, safe_component, publish_subtitles
from vnvoice.video_tools import Cue, write_srt, read_subtitles


def test_windows_name(tmp_path):
    p = suggested_path(tmp_path, r'G:\Phim\Tây Du Ký.mp4', 'ASR', '.srt', language='zh', now=datetime(2026,11,27,18,30,5))
    assert p.name == 'Tây_Du_Ký__ASR__zh__20261127-183005.srt'
    assert safe_component('CON') == '_CON'
    assert safe_component('NUL.txt') == '_NUL.txt'
    assert safe_component('a:b?c') == 'a_b_c'
    assert len(safe_component('x'*500)) == 90


def test_existing_reserved(tmp_path):
    p = tmp_path/'out.wav'; p.write_bytes(b'old')
    assert available_path(p, [tmp_path/'OUT__02.WAV']) == tmp_path/'out__03.wav'
    assert p.read_bytes() == b'old'


def test_exclusive_publish(tmp_path):
    path = tmp_path/'sub.srt'; path.write_bytes(b'old')
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda i: publish_subtitles([Cue(0,1000,str(i))],path,write_srt),range(12)))
    assert len(set(results)) == 12
    assert path.read_bytes() == b'old'
    assert {read_subtitles(p)[0].text for p in results} == {str(i) for i in range(12)}


def test_failure_does_not_publish(tmp_path):
    path=tmp_path/'x.srt'
    def bad(c,p):
        p.write_text('partial'); raise RuntimeError('bad')
    with pytest.raises(RuntimeError): publish_subtitles([],path,bad)
    assert not path.exists()
    assert not list(tmp_path.iterdir())


def test_gui_hooks():
    text=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    for task in ("'ASR', language", "'Translate', f'", "'Embedded', stream["):
        assert task in text
    assert '"Hybrid-"+side' not in text  # RC30 removed video OCR/Hybrid GUI.
    assert 'không gắn track cũ' in text
