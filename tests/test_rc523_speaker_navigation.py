from vnvoice.speaker_workspace import binding_visible, next_role_row

def test_search_casefold():
    assert binding_visible('Nhân vật A','voice',' NHÂN VẬT ')
    assert not binding_visible('Nhân vật B','voice','vật A')

def test_unbound_and_unknown_are_distinct():
    assert binding_visible('Speaker 1','',mode='unbound')
    assert not binding_visible('Speaker 1','voice',mode='unbound')
    assert binding_visible('Chưa rõ','voice',mode='unknown')
    assert not binding_visible('Speaker 1','',mode='unknown')

def test_next_role_wrap():
    labels=['A','B',' A ','B']
    assert next_role_row(labels,'A',0)==2
    assert next_role_row(labels,'A',2)==0
    assert next_role_row(labels,'C')==-1
    assert next_role_row([''],'')==-1
