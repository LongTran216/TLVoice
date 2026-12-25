from vnvoice.tts_benchmark import recommend_threads, benchmark
from test_rc373_tts_performance import sdk


def row(n, rtf, warm=True, loads=0):
    return dict(actual_threads=[n], median_warm_rtf=rtf, preset_warmup=warm, runs=[dict(loads=loads)])


def test_choose_faster_actual_threads():
    assert recommend_threads([row(2,.8),row(4,.5),row(6,.6)])['recommended_threads']==4


def test_near_tie_prefers_lower_cpu():
    assert recommend_threads([row(2,.52),row(4,.50)])['recommended_threads']==2


def test_duplicate_actual_threads_not_comparison():
    assert recommend_threads([row(2,.5),row(2,.6)])['recommended_threads'] is None


def test_reject_cold_reload_and_invalid():
    assert recommend_threads([row(2,.5),row(4,.3,False),row(6,.2,loads=1),row(8,float('nan'))])['recommended_threads'] is None


def test_suite_uses_three_text_lengths(sdk):
    result=benchmark(repeats=2,warmup=True,suite=True,threads=1)
    assert len(result['runs'])==6
    assert {r['text_case'] for r in result['runs']}=={0,1,2}
    assert result['actual_threads']==[1]
    assert all(r['loads']==0 for r in result['runs'])


def test_calibrated_ceiling_respects_resource_policy(sdk, monkeypatch):
    from vnvoice import engine
    from vnvoice.resource_runtime import task_cpu_ceiling
    monkeypatch.setenv('VNVOICE_TTS_CPU_THREADS','4')
    e=engine.VieNeuEngine()
    with task_cpu_ceiling(2):
        e.synthesize('Xin chào','a.wav')
    assert e.performance_status()['cpu_threads'] <= 2
    monkeypatch.setenv('VNVOICE_TTS_CPU_THREADS','1')
    e.synthesize('Xin chào','b.wav')
    assert e.performance_status()['cpu_threads']==1


def test_invalid_ceiling_uses_existing_policy(monkeypatch):
    from vnvoice import engine
    monkeypatch.setenv('VNVOICE_TTS_CPU_THREADS','999')
    monkeypatch.setattr(engine,'cpu_budget',lambda limit:limit)
    assert engine.VieNeuEngine()._cpu_ceiling()==8
