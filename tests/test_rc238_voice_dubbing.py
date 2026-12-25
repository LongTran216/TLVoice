"""Exact unity-speed PCM, bounded translation requests and ephemeral reuse."""
import threading
import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue


def test_unity_pcm_preserves_all_samples_without_ffmpeg(tmp_path, monkeypatch):
    src=tmp_path/'src.wav'; out=tmp_path/'out.wav'
    data=np.arange(-1200,1201,dtype='int16')
    sf.write(src,data,24000,subtype='PCM_16')
    monkeypatch.setattr(d,'require_executable',lambda *a: pytest.fail('unnecessary FFmpeg'))
    d.run_audio_filter(src,out,1.,24000)
    assert src.read_bytes()==out.read_bytes()
    assert np.array_equal(sf.read(out,dtype='int16')[0],data)


def test_filter_cancel_preserves_existing_output(tmp_path):
    src=tmp_path/'src.wav'; out=tmp_path/'out.wav'
    sf.write(src,np.full(4800,.2),24000); out.write_bytes(b'old')
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): d.run_audio_filter(src,out,1,24000,stop)
    assert out.read_bytes()==b'old'
    assert not list(tmp_path.glob('*.partial.wav'))


def test_unity_stereo_conversion_keeps_duration(tmp_path):
    import shutil
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    src=tmp_path/'src.wav'; out=tmp_path/'out.wav'
    sf.write(src,np.full((4800,2),.2),24000)
    d.run_audio_filter(src,out,1.,24000)
    assert sf.info(out).frames==4800 and sf.info(out).channels==1


def test_ephemeral_exact_reuse(tmp_path,monkeypatch):
    import vnvoice.service as service
    calls=[]
    def synth(text,out,voice=''):
        calls.append((text,voice)); sf.write(out,np.full(2400,.2),24000)
    monkeypatch.setattr(service,'synthesize',synth)
    report={}; out=tmp_path/'out.wav'
    d.render_subtitle_dubbing([Cue(0,500,'same'),Cue(1000,1500,'same'),Cue(2000,2500,'different')],str(out),target_duration_ms=3000,timing_out=report)
    assert calls==[('same',''),('different','')]
    assert report['base_task_reuses']==1 and report['synthesized_cues']==2
    data=sf.read(out,dtype='int16')[0]
    assert np.array_equal(data[:2400],data[24000:26400])


def test_filter_failure_preserves_existing_output(tmp_path,monkeypatch):
    src=tmp_path/'src.wav'; out=tmp_path/'out.wav'
    sf.write(src,np.full(4800,.2),24000); out.write_bytes(b'old')
    monkeypatch.setattr(d,'require_executable',lambda *a: (_ for _ in ()).throw(RuntimeError('missing')))
    with pytest.raises(RuntimeError,match='missing'): d.run_audio_filter(src,out,1.2,24000)
    assert out.read_bytes()==b'old' and not list(tmp_path.glob('*.partial.wav'))


def test_translation_partial_responses_order(tmp_path,monkeypatch):
    import json
    from vnvoice.smart_translation import translate
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path))
    calls=[]
    def generate(payload,key,model):
        rows=json.loads(payload['contents'][0]['parts'][0]['text'])['lines']
        calls.append([r['id'] for r in rows])
        return json.dumps([{'id':rows[0]['id'],'text':'dịch '+str(rows[0]['id'])}])
    cues=[Cue(i*1000,i*1000+500,str(i)) for i in range(12)]
    result=translate(cues,'zh','vi','key','gemini-2.5-flash','dubbing','',12,None,None,generate,{'film':'film','dubbing':'dub'})
    assert [c.text for c in result]==['dịch '+str(i) for i in range(12)]
    assert [x[0] for x in calls]==list(range(12))
