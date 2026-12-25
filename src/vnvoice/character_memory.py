"""Opt-in local character voice references, scoped to a user-selected series file.
Cosine similarity is not a calibrated probability. Never automatically rename roles.
"""
import hashlib
import json
import tempfile
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path
import numpy as np
from .resource_runtime import coordinated_model, cpu_budget
from .speaker_evidence_guard import independent_rows, valid_identity
from .atomic_storage import write_json
from .production_runtime import ProjectLock


def vectors(value):
    x = np.asarray(value, dtype=float)
    if x.ndim != 2 or not 2 <= len(x) <= 6 or not 1 <= x.shape[1] <= 4096 or not np.isfinite(x).all():
        raise ValueError('Mẫu embedding không hợp lệ hoặc không đủ')
    norms = np.linalg.norm(x, axis=1)
    if not np.isfinite(norms).all() or np.any(norms < 1e-8): raise ValueError('Embedding rỗng')
    x = x / norms[:, None]
    if (x @ x.T).min() < .80: raise ValueError('Mẫu giọng thiếu nhất quán')
    return x


def match(samples, bank, model, threshold=.88, margin=.06):
    x = vectors(samples)
    scores = []
    for name, entry in bank.items():
        if entry['model'] != model: continue
        y = vectors(entry['vectors'])
        if x.shape[1] != y.shape[1]: continue
        scores.append((float((x @ y.T).min()), name, entry['voice']))
    scores.sort(reverse=True)
    if not scores or scores[0][0] < threshold: return None
    if len(scores)>1 and scores[0][0]-scores[1][0] < margin: return None
    return scores[0] if valid_identity(scores[0][1]) else None


def load(path):
    p = Path(path)
    if not p.exists(): return {}
    if p.stat().st_size > 20_000_000: raise ValueError('Thư viện quá lớn')
    data = json.loads(p.read_text(encoding='utf-8'))
    if data.get('schema') != 1 or not isinstance(data.get('characters'), dict): raise ValueError('Sai định dạng hồ sơ')
    bank = data['characters']
    if len(bank)>100: raise ValueError('Tối đa 100 nhân vật mỗi thư viện')
    for name, entry in bank.items():
        if not name.strip() or not isinstance(entry['voice'],str) or not isinstance(entry['model'],str): raise ValueError('Hồ sơ không hợp lệ')
        vectors(entry['vectors'])
    return bank


def save(path, name, voice, model, samples, *, expected_bank=None):
    # The UI's confirmed snapshot must still hold inside the writer lock.
    if not valid_identity(name) or not isinstance(voice, str) or not isinstance(model, str) or not model.strip():
        raise ValueError('Danh tính, giọng hoặc model không hợp lệ')
    entry = dict(voice=voice, model=model, vectors=vectors(samples).tolist())
    p = Path(path).resolve(); p.parent.mkdir(parents=True, exist_ok=True)
    lock = ProjectLock(p.with_name(p.name + '.lock'))
    lock.acquire()
    try:
        bank = load(p)
        if expected_bank is not None and bank != expected_bank:
            raise ValueError('Thư viện đã thay đổi trong lúc xử lý.')
        if name not in bank and len(bank) >= 100:
            raise ValueError('Thư viện đầy')
        bank[name] = entry
        write_json(p, dict(schema=1, characters=bank), durable=True)
    finally:
        lock.release()


def regions(cues, role, allowed=None):
    # A repeated same-role cue is not independent evidence either. Check all
    # intervals, including unselected rows and rows with a different role.
    rows = {i: dict(start_ms=c.start_ms, end_ms=c.end_ms) for i,c in enumerate(cues)}
    clean = independent_rows(rows)
    candidates = []
    for i in sorted(clean, key=lambda i: (cues[i].start_ms, i)):
        c = cues[i]
        if c.speaker != role or (allowed is not None and i not in allowed) or c.end_ms-c.start_ms < 1800:
            continue
        a, b = c.start_ms+100, c.end_ms-100
        n = min(3000,b-a); a += (b-a-n)//2
        candidates.append((a,a+n))
    if len(candidates)>6: candidates=[candidates[i] for i in np.linspace(0,len(candidates)-1,6).astype(int)]
    return candidates


_PROFILE_CACHE = OrderedDict()

@coordinated_model
def extract_profile(source, spans, *, cancel=None, progress=None):
    import sherpa_onnx as s
    import soundfile as sf
    from .sherpa_models import require_models
    from .speaker_diarization import _run_guarded
    from .runtime_diagnostics import require_executable
    from .decoded_audio_cache import source_signature, check, digest
    from .source_digest_memo import change_token, memoized_digest
    if not 2<=len(spans)<=6: raise ValueError('Cần ít nhất hai câu sạch, dài từ 1,8 giây')
    spans = tuple(tuple(span) for span in spans)
    if any(len(span)!=2 or any(type(v) is not int for v in span) or not 0<=span[0]<span[1] or not 1500<=span[1]-span[0]<=3000 for span in spans):
        raise ValueError('Khoảng mẫu không hợp lệ')
    ordered = sorted(spans)
    if any(a[1]>b[0] for a,b in zip(ordered,ordered[1:])):
        raise ValueError('Mẫu giọng chồng lấn hoặc trùng thời gian')
    spans = tuple(ordered)
    signature=source_signature(source)
    token=change_token(source)
    model=require_models()/'embedding.onnx'
    model_signature=source_signature(model)
    def model_digest():
        return memoized_digest(model, source_signature, digest, check, cancel)[0]
    fingerprint=model_digest()
    if source_signature(model)!=model_signature:
        raise ValueError('Model đã thay đổi')
    threads=cpu_budget(4)
    key=(signature,token,model_signature,fingerprint,threads,spans)
    def validate():
        check(cancel)
        if source_signature(source)!=signature or change_token(source)!=token or source_signature(model)!=model_signature or model_digest()!=fingerprint:
            raise ValueError('Nguồn hoặc model đã thay đổi')
        check(cancel)
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy')
    if token is not None and key in _PROFILE_CACHE:
        _PROFILE_CACHE.move_to_end(key)
        if progress: progress(len(spans),len(spans),'Hồ sơ nhân vật (cache)')
        validate()
        return deepcopy(_PROFILE_CACHE[key])
    extractor=s.SpeakerEmbeddingExtractor(s.SpeakerEmbeddingExtractorConfig(model=str(model),num_threads=threads,provider='cpu'))
    out=[]
    seen_pcm=set()
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'sample.wav'
        for i,(a,b) in enumerate(spans):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy')
            if not 0<=a<b or not 1500<=b-a<=3000: raise ValueError('Khoảng mẫu không hợp lệ')
            _run_guarded([require_executable('ffmpeg'),'-nostdin','-loglevel','error','-y','-ss',str(a/1000),'-i',str(source),'-t',str((b-a)/1000),'-map','0:a:0','-ac','1','-ar','16000',str(wav)],cancel=cancel,timeout=60,stage='Trích mẫu giọng')
            x,sr=sf.read(wav,dtype='float32')
            if sr!=16000 or x.ndim!=1 or len(x)<24000 or not np.isfinite(x).all() or np.sqrt(np.mean(x*x))<.003 or np.mean(np.abs(x)>=.999)>.005:
                if progress: progress(i+1,len(spans),'Bỏ mẫu âm thanh không hợp lệ')
                continue
            pcm=np.ascontiguousarray(x,dtype='<f4')
            identity=(len(pcm),hashlib.sha256(pcm.tobytes()).digest())
            if identity in seen_pcm:
                if progress: progress(i+1,len(spans),'Bỏ mẫu PCM trùng')
                continue
            seen_pcm.add(identity)
            stream=extractor.create_stream(); stream.accept_waveform(sample_rate=sr,waveform=x); stream.input_finished()
            if extractor.is_ready(stream): out.append(extractor.compute(stream))
            if progress: progress(i+1,len(spans),'Hồ sơ nhân vật')
    validate()
    if len(out)<2: raise ValueError('Cần ít nhất hai mẫu PCM độc lập hợp lệ')
    result=fingerprint,vectors(out).tolist()
    if token is not None: _PROFILE_CACHE[key]=deepcopy(result)
    while len(_PROFILE_CACHE)>16: _PROFILE_CACHE.popitem(last=False)
    return result
