from types import SimpleNamespace
from vnvoice import production_runtime, resource_runtime, tts_idle
from vnvoice.speaker_workspace import binding_refresh_plan
import sys


def test_untracked_nonweakref_engine_closed_once(monkeypatch):
    calls=[]
    engine=SimpleNamespace(_tts=SimpleNamespace(close=lambda: calls.append(1)), _threads=4, _loaded_inventory='old')
    monkeypatch.setitem(sys.modules,'vnvoice.service',SimpleNamespace(engine=engine))
    production_runtime.release_tts(); production_runtime.release_tts()
    assert calls==[1] and engine._tts is None and engine._threads is None and engine._loaded_inventory is None


def test_inventory_reuse_and_explicit_restore():
    sig, desired, rebuild=binding_refresh_plan(['A','B'],['v1','v2'],{'A':'v2'},{'A':'v1','B':'v1'})
    assert rebuild and desired=={'A':'v2','B':'v1'}
    sig2, desired, rebuild=binding_refresh_plan(['A','B'],['v1','v2'],{'A':''},{'A':'v2','B':'v1'},sig)
    assert sig2==sig and not rebuild and desired=={'A':'','B':'v1'}
    _, desired, rebuild=binding_refresh_plan(['A','B'],['v1'],{'A':'v2'},{'B':'v1'},sig)
    assert rebuild and desired=={'A':'','B':'v1'}


def test_role_change_invalidates_inventory():
    sig, _, _=binding_refresh_plan(['A'],['v'],{}, {})
    _, desired, rebuild=binding_refresh_plan(['B'],['v'],{}, {'A':'v'},sig)
    assert rebuild and desired=={'B':''}


def test_auto_bind_batch_saves_once_with_live_signal_semantics(monkeypatch):
    import ast
    from pathlib import Path
    from vnvoice import speaker_director_pro
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/main.py').read_text())
    fn=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_auto_bind_pro')
    class DB:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def execute(self,*args): return []
    calls=[]
    class Combo:
        def __init__(self): self.blocked=False; self.value=0
        def findData(self,value): return 1
        def blockSignals(self,value): old=self.blocked; self.blocked=value; return old
        def setCurrentIndex(self,value):
            self.value=value
            if not self.blocked: owner._video_save_voice_bindings()
    combos=[Combo() for _ in range(100)]
    table=SimpleNamespace(rowCount=lambda:len(combos),item=lambda r,c:SimpleNamespace(text=lambda:str(r)),cellWidget=lambda r,c:combos[r])
    owner=SimpleNamespace(video_voice_bindings=table,_video_cast_profiles=[object()],_video_saved_voice_bindings={},_video_save_voice_bindings=lambda:calls.append('save'),_video_persist_casting=lambda:calls.append('persist'))
    monkeypatch.setattr(speaker_director_pro,'auto_bind',lambda *a:{})
    env={'connect':DB,'__name__':'vnvoice.main','__package__':'vnvoice'};exec(compile(ast.Module(body=[fn],type_ignores=[]),'main.py','exec'),env)
    env[fn.name](owner)
    assert calls==['save'] and all(c.value==1 and not c.blocked for c in combos)
    owner._video_cast_profiles=[];calls.clear()
    env[fn.name](owner)
    assert calls==['save','persist']
