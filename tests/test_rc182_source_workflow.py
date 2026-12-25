from pathlib import Path
import io
from PIL import Image


def test_removed_advisory_not_recognition_modes():
    text=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    assert 'Kiểm tra nguồn · đề xuất phương pháp' not in text
    assert '_video_recognition_source_check' not in text
    assert "self._visual_extract_soft()" in text
    assert "self._video_recognize(hybrid=mode == 'hybrid')" in text


def test_region_scan_reuses_probe_and_selected_frame(monkeypatch,tmp_path):
    import vnvoice.subtitle_region_auto as m
    import vnvoice.ocr_setup as setup
    source=tmp_path/'v';source.write_bytes(b'video')
    probes=[]; frames=[]; calls=[]
    def probe(s):
        probes.append(s);return 100,100,12
    buffer=io.BytesIO();Image.new('RGB',(100,100)).save(buffer,format='PNG');png=buffer.getvalue()
    def preview(s,t,*,duration):
        assert duration==12;frames.append(t);return png
    def ocr(*args,**kwargs):
        calls.append(1);return f'5\t1\t1\t1\t1\t1\t30\t80\t40\t5\t90\t第{["一","二","三"][len(calls)-1]}章'.encode()
    monkeypatch.setattr(m,'probe',probe);monkeypatch.setattr(m,'region_preview',preview)
    monkeypatch.setattr(setup,'ready_runtime',lambda *a:('tesseract',None));monkeypatch.setattr(m.subprocess,'check_output',ocr)
    r=m.scan_region(source,samples=3)
    assert r['support']==3 and r['frame']==png
    assert len(probes)==1 and len(frames)==3 and len(calls)==3


def test_changed_source_rejected(monkeypatch,tmp_path):
    import pytest
    import vnvoice.subtitle_region_auto as m
    source=tmp_path/'v';source.write_bytes(b'video')
    monkeypatch.setattr(m,'probe',lambda s:(100,100,12))
    def preview(*args,**kwargs):
        source.write_bytes(b'changed source');return b'frame'
    monkeypatch.setattr(m,'region_preview',preview)
    with pytest.raises(RuntimeError,match='nguồn thay đổi'):
        m.scan_region(source,automatic=False)
