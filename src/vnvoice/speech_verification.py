"""Optional offline transcript review. ASR disagreement is not proof of TTS error."""
from .cue_alignment import normalized
from .subtitle_benchmark import edit_distance

def differing_core(a, b):
    """Remove equal edges without changing minimum edit distance."""
    n, m = len(a), len(b)
    bound = min(n, m)
    start = 0
    while start < bound and a[start] == b[start]:
        start += 1
    end = 0
    while end < bound-start and a[n-1-end] == b[m-1-end]:
        end += 1
    return a[start:n-end], b[start:m-end]


LEXICAL_REVIEW_REASONS = frozenset(('word_boundary_mismatch', 'numeric_marker_mismatch'))


def lexical_review_reasons(expected, observed, a=None, b=None):
    """Flag differences hidden by CER normalization, not acoustic proof.

    Compare word boundaries when collapsed content agrees; compare numeric notation
    when the explicit digit sequence agrees, even with unrelated word edits.
    Ordinary punctuation, case and Unicode presentation do not trigger a retry.
    Explicit numeric notation can be rendered differently by ASR; send to review.
    """
    import re
    import unicodedata
    a = normalized(expected) if a is None else a
    b = normalized(observed) if b is None else b
    if not a or expected == observed:
        return []
    def tokens(text):
        text = unicodedata.normalize('NFKC', text).casefold()
        return re.findall(r'[^\W_]+', text)
    reasons = []
    if a == b and tokens(expected) != tokens(observed):
        reasons.append('word_boundary_mismatch')
    if any(c.isdecimal() for c in a):
        from .translation_quality import _numeric_markers, _digit_tokens
        # Numeric notation remains meaningful even with unrelated ASR edits.
        # Require the same digit sequence for nonzero-CER comparisons so we
        # do not infer a notation error from numbers spelled out or omitted.
        if (a == b or _digit_tokens(expected) == _digit_tokens(observed)) and _numeric_markers(expected) != _numeric_markers(observed):
            reasons.append('numeric_marker_mismatch')
    return reasons


def compare_transcript(expected, observed):
    a,b=normalized(expected),normalized(observed)
    if not a: raise ValueError('Cần văn bản tham chiếu')
    cer=0.0 if a == b else edit_distance(*differing_core(a,b))/len(a)
    missing, excess = max(0,len(a)-len(b)), max(0,len(b)-len(a))
    reasons = lexical_review_reasons(expected, observed, a, b)
    if not b:
        reasons.append('empty_transcript')
    if missing >= max(3,(len(a)+9)//10):
        reasons.append('net_deficit')
    if excess >= max(3,(len(a)+9)//10):
        reasons.append('net_excess')
    if repeat_regression(expected, expected, observed):
        reasons.append('unexpected_repetition')
    return dict(expected=expected,observed=observed,cer=cer,review=cer>.15 or bool(reasons),
                missing_length=missing, excess_length=excess, review_reasons=reasons)

def review_chunks(chunks, paths, *, cancel=None, progress=None, checkpoint_dir=None):
    from .model_manager import inspect_model
    from .resource_runtime import model_scope, cpu_budget, owns_outer_model_scope
    from contextlib import ExitStack
    from pathlib import Path
    from importlib.metadata import version, PackageNotFoundError
    import hashlib, json
    if len(chunks)!=len(paths): raise ValueError('Số đoạn không khớp')
    def stop():
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
    stop()
    # Invalid late rows must not evict a warm TTS model or waste ASR work.
    from .voice_reference_quality import reference_signature
    chunks, paths = tuple(chunks), tuple(paths)
    source_stamps = []
    for text, path in zip(chunks, paths):
        stop()
        if not isinstance(text, str) or not normalized(text):
            raise ValueError('Cần văn bản tham chiếu')
        source_stamps.append(reference_signature(path))
    info=next((v for n in ('medium','large-v3-turbo','small') if (v:=inspect_model(n))['ready']),None)
    if not info: raise RuntimeError('Cần Whisper Medium, Turbo hoặc Small đã cài để kiểm chứng')
    cache=None; identity=None
    if checkpoint_dir is not None:
        try:
            root=Path(info['path']).resolve()
            files=[(str(p.relative_to(root)),p.stat().st_size,p.stat().st_mtime_ns) for p in sorted(root.rglob('*')) if p.is_file()]
            def package(name):
                try: return version(name)
                except PackageNotFoundError: return 'unknown'
            versions=[package(n) for n in ('faster-whisper','ctranslate2','av')]
            if files and 'unknown' not in versions:
                identity=json.dumps(['tts-review-v1',str(root),files,versions,'vi',True,False,3,'int8'],ensure_ascii=False)
                cache=Path(checkpoint_dir)/'tts_verification'; cache.mkdir(parents=True,exist_ok=True)
        except OSError: cache=None
    def key(path):
        stop()
        h=hashlib.sha256((identity or "tts-review-session-v1").encode())
        with open(path,'rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''):
                stop(); h.update(block)
        return h.hexdigest()
    from .voice_reference_quality import reference_signature, reference_unchanged
    reports=[]; hits=0; calls=0; model=None
    # Bounded per-invocation transcript reuse, independent of persistent cache.
    from collections import OrderedDict
    session=OrderedDict(); session_hits=0
    # Metadata-bound digest reuse is local to this invocation only.
    digests=OrderedDict(); digest_reuses=0; audio_hash_reads=0
    comparisons=OrderedDict(); comparison_reuses=0
    retained=False; model_reused=False; completed=False
    def release_review_model():
        # Drop native model ownership while the admission lock is still held.
        nonlocal model
        model = None
        if retained:
            from . import region_model_cache as lease
            if completed:
                lease.touch(); lease.reclaim()
            else:
                lease.release()
    with ExitStack() as stack:
        for i,(text,path) in enumerate(zip(chunks,paths)):
            stop(); observed=None; target=None; digest=None
            stamp = source_stamps[i]
            if not reference_unchanged(path, stamp):
                raise ValueError('Audio đã thay đổi trong lúc kiểm chứng ASR')
            try:
                if cache is not None or len(paths)>1:
                    if stamp in digests:
                        digest=digests[stamp]; digests.move_to_end(stamp); digest_reuses+=1
                    else:
                        audio_hash_reads+=1
                        digest=key(path)
                        if not reference_unchanged(path, stamp):
                            raise ValueError('Audio đã thay đổi trong lúc kiểm chứng ASR')
                        digests[stamp]=digest
                        if len(digests)>512: digests.popitem(last=False)
            except OSError:
                pass
            if digest in session:
                observed=session[digest]; session.move_to_end(digest); session_hits+=1
            if observed is None and cache is not None and digest is not None:
                try:
                    target=cache/(digest+'.json')
                    record=json.loads(target.read_text(encoding='utf-8')) if target.stat().st_size<=1024*1024 else None
                    if isinstance(record,dict) and record.get('key')==digest and isinstance(record.get('observed'),str) and record.get('checksum')==hashlib.sha256(record['observed'].encode()).hexdigest():
                        observed=record['observed']; hits+=1
                        if len(observed)<=65536:
                            session[digest]=observed; session.move_to_end(digest)
                            if len(session)>512: session.popitem(last=False)
                except (OSError,ValueError,UnicodeError): pass
            if observed is None:
                if model is None:
                    from faster_whisper import WhisperModel
                    stack.enter_context(model_scope(release_tts=True, cancel=cancel, task="TTS review"))
                    stack.callback(release_review_model)
                    stop()
                    threads=cpu_budget(4)
                    # Share the existing RAM-governed Whisper lease only when
                    # this review owns the outer model scope. Nested jobs keep
                    # the original private ownership and release semantics.
                    retained = owns_outer_model_scope('TTS review')
                    if retained:
                        from .region_model_cache import acquire
                        model, model_reused = acquire(WhisperModel, info['path'], threads)
                    else:
                        model=WhisperModel(info['path'],device='cpu',compute_type='int8',cpu_threads=threads,local_files_only=True)
                stop()
                segments,_=model.transcribe(str(path),language='vi',vad_filter=True,condition_on_previous_text=False,beam_size=3)
                parts=[]; calls+=1
                for seg in segments:
                    stop(); parts.append(seg.text)
                observed=' '.join(parts); stop()
                if not reference_unchanged(path, stamp):
                    raise ValueError('Audio đã thay đổi trong lúc kiểm chứng ASR')
                if digest is not None:
                    try:
                        audio_hash_reads+=1
                        if key(path)==digest and reference_unchanged(path, stamp):
                            if len(observed)<=65536:
                                session[digest]=observed; session.move_to_end(digest)
                                if len(session)>512: session.popitem(last=False)
                            if target is not None:
                                from .autonomous import atomic_json
                                atomic_json(target,dict(key=digest,observed=observed,checksum=hashlib.sha256(observed.encode()).hexdigest()))
                    except OSError: pass
            stop()
            if not reference_unchanged(path, stamp):
                raise ValueError('Audio đã thay đổi trong lúc kiểm chứng ASR')
            # Exact pair reuse only; keep mutable report fields independent.
            pair = (text, observed)
            bounded = len(text) + len(observed) <= 8192
            if bounded and pair in comparisons:
                comparison = comparisons[pair]; comparisons.move_to_end(pair)
                comparison_reuses += 1
            else:
                comparison = compare_transcript(text, observed)
                if bounded:
                    comparisons[pair] = comparison
                    if len(comparisons)>128: comparisons.popitem(last=False)
            from copy import deepcopy
            reports.append(dict(chunk=i+1,audio_signature=list(stamp),**deepcopy(comparison)))
            if progress:
                progress(i+1,len(chunks),'Kiểm chứng nội dung TTS bằng ASR')
                stop()
                if not reference_unchanged(path, stamp):
                    raise ValueError('Audio đã thay đổi trong lúc kiểm chứng ASR')
        # A progress callback (including the final one) can replace a clip
        # after its row was scored. Never publish a mixed-generation report.
        for path, row in zip(paths, reports):
            stop()
            if not reference_unchanged(path, tuple(row['audio_signature'])):
                raise ValueError('Audio đã thay đổi trong lúc kiểm chứng ASR')
        stop()
        completed=True
    if cache is not None:
        try:
            entries=sorted(((p.stat().st_mtime_ns,p) for p in cache.glob('*.json') if len(p.stem)==64 and all(c in '0123456789abcdef' for c in p.stem)),reverse=True)
            for _,p in entries[4096:]: p.unlink(missing_ok=True)
        except OSError: pass
    return dict(model=info['name'],chunks=reports,cache_hits=hits,session_hits=session_hits,inference_calls=calls,model_reused=model_reused,digest_reuses=digest_reuses,audio_hash_reads=audio_hash_reads,comparison_reuses=comparison_reuses,scope='ASR disagreement only; manual review required')


MAX_QUALITY_RETRIES = 20


def recovery_priority(row, index):
    """Common ordering for retry admission and spare repair calls."""
    reasons = row.get('review_reasons', ())
    bonus = .15 if 'unexpected_repetition' in reasons else 0.0
    if 'net_deficit' in reasons or 'net_excess' in reasons:
        bonus = max(bonus, .10)
    return ('empty_transcript' not in reasons, -(row['cer'] + bonus), index)


def select_quality_retries(rows):
    """Shared bounded recovery policy: content evidence plus CER.

    CER is a screening signal, not proof of a speech error. Unselected
    rows remain flagged for review; never silently mark them corrected.
    """
    flagged = [i for i, row in enumerate(rows) if row.get('review') and not row.get('evidence_stale') and row.get('retry') != 'stale evidence; kept current']
    # Zero-CER lexical/notation differences may be an ASR formatting choice.
    # Keep them visible but don't spend the bounded synthesis retry budget.
    manual = {i for i in flagged if rows[i]['cer'] == 0
              and rows[i].get('review_reasons')
              and set(rows[i]['review_reasons']) <= LEXICAL_REVIEW_REASONS}
    for i in manual:
        rows[i]['retry'] = 'lexical disagreement; listen first'
    flagged = [i for i in flagged if i not in manual]
    chosen = sorted(flagged, key=lambda i: recovery_priority(rows[i], i))[:MAX_QUALITY_RETRIES]
    selected = set(chosen)
    for i in flagged:
        if i not in selected:
            rows[i]['retry'] = 'limit'
    return sorted(chosen)


def valid_retry_result(row, position):
    import math
    return (row.get('chunk', position) == position
            and isinstance(row.get('cer'), (int, float))
            and math.isfinite(row['cer']) and row['cer'] >= 0
            and isinstance(row.get('observed'), str))


MAX_ALIGNMENT_CELLS = 250_000


def transcript_edit_profile(reference, observed):
    """Minimum-edit alignment, minimizing indels among equally good paths.

    Inputs are normalized strings. Counts are evidence about ASR text, not
    proof of spoken omissions. Bound quadratic work; None means unavailable.
    """
    n, m = len(reference), len(observed)
    if reference == observed:
        return dict(deletions=0, insertions=0, substitutions=0)
    if not n or not m:
        return dict(deletions=n, insertions=m, substitutions=0)
    # Strip identical edges: exact matching edges admit an optimal path
    # with the same minimum indel count. Bound the remaining quadratic work.
    reference, observed = differing_core(reference, observed)
    n, m = len(reference), len(observed)
    if not n or not m:
        return dict(deletions=n, insertions=m, substitutions=0)
    if n * m > MAX_ALIGNMENT_CELLS:
        return None
    # Encode (distance, total indels) lexicographically in a single integer.
    base = n + m + 1
    gap = base + 1
    prev = [j * gap for j in range(m + 1)]
    for i, c in enumerate(reference, 1):
        row = [i * gap]
        for j, d in enumerate(observed, 1):
            row.append(min(prev[j] + gap, row[-1] + gap,
                           prev[j-1] + (base if c != d else 0)))
        prev = row
    distance, indels = divmod(prev[-1], base)
    deletions = (indels + n - m) // 2
    insertions = indels - deletions
    return dict(deletions=deletions, insertions=insertions,
                substitutions=distance-indels)


MAX_REPEAT_TOKENS = 4096
MAX_REPEAT_CHARS = 65536


def adjacent_repeat_profile(text):
    """Count adjacent repeated word groups (1–6 words), not acoustic errors.

    Ignore punctuation and case, preserve Vietnamese accents. Only count
    primitive groups so repeated single words are not counted as phrases.
    Return None if the bounded analysis cannot cover the complete input.
    """
    import re
    import unicodedata
    from collections import Counter
    if len(text) > MAX_REPEAT_CHARS:
        return None
    words = re.findall(r"[^\W_]+", unicodedata.normalize('NFC', text).casefold())
    if len(words) > MAX_REPEAT_TOKENS:
        return None
    counts = Counter()
    for size in range(1, 7):
        for i in range(len(words) - 2 * size + 1):
            group = tuple(words[i:i+size])
            if group != tuple(words[i+size:i+2*size]):
                continue
            if any(size % d == 0 and group == group[:d] * (size//d)
                   for d in range(1, size)):
                continue
            counts[group] += 1
    return counts


def repeat_regression(expected, old, new):
    """Flag new repetition beyond both reference and previous transcript."""
    if new == expected or new == old:
        return False
    after = adjacent_repeat_profile(new)
    if not after:
        return False
    reference_profile = adjacent_repeat_profile(expected)
    profiles = [reference_profile, reference_profile if old == expected else adjacent_repeat_profile(old), after]
    if any(p is None for p in profiles):
        return False
    reference, before, after = profiles
    return any((count - max(reference[group], before[group])) * len(group) >= 2
               for group, count in after.items())


def recovery_content_guard(expected, old, new):
    """Conservative length and alignment guard, not proof of omission or repetition.

    A lower CER can conceal a larger net transcript deficit or excess.
    Preserve the original if either worsens by at least three characters
    and ten percent of reference length. Legacy reports without the old
    transcript retain the previous acceptance policy.
    """
    if not isinstance(old.get('observed'), str) or not isinstance(new.get('observed'), str):
        return None
    reference = normalized(expected)
    n = len(reference)
    if not n:
        return None
    old_text, new_text = normalized(old['observed']), normalized(new['observed'])
    a, b = len(old_text), len(new_text)
    threshold = max(3, (n + 9) // 10)
    if max(0,n-b) - max(0,n-a) >= threshold:
        return 'candidate transcript deficit increased'
    if max(0,b-n) - max(0,a-n) >= threshold:
        return 'candidate transcript excess increased'
    before = transcript_edit_profile(reference, old_text)
    after = transcript_edit_profile(reference, new_text)
    if before is not None and after is not None:
        for kind in ('deletions', 'insertions'):
            if after[kind] - before[kind] >= threshold:
                return 'candidate aligned transcript '+kind+' increased'
    if repeat_regression(expected, old['observed'], new['observed']):
        return 'candidate adjacent transcript repetition increased'
    return None


def evidence_matches_audio(row, path):
    """Legacy injected reports may omit provenance; native reports always bind it."""
    from .voice_reference_quality import reference_unchanged
    stamp = row.get('audio_signature')
    return not row.get('evidence_stale') and (stamp is None or (isinstance(stamp, (list, tuple)) and reference_unchanged(path, tuple(stamp))))


def mark_stale_evidence(row, retry='audio changed; kept current'):
    """Retain old measurements for diagnosis, never as a current pass."""
    row['review'] = True
    row['evidence_stale'] = True
    reasons = list(row.get('review_reasons') or ())
    if 'stale_audio_evidence' not in reasons:
        reasons.append('stale_audio_evidence')
    row['review_reasons'] = reasons
    row['retry'] = retry


def invalidate_changed_rows(rows, paths, stamps=None):
    from .voice_reference_quality import reference_unchanged
    for i, (row, path) in enumerate(zip(rows, paths)):
        if (stamps is not None and not reference_unchanged(path, stamps[i])) or not evidence_matches_audio(row, path):
            mark_stale_evidence(row, (row.get('retry') or 'audio changed; kept current') if row.get('evidence_stale') else 'audio changed; kept current')


def current_repair_candidates(candidates, paths, stamps, rows):
    """Avoid ASR on candidates whose source changed during generation."""
    from .voice_reference_quality import reference_unchanged
    valid = []
    for i, candidate in candidates:
        if not candidate.is_file():
            continue
        if not reference_unchanged(paths[i], stamps[i]) or not evidence_matches_audio(rows[i], paths[i]):
            mark_stale_evidence(rows[i])
            candidate.unlink(missing_ok=True)
            continue
        valid.append((i, candidate))
    return valid


def repair_content_improves(expected, old, new, same_model):
    """Common acceptance policy; file integrity is checked at commit."""
    old['retry_cer'] = new['cer']
    if same_model and new['cer'] < old['cer'] and new.get('observed', '').strip():
        reason = ('candidate lexical disagreement; listen first'
                  if lexical_review_reasons(expected, new['observed'])
                  else recovery_content_guard(expected, old, new))
        if not reason:
            return True
        old['retry_guard'] = reason
    old['retry'] = 'kept original'
    return False


def retry_reviewed_chunks(chunks, paths, report, *, synthesize, acceptable, cancel=None, progress=None, reviewer=None, before_commit=None):
    """One bounded retry per flagged chunk; preserve original unless CER improves."""
    import tempfile
    from contextlib import ExitStack
    import os
    from pathlib import Path
    from .resource_runtime import model_scope
    reviewer = reviewer or review_chunks
    from .voice_reference_quality import reference_signature, reference_unchanged
    candidates = []
    if len(chunks)!=len(paths) or len(report['chunks'])!=len(chunks):
        raise ValueError('Số đoạn kiểm chứng không khớp')
    chunks, paths = tuple(chunks), tuple(paths)
    results = [dict(row) for row in report['chunks']]
    # Older injected reports omitted observed entirely. Preserve that API,
    # but reject explicitly malformed transcript values.
    if any(row.get('chunk')!=i+1 or not valid_retry_result({'observed': '', **row}, i+1) or row.get('expected', chunks[i]) != chunks[i] for i,row in enumerate(results)):
        raise ValueError('Báo cáo kiểm chứng không khớp thứ tự hoặc CER không hợp lệ')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
    for i, row in enumerate(results):
        if not evidence_matches_audio(row, paths[i]):
            mark_stale_evidence(row, 'stale evidence; kept current')
    selected = select_quality_retries(results)
    if not selected:
        return dict(report, chunks=results)
    from .adaptive_speech_repair import repair_plan, synthesize_repair
    plan = repair_plan(chunks, results, selected, MAX_QUALITY_RETRIES)
    stamps = {i: reference_signature(paths[i]) for i in selected}
    try:
        with ExitStack() as generation:
            admitted = False
            for i in selected:
                row = results[i]
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
                if not reference_unchanged(paths[i], stamps[i]) or not evidence_matches_audio(row, paths[i]):
                    mark_stale_evidence(row); continue
                if not admitted:
                    generation.enter_context(model_scope(cancel=cancel, task="TTS retry"))
                    admitted = True
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
                original = Path(paths[i])
                fd,name=tempfile.mkstemp(suffix='.wav',prefix='tts-retry-',dir=original.parent)
                os.close(fd)
                candidate=Path(name)
                candidates.append((i,candidate))
                candidate.unlink()
                try:
                    row['retry_strategy'] = 'clauses' if len(plan[i]) == 2 else 'whole'
                    synthesize_repair(plan[i], candidate, synthesize, cancel=cancel)
                    if not acceptable(candidate): candidate.unlink(missing_ok=True); row['retry']='invalid audio'
                except InterruptedError:
                    raise
                except Exception as exc:
                    if cancel is not None and cancel.is_set(): raise
                    candidate.unlink(missing_ok=True); row['retry']='generation failed: '+str(exc)[:200]
        valid=current_repair_candidates(candidates, paths, stamps, results)
        if valid:
            candidate_stamps = {i: reference_signature(p) for i,p in valid}
            verified=reviewer([chunks[i] for i,p in valid],[str(p) for i,p in valid],cancel=cancel,progress=progress)
            if len(verified['chunks'])!=len(valid) or any(not valid_retry_result(row, j+1) or row.get('expected', chunks[valid[j][0]]) != chunks[valid[j][0]] for j,row in enumerate(verified['chunks'])):
                raise RuntimeError('Kết quả kiểm chứng không khớp hoặc không hợp lệ')
            for (i,p),new in zip(valid,verified['chunks']):
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
                old=results[i]
                if repair_content_improves(chunks[i], old, new, verified['model']==report['model']):
                    if before_commit is not None: before_commit()
                    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
                    if not reference_unchanged(paths[i], stamps[i]) or not reference_unchanged(p, candidate_stamps[i]) or not evidence_matches_audio(new, p):
                        old['retry']='audio changed; kept current'; continue
                    os.replace(p,paths[i])
                    stamps[i] = reference_signature(paths[i])
                    results[i]=dict(new,chunk=i+1,retry='accepted',original_cer=old['cer'],retry_strategy=old['retry_strategy'],audio_signature=list(stamps[i]))
        for i, stamp in stamps.items():
            if not reference_unchanged(paths[i], stamp):
                mark_stale_evidence(results[i])
        invalidate_changed_rows(results, paths)
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng')
        return dict(report,chunks=results)
    finally:
        for i,p in candidates: p.unlink(missing_ok=True)
