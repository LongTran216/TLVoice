import pytest
from vnvoice.recognition_workspace import review_availability

@pytest.mark.parametrize('model,mode,language,music,expected', [
 ('medium','adaptive','zh',False,(True,True)),
 ('medium','adaptive','auto',False,(True,False)),
 ('medium','adaptive','vi',False,(False,False)),
 ('medium','fast','zh',False,(False,False)),
 ('sensevoice','manual','zh',False,(False,False)),
 ('medium','adaptive','zh',True,(False,False)),
])
def test_review_gate(model,mode,language,music,expected):
    assert review_availability(model,mode,language,music,{'sensevoice':{'ready':True},'paraformer-zh':{'ready':True}})==expected

def test_review_missing_model():
    assert review_availability('medium','adaptive','zh',False,{})==(False,False)
    assert review_availability('medium','adaptive','zh',False,{'sensevoice':{'ready':True}})==(True,False)
