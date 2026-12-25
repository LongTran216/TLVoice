import ast
from pathlib import Path
import shutil
import subprocess
import pytest
from vnvoice import video_tools as vt
from vnvoice import media_integrity as mi

@pytest.mark.parametrize('mode', ['replace', 'mix'])
def test_selected_missing_narration_still_rejected(tmp_path, monkeypatch, mode):
    monkeypatch.setattr(vt, 'ffmpeg_available', lambda: True)
    src = tmp_path/'video.mp4'; src.write_bytes(b'video')
    with pytest.raises(FileNotFoundError):
        vt.render_video(src, tmp_path/'out.mp4', narration=tmp_path/'missing.wav', audio_mode=mode)

def test_original_ignores_unused_narration(tmp_path, monkeypatch):
    src = tmp_path/'video.mp4'; src.write_bytes(b'video')
    ass = tmp_path/'sub.ass'; ass.write_text('x'*100)
    out = tmp_path/'out.mp4'
    monkeypatch.setattr(vt, 'ffmpeg_available', lambda: True)
    monkeypatch.setattr(vt, 'require_executable', lambda _: 'ffmpeg')
    monkeypatch.setattr(mi, 'validate_video', lambda *a, **k: None)
    def render(cmd, *args):
        assert cmd.count('-i') == 1
        assert cmd[cmd.index('-c:a')+1] == 'copy'
        Path(cmd[-1]).write_bytes(b'output')
    monkeypatch.setattr(vt, '_run_render', render)
    vt.render_video(src, out, subtitle_ass=ass, narration=tmp_path/'missing.wav', audio_mode='original')
    assert out.read_bytes() == b'output'
    with pytest.raises(ValueError, match='Cần chọn'):
        vt.render_video(src, out, narration=tmp_path/'missing.wav', audio_mode='original')
    assert out.read_bytes() == b'output'

def test_ui_context_before_validation():
    p = Path(__file__).resolve().parents[1]/'src/vnvoice/main.py'
    tree = ast.parse(p.read_text(encoding='utf-8'))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name=='_video_render')
    code = ast.unparse(node)
    assert code.count('self._current_dubbing_fingerprint()') == 1
    assert "if audio_mode != 'original' else None" in code
    assert code.index('narration =') < code.index('Path(narration).is_file()')

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'), reason='requires FFmpeg')
def test_real_original_export_with_missing_unused_voice(tmp_path):
    src = tmp_path/'video.mp4'; out = tmp_path/'output.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=black:s=160x90:r=10','-f','lavfi','-i','sine=frequency=440:sample_rate=44100','-t','1','-c:v','libx264','-threads','1','-c:a','aac',str(src)],check=True)
    ass=vt.write_ass([vt.Cue(0,800,'Hello')],tmp_path/'sub.ass')
    vt.render_video(src,out,subtitle_ass=ass,narration=tmp_path/'missing.wav',audio_mode='original',limit_to_video=True)
    assert mi.probe_video(out)['audio_streams']==1
    def audio_hash(path):
        return subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'])
    assert audio_hash(src)==audio_hash(out)
