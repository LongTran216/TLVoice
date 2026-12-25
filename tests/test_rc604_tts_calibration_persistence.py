from vnvoice import tts_calibration as c, engine
import pytest
from test_rc373_tts_performance import sdk

@pytest.fixture
def local(monkeypatch,tmp_path):
    path=tmp_path/'calibration.json'
    monkeypatch.setattr(c,'settings_path',lambda:path)
    monkeypatch.setattr(c,'identity',lambda:{'cpu':'test'})
    return path

def test_roundtrip(local,monkeypatch):
    c.save_threads(4,c.identity())
    monkeypatch.delenv('VNVOICE_TTS_CPU_THREADS',raising=False)
    monkeypatch.setattr(engine,'cpu_budget',lambda n:n)
    assert engine.VieNeuEngine()._cpu_ceiling()==4
    monkeypatch.setenv('VNVOICE_TTS_CPU_THREADS','2')
    assert engine.VieNeuEngine()._cpu_ceiling()==2
    assert engine.VieNeuEngine(use_calibration=False)._cpu_ceiling()==8

def test_incompatible(local,monkeypatch):
    c.save_threads(4,c.identity())
    monkeypatch.setattr(c,'identity',lambda:{'cpu':'other'})
    assert c.load_threads() is None
    with pytest.raises(ValueError): c.save_threads(2,{'cpu':'test'})

def test_corrupt(local):
    local.write_text('broken')
    assert c.load_threads() is None
    with pytest.raises(ValueError): c.save_threads(True,c.identity())
    assert local.read_text()=='broken'

def test_benchmark_ignores_saved_and_env(local,sdk,monkeypatch):
    from vnvoice.tts_benchmark import benchmark
    c.save_threads(1,c.identity())
    monkeypatch.setenv('VNVOICE_TTS_CPU_THREADS','1')
    result=benchmark(profile='performance',threads=2,warmup=True,repeats=2,suite=True)
    assert result['actual_threads']==[2]

def test_task_cap_authoritative(local,sdk,monkeypatch):
    from vnvoice.resource_runtime import task_cpu_ceiling
    c.save_threads(4,c.identity())
    monkeypatch.delenv('VNVOICE_TTS_CPU_THREADS',raising=False)
    e=engine.VieNeuEngine()
    with task_cpu_ceiling(1): e.synthesize('Xin chào','a.wav')
    assert e.performance_status()['cpu_threads']==1

def test_cli_save_and_reset(local,monkeypatch,capsys):
    import sys,json
    from vnvoice import tts_benchmark as b
    calls=[]
    def fake(**kw):
        n=kw['threads']; calls.append(n)
        return dict(actual_threads=[n],median_warm_rtf={2:.8,4:.5,6:.51,8:.7}[n],preset_warmup=True,runs=[dict(loads=0)])
    monkeypatch.setattr(b,'benchmark',fake)
    monkeypatch.setattr(sys,'argv',['benchmark','--profile','performance','--warmup','--suite','--thread-sweep','--save-calibration'])
    b.main()
    assert calls==[2,4,6,8] and c.load_threads()==4
    assert json.loads(capsys.readouterr().out)['calibration_saved'] is True
    monkeypatch.setattr(sys,'argv',['benchmark','--clear-calibration'])
    b.main()
    assert not local.exists() and len(calls)==4


def test_cli_insufficient_results_keeps_previous(local,monkeypatch,capsys):
    import sys,json
    from vnvoice import tts_benchmark as b
    c.save_threads(3,c.identity())
    monkeypatch.setattr(b,'benchmark',lambda **kw:dict(actual_threads=[1],median_warm_rtf=.5,preset_warmup=True,runs=[dict(loads=0)]))
    monkeypatch.setattr(sys,'argv',['benchmark','--profile','performance','--warmup','--suite','--thread-sweep','--save-calibration'])
    b.main()
    assert c.load_threads()==3
    assert json.loads(capsys.readouterr().out)['calibration_saved'] is False
