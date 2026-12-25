"""Conservative token planning and model discovery; no credentials persisted."""
import json, re, math, time
from urllib.error import HTTPError, URLError
from urllib.request import Request
from .secure_http import urlopen
from urllib.parse import urlencode

BASE='https://generativelanguage.googleapis.com/v1beta/models'

def discover_models(key):
    if not key.strip(): raise ValueError('Thiếu Gemini API key')
    models=[]; page=''; seen=set()
    while True:
        url=BASE+('?' + urlencode({'pageToken':page}) if page else '')
        for attempt in range(4):
            try:
                with urlopen(Request(url,headers={'x-goog-api-key':key.strip()}),timeout=45) as r:
                    data=json.load(r)
                break
            except HTTPError as exc:
                if exc.code not in (429,500,502,503,504) or attempt == 3:
                    raise RuntimeError(f'Gemini: không tải được danh sách model (HTTP {exc.code}). Danh sách hiện tại được giữ nguyên.') from exc
                delay=5*2**attempt
                try: delay=max(delay,float(exc.headers.get('Retry-After',0)))
                except (AttributeError,ValueError,TypeError): pass
                if delay>120: raise RuntimeError('Gemini yêu cầu chờ lâu; hãy cập nhật model sau.') from exc
                time.sleep(delay)
            except (URLError, TimeoutError, ConnectionError, OSError) as exc:
                if attempt == 3:
                    raise RuntimeError('Gemini: hết thời gian chờ tải model. Danh sách hiện tại được giữ nguyên.') from exc
                time.sleep(5*2**attempt)
        for m in data.get('models',[]):
            name=m.get('name','').removeprefix('models/')
            if name.startswith('gemini-') and 'generateContent' in m.get('supportedGenerationMethods',[]) and not any(x in name for x in ('image','tts','audio','live','robotics','embedding')):
                models.append(dict(name=name,input=m.get('inputTokenLimit'),output=m.get('outputTokenLimit')))
        page=data.get('nextPageToken','')
        if not page:
            if not models: raise RuntimeError('Gemini không trả model văn bản khả dụng.')
            MODEL_LIMITS.update({m["name"]:m for m in models})
            return models
        if page in seen: raise RuntimeError('Gemini trả trang model lặp')
        seen.add(page)

def estimate(text):
    # Conservative heuristic, not the provider tokenizer.
    return max(1,math.ceil(len(text.encode('utf-8'))/2))

def plan(cues, start, cap=150, input_budget=8192, output_budget=16384, overhead=1800):
    used=overhead; out=0; end=start
    while end<len(cues) and end-start<cap:
        c=cues[end]; n=estimate(c.text)+estimate(str(getattr(c,'speaker','')))+24
        o=math.ceil(estimate(c.text)*2.5)+24
        if end>start and (used+n>input_budget*.8 or out+o>output_budget*.8): break
        used+=n; out+=o; end+=1
    return end

def generation_options(model, output=16384):
    config={'maxOutputTokens':output}
    if re.match(r'gemini-2\.5-flash',model): config['thinkingConfig']={'thinkingBudget':0}
    elif re.match(r'gemini-3(?:[.-])',model) and 'flash' in model: config['thinkingConfig']={'thinkingLevel':'minimal'}
    return config

# Discovery metadata is retained in memory for the current session.
MODEL_LIMITS = {}

def count_tokens(payload, key, model):
    """Count the actual generation request; fall back locally on unsupported API."""
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,100}',model): raise ValueError('Tên model Gemini không hợp lệ')
    body={'generateContentRequest':dict(payload,model='models/'+model)}
    req=Request(BASE+'/'+model+':countTokens',data=json.dumps(body,ensure_ascii=False).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key.strip()})
    with urlopen(req,timeout=30) as r:
        n=json.load(r).get('totalTokens')
    if not isinstance(n,int) or n<1: raise ValueError('Gemini countTokens không hợp lệ')
    return n
