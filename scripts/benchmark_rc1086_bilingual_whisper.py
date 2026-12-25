"""Local-only paired Whisper test with real-language reference recordings.
Uses controlled continuous tonal + random noise; never labels it a film.
"""
import argparse,json,os,time,wave
from pathlib import Path
from benchmark_rc1086_bilingual_independent import make_case,write_wav,read_wav,score,sha
from vnvoice.contextual_denoise import attenuate
from vnvoice.dialogue_recovery import _pcm
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--limit',type=int,default=12);p.add_argument('--language',choices=('vi','zh','both'),default='both');a=p.parse_args()
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1')
    from faster_whisper import WhisperModel
    model=WhisperModel(str(a.model),device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    records=json.loads(a.manifest.read_text());a.work.mkdir(parents=True,exist_ok=True)
    report=dict(schema=1,route='controlled known background; no VAD/native ONNX; not production routing',model={n:sha(a.model/n) for n in ('model.bin','tokenizer.json','config.json','vocabulary.txt')},manifest_sha256=sha(a.manifest),cases=[])
    for lang in (('vi','zh') if a.language=='both' else (a.language,)):
        for row in [r for r in records if r['lang']==lang][:a.limit]:
            path=a.manifest.parent/row['wav'];assert sha(path)==row['sha256']
            x=read_wav(path)
            if not 200<=len(x)//16<=25000:continue
            for mode in ('clean','noise'):
                y,start,end=make_case(x,mode,row['index']);w=a.work/f'{lang}_{row["index"]}_{mode}.wav';write_wav(w,y)
                with wave.open(str(w),'rb') as f:
                    raw=_pcm(f,start*16,end*16);t=time.perf_counter()
                    # This experiment uses known constructed background flanks,
                    # NOT a VAD or independent-client inference. It measures
                    # DSP potential and is not a production-route benchmark.
                    if mode=='noise':
                        left=_pcm(f,(start-400)*16,start*16);right=_pcm(f,end*16,(end+400)*16)
                        processed=attenuate(raw,left,right);route='known_background_dsp'
                    else:processed,route=raw,'raw'
                    extra=time.perf_counter()-t
                record=dict(lang=lang,index=row['index'],source_sha256=row['sha256'],audio_sha256=sha(w),reference=row['text'],seconds=len(raw)/16000,mode=mode,route=route,preprocess_seconds=extra)
                for name,view in [('raw',raw),('adaptive',processed)]:
                    if name=='adaptive' and route=='raw':
                        record[name]=dict(record['raw'],reused=True);continue
                    t=time.perf_counter()
                    rows,_=model.transcribe(view,language=lang,beam_size=3,vad_filter=False,condition_on_previous_text=False,word_timestamps=True,temperature=0.)
                    rows=list(rows);text=' '.join(r.text.strip() for r in rows)
                    record[name]=dict(hyp=text,elapsed=time.perf_counter()-t,**score(row['text'],text,lang),segments=[dict(start=r.start,end=r.end,text=r.text) for r in rows])
                report['cases'].append(record)
                print(lang,row['index'],mode,route,record['raw']['ce'],record['adaptive']['ce'],flush=True)
                a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
