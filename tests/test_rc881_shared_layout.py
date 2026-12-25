from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from vnvoice.composer_layout_state import valid_splitter_sizes, decode_splitter_sizes
from vnvoice.workspace_core import workspace_split_sizes
from test_rc879_workspace_state import method

@pytest.mark.parametrize('bad',[[True,300],[1.5,300],[0,300], [32769,300], '3.5,300', '1,'+'9'*1000, {'a':1}])
def test_bad_legacy_sizes(bad):
    assert workspace_split_sizes(bad,[760,300]) == [760,300]

def test_legacy_sizes():
    assert workspace_split_sizes(' 400, 300 ', [760,300]) == [400,300]
    assert valid_splitter_sizes([400,300],2,32768)

@pytest.mark.parametrize('raw,expected',[('[330,700,290]',[330,700,290]),('[0,700,290]',[260,760,300]),(None,[260,760,300])])
def test_restore_full_layout(raw,expected):
    # The RC912 layout is always visible and restoration uses validated proportions.
    assert decode_splitter_sizes(raw)==expected
