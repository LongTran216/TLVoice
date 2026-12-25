from dataclasses import asdict
from pathlib import Path
import shutil, subprocess
import pytest
from vnvoice.production_mix import validate_mixer
from vnvoice.autonomous import Production, run_production
from vnvoice.batch_production import input_signatures


def test_validation_and_snapshot(tmp_path):
    music=tmp_path/'music.wav'; music.write_bytes(b'first')
    mix=validate_mixer({'music':str(music),'original_volume':0.0,'normalize':False},True)
    source=tmp_path/'source.mp4';source.write_bytes(b'video')
    c=Production(str(source),str(tmp_path),mixer=mix,dub_speed=1.1,dub_alignment='safe')
    assert Production(**asdict(c))==c
    previous=input_signatures(c); music.write_bytes(b'changed file')
    assert input_signatures(c)!=previous
    for invalid in ({'music_gain':3},{'fade_in':float('nan')},{'duck':'yes'},{'unknown':1}):
        with pytest.raises(ValueError): validate_mixer(invalid,True)
    with pytest.raises(ValueError): validate_mixer(mix,False)

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg required')
def test_real_batch_mix(tmp_path,monkeypatch):
    from vnvoice import dubbing_worker
    source=tmp_path/'source.mp4';music=tmp_path/'music.wav';srt=tmp_path/'source.srt'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x120:d=2','-c:v','libx264',str(source)],check=True)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=220:duration=2',str(music)],check=True)
    srt.write_text('1\n00:00:00,100 --> 00:00:01,800\nXin chào\n',encoding='utf-8')
    calls=[]
    def fake_dub(cues,out,**kw):
        calls.append(kw)
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2',out],check=True)
    monkeypatch.setattr(dubbing_worker,'render_subtitle_dubbing',fake_dub)
    config=Production(str(source),str(tmp_path/'jobs'),str(srt),mixer={'music':str(music),'normalize':False},dub_speed=1.1,dub_alignment='safe',release_models=False)
    output=Path(run_production(config));assert output.is_file()
    assert calls[0]['speed']==1.1 and calls[0]['alignment_mode']=='safe'
    assert run_production(config)==str(output) and len(calls)==1
    subprocess.run(['ffmpeg','-v','error','-i',str(output),'-map','0:a:0','-f','null','-'],check=True)
