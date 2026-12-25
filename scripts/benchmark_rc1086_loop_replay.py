"""Replay archived real-model hypotheses. No inference, no model, no network.

The abstention penalty is the entire reference length. Report both error
totals and coverage; cannot be interpreted as improved speech recognition.
"""
import argparse,json,re,unicodedata,time
from pathlib import Path
from vnvoice.recognition_loop_guard import loop_evidence

def chars(t):
    return ''.join(c for c in unicodedata.normalize('NFKC',t).casefold() if c.isalnum() or unicodedata.category(c).startswith('M'))
def words(t):
    return re.findall(r'\w+',unicodedata.normalize('NFKC',t).casefold())
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    rows=[];started=time.perf_counter()
    for lang in ('vi','zh'):
        data=json.loads((a.input/f'{lang}_dsp.json').read_text())
        for mode in ('clean','noise'):
            for view in ('raw','adaptive'):
                if mode=='clean' and view=='adaptive':continue
                results=[]
                for c in data['cases']:
                    if c['mode']!=mode:continue
                    r=c[view]; e=loop_evidence(r['hyp'])
                    assert len(chars(c['reference']))==r['cn']
                    if lang=='vi':assert len(words(c['reference']))==r['wn']
                    results.append(dict(index=c['index'],loop=e,chars=r['cn'],original_ce=r['ce'],deferred_ce=r['cn'] if e else r['ce'],words=r.get('wn'),original_we=r.get('we'),deferred_we=r.get('wn') if e else r.get('we')))
                def total(k):return sum(r[k] for r in results if r[k] is not None)
                rows.append(dict(language=lang,mode=mode,view=view,cases=len(results),pending=sum(r['loop'] is not None for r in results),reference_chars=total('chars'),original_char_errors=total('original_ce'),abstention_char_errors=total('deferred_ce'),reference_words=total('words') if lang=='vi' else None,original_word_errors=total('original_we') if lang=='vi' else None,abstention_word_errors=total('deferred_we') if lang=='vi' else None,details=results))
    result=dict(scope='archived full-window hypotheses; proposal abstention replay; tuning on same dataset, not holdout or production ASR',rows=rows,seconds=time.perf_counter()-started)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    for row in rows:print({k:v for k,v in row.items() if k!='details'})
if __name__=='__main__':main()
