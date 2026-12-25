from pathlib import Path
from vnvoice.timed_regions import region_filter

def test_multi_region_filter_merges_repeated_consecutive_ranges():
    vf=region_filter([(10,10,20,20,0,2),(10,10,20,20,1,3),(50,40,20,20,1,2)],160,120,4)
    assert vf.count('delogo=')==2
    assert 'gte(t,0.000000)*lt(t,3.000000)' in vf

def test_workspace_four_modes_and_visual_editor():
    source=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    tab=source.split('    def _subtitle_removal_tab(self):',1)[1].split('    def _subtitle_format_time',1)[0]
    assert 'Thử nghiệm · Temporal' not in tab
    assert 'Thông minh · Tự chọn Temporal' not in tab
    assert 'self.remove_region_list=QListWidget()' in tab
    assert 'self.remove_preview.setOtherRegions(rows)' in tab
    assert 'self._remove_frame_pool.setMaxThreadCount(1)' in tab
    assert 'self.remove_schedule' not in tab
