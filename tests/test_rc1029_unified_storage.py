"""Fault injection against public and legacy storage entry points."""
import json
import os
import time
from pathlib import Path
import pytest
from vnvoice import (pipeline, book_jobs, studio_sessions, preferences, speaker_casting,
                     typography_preset, typography_library, resource_forecast,
                     tts_calibration, quality_center, visual_review_cache, smart_translation)
from test_rc280_typography_presets import P, S

NAMES = ['pipeline','book','studio','preferences','casting','preset','library','history','calibration','quality','visual']
PLAN = {'profile':'balanced','cpu_threads':2,'memory_tier':'normal','memory_at_start':{'available':1000}}
TELEMETRY = {'sampled_min_available_ram_bytes':500,'sample_count':3}
PAYLOAD = {'text':'Tiếng Việt','count':2}


def entry(name, root, monkeypatch):
    p = root/'data.json'
    if name == 'pipeline': return lambda: pipeline._write_json(p,PAYLOAD), p
    if name == 'book': return lambda: book_jobs._write_manifest(p,PAYLOAD), p
    if name == 'studio': return lambda: studio_sessions._write_json(p,PAYLOAD), p
    if name == 'preferences': return lambda: preferences.save_preferences({'theme':'dark'},p), p
    if name == 'casting':
        v=root/'video.mp4'; p=speaker_casting.project_file(v,root); p.parent.mkdir()
        return lambda: speaker_casting.save_casting(v,root,[],{},locks={}),p
    if name == 'preset': return lambda: typography_preset.save_preset(p,{'schema':1,'style':S,'layout':P}),p
    if name == 'library':
        lib=typography_library.TypographyLibrary(root); ident='a'*32
        return lambda: lib._write(ident,'Mẫu',{'schema':1,'style':S,'layout':P}),root/(ident+'.json')
    if name == 'history':
        h=resource_forecast.ResourceHistory(p)
        return lambda: h.record('Nhận dạng',PLAN,TELEMETRY,3),p
    if name == 'calibration':
        monkeypatch.setattr(tts_calibration,'identity',lambda:{'cpu':'test'})
        monkeypatch.setattr(tts_calibration,'settings_path',lambda:p)
        return lambda: tts_calibration.save_threads(2,{'cpu':'test'}),p
    if name == 'quality': return lambda: quality_center.record(root,'test',None),None
    if name == 'visual': return lambda: visual_review_cache.save(p,'key',{'schema':1,'results':[]}),p
    raise AssertionError(name)


@pytest.mark.parametrize('name',NAMES)
def test_retry_each_entry(tmp_path,monkeypatch,name):
    run,p=entry(name,tmp_path,monkeypatch)
    real=os.replace; calls=[]
    def replace(src,dst):
        calls.append((Path(src),Path(dst)))
        if len(calls)<3:
            exc=PermissionError('sharing'); exc.winerror=32; raise exc
        return real(src,dst)
    monkeypatch.setattr(os,'replace',replace)
    monkeypatch.setattr(time,'sleep',lambda _:None)
    result=run()
    assert len(calls)==3 and len(set(calls))==1
    p=p or result
    assert isinstance(json.loads(p.read_text(encoding='utf-8')),dict)
    assert not list(tmp_path.rglob('*.tmp'))
    if name=='visual': assert visual_review_cache.load(p,'key')['schema']==1


@pytest.mark.parametrize('name,suffix',[('pipeline','.tmp'),('book','.tmp'),('studio','.json.tmp'),('casting','.tmp')])
def test_other_writer_temp_preserved(tmp_path,monkeypatch,name,suffix):
    run,p=entry(name,tmp_path,monkeypatch)
    other=p.with_suffix(suffix); other.write_bytes(b'other writer')
    run()
    assert other.read_bytes()==b'other writer'
    assert p.exists()


def test_history_failure_does_not_update_ram(tmp_path,monkeypatch):
    h=resource_forecast.ResourceHistory(tmp_path/'history.json')
    h.record('Nhận dạng',PLAN,TELEMETRY,3)
    before=json.dumps(h.data); disk=h.path.read_bytes()
    def fail(*a): raise OSError('disk error')
    with monkeypatch.context() as m:
        m.setattr(os,'replace',fail)
        with pytest.raises(OSError): h.record('Nhận dạng',PLAN,TELEMETRY,4)
    assert json.dumps(h.data)==before and h.path.read_bytes()==disk
    assert h.record('Nhận dạng',PLAN,TELEMETRY,5)
    assert [r['seconds'] for r in h.data[h.key('Nhận dạng',PLAN)]]==[3,5]
    assert resource_forecast.ResourceHistory(h.path).data==h.data
    assert b'\\u' in h.path.read_bytes()


@pytest.mark.parametrize('name', ['pipeline','book','studio','preferences','casting','preset','library','history','calibration','visual'])
def test_failed_publish_preserves_old(tmp_path,monkeypatch,name):
    run,p=entry(name,tmp_path,monkeypatch)
    p.write_bytes(b'old')
    def fail(*a): raise OSError('disk error')
    monkeypatch.setattr(os,'replace',fail)
    if name=='visual': assert run() is False
    else:
        with pytest.raises(OSError): run()
    assert p.read_bytes()==b'old'
    assert not list(tmp_path.rglob('*.tmp'))


def test_web_export_atomic(tmp_path,monkeypatch):
    from vnvoice.video_tools import Cue
    bundle=smart_translation.export_bundle([Cue(0,1000,'你好')],'zh','vi','film','')
    target=tmp_path/'web.json'
    assert smart_translation.write_export_bundle(target,bundle)==target
    assert target.read_bytes()==json.dumps(bundle,ensure_ascii=False,indent=2).encode()
    before=target.read_bytes()
    def fail(*a): raise OSError('disk error')
    monkeypatch.setattr(os,'replace',fail)
    with pytest.raises(OSError): smart_translation.write_export_bundle(target,{'new':True})
    assert target.read_bytes()==before and not list(tmp_path.rglob('*.tmp'))
