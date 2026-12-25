import wave
from test_rc937_confidence_conflict import hypothesis
from test_rc356_deep_recall import Model,wav
from vnvoice.conflict_verification import verify_conflicts
from vnvoice.recovery_policy import DecodeBudget
from vnvoice.video_tools import Cue

C={(1000,1500,1000,1500,'乙','甲')}

def run(path,folder,model,budget,conflicts=C,language='zh'):
    with wave.open(str(path),'rb') as f:
        return verify_conflicts(model,f,conflicts,[Cue(1000,1500,'乙')],language,budget,checkpoint=folder)

def test_replay_zero_budget_and_reclassify(tmp_path):
    path=wav(tmp_path/'a.wav'); folder=tmp_path/('a'*64)
    first=run(path,folder,Model([[hypothesis(.6,1.1,'甲',.95)]]),DecodeBudget(1,2))
    assert first['calls']==1
    m=Model([]); budget=DecodeBudget(0,0)
    replay=run(path,folder,m,budget)
    assert replay['cache_hits']==1 and replay['calls']==0 and not m.calls
    assert replay['examples'][0]['status']=='supports_alternative'
    assert replay['examples'][0]['source']=='checkpoint'
    changed=run(path,folder,m,budget,{(1000,1500,1000,1500,'乙','丙')})
    assert changed['examples'][0]['status']=='inconclusive'

def test_corrupt_and_language_and_scope(tmp_path):
    path=wav(tmp_path/'a.wav'); folder=tmp_path/('a'*64)
    run(path,folder,Model([[hypothesis(.6,1.1,'甲',.95)]]),DecodeBudget(1,2))
    for f,lang in [(tmp_path/('b'*64),'zh'),(folder,'vi')]:
        assert run(path,f,Model([]),DecodeBudget(0,0),language=lang)['cache_hits']==0
    next(folder.glob('conflict-review-*.json')).write_text('{}')
    assert run(path,folder,Model([]),DecodeBudget(0,0))['deferred']==1

def test_failure_and_empty_not_cached(tmp_path):
    path=wav(tmp_path/'a.wav'); folder=tmp_path/('a'*64)
    for m in [Model([]),Model([[]])]:
        assert run(path,folder,m,DecodeBudget(1,2))['calls']==1
    assert not list(folder.glob('*.json'))
