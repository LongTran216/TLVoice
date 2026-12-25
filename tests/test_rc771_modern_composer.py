from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import ast
from vnvoice.composer_overview import duration_text, overview_text, source_detail
from vnvoice.long_video_composer import ComposeOptions, inspect_composition

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'src/vnvoice/long_video_workspace.py'


def test_duration_and_loop_summary():
    info={'cycle_seconds':450,'audio_seconds':19440,'size_audio_mb':233.28,'pcm_temp_mb':2000}
    text=overview_text(info,ComposeOptions(codec='auto'))
    assert '05:24:00' in text and '44 lượt' in text and 'Tự chọn H.264 / H.265' in text
    assert 'cần xuất mẫu' in text and 'PCM tạm' in text
    assert 'cần bật lặp' in overview_text(info,ComposeOptions(loop=False))
    assert duration_text(float('inf'))=='—'


def test_metadata_without_extra_probes(tmp_path,monkeypatch):
    import vnvoice.long_video_composer as m
    v=tmp_path/'v.mp4'; a=tmp_path/'a.wav'; v.write_bytes(b'v'); a.write_bytes(b'a')
    probe=Mock(side_effect=[{'streams':[{'codec_type':'video','duration':'2','width':320,'height':180,'avg_frame_rate':'24/1','codec_name':'h264'}]}, {'streams':[{'codec_type':'audio','duration':'5','sample_rate':'48000','channels':1,'codec_name':'pcm_s16le'}]}])
    monkeypatch.setattr(m,'_probe',probe)
    result=inspect_composition([v],[a]); assert probe.call_count==2
    assert '320×180' in source_detail(result['video_details'][0]); assert '48000 Hz' in source_detail(result['audio_details'][0])


def method(name,**ns):
    tree=ast.parse(SRC.read_text()); cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name],type_ignores=[]),str(SRC),'exec'),ns)
    return ns[name]


def test_revision_coalesces_updates():
    timer=Mock(); obj=SimpleNamespace(_revision=0,_refresh_pending=False,refresh_overview=Mock())
    fn=method('invalidate_overview',QTimer=timer)
    for _ in range(500): fn(obj)
    assert obj._revision==500; timer.singleShot.assert_called_once_with(0,obj.refresh_overview)


def test_old_inspection_cannot_overwrite_current():
    obj=SimpleNamespace(_revision=1,stop_preview=Mock(),inputs=lambda:(('v',),('a',),ComposeOptions()),status=Mock(),owner=Mock(),overview=Mock())
    fn=method('inspect',inspect_composition=Mock()); fn(obj)
    cb=obj.owner.enqueue.call_args.kwargs['success']; obj._revision=2; cb({}); obj.overview.setText.assert_not_called()


def test_three_panels_and_path_role():
    code=SRC.read_text(); assert 'split.addWidget(settings_scroll)' in code and 'split.setSizes(decode_splitter_sizes' in code
    assert 'item.setData(Qt.UserRole,str(path))' in code and 'self.clips.item(i).data(Qt.UserRole)' in code
    assert 'self.audio.item(i).data(Qt.UserRole)' in code


def test_no_preview_worker_on_refresh():
    code=SRC.read_text(); part=code.split('    def refresh_overview(self):',1)[1].split('    def play_selected_source',1)[0]
    assert 'enqueue' not in part and 'start_preview' not in part and '_probe' not in part
