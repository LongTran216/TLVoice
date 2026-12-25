import wave
from test_rc356_deep_recall import Model, row, wav
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget

def test_successful_single_context_reused_after_regroup(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions,budget=None):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp,budget=budget)
    first=run(Model([[row(.6,1.1,'one')]]),[(1000,1500)])
    m=Model([[row(.7,1.,'two')]])
    second=run(m,[(1000,1500),(2000,2500)],DecodeBudget(1,10))
    assert len(m.calls)==1 and second[0]==first[0] and second[1].text=='two'
    assert second.deep_report['single_context_hits']==1
    assert m.calls[0][0]==1700*16

def test_empty_single_does_not_block_grouped_decode(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp)
    run(Model([[]]),[(1000,1500)])
    m=Model([[row(.7,1.,'new')]])
    out=run(m,[(1000,1500),(2000,2500)])
    assert len(m.calls)==1 and out[0].text=='new'
    assert out.deep_report['single_context_hits']==0


def test_partial_single_keeps_grouped_decode(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp)
    run(Model([[row(.7,1.,'partial')]]),[(1000,1500)])
    m=Model([[row(.6,1.1,'complete')]])
    out=run(m,[(1000,1500),(2000,2500)])
    # Partial evidence stays available; an overlapping different string
    # cannot silently replace it. The remaining group still gets a decode.
    assert out[0].text=='partial' and out.deep_report['single_context_hits']==0
    assert len(m.calls)==1 and out.deep_report['grouped_partial_evidence_hits']==1


def test_all_single_contexts_reused_with_zero_budget(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions,budget=None):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp,budget=budget)
    for start in (1000,2000):
        run(Model([[row(.6,1.1,str(start))]]),[(start,start+500)])
    m=Model([])
    out=run(m,[(1000,1500),(2000,2500)],DecodeBudget(0,0))
    assert len(out)==2 and not m.calls
    assert out.deep_report['single_context_hits']==2
    assert out.deep_report['single_context_saved_ms']==1000


def test_incomplete_single_not_replayed_after_other_single_reused(tmp_path):
    p=wav(tmp_path/'a.wav'); cp=tmp_path/'cache'
    def run(model,regions):
        with wave.open(str(p),'rb') as f:
            return recover_residual(model,f,regions,[],'zh',{'beam_size':3,'patience':1},mode='balanced',checkpoint=cp)
    run(Model([[row(.6,1.1,'one')]]),[(1000,1500)])
    run(Model([[]]),[(2000,2500)])
    m=Model([[row(1.6,2.1,'two')]])
    out=run(m,[(1000,1500),(2000,2500)])
    assert [c.text for c in out]==['one','two']
    assert m.calls[0][0]==2700*16
