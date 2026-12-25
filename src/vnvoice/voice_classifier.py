"""Local ECAPA-TDNN acoustic voice labels; scores are not calibrated probabilities."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter
import numpy as np

URL = 'https://huggingface.co/Alice-Sabrina-Ivy/voice-gender-classifier-onnx-q8/resolve/27dcf77/onnx/model_quantized.onnx'
SHA256 = '33a7f84f17d5ceee61aae8b23488e06fc1e3295a44eaf7eb5744f3e01e380784'
V2_URL = 'https://huggingface.co/Alice-Sabrina-Ivy/voice-gender-classifier-onnx-q8-v2/resolve/main/onnx/model_quantized.onnx'
V2_SHA256 = 'fdc2dbdcf99b9217977f7472f7d677dd48219c4759ca3f38d0626b600d86c252'
UNKNOWN = 'Chưa xác định'
LABELS = ('Nam (ước lượng)', 'Nữ (ước lượng)')
RATE = 16000


def model_spec(variant=None):
    variant = variant if variant is not None else os.environ.get('VNVOICE_VOICE_CLASSIFIER_VARIANT', 'v1')
    if variant == 'v1':
        return URL, SHA256, 'model_quantized.onnx'
    if variant == 'v2':
        return V2_URL, V2_SHA256, 'model_quantized_v2.onnx'
    raise ValueError('Biến thể model phải là v1 hoặc v2')


def model_path(variant=None):
    root = Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'.config')))/'VNVoice'
    if os.environ.get('VNVOICE_PORTABLE_ROOT'):
        root = Path(os.environ['VNVOICE_PORTABLE_ROOT'])/'models'
    return Path(os.environ.get('VNVOICE_VOICE_CLASSIFIER', str(root/'voice_classifier'/model_spec(variant)[2])))


def valid_model(path, variant=None):
    path = Path(path)
    if not path.is_file():
        return False
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest() == model_spec(variant)[1]


def install_model(variant=None):
    from .sherpa_models import download
    path = model_path(variant)
    url, _, _ = model_spec(variant)
    if valid_model(path, variant): return path
    # Never overwrite a known model of the other variant at an overridden path.
    if path.exists():
        raise RuntimeError('Tệp model đã tồn tại nhưng không đúng SHA-256. Đổi đường dẫn hoặc sao lưu tệp trước.')
    path.parent.mkdir(parents=True, exist_ok=True)
    # Unique temporary file avoids collisions between installer processes.
    with tempfile.TemporaryDirectory(prefix='voice_model_', dir=path.parent) as tmp:
        part = Path(tmp)/'model.onnx'
        download(url, part)
        if not valid_model(part, variant):
            raise RuntimeError('SHA-256 model không khớp; đã xóa bản tải lỗi.')
        # Publish without replacing a concurrently installed model.
        try:
            if os.name == "nt":
                os.rename(part, path)  # Windows rename fails if destination exists.
            else:
                os.link(part, path)
        except FileExistsError:
            if not valid_model(path, variant):
                raise RuntimeError('Model đích đã thay đổi khi tải; giữ nguyên tệp đích.')
    return path


class Classifier:
    def __init__(self, variant=None, path=None):
        path = model_path(variant) if path is None else Path(path)
        from .media_integrity import source_signature, source_unchanged
        signature = source_signature(path) if path.is_file() else None
        if not valid_model(path, variant):
            raise RuntimeError('Thiếu hoặc sai model Nam/Nữ. Chạy INSTALL_VOICE_CLASSIFIER.bat trước.')
        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise RuntimeError('Thiếu onnxruntime. Chạy INSTALL_VOICE_CLASSIFIER.bat trước.') from exc
        if not source_unchanged(path, signature):
            raise RuntimeError("Model Nam/Nữ đã thay đổi khi xác minh")
        self._path = path
        self._signature = signature
        self._ort = ort
        self.session = None
        self.input = None

    def assert_unchanged(self):
        from .media_integrity import source_unchanged
        if not source_unchanged(self._path, self._signature):
            raise RuntimeError("Model Nam/Nữ đã thay đổi")

    def _load(self):
        self.assert_unchanged()
        if self.session is not None:
            return
        ort = self._ort
        opts = ort.SessionOptions()
        from .resource_runtime import cpu_budget
        opts.intra_op_num_threads = cpu_budget(4)
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        opts.inter_op_num_threads = 1
        session = ort.InferenceSession(str(self._path), sess_options=opts, providers=['CPUExecutionProvider'])
        self.assert_unchanged()
        self.input = session.get_inputs()[0].name
        self.session = session

    def __call__(self, x):
        self._load()
        logits = np.asarray(self.session.run(None, {self.input: x.astype(np.float32)[None,:]})[0]).reshape(-1)
        self.assert_unchanged()
        if logits.size != 2 or not np.isfinite(logits).all():
            raise RuntimeError('Đầu ra model không hợp lệ')
        p = np.exp(logits - logits.max())
        return p/p.sum()


class SpeechGate:
    """Offline Silero VAD bundled with faster-whisper; no network fallback."""
    def __init__(self):
        try:
            from faster_whisper.vad import get_speech_timestamps, VadOptions
        except ImportError as exc:
            raise RuntimeError('Thiếu VAD offline; chạy INSTALL_VOICE_CLASSIFIER.bat.') from exc
        self.detect = get_speech_timestamps
        self.options = VadOptions(threshold=0.5, min_speech_duration_ms=180,
                                  min_silence_duration_ms=200, speech_pad_ms=80)

    def __call__(self, x):
        return self.detect_with_cancel(x)

    def detect_with_cancel(self, x, cancel=None):
        from .speech_evidence import detect_spans
        return detect_spans(self.detect, x, self.options, RATE, cancel=cancel)


def call_speech_gate(gate, x, cancel=None):
    """Forward cancellation to capable gates; preserve custom one-argument gates."""
    if cancel is not None and cancel.is_set():
        raise InterruptedError("Đã hủy phân tích lời nói")
    method = getattr(gate, "detect_with_cancel", None)
    spans = method(x, cancel=cancel) if callable(method) else gate(x)
    if cancel is not None and cancel.is_set():
        raise InterruptedError("Đã hủy phân tích lời nói")
    return spans


def speech_only(x, gate):
    parts = []
    last = 0
    for a, b in sorted(gate(x)):
        a = max(last, 0, int(a)); b = min(len(x), int(b))
        if b > a:
            parts.append(x[a:b]); last = b
    if sum(map(len, parts)) < int(RATE * .30):
        return None
    return np.concatenate(parts)


def windows(audio, start_ms, end_ms):
    """Bound analysis to cue; avoid long silent regions and cross-cue padding."""
    a = max(0, int(start_ms*RATE/1000)); b = min(len(audio), int(end_ms*RATE/1000))
    if b-a < RATE*0.35: return
    size = min(RATE*2, b-a)
    starts = np.linspace(a, b-size, min(12, max(1, int(np.ceil((b-a)/size))))).astype(int)
    for pos in starts:
        x = np.array(audio[pos:pos+size], dtype=np.float32)/32768
        # Energy gate, NOT a speech/music detector. Do not amplify silence.
        frames = x[:len(x)//320*320].reshape(-1,320)
        if not len(frames): continue
        rms = np.sqrt(np.mean(frames**2, axis=1))
        active = rms >= max(.003, float(np.max(rms))*.12)
        if active.sum() < 12: continue
        yield x


def direct_sample_usable(x):
    """Reject clearly unusable PCM, not a music/noise or speaker detector."""
    x = np.asarray(x, dtype=np.float32)
    if x.ndim != 1 or len(x) < int(RATE * .35) or not np.isfinite(x).all():
        return False
    if np.mean(np.abs(x) >= .999) > .005:
        return False
    frames = x[:len(x)//320*320].reshape(-1,320)
    rms = np.sqrt(np.mean(frames * frames, axis=1))
    return bool(np.mean(rms >= .003) >= .6)


def vote_windows(samples, classifier, cancel=None, *, diagnostics=None, check_quality=False):
    votes = []
    rejected = False
    for x in samples:
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã hủy phân tích giọng')
        if check_quality and not direct_sample_usable(x):
            rejected = True
            continue
        prediction = np.asarray(classifier(x), dtype=np.float64)
        if prediction.shape != (2,) or not np.isfinite(prediction).all() or np.any(prediction < 0) or not np.isfinite(prediction.sum()) or prediction.sum() <= 0:
            raise RuntimeError("Kết quả bộ phân loại chất giọng không hợp lệ")
        votes.append(prediction / prediction.sum())
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã hủy phân tích giọng')
    if rejected and diagnostics is not None:
        diagnostics.append('unusable_voice_sample')
    if not votes:
        return UNKNOWN, 0.
    scores = np.asarray(votes)
    mean = scores.mean(axis=0); idx = int(mean.argmax())
    agreement = float(np.mean(scores.argmax(axis=1)==idx))
    score = float(mean[idx])
    conflict = bool(np.any(scores[:, 0] >= .85) and np.any(scores[:, 1] >= .85))
    if conflict and diagnostics is not None:
        diagnostics.append("voice_conflict")
    if not rejected and diagnostics is not None and len(scores) >= 2 and np.all(scores[:, idx] >= .95):
        diagnostics.append('strong_window_consensus')
    if rejected or score < .78 or agreement < .8 or np.any(scores[:, 1-idx] >= .85):
        return UNKNOWN, score
    return LABELS[idx], score


def classify_region(audio, start_ms, end_ms, classifier, cancel=None, gate=None):
    def samples():
        for x in windows(audio,start_ms,end_ms):
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy phân tích giọng')
            if gate is not None:
                from .speech_timing import normalize_spans
                spans = normalize_spans(call_speech_gate(gate, x, cancel), len(x))
                yield from continuous_speech_windows(x, spans)
            else:
                yield x
    return vote_windows(samples(), classifier, cancel, check_quality=True)


def continuous_speech_windows(x, spans):
    """Sample at most 12 windows, without joining distinct VAD spans."""
    candidates = []
    for a,b in spans:
        if b-a < int(RATE*.35):
            continue
        size = min(2*RATE,b-a)
        starts = np.linspace(a,b-size,max(1,int(np.ceil((b-a)/size)))).astype(int)
        candidates.extend((int(pos),int(pos)+size) for pos in starts)
    if len(candidates)>12:
        indices = np.linspace(0,len(candidates)-1,12).astype(int)
        candidates = [candidates[i] for i in indices]
    for a,b in candidates:
        yield x[a:b]


class CueResults(list):
    """Backwards-compatible pairs with parallel timing diagnostics."""
    def __init__(self):
        super().__init__()
        self.timing = []
        self.region_digests = []


from collections import OrderedDict
from .resource_runtime import coordinated_model

# Access serialized by coordinated_model; only stock model/VAD results are shared.
_SHARED_REGIONS = OrderedDict()
_SHARED_LIMIT = 4096

def _region_identity(pcm, cancel, variant=None, *, pcm_range=None):
    from importlib.metadata import version, PackageNotFoundError
    from .decoded_audio_cache import digest
    try:
        from .resource_runtime import cpu_budget
        from .acoustic_runtime import pcm_range_digest
        pcm_hash = digest(pcm, cancel) if pcm_range is None else pcm_range_digest(pcm, *pcm_range, cancel)
        return (pcm_hash, model_spec(variant)[1], version('onnxruntime'),
                version('faster-whisper'), 'rc261-binary-evidence-v4', cpu_budget(4))
    except (OSError, PackageNotFoundError):
        return None


@coordinated_model
def analyze_cues(source, regions, ffmpeg='ffmpeg', *, classifier=None, progress=None, cancel=None, gate=None, variant=None, identity_assessments=None, speaker_turns=None, pcm_checkpoint_dir=None, collect_pcm_identity=False):
    """Decode once to disk, map PCM, infer independently per subtitle."""
    from .stage_metrics import StageMetrics
    metrics = StageMetrics()
    stock = classifier is None and gate is None
    if classifier is None:
        classifier = metrics.call("model_validation", Classifier) if variant is None else metrics.call("model_validation", Classifier, variant=variant)
        if gate is None: gate = metrics.call("vad_setup", SpeechGate)
    original_classifier = classifier
    classifier = lambda x: metrics.call("classifier_call_including_lazy_load", original_classifier, x)
    if gate is not None:
        original_gate = gate
        gate = lambda x: metrics.call("vad_call_including_cache", call_speech_gate, original_gate, x, cancel)
    from .media_integrity import source_signature, source_unchanged
    signature = source_signature(source)
    regions = list(regions)
    with tempfile.TemporaryDirectory(prefix='vnvoice_gender_') as tmp:
        pcm_started = perf_counter()
        pcm = Path(tmp)/'audio.pcm'
        from .acoustic_runtime import prepare_speaker_wav, wav_pcm_layout
        wav = Path(tmp)/'audio.wav'
        pcm_range = None
        if prepare_speaker_wav(source, wav, pcm_checkpoint_dir, ffmpeg=ffmpeg, cancel=cancel):
            pcm_range = wav_pcm_layout(wav, cancel)
            pcm = wav
            metrics.counters["pcm_copy_bytes_avoided"] = pcm_range[1] * 2
        else:
            with (Path(tmp)/'error.log').open('wb') as err:
                proc = subprocess.Popen([ffmpeg,'-nostdin','-hide_banner','-loglevel','error','-y','-i',str(source),'-map','0:a:0','-vn','-af','aresample=16000:async=1:first_pts=0','-ac','1','-ar',str(RATE),'-f','s16le',str(pcm)], stdout=subprocess.DEVNULL, stderr=err, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                try:
                    import time
                    deadline = time.monotonic()+1800
                    while proc.poll() is None:
                        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy giải mã')
                        if time.monotonic()>deadline: raise TimeoutError('Giải mã quá thời gian')
                        time.sleep(.1)
                finally:
                    if proc.poll() is None: proc.kill(); proc.wait()
            if proc.returncode or not pcm.is_file() or not pcm.stat().st_size:
                raise RuntimeError('Không giải mã được âm thanh: '+(Path(tmp)/'error.log').read_text(errors='replace')[-1000:])
        metrics.stages['pcm_prepare'] = {'calls': 1, 'seconds': perf_counter()-pcm_started}
        audio = np.memmap(pcm,dtype='<i2',mode='r', **({'offset': pcm_range[0], 'shape': (pcm_range[1],)} if pcm_range is not None else {}))
        try:
            from .speech_timing import cue_evidence, SpeechTiming, normalize_spans
            results = CueResults()
            region_cache = {}  # task-local: same decoded PCM, classifier and VAD
            with metrics.stage("region_cache_key"):
                identity = None
                if stock:
                    args = (pcm, cancel) if variant is None else (pcm, cancel, variant)
                    identity = _region_identity(*args, **({"pcm_range": pcm_range} if pcm_range is not None else {}))
            for i,(a,b) in enumerate(regions):
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy phân tích giọng')
                if collect_pcm_identity or identity_assessments is not None:
                    import hashlib
                    start, end = int(a*RATE/1000), int(b*RATE/1000)
                    results.region_digests.append(hashlib.sha256(audio[start:end].tobytes()).hexdigest()
                                                  if 0 <= start < end <= len(audio) and end-start <= 30*RATE else None)
                key = (a, b)
                shared_key = (identity, key) if identity is not None else None
                if shared_key is not None and shared_key in _SHARED_REGIONS:
                    metrics.count("shared_region_hits")
                    result, evidence = _SHARED_REGIONS[shared_key]
                    _SHARED_REGIONS.move_to_end(shared_key)
                    results.append(result)
                    results.timing.append(evidence)
                    if progress: progress(i+1,len(regions),'Tái sử dụng bằng chứng giọng đã lưu trong RAM')
                    continue
                if key in region_cache:
                    metrics.count("local_region_hits")
                    result, evidence = region_cache[key]
                    results.append(result)
                    results.timing.append(evidence)
                    if progress: progress(i+1,len(regions),'Tái sử dụng vùng thoại trùng')
                    continue
                metrics.count("region_misses")
                evidence = None
                # Full cue VAD for timing, bounded to 30 seconds of PCM.
                # No timecode changes: VAD cannot identify which words were spoken.
                start = max(0, int(a*RATE/1000)); end = min(len(audio), int(b*RATE/1000))
                if start >= end or a < 0 or b*RATE/1000 > len(audio):
                    evidence = SpeechTiming(None,None,0,0,('outside_audio',))
                    result = (UNKNOWN, 0.)
                else:
                    if gate is not None and end-start <= 30*RATE:
                        x = np.asarray(audio[start:end], dtype=np.float32)/32768
                        spans = normalize_spans(call_speech_gate(gate, x, cancel), len(x))
                        evidence = cue_evidence(spans, len(x), round(start*1000/RATE), RATE)
                        diagnostics = []
                        result = vote_windows(continuous_speech_windows(x, spans), classifier, cancel, diagnostics=diagnostics, check_quality=True)
                        # A consensus marker is only relevant to separated speech spans.
                        diagnostics = [d for d in diagnostics if d != 'strong_window_consensus'
                                       or ('multiple_regions' in evidence.flags and len(spans) >= 2
                                           and all(b-a >= int(RATE*.35) for a,b in spans)
                                           and sum(int(np.ceil((b-a)/(2*RATE))) for a,b in spans) <= 12)]
                        if diagnostics:
                            from dataclasses import replace
                            evidence = replace(evidence, flags=evidence.flags + tuple(diagnostics))
                    else:
                        if gate is not None:
                            evidence = SpeechTiming(None,None,0,0,('too_long',))
                        result = classify_region(audio,a,b,classifier,cancel,gate)
                if shared_key is not None:
                    _SHARED_REGIONS[shared_key] = (result, evidence)
                    _SHARED_REGIONS.move_to_end(shared_key)
                    while len(_SHARED_REGIONS) > _SHARED_LIMIT:
                        _SHARED_REGIONS.popitem(last=False)
                if len(region_cache) < 4096:
                    region_cache[key] = (result, evidence)
                results.append(result)
                results.timing.append(evidence)
                if progress: progress(i+1,len(regions),'Phân loại giọng Nam/Nữ')
            # Annotate only the task-local copy: raw PCM/VAD cache must never
            # depend on the speaker clustering or the requested speaker count.
            if identity_assessments is not None and speaker_turns is not None:
                from dataclasses import replace
                from .speaker_quality import SpeakerTurnIndex, silent_rival_clear
                index = SpeakerTurnIndex(speaker_turns)
                for i, (region, assessment, ev) in enumerate(zip(regions, identity_assessments, results.timing)):
                    if cancel is not None and cancel.is_set():
                        raise InterruptedError('Đã hủy kiểm chứng ranh giới')
                    if silent_rival_clear(region, assessment, ev, index):
                        results.timing[i] = replace(ev, silent_rival_clear=True)
            if identity_assessments is not None:
                from .speaker_identity_verify import verify_with_local_model
                if progress: progress(len(regions),len(regions),"Kiểm chứng embedding câu nghi vấn")
                results.identity_verdicts = metrics.call("identity_verification", verify_with_local_model, regions, identity_assessments, results, results.timing, audio, cancel=cancel)
            if identity_assessments is not None and speaker_turns is not None:
                from .speaker_turn_context import recover_turn_votes
                if progress: progress(len(regions),len(regions),"Kiểm chứng lượt nói cục bộ")
                results.turn_votes = metrics.call("turn_verification", recover_turn_votes, regions, identity_assessments, results, results.timing, audio, speaker_turns, classifier, gate, cancel=cancel, excluded=results.identity_verdicts)
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã hủy phân tích giọng')
            verify_model = getattr(original_classifier, "assert_unchanged", None)
            if stock and callable(verify_model):
                verify_model()
            if not source_unchanged(source, signature):
                raise RuntimeError("Nguồn âm thanh đã thay đổi trong khi phân loại")
            results.performance = metrics.snapshot()
            return results
        finally:
            del audio
