"""Presentation-only wrapping, with measured widths and bounded dynamic programming."""
from functools import lru_cache

def wrap_caption(text, measure, width, max_lines=2, mode='smart', punctuation=True):
    text = text.replace('\r\n','\n').replace('\r','\n')
    if mode == 'keep' or '\n' in text or not text.strip(): return text
    words = text.split()
    if len(words)<2: return text
    measure = lru_cache(maxsize=4096)(measure)
    width=max(1,width); n=len(words)
    if n>250: return text  # pathological input: leave intact for renderer
    kmax=min(n,max(1,min(4,max_lines)))
    if mode=='one': return text
    if mode=='balance2': kmax=min(n,2)
    if mode=='balance3': kmax=min(n,3)
    if mode=='smart' and measure(text)<=width: return text
    preferred={'balance2':2,'balance3':3}.get(mode)
    best=(float('inf'),[text])
    for k in range(1,kmax+1):
        ideal=measure(text)/k
        dp={0:(0,[])}
        for j in range(k):
            nxt={}
            for a,(cost,lines) in dp.items():
                for b in range(a+1,n-(k-j-1)+1):
                    if j==k-1 and b!=n: continue
                    line=' '.join(words[a:b]); w=measure(line)
                    c=cost+100*(max(0,w-width)/width)**2+((w-ideal)/width)**2
                    if b<n and punctuation and line[-1] not in ',.!?;:，。！？；：': c+=.08
                    if k>1 and b==n and b-a==1: c+=.35
                    if b not in nxt or c<nxt[b][0]: nxt[b]=(c,lines+[line])
            dp=nxt
        if n in dp:
            cost,lines=dp[n]; cost+=.12*k if preferred is None else .4*abs(k-preferred)
            if cost<best[0]: best=(cost,lines)
    return '\n'.join(best[1])
