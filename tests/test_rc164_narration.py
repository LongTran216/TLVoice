import json
from pathlib import Path
import re
import unicodedata
import pytest
from vnvoice.narration_intelligence import narration_chunks, prepare_narration, parse_chapter_selection
from vnvoice import book_jobs
from test_rc162_document_production import fake_tts

@pytest.mark.parametrize('text', ['Một câu. Hai câu.\n\nĐoạn mới! '*100, '你好世界。再见！'*300, 'a'*1501, 'a\u0301'*600, 'Số 12.5 và 3,14. '*100])
def test_semantic_preserves_nonspace(text):
    chunks=narration_chunks(text,500,semantic=True)
    assert all(0<len(x)<=500 for x in chunks)
    assert re.sub(r'\s+','',''.join(chunks))==re.sub(r'\s+','',unicodedata.normalize('NFC',text))

def test_paragraph_preferred():
    text='a'*250+'\n\n'+'b'*300
    assert narration_chunks(text,500,semantic=True)==['a'*250,'b'*300]

def test_units_opt_in():
    text='Đi 12 km, nặng 3 kg. Giá 1.5 kg; 12 km/h; mã A12 kg.'
    assert prepare_narration(text)==text
    assert prepare_narration(text,True)=='Đi 12 ki lô mét, nặng 3 ki lô gam. Giá 1.5 kg; 12 km/h; mã A12 kg.'

@pytest.mark.parametrize('value',['0','3-1','1,,2','-1','abc','1-99999999'])
def test_invalid_selection(value):
    with pytest.raises(ValueError):parse_chapter_selection(value)

def test_merged_ranges():
    assert parse_chapter_selection('5,1-3,3-4,8')==((1,5),(8,8))

def test_selected_chapters_resume_and_reuse(tmp_path,fake_tts):
    source=tmp_path/'book.txt';source.write_text('Chương 1\nMột.\nChương 2\nHai.\nChương 3\nBa.',encoding='utf8')
    kwargs=dict(voice='',semantic=True,pronunciation=True)
    root=Path(book_jobs.run_audiobook(source,tmp_path/'out',chapter_selection='2-3',**kwargs))
    assert sorted(p.name for p in root.glob('chapter_*.wav'))==['chapter_0002.wav','chapter_0003.wav']
    assert len(fake_tts)==2
    assert json.loads((root/'audiobook.json').read_text())['chapter_selection']==[[2,3]]
    book_jobs.run_audiobook(source,tmp_path/'out',chapter_selection='3,2',**kwargs)
    assert len(fake_tts)==2
    full=Path(book_jobs.run_audiobook(source,tmp_path/'out',**kwargs))
    assert full!=root and len(fake_tts)==3
    with pytest.raises(ValueError,match='vượt giới hạn'):
        book_jobs.run_audiobook(source,tmp_path/'out',chapter_selection='1-4',**kwargs)
    assert len(fake_tts)==3
