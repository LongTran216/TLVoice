"""Synthetic acoustic checkpoint benchmark: no real ASR model required."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as S
from unittest.mock import patch
import shutil
import wave
import numpy as np
from vnvoice import __version__, dialogue_recovery, region_asr, model_manager, decoded_audio_cache


def run():
    with TemporaryDirectory() as tmp:
        root=Path(tmp); source=root/'source.wav'; model=root/'model.bin'
        model.write_bytes(b'fixture')
        with wave.open(str(source),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''))
            f.writeframes((np.sin(np.arange(64000)*.07)*9000).astype('<i2').tobytes())
        calls=[]
        class Model:
            def __init__(self,*a): pass
            def close(self,**kw): pass
            def transcribe(self,x,**kw):
                calls.append(len(x))
                return iter([S(start=.1,end=.5,text='hello',words=[])]),S(language='en')
        def prepare(src,dst,**kw):
            shutil.copyfile(src,dst); return {'recovered':False}
        print(__version__)
        with patch.object(model_manager,'inspect_model',return_value={'ready':True,'path':str(model)}), patch.object(region_asr,'_LazyRegionModel',Model), patch.object(decoded_audio_cache,'prepare_audio',prepare):
            expected=None
            for i in range(3):
                before=len(calls)
                rows=dialogue_recovery.recognize_timeline_regions.__wrapped__(source,[(0,1000),(1000,2000),(2000,3000)],'en','small',checkpoint_dir=root/'cache')
                result=[(c.start_ms,c.end_ms,c.text) for c in rows]
                if expected is None: expected=result
                assert result==expected and len(result)==3
                print(f'run={i+1} rows={len(rows)} inference_calls={len(calls)-before}')
        print('total_inference_calls=',len(calls))

if __name__=='__main__': run()
