from pathlib import Path
import pytest
from vnvoice.autonomous import Production, signature
from vnvoice.production_director import dependencies, invalidate, StageDirector


def test_independent_removal_survives_recognition_invalidation():
    graph = dependencies(Production('source','work',remove=True), True)
    completed = dict.fromkeys(graph, 'stamp')
    removed = invalidate(completed,graph,'Nhận dạng và dịch')
    assert 'Xóa phụ đề' in completed
    assert set(removed) == set(graph)-{'Xóa phụ đề'}


def test_removal_only_invalidates_export():
    graph = dependencies(Production('source','work',remove=True), True)
    completed = dict.fromkeys(graph,'stamp')
    assert invalidate(completed,graph,'Xóa phụ đề') == ['Xóa phụ đề','Xuất video']
    assert 'Lồng tiếng' in completed


def test_source_invalidation_reaches_all():
    graph = dependencies(Production('source','work',remove=True,auto_check_source_audio=True), True)
    completed = dict.fromkeys(graph,'stamp')
    invalidate(completed,graph,'Kiểm tra audio nguồn')
    assert not completed


def test_stage_reuse_and_telemetry(tmp_path):
    p=tmp_path/'output';p.write_text('ok')
    state={'completed':{'a':signature(p)}}
    director=StageDirector(state,{'a':()})
    director.run('a',p,lambda _:pytest.fail('unexpected inference'),lambda _:None,check=lambda:None,signature=signature,persist=lambda:None,report=lambda _:None)
    assert state['performance']['reused']==1
    assert state['performance']['stages']['a']['elapsed_seconds']>=0


def test_invalid_output_and_cancel_do_not_commit(tmp_path):
    p=tmp_path/'output';p.write_text('bad')
    state={'completed':{'a':signature(p),'b':'old','c':'old'}}
    director=StageDirector(state,{'a':(),'b':('a',),'c':()})
    def validate(_): raise ValueError('invalid')
    with pytest.raises(ValueError):
        director.run('a',p,lambda p:p.write_text('still bad'),validate,check=lambda:None,signature=signature,persist=lambda:None,report=lambda _:None)
    assert state['completed']=={'c':'old'}


def test_real_resume_preserves_independent_removal(tmp_path,monkeypatch):
    import shutil, subprocess, json
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('FFmpeg required')
    from vnvoice import subtitle_removal, autonomous
    source=tmp_path/'source.mp4'; subs=tmp_path/'source.srt'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=160x120:d=2','-c:v','libx264',str(source)],check=True)
    subs.write_text('1\n00:00:00,100 --> 00:00:01,500\nHello\n')
    calls=[]
    def remove(src,out,**kw):
        calls.append(src); shutil.copyfile(src,out)
    monkeypatch.setattr(subtitle_removal,'remove_auto_balanced',remove)
    config=Production(str(source),str(tmp_path/'jobs'),str(subs),remove=True,dub=False)
    out=Path(autonomous.run_production(config))
    (out.parent/'captions.recognized.json').write_text('broken')
    autonomous.run_production(config)
    assert len(calls)==1
    perf=json.loads((out.parent/'production.json').read_text())['performance']
    assert perf['stages']['Xóa phụ đề']['status']=='reused'
    assert perf['stages']['Xuất video']['status']=='executed'
