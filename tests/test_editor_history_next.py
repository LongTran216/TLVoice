from vnvoice.editor_history import EditorHistory, Snapshot, committed_edit

def snap(value, context=('a','b'), cost=5):
    return Snapshot(context,(value,),value,0,cost)

def test_chain_and_branch():
    h=EditorHistory(); out=[]
    assert h.record(snap(1),snap(2)); assert h.record(snap(2),snap(3))
    assert h.replay(snap(3),out.append); assert out[-1].payload==2
    assert h.replay(snap(2),out.append); assert out[-1].payload==1
    assert h.replay(snap(1),out.append,True); assert out[-1].payload==2
    assert h.record(snap(2),snap(4)); assert not h.future

def test_external_change_and_source():
    h=EditorHistory(); h.record(snap(1),snap(2))
    assert not h.replay(snap(2,('other','b')),lambda _:None)
    assert not h.past
    h.record(snap(1),snap(2)); assert not h.replay(snap(9),lambda _:None)
    assert not h.past

def test_budget_and_noop():
    h=EditorHistory(limit=2,budget=20)
    for i in range(4): assert h.record(snap(i),snap(i+1))
    assert len(h.past)==2
    assert not h.record(snap(4),snap(4)); assert len(h.past)==2
    assert not h.record(snap(4,cost=20),snap(5,cost=20)); assert not h.past

def test_batch_and_autosave():
    class Editor:
        def __init__(self): self._editor_history=EditorHistory(); self.value=0; self.saves=0
        def _editor_snapshot(self): return snap(self.value)
        def _video_autosave_session(self): self.saves+=1
        @committed_edit
        def step(self): self.value+=1
        @committed_edit
        def batch(self): self.step(); self.step()
    e=Editor(); e.batch(); assert e.saves==1 and len(e._editor_history.past)==1
    assert e._editor_history.replay(e._editor_snapshot(),lambda s:setattr(e,'value',s.payload)); assert e.value==0

def test_failed_apply_keeps_entry():
    import pytest
    h=EditorHistory(); h.record(snap(1),snap(2))
    def fail(_): raise RuntimeError('failed')
    with pytest.raises(RuntimeError): h.replay(snap(2),fail)
    assert len(h.past)==1 and not h.future
