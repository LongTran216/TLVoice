from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from test_rc879_workspace_state import method,SRC

@pytest.mark.parametrize('row,count,selection,expected', [(-1,0,0,(False,False,False)),(0,1,1,(True,False,False)),(0,3,1,(True,False,True)),(1,3,1,(True,True,True)),(2,3,1,(True,True,False)),(1,3,2,(True,False,False)),(1,3,0,(False,False,False))])
def test_source_actions(row,count,selection,expected):
    item=object(); widget=NS(selectedItems=lambda:[item]*selection,currentRow=lambda:row,currentItem=lambda:item,count=lambda:count)
    buttons=[Mock() for _ in range(3)]
    method('sync_source_actions')(widget,*buttons)
    for button,value in zip(buttons,expected): button.setEnabled.assert_called_once_with(value)

def test_toolbar_wiring():
    code=SRC.read_text()
    assert 'self.bind_source_actions(self.clips, video_header' in code
    assert 'self.bind_source_actions(self.audio, audio_header' in code
    assert 'config_more.setPopupMode(QToolButton.InstantPopup)' in code
    assert 'b.setFixedSize(26,26)' in code
