"""Optional local Sherpa ASR with bounded Silero speech windows.
Timestamps are VAD region boundaries, not forced alignment.
"""
from pathlib import Path
from .model_manager import app_root, inspect_model
from .resource_runtime import cpu_budget
from .video_tools import Cue

MODELS = ('paraformer-zh', 'sensevoice')
# The lightweight Vietnamese model is an optional verifier, not a primary
# ASR choice; existing primary workflows and presets remain unchanged.
VERIFIERS = (*MODELS, 'zipformer-vi')
LANGUAGES = {'paraformer-zh': ('auto','zh','en'), 'sensevoice': ('auto','zh','en','ja','ko','yue'), 'zipformer-vi': ('vi',)}
def model_files(name):
    return ('encoder.int8.onnx','decoder.onnx','joiner.int8.onnx','tokens.txt') if name=='zipformer-vi' else ('model.int8.onnx','tokens.txt')


def inspect_asr(name, root=None):
    if name not in VERIFIERS: return inspect_model(name, root)
    path = (Path(root) if root else app_root()) / 'models' / 'asr' / name
    missing = [n for n in model_files(name) if not (path/n).is_file() or not (path/n).stat().st_size]
    return dict(name=name,path=str(path),ready=not missing,missing=missing)

def resolve_gap_verifier(name, language, *, inspect=None):
    """Optional verifier: return effective name, model info, and explicit warning."""
    if name == 'none': return 'none', None, ''
    if name not in VERIFIERS: raise ValueError('Engine kiểm chứng không hợp lệ')
    if language not in LANGUAGES[name]:
        return 'none', None, f'{name} không hỗ trợ {language}; dùng hai cấu hình Whisper.'
    info = (inspect or inspect_asr)(name)
    if not info['ready']:
        return 'none', None, f'Thiếu model {name}: {info["path"]}; dùng hai cấu hình Whisper.'
    return name, info, ''

def create_recognizer(name, language, path):
    if name not in VERIFIERS or language not in LANGUAGES[name]:
        raise ValueError("Engine hoặc ngôn ngữ ASR không được hỗ trợ")
    from .resource_runtime import protect_model_load
    protect_model_load()
    import sherpa_onnx as s
    model = str(Path(path)/'model.int8.onnx')
    kwargs = dict(tokens=str(Path(path)/'tokens.txt'), num_threads=cpu_budget(4), provider='cpu')
    if name == 'zipformer-vi':
        root=Path(path)
        return s.OfflineRecognizer.from_transducer(encoder=str(root/'encoder.int8.onnx'),decoder=str(root/'decoder.onnx'),joiner=str(root/'joiner.int8.onnx'),**kwargs)
    if name == 'paraformer-zh': return s.OfflineRecognizer.from_paraformer(paraformer=model, **kwargs)
    return s.OfflineRecognizer.from_sense_voice(model=model, **kwargs, language=language, use_itn=True)

def decode_wav(wav, recognizer, gate, *, cancel=None, progress=None, checkpoint=None):
    import soundfile as sf
    import numpy as np
    cues=[]
    with sf.SoundFile(str(wav)) as f:
        if f.samplerate != 16000 or f.channels != 1: raise ValueError('Cần WAV mono 16 kHz')
        offset=0
        from .asr_checkpoint import load_stage, save_stage
        from types import SimpleNamespace
        duration=len(f)/16000
        for block in f.blocks(blocksize=16000*30,dtype='float32'):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy ASR')
            stage=f'sherpa-{offset}'
            cached=load_stage(checkpoint,stage,duration)
            if cached is not None and all(offset/16000 <= s.start < s.end <= (offset+len(block))/16000+.0005 for s in cached[0]):
                cues.extend(Cue(round(s.start*1000),round(s.end*1000),s.text) for s in cached[0])
                offset+=len(block)
                if progress: progress(round(1000*offset/max(1,len(f))),1000,'Sherpa ASR · checkpoint')
                continue
            block_cues=[]
            from .speech_timing import normalize_spans
            spans=normalize_spans(gate(block),len(block))
            for i,(a,b) in enumerate(spans):
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy ASR')
                def decode(start,end):
                    stream=recognizer.create_stream()
                    stream.accept_waveform(16000,np.ascontiguousarray(block[start:end]))
                    recognizer.decode_stream(stream)
                    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy ASR')
                    return stream.result.text.strip()
                text=decode(a,b)
                # Retry empty VAD regions with bounded context, never enter a neighboring speech region.
                if not text:
                    left=max(spans[i-1][1] if i else 0,a-3200)
                    right=min(spans[i+1][0] if i+1<len(spans) else len(block),b+3200)
                    if left<a or right>b:
                        text=decode(left,right)
                if text and round((offset+b)/16)>round((offset+a)/16):
                    from .local_asr_segmentation import split_long_span, accept_children
                    pieces=split_long_span(block,a,b,sentence_boundaries=any(mark in text.rstrip("。！？.!? ") for mark in "。！？!?"))
                    if len(pieces)>1:
                        texts=[decode(left,right) for left,right in pieces]
                        if accept_children(text,texts):
                            block_cues.extend(Cue(round((offset+left)/16),round((offset+right)/16),part) for (left,right),part in zip(pieces,texts))
                            continue
                    block_cues.append(Cue(round((offset+a)/16),round((offset+b)/16),text))
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy ASR')
            save_stage(checkpoint,stage,[SimpleNamespace(start=c.start_ms/1000,end=c.end_ms/1000,text=c.text) for c in block_cues],'local',duration)
            cues.extend(block_cues)
            offset+=len(block)
            if progress: progress(round(1000*offset/max(1,len(f))),1000,'Sherpa ASR · mốc vùng VAD')
    return cues

def transcribe_local(source, name, language, *, progress=None, cancel=None, checkpoint_dir=None):
    if language not in LANGUAGES[name]: raise ValueError('Model không hỗ trợ ngôn ngữ đã chọn')
    info=inspect_asr(name)
    if not info['ready']: raise RuntimeError('Thiếu model ASR: '+info['path']+' | '+', '.join(info['missing']))
    from tempfile import TemporaryDirectory
    from .voice_classifier import SpeechGate
    with TemporaryDirectory(prefix='vnvoice_sherpa_asr_') as tmp:
        wav=Path(tmp)/'speech.wav'
        from .decoded_audio_cache import prepare_audio
        audio_report=prepare_audio(source,wav,cancel=cancel,checkpoint_dir=checkpoint_dir)
        if progress and (audio_report or {}).get("cache_hit"): progress(0,1000,"Đã dùng cache PCM")
        from .asr_checkpoint import checkpoint_path, prune_cache
        from importlib.metadata import version, PackageNotFoundError
        try: vad_version=version('faster-whisper')
        except PackageNotFoundError: vad_version='unknown'
        folder=checkpoint_path(checkpoint_dir,wav,info['path'],[name,language,'vad30-v4-sentence-acoustic-subdivision',vad_version],cancel,engine='sherpa-onnx') if checkpoint_dir is not None else None
        if folder is not None: prune_cache(checkpoint_dir, folder)
        # A fully cached run needs neither recognizer nor VAD initialization.
        class LazyRecognizer:
            instance = None
            def get(self):
                if self.instance is None: self.instance = create_recognizer(name,language,info['path'])
                return self.instance
            def create_stream(self): return self.get().create_stream()
            def decode_stream(self, stream): return self.get().decode_stream(stream)
        gate = None
        def lazy_gate(block):
            nonlocal gate
            if gate is None: gate = SpeechGate()
            return gate(block)
        return decode_wav(wav,LazyRecognizer(),lazy_gate,cancel=cancel,progress=progress,checkpoint=folder)
