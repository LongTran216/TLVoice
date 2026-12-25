from pathlib import Path
import ast
from dataclasses import asdict, replace
from vnvoice.autonomous import Production
from vnvoice.dubbing_voice_policy import effective_production
from vnvoice.dubbing_worker import active_dubbing_settings
from vnvoice.batch_production import config_signature, input_signatures
ROOT=Path(__file__).resolve().parents[1]


def test_single_cast_owner_and_no_emotion_gui():
    source=(ROOT/'src/vnvoice/main.py').read_text()
    ast.parse(source)
    ai=source.split('    def _video_ai_tab(self):',1)[1]
    assert source.count('self.video_voice_bindings = QTableWidget')==1
    assert 'self.video_voice_bindings = QTableWidget' in ai
    assert 'speaker_layout.addWidget(cast_panel)' in ai
    assert source.count("approve_btn.clicked.connect(self._video_review_roles)") == 1
    assert 'Duyệt vai và gán giọng…' not in source
    assert not any(key in source for key in ('video_dub_prosody','video_emotion_bank','_video_review_emotions','emotion_dialog','speaker_dialog'))
    assert 'self._video_diarize_impl(report_rows=rows)' in ai and 'retry_btn =' not in ai
    assert 'audio_options.addRow(regenerate)' not in source
    assert "('Tạo lại giọng', self._video_regenerate_selected_dub" in source


def test_legacy_production_options_retired_non_destructively(tmp_path):
    source=tmp_path/'source.mp4';source.write_bytes(b'test')
    old=Production(str(source), str(tmp_path/'out'), emotion_bank='missing.json', transfer_dynamics=True)
    clean=effective_production(old)
    assert not clean.emotion_bank and not clean.transfer_dynamics
    assert old.emotion_bank=='missing.json' and old.transfer_dynamics
    assert config_signature(old)==config_signature(clean)
    assert input_signatures(old)==input_signatures(clean)
    assert Production(**asdict(old))==old
    assert effective_production(replace(old,voice_map={'A':'B'})).voice_map=={'A':'B'}


def test_worker_discards_retired_fields():
    original={'voice':'A','voice_map':{'S1':'B'},'alignment_mode':'adaptive','prosody_source':'missing.wav','emotion_bank':'missing.json','emotion_language':'zh','transfer_dynamics':True,'emotion_report':{'rows':[]}}
    assert active_dubbing_settings(original)=={'voice':'A','voice_map':{'S1':'B'},'alignment_mode':'adaptive'}
    assert original['emotion_bank']=='missing.json'
