from pathlib import Path
import ast
import pytest
from vnvoice.subtitle_dubbing import audit_timeline_conflicts
from vnvoice.video_tools import Cue


def test_source_recovery_is_only_direct_action():
    source = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    block = source.split("restore_session = QPushButton('Phục hồi phiên'",1)[1].split('self.video_narration = QLineEdit()',1)[0]
    assert 'restore_session.clicked.connect(self._video_offer_recovery)' in block
    assert 'source_form.addRow(restore_session)' in block
    assert '_video_audit_source_audio' not in block
    assert '_video_normalize_source_audio' not in block
    ast.parse(source)


def test_audit_reports_original_indices():
    cues=[Cue(500,900,'a'),Cue(0,800,'b')]
    warnings=audit_timeline_conflicts(cues,[(500,600,1),(0,800,1)],1000)
    assert 'Câu 1 vượt thời lượng video' in warnings
    assert 'Câu 2 và 1 có nguy cơ chồng giọng' in warnings


def test_audit_rejects_truncated_plan():
    with pytest.raises(ValueError):
        audit_timeline_conflicts([Cue(0,100,'a')],[],100)
