import json, shutil, subprocess, sys, types
from dataclasses import replace
from pathlib import Path
import pytest
from vnvoice.autonomous import Production, run_production
from vnvoice import subtitle_ai

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_translation_checkpoint(tmp_path, monkeypatch):
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    calls=[]
    def translate(cues,*args,**kwargs):
        calls.append(args); return [replace(c,text='Xin chào') for c in cues]
    monkeypatch.setattr(subtitle_ai,'gemini_translate_cues',translate)
    monkeypatch.setitem(sys.modules,'keyring',types.SimpleNamespace(get_password=lambda *a:'test-secret'))
    config=Production(str(source),str(tmp_path/'projects'),str(srt),language='en',target='vi',dub=False)
    output=Path(run_production(config)); assert output.is_file()
    assert 'Xin chào' in (output.parent/'captions.ass').read_text(encoding='utf-8-sig')
    assert 'test-secret' not in (output.parent/'production.json').read_text()
    run_production(config); assert len(calls)==1

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='FFmpeg required')
def test_missing_key_stops_before_export(tmp_path, monkeypatch):
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    monkeypatch.setitem(sys.modules,'keyring',types.SimpleNamespace(get_password=lambda *a:None))
    with pytest.raises(ValueError, match='API key'):
        run_production(Production(str(source),str(tmp_path/'projects'),str(srt),language='en',target='vi',dub=False))
    assert not list((tmp_path/'projects').rglob('final.mp4'))
