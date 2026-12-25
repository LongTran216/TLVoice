import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
import sys
from dataclasses import replace
import pytest
from vnvoice.autonomous import Production, signature
from vnvoice.batch_production import create_batch, run_batch, inspect_batch, production_review

@pytest.mark.parametrize('damage', ['missing','corrupt','wrong_stamp','running','bad_count','inconsistent','bad_scope'])
def test_uncertain_report(tmp_path, damage):
    output = tmp_path/'final.mp4'; output.write_bytes(b'video')
    stamp = signature(output)
    state = {'status':'completed','completed':{'Xuất video':stamp},'workflow_verification':{'status':'verified','scope':'artifact_integrity_not_semantic_accuracy','content_review_required':True,'subtitle_warnings':0,'translation_warnings':1}}
    p = tmp_path/'production.json'
    if damage == 'wrong_stamp': state['completed']['Xuất video'] = []
    if damage == 'running': state['status'] = 'running'
    if damage == 'bad_count': state['workflow_verification']['translation_warnings'] = True
    if damage == 'inconsistent': state['workflow_verification']['translation_warnings'] = 0
    if damage == 'bad_scope': state['workflow_verification']['scope'] = 'other'
    if damage != 'missing': p.write_text('{' if damage=='corrupt' else json.dumps(state),encoding='utf-8')
    assert production_review(output,stamp)['quality']=='unknown'
    if damage=='corrupt': assert p.read_text()=='{'

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg required')
def test_batch_quality_and_recovery(tmp_path,monkeypatch):
    from vnvoice import subtitle_ai
    monkeypatch.setitem(sys.modules,'keyring',SimpleNamespace(get_password=lambda *a:'fake'))
    calls=[]
    def translate(cues,*a,**kw):
        calls.append(1); return [replace(c,text='Có 15 người') for c in cues]
    monkeypatch.setattr(subtitle_ai,'gemini_translate_cues',translate)
    source=tmp_path/'source.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=320x240:d=2','-c:v','libx264',str(source)],check=True)
    srt=tmp_path/'input.srt'; srt.write_text('1\n00:00:00,100 --> 00:00:01,500\n12 people\n',encoding='utf-8')
    batch=tmp_path/'queue.json'; create_batch(batch,[Production(str(source),str(tmp_path/'projects'),str(srt),language='en',target='vi',dub=False)])
    assert run_batch(batch)['completed']==1
    row=inspect_batch(batch)[0]
    assert row['state']=='completed' and row['quality']=='review' and row['warnings']>=1
    assert row['executed']==5
    manifest=Path(row['output']).parent/'production.json'
    manifest.write_text('{')
    assert inspect_batch(batch)[0]['quality']=='unknown'
    assert manifest.read_text()=='{'
    Path(row['output']).unlink()
    assert inspect_batch(batch)[0]['state']=='needs_review'
    assert run_batch(batch)['completed']==1
    row=inspect_batch(batch)[0]
    assert row['quality']=='review' and row['checkpoint_origin']=='backup' and row['reused']==4 and row['executed']==1
    assert len(calls)==1
