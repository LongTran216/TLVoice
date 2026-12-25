"""Synthetic PCM and real cluster refinement, fake embeddings; not a DER benchmark."""
import json
import tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from vnvoice.speaker_refinement import refine, sample_regions


def run_case(kind, folder):
    turns=[]; mono=np.zeros(12*2200*16,dtype=np.float32)
    for i in range(12):
        a=i*2200; b=a+2000
        turns.append([a,b,f'Speaker {i%2+1}',None]); mono[a*16:b*16]=.05+i*.01
    primary=sample_regions(turns,16000,len(mono))
    for k,(a,b) in enumerate(primary['Speaker 1']):
        if kind=='duplicate': mono[a:b]=.031
        if kind=='silence': mono[a:b]=0
        if kind=='clipping': mono[a:b]=1
        if kind=='cross':
            x,y=primary['Speaker 2'][k]; mono[a:b]=mono[x:y]
    wav=folder/(kind+'.wav'); sf.write(wav,mono,16000,subtype='PCM_16')
    mono,rate=sf.read(wav,dtype='float32'); calls=[]
    def extract(x): calls.append(float(x.mean())); return [1,0]
    result,merged=refine(turns,mono,rate,extract)
    return dict(case=kind,merged=merged,embedding_calls=len(calls),timing_preserved=[r[:2] for r in result]==[r[:2] for r in turns])

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps([run_case(k,Path(tmp)) for k in ('none','duplicate','silence','clipping','cross')],indent=2))
