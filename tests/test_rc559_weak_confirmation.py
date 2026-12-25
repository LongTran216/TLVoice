from test_rc556_partial_coverage import Engine
from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import row
from vnvoice.inference_director import InferenceDirector


def test_good_peer_survives_weak_neighbor(tmp_path):
    p=make_pcm(tmp_path,60); inf=InferenceDirector(60,high_recall=True); inf.report['call_limit']=2
    m=Engine([[row(0,1,'甲'),row(1,2,'乙')],[row(0,1,'甲'),row(1,2,'乙',-1.4)]])
    out,r=run(m,p,[],[(16000,48000)],60,high_recall=True,adaptive_gaps=True,inference=inf)
    assert [s.text for s in out]==['甲'] and m.calls==2
    assert r['weak_confirmation_salvaged_rows']==1
    assert r['unresolved'][0]['start']==2


def test_weak_peer_never_confirms(tmp_path):
    p=make_pcm(tmp_path,60)
    m=Engine([[row(0,1,'甲')],[row(0,1,'甲',-1.4)]])
    out,r=run(m,p,[],[(16000,32000)],60,high_recall=True,adaptive_gaps=True)
    assert not out and r['weak_confirmation_salvaged_rows']==0


def test_invalid_confirmation_geometry_veto(tmp_path):
    p=make_pcm(tmp_path,60)
    m=Engine([[row(0,1,'甲'),row(1,2,'乙')],[row(0,1,'甲'),row(.9,2,'乙',-1.4)]])
    out,r=run(m,p,[],[(16000,48000)],60,high_recall=True,adaptive_gaps=True)
    assert not out and r['weak_confirmation_salvaged_rows']==0
