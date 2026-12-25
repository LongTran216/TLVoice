import wave
import numpy as np
from vnvoice import gap_batch_asr as g, acoustic_intelligence
from vnvoice.recovery_policy import DecodeBudget
from test_rc987_recovery_pcm_reuse import Empty, OPTS
from test_rc342_acoustic_planning import write


def test_reuse_exact_edges_primary_and_filtered(tmp_path, monkeypatch):
    pcm=np.full(64000,2000,dtype=np.int16)
    pcm[:3200]=0; pcm[12800:16000]=0
    pcm[32000:33600]=0; pcm[46400:48000]=0
    path=write(tmp_path/'a.wav',pcm)
    calls=[]
    original=g.edge_silence
    def count(x):
        calls.append(len(x)); return original(x)
    monkeypatch.setattr(g,'edge_silence',count)
    def filtered(x):
        y=x*.5; y[:6400]=0; return y,'filtered'
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',filtered)
    m=Empty()
    with wave.open(str(path),'rb') as f:
        out=g.recognize_packed(m,f,[(0,1000),(2000,3000)],'zh',OPTS)
    assert len(calls)==4 and len(m.inputs)==2
    a=pcm[:16000].astype(np.float32)/32768
    b=pcm[32000:48000].astype(np.float32)/32768
    for actual,(x,y) in zip(m.inputs,[(a,b),(filtered(a)[0],filtered(b)[0])]):
        gap=g.separator(original(x),original(y))
        np.testing.assert_array_equal(actual,np.concatenate([x,np.zeros(gap*16,np.float32),y]))
    assert out.packed_report['pack_edge_scans_avoided']==4
    assert out.packed_report['pack_signal_scans_avoided']==4


def test_budget_split_reuses_edges_without_pcm_cache(tmp_path, monkeypatch):
    path=write(tmp_path/'a.wav',np.full(48000,1000,dtype=np.int16))
    monkeypatch.setattr(g,'PLAN_PCM_LIMIT',0)
    original=g.edge_silence; calls=[]
    def count(x):
        calls.append(len(x)); return original(x)
    monkeypatch.setattr(g,'edge_silence',count)
    m=Empty()
    with wave.open(str(path),'rb') as f:
        out=g.recognize_packed(m,f,[(0,1000),(2000,3000)],'zh',OPTS,retry=False,budget=DecodeBudget(1,1.1))
    assert len(calls)==2 and len(m.inputs)==1
    assert out.packed_report['budget_split_packs']==1
    assert out.packed_report['pack_edge_scans_avoided']==4
    np.testing.assert_array_equal(m.inputs[0],np.full(16000,1000/32768,dtype=np.float32))
