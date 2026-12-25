import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from vnvoice.composer_layout_state import encode_splitter_sizes, decode_splitter_sizes
from test_rc879_workspace_state import method

@pytest.mark.parametrize('raw',['',None,'[0,800,300]','[true,800,300]','[10,20]','[1,2,3.5]','[1,2,100001]','{}'])
def test_invalid_layout(raw):
    assert decode_splitter_sizes(raw)==[260,760,300]

def test_roundtrip():
    assert decode_splitter_sizes(encode_splitter_sizes([320,820,280]))==[320,820,280]

@pytest.mark.parametrize('sizes,valid',[([320,820,280],True),([0,820,280],False),([320,820],False)])
def test_save_only_full_layout(sizes,valid):
    obj=SimpleNamespace(workspace_split=Mock(),_layout_settings=Mock())
    obj.workspace_split.sizes.return_value=sizes
    method('persist_workspace_splitter',encode_splitter_sizes=encode_splitter_sizes)(obj)
    assert obj._layout_settings.setValue.call_count==int(valid)

def test_invalid_hidden_panel_layout_restores_defaults():
    assert decode_splitter_sizes('[0,900,300]')==[260,760,300]

def test_late_preview_cannot_replace_current_sample():
    owner=Mock(); obj=SimpleNamespace(owner=owner,stop_preview=Mock(),inputs=lambda:(('v',),('a',),None),_revision=1,last_preview='current.mp4',_sample_revision=2)
    method('export',compose_long_video=Mock())(obj,True)
    done=owner.enqueue.call_args.kwargs['success']; obj._revision=2
    done({'path':'obsolete.mp4'})
    assert obj.last_preview=='current.mp4' and obj._sample_revision==2
