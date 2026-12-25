import pytest
from vnvoice.batch_settings import validate_options
from vnvoice.autonomous import Production
from dataclasses import asdict

def opts(**kw):
    d=asdict(Production('a','b',dub=False)); d.update(kw); return d

@pytest.mark.parametrize('kw',[dict(burn=False),dict(target='vi',translation_model=''),dict(remove=True,removal_method='pro'),dict(region=(0,0,0,5))])
def test_invalid(kw):
    with pytest.raises(ValueError): validate_options(opts(**kw))

def test_valid():
    # Local translation stays removed; Gemini online is supported.
    for target in ('', 'zh'):
        assert validate_options(opts(language='zh',target=target,remove=True,removal_method='pro',region=(1,2,100,30)))['target']==target

def test_cross_language_batch_with_online_model():
    assert validate_options(opts(language='zh',target='vi',remove=True,removal_method='pro',region=(1,2,100,30)))['target']=='vi'

def test_old_config():
    assert Production('a','b').removal_method=='balanced'
