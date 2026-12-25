from vnvoice.speaker_risk_plan import make_plan, risk_flags
from vnvoice.visual_speaker_workspace import review_intervals
from vnvoice import unified_av_workspace as w
import pytest


def report(labels):
    return {'rows':[dict(row=i+1,start_ms=i*2000,end_ms=i*2000+1600,label=l,locked=False) for i,l in enumerate(labels)]}


def test_risk_selected_and_coverage():
    r=report(['A']*100+['B']*100)
    for i in [3,5,7,9,11,13]: r['rows'][i]['reason']='ambiguous'
    p=make_plan(r,'quick')
    assert p['flagged_selected']==6
    assert len(p['windows'])==12 and any(a>=200000 for a,b in p['windows'])
    assert p['windows']==sorted(set(p['windows']))


def test_unknown_switch_and_lock():
    r=report(['A','B','A','','A']); r['rows'][3]['locked']=True
    assert risk_flags(r)=={(2000,3600):('isolated_label_switch',)}
    assert (6000,7600) not in make_plan(r)['windows']


def test_overlap_and_short_excluded():
    r=report(['A','','B','C']);r['rows'][1]['end_ms']=2100;r['rows'][2]['start_ms']=2000
    p=make_plan(r)
    assert p['windows']==review_intervals(r) and p['flagged_selected']==0

@pytest.mark.parametrize('mode,expected',[('quick',(12,8,32,8)),('balanced',(30,24,64,24)),('deep',(30,48,128,30))])
def test_limits(mode,expected):
    p=make_plan(report(['A']*100),mode)
    assert (len(p['windows']),p['asd'],p['acoustic'],p['face'])==expected


def test_invalid_mode():
    with pytest.raises(ValueError): make_plan(report(['A']),'unbounded')


def test_mode_budget_and_cache(tmp_path,monkeypatch):
    from test_rc542_session_evidence import prepared
    args,events,_=prepared(tmp_path,monkeypatch)
    calls=[]
    original=w.run
    def scan(*a,**kw):
        calls.append(kw['asd_limit']);kw['asd_limit']=24;return original(*a,**kw)
    monkeypatch.setattr(w,'run',scan)
    monkeypatch.setattr(w,'review_project_audio',lambda *a,**kw: dict(results=[],reference_banks_complete=True,duplicate_pcm_groups=[],valid_reference_rows=[1,2,3,4]))
    cache=w.SessionEvidence()
    assert not w.review_unified_project(*args,evidence=cache,mode='quick')['visual_reused']
    assert w.review_unified_project(*args,evidence=cache,mode='quick')['visual_reused']
    assert not w.review_unified_project(*args,evidence=cache,mode='deep')['visual_reused']
    assert calls==[8,48]
