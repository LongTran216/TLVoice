"""Explicit lyrics/mixed-audio profile with optional local vocal separation; no singing classifier.
The original recording is the timing authority. All gap proposals require review.
"""
from pathlib import Path
import math
import tempfile
import wave
from time import perf_counter

CONTENT_CHOICES = (('Hội thoại / Phim', 'dialogue'), ('Ca nhạc / Lời bài hát', 'music'),
                   ('Hội thoại + Ca nhạc', 'mixed'))


def music_content(value):
    if value not in dict((v,k) for k,v in CONTENT_CHOICES):
        raise ValueError('Loại nội dung không hợp lệ.')
    return value in ('music','mixed')


def lyrics_options(language, opts, hints=None):
    # Speech-only VAD and repetition heuristics can suppress actual singing.
    return dict(language=None if language=='auto' else language,
                beam_size=opts['beam_size'], patience=opts['patience'],
                vad_filter=False, word_timestamps=True, temperature=0.,
                condition_on_previous_text=False, hallucination_silence_threshold=None, no_speech_threshold=.8,
                **(hints or {}))


def pcm_duration(wav):
    with wave.open(str(wav),'rb') as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth()) != (16000,1,2) or not f.getnframes():
            raise ValueError('Cần PCM mono 16 kHz hợp lệ.')
        return f.getnframes()/16000


def lyrics_cues(rows,wav,cancel=None,*,uncertain=None,word_evidence=None):
    """Retain repeated lyrics at distinct times and reject exact-zero audio only.
    Native segment bounds are used rather than trimming sustained sung syllables.
    """
    from .video_tools import Cue
    from .speech_first import check
    from .recognition_director import digital_silence
    result=[]
    with wave.open(str(wav),'rb') as stream:
        duration=stream.getnframes()/16000
        for r in rows:
            check(cancel)
            if not isinstance(r.text,str) or not r.text.strip(): continue
            if not (math.isfinite(r.start) and math.isfinite(r.end) and 0<=r.start<r.end<=duration+.25): continue
            a,b=round(r.start*1000),min(round(duration*1000),round(r.end*1000))
            if b<=a or digital_silence(stream,a/1000,b/1000): continue
            text=r.text.strip()
            score=getattr(r,'avg_logprob',None); silence=getattr(r,'no_speech_prob',None)
            weak=not (isinstance(score,(int,float)) and math.isfinite(score) and -1<=score<=0 and isinstance(silence,(int,float)) and math.isfinite(silence) and 0<=silence<=.6)
            if result and a<result[-1].end_ms:
                if b<=result[-1].end_ms:
                    if text!=result[-1].text: result[-1].text+='\n'+text
                    if weak and uncertain is not None: uncertain.add(len(result)-1)
                    if word_evidence is not None: word_evidence.pop(len(result)-1,None)
                    continue
                a=result[-1].end_ms
            if b>a:
                if weak and uncertain is not None: uncertain.add(len(result))
                cue=Cue(a,b,text)
                if word_evidence is not None:
                    evidence=native_word_evidence(cue,getattr(r,'words',None) or [])
                    if evidence: word_evidence[len(result)]=evidence
                result.append(cue)
    return result


def _lyric_positions(cue,evidence,*,resolution=10):
    """Verify complete text, ordered real boundaries at the requested resolution."""
    text=cue.text.replace('\n',' ').replace('\r',' ')
    if not evidence or len(evidence)>4096 or '<' in text or '>' in text: return None
    indices=[i for i,c in enumerate(text) if not c.isspace()]
    compact=''.join(text[i] for i in indices); pos=0; last=cue.start_ms; last_cs=-1; tags=[]
    for item in evidence:
        if not isinstance(item,(list,tuple)) or len(item)!=3: return None
        a,b,word=item
        if type(a) is not int or type(b) is not int or not isinstance(word,str): return None
        token=''.join(word.split())
        if not token or not last<=a<b<=cue.end_ms or a//resolution<=last_cs or not compact.startswith(token,pos): return None
        tags.append((indices[pos],a)); pos+=len(token); last=b; last_cs=a//resolution
    if pos!=len(indices) or last//resolution<=last_cs: return None
    return text,tags,last


def native_word_evidence(cue,words):
    evidence=[]
    for w in words:
        if len(evidence)>=4096: return []
        a,b,prob=(getattr(w,k,None) for k in ('start','end','probability'))
        if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in (a,b,prob)): return []
        if not 0<=a<b or not .5<=prob<=1: return []
        evidence.append((round(a*1000),round(b*1000),getattr(w,'word',None)))
    return evidence if _lyric_positions(cue,evidence,resolution=1) else []


def write_enhanced_lrc(cues,path,evidence):
    """Enhanced LRC word starts from ASR, never fabricated; line-only fallback."""
    def stamp(ms,opening,closing):
        mins,rem=divmod(ms,60000)
        return f'{opening}{mins:02d}:{rem//1000:02d}.{rem%1000//10:02d}{closing}'
    lines=[]
    for i,cue in enumerate(cues):
        if not 0<=cue.start_ms<cue.end_ms: raise ValueError('Timecode LRC không hợp lệ.')
        valid=_lyric_positions(cue,evidence.get(i,[]))
        if valid:
            text,tags,end=valid; parts=[]; last=0
            for pos,ms in tags:
                parts.extend((text[last:pos],stamp(ms,'<','>'))); last=pos
            parts.extend((text[last:],stamp(end,'<','>')))
            lyric=''.join(parts)
        else: lyric=cue.text.replace('\n',' ').replace('\r',' ')
        lines.append(stamp(cue.start_ms,'[',']')+lyric)
    target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text('\n'.join(lines)+'\n',encoding='utf-8'); return target


def write_timed_lyrics_vtt(cues,path,evidence):
    """Millisecond word-start markers, exact cue bounds, plain fallback.

    WebVTT timestamps are strictly internal to the cue. No synthetic word or
    syllable timings, and no terminal marker at the cue end.
    """
    from html import escape
    from .video_tools import srt_time, atomic_vtt_text
    def stamp(ms): return srt_time(ms).replace(',', '.')
    blocks=[]
    for i,cue in enumerate(cues):
        if type(cue.start_ms) is not int or type(cue.end_ms) is not int or not 0<=cue.start_ms<cue.end_ms:
            raise ValueError('Timecode WebVTT không hợp lệ.')
        if not cue.text.strip(): raise ValueError('Phụ đề WebVTT trống.')
        valid=_lyric_positions(cue,evidence.get(i,[]),resolution=1)
        if valid:
            text,tags,_=valid; parts=[]; last=0
            for pos,ms in tags:
                parts.append(escape(text[last:pos],quote=False))
                if ms>cue.start_ms: parts.append('<'+stamp(ms)+'>')
                last=pos
            parts.append(escape(text[last:],quote=False)); lyric=''.join(parts)
        else:
            lyric=escape(cue.text.replace('\r',' ').replace('\n',' '),quote=False)
        blocks.append(f'{stamp(cue.start_ms)} --> {stamp(cue.end_ms)}\n{lyric}')
    return atomic_vtt_text(path, 'WEBVTT\n\n'+'\n\n'.join(blocks)+'\n')


def transcribe_lyrics(source,language,model_size,beam,mode,content_type,*,glossary='',checkpoint_dir=None,coverage_out=None,progress=None,cancel=None,vocal_stem=None,vocal_demucs=None,vocal_verify=False):
    from .chinese_asr import MODELS
    from .model_manager import inspect_model
    from .decoded_audio_cache import prepare_audio
    from .media_integrity import source_signature,source_unchanged
    from .speech_first import check
    from .adaptive_asr import policy
    from .region_asr import _LazyRegionModel
    from .asr_recovery import glossary_options
    from .asr_checkpoint import checkpoint_path,load_stage,save_stage,prune_cache
    if not music_content(content_type) or model_size in MODELS:
        raise ValueError('Ca nhạc/Hỗn hợp cần model Whisper.')
    info=inspect_model(model_size)
    if not info['ready']: raise RuntimeError('Model Whisper chưa sẵn sàng.')
    opts=policy('precise' if mode in ('speech_first','speech_first_speaker','precise') else 'adaptive' if mode=='batch' else mode,model_size,beam)
    identity=source_signature(source); stem_identity=source_signature(vocal_stem) if vocal_stem else None
    if vocal_stem and vocal_demucs: raise ValueError("Chỉ chọn một nguồn vocal.")
    if coverage_out is not None:
        coverage_out.pop("lyrics_original_review",None)
        coverage_out.pop("lyrics_original_proposals",None)
    started=perf_counter(); check(cancel)
    lazy=_LazyRegionModel(info['path'],opts['cpu_threads']); success=False
    try:
        with tempfile.TemporaryDirectory(prefix='vnvoice_lyrics_') as tmp:
            wav=Path(tmp)/'audio.wav'
            decode=prepare_audio(source,wav,checkpoint_dir=checkpoint_dir,cancel=cancel)
            if (decode or {}).get('recovered'): raise RuntimeError('Âm thanh AAC lỗi; hãy sửa nguồn trước khi nhận dạng ca nhạc.')
            duration=pcm_duration(wav)
            original_wav=wav
            if vocal_stem:
                # Imported stem must use the same sample clock and start offset.
                # Matching duration alone cannot prove that a third-party stem is aligned.
                stem=Path(tmp)/'vocals.wav'
                decoded=prepare_audio(vocal_stem,stem,checkpoint_dir=checkpoint_dir,cancel=cancel)
                if (decoded or {}).get('recovered'): raise RuntimeError('File giọng hát đã tách bị lỗi giải mã.')
                if pcm_duration(stem)!=duration:
                    raise ValueError('Giọng hát đã tách không cùng số mẫu PCM với nguồn; cần file đã căn đúng từ mốc 0.')
                wav=stem
            separation_hit=False
            if vocal_demucs:
                from .vocal_separation import separate_vocal
                stem=Path(tmp)/"auto_vocals.wav"
                separation_hit=separate_vocal(source,wav,stem,python=vocal_demucs[0],repo=vocal_demucs[1],checkpoint_dir=checkpoint_dir,cancel=cancel,progress=progress)
                wav=stem
            hints=glossary_options(glossary)
            folder=checkpoint_path(checkpoint_dir,wav,info['path'],['lyrics-v1',content_type,language,opts,hints,bool(vocal_stem),bool(vocal_demucs)],cancel) if checkpoint_dir is not None else None
            if folder is not None: prune_cache(checkpoint_dir,folder)
            cached=load_stage(folder,'primary',duration)
            calls=0; primary_start=perf_counter()
            if progress: progress(100,1000,'Ca nhạc · nhận dạng trực tiếp, không lọc VAD')
            if cached is None:
                rows, details=lazy.transcribe(str(wav),**lyrics_options(language,opts,hints)); calls=1
                raw=[]; last=100
                for r in rows:
                    check(cancel); raw.append(r)
                    if progress and isinstance(r.end,(int,float)) and math.isfinite(r.end):
                        last=max(last,min(900,100+round(800*r.end/duration))); progress(last,1000,'Nhận dạng lời hát trên bản giọng đã tách' if vocal_stem or vocal_demucs else 'Nhận dạng lời hát trên âm thanh gốc')
                check(cancel)
                save_stage(folder,'primary',raw,str(getattr(details,'language',language)),duration)
            else: raw=cached[0]
            elapsed=perf_counter()-primary_start
            uncertain=set(); evidence={}; cues=lyrics_cues(raw,wav,cancel,uncertain=uncertain,word_evidence=evidence)
            verification=None
            if vocal_verify and (vocal_stem or vocal_demucs):
                from .dialogue_recovery import free_ranges,split_ranges
                regions=list(split_ranges(free_ranges(cues,round(duration*1000),100),limit=8000,minimum=100))
                verify_folder=checkpoint_path(checkpoint_dir,original_wav,info['path'],['lyrics-original-review-v2',content_type,language,opts],cancel) if checkpoint_dir is not None else None
                if progress: progress(900,1000,'Đối chứng vùng thiếu trên âm thanh gốc')
                with wave.open(str(original_wav),'rb') as stream:
                    verification=review_music_regions(lazy,stream,regions,language,opts,checkpoint=verify_folder,cancel=cancel,mode='balanced',progress=(lambda a,b,c: progress(900+round(90*a/max(1,b)),1000,c)) if progress else None)
                calls+=verification.deep_report['calls']
            check(cancel)
            if not source_unchanged(source,identity) or (stem_identity and not source_unchanged(vocal_stem,stem_identity)):
                raise RuntimeError('Nguồn hoặc giọng hát đã tách đã thay đổi.')
            if coverage_out is not None:
                coverage_out.update(content_type=content_type,lyrics_profile={'vad_filter':False,'source_separation':bool(vocal_demucs),'vocal_cache_hit':separation_hit,'primary_cache_hit':cached is not None,'requires_review':True,'imported_vocal_stem':bool(vocal_stem),'uncertain_cues':len(uncertain),'word_timed_cues':len(evidence)},lyrics_uncertain_rows=sorted(uncertain),lyrics_word_evidence=evidence,recognition_performance={'whisper_calls':calls,'stage_seconds':{'primary':elapsed},'total_seconds_before_report':perf_counter()-started})
            if coverage_out is not None and verification is not None:
                coverage_out["lyrics_original_review"]=dict(verification.deep_report)
                coverage_out["lyrics_original_proposals"]=[(c.start_ms,c.end_ms,c.text) for c in verification]
            if progress: progress(1000,1000,'Đã nhận dạng ca nhạc · kiểm tra lời và timecode')
            success=True
            return cues
    finally: lazy.close(retain=success)


def _nonzero_frame_runs(x, frame=1600):
    """Exact frame activity runs; temporary storage proportional to frame count."""
    import numpy as np
    full,tail=divmod(len(x),frame)
    active=np.empty(full+bool(tail),dtype=bool)
    active[:full]=np.any(x[:full*frame].reshape(full,frame),axis=1)
    if tail: active[-1]=np.any(x[full*frame:])
    edges=np.flatnonzero(np.diff(active,prepend=False,append=False))
    return [(int(a)*frame,min(int(b)*frame,len(x))) for a,b in zip(edges[::2],edges[1::2])]


def scan_music_gaps(wav,cues,*,cancel=None,progress=None):
    """Find uncaptioned nonzero PCM, NOT proven vocals. Chunked 100 ms frames."""
    import numpy as np
    from .dialogue_recovery import free_ranges,_pcm
    from .speech_first import check,union
    duration=pcm_duration(wav); spans=[]
    with wave.open(str(wav),'rb') as f:
        gaps=free_ranges(cues,int(duration*1000),100); total=sum(b-a for a,b in gaps); done=0
        for a,b in gaps:
            for lo in range(a,b,10000):
                check(cancel); hi=min(b,lo+10000); x=_pcm(f,lo*16,hi*16)
                # Vectorized frame mask, then emit only contiguous active runs.
                # Exact nonzero semantics, including the final partial frame.
                for offset,end in _nonzero_frame_runs(x):
                    start,stop=lo*16+offset,lo*16+end
                    if spans and spans[-1][1]==start: spans[-1]=(spans[-1][0],stop)
                    else: spans.append((start,stop))
                done+=hi-lo
                if progress: progress(done,max(1,total),'Quét vùng âm thanh chưa có phụ đề · chưa xác nhận lời hát')
    if progress and not gaps: progress(1,1,'Không có khoảng trống cần quét')
    return {'schema':1,'sample_rate':16000,'mode':'music_gap_scan','duration_seconds':duration,'speech_spans':union(spans)}


def project_lyric_row(row,origin,a,b,length):
    """Manual proposals: retain sung repeats; never crop unknown boundary text."""
    from .asr_recovery import _norm,_shift
    from .deep_gap_recovery import project_row
    if not isinstance(row.text,str) or not _norm(row.text): return None
    if not (math.isfinite(row.start) and math.isfinite(row.end) and 0<=row.start<row.end<=length): return None
    score=getattr(row,'avg_logprob',None); silence=getattr(row,'no_speech_prob',None)
    if not (isinstance(score,(int,float)) and math.isfinite(score) and -1.5<=score<=0 and isinstance(silence,(int,float)) and math.isfinite(silence) and 0<=silence<=.85): return None
    left,right=round(origin+row.start*1000),round(origin+row.end*1000)
    if a<=left<right<=b:
        return _shift(row,start=origin/1000+row.start,end=origin/1000+row.end,words=[])
    return project_row(row,origin,a,b,length)


def review_music_regions(model,stream,regions,language,opts,*,checkpoint=None,enhance=False,cancel=None,progress=None,mode=None):
    """Real contiguous context, no VAD or music-event veto, bounded new calls.
    Optional spectral weighting is only an alternate, not vocal isolation.
    """
    if mode is not None:
        return _review_music_grouped(model,stream,regions,language,opts,checkpoint=checkpoint,enhance=enhance,cancel=cancel,progress=progress,mode=mode)
    import numpy as np
    from .dialogue_recovery import _pcm,timed_rows
    from .deep_gap_recovery import DeepGapReview,residual_windows
    from .recognition_director import digital_silence
    from .speech_first import check
    from .asr_checkpoint import load_stage,save_stage
    from .background_intelligence import speech_band_view
    result=[]; calls=0; seconds=0.; end=stream.getnframes()//16
    report=dict(planned=len(regions),checked=0,reused=0,deferred=0,silent=0,alternate_calls=0)
    for i,(a,b) in enumerate(regions):
        check(cancel)
        if progress: progress(i,max(1,len(regions)),'Kiểm chứng lời hát · vùng chưa có phụ đề')
        stage=f'gap-deep-{a}-{b}'
        cached=load_stage(checkpoint,stage,end/1000)
        if cached is not None and cached[1]==language and all(a<=round(r.start*1000)<round(r.end*1000)<=b for r in cached[0]):
            report['reused']+=1; result.extend(timed_rows(cached[0],a,b)); continue
        if not np.any(_pcm(stream,a*16,b*16)):
            report['silent']+=1; continue
        pad=min(600,(25000-(b-a))//2); lo=max(0,a-pad); hi=min(end,b+pad); duration=(hi-lo)/1000
        # Reserve the alternate call in advance so no uncompleted stage is cached.
        reserve=2 if enhance else 1
        if calls+reserve>32 or seconds+reserve*duration>120:
            report['deferred']+=1; continue
        audio=_pcm(stream,lo*16,hi*16)
        def decode(view,origin,left,right,clip_duration):
            nonlocal calls,seconds
            check(cancel); calls+=1; seconds+=clip_duration
            rows,_=model.transcribe(view,**lyrics_options(language,opts)); projected=[]
            for row in rows:
                check(cancel); r=project_lyric_row(row,origin,left,right,clip_duration)
                if r is not None and not digital_silence(stream,r.start,r.end): projected.append(r)
            return projected
        projected=decode(audio,lo,a,b,duration)
        if enhance:
            residual=residual_windows([(a,b)],timed_rows(projected,a,b),minimum=100)
            # Only one extra decode; prioritize the largest still-uncovered target.
            for left,right in sorted(residual,key=lambda t:(-(t[1]-t[0]),t[0])):
                check(cancel)
                if not np.any(_pcm(stream,left*16,right*16)): continue
                pad2=min(600,(25000-(right-left))//2)
                l2=max(lo,left-pad2); h2=min(hi,right+pad2); d2=(h2-l2)/1000
                context=audio[(l2-lo)*16:(h2-lo)*16]
                view=speech_band_view(context)
                if np.any(view) and not np.array_equal(view,context):
                    report['alternate_calls']+=1
                    projected.extend(decode(view,l2,left,right,d2))
                break
        check(cancel); report['checked']+=1
        save_stage(checkpoint,stage,projected,language,end/1000)
        result.extend(timed_rows(projected,a,b))
    remaining=residual_windows(regions,result,minimum=100)
    report.update(calls=calls,remaining=len(remaining),remaining_ms=sum(b-a for a,b in remaining))
    if progress: progress(max(1,len(regions)),max(1,len(regions)),'Hoàn tất · nghe và duyệt lời hát')
    return DeepGapReview(sorted(result,key=lambda c:(c.start_ms,c.end_ms)),report)


def _review_music_grouped(model,stream,regions,language,opts,*,checkpoint=None,enhance=False,cancel=None,progress=None,mode='balanced'):
    """Separate primary and alternate cache stages; spend budget only on actual calls.
    Never infer absence of singing from VAD or audio energy; all proposals require review.
    """
    import numpy as np
    from .dialogue_recovery import _pcm,timed_rows
    from .deep_gap_recovery import DeepGapReview,residual_windows
    from .recognition_director import digital_silence
    from .speech_first import check
    from .asr_checkpoint import load_stage,save_stage
    from .background_intelligence import speech_band_view
    from .recovery_policy import POLICIES,DecodeBudget,context_groups,rank_evidence_groups,needs_acoustic_ranking
    policy=POLICIES[mode]; budget=DecodeBudget(policy.calls,policy.seconds)
    end=stream.getnframes()//16; started=perf_counter(); result=[]; pending=[]; primary={}; done=0
    report=dict(planned=len(regions),checked=0,reused=0,deferred=0,silent=0,alternate_calls=0,alternate_deferred=0)
    def update():
        if progress: progress(round((80 if enhance and policy.retry else 100)*done/max(1,len(regions))),100,'Kiểm chứng lời hát · xử lý theo cụm')
    def restore(key,a,b):
        cached=load_stage(checkpoint,key,end/1000)
        if cached is not None and cached[1]==language and all(a<=round(r.start*1000)<round(r.end*1000)<=b for r in cached[0]): return cached[0]
        return None
    def decode(view,lo,hi,group):
        check(cancel); rows,_=model.transcribe(view,**lyrics_options(language,opts)); out={r:[] for r in group}
        for row in rows:
            check(cancel)
            for a,b in group:
                r=project_lyric_row(row,lo,a,b,(hi-lo)/1000)
                if r is not None and not digital_silence(stream,r.start,r.end): out[a,b].append(r)
        check(cancel); return out
    for a,b in regions:
        check(cancel)
        stage=f'lyrics-primary-{a}-{b}'
        cached=restore(stage,a,b)
        if cached is not None:
            primary[a,b]=cached; report['reused']+=1; done+=1; update(); continue
        if not np.any(_pcm(stream,a*16,b*16)):
            report['silent']+=1; done+=1; update(); continue
        pending.append((a,b))
    # All primary groups take priority over additional filtered decodes.
    groups=list(context_groups(pending,end,policy.group_gap_ms))
    if mode=='balanced' and budget.calls<budget.call_limit and any(budget.can_claim((hi-lo)/1000) for lo,hi,_ in groups) and needs_acoustic_ranking(groups,budget):
        groups=rank_evidence_groups(groups,stream,cancel,music=True)
    for lo,hi,group in groups:
        check(cancel)
        if not budget.claim((hi-lo)/1000):
            report['deferred']+=len(group); done+=len(group); update(); continue
        rows=decode(_pcm(stream,lo*16,hi*16),lo,hi,group)
        for a,b in group:
            primary[a,b]=rows[a,b]; save_stage(checkpoint,f'lyrics-primary-{a}-{b}',rows[a,b],language,end/1000)
            report['checked']+=1
        done+=len(group); update()
    for (a,b),projected in sorted(primary.items()):
        check(cancel); result.extend(timed_rows(projected,a,b))
    if enhance and policy.retry:
        # Use a separate progress phase without regressing the primary percentage.
        targets=residual_windows(list(primary),result,minimum=100)
        alternate=[]; alt_done=0
        def alt_update():
            if progress: progress(80+round(20*alt_done/max(1,len(targets))),100,'Kiểm chứng lời hát · lọc bổ sung')
        for a,b in targets:
            check(cancel)
            stage=f'lyrics-alt-{a}-{b}'; cached=restore(stage,a,b)
            if cached is not None:
                result.extend(timed_rows(cached,a,b)); alt_done+=1; alt_update(); continue
            if not np.any(_pcm(stream,a*16,b*16)):
                alt_done+=1; alt_update(); continue
            alternate.append((a,b))
        groups=list(context_groups(alternate,end,policy.group_gap_ms))
        if mode=='balanced' and budget.calls<budget.call_limit and any(budget.can_claim((hi-lo)/1000) for lo,hi,_ in groups) and needs_acoustic_ranking(groups,budget):
            groups=rank_evidence_groups(groups,stream,cancel,music=True)
        for lo,hi,group in groups:
            check(cancel)
            duration=(hi-lo)/1000
            if budget.calls>=budget.call_limit or budget.seconds+duration>budget.audio_limit+1e-9:
                report['alternate_deferred']+=len(group); alt_done+=len(group); alt_update(); continue
            context=_pcm(stream,lo*16,hi*16); view=speech_band_view(context)
            if not np.any(view) or np.array_equal(view,context):
                for a,b in group: save_stage(checkpoint,f'lyrics-alt-{a}-{b}',[],language,end/1000)
            elif budget.claim(duration):
                rows=decode(view,lo,hi,group); report['alternate_calls']+=1
                for a,b in group:
                    save_stage(checkpoint,f'lyrics-alt-{a}-{b}',rows[a,b],language,end/1000)
                    result.extend(timed_rows(rows[a,b],a,b))
            alt_done+=len(group); alt_update()
    remaining=residual_windows(regions,result,minimum=100)
    report.update(calls=budget.calls,audio_seconds=budget.seconds,elapsed_seconds=perf_counter()-started,remaining=len(remaining),remaining_ms=sum(b-a for a,b in remaining))
    if progress: progress(max(1,len(regions)),max(1,len(regions)),'Hoàn tất · nghe và duyệt lời hát')
    return DeepGapReview(sorted(result,key=lambda c:(c.start_ms,c.end_ms)),report)
