import ast
from pathlib import Path
import pytest
from vnvoice.workspace_core import dialogue_browser_left
from vnvoice import speaker_result_cache as cache
from test_rc81_scheduler import fixture_audio

@pytest.mark.parametrize('width,preference,previous,expected', [
    (1145,'left',False,True), (950,'left',False,True), (949,'left',False,False),
    (870,'left',True,True), (869,'left',True,False), (2000,'below',True,False),
    (1200,'auto',False,False), (1320,'auto',False,True), (1240,'auto',True,True),
    (950,'invalid',False,True),
])
def test_dialogue_layout(width,preference,previous,expected):
    assert dialogue_browser_left(width,preference,previous) is expected


def test_explicit_split_cache_option(tmp_path,monkeypatch):
    wav=fixture_audio(tmp_path,monkeypatch)
    monkeypatch.setenv('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT','1')
    assert cache.identity(wav,tmp_path,0)==cache.identity(wav,tmp_path,0,split_clusters=True)
    assert cache.identity(wav,tmp_path,0,split_clusters=False)!=cache.identity(wav,tmp_path,0,split_clusters=True)
    assert cache.identity(wav,tmp_path,5,split_clusters=False)==cache.identity(wav,tmp_path,5,split_clusters=True)
    assert __import__('os').environ['VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT']=='1'


def test_workspace_settings_and_single_table():
    main=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    ast.parse(main)
    assert main.count('self.video_cues = QTableWidget(0, 5)')==1
    assert 'ancestor.viewport().width()' in main
    assert "setValue('rc256_dialogue_position', value)" in main
    assert "setValue('rc256_dialogue_position', 'left')" in main
    assert 'cue_header.setSectionsMovable(False)' in main
    assert 'self.video_split_clusters.setEnabled(value == 0)' in main


def test_worker_snapshot_does_not_change_parent_environment(tmp_path,monkeypatch):
    import json, shutil, os
    from vnvoice import speaker_diarization as d, sherpa_models
    wav=fixture_audio(tmp_path,monkeypatch)
    video=tmp_path/'source.mp4'; video.write_bytes(b'source')
    monkeypatch.setattr(d,'engine_ready',lambda _:True)
    monkeypatch.setattr(sherpa_models,'require_models',lambda:tmp_path)
    monkeypatch.setattr(d,'verify_engine',lambda _:True)
    monkeypatch.setattr(d,'require_executable',lambda _: 'ffmpeg')
    monkeypatch.setenv('VNVOICE_SPEAKER_CACHE',str(tmp_path/'cache'))
    monkeypatch.setenv('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT','1')
    calls=[]
    def guarded(command,**kwargs):
        if command[0]=='ffmpeg': shutil.copyfile(wav,command[-1])
        else:
            calls.append(kwargs['env']['VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT'])
            request=json.loads(Path(command[-1]).read_text()); Path(request['output']).write_text(json.dumps({'turns':[[0,800,'Speaker 1',None]]}))
    monkeypatch.setattr(d,'_run_guarded',guarded)
    for split in (False, True, False):
        d.diarize_video(video,cues=[(0,900)],split_clusters=split)
    d.diarize_video(video,cues=[(0,900)],num_speakers=2,split_clusters=True)
    assert calls==['0','1','0']
    assert os.environ['VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT']=='1'
