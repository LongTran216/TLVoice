import json
import wave
from pathlib import Path
import pytest
from vnvoice.studio_sessions import Turn, extract_turns, subtitle_turns, render_session


def write_wav(path):
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000)
        f.writeframes(b'\x00\x10' * 8000)


def test_speaker_assignment():
    turns = extract_turns('Lan: Xin chào\nNam: Tạm biệt', {'Lan':'Nữ', 'Nam':'Nam'})
    assert [(t.speaker,t.voice) for t in turns] == [('Lan','Nữ'),('Nam','Nam')]


def test_missing_speaker_voice():
    with pytest.raises(ValueError, match='Nam'):
        extract_turns('Lan: Xin chào\nNam: Chào', {'Lan':'Nữ'})


def test_plain_subtitle():
    turns = subtitle_turns('Một\n\nHai', '__default__')
    assert len(turns)==2 and turns[0].speaker==''


def test_session_export_resume(tmp_path, monkeypatch):
    import vnvoice.studio_sessions as ss
    from vnvoice.db import init_db
    init_db()
    calls=[]
    def fake_synthesize(text, output, **kwargs):
        calls.append(text)
        write_wav(output)
    monkeypatch.setattr(ss,'synthesize_long',fake_synthesize)
    turns=[Turn('Lan','Chào','__default__'),Turn('Nam','Tạm biệt','__default__')]
    result=render_session(turns,str(tmp_path),name='Test',create_srt=True)
    assert len(calls)==2
    assert Path(result['wav']).exists()
    assert Path(result['srt']).exists()
    assert '00:00:01,000' in Path(result['srt']).read_text(encoding='utf-8-sig')
    assert json.loads((Path(result['folder'])/'session.json').read_text(encoding='utf-8'))['status']=='completed'
    render_session(turns,str(tmp_path),name='Test')
    assert len(calls)==2
