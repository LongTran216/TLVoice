"""Bounded alternate decoding for review; never modifies accepted cues."""
from .recovery_content_audit import content_identity, confidence
from .speech_first import check
from .dialogue_recovery import _pcm
from .asr_word_evidence import finite_number


def _possibly_overlaps(row, origin, target_lo, target_hi):
    """Rejected rows are not negative evidence; ignore only proven disjoint rows."""
    bounds=[(getattr(row, "start", None), getattr(row, "end", None))]
    words=getattr(row, "words", None)
    if words is not None and not isinstance(words, (list, tuple)):
        return True
    bounds.extend((getattr(w, "start", None), getattr(w, "end", None)) for w in (words or []))
    if not all(finite_number(a) and finite_number(b) and 0<=a<b for a,b in bounds):
        return True
    # Use unrounded bounds: even a sub-ms intersection is uncertain.
    return any(origin+a*1000<target_hi and origin+b*1000>target_lo for a,b in bounds)


def _native_boundary_crossing(row, origin, lo, hi):
    """Do not let millisecond rounding hide a word crossing a target edge."""
    words=getattr(row, 'words', None) or []
    if not isinstance(words, (list, tuple)):
        return True
    for w in words:
        a,b=getattr(w,'start',None),getattr(w,'end',None)
        if not (finite_number(a) and finite_number(b)):
            return True
        a,b=origin+a*1000,origin+b*1000
        # Tolerate floating point arithmetic noise, not sub-ms speech.
        eps=1e-7
        if a<lo-eps and b>lo+eps or a<hi-eps and b>hi+eps:
            return True
    return False


def verify_conflicts(model, stream, conflicts, cues, language, budget, cancel=None, *, checkpoint=None):
    from .deep_gap_recovery import project_row, cacheable_context_rows
    from .asr_checkpoint import load_stage, save_stage
    from .verified_strategy_memory import valid_scope, digest
    from hashlib import sha256
    from importlib.metadata import version, PackageNotFoundError
    try: runtime=version("ctranslate2")
    except PackageNotFoundError: runtime="unknown"
    checkpoint = checkpoint if valid_scope(checkpoint) else None
    report = dict(calls=0, audio_ms=0, examples=[], deferred=0,
                  method='raw_greedy_review', independent=False, cache_hits=0,
                  priority_policy='feasible_distinct_alternatives_then_cost', review_actions={}, memory_hits=0, containing_hits=0, replacement_proposals=[])
    # One invocation has a fixed stream, model and decoding configuration.
    # Retain only bounded, validated results, never the audio buffer.
    memory={}
    # Only examine conflicts whose kept hypothesis actually survived projection.
    kept={(c.start_ms,c.end_ms,content_identity(c.text)) for c in cues}
    groups={}
    for a,b,c,d,x,y in sorted(conflicts):
        if (a,b,content_identity(x)) in kept:
            groups.setdefault((a,b,x),set()).add((c,d,y))
    end=stream.getnframes()//16
    # Rank by distinct competing texts, then shorter context, then time.
    # This is a review-priority heuristic, not an acoustic confidence score.
    def priority(item):
        (a,b,x), alternatives=item
        lo=max(0,min([a]+[c for c,d,y in alternatives])-600)
        hi=min(end,max([b]+[d for c,d,y in alternatives])+600)
        distinct=len({content_identity(y) for c,d,y in alternatives})
        feasible=0<hi-lo<=5000 and budget.can_claim((hi-lo)/1000)
        return (not feasible,-distinct,hi-lo,a,b,x)
    # One bounded extra decode; leave all other conflicts for review.
    for (a,b,x), alternatives in sorted(groups.items(),key=priority):
        check(cancel)
        lo=max(0,min([a]+[c for c,d,y in alternatives])-600)
        hi=min(end,max([b]+[d for c,d,y in alternatives])+600)
        if not 0<hi-lo<=5000:
            report['deferred']+=1; continue
        duration=(hi-lo)/1000
        stage=None
        cached=None
        source='decode'
        key=(lo,hi)
        origin_lo,origin_hi=key
        try:
            # Only reuse a context that contains the entire requested padded
            # window. Prefer exact matches, then the smallest containing window.
            # A containing decode is review evidence, not an equivalent decode.
            matches=[k for k in memory if k[0]<=lo and hi<=k[1]]
            replay_key=min(matches,key=lambda k:(k[1]-k[0],k)) if matches else None
            if replay_key is not None:
                if report['cache_hits']+report['memory_hits']>=8:
                    report['deferred']+=1; continue
                rows=memory[replay_key]
                origin_lo,origin_hi=replay_key
                report['memory_hits']+=1
                source='memory' if replay_key==key else 'memory_containing'
                if replay_key!=key: report['containing_hits']+=1
            else:
                can_decode=not report['calls'] and budget.can_claim(duration)
                can_replay=checkpoint is not None and report['cache_hits']+report['memory_hits']<8
                if not can_decode and not can_replay:
                    report['deferred']+=1; continue
                audio=_pcm(stream,lo*16,hi*16)
                check(cancel)
                if not audio.any():
                    report['deferred']+=1; continue
                if can_replay:
                    stage='conflict-review-'+digest(['raw-greedy-v1',lo,hi,language,runtime,sha256(audio.tobytes()).hexdigest()])
                    cached=load_stage(checkpoint,stage,duration)
                    if cached is not None and (cached[1]!=language or not cacheable_context_rows(cached[0],duration)):
                        cached=None
                if cached is not None:
                    rows=cached[0]
                    report['cache_hits']+=1
                    source='checkpoint'
                else:
                    if report['calls'] or not budget.claim(duration):
                        report['deferred']+=1; continue
                    report['calls']+=1; report['audio_ms']+=hi-lo
                    rows,_=model.transcribe(audio,language=None if language=='auto' else language,
                        beam_size=1,patience=1.,vad_filter=False,word_timestamps=True,
                        temperature=0.,condition_on_previous_text=False,
                        no_speech_threshold=.8,hallucination_silence_threshold=None)
                    materialized=[]
                    for row in rows:
                        check(cancel); materialized.append(row)
                    check(cancel)
                    rows=materialized
                    if stage and rows and cacheable_context_rows(rows,duration):
                        save_stage(checkpoint,stage,rows,language,duration)
                if rows and cacheable_context_rows(rows,duration) and len(memory)<9:
                    memory[key]=rows
            observed=set()
            projected=set()
            rejected_overlap=0
            target_lo=min([a]+[c for c,d,y in alternatives])
            target_hi=max([b]+[d for c,d,y in alternatives])
            for row in rows:
                check(cancel)
                p=project_row(row,origin_lo,target_lo,target_hi,(origin_hi-origin_lo)/1000)
                if p is not None and not _native_boundary_crossing(row,origin_lo,target_lo,target_hi):
                    identity=(round(p.start*1000),round(p.end*1000),content_identity(p.text))
                    projected.add(identity)
                    score=confidence(p)
                    if score is not None and score>=.90:
                        observed.add(identity)
                elif _possibly_overlaps(row,origin_lo,target_lo,target_hi):
                    rejected_overlap+=1
            check(cancel)
        except InterruptedError:
            raise
        except Exception as exc:
            check(cancel)
            report['examples'].append(dict(start_ms=a,end_ms=b,status='decode_error',
                kept_text=x,matched_text=None,error_type=type(exc).__name__))
            continue
        # Exact time and content support only; shifted or ambiguous results
        # remain inconclusive. Same model is not independent evidence.
        matching=sorted({(t[0],t[1],content_identity(t[2])) for t in [(a,b,x),*sorted(alternatives)]} & observed)
        status='inconclusive'
        if not rejected_overlap and len(projected)==1 and len(observed)==1 and len(matching)==1:
            status='supports_kept' if matching[0]==(a,b,content_identity(x)) else 'supports_alternative'
        action='listen_compare'
        if status=='supports_alternative':
            action='review_alternative_exact' if matching[0][:2]==(a,b) else 'review_alternative_shifted'
        elif status=='supports_kept':
            action='review_kept_supported'
        # Expose the original alternative spelling, not a normalized surrogate.
        # This is a review proposal only; no mutation of accepted cues.
        if action=='review_alternative_exact':
            originals={y for c,d,y in alternatives if (c,d,content_identity(y))==matching[0]}
            if len(originals)==1:
                report['replacement_proposals'].append(dict(start_ms=a,end_ms=b,
                    expected_text=x,replacement_text=next(iter(originals)),
                    requires_review=True,source=source))
        report['review_actions'][action]=report['review_actions'].get(action,0)+1
        report['examples'].append(dict(start_ms=a,end_ms=b,status=status,
            kept_text=x,matched_text=matching[0][2] if status!='inconclusive' else None,
            matched_start_ms=matching[0][0] if status!='inconclusive' else None,
            matched_end_ms=matching[0][1] if status!='inconclusive' else None,
            action=action, source=source, rejected_overlap_rows=rejected_overlap))
    return report
