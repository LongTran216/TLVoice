"""Regression guards for subtitle-removal workspace geometry."""
from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / 'src' / 'vnvoice' / 'main.py'


def test_removal_tab_has_no_fixed_splitter_height_or_root_spacer():
    source = MAIN.read_text(encoding='utf-8')
    block = source.split('    def _subtitle_removal_tab(self):', 1)[1].split('    def _subtitle_format_time', 1)[0]
    assert 'main.setMaximumHeight(565)' not in block
    assert 'root.addStretch(1)' not in block
    assert 'root.addWidget(main, 1)' in block


def test_preview_is_expanding_and_timeline_is_below_it():
    source = MAIN.read_text(encoding='utf-8')
    block = source.split('    def _subtitle_removal_tab(self):', 1)[1].split('    def _subtitle_format_time', 1)[0]
    assert 'pv.addWidget(self.remove_preview, 0)' in block
    assert 'QSizePolicy.Expanding, QSizePolicy.Expanding' in block
    assert block.index('pv.addWidget(self.remove_preview, 0)') < block.index('pv.addLayout(timeline)')


def test_export_remains_above_inspector_filler():
    source = MAIN.read_text(encoding='utf-8')
    block = source.split('    def _subtitle_removal_tab(self):', 1)[1].split('    def _subtitle_format_time', 1)[0]
    assert block.index('ins.addWidget(start)') < block.index('ins.setAlignment(Qt.AlignTop)')
