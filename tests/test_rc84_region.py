from vnvoice.subtitle_region_auto import text_lines, propose_region, scan_region
from pathlib import Path

def test_recurring_region():
    rows=[(i,[(.3,.8,.7,.85,t)]) for i,t in enumerate(['你是谁','我不知道','我们走吧'])]
    r=propose_region(rows)
    assert r['support']==3 and r['fractions'][0]<=.05 and r['fractions'][2]>=.89

def test_static_watermark_rejected():
    assert propose_region([(i,[(.3,.1,.7,.15,'固定水印')]) for i in range(8)]) is None

def test_distinct_times_required():
    assert propose_region([(1,[(.3,.8,.7,.85,t) for t in ['你是谁','我不知道','我们走吧']])]) is None

def test_tsv():
    raw='5\t1\t1\t1\t1\t1\t30\t80\t40\t5\t90\t我不知道\n5\t1\t1\t1\t2\t1\t30\t10\t40\t5\t15\t低分字幕'.encode()
    assert text_lines(raw,100,100)==[(.3,.8,.7,.85,'我不知道')]

def test_manual_does_not_start_ocr(monkeypatch,tmp_path):
    import vnvoice.subtitle_region_auto as m
    monkeypatch.setattr(m,'probe',lambda s:(1920,1080,12))
    monkeypatch.setattr(m,'region_preview',lambda s,t,**kw:b'frame')
    source=tmp_path/'video'; source.write_bytes(b'video')
    r=scan_region(source,automatic=False)
    assert r['frame']==b'frame' and r['support']==0

def test_gui_wiring():
    root=Path(__file__).resolve().parents[1]/'src/vnvoice'
    s=(root/'main.py').read_text()
    assert 'self.enqueue(scan_region,video' in s and 'fractions=select_region(self,video,result)' in s
    assert 'translation.addWidget(self.video_translate_mode)' in s and '_CompactCommandBar(discover, quota_button, usage_button)' in s
    assert 'canvas.regionSelected.connect(update)' in (root/'subtitle_region_dialog.py').read_text()
