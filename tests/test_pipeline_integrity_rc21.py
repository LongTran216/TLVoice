import shutil, subprocess, wave
from pathlib import Path
from types import SimpleNamespace
import pytest
from vnvoice import audio_tools, video_tools, media_integrity
from vnvoice.video_tools import Cue

def wav(path, rate, channels, seconds=1, sample=500):
    with wave.open(str(path),'wb') as f:
        f.setparams((channels,2,rate,0,'NONE','not compressed'))
        f.writeframes(sample.to_bytes(2,'little',signed=True)*rate*channels*seconds)

def test_source_signature_same_path_modified(tmp_path):
    p=tmp_path/'input';p.write_bytes(b'old'); signature=media_integrity.source_signature(p)
    assert media_integrity.source_unchanged(p,signature)
    p.write_bytes(b'new source');assert not media_integrity.source_unchanged(p,signature)
    p.unlink();assert not media_integrity.source_unchanged(p,signature)

def test_truncated_wav_keeps_destination(tmp_path):
    p=tmp_path/'x.wav';wav(p,8000,1);p.write_bytes(p.read_bytes()[:-20])
    out=tmp_path/'out.wav';out.write_bytes(b'old')
    with pytest.raises(ValueError,match='cắt cụt'): audio_tools.concat_audio([p],out)
    assert out.read_bytes()==b'old'

def test_pcm_concat_exact_samples(tmp_path):
    a,b,o=(tmp_path/name for name in ('a.wav','b.wav','out.wav'))
    wav(a,16000,1,sample=500);wav(b,16000,1,sample=-500);audio_tools.concat_audio([a,b],o)
    with wave.open(str(o),'rb') as f:
        assert f.getnframes()==32000
        assert f.readframes(16000)==b'\xf4\x01'*16000
        assert f.readframes(16000)==b'\x0c\xfe'*16000

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_mixed_audio_rates_channels(tmp_path):
    a,b,o=(tmp_path/name for name in ('a.wav','b.wav','out.wav'))
    wav(a,16000,1);wav(b,44100,2);audio_tools.concat_audio([a,b],o)
    with wave.open(str(o),'rb') as f:
        assert (f.getframerate(),f.getnchannels(),f.getnframes())==(16000,1,32000)
    audio_tools.concat_audio([a,b],tmp_path/'out.mp3')
    assert audio_tools.audio_duration(tmp_path/'out.mp3')==pytest.approx(2,abs=.15)

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_atomic_real_render_and_stream_check(tmp_path):
    v=tmp_path/'video.mp4'; a=tmp_path/'voice.wav'; out=tmp_path/'out.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=160x90:r=25:d=1','-c:v','mpeg4',str(v)],check=True)
    wav(a,16000,1,seconds=2)
    video_tools.render_video(str(v),str(out),narration=str(a),burn_subtitles=False,limit_to_video=True)
    info=media_integrity.probe_video(out)
    assert (info['width'],info['height'],info['audio_streams'],info['subtitle_streams'])==(160,90,1,0)
    assert abs(info['duration']-1)<.25
    with pytest.raises(ValueError):video_tools.render_video(str(v),str(a),narration=str(a),burn_subtitles=False)
    assert not list(tmp_path.glob('.vnvoice-render-*'))

@pytest.mark.parametrize('changed',[False,True])
def test_failed_render_keeps_output(tmp_path,monkeypatch,changed):
    v,a,o=(tmp_path/name for name in ('v.mp4','a.wav','out.mp4'))
    for p in (v,a,o):p.write_bytes(b'old')
    monkeypatch.setattr(video_tools,'ffmpeg_available',lambda: True)
    monkeypatch.setattr(video_tools,'require_executable',lambda x:x)
    def render(cmd,*args):
        Path(cmd[-1]).write_bytes(b'partial')
        if changed:v.write_bytes(b'changed')
    def verify(*args,**kwargs):
        if not changed:raise RuntimeError('Invalid video')
    monkeypatch.setattr(video_tools,'_run_render',render);monkeypatch.setattr(media_integrity,'validate_video',verify)
    with pytest.raises(RuntimeError):video_tools.render_video(str(v),str(o),narration=str(a),burn_subtitles=False)
    assert o.read_bytes()==b'old' and not list(tmp_path.glob('.vnvoice-render-*'))

def test_asr_duration_guard():
    from vnvoice.subtitle_quality import asr_review
    rows=[Cue(0,1000,'OK'),Cue(1000,1600,'bad'),Cue(1600,float('inf'),'bad')]
    assert {r for r,severity,_ in asr_review(rows,duration_ms=1300) if severity=='error'}=={2,3}

def test_ocr_reject_nonmonotonic_pts():
    from vnvoice.ocr_timing import refine_rows
    original=[dict(start_ms=500,end_ms=1500,text='hello')]
    def window(start,length,rate):
        yield 350,'',.99;yield 450,'hello',.99;yield 400,'hello',.99
    result,stats=refine_rows(original,2,4,window,native_pts=True)
    assert result==original and stats['refined']==0

def test_speaker_classifier_invalid_probabilities():
    import numpy as np
    from vnvoice.voice_classifier import vote_windows
    for pred in ([float('nan'),1],[-1,2],[0,0],[1,1,1]):
        with pytest.raises(RuntimeError):vote_windows([np.zeros(16000)],lambda _:pred)

def test_speaker_sweep_boundary():
    from vnvoice.speaker_quality import assess_cues
    def t(a,b,label):return SimpleNamespace(start_ms=a,end_ms=b,speaker=label)
    cues=[Cue(0,1000,'x')]
    assert not assess_cues(cues,[t(0,500,'A'),t(500,1000,'B')])[0].overlap
    assert assess_cues(cues,[t(0,501,'A'),t(500,1000,'B')])[0].overlap
    assert not assess_cues(cues,[t(0,600,'A'),t(500,1000,'A')])[0].overlap

def test_retry_rejects_wrong_report_order(tmp_path):
    from vnvoice.speech_verification import retry_reviewed_chunks
    p=tmp_path/'voice.wav';p.write_bytes(b'old')
    with pytest.raises(ValueError):retry_reviewed_chunks(['abc'],[p],{'model':'medium','chunks':[{'chunk':2,'cer':.4,'review':True}]},synthesize=lambda *a:pytest.fail('invalid report'),acceptable=lambda p:True)
    assert p.read_bytes()==b'old'

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_asr_delayed_audio_retains_media_origin(tmp_path):
    from vnvoice.asr_runtime import extract_audio
    import numpy as np
    v=tmp_path/'delayed.mkv';a=tmp_path/'tone.wav';out=tmp_path/'decoded.wav'
    wav(a,16000,1,sample=5000)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=160x90:r=25:d=2',
                    '-itsoffset','0.5','-i',str(a),'-map','0:v:0','-map','1:a:0','-c:v','ffv1','-c:a','pcm_s16le',str(v)],check=True)
    extract_audio(v,out)
    with wave.open(str(out),'rb') as f:
        data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')
    first=int(np.flatnonzero(abs(data)>1000)[0]); assert 7950<=first<=8050
    assert 23950<=len(data)<=24050


def test_timestamp_filter_keeps_bandpass(monkeypatch):
    from vnvoice.speech_preprocessing import speech_filter_args
    monkeypatch.setenv('VNVOICE_SPEECH_FILTER','bandpass')
    assert speech_filter_args(preserve_timeline=True)==['-af','aresample=16000:async=1:first_pts=0,highpass=f=70,lowpass=f=6000']

