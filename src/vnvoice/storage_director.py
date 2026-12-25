"""Explicit shared soft quota for disposable recognition evidence only.

No project, TTS, audiobook, model or ASR checkpoint deletion. Metadata-only
inventory; writer stripe locks are acquired without waiting during eviction.
"""
import os
import re
from pathlib import Path
from .cache_eviction import fingerprint, safe_evict, linked
from .decoded_audio_cache import check
from .evidence_lock import evidence_lock


def roots(project_dir, speaker_dir):
    base = Path(project_dir) / 'asr_checkpoints'
    return {'PCM': base / 'decoded_pcm', 'ASR evidence': base / 'consensus_evidence',
            'Sherpa embedding': Path(speaker_dir) / 'refinement'}


def inventory(project_dir, speaker_dir, *, cancel=None):
    entries, errors = [], []
    for label, root in roots(project_dir, speaker_dir).items():
        check(cancel)
        try:
            if linked(root):
                errors.append(label + ': liên kết'); continue
            if not root.exists(): continue
            for item in root.iterdir():
                check(cancel)
                if label == 'PCM':
                    if not re.fullmatch(r'[a-f0-9]{64}\.zip', item.name): continue
                    key, path = item.stem, item
                else:
                    if not re.fullmatch(r'[a-f0-9]{64}', item.name): continue
                    key, path = item.name, item / 'evidence.json'
                try:
                    if linked(path):
                        errors.append(label + ': liên kết'); continue
                    stamp = fingerprint(path)
                    entries.append((label, root, key, path, stamp))
                except FileNotFoundError: continue
                except (OSError, ValueError): errors.append(label + ': không đọc được mục')
        except (OSError, ValueError): errors.append(label + ': không quét được')
    return entries, errors


def manage_storage(project_dir, speaker_dir, *, limit_bytes=None, cancel=None):
    if limit_bytes is not None and (type(limit_bytes) is not int or limit_bytes < 0):
        raise ValueError('Quota không hợp lệ')
    entries, errors = inventory(project_dir, speaker_dir, cancel=cancel)
    before = sum(e[4][2] for e in entries)
    remaining, removed, skipped = before, 0, 0
    if limit_bytes is not None and not errors:
        for label, root, key, path, stamp in sorted(entries, key=lambda e: (e[4][3], str(e[3]))):
            check(cancel)
            if remaining <= limit_bytes: break
            try:
                if linked(path) or linked(root / '.locks' / (key[:2]+'.lock')):
                    skipped += 1; continue
                with evidence_lock(root, key, cancel, timeout=0) as acquired:
                    check(cancel)
                    if acquired and not linked(path) and safe_evict(root, path, stamp):
                        remaining -= stamp[2]; removed += 1
                    else: skipped += 1
            except InterruptedError: raise
            except (OSError, TimeoutError, ValueError): skipped += 1
    # Recount, rather than pretending a concurrently changing cache met quota.
    final, final_errors = inventory(project_dir, speaker_dir, cancel=cancel) if limit_bytes is not None else (entries, [])
    totals = {name: 0 for name in roots(project_dir, speaker_dir)}
    for label, _, _, _, stamp in final: totals[label] += stamp[2]
    return dict(before=before, total=sum(totals.values()), categories=totals,
                removed=removed, skipped=skipped, errors=sorted(set(errors+final_errors)),
                limit=limit_bytes)
