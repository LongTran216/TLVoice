from pathlib import Path
from unittest.mock import patch
from threading import Event
import pytest
from vnvoice.composer_visualization import visual_plan,collect_visuals
from vnvoice.task_runtime import TaskCancelled
from vnvoice.long_video_composer import _snapshot

def info(paths,seconds):
    return dict(video_paths=paths,audio_paths=paths,video_details=[{'seconds':s} for s in seconds],audio_details=[{'seconds':s} for s in seconds],identities=_snapshot(set(paths)))

def test_budget(tmp_path):
    p=[tmp_path/str(i) for i in range(10)]
    for x in p:x.touch()
    plan=visual_plan(info(p,[100]*10)); assert sum(m==0 for m,*_ in plan)==8; assert sum(ms for m,_,_,ms in plan if m==1)==600000

def test_reuse_and_payload(tmp_path):
    p=tmp_path/'a';p.touch();i=info([p,p],[1,1])
    with patch('vnvoice.composer_visualization.viewport_thumbnails',return_value=[(500,b'\xff\xd8ok')]) as v,patch('vnvoice.composer_visualization.audio_peaks',return_value=[.2]*256) as a:
        r=collect_visuals(i); assert len(r)==2; assert v.call_count==a.call_count==1

def test_stale(tmp_path):
    p=tmp_path/'a';p.touch();i=info([p],[1]);p.write_text('changed')
    with pytest.raises(RuntimeError): collect_visuals(i)

def test_cancel(tmp_path):
    p=tmp_path/'a';p.touch();i=info([p],[1]);e=Event();e.set()
    with pytest.raises(TaskCancelled):collect_visuals(i,cancel=e)
