"""Actual Qt header and selection dialog geometry with temporary user state."""
import json,os,sys,tempfile,traceback
from pathlib import Path
with tempfile.TemporaryDirectory(prefix='vnvoice-selected-ui-') as tmp:
    os.environ.update(VNVOICE_DATA_DIR=tmp,LOCALAPPDATA=tmp,APPDATA=tmp,HOME=tmp,
                      PYTHON_KEYRING_BACKEND='keyring.backends.null.Keyring')
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QPushButton
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,tmp)
    from vnvoice.main import main
    from vnvoice.activity_visual import ACTIVITY_STATES
    from vnvoice.recovery_workspace_dialog import RecoveryWorkspaceDialog
    def check(app,win):
        try:
            out=[]
            for w,h in [(1480,840),(1050,700),(900,600),(760,540)]:
                win.resize(w,h);app.processEvents()
                for state in ACTIVITY_STATES:
                    win._set_activity_state(state);app.processEvents()
                    badge=win.header_state
                    hero=badge.parentWidget()
                    assert badge.isVisible()
                    assert hero.rect().contains(badge.geometry()),(state,hero.rect(),badge.geometry())
                    assert badge.width()>=badge.sizeHint().width(),(state,badge.width(),badge.sizeHint().width())
                    assert badge.height()>=badge.sizeHint().height()
                    assert win.rect().contains(badge.mapTo(win,badge.rect().topRight())),(state,win.size(),badge.geometry())
                out.append({'requested':[w,h],'actual':[win.width(),win.height()],'states':len(ACTIVITY_STATES)})
            rows=[(i*3000,i*3000+700,'edge' if i%2==0 else 'isolated') for i in range(599)]
            d=RecoveryWorkspaceDialog(win,rows,lambda *a:None)
            d.show();app.processEvents()
            missing=next(b for b in d.findChildren(QPushButton) if b.text()=='Chỉ chọn vùng nghi thiếu')
            missing.click();app.processEvents()
            assert d.indices()==set(range(1,599,2))
            assert d.exhaustive() and d.mode.currentData()=='deep'
            for b in d.findChildren(QPushButton):
                assert b.isVisible() and d.rect().contains(b.mapTo(d,b.rect().bottomRight())),b.text()
            d.close()
            print(json.dumps({'scale':os.environ.get('QT_SCALE_FACTOR','1'),'checks':out,'selection':299,'status':'PASS'},ensure_ascii=False),flush=True)
            app.exit(0)
        except BaseException:
            traceback.print_exc();app.exit(1)
    main(check)
