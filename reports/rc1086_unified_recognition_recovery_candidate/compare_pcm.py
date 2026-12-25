"""Paired PCM validation microbenchmark; no speech recognition model."""
import argparse, importlib.util, json, sys, tempfile, wave
from pathlib import Path
from types import SimpleNamespace as S
from time import perf_counter
from unittest.mock import patch
p=argparse.ArgumentParser()
p.add_argument('--baseline',required=True,type=Path)
args=p.parse_args()
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
from vnvoice.multi_evidence_recognition import supported_core_text
spec=importlib.util.spec_from_file_location('vnvoice._baseline_multi_evidence',args.baseline/'src/vnvoice/multi_evidence_recognition.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
results={}
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'test.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*16000*20)
    words=[S(start=i/5,end=(i+1)/5,word='word ',probability=.9) for i in range(100)]
    row=S(start=0,end=20,text=' '.join(['word']*100),words=words)
    for label,method in [('baseline',old.supported_core_text),('candidate',supported_core_text)]:
        with patch.object(wave.Wave_read,'readframes',autospec=True,side_effect=wave.Wave_read.readframes) as read:
            result=method(path,[row],0,20000)
            calls=read.call_count
        start=perf_counter()
        for _ in range(100): assert method(path,[row],0,20000)==row.text
        results[label]=dict(readframes_calls=calls,seconds_100_repetitions=round(perf_counter()-start,6),text_matches=result==row.text)
    real=root/'tests/media/rc52/narration.wav'
    row=S(start=.5,end=.96,text='Wait here.',words=[S(start=.5,end=.7,word='Wait',probability=.9),S(start=.7,end=.96,word=' here.',probability=.9)])
    results['real_wav_scripted_word_intervals']=dict(baseline=old.supported_core_text(real,[row],500,960),candidate=supported_core_text(real,[row],500,960))
print(json.dumps(results,indent=2))
