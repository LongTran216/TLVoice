import shutil
import threading
import numpy as np
import pytest
from vnvoice.video_ocr import tesseract_reader, ExactFrameCache, _parse_tesseract_pages


def test_batch_preserves_order_and_empty_page():
    if not shutil.which('tesseract'): pytest.skip('Tesseract missing')
    from PIL import Image, ImageDraw, ImageFont
    try: font=ImageFont.truetype('DejaVuSans.ttf',32)
    except OSError: pytest.skip('Test font missing')
    imgs=[]
    for text in ('HELLO WORLD','','SECOND LINE','HELLO WORLD'):
        im=Image.new('L',(420,80),255); ImageDraw.Draw(im).text((10,15),text,font=font,fill=0); imgs.append(np.array(im))
    r=tesseract_reader('eng'); individual=[r(x) for x in imgs]; batch=r.batch(imgs)
    assert [x[0] for x in individual]==[x[0] for x in batch]==['HELLO WORLD','','SECOND LINE','HELLO WORLD']
    c=ExactFrameCache(r); assert c.prefetch(imgs)==3; assert [c(x)[0] for x in imgs]==[x[0] for x in individual]; assert c.calls==3
    cancel=threading.Event();cancel.set()
    with pytest.raises(InterruptedError): r.batch(imgs,cancel=cancel)


def test_missing_batch_page_rejected():
    with pytest.raises(RuntimeError): _parse_tesseract_pages(b'1\t1\t0\t0\t0\t0\t0\t0\t1\t1\t-1\t',2,'eng')


def test_incomplete_group_retries_without_losing_frames(monkeypatch):
    if not shutil.which('tesseract'): pytest.skip('Tesseract missing')
    from PIL import Image, ImageDraw, ImageFont
    import vnvoice.video_ocr as mod
    try: font=ImageFont.truetype('DejaVuSans.ttf',32)
    except OSError: pytest.skip('Test font missing')
    imgs=[]
    for text in ('FIRST LINE','','LAST LINE'):
        im=Image.new('L',(420,80),255)
        ImageDraw.Draw(im).text((10,15),text,font=font,fill=0)
        imgs.append(np.array(im))
    original=mod._parse_tesseract_pages
    counts=[]
    def parse(raw,count,language):
        counts.append(count)
        if count>1: raise mod.BatchPageError('missing page')
        return original(raw,count,language)
    monkeypatch.setattr(mod,'_parse_tesseract_pages',parse)
    assert [x[0] for x in mod.tesseract_reader('eng').batch(imgs)]==['FIRST LINE','','LAST LINE']
    assert counts==[3,1,1,1]


def test_missing_single_page_recovers_using_plain_text(monkeypatch):
    if not shutil.which('tesseract'): pytest.skip('Tesseract missing')
    from PIL import Image, ImageDraw, ImageFont
    import vnvoice.video_ocr as mod
    try: font=ImageFont.truetype('DejaVuSans.ttf',32)
    except OSError: pytest.skip('Test font missing')
    imgs=[]
    for text in ('FIRST LINE','','LAST LINE'):
        im=Image.new('L',(420,80),255)
        ImageDraw.Draw(im).text((10,15),text,font=font,fill=0)
        imgs.append(np.array(im))
    def missing(*args): raise mod.BatchPageError('missing page')
    monkeypatch.setattr(mod,'_parse_tesseract_pages',missing)
    r=mod.tesseract_reader('eng')
    assert r.batch(imgs)==[('FIRST LINE',0.),('',0.),('LAST LINE',0.)]
    assert r(imgs[0])==('FIRST LINE',0.)
    assert r.batch([imgs[2]])==[('LAST LINE',0.)]
    assert r.batch([])==[]
    cancel=threading.Event();cancel.set()
    with pytest.raises(InterruptedError): r.batch(imgs,cancel=cancel)


def test_explicit_tsv_without_config_files(tmp_path):
    import subprocess
    exe=shutil.which('tesseract')
    if not exe: pytest.skip('Tesseract missing')
    raw=subprocess.check_output([exe,'--list-langs'],stderr=subprocess.STDOUT,text=True)
    import re
    m=re.search(r'"([^"\n]+)"',raw)
    if not m: pytest.skip('Cannot locate system tessdata')
    from pathlib import Path
    source=Path(m.group(1))/'eng.traineddata'
    if not source.is_file(): pytest.skip('English model missing')
    shutil.copyfile(source,tmp_path/source.name)
    from PIL import Image, ImageDraw, ImageFont
    try: font=ImageFont.truetype('DejaVuSans.ttf',32)
    except OSError: pytest.skip('Test font missing')
    im=Image.new('L',(420,80),255)
    ImageDraw.Draw(im).text((10,15),'HELLO WORLD',font=font,fill=0)
    r=tesseract_reader('eng',runtime=(exe,tmp_path))
    result=r(np.array(im))
    assert result[0]=='HELLO WORLD' and result[1]>.5
    assert r.batch([np.array(im),np.full((80,420),255,dtype=np.uint8)])==[result,('',0.)]
