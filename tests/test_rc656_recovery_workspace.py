from types import SimpleNamespace as S
from vnvoice.recovery_workspace import recovery_rows,priority_indices,boundary_review_indices
from vnvoice.dialogue_recovery import gap_review_summary
from vnvoice.video_tools import Cue
from vnvoice.deep_gap_recovery import projection_candidates,project_row
from test_rc356_deep_recall import Model,row,wav
import wave


def test_rows_preserve_existing_padded_windows():
    cues=[Cue(1000,2000,'old'),Cue(5000,6000,'old')]
    gaps=[(2000,2200),(3000,4000),(6000,8000)]
    rows=recovery_rows(cues,gaps,9000)
    assert [r[:2] for r in rows]==gap_review_summary(cues,gaps,9000)['windows']
    assert rows[0][2]=='edge' and rows[-1][2]=='isolated'


def test_priority_keeps_edge_and_budget():
    rows=[(i*2000,i*2000+1000,'isolated') for i in range(357)]+[(800000,800200,'edge')]
    picks=priority_indices(rows)
    assert len(picks)==12 and 357 in picks
    assert sum(rows[i][1]-rows[i][0] for i in picks)<=45000
    assert priority_indices(rows,0)==set()
    assert priority_indices([(0,25000,'isolated'),(25000,50000,'isolated')])=={0}


def test_boundary_is_advisory():
    old=[Cue(1000,2000,'old')]; proposed=[Cue(2000,2200,'a'),Cue(2500,2700,'b'),Cue(2000,3000,'c')]
    assert boundary_review_indices(old,proposed)=={0}
    assert len(proposed)==3


def test_projection_equivalent_with_word_bounds():
    group=[(i*1000,i*1000+500) for i in range(20)]
    starts,ends=map(list,zip(*group))
    for i in range(20):
        words=[S(start=i+.1,end=i+.2,word='a',probability=.9),S(start=i+.3,end=i+.4,word='b',probability=.9)]
        for r in [row(i+.1,i+.4,'ab',words),row(i+.15,i+.35,'ab',words),row(i+.1,i+.4,'ab')]:
            candidates=projection_candidates(r,0,group,starts,ends)
            assert len(candidates)==1
            assert [project_row(r,0,*g,20) for g in group if project_row(r,0,*g,20)]==[project_row(r,0,*g,20) for g in candidates if project_row(r,0,*g,20)]
    malformed=row(.1,.5,'ab',[S(start=None,end=.2)])
    assert projection_candidates(malformed,0,group,starts,ends)==group


def test_music_skips_ranking_when_budget_fits(tmp_path,monkeypatch):
    from vnvoice import recovery_policy,music_subtitles
    def fail(*args,**kwargs): raise AssertionError('ranking not required')
    monkeypatch.setattr(recovery_policy,'rank_evidence_groups',fail)
    model=Model([[row(.65,.85,'a')]])
    with wave.open(str(wav(tmp_path/'a.wav')),'rb') as f:
        result=music_subtitles.review_music_regions(model,f,[(1000,1500)],'zh',{'beam_size':3,'patience':1},mode='balanced')
    assert len(result)==1 and len(model.calls)==1


def test_worker_callback_rejects_changed_manual_settings(monkeypatch,tmp_path):
    from test_rc574_edit_recovery import method
    from unittest.mock import Mock
    from pathlib import Path
    from vnvoice import dialogue_recovery
    model=Mock(); model.currentData.return_value='small'
    lang=Mock(); lang.text.return_value='vi'
    beam=Mock(); beam.value.return_value=5
    resume=Mock(); resume.isChecked.return_value=True
    verifier=Mock(); verifier.currentData.return_value='none'
    ui=S(video_asr_model=model,video_source_lang=lang,video_asr_beam=beam,video_asr_resume=resume,
         video_asr_gap_verifier=verifier,_recognition_content=lambda:'dialogue',enqueue=Mock(),
         video_status=Mock(),_video_project_duration=lambda:3000,_video_review_missing_regions=Mock())
    method('_video_run_missing_regions',PROJECT_DIR=tmp_path)(ui,[(1000,2000)],str(tmp_path/'clip.mp4'),None,'state',[],packed=True,recovery_mode='balanced')
    callback=ui.enqueue.call_args.kwargs['success']
    assert ui.enqueue.call_args.args[0] is dialogue_recovery.recognize_timeline_regions
    callback([])
    current=ui._video_review_missing_regions.call_args.kwargs['request_current']; assert current()
    beam.value.return_value=3
    assert not current()
    callback([])
    assert ui._video_review_missing_regions.call_count==1
    ui.video_status.setText.assert_called_once()
