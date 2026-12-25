"""User-requested recognition of one original-language region; no automatic edits."""
from pathlib import Path
import tempfile
import wave
from .resource_runtime import coordinated_model
from .speech_first import RATE, transcribe, check
from .shared_region_cache import folder_for, prune

class _LazyRegionModel:
    """Checkpoint reads precede actual model acquisition in both review paths."""
    def __init__(self, path, threads):
        self.path, self.threads = path, threads
        self.model = None

    def transcribe(self, *args, **kwargs):
        if self.model is None:
            from faster_whisper import WhisperModel
            from .region_model_cache import acquire
            self.model, _ = acquire(WhisperModel, self.path, self.threads)
        return self.model.transcribe(*args, **kwargs)

    def close(self, *, retain=False):
        if self.model is not None:
            from .region_model_cache import release, touch, reclaim
            try:
                if retain:
                    touch(); reclaim()
                else:
                    release()
            finally:
                self.model = None

@coordinated_model
def recognize_region(source, start_ms, end_ms, language, model_size, beam=5, glossary='', checkpoint_dir=None, *, progress=None, cancel=None):
    from .model_manager import inspect_model
    from .decoded_audio_cache import prepare_audio
    from .adaptive_asr import policy
    from .asr_recovery import glossary_options
    from .media_integrity import source_signature, source_unchanged
    if not 0<=start_ms<end_ms or not 200<=end_ms-start_ms<=25000:
        raise ValueError('Chọn vùng từ 0,2 đến 25 giây.')
    if language=='auto': raise ValueError('Chọn ngôn ngữ nguyên ngữ cụ thể.')
    identity=source_signature(source); check(cancel)
    info=inspect_model(model_size)
    if not info['ready']: raise RuntimeError('Model Whisper chưa sẵn sàng.')
    with tempfile.TemporaryDirectory(prefix='vnvoice_region_') as tmp:
        wav=Path(tmp)/'speech.wav'
        if progress: progress(0,100,'Chuẩn bị âm thanh vùng thoại')
        prepare_audio(source,wav,checkpoint_dir=checkpoint_dir,cancel=cancel)
        with wave.open(str(wav),'rb') as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('Cần PCM mono 16 kHz')
            if end_ms*16>f.getnframes(): raise ValueError('Vùng nằm ngoài âm thanh nguồn.')
        check(cancel)
        opts=policy('manual',model_size,beam)
        hints=glossary_options(glossary)
        if checkpoint_dir is not None:
            # Same inference contract as cue review: exact PCM bounds, model,
            # language and options. A valid hit must not acquire Whisper.
            folder=folder_for(checkpoint_dir,wav,info['path'],language,opts,hints,cancel)
            lazy=_LazyRegionModel(info['path'],opts['cpu_threads'])
            success=False
            try:
                if progress: progress(20,100,'Kiểm tra checkpoint vùng thoại')
                rows,_=transcribe(lazy,wav,[(start_ms*16,end_ms*16)],language,opts,hints,cancel,checkpoint_folder=folder)
                check(cancel)
                if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
                success=True
            finally:
                lazy.close(retain=success)
                if success: prune(folder)
        else:
            from faster_whisper import WhisperModel
            from .region_model_cache import acquire, release, reclaim, touch
            model,reused=acquire(WhisperModel,info['path'],opts['cpu_threads'])
            try:
                if progress: progress(20,100,'Tái sử dụng model vùng thoại' if reused else 'Nhận dạng vùng thoại')
                rows,_=transcribe(model,wav,[(start_ms*16,end_ms*16)],language,opts,hints,cancel)
            except BaseException:
                release()
                raise
            finally:
                touch(); reclaim()
        if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
        check(cancel)
        if progress: progress(100,100,'Đã nhận dạng vùng; cần kiểm tra nội dung')
        return ' '.join(r.text.strip() for r in rows if r.text.strip()).strip()

@coordinated_model
def recognize_word_regions(source, regions, language, model_size, beam=5, checkpoint_dir=None, *, progress=None, cancel=None):
    """One decoded PCM and one model for bounded, disjoint word windows."""
    from .model_manager import inspect_model
    from .decoded_audio_cache import prepare_audio
    from .adaptive_asr import policy
    from .media_integrity import source_signature, source_unchanged
    from .vietnamese_alignment import from_whisper_words
    regions=sorted(regions)
    if not regions or language=='auto' or any(not 0<=a<b or b-a>30000 for a,b in regions) or any(b>c for (a,b),(c,d) in zip(regions,regions[1:])):
        raise ValueError('Vùng kiểm chứng từ không hợp lệ.')
    identity=source_signature(source); check(cancel)
    info=inspect_model(model_size)
    if not info['ready']: raise RuntimeError('Model Whisper chưa sẵn sàng.')
    with tempfile.TemporaryDirectory(prefix='vnvoice_split_') as tmp:
        wav=Path(tmp)/'speech.wav'
        prepare_audio(source,wav,checkpoint_dir=checkpoint_dir,cancel=cancel)
        with wave.open(str(wav),'rb') as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('Cần PCM mono 16 kHz')
            total=f.getnframes()
        chunks=[(a*16,min(b*16,total)) for a,b in regions if a*16<total]
        if not chunks: return []
        opts=policy('manual',model_size,beam)
        folder=folder_for(checkpoint_dir,wav,info['path'],language,opts,{},cancel)
        model=_LazyRegionModel(info['path'],opts['cpu_threads'])
        try:
            rows,_=transcribe(model,wav,chunks,language,opts,{},cancel,progress,folder)
        finally:
            # The following full-source fallback may need the same RAM.
            model.close()
        check(cancel)
        if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
        prune(folder)
        return from_whisper_words(s for s in rows if getattr(s,'avg_logprob',0)>=-1 and getattr(s,'no_speech_prob',0)<.6)

@coordinated_model
def recognize_cue_regions(source, regions, language, model_size, beam=5, glossary='', checkpoint_dir=None, *, progress=None, cancel=None, context_bounds=None, skip_exact_silence=False, review_stats=None, original_texts=None, risk_ids=(), independent_verifier="none"):
    """Review disjoint original-language cues with one PCM and lazy model acquisition."""
    from .model_manager import inspect_model
    from .decoded_audio_cache import prepare_audio
    from .adaptive_asr import policy
    from .asr_recovery import glossary_options
    from .media_integrity import source_signature, source_unchanged
    regions=sorted(regions, key=lambda r:r[1])
    if (not regions or language=='auto' or len({r[0] for r in regions})!=len(regions)
            or any(not 0<=a<b or not 200<=b-a<=25000 for _,a,b in regions)
            or any(b>c for (_,a,b),(_,c,d) in zip(regions,regions[1:]))):
        raise ValueError('Chọn câu không chồng lấn, dài 0,2–25 giây; chỉ định ngôn ngữ nguồn.')
    identity=source_signature(source); check(cancel)
    info=inspect_model(model_size)
    if not info['ready']: raise RuntimeError('Model Whisper chưa sẵn sàng.')
    opts=policy('manual',model_size,beam); hints=glossary_options(glossary)
    lazy=_LazyRegionModel(info['path'],opts['cpu_threads']); result=[]
    with tempfile.TemporaryDirectory(prefix='vnvoice_review_') as tmp:
        wav=Path(tmp)/'speech.wav'
        prepare_audio(source,wav,checkpoint_dir=checkpoint_dir,cancel=cancel)
        with wave.open(str(wav),'rb') as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(RATE,1,2): raise ValueError('Cần PCM mono 16 kHz')
            total=f.getnframes()
            if regions[-1][2]*16>total: raise ValueError('Vùng nằm ngoài âm thanh nguồn.')
        folder=folder_for(checkpoint_dir,wav,info['path'],language,opts,hints,cancel,strict_words=original_texts is not None)
        success=False
        try:
            chunks=[]
            for idx,a,b in regions:
                left,right=(context_bounds or {}).get(idx,(a,b))
                if not 0<=left<=a<b<=right or a-left>350 or right-b>350:
                    raise ValueError('Ngữ cảnh vùng không hợp lệ.')
                chunks.append((left*16,min(right*16,total)))
            if any(b>c for (_,b),(c,_) in zip(chunks,chunks[1:])):
                raise ValueError('Ngữ cảnh vùng chồng lấn.')
            ids={bounds:(idx,a,b) for bounds,(idx,a,b) in zip(chunks,regions)}
            seen=set()
            if original_texts is not None and set(original_texts) != {i for i,_,_ in regions}:
                raise ValueError('Thiếu nội dung gốc để đối chứng.')
            from .multi_evidence_recognition import assess_views, confirmation_options, supported_core_text
            from .multi_evidence_recognition import weak_core_word, boundary_vote, resolve_review
            risk_ids=frozenset(risk_ids)
            from .chinese_asr import resolve_gap_verifier
            effective, independent_info, independent_warning=resolve_gap_verifier(independent_verifier,language) if original_texts is not None and independent_verifier!='none' else ('none',None,'')
            independent_pending=[]
            confirm_opts=confirmation_options(opts)
            confirm_folder=None
            confirm_ready=False
            acoustic_folders={}
            def collect(a,b,rows):
                check(cancel)
                if (a,b) not in ids or (a,b) in seen:
                    raise RuntimeError('Kết quả kiểm chứng trùng hoặc sai vùng.')
                idx,start,end=ids[(a,b)]
                if original_texts is not None:
                    text=supported_core_text(wav,rows,start,end,cancel=cancel)
                elif context_bounds is not None:
                    from .cue_review_context import core_text
                    text=core_text(rows,start,end)
                else:
                    text=' '.join(r.text.strip() for r in sorted(rows,key=lambda r:r.start) if r.text.strip()).strip()
                if original_texts is not None:
                    candidate, decision=assess_views(original_texts[idx],text)
                    weak=bool(text) and weak_core_word(rows,start,end)
                    boundary=boundary_vote(rows,start,end) if rows and not text and (a,b)!=(start*16,end*16) else None
                    if weak or idx in risk_ids:
                        decision='confirmation_required'
                    if decision=='confirmation_required' and not rows and skip_exact_silence:
                        from .recognition_director import digital_silence
                        with wave.open(str(wav),'rb') as reader:
                            if digital_silence(reader,start/1000,end/1000,cancel=cancel):
                                decision='unresolved_exact_silence'
                    if decision=='confirmation_required' and effective!='none':
                        independent_pending.append((idx,start,end,original_texts[idx],text,weak,boundary))
                        candidate,decision='','independent_pending'
                    elif decision=='confirmation_required':
                        nonlocal confirm_folder, confirm_ready
                        if not confirm_ready:
                            confirm_folder=folder_for(checkpoint_dir,wav,info['path'],language,confirm_opts,hints,cancel,strict_words=True)
                            confirm_ready=True
                        # Distinct beam/patience, same original PCM, separate exact cache.
                        # A supported first hypothesis already used the surrounding context.
                        # Confirm on the target alone to reduce padding and context leakage.
                        # A boundary collision requires a different window even if core_text was empty.
                        ca,cb=(start*16,end*16) if text or boundary is not None else (a,b)
                        # Acoustic diversity in the existing second-pass budget.
                        # Enhanced PCM must not share the original PCM checkpoint.
                        from .acoustic_rescue import acoustic_hint,level_view,noise_view,distinct,POLICY
                        from .dialogue_recovery import _pcm
                        with wave.open(str(wav),'rb') as reader:
                            raw=_pcm(reader,ca,cb)
                        hint=acoustic_hint(raw[(start*16-ca):(end*16-ca)])
                        prepared=None
                        if hint in ('quiet','background_or_tonal'):
                            view=level_view(raw) if hint=='quiet' else noise_view(raw)
                            if distinct(raw,view):
                                prepared=view
                                if review_stats is not None:
                                    review_stats['acoustic_confirmation']=review_stats.get('acoustic_confirmation',0)+1
                        acoustic_folder=confirm_folder
                        if prepared is not None:
                            import numpy
                            try:
                                import scipy
                                scipy_version=scipy.__version__
                            except ImportError:
                                scipy_version="unavailable_numpy_fallback"
                            if hint not in acoustic_folders:
                                acoustic_folders[hint]=folder_for(checkpoint_dir,wav,info['path'],language,
                                    dict(confirm_opts,acoustic_policy=POLICY,view=hint,numpy=numpy.__version__,scipy=scipy_version),
                                    hints,cancel,strict_words=True)
                            acoustic_folder=acoustic_folders[hint]
                        second,_=transcribe(lazy,wav,[(ca,cb)],language,confirm_opts,hints,cancel,
                            checkpoint_folder=acoustic_folder,
                            **({'prepared_chunk':prepared} if prepared is not None else {}),skip_exact_silence=True,
                            silence_core_bounds={(ca,cb):(start*16,end*16)},cache_empty=False,review_stats=review_stats,strict_words=True)
                        other=supported_core_text(wav,second,start,end,cancel=cancel)
                        candidate,decision=resolve_review(original_texts[idx],text,other,boundary=boundary,
                            weak=weak or (bool(other) and weak_core_word(second,start,end)))
                        if decision=='unresolved_boundary' and boundary and other:
                            from .multi_evidence_recognition import silent_padding_consensus
                            if silent_padding_consensus(wav,rows,second,(a/16,b/16),(start,end),other,cancel=cancel):
                                candidate,decision=other,'silent_padding_proposal'
                        if review_stats is not None:
                            review_stats['confirmation_windows']=review_stats.get('confirmation_windows',0)+1
                    text=candidate
                    if review_stats is not None:
                        if decision.startswith('unresolved_') and decision!='unresolved_exact_silence':
                            review_stats.setdefault('unresolved_rows',{})[idx]=decision
                        review_stats[decision]=review_stats.get(decision,0)+1
                seen.add((a,b))
                result.append((idx,text))
                if progress:
                    label='Kiểm chứng nội dung'
                    if review_stats is not None:
                        label+=f" · nhóm {number}/{len(groups)} · dùng lại {review_stats['cached']} · ASR {review_stats['inferred']}"
                    if effective!='none':progress(80*len(result)//len(regions),100,label)
                    else:progress(len(result),len(regions),label)
            silence_bounds={bounds:(start*16,end*16) for bounds,(_,start,end) in ids.items()}
            options={}
            groups=[(0,len(chunks))]
            if review_stats is not None:
                from .review_session import partition
                groups=partition([(start//16,end//16) for start,end in chunks],budget_ms=60000 if original_texts is not None else 120000)
                review_stats.clear()
                review_stats.update(groups=len(groups),cached=0,inferred=0,silent=0)
                options['review_stats']=review_stats
            for number,(lo,hi) in enumerate(groups,1):
                check(cancel)
                if number>1 and not source_unchanged(source,identity):
                    raise RuntimeError('Nguồn đã thay đổi trong lúc kiểm chứng.')
                transcribe(lazy,wav,chunks[lo:hi],language,opts,hints,cancel,checkpoint_folder=folder,
                           chunk_callback=collect,skip_exact_silence=skip_exact_silence,
                           silence_core_bounds=silence_bounds,cache_empty=original_texts is None,strict_words=original_texts is not None,**options)
                if len(result)!=hi:
                    raise RuntimeError('Thiếu kết quả nhóm kiểm chứng. Giữ nguyên phụ đề.')
            check(cancel)
            if len(result)!=len(regions) or {i for i,_ in result}!={i for i,_,_ in regions}:
                raise RuntimeError('Kiểm chứng chưa trả đủ kết quả; có thể tiếp tục từ checkpoint.')
            if independent_pending:
                # Release the actual Whisper lease BEFORE ONNX model load.
                lazy.close()
                from .region_model_cache import release
                release()
                from .independent_content import verify_pending
                try:
                    values,details,hints,calls=verify_pending(wav,independent_pending,effective,independent_info,language,cancel=cancel,progress=(lambda d,t,m:progress(80+20*d//max(1,t),100,m)) if progress else None)
                    result=[(i,values.get(i,t)) for i,t in result]
                    if review_stats is not None:
                        review_stats.update(independent_calls=calls,independent_engine=effective,independent_agreements=sum(bool(v) for v in values.values()),independent_hints=hints)
                        review_stats.setdefault('unresolved_rows',{}).update(details)
                except InterruptedError:raise
                except Exception as exc:
                    check(cancel)
                    if review_stats is not None:
                        review_stats.update(independent_warning=f'{effective}: {type(exc).__name__}',independent_engine=effective)
                        review_stats.setdefault('unresolved_rows',{}).update({p[0]:'unresolved_independent' for p in independent_pending})
            if effective!='none' and progress:progress(100,100,'Đã kiểm chứng · chờ duyệt')
            if independent_warning and review_stats is not None:review_stats['independent_warning']=independent_warning
            if not source_unchanged(source,identity): raise RuntimeError('Nguồn đã thay đổi.')
            success=True
        finally:
            lazy.close(retain=success)
            if success: prune(folder or confirm_folder)
    if original_texts is not None:
        from .recognition_outcome import RecognitionCues,outcome
        result=RecognitionCues(result)
        unknown=sum(not text.strip() for _,text in result)
        result.recognition_outcome=outcome('incomplete' if unknown else 'needs_review',
            ['unresolved_review'] if unknown else ['review_required'],len(result))
    return result
