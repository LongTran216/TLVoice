from types import SimpleNamespace as NS
from pathlib import Path
from vnvoice.speaker_report import build_report, snapshot, filter_report_rows, eligible_retry_rows, merge_retry_evidence

def cue(label, i, text='Nội dung'):
    return NS(speaker=label,start_ms=i*1000,end_ms=i*1000+500,text=text)

def test_filter_and_scope():
    cues=[cue('Chưa rõ',0,'Xin chào'),cue('Chưa xác định',1),cue('Nam (ước lượng)',2),cue('',3)]
    report=build_report(cues,[1],snapshot(cues,[0],['weak_model']))
    assert [r['row'] for r in filter_report_rows(report,'unknown','not_measured')]==[2,4]
    assert [r['row'] for r in filter_report_rows(report,'locked')]==[2]
    assert [r['row'] for r in filter_report_rows(report,query='XIN CHÀO')]==[1]
    assert eligible_retry_rows(cues,[0,0,1,2,3,99,-1,True,'0'],[1])==[0,3]

def test_retry_preserves_untouched_evidence():
    before=[cue('Chưa rõ',0),cue('Chưa rõ',1),cue('Chưa rõ',2)]
    after=[cue('Nam (ước lượng)',0),cue('Chưa rõ',1),cue('Chưa rõ',2)]
    old=snapshot(before,[0,1,2],['weak_model','missing_vad','identity_rival'])
    result=merge_retry_evidence(before,after,[0],['direct'],[],old)
    assert result[2]=={0:'direct',1:'missing_vad',2:'identity_rival'}
    assert build_report(after,evidence=result)['unknown_reasons']=={'missing_vad':1,'identity_rival':1}

def test_stale_and_locked_evidence():
    before=[cue('Chưa rõ',0),cue('Chưa rõ',1)]
    old=snapshot(before,[0,1],['weak_model','missing_vad'])
    after=[cue('Chưa rõ',0),cue('Chưa rõ',1,'changed')]
    assert merge_retry_evidence(before,after,[0],['direct'],[0],old)[2]=={}
    assert merge_retry_evidence(before,before,[0],[],[],old)[2]=={1:'missing_vad'}

def test_ui_wiring():
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    report=s.split('    def _video_speaker_report(self):',1)[1].split('    def _video_diarize_failed',1)[0]
    assert 'self._video_diarize_impl(report_rows=rows)' in report
    assert 'self._video_commit_review_roles(' in report and 'player.listen(cue.start_ms, cue.end_ms)' in report
    assert 'checked-visible' in report and 'set(self._video_locked_speaker_rows(now, source)) == locked' in report
    assert 'restore_session.setFixedHeight(max(28, restore_session.fontMetrics().height() + 10))' in s
    assert 'restore_session.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)' in s

def test_guidance_is_actionable_not_prediction():
    from vnvoice.speaker_report import review_guidance
    row={'group':'unknown','locked':False,'reason':'missing_vad'}
    assert 'ranh giới' in review_guidance(row,True)
    assert 'khóa' in review_guidance(dict(row,locked=True),True)
    assert 'chế độ' in review_guidance(dict(row,reason=None),False)
    assert 'chồng thoại' in review_guidance(dict(row,reason='competing_speakers'),True)
