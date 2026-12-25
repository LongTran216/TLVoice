import sys
import pytest
from vnvoice import speaker_diarization as d

@pytest.mark.parametrize('engine',['pyannote','speechbrain'])
def test_old_probe_and_worker_supervisor_rejected(engine):
    assert not d.engine_ready(engine)
    with pytest.raises(ValueError,match='Sherpa'):
        d.verify_engine(engine)
    with pytest.raises(ValueError,match='Sherpa'):
        d._diarize_once.__wrapped__('unused',backend=engine)

def test_downloader_registry():
    import runpy
    from pathlib import Path
    data=runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/download_models_13_2.py'))
    assert set(data['MODELS'])=={'whisper-small','whisper-medium','whisper-large-v3-turbo'}
