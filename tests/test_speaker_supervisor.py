import sys
import unittest
from vnvoice.speaker_diarization import speaker_python, engine_ready, verify_engine

class SpeakerSupervisorTests(unittest.TestCase):
    def test_sherpa_interpreter(self):
        self.assertEqual(speaker_python('sherpa_onnx'), sys.executable)
    def test_retired_engine_rejected(self):
        with self.assertRaises(ValueError): speaker_python('wespeaker')
        self.assertFalse(engine_ready('wespeaker'))
        with self.assertRaises(ValueError): verify_engine('wespeaker')


def test_supervisor_preserves_many_sherpa_auto_groups(tmp_path, monkeypatch):
    import json
    import vnvoice.speaker_diarization as d
    import vnvoice.sherpa_models as models
    video=tmp_path/'video.mp4'; video.write_bytes(b'mock')
    monkeypatch.setattr(d,'engine_ready',lambda backend:True)
    monkeypatch.setattr(d,'verify_engine',lambda backend:True)
    monkeypatch.setattr(models,'require_models',lambda:tmp_path)
    monkeypatch.setattr(d,'require_executable',lambda name:name)
    monkeypatch.setenv('VNVOICE_SPEAKER_CACHE',str(tmp_path/'cache'))
    def guarded(command, **kwargs):
        from pathlib import Path
        if command[0]=='ffmpeg':
            Path(command[-1]).touch()
        else:
            request=json.loads(Path(command[-1]).read_text(encoding="utf-8"))
            Path(request['output']).write_text(json.dumps({'turns':[[i*1000,i*1000+800,f'Speaker {i+1}',None] for i in range(15)]}))
    monkeypatch.setattr(d,'_run_guarded',guarded)
    turns=d._diarize_once(video,backend='sherpa_onnx',cues=[(0,15000)])
    assert len({t.speaker for t in turns})==15
