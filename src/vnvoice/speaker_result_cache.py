"""Bounded local Sherpa result cache; never reuse across changed audio or models."""
import json
import os
import math
import wave
from pathlib import Path
from importlib.metadata import version, PackageNotFoundError
from .decoded_audio_cache import digest, check, source_signature
from .asr_checkpoint import _checksum, prune_cache
from .emotional_dubbing import atomic_json
from . import __version__
from .source_digest_memo import memoized_digest
from .speech_pcm_identity import identity as pcm_identity, decoder_identity


def identity(wav, models, count, cancel=None, *, split_clusters=None):
    check(cancel)
    try:
        wav_signature = source_signature(wav)
        with wave.open(str(wav), 'rb') as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, 16000): return None
            frames = w.getnframes()
            if frames <= 0: return None
            w.setpos(frames-1)
            if len(w.readframes(1)) != 2: return None
        files = []
        stamps = {}
        for name in ('segmentation.onnx','embedding.onnx','embedding_verify.onnx'):
            p = Path(models)/name
            if name == 'embedding_verify.onnx' and not p.is_file():
                files.append([name,None]); stamps[p] = None; continue
            before = source_signature(p)
            sha, _ = memoized_digest(p, source_signature, digest, check, cancel)
            if source_signature(p)!=before: return None
            files.append([name,sha])
            stamps[p] = before
        try: engine = version('sherpa-onnx')
        except PackageNotFoundError: return None
        wav_sha, pcm_frames = pcm_identity(wav, cancel, decoder="soundfile")
        if pcm_frames != frames: return None
        if source_signature(wav) != wav_signature: return None
        for p, stamp in stamps.items():
            if stamp is None:
                if p.exists(): return None
            elif source_signature(p) != stamp: return None
        check(cancel)
        key = _checksum(['speaker-result-pcm-v2',__version__,engine,decoder_identity('soundfile'),wav_sha,frames,files,int(count),(os.environ.get('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT') == '1' if split_clusters is None else bool(split_clusters)) and not count])
        return key, round(frames/16)
    except InterruptedError: raise
    except (OSError, ValueError, RuntimeError, wave.Error, EOFError, ImportError): return None


def valid(rows, duration, count):
    if not isinstance(rows,list) or not 0<len(rows)<=100000: return False
    for r in rows:
        if not isinstance(r,list) or len(r)!=4: return False
        a,b,label,score=r
        if type(a) is not int or type(b) is not int or not 0<=a<b<=duration: return False
        if not isinstance(label,str) or not label.strip() or len(label)>128: return False
        if score is not None and (type(score) not in (int,float) or not math.isfinite(score) or not -1<=score<=1): return False
    return not count or len({r[2] for r in rows})<=count


from .cache_telemetry import observe

@observe('speaker_result', lambda result, args, kwargs: 'hit' if result is not None else 'miss')
def load(root, ident, count, cancel=None):
    check(cancel)
    if ident is None: return None
    key,duration=ident; folder=Path(root)/key; p=folder/'evidence.json'
    try:
        if folder.is_symlink() or p.is_symlink() or p.stat().st_size>8*1024**2: return None
        data=json.loads(p.read_text(encoding='utf-8')); rows=data['rows']
        if not valid(rows,duration,count) or data['checksum']!=_checksum([key,rows]): return None
        check(cancel)
        try: p.touch()
        except OSError: pass
        return rows
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError): return None


def save(root, ident, count, rows, cancel=None):
    check(cancel)
    if ident is None: return
    key,duration=ident; folder=Path(root)/key
    if not valid(rows,duration,count) or folder.is_symlink(): return
    try:
        atomic_json(folder/'evidence.json',dict(rows=rows,checksum=_checksum([key,rows])))
        prune_cache(root,folder,max_bytes=64*1024**2,max_entries=64)
    except (OSError,ValueError,TypeError): pass
