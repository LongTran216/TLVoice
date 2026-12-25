import threading
import wave
from pathlib import Path
import pytest
from vnvoice.pipeline import _valid_wav
from vnvoice.task_runtime import TaskRunner, TaskCancelled
from vnvoice.render_snapshot import render_with_snapshot
from vnvoice.video_tools import Cue
from vnvoice.ocr_tools import ocr_pdf

def test_truncated_wav(tmp_path):
    p = tmp_path/'a.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed'))
        w.writeframes(b'\0'*2000)
    assert _valid_wav(p)
    p.write_bytes(p.read_bytes()[:-20])
    assert not _valid_wav(p)

def test_retry_checkpoint(tmp_path):
    runner=TaskRunner(tmp_path/'tasks.db')
    def fail(ctx,payload,checkpoint):
        ctx.checkpoint({'done':1},1,2)
        raise RuntimeError('test')
    runner.register('demo',fail)
    jid=runner.submit('demo',{})
    with pytest.raises(RuntimeError): runner.run(jid)
    runner.register('demo',lambda ctx,payload,checkpoint: checkpoint)
    assert runner.run(jid)=={'done':1}
    assert runner.store.get(jid)['progress']==1
    assert runner.store.get(jid)['attempts']==1

def test_no_premature_completion(tmp_path):
    r=TaskRunner(tmp_path/'tasks.db'); j=r.store.create('x',{})
    r.store.transition(j,'validating');r.store.transition(j,'running')
    with pytest.raises(ValueError): r.store.checkpoint(j,{},1)

def test_snapshot_cleanup(tmp_path):
    paths=[]
    def render(v,o,**kw):
        p=Path(kw['subtitle_ass']);paths.append(p)
        assert 'caption' in p.read_text(encoding='utf-8-sig')
        raise RuntimeError('test')
    for _ in range(2):
        with pytest.raises(RuntimeError): render_with_snapshot(render,'video','out',cues=[Cue(0,1000,'caption')])
    assert paths[0]!=paths[1] and not any(p.exists() for p in paths)

def test_ocr_precancel():
    e=threading.Event();e.set()
    with pytest.raises(TaskCancelled): ocr_pdf('missing.pdf',cancel=e)

def test_translation_source_ui():
    source=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding="utf-8")
    assert 'source = self._translation_language_code(self.video_translation_source)' in source
    # OPUS-MT removal also removed its forced zh route. Verify the independent source selector instead.
    assert "('Tiếng Trung', 'zh')" in source
    assert "self.video_translation_source.addItem(name, code)" in source
    assert "self.video_translation_source.setEnabled(True)" in source

def test_single_tts_preserves_existing(monkeypatch,tmp_path):
    from vnvoice import service
    target=tmp_path/'out.wav';target.write_bytes(b'old')
    def broken(text, output, **kwargs):
        Path(output).write_bytes(b'partial')
        raise RuntimeError('engine failure')
    monkeypatch.setattr(service.engine,'synthesize',broken)
    with pytest.raises(RuntimeError): service.synthesize('hello',str(target))
    assert target.read_bytes()==b'old'
    assert not list(tmp_path.glob('.vnvoice-audio-*'))
