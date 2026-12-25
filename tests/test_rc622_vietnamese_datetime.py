import pytest
from vnvoice.narration_intelligence import prepare_narration, narration_chunks, narration_policy
from vnvoice.pipeline import narration_key

@pytest.mark.parametrize('source, expected', [
 ('Ngày 29/02/2024, lúc 08:05.', 'Ngày 29 tháng 2 năm 2024, lúc 8 giờ 5 phút.'),
 ('ngày 1/12/2026 lúc 23:59', 'ngày 1 tháng 12 năm 2026 lúc 23 giờ 59 phút'),
 ('lúc 00:00', 'lúc 0 giờ 0 phút'),
 ('NGÀY\u00a001/01/2026', 'NGÀY 1 tháng 1 năm 2026'),
])
def test_explicit_date_time(source, expected):
    assert prepare_narration(source, True) == expected
    assert prepare_narration(source, False) == source
    assert prepare_narration(expected, True) == expected
    assert narration_chunks(source, 500, pronunciation=True, adaptive=True) == [expected]

@pytest.mark.parametrize('source', [
 'ngày 29/02/2025', 'ngày 31/04/2026', 'ngày 00/12/2026', 'ngày 1/1/26',
 'ngày 2026-12-11', 'ngày 1/2/2026-2/2/2026', 'ngày 1/2/2026 - 2/2/2026',
 'lúc 24:00', 'lúc 12:60', 'lúc 12:30:45', 'lúc 12:30+07:00', 'lúc 12:30 UTC',
 'lúc 12:30 PM', 'lúc 12:30 giờ', 'lúc 12:30 đến 13:30', 'lúc 12:30 - 13:30', '12:30', '01/02/2026', 'ngày 1/2/2026abc',
 'https://example.org/ngày 1/2/2026', 'lúc 12:30.5', 'ngày 1/2/2026/7',
])
def test_ambiguous_preserved(source):
    assert prepare_narration(source, True) == source


def test_policy_only_changes_opt_in():
    assert narration_policy(False) == 'semantic-v3'
    assert narration_policy(True) != narration_policy(False)
    t = 'ngày 1/2/2026'
    a = narration_chunks(t, 500, pronunciation=True)
    assert narration_key(t,'','',500,1,a,pronunciation=True) != narration_key(t,'','',500,1,[t])

from test_rc162_document_production import fake_tts

def test_audiobook_preview_engine_and_resume(tmp_path, fake_tts):
    from vnvoice import audiobook_workspace as ws, book_jobs
    source = tmp_path/'book.txt'
    source.write_text('Hẹn gặp ngày 29/02/2024 lúc 08:05.', encoding='utf-8')
    info = ws.inspect_chapter(source,1,pronunciation=True)
    expected = 'Hẹn gặp ngày 29 tháng 2 năm 2024 lúc 8 giờ 5 phút.'
    assert info['chunks'] == [expected]
    book_jobs.run_audiobook(source,tmp_path/'out',voice='',pronunciation=True)
    assert fake_tts == [expected]
    assert ws.checkpoint_audio(info,1,voice='',chunk_size=800,semantic=False,pronunciation=True,pdf_ocr=False,pdf_language='vie+eng')
    book_jobs.run_audiobook(source,tmp_path/'out',voice='',pronunciation=True)
    assert fake_tts == [expected]
    book_jobs.run_audiobook(source,tmp_path/'out',voice='',pronunciation=False)
    assert fake_tts[-1] == source.read_text(encoding='utf-8')
