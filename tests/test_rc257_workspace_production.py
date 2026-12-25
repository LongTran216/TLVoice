from dataclasses import asdict
import pytest
from vnvoice.autonomous import Production
from vnvoice.production_speaker import speaker_options, prune_speaker_defaults
from vnvoice.workspace_core import workspace_split_sizes
from vnvoice.batch_production import config_signature

@pytest.mark.parametrize('saved,expected', [('300,600,280',[300,600,280]), ('0,600,280',[380,650,300]), ('300,600',[380,650,300]), ('bad',[380,650,300]), (None,[380,650,300]), ('99999,1,1',[380,650,300])])
def test_layout_sizes(saved,expected):
    assert workspace_split_sizes(saved,[380,650,300])==expected

@pytest.mark.parametrize('count,split,expected', [(0,True,True),(5,True,False),(0,False,False)])
def test_snapshot(count,split,expected,monkeypatch):
    monkeypatch.setenv('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT','1')
    monkeypatch.setenv('VNVOICE_VOICE_CLASSIFIER_VARIANT','v1')
    p=Production('a','b',speakers=True,speaker_mode='gender',speaker_count=count,speaker_classifier_variant='v2',speaker_split_clusters=split)
    assert speaker_options(p)==({'num_speakers':count,'split_clusters':expected},{'variant':'v2'})
    assert Production(**asdict(p))==p

def test_legacy_and_disabled(monkeypatch):
    monkeypatch.setenv('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT','1')
    monkeypatch.setenv('VNVOICE_VOICE_CLASSIFIER_VARIANT','v2')
    assert speaker_options(Production('a','b',speakers=True,speaker_mode='gender'))==({'num_speakers':0,'split_clusters':True},{'variant':'v2'})
    assert speaker_options(Production('a','b'))==({}, {})
    settings=asdict(Production('a','b')); prune_speaker_defaults(settings)
    assert 'speaker_count' not in settings

def test_signature_separates_settings():
    a=Production('a','b',speakers=True,speaker_classifier_variant='v1',speaker_mode='gender')
    b=Production('a','b',speakers=True,speaker_classifier_variant='v2',speaker_mode='gender')
    assert config_signature(a)!=config_signature(b)

@pytest.mark.parametrize('options',[{'speaker_count':13},{'speaker_count':True},{'speaker_classifier_variant':'bad'},{'speaker_split_clusters':'false'}])
def test_invalid(options):
    with pytest.raises(ValueError): speaker_options(Production('a','b',speakers=True,**options))


def test_production_passes_speaker_options(tmp_path,monkeypatch):
    import shutil, subprocess, json
    from pathlib import Path
    from vnvoice import speaker_diarization, voice_classifier, speaker_modes
    from vnvoice.autonomous import run_production
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg required')
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n',encoding='utf-8')
    seen=[]
    def diarize(*args,**kw):
        seen.append((kw['num_speakers'],kw['split_clusters'])); return []
    def classify(*args,**kw):
        seen.append(kw['variant']); return [('Chưa xác định',0)]
    monkeypatch.setattr(speaker_diarization,'diarize_video',diarize)
    monkeypatch.setattr(voice_classifier,'analyze_cues',classify)
    config=Production(str(source),str(tmp_path/'projects'),str(srt),dub=False,speakers=True,speaker_mode='gender',speaker_classifier_variant='v2',speaker_split_clusters=True)
    output=Path(run_production(config))
    assert output.is_file() and seen==[(0,True),'v2']
    assert json.loads((output.parent/'production.json').read_text())['config']['speaker_classifier_variant']=='v2'
    assert Path(run_production(config))==output and len(seen)==2
