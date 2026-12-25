from vnvoice.gemini_adaptive import plan, generation_options
from vnvoice.video_tools import Cue

def test_adaptive():
    short=[Cue(0,1000,'你好') for _ in range(200)]
    long=[Cue(0,1000,'你好'*100) for _ in range(200)]
    assert 12 < plan(short,0) <= 150
    assert 0 < plan(long,0) < plan(short,0)

def test_thinking():
    assert generation_options('gemini-2.5-flash')['thinkingConfig']=={'thinkingBudget':0}
    assert generation_options('gemini-3-flash-preview')['thinkingConfig']=={'thinkingLevel':'minimal'}
    assert 'thinkingConfig' not in generation_options('unknown')
