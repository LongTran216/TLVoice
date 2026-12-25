import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from vnvoice.main import main
from vnvoice.review_workspace_dialog import SubtitleReviewWorkspace
from vnvoice.review_workspace import ReviewRow
from PySide6.QtCore import Qt
def check(app,win):
    try:
        assert win.isVisible()
        rows=[ReviewRow(500,960,'Wait','Wait here','Khác nội dung'),ReviewRow(1800,2791,'We need to move up','Giữ nguyên','Có từ độ tin cậy thấp','listen')]
        dlg=SubtitleReviewWorkspace(win,str((ROOT/'tests/media/rc52/narration.wav').resolve()),rows,title='Duyệt',apply_label='Áp dụng')
        dlg.show()
        app.processEvents()
        dlg.choose('all')
        assert dlg.selected()==[0]
        assert not dlg.table.item(1,0).flags() & Qt.ItemIsUserCheckable
        dlg.choose('none')
        dlg.filter.setCurrentIndex(dlg.filter.findData('listen'))
        dlg.choose_visible()
        assert dlg.selected()==[] and not dlg.apply.isEnabled()
        assert dlg.table.isRowHidden(0) and not dlg.table.isRowHidden(1)
        print('PASS',win.windowTitle(),win.devicePixelRatio(),dlg.width(),dlg.height(),flush=True)
        dlg.reject()
        app.exit(0)
    except BaseException:
        import traceback
        traceback.print_exc()
        app.exit(1)
main(check)
