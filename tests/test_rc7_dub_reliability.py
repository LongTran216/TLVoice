import threading
import numpy as np
import pytest
import soundfile as sf
from vnvoice.subtitle_dubbing import render_subtitle_dubbing, run_audio_filter
from vnvoice.video_tools import Cue


def test_cancel_after_synthesis_preserves_output(tmp_path, monkeypatch):
    import vnvoice.service
    stop = threading.Event()
    target = tmp_path/'existing.wav'
    target.write_bytes(b'previous')
    def synth(text, output, voice=''):
        sf.write(output, np.full(24000,.1),24000)
        stop.set()
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    with pytest.raises(InterruptedError):
        render_subtitle_dubbing([Cue(0,1000,'hello')],str(target),cancel=stop)
    assert target.read_bytes()==b'previous'


def test_filter_cancel_before_launch(tmp_path):
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError):
        run_audio_filter(tmp_path/'missing.wav',tmp_path/'out.wav',1,24000,stop)
    assert not (tmp_path/'out.wav').exists()


def test_block_audio_preserves_tail(tmp_path, monkeypatch):
    import vnvoice.service
    def synth(text, output, voice=''):
        sf.write(output,np.full(24000*12,.2),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    p=render_subtitle_dubbing([Cue(0,12000,'long')],str(tmp_path/'out.wav'))
    samples, rate=sf.read(p)
    assert rate==24000 and len(samples)>=rate*12
    assert samples[rate*11]>.1


def test_speaker_index_matches_brute_force():
    from vnvoice.speaker_refinement import sample_regions
    import random
    rng=random.Random(7)
    turns=[]
    for i in range(120):
        a=i*2500+rng.randrange(-600,600)
        turns.append([max(0,a),a+rng.randrange(1500,3000),str(i%3)])
    # Reference: retain all isolated turns with sufficiently long interior.
    expected={}
    for a,b,label in sorted(turns):
        if b-a<1800 or any(l!=label and max(a,c)<min(b,d) for c,d,l in turns): continue
        start=max(0,a+100); end=min(400000,b-100)
        if end-start<1500: continue
        size=min(3000,end-start); pos=(start+end-size)//2
        expected.setdefault(label,[]).append((pos,pos+size))
    expected={k:v for k,v in expected.items() if len(v)>=2}
    assert sample_regions(turns,1000,400000,limit=1000)==expected


def test_stale_removal_ocr_result_ignored():
    import ast
    from pathlib import Path
    from types import SimpleNamespace
    tree=ast.parse((Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text())
    names={'_subtitle_scan_done','_subtitle_remove_ocr_done'}
    methods=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name in names]
    ns={}
    exec(compile(ast.Module(body=methods,type_ignores=[]),'main.py','exec'),ns)
    messages=[]
    obj=SimpleNamespace(remove_src=SimpleNamespace(text=lambda:'new.mp4'),remove_second=SimpleNamespace(value=lambda:7),remove_status=SimpleNamespace(setText=messages.append))
    ns['_subtitle_scan_done'](obj,{},'old.mp4')
    ns['_subtitle_remove_ocr_done'](obj,{},'old.mp4',7)
    ns['_subtitle_remove_ocr_done'](obj,{},'new.mp4',5)
    assert len(messages)==1 and 'quét lại' in messages[0]
