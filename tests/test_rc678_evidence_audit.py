from vnvoice.recognition_evidence_audit import review_hints
def test_short_foreign_script():
    hints=review_hints("다음 영상에서 만나요",17750,18030,"zh")
    assert len(hints)==2
def test_mixed_and_auto():
    assert not review_hints("你好 AI",0,1500,"zh")
    assert not review_hints("다음 영상에서 만나요",0,2000,"auto")
def test_repeat_and_empty():
    assert review_hints("hello hello hello hello",0,4000,"en")
    assert review_hints("你好你好你好你好",0,4000,"zh")
    assert review_hints("...",0,1000)
def test_valid_short():
    assert not review_hints("好",0,200,"zh")
