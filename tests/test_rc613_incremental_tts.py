import json
import math
import struct
import wave
import pytest
from vnvoice import pipeline, audio_tools, service
from test_rc162_document_production import fake_tts


def test_speed_reuse_without_shared_cache(tmp_path, fake_tts, monkeypatch):
    if not audio_tools.ffmpeg_available(): pytest.skip('FFmpeg required')
    def synth(text,path,**kw):
        fake_tts.append(text)
        with wave.open(str(path),'wb') as w:
            w.setparams((1,2,16000,0,'NONE',''))
            w.writeframes(b''.join(struct.pack('<h',int(4000*math.sin(i*2*math.pi*440/16000))) for i in range(32000)))
    monkeypatch.setattr(service.engine,'synthesize',synth)
    reports=[]
    for speed in (1.0,1.5,0.8):
        out=tmp_path/f'{speed}.wav'
        pipeline.synthesize_long('Xin chào.',str(out),speed=speed,performance_callback=reports.append)
        assert audio_tools.audio_duration(out)==pytest.approx(2/speed,abs=.12)
    assert len(fake_tts)==1
    assert [r['new_chunks'] for r in reports]==[1,0,0]
    assert [r['reused_chunks'] for r in reports]==[0,1,1]
    states=list(pipeline.PROJECT_DIR.glob('*/progress.json'))
    assert len(states)==1 and json.loads(states[0].read_text())['export_speed']==.8


def test_speed_key_preserves_native_checkpoint():
    import hashlib
    text='Xin chào.'
    legacy=hashlib.sha256(json.dumps([text,'','',800,1.0],ensure_ascii=False).encode()).hexdigest()[:20]
    for speed in (.8,1,1.5):
        assert pipeline.narration_key(text,'','',800,speed,[text])==legacy
    assert pipeline.narration_key(text,'voice2','',800,1,[text])!=legacy
    assert pipeline.narration_key('Khác.','','',800,1,['Khác.'])!=legacy


def test_forced_regeneration_and_invalid_speed(tmp_path,fake_tts):
    out=str(tmp_path/'out.wav')
    pipeline.synthesize_long('Xin chào.',out)
    pipeline.synthesize_long('Xin chào.',out,regenerate_chunks=[1])
    assert len(fake_tts)==2
    with pytest.raises(ValueError,match='Tốc độ'):
        pipeline.synthesize_long('Văn bản mới.',out,speed=float('nan'))
    assert len(fake_tts)==2


def test_edit_only_changed_chunk_across_speed(tmp_path,fake_tts,monkeypatch):
    from vnvoice.audiobook_workspace import chunk_digest
    from vnvoice.narration_intelligence import narration_chunks
    if not audio_tools.ffmpeg_available(): pytest.skip('FFmpeg required')
    text='Xin chào. '*150
    chunks=narration_chunks(text,500,semantic=True)
    opts=dict(chunk_size=500,semantic=True)
    pipeline.synthesize_long(text,str(tmp_path/'base.wav'),**opts)
    reports=[]
    pipeline.synthesize_long(text,str(tmp_path/'edit.wav'),speed=1.2,segment_edits=[{'index':2,'original':chunk_digest(chunks[1]),'text':'Bản sửa.'}],performance_callback=reports.append,**opts)
    assert len(fake_tts)==len(chunks)+1
    assert reports[0]['copied_chunks']==len(chunks)-1
