from test_rc121_coverage import pcm, row, Model
from vnvoice.completeness_asr import grouped_windows, project, missing_parts
from vnvoice.coverage_asr import audit_coverage


def test_grouping_preserves_targets():
    targets=[(0,1),(2,3),(15,27),(27,28)]
    groups=list(grouped_windows(targets,28))
    assert [x for _,_,g in groups for x in g]==targets
    assert all(b-a<=12.7+1e-6 for a,b,_ in groups)
    assert groups[0][:2]==(0,3.35)


def test_project_boundary_and_shift():
    assert project([row(.2,.8)],1,1.1,1.9)[0].start>0
    assert project([row(.2,.8)],1,1.3,1.9) is None
    assert project([row(.2,.8)],1,2,3)==[]


def test_insertions_only():
    assert missing_parts('你走','你快走')==['快']
    assert missing_parts('你走','他快走')==[]
    assert missing_parts('你走','你走')==[]


def test_existing_omission_report(pcm):
    old=row(0,3,'你走')
    m=Model(['你快走','你快走'])
    out,r=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':6},contextual=True)
    assert out==[old] and r['completeness_checked']==1
    assert r['possible_omissions'][0]['missing']==['快']


def test_contextual_gap_reuse(pcm):
    class Multi:
        calls=0
        def transcribe(self,audio,**kw):
            self.calls+=1
            return iter([row(.1,.4),row(2.1,2.4)]),None
    m=Multi(); old=row(1,2,'原文')
    out,r=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':6},contextual=True)
    assert r['contextual_reused']==2 and r['recovered']==2
    assert out[1] is old


def test_empty_context_falls_back(pcm):
    m=Model(['','','好','好','','','',''])
    old=row(1,2,'原文')
    out,r=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':6},contextual=True)
    assert r['contextual_reused']==0 and r['recovered']==1


def test_context_checkpoint(pcm,tmp_path):
    old=row(0,3,'你走'); kwargs=dict(contextual=True,checkpoint=tmp_path/'cache')
    args=(pcm,pcm,[old],'zh',3,{'beam_size':6})
    _,r=audit_coverage(Model(['你快走','你快走']),*args,**kwargs)
    assert r['decode_calls']==2 and r['decoded_seconds']==6
    m=Model([]); _,r2=audit_coverage(m,*args,**kwargs)
    assert m.calls==0 and r2['cache_hits']==2 and r2['possible_omissions']==r['possible_omissions']


def test_conflicting_existing_not_replaced(pcm):
    old=row(0,3,'你走'); m=Model(['你快走','你慢走'])
    out,r=audit_coverage(m,pcm,pcm,[old],'zh',3,{'beam_size':6},contextual=True)
    assert out==[old] and not r['possible_omissions'] and r['completeness_unverified']==1


def test_contextual_groups_filter_nan_before_sort(pcm, monkeypatch):
    import vnvoice.completeness_asr as module
    original=module.grouped_windows; observed=[]
    def capture(targets,duration,**kwargs):
        observed.append(list(targets))
        return original(targets,duration,**kwargs)
    monkeypatch.setattr(module,'grouped_windows',capture)
    class Empty:
        def transcribe(self,*a,**k):return iter([]),None
    invalid=row(float('nan'),2)
    rows=[row(2,3),invalid,row(0,1),row(1,2)]
    out,_=audit_coverage(Empty(),pcm,pcm,rows,'zh',3,{'beam_size':6},contextual=True)
    assert observed[1]==[(0,1),(1,2),(2,3)]
    assert any(r is invalid for r in out)
