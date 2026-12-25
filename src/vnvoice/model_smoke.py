"""Shared explicit CPU smoke for source and packaged runtime. No quality certification."""
import json
from pathlib import Path


def run_model_smoke(engine, speech, model, tmp, *, portable_root=None):
    from vnvoice.runtime_diagnostics import configure_ffmpeg, require_executable
    import subprocess
    import math
    import soundfile as sf
    import numpy as np
    from vnvoice.db import init_db
    init_db()
    root = Path(tmp)
    if engine == 'tts':
        from vnvoice.engine import VieNeuEngine
        out = root/'tts-smoke.wav'
        VieNeuEngine().synthesize('Xin chào. Đây là bài kiểm tra giọng đọc tiếng Việt.', str(out))
        audio, rate = sf.read(out, dtype='float32')
        if not rate or not audio.size or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 1e-4:
            raise RuntimeError('Invalid or silent TTS output')
        return {'duration':len(audio)/rate,'sample_rate':rate}
    if portable_root is not None:
        ffmpeg = Path(portable_root) / 'tools/ffmpeg/bin/ffmpeg.exe'
        if not ffmpeg.is_file() or not ffmpeg.resolve().is_relative_to(Path(portable_root).resolve()):
            raise RuntimeError('Missing bundled FFmpeg')
        ffmpeg = str(ffmpeg)
    else:
        configure_ffmpeg()
        ffmpeg = require_executable('ffmpeg')
    wav = root/(engine+'-speech.wav')
    subprocess.run([ffmpeg, '-nostdin','-v','error','-y','-i',speech,'-t','30','-ac','1','-ar','16000',str(wav)],check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    info_wav = sf.info(wav)
    if info_wav.samplerate != 16000 or info_wav.frames <= 0:
        raise RuntimeError('Invalid speech fixture')
    seconds = info_wav.frames / info_wav.samplerate
    audio, rate = sf.read(wav, dtype='float32')
    if rate != 16000 or not audio.size or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 1e-4:
        raise RuntimeError('Invalid or silent speech fixture')
    if engine == 'asr':
        from vnvoice.model_manager import inspect_model
        from faster_whisper import WhisperModel
        info = inspect_model(model, portable_root)
        if portable_root is not None and not all((Path(info['path'])/name).resolve().is_relative_to(Path(portable_root).resolve()) for name in ('model.bin','config.json','tokenizer.json')):
            raise RuntimeError('Whisper model escapes bundle')
        if not info['ready']:
            raise RuntimeError('Missing local Whisper model: '+str(info['missing']))
        worker = WhisperModel(info['path'], device='cpu', compute_type='int8', cpu_threads=2, local_files_only=True)
        segments, _ = worker.transcribe(str(wav), beam_size=1)
        rows = []
        for segment in segments:
            if not all(type(v) in (int, float) and math.isfinite(v) for v in (segment.start, segment.end)) or not 0 <= segment.start < segment.end <= seconds + .1:
                raise RuntimeError('Invalid ASR segment timecode')
            if not isinstance(segment.text, str):
                raise RuntimeError('Invalid ASR segment text')
            if segment.text.strip():
                rows.append(segment)
        if not rows:
            raise RuntimeError('No recognized speech')
        return {'segments':len(rows), 'speech_seconds':seconds}
    elif engine == 'sherpa':
        from vnvoice.sherpa_models import require_models
        from vnvoice.sherpa_speaker import run
        out = root/'sherpa-smoke.json'
        run({'model_dir':str(require_models(Path(portable_root)/'models/sherpa_onnx' if portable_root is not None else None)),'wav':str(wav),'output':str(out),'cpu_threads':2})
        rows = json.loads(out.read_text(encoding='utf-8'))['turns']
        if not isinstance(rows, list) or not rows or any(not isinstance(row, (list, tuple)) or len(row) < 3 or not all(type(v) in (int, float) and math.isfinite(v) for v in row[:2]) or not (0 <= row[0] < row[1] <= seconds*1000+100) or not isinstance(row[2],str) or not row[2].strip() for row in rows):
            raise RuntimeError('Invalid or missing speaker turns')
        return {'turns':len(rows), 'speech_seconds':seconds}
    else:
        raise ValueError(engine)

