import ast
import re
import unicodedata
from pathlib import Path
import pytest
from vnvoice.narration_intelligence import narration_chunks, ADAPTIVE_POLICY
from vnvoice.pipeline import narration_key

@pytest.mark.parametrize('text', ['Đi! Nói! Chờ! Nghe! '*600, 'Chào bạn. Hôm nay chúng ta đi học. '*300, '你好世界。再见！'*300, 'a\u0301'*1200, 'a'*250+' '+'b'*400+' '+'c'*200, '12.5 kg, mã A12.  https://example.com/ab. '*90])
def test_content_and_cap(text):
    chunks=narration_chunks(text,500,adaptive=True)
    assert all(0<len(c)<=500 for c in chunks)
    assert re.sub(r'\s+','',''.join(chunks))==re.sub(r'\s+','',unicodedata.normalize('NFC',text))
    assert chunks==narration_chunks(text,500,adaptive=True)


def test_word_boundary_before_fill_threshold():
    text='a'*250+' '+'b'*400+' '+'c'*200
    assert narration_chunks(text,500,adaptive=True)==text.split()


def test_short_sentences_no_artificial_cap():
    text='Đi! Nói! Chờ! Nghe! '*600
    chunks=narration_chunks(text,500,adaptive=True)
    assert len(chunks)<=24
    assert all(c.endswith('!') for c in chunks)


def test_policy_and_gui_preview_consistency():
    # RC765 retired the standalone TTS page; the audiobook flow retains adaptive chunking.
    assert ADAPTIVE_POLICY=='adaptive-text-v4'
    root=Path(__file__).parents[1]/'src/vnvoice'
    t=ast.parse((root/'main.py').read_text(encoding='utf8'))
    method=next(n for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name=='export_chapters')
    assert any(isinstance(n,ast.keyword) and n.arg=='adaptive' for n in ast.walk(method))
    book=ast.parse((root/'book_jobs.py').read_text(encoding='utf8'))
    assert any(isinstance(n,ast.Call) and getattr(n.func,'id',None)=='narration_chunks' and any(k.arg=='adaptive' for k in n.keywords) for n in ast.walk(book))
    assert not any(isinstance(n,ast.FunctionDef) and n.name=='_tts_tab' for n in ast.walk(t))


def test_checkpoint_distinguishes_adaptive_plan():
    text='Đi! Nói! Chờ! Nghe! '*100
    chunks=narration_chunks(text,500,adaptive=True)
    assert narration_key(text,'','',500,1,chunks,adaptive=True)!=narration_key(text,'','',500,1,chunks,adaptive=False)
