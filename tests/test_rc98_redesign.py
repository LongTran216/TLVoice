import json
from pathlib import Path
import pytest
from vnvoice.speech_workspace import build_speech_map, validated_spans, uncovered_ms
from vnvoice.media_integrity import source_signature
from vnvoice.speech_first import RATE
from vnvoice.autonomous import Production
from vnvoice.batch_production import create_batch


def test_speech_map_is_independent_and_source_bound(tmp_path):
    p=tmp_path/'video.mp4'; p.write_bytes(b'video')
    coverage={'schema':1,'sample_rate':RATE,'mode':'speech_first','duration_seconds':4,'speech_spans':[(RATE,3*RATE)]}
    stamp=build_speech_map(coverage,p,source_signature(p))
    assert validated_spans(json.loads(json.dumps(stamp)),p,4000)==((1000,3000),)
    assert uncovered_ms(validated_spans(stamp,p),[(0,1500,2200,'abc','A')])==((1000,1500),(2200,3000))
    assert validated_spans(stamp,p,6000)==()
    p.write_bytes(b'changed video')
    assert validated_spans(stamp,p)==()


def test_speech_map_rejects_recovered_and_invalid(tmp_path):
    p=tmp_path/'v';p.write_bytes(b'x');sig=source_signature(p)
    coverage={'schema':1,'sample_rate':RATE,'mode':'speech_first_speaker','duration_seconds':2,'speech_spans':[(0,RATE)]}
    assert build_speech_map(dict(coverage,recovered_audio=True),p,sig) is None
    assert build_speech_map(dict(coverage,speech_spans=[(-1,RATE)]),p,sig) is None
    assert build_speech_map(dict(coverage,mode='manual'),p,sig) is None


def test_batch_preserves_recognition_configuration(tmp_path):
    p=tmp_path/'job.json'; config=Production('a.mp4',str(tmp_path),recognition_mode='speech_first_speaker',model_size='medium')
    create_batch(p,[config]); data=json.loads(p.read_text())
    assert Production(**data['jobs'][0]['config'])==config
    assert Production('a.mp4','workspace').recognition_mode==''


def test_workspace_wiring():
    source=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    part=source.split('def _video_tab(self):',1)[1].split('def _video_listen_selected',1)[0]
    assert 'production_button.clicked.connect(self._video_start_production)' in part
    assert 'export_button.clicked.connect(self._video_render)' in part
    assert 'panel_bar.insertWidget(0, self.timeline_toggle)' in part
    assert 'self.pro_timeline.canvas.inspect_speech.connect(self._video_inspect_speech)' in part
    assert "context.addAction('Tạo lại giọng', self._video_regenerate_selected_dub)" in part
    assert 'self._video_cue_fields.hide()' in part


def test_regenerate_requires_identity_and_cache(tmp_path):
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    from vnvoice.video_tools import Cue
    with pytest.raises(ValueError, match='ID'):
        render_subtitle_dubbing([Cue(0,1000,'hello')], str(tmp_path/'out.wav'), regenerate_rows=(0,))
