import pytest
from vnvoice.mixed_review import MixedReview,timing_views
from vnvoice.review_workspace import ReviewRow
from vnvoice.video_tools import Cue
from vnvoice.cue_alignment import TimingProposal


def test_collect_and_apply_three_kinds():
    cues=[Cue(0,1000,'first'),Cue(2000,3000,'second')]
    review=MixedReview('snapshot')
    review.stage('snapshot','addition',[Cue(1100,1500,'extra')],[ReviewRow(1100,1500,'','extra')])
    review.stage('snapshot','content',[(0,'corrected')],[ReviewRow(0,1000,'first','corrected','listen')])
    timing=[TimingProposal(1,2100,3100)]
    review.stage('snapshot','timing',timing,timing_views(cues,timing))
    groups,result=review.plan(cues,[0,1,2],duration_ms=4000)
    assert [x.text for x in result]==['corrected','extra','second']
    assert result[-1].start_ms==2100 and cues[0].text=='first'
    assert [p.view.kind for p in review.proposals()]==['addition','content','timing']


def test_stale_and_replacement():
    review=MixedReview('old'); rows=[ReviewRow(0,1000,'a','b')]
    with pytest.raises(ValueError): review.stage('new','content',[(0,'b')],rows)
    review.stage('old','content',[(0,'b')],rows)
    review.stage('old','content',[(0,'c')],rows)
    assert len(review.proposals())==1 and review.proposals()[0].value==(0,'c')


def test_conflict_and_selection():
    cues=[Cue(0,1000,'a')]; review=MixedReview(1)
    review.stage(1,'content',[(0,'b')],[ReviewRow(0,1000,'a','b')])
    timing=[TimingProposal(0,100,900)]
    review.stage(1,'timing',timing,timing_views(cues,timing))
    for indices in ([0,1],[],[0,0],[True],[2]):
        with pytest.raises(ValueError): review.plan(cues,indices)
    assert review.plan(cues,[0])[1][0].text=='b'
    with pytest.raises(ValueError): review.plan(cues,[0],locked=[0])

@pytest.mark.parametrize('failure',[None,'save','stale'])
def test_actual_mixed_apply_with_fake_editor(failure):
    from test_rc574_edit_recovery import method
    from types import SimpleNamespace as S
    from unittest.mock import Mock
    from vnvoice.video_tools import srt_time,parse_time
    from dataclasses import replace
    cues=[Cue(0,1000,'first',speaker='A'),Cue(2000,3000,'second',speaker='B')]
    current=list(cues); review=MixedReview('snapshot')
    review.stage('snapshot','content',[(0,'fixed')],[ReviewRow(0,1000,'first','fixed')])
    p=[TimingProposal(1,2100,3100)]; review.stage('snapshot','timing',p,timing_views(cues,p))
    review.stage('snapshot','addition',[Cue(1100,1500,'extra')],[ReviewRow(1100,1500,'','extra')])
    def item(row,col):
        attr=['start_ms','end_ms','text'][col]
        return S(setText=lambda v:current.__setitem__(row,replace(current[row],**{attr:parse_time(v) if col<2 else v})))
    save=Mock(side_effect=OSError('disk') if failure=='save' else None)
    ui=S(_queue_active=False,queue=[],_video_recovery_current=lambda *a:True,
        _video_mixed_key=lambda *a:'stale' if failure=='stale' else 'snapshot',
        _video_locked_speaker_rows=lambda *a:set(),_video_project_duration=lambda:4000,
        video_cues=S(blockSignals=lambda v:False,item=item),
        _editor_snapshot=lambda:list(current),_editor_restore=lambda old:current.__setitem__(slice(None),old),
        _video_append_cue=lambda c,**kw:current.append(c),_video_sort_cues=lambda:current.sort(key=lambda c:(c.start_ms,c.end_ms)),
        _invalidate_caption_index=Mock(),_video_collect_cues=lambda:list(current),_timeline_refresh=Mock(),
        _video_refresh_caption_at=Mock(),video_player=S(position=lambda:0),_video_autosave_session=save,video_status=Mock())
    fn=method('_video_apply_mixed_review',committed_edit=lambda f:f,srt_time=srt_time)
    if failure:
        with pytest.raises((ValueError,OSError)): fn(ui,review,[0,1,2],'source','id','state',cues)
        assert current==cues
    else:
        assert fn(ui,review,[0,1,2],'source','id','state',cues)
        assert current==[replace(cues[0],text='fixed'),Cue(1100,1500,'extra'),replace(cues[1],start_ms=2100,end_ms=3100)]
        save.assert_called_once_with(strict=True)
