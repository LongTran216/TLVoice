import json
from vnvoice.video_tools import Cue, inspect_subtitle_export
from vnvoice import subtitle_ai as ai

def test_preflight_detects_overlap_and_duplicate():
    cues = [Cue(0, 2000, 'Hello'), Cue(1000, 2500, 'World'), Cue(0, 2000, 'Hello')]
    warnings = inspect_subtitle_export(cues, source_has_hard_subtitles=True)
    assert any('phụ đề cứng' in x for x in warnings)
    assert any('chồng nhau' in x for x in warnings)
    assert any('trùng nội dung' in x for x in warnings)

def test_preflight_clean():
    assert inspect_subtitle_export([Cue(0, 1000, 'A'), Cue(1000, 2000, 'B')]) == []

def test_gemini_bad_json_falls_back_to_smaller_batches(monkeypatch):
    sizes = []
    def fake(payload, key, model):
        lines = json.loads(payload['contents'][0]['parts'][0]['text'])['lines']
        sizes.append(len(lines))
        if len(lines) > 1:
            return 'not json'
        return json.dumps([{'id':lines[0]['id'], 'text':'dịch ' + lines[0]['text']}])
    monkeypatch.setattr(ai, '_gemini_generate', fake)
    cues = [Cue(i*1000, (i+1)*1000, f'line{i}') for i in range(4)]
    result = ai.gemini_translate_cues(cues, 'en', 'vi', 'key', batch_size=4)
    assert sizes == [4,2,1,1,2,1,1]
    assert [c.text for c in result] == ['dịch line0','dịch line1','dịch line2','dịch line3']
    assert result[3].start_ms == 3000

def test_gemini_invalid_single_cue_fails_safely(monkeypatch):
    monkeypatch.setattr(ai, '_gemini_generate', lambda *args: 'bad json')
    try:
        ai.gemini_translate_cues([Cue(0,1000,'Hello')], 'en','vi','key')
    except RuntimeError as exc:
        assert 'câu 1' in str(exc)
    else:
        raise AssertionError('Expected safe failure')
