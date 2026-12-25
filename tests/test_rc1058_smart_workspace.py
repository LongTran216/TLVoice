import ast
import json
import logging
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from vnvoice import production_presets as p, batch_settings as b
from vnvoice.media_integrity import source_signature

ROOT = Path(__file__).resolve().parents[1]/'src/vnvoice'
TREE = ast.parse((ROOT/'main.py').read_text(encoding='utf-8'))


def method(name, **scope):
    node = next(n for c in TREE.body if isinstance(c,ast.ClassDef) and c.name=='MainWindow' for n in c.body if isinstance(n,ast.FunctionDef) and n.name==name)
    scope = dict(__name__='vnvoice.main', __package__='vnvoice', Path=Path, logging=logging, **scope)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'main.py','exec'),scope)
    return scope[name]


def options(**kw):
    return dict(burn=True, dub=True, speakers=True, speaker_mode='gender', voice='A',
                voice_map={'Nam (ước lượng)':'B'}, language='zh', target='vi',
                model_size='medium', removal_method='pro', remove_motion_aware=False,
                **kw)


def test_persist_scope_and_no_source_or_credentials(tmp_path):
    value=options(remove=True,region=(1,2,3,4),source='x.mp4',api_key='secret',workspace='x')
    path=p.save_production_preset('video',value,directory=tmp_path)
    raw=path.read_text()
    assert 'secret' not in raw and 'x.mp4' not in raw and 'workspace' not in raw
    assert p.load_production_preset('video',directory=tmp_path)==p.clean_preset(value)
    assert p.load_production_preset('batch',directory=tmp_path) is None
    p.save_production_preset('batch',dict(burn=True,model_size='small'),directory=tmp_path)
    assert p.load_production_preset('video',directory=tmp_path)['model_size']=='medium'
    assert p.load_production_preset('batch',directory=tmp_path)['model_size']=='small'
    assert p.load_production_preset('video',directory=tmp_path)['region'] is None
    assert p.load_production_preset('video',directory=tmp_path)['remove'] is False
    assert value['region']==(1,2,3,4) and value['remove'] is True


@pytest.mark.parametrize('bad',[{'model_size':'unknown'},{'burn':1},{'speaker_count':True},
    {'speaker_count':13},{'voice_map':{'Other':'A'}},{'voice_map':[]}, {'voice':None},
    {'normalize_source_audio':True,'auto_check_source_audio':True}])
def test_invalid_preset_keeps_last_good(tmp_path,bad):
    path=p.save_production_preset('video',options(),directory=tmp_path)
    old=path.read_bytes()
    with pytest.raises(ValueError): p.save_production_preset('video',options()|bad,directory=tmp_path)
    assert path.read_bytes()==old


@pytest.mark.parametrize('payload',[b'{',b'[]',b'{"schema":true,"scope":"video","options":{"burn":true}}',b'{"schema":2,"scope":"video","options":{"burn":true}}',b'{"schema":1,"scope":"batch","options":{"burn":true}}',b' '*65537])
def test_invalid_file_ignored_without_overwrite(tmp_path,payload):
    path=tmp_path/'production-preset-video.json';path.write_bytes(payload)
    assert p.load_production_preset('video',directory=tmp_path) is None
    assert path.read_bytes()==payload


def test_atomic_write_failure_keeps_previous(tmp_path,monkeypatch):
    import vnvoice.atomic_storage as storage
    path=p.save_production_preset('video',options(),directory=tmp_path);old=path.read_bytes()
    monkeypatch.setattr(storage.os,'replace',Mock(side_effect=OSError('full')))
    with pytest.raises(OSError): p.save_production_preset('video',options()|{'voice':'C'},directory=tmp_path)
    assert path.read_bytes()==old and not list(tmp_path.glob('*.tmp'))


@pytest.mark.parametrize('change',['same','other','replaced','missing','unbound'])
def test_source_bound_region(tmp_path,change):
    src=tmp_path/'a.mp4';src.write_bytes(b'a');stamp=source_signature(src)
    if change=='other': src=tmp_path/'b.mp4';src.write_bytes(b'b')
    if change=='replaced': src.write_bytes(b'replaced')
    if change=='missing': src.unlink()
    if change=='unbound': stamp=None
    original=options(remove=True,region=(1,2,3,4))
    initial,confirm=p.source_bound_options(original,src,stamp)
    assert confirm==(change!='same')
    assert initial['region']==((1,2,3,4) if change=='same' else None)
    assert initial['remove']==(change=='same')
    assert original['remove'] and original['region']==(1,2,3,4)


def test_saved_preset_never_approved_automatically():
    assert p.source_bound_options(None,'x',None)==(None,True)
    assert p.source_bound_options(options(remove=False),'x',None)[1] is False


@pytest.mark.parametrize('missing',['key','voice','cast'])
def test_runtime_validation_rechecks_resources(missing):
    voices=[{'name':n} for n in ('A','B') if n!=({'voice':'A','cast':'B'}.get(missing))]
    with pytest.raises(ValueError): b.validate_runtime_options(options(),voices,lambda: '' if missing=='key' else 'key')


def test_no_api_or_cast_when_not_requested():
    data=options()|dict(target='',use_cast_voices=False)
    key=Mock(side_effect=AssertionError('no key'))
    assert b.validate_runtime_options(data,[{'name':'A'}],key) is data
    key.assert_not_called()


@pytest.mark.parametrize('mode',['gemini','local','hymt'])
def test_translation_visibility(mode):
    names=['video_translation_source','video_target_lang','translation_actions','video_translate_mode','video_translation_preset','video_translation_prompt','_gemini_prompt_toggle','video_gemini_model','video_translation_strategy','gemini_pair','_gemini_strategy_label','_gemini_api_toggle','_gemini_api_panel','gemini_tools','_gemini_web_actions','video_translate_diagnostic']
    o=NS(**{n:Mock() for n in names});o.video_translate_mode.currentData.return_value=mode
    o._gemini_prompt_toggle.isChecked.return_value=True
    method('_video_translation_mode_changed')(o)
    cloud=mode=='gemini'; contextual=mode!='hymt'
    assert [call.args for call in o.gemini_pair.set_field_visible.call_args_list]==[(0,cloud),(1,contextual)]
    o._gemini_web_actions.setVisible.assert_called_once_with(cloud)
    o._gemini_api_toggle.setVisible.assert_called_once_with(cloud)
    o.video_translation_strategy.setVisible.assert_called_once_with(cloud)
    o.gemini_tools.setVisible.assert_called_once_with(contextual)
    o.video_translation_prompt.setVisible.assert_called_once_with(contextual)
    if not contextual: o._gemini_prompt_toggle.setChecked.assert_called_once_with(False)


def test_cancel_does_not_persist(tmp_path,monkeypatch):
    src=tmp_path/'x.mp4';src.write_bytes(b'x')
    o=NS(video_source=Mock(),_accept_video_production_options=Mock())
    o.video_source.text.return_value=str(src)
    monkeypatch.setattr(p,'load_production_preset',Mock(return_value=options()))
    configure=Mock(return_value=None);monkeypatch.setattr(b,'configure_batch',configure)
    method('_video_configure_production',list_voices=lambda:[],QMessageBox=Mock())(o)
    assert configure.call_args.kwargs['initial']==options()
    o._accept_video_production_options.assert_not_called()


def test_queue_guard_before_publish():
    text=(ROOT/'main.py').read_text(encoding='utf-8').split('    def _video_start_production(self):',1)[1].split('    def _create_media_batch',1)[0]
    assert text.index('validate_runtime_options(options') < text.index('write_ass(subtitle, snapshot)')
    assert text.index('if self.video_source.text().strip() != source or not source_unchanged(source, stamp):') < text.index('create_batch(str(path)')
    assert "load_production_preset('video')" in text


@pytest.mark.parametrize('case',['first','cancel','stale_voice','new_source','mutated','same_source'])
def test_start_production_real_queue(tmp_path,monkeypatch,case):
    src=tmp_path/'source.mp4';src.write_bytes(b'video');stamp=source_signature(src)
    queue=tmp_path/'queue.json';message=Mock();dialog=Mock();dialog.getSaveFileName.return_value=(str(queue),'')
    saved=dict(burn=True,dub=False,remove=False,region=None,model_size='medium')
    active=None
    if case in ('same_source','new_source'):
        active=dict(saved,remove=True,region=(1,2,30,40))
    if case=='new_source':
        src=tmp_path/'other.mp4';src.write_bytes(b'other')
    if case=='stale_voice': active=dict(saved,dub=True,voice='deleted')
    o=NS(video_source=Mock(),video_cues=Mock(),_queue_active=False,queue=[],
         _video_auto_options=active,_video_auto_source_signature=stamp,
         _accept_video_production_options=Mock(),_load_gemini_key=lambda:'',
         _video_style=lambda:{},_video_caption_policy=lambda:{},video_output_frame=Mock(),
         _enqueue_media_batch=Mock())
    o.video_source.text.return_value=str(src);o.video_cues.rowCount.return_value=0
    o.video_output_frame.currentData.return_value=None
    monkeypatch.setattr(p,'load_production_preset',Mock(return_value=saved))
    def accept(*args,**kwargs):
        if case=='mutated': src.write_bytes(b'changed during modal')
        return None if case=='cancel' else dict(kwargs['initial'])
    configure=Mock(side_effect=accept);monkeypatch.setattr(b,'configure_batch',configure)
    method('_video_start_production',QMessageBox=message,QFileDialog=dialog,list_voices=lambda:[])(o)
    if case in ('cancel','stale_voice','mutated'):
        assert not queue.exists()
        o._enqueue_media_batch.assert_not_called()
    else:
        data=json.loads(queue.read_text())['jobs'][0]['config']
        assert data['model_size']=='medium'
        assert data['region']==([1,2,30,40] if case=='same_source' else None)
        assert data['remove']==(case=='same_source')
        o._enqueue_media_batch.assert_called_once_with(str(queue))
    assert configure.call_count==int(case not in ('same_source','stale_voice'))
    if case=='first': assert configure.call_args.kwargs['initial']==saved
    if case=='new_source': assert configure.call_args.kwargs['initial']['region'] is None


def test_summary_marks_obsolete_roi(tmp_path):
    src=tmp_path/'a.mp4';src.write_bytes(b'a');stamp=source_signature(src)
    o=NS(video_source=Mock(),video_auto_summary=Mock(),_video_auto_options=options(remove=True,region=(1,2,3,4)),_video_auto_source_signature=stamp,_video_auto_summary_text=lambda _: 'approved')
    o.video_source.text.return_value=str(src)
    method('_video_refresh_production_summary')(o)
    o.video_auto_summary.setText.assert_called_with('approved')
    src.write_bytes(b'replaced')
    method('_video_refresh_production_summary')(o)
    assert 'cần xác nhận' in o.video_auto_summary.setText.call_args.args[0]
