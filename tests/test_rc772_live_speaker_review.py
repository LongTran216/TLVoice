from pathlib import Path
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speaker_report import plan_manual_roles, build_report
from vnvoice.speaker_director_pro import cue_keys
from vnvoice.speech_timing import locked_rows


def rows():
    return [Cue(i*1000, i*1000+800, str(i), speaker='Chưa rõ') for i in range(4)]


def test_batch_lock_and_report():
    cues=rows()
    labels, locks, selected=plan_manual_roles(cues,[3,1,1],'Nam (ước lượng)',True,{})
    assert selected==[1,3]
    assert locked_rows(cue_keys(cues),labels,locks)=={1,3}
    for c,label in zip(cues,labels): c.speaker=label
    assert build_report(cues,[1,3])['counts']=={'unknown':2,'male':2}


def test_lock_protected_and_single_override():
    cues=rows(); cues[1].speaker='Nữ (ước lượng)'; old={cue_keys(cues)[1]:cues[1].speaker}
    with pytest.raises(ValueError): plan_manual_roles(cues,[0,1],'Nam (ước lượng)',True,old)
    labels, locks, _=plan_manual_roles(cues,[1],'Nam (ước lượng)',False,old,allow_locked=True)
    assert labels[1]=='Nam (ước lượng)' and not locks
    assert cues[1].speaker=='Nữ (ước lượng)' and old


@pytest.mark.parametrize('requested,role', [([True,1],'A'),([4],'A'),([],'A'),([0],'Chưa rõ'),([0],'')])
def test_invalid_transaction(requested,role):
    with pytest.raises(ValueError): plan_manual_roles(rows(),requested,role,True,{})


def test_duplicate_cue_cannot_be_locked():
    cues=rows(); cues[1]=cues[0]
    with pytest.raises(ValueError): plan_manual_roles(cues,[0,1],'A',True,{})


def test_ui_contract():
    root=Path(__file__).resolve().parents[1]/'src/vnvoice'
    s=(root/'main.py').read_text(); review=(root/'speaker_review.py').read_text()
    assert 'retry_btn =' not in s
    assert 'self._video_commit_review_roles(' in s
    assert 'self.role.setEditable(False)' in review and 'self.save_current' in review
    assert 'self.accept' not in review
    assert 'QTreeWidgetItem' in review and 'Lưu vai đã chọn' in s
    assert 'start.setEnabled(info[\'ready\'])' in s


def test_live_dialog_two_saves(tmp_path):
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from vnvoice.speaker_review import SpeakerReview
    app=QApplication.instance() or QApplication([])
    cues=rows(); calls=[]; locks=set()
    def commit(row, role, voice, protect):
        cues[row].speaker=role; calls.append(row)
        if protect: locks.add(row)
        return cues, locks, {role:voice}
    dlg=SpeakerReview(None,tmp_path/'source.wav',cues,locks,{},[],['']*4,commit)
    dlg.role.setCurrentText('Nam (ước lượng)'); dlg.save_current()
    assert dlg.rows.topLevelItemCount()==3 and calls==[0]
    dlg.role.setCurrentText('Nữ (ước lượng)'); dlg.save_current()
    assert dlg.rows.topLevelItemCount()==2 and calls==[0,1]
    dlg.filter.setChecked(False)
    assert dlg.rows.topLevelItem(0).text(3)=='Đã khóa'
    assert dlg.rows.topLevelItem(1).text(2)=='Nữ (ước lượng)'
    dlg.close()


@pytest.mark.parametrize('name', ['Nam', 'Nữ', 'Nam (ước lượng)', 'Nữ (ước lượng)', 'Chưa rõ'])
def test_generic_groups_not_identity_anchors(name):
    from vnvoice.speaker_acoustic_workspace import valid_anchor_identity
    assert not valid_anchor_identity(name)
    assert valid_anchor_identity('Nhân vật A')
