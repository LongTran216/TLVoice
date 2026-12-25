"""Stable IDs, bounded contextual translation and validated offline exchange."""
import hashlib, json, os, re, time
from .atomic_storage import write_json
from .contextual_translation import POLICY, speech_hint, context_rows, instructions, ContextHistory, source_key, context_blocks, line_context
from collections import OrderedDict
from dataclasses import replace
from pathlib import Path
from .gemini_adaptive import estimate, generation_options, MODEL_LIMITS
from .gemini_quota import limit


def fingerprint(cues):
    return hashlib.sha256(json.dumps([[c.start_ms,c.end_ms,c.text,c.speaker,c.x,c.y,c.karaoke] for c in cues], ensure_ascii=False).encode()).hexdigest()


def translation_source_digest(cues):
    """Only fields consumed by translation prompts, not presentation metadata."""
    return hashlib.sha256(json.dumps([[c.start_ms, c.end_ms, c.text, c.speaker] for c in cues],
                                    ensure_ascii=False).encode()).hexdigest()


def parse_rows(raw, allowed, *, partial=False):
    raw = raw.strip()
    if raw.startswith('```') and raw.endswith('```'):
        raw = raw.split('\n',1)[-1][:-3].strip()
    try: rows = json.loads(raw)
    except ValueError:
        if not partial: return {}
        # Qwen uses an object wrapper. Accept only a leading translations/lines
        # array, not arbitrary nested arrays or text preceding the JSON.
        wrapper = re.match(r'^\{\s*"(?:translations|lines)"\s*:\s*(?=\[)', raw)
        if wrapper: raw = raw[wrapper.end():]
        if not raw.startswith('['): return {}
        # Only complete objects in a truncated JSON array, never regex guesses.
        rows=[]; pos=1; decoder=json.JSONDecoder()
        while True:
            while pos<len(raw) and raw[pos].isspace():pos+=1
            try: row,end=decoder.raw_decode(raw,pos)
            except ValueError:break
            if not isinstance(row,dict):break
            while end<len(raw) and raw[end].isspace():end+=1
            if end<len(raw) and raw[end] not in ',]':break
            rows.append(row)
            if end>=len(raw) or raw[end]==']':break
            pos=end+1
    if isinstance(rows,dict): rows=rows.get('translations',rows.get('lines'))
    if not isinstance(rows,list): return {}
    found={}; duplicates=set(); seen=set()
    for row in rows:
        if not isinstance(row,dict): continue
        i=row.get('id'); t=row.get('text')
        if type(i) is not int or i not in allowed: continue
        if i in seen: duplicates.add(i)
        seen.add(i)
        if isinstance(t,str) and t.strip(): found[i]=t.strip()
    return {i:t for i,t in found.items() if i not in duplicates}


def export_bundle(cues,source,target,style,prompt,*,dubbing=False):
    blocks=context_blocks(cues)
    return {'source_digest':fingerprint(cues),'instructions':f'Dịch {source} sang {target}. {style}. {prompt}. {instructions(dubbing)} Giữ nguyên ID, không gộp/bỏ câu. Trả JSON object với source_digest giữ nguyên và translations là danh sách object id, text. Không thêm giải thích.', 'lines':[{'id':i,'text':c.text,'speaker':c.speaker,'duration_ms':c.end_ms-c.start_ms, **line_context(blocks,i), 'context_block':blocks[i], **(speech_hint(c,target) if dubbing else {})} for i,c in enumerate(cues)]}


def write_export_bundle(path, bundle):
    """Publish web exchange JSON without truncating a prior export on failure."""
    return write_json(path, bundle, indent=2, allow_nan=True)

def import_bundle(cues,raw):
    obj=json.loads(raw)
    if not isinstance(obj,dict) or obj.get('source_digest')!=fingerprint(cues): raise ValueError('Bản dịch không khớp phụ đề gốc.')
    rows=parse_rows(raw,set(range(len(cues))))
    if len(rows)!=len(cues) or not isinstance(obj.get('translations'),list) or len(obj['translations'])!=len(cues): raise ValueError('Thiếu, trùng hoặc sai ID bản dịch.')
    return [replace(c,text=rows[i]) for i,c in enumerate(cues)]


def trim_context(content, cues, ids, system, ib):
    """Trim optional context, preserving exact same-speaker examples until last."""
    # Context is optional; trim it before splitting requested lines.
    # Keep exact recurring examples longer than distant generic context.
    # Estimate the same compact serialization that is actually sent.
    requested_keys = {source_key(cues[i]) for i in ids if cues[i].speaker}
    def over_budget():
        return estimate(system)+estimate(json.dumps(content,ensure_ascii=False,separators=(',',':')))+512 > ib*.9
    for field in ('speaker_examples','context_after','context_before','context_between','speaker_examples'):
        while content[field] and over_budget():
            if field == 'speaker_examples' and any(content[f] for f in ('context_after','context_before','context_between')):
                # Exact matching uses the original source, not a truncated payload.
                generic = [j for j,r in enumerate(content[field]) if r.get('prior_block')]
                if not generic:
                    generic = [j for j,r in enumerate(content[field]) if source_key(cues[r['id']]) not in requested_keys]
                if not generic: break
                content[field].pop(generic[-1])
            else:
                content[field].pop(0 if field=='context_before' else -1)
    return over_budget()


def translate(cues,source,target,key,model,preset,prompt,batch_size,progress,cancel,generate,presets,*,strategy="auto",reuse_completed=False, backend="gemini", model_identity=None, validate_identity=None, local_label="Qwen offline", single_segment_prompt=None):
    if strategy not in ('auto','full','batch'): raise ValueError('Phương thức dịch không hợp lệ')
    if not target.strip(): raise ValueError('Chưa chọn ngôn ngữ đích')
    if not cues: return []
    if backend not in ('gemini','local'): raise ValueError('Bộ dịch không hợp lệ')
    # Snapshot for both backends before hashing or calling progress/provider.
    cues = tuple(replace(c) for c in cues)
    local = backend == 'local'
    label = local_label if local else 'Gemini'
    # Only verified, context-free, one-row local providers may opt into this
    # path. Never apply exact-prompt reuse to contextual Qwen/Gemini.
    single = single_segment_prompt is not None
    if single and (not local or not model_identity or not callable(validate_identity) or strategy != 'batch' or batch_size != 1):
        raise ValueError('Single-segment mode requires a verified local provider and batch size 1.')
    if not local and not key.strip(): raise ValueError('Thiếu Gemini API key')
    cache_enabled = not local or bool(model_identity)
    root=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.cache')/'VNVoice'/('local_translation_checkpoints' if local else 'gemini_checkpoints')
    identity_fields=[POLICY,translation_source_digest(cues) if local else fingerprint(cues),source,target,model,preset,presets.get(preset,presets['film']),prompt]
    if local: identity_fields.extend(['rc1035-local-v2',model_identity])
    digest=hashlib.sha256(json.dumps(identity_fields,ensure_ascii=False).encode()).hexdigest()
    path=root/(digest+'.json'); done={}; restored_complete=False
    try:
        saved=json.loads(path.read_text(encoding='utf-8')) if cache_enabled else {}
        if saved.get('digest')==digest and (not saved.get('completed') or (reuse_completed and time.time()-path.stat().st_mtime <= 7*86400)):
            done=parse_rows(json.dumps(saved['translations']),set(range(len(cues))))
            restored_complete=bool(saved.get('completed') and len(done)==len(cues))
    except (OSError,ValueError,TypeError,KeyError,AttributeError): pass
    def save(completed=False):
        # Preserve valid partial rows even if cancellation arrived during the request.
        if completed: check()
        if validate_identity is not None: validate_identity()
        if not cache_enabled: return
        write_json(path, {'digest':digest,'completed':completed,
                          'translations':[{'id':i,'text':t} for i,t in sorted(done.items())]},
                   create_parent=True)
    def check():
        if cancel is not None and cancel.is_set(): raise InterruptedError(f'Đã hủy dịch {label}.' + (' Chạy lại để tiếp tục.' if cache_enabled else ''))
    limits=MODEL_LIMITS.get(model,{})
    ib=min(limits.get('input') or 32768,limit('TPM') or 65536,65536)
    ob=min(limits.get('output') or 16384,32768)
    if local: ib,ob=5000,2500
    cap=max(1,min(150,int(batch_size))) if batch_size else (80 if strategy=='batch' else len(cues))
    if local: cap=min(cap,12)
    dubbing = preset == 'dubbing'
    system=f'Dịch {source} sang {target}. {presets.get(preset,presets["film"])}. {prompt[:4000]}. Giữ nghĩa, nhất quán tên và xưng hô; thời lượng chỉ tham khảo. Trả JSON array object id, text; giữ ID toàn cục, không thêm/gộp/bỏ câu. Ngữ cảnh chỉ tham khảo. {instructions(dubbing)}'
    if local:
        system=system.replace('Trả JSON array object id, text;', 'Trả duy nhất JSON object chứa translations là array object id, text;')
    history_index = None
    # Bounded, task-local reuse; not a persistent cross-project dictionary.
    # Even with identical prompts, contextual variation can be legitimate.
    # Require same explicit speaker and timing block, and opt-in reuse.
    memory = OrderedDict()
    memory_blocks = context_blocks(cues) if single and reuse_completed else None

    def memory_key(i):
        if memory_blocks is None: return None
        from .contextual_translation import speaker_id
        c = cues[i]
        if not speaker_id(c) or len(c.text) > 4096 or len(c.speaker) > 256:
            return None
        return memory_blocks[i], c.speaker, c.text

    def remember(i):
        k = memory_key(i)
        if k is None: return
        from .translation_quality import audit_translation
        text = done[i]
        c = cues[i]
        valid = len(text) <= 4096 and not audit_translation([c], [replace(c,text=text)], source, target)
        # Conflicting or flagged observations block reuse while retained.
        if not valid or (k in memory and memory[k] != text):
            memory[k] = None
        else:
            memory[k] = text
        memory.move_to_end(k)
        if len(memory) > 128: memory.popitem(last=False)

    def request_one(ids):
        nonlocal history_index
        check()
        if single:
            i = ids[0]
            if i in done:
                remember(i)
                return
            k = memory_key(i)
            if k is not None and memory.get(k) is not None:
                if validate_identity is not None: validate_identity()
                check()
                done[i] = memory[k]
                memory.move_to_end(k)
                save()
                if progress:progress(len(done),len(cues),f'Tái sử dụng {label}')
                check()
                return
            # Budget the actual model prompt rather than unused contextual
            # JSON, speaker examples, and Qwen system instructions.
            if estimate(single_segment_prompt(source,target,cues[i].text))+512 > ib*.9:
                raise RuntimeError('Nội dung vượt ngân sách ước tính của model; chọn model hoặc hạn mức phù hợp.')
            content = {'lines':[{'id':i,'text':cues[i].text}]}
        else:
            ids=[i for i in ids if i not in done]
            if not ids:return
            if history_index is None:
                history_index = ContextHistory(cues)
            blocks = history_index.blocks
            context = context_rows(cues, ids, done, history_index=history_index)
            mixed = len({blocks[i] for i in ids}) > 1 or any('context_block' in r for rows in context.values() for r in rows)
            content={'lines':[{'id':i,'text':cues[i].text,'speaker':cues[i].speaker,'duration_ms':cues[i].end_ms-cues[i].start_ms, **line_context(blocks,i,ids[j-1] if j else None), **({'context_block':blocks[i]} if mixed else {}), **(speech_hint(cues[i],target) if dubbing else {})} for j,i in enumerate(ids)], **context}
            if trim_context(content, cues, ids, system, ib):
                if strategy=='full' or len(ids)==1:
                    raise RuntimeError('Nội dung vượt ngân sách ước tính của model; chọn model hoặc hạn mức phù hợp.')
                mid=len(ids)//2
                return [ids[:mid], ids[mid:]]
        payload={'systemInstruction':{'parts':[{'text':system}]},'contents':[{'role':'user','parts':[{'text':json.dumps(content,ensure_ascii=False,separators=(',',':'))}]}],'generationConfig':{'temperature':0.2,'responseMimeType':'application/json','responseSchema':{'type':'ARRAY','items':{'type':'OBJECT','properties':{'id':{'type':'INTEGER'},'text':{'type':'STRING'}},'required':['id','text']}}}}
        payload['generationConfig'].update(generation_options(model,ob))
        try:
            result=generate(payload,key,model)
            valid=parse_rows(result,set(ids))
        except RuntimeError as exc:
            if 'MAX_TOKENS' not in str(exc): raise
            valid=parse_rows(getattr(exc,'partial',''),set(ids),partial=True)
        if valid:
            done.update(valid); save()
            if single: remember(ids[0])
            if progress:progress(len(done),len(cues),f'Dịch {label}')
        check()
        missing=[i for i in ids if i not in done]
        if not missing:return
        if len(ids)==1:raise RuntimeError(f'Lỗi dịch tại câu {ids[0]+1}: thiếu ID hoặc nội dung hợp lệ.')
        if valid and len(missing)<len(ids):
            return [missing]
        else:
            mid=max(1,len(missing)//2)
            return [missing[:mid],missing[mid:]]
    def request(ids):
        # Preserve left-to-right context without recursive stack growth when
        # a provider returns one valid row at a time.
        pending = [ids]
        while pending:
            children = request_one(pending.pop())
            if children:
                pending.extend(reversed(children))
    check()
    if done:
        if validate_identity is not None: validate_identity()
        if progress: progress(len(done),len(cues),f'Khôi phục checkpoint dịch {label}')
        check()
    i=0
    while i<len(cues) and len(done)<len(cues):
        check()
        if single:
            request([i]); i += 1
            continue
        j=i; inp=estimate(system)+2200; out=0
        while j<len(cues) and j-i<cap:
            # Resumed rows do not consume request token budget. Preserve original
            # batch boundaries for explicit batch sizes and full-mode semantics.
            n=estimate(cues[j].text)+estimate(cues[j].speaker)+55; o=estimate(cues[j].text)*3+35
            if j in done: n=o=0
            if j>i and (inp+n>ib*.75 or out+o>ob*.75):break
            inp+=n;out+=o;j+=1
        if strategy=='full' and i==0 and j<len(cues):
            raise RuntimeError('Toàn bộ nội dung vượt ngân sách ước tính của model. Chọn Tự động hoặc Phân lô.')
        request(list(range(i,j)));i=j
    check()
    result=[replace(c,text=done[i]) for i,c in enumerate(cues)]
    if progress:progress(len(cues),len(cues),f'Dịch {label}')
    check()
    if validate_identity is not None: validate_identity()
    if reuse_completed:
        # Reading an old completed translation must not renew its TTL.
        if not restored_complete: save(completed=True)
    elif cache_enabled:
        try: path.unlink(missing_ok=True)
        except OSError: pass
    return result


def import_timed(cues, translated, *, ass=False):
    """Accept only unique matching boundaries; use local cue metadata, not imported style."""
    def key(c):
        if ass:
            return ((c.start_ms+9)//10*10, c.end_ms//10*10)
        return (c.start_ms,c.end_ms)
    expected=[key(c) for c in cues]
    if len(set(expected))!=len(expected) or any(a>=b for a,b in expected):
        raise ValueError('Timecode nguồn trùng hoặc quá ngắn; dùng JSON có ID thay thế.')
    if len(translated)!=len(cues): raise ValueError('Số dòng bản dịch không khớp.')
    incoming={(c.start_ms,c.end_ms):c.text for c in translated}
    if len(incoming)!=len(translated) or set(incoming)!=set(expected) or any(not t.strip() for t in incoming.values()):
        raise ValueError('Timecode hoặc nội dung bản dịch không khớp. Không ghi đè phụ đề.')
    return [replace(c,text=incoming[k]) for c,k in zip(cues,expected)]


def migrated_locks(source, translated, locks):
    """Carry only confirmed, unique locks across text-only translation."""
    from .speaker_director_pro import cue_keys
    from .speech_timing import locked_rows, edit_locks
    from dataclasses import replace
    if len(source)!=len(translated) or any(replace(a,text=b.text)!=b for a,b in zip(source,translated)):
        raise ValueError('Không thể chuyển khóa: metadata phụ đề đã thay đổi.')
    labels=[c.speaker for c in source]
    old_keys=cue_keys(source); new_keys=cue_keys(translated)
    active=locked_rows(old_keys,labels,locks)
    result=edit_locks(new_keys,labels,locks,active,True)
    # New keys that are duplicates cannot be locked reliably. Preserve old entries.
    return result, len(active-locked_rows(new_keys,labels,result))
