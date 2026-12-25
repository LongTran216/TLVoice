from types import SimpleNamespace as S
import json, os, wave
from vnvoice.asr_checkpoint import save_stage,load_stage,prune_cache,checkpoint_path

def test_integrity(tmp_path):
    save_stage(tmp_path,'primary',[S(start=0,end=1,text='你好')],'zh',2)
    p=tmp_path/'primary.json'; data=json.loads(p.read_text());data['rows'][0]['text']='坏';p.write_text(json.dumps(data))
    assert load_stage(tmp_path,'primary',2) is None

def test_prune(tmp_path):
    old=tmp_path/('a'*64); active=tmp_path/('b'*64); new=tmp_path/('c'*64)
    for folder in [old,active,new]: save_stage(folder,'primary',[],'zh',2)
    os.utime(old/'primary.json',(1,1));os.utime(new/'primary.json',(2,2));(old/'keep.txt').write_text('keep')
    assert prune_cache(tmp_path,active,max_entries=2)==1
    assert not (old/'primary.json').exists() and (old/'keep.txt').exists() and (active/'primary.json').exists() and (new/'primary.json').exists()

def test_single_model_file(tmp_path):
    wav=tmp_path/'a.wav';wav.write_bytes(b'a');model=tmp_path/'model.onnx';model.write_bytes(b'b')
    first=checkpoint_path(tmp_path,wav,model,[]);model.write_bytes(b'cc');assert first!=checkpoint_path(tmp_path,wav,model,[])

def test_sherpa_cached_no_model(tmp_path,monkeypatch):
    from vnvoice import chinese_asr as c,asr_runtime,voice_classifier
    model=tmp_path/'model';model.mkdir();(model/'model.onnx').write_bytes(b'm')
    source=tmp_path/'video';source.write_bytes(b'v')
    monkeypatch.setattr(c,'inspect_asr',lambda *a:dict(ready=True,path=str(model)))
    def extract(src,target,cancel=None):
        with wave.open(str(target),'wb') as f: f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(32000))
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    monkeypatch.setattr(voice_classifier,'SpeechGate',lambda:lambda block:[(0,len(block))])
    calls=[]
    class R:
        def create_stream(self): return S(accept_waveform=lambda *a:None,result=S(text='你好'))
        def decode_stream(self,s): pass
    monkeypatch.setattr(c,'create_recognizer',lambda *a:(calls.append(1) or R()))
    args=(source,'paraformer-zh','zh');kw=dict(checkpoint_dir=tmp_path/'cache')
    first=c.transcribe_local(*args,**kw);second=c.transcribe_local(*args,**kw)
    assert first==second and first and calls==[1]
