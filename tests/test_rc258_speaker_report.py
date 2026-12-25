from types import SimpleNamespace
from vnvoice.speaker_report import snapshot, build_report

def cue(label, start=0, text='hello'):
    return SimpleNamespace(speaker=label,start_ms=start,end_ms=start+500,text=text)

def test_report_counts_and_locks():
    cues=[cue('Nam (ước lượng)'),cue('Nữ (ước lượng)',500),cue('Chưa xác định',1000),cue('Speaker 4',1500),cue('',2000)]
    r=build_report(cues, [2], snapshot(cues,[2],['weak_model']))
    assert r['counts']==dict(male=1,female=1,unknown=2,other=1)
    assert r['unknown_reasons']==dict(weak_model=1,not_measured=1)
    assert r['reviewable']==1 and r['rows'][2]['locked']

def test_stale_evidence_on_edit():
    cues=[cue('Chưa xác định')]; old=snapshot(cues,[0],['weak_model'])
    cues[0].text='changed'
    assert build_report(cues,evidence=old)['unknown_reasons']=={'not_measured':1}

def test_stale_evidence_on_label_change():
    cues=[cue('Chưa xác định')]; old=snapshot(cues,[0],['weak_model'])
    cues[0].speaker='Chưa rõ'
    assert build_report(cues,evidence=old)['rows'][0]['reason'] is None

def test_empty():
    assert build_report([])['total']==0

def test_partial_report():
    cues=[cue('Chưa xác định'),cue('Chưa xác định',500)]
    assert build_report(cues,evidence=snapshot(cues,[1],['missing_vad']))['unknown_reasons']==dict(not_measured=1,missing_vad=1)

def test_ui_wiring_and_restore_order():
    from pathlib import Path
    main=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert 'report_btn.clicked.connect(self._video_speaker_report)' in main
    assert 'self._video_result_source_matches(source, report_signature)' in main
    reflow=main.split('    def _reflow_video_workspace(self):',1)[1].split('    def _video_listen_selected',1)[0]
    assert reflow.index('self._video_inspector_panel.setMaximumWidth') < reflow.index('self._restore_video_split_sizes')
