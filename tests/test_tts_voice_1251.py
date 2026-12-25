import wave
from pathlib import Path
from vnvoice.pipeline import _valid_wav
from vnvoice.text_tools import split_text

def test_valid_wav(tmp_path):
    good=tmp_path/'good.wav'
    with wave.open(str(good),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b'\x00\x00'*160)
    assert _valid_wav(good)
    assert not _valid_wav(tmp_path/'missing.wav')
    broken=tmp_path/'broken.wav';broken.write_bytes(b'RIFFbroken')
    assert not _valid_wav(broken)

def test_split_preserves_words():
    source=' '.join('Xin chào Việt Nam.' for _ in range(150))
    chunks=split_text(source,800)
    assert len(chunks)>1
    assert all(len(x)<=800 for x in chunks)
    assert ' '.join(chunks)==source

def test_tts_resume_and_output_atomic(tmp_path, monkeypatch):
    import sys, types, json
    from vnvoice import pipeline, service, db
    monkeypatch.setattr(pipeline,'PROJECT_DIR',tmp_path/'projects')
    monkeypatch.setattr(pipeline,'output_path',lambda path,suffix,**kwargs: Path(path))
    monkeypatch.setattr(db,'get_voice',lambda name: None)
    monkeypatch.setattr(db,'add_job',lambda *args: None)
    calls=[]
    def synth(text,path,**kwargs):
        calls.append(text)
        with wave.open(path,'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b'\x00\x00'*320)
    monkeypatch.setattr(service.engine,'synthesize',synth)
    monkeypatch.setattr(pipeline,'concat_audio',lambda inputs,out,**kw: pipeline.shutil_copy(inputs[0],Path(out)))
    text=' '.join('Một câu kiểm tra dài.' for _ in range(80))
    out=tmp_path/'result.wav'
    pipeline.synthesize_long(text,str(out),chunk_size=500)
    assert out.exists()
    count=len(calls)
    pipeline.synthesize_long(text,str(out),chunk_size=500)
    assert len(calls)==count
    assert list((tmp_path/'projects').glob('*/progress.json'))
