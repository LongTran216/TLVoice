import io, wave, json
from pathlib import Path
from vnvoice.text_tools import split_text, split_chapters
from vnvoice.audio_tools import concat_audio, audio_duration
from vnvoice.paths import output_path

def test_chunk_boundaries():
    text=('Đây là một câu tiếng Việt khá dài và có ý nghĩa. ' * 65)
    chunks=split_text(text,800)
    assert len(chunks)>1
    assert all(len(c)<=800 for c in chunks)
    assert ' '.join(chunks)==' '.join(text.split())

def test_chapters():
    chapters=split_chapters('Mở đầu\nChương 1\nNội dung một.\nChương 2\nNội dung hai.')
    assert len(chapters)==3

def test_wav_concat(tmp_path, monkeypatch):
    from vnvoice import audio_tools
    monkeypatch.setattr(audio_tools,'ffmpeg_available',lambda:False)
    for i in range(2):
        with wave.open(str(tmp_path/f'{i}.wav'),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000)
            w.writeframes(b'\0\0'*8000)
    out=tmp_path/'joined.wav'
    concat_audio([str(tmp_path/'0.wav'),str(tmp_path/'1.wav')],str(out))
    assert abs(audio_duration(out)-2.0)<.01

def test_srt_actual_duration(tmp_path):
    from vnvoice.pipeline import make_audio_srt
    with wave.open(str(tmp_path/'a.wav'),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b'\0\0'*8000)
    result=make_audio_srt(['Xin chào'],[str(tmp_path/'a.wav')],str(tmp_path/'out'))
    assert result.endswith('.srt')
    assert '00:00:01,000' in Path(result).read_text(encoding='utf-8-sig')

def test_resume_skips_completed_chunks(tmp_path, monkeypatch):
    import vnvoice.pipeline as pipeline
    import vnvoice.service as service
    import vnvoice.audio_tools as audio_tools
    monkeypatch.setattr(pipeline,'PROJECT_DIR',tmp_path/'projects')
    monkeypatch.setattr(audio_tools,'ffmpeg_available',lambda:False)
    monkeypatch.setattr('vnvoice.db.add_job',lambda *a,**kw:None)
    calls=[]
    class FakeEngine:
        def synthesize(self,text,path,voice=None,reference_audio=None):
            calls.append(text)
            with wave.open(path,'wb') as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000)
                w.writeframes(b'\0\0'*800)
    monkeypatch.setattr(service,'engine',FakeEngine())
    text='Câu văn dùng để kiểm thử khôi phục. '*70
    out=tmp_path/'result.wav'
    assert pipeline.synthesize_long(text,str(out),chunk_size=600)==str(out)
    first=len(calls)
    assert first>1
    assert pipeline.synthesize_long(text,str(out),chunk_size=600)==str(out)
    assert len(calls)==first
