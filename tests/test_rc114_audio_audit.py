import json
from pathlib import Path
import threading
import pytest
from test_rc113_media_compatibility import video, pytestmark
from vnvoice import media_compatibility as mc
from vnvoice.autonomous import Production, run_production


def test_clean_audio(video):
    before=video.read_bytes()
    assert mc.audit_source_audio(video)['sbr_warning'] is False
    assert video.read_bytes()==before


def test_warning_detection(video, monkeypatch):
    monkeypatch.setattr(mc,'_run',lambda *args: 'Reserved SBR extensions is not implemented')
    assert mc.audit_source_audio(video)['sbr_warning']


def test_cancel(video):
    cancel=threading.Event(); cancel.set()
    with pytest.raises(InterruptedError): mc.audit_source_audio(video,cancel=cancel)


def test_decode_failure(video,monkeypatch):
    def fail(*args): raise RuntimeError('decode failed')
    monkeypatch.setattr(mc,'_run',fail)
    with pytest.raises(RuntimeError,match='decode failed'): mc.audit_source_audio(video)


@pytest.mark.parametrize('warning',[False,True])
def test_auto_batch(video,tmp_path,monkeypatch,warning):
    srt=tmp_path/'input.srt';srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nXin chao\n',encoding='utf-8')
    if warning:
        monkeypatch.setattr(mc,'audit_source_audio',lambda *a,**kw: {'sbr_warning':True,'other_warning':False,'diagnostic':'simulated'})
    config=Production(str(video),str(tmp_path/'jobs'),str(srt),dub=False,auto_check_source_audio=True)
    output=Path(run_production(config)); assert output.is_file()
    report=output.parent/'source.audio.audit.json'; stamp=report.stat().st_mtime_ns
    assert json.loads(report.read_text())['sbr_warning']==warning
    assert (output.parent/'source.compatible.mp4').exists()==warning
    assert run_production(config)==str(output)
    assert report.stat().st_mtime_ns==stamp
    if warning:
        (output.parent/'source.compatible.mp4').write_bytes(b'broken')
        assert run_production(config)==str(output)
        assert mc._probe(output.parent/'source.compatible.mp4')['rate']==48000


def test_log_middle(monkeypatch):
    import sys
    monkeypatch.setattr(mc,'require_executable',lambda _:sys.executable)
    # Python stands in for FFmpeg, emitting a warning outside head/tail samples.
    real=mc.subprocess.Popen
    def popen(args,**kw):
        return real([sys.executable,'-c',"import sys; sys.stderr.write('a'*20000+'Reserved SBR extensions'+'b'*20000)"],**kw)
    monkeypatch.setattr(mc.subprocess,'Popen',popen)
    assert 'reserved sbr' in mc._run([],None).lower()
