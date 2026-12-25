import json
import shutil
import subprocess
import sys
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
import pytest
from vnvoice.autonomous import Production, run_production

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_translation_audit_resume(tmp_path, monkeypatch):
    from vnvoice import subtitle_ai
    monkeypatch.setitem(sys.modules, 'keyring', SimpleNamespace(get_password=lambda *a: 'fake'))
    calls = []
    def translate(cues, *args, **kwargs):
        calls.append(1)
        return [replace(c, text='Có 15 người') for c in cues]
    monkeypatch.setattr(subtitle_ai, 'gemini_translate_cues', translate)
    source = tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)], check=True)
    srt = tmp_path/'input.srt'
    srt.write_text('1\n00:00:00,100 --> 00:00:01,500\n12 people\n', encoding='utf-8')
    cfg = Production(str(source),str(tmp_path/'projects'),str(srt),language='en',target='vi',dub=False)
    out = Path(run_production(cfg)); root=out.parent
    audit=root/'translation_audit.json'
    def verify():
        v=json.loads((root/'production.json').read_text())['workflow_verification']
        assert v['translation_audited'] and v['translation_warning_rows']==1
        assert v['translation_warnings']>=1 and v['content_review_required']
        assert v['semantic_accuracy_verified'] is False
        assert json.loads(audit.read_text())[0]['row']==0
    verify()
    audit.write_text('[]')
    assert Path(run_production(cfg))==out
    verify()
    audit.unlink()
    run_production(cfg)
    verify()
    assert len(calls)==1
