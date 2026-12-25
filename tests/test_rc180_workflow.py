import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from vnvoice.decoded_audio_cache import prepare_audio
from test_rc80_cache import setup


def test_invalid_pcm_metadata_recovers(setup):
    src,out,cache,calls,_=setup
    prepare_audio(src,out,checkpoint_dir=cache)
    entry=next(cache.rglob('*.zip'))
    with zipfile.ZipFile(entry) as z: wav=z.read('audio.wav')
    with zipfile.ZipFile(entry,'w') as z:
        z.writestr('audio.wav',wav); z.writestr('meta.json','[]')
    prepare_audio(src,out,checkpoint_dir=cache)
    assert len(calls)==2
    assert prepare_audio(src,out,checkpoint_dir=cache)['cache_hit']


def test_pcm_process_single_flight(tmp_path):
    (tmp_path/'source').write_bytes(b'source')
    (tmp_path/'exe').write_bytes(b'exe')
    script='''
import sys,time,wave
from pathlib import Path
from vnvoice import asr_runtime,runtime_diagnostics
from vnvoice.decoded_audio_cache import prepare_audio
p=Path(sys.argv[1]); runtime_diagnostics.require_executable=lambda n:str(p/'exe')
def decode(source,target,cancel=None):
    with (p/'calls').open('a') as f: f.write('decode\\n')
    time.sleep(.8)
    with wave.open(str(target),'wb') as w:
        w.setparams((1,2,16000,0,'NONE',''));w.writeframes(bytes(32000))
    return dict(recovered=False,duration_seconds=1)
asr_runtime.extract_audio=decode
prepare_audio(p/'source',p/(sys.argv[2]+'.wav'),checkpoint_dir=p/'cache')
'''
    # pytest's pythonpath setting only affects the parent interpreter.
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, (str(root/'src'), str(root), os.environ.get('PYTHONPATH')))))
    ps=[subprocess.Popen([sys.executable,'-c',script,str(tmp_path),str(i)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env) for i in range(2)]
    try:
        for p in ps:
            out,err=p.communicate(timeout=20); assert p.returncode==0,(out,err)
        assert (tmp_path/'calls').read_text()=='decode\n'
        assert (tmp_path/'0.wav').read_bytes()==(tmp_path/'1.wav').read_bytes()
    finally:
        for p in ps:
            if p.poll() is None: p.kill();p.wait()


def test_recall_cache_skips_pcm_read(tmp_path):
    import wave
    from vnvoice.recall_alignment import recover_aligned
    from vnvoice.recall_verifier import confirm_pending
    from test_rc125_recall_alignment import report
    from test_rc123_recall_verifier import Verifier
    from unittest.mock import patch
    wav=tmp_path/'audio.wav'
    with wave.open(str(wav),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(96000))
    cache=tmp_path/'ctc'
    recover_aligned([],wav,report(),lambda *_:(300,700),checkpoint=cache)
    with patch.object(wave.Wave_read,'readframes',side_effect=AssertionError('warm CTC must not read PCM')):
        r=report(); recover_aligned([],wav,r,None,checkpoint=cache)
        assert r['ctc_cache_hits']==1
    def rec_report(): return dict(unresolved=[dict(start=0.,end=1.)],independent_checked=0,independent_recovered=0,recovered=0)
    cache=tmp_path/'independent'
    confirm_pending([],[(0.,1.,[])],wav,Verifier('快走'),rec_report(),checkpoint=cache)
    with patch.object(wave.Wave_read,'readframes',side_effect=AssertionError('warm independent must not read PCM')):
        r=rec_report();confirm_pending([],[(0.,1.,[])],wav,None,r,checkpoint=cache)
        assert r['independent_cache_hits']==1
