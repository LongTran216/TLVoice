from pathlib import Path
import json,sys,traceback
from vnvoice.main import main
from vnvoice.video_tools import parse_srt
from vnvoice.media_integrity import source_signature
from vnvoice.review_alternatives import lookup
from vnvoice.subtitle_deep_review import listening_rows
from vnvoice.review_workspace_dialog import SubtitleReviewWorkspace
def check(app,win):
    try:
        src=str(Path('tests/media/rc52/narration.wav').resolve())
        sig=source_signature(src)
        p=Path('reports/rc1086_review/cpu/final_small')
        cues=parse_srt((p/'prediction.srt').read_text(encoding='utf-8-sig'))
        cov=json.loads((p/'report.json').read_text())['evidence']
        win.video_source.setText(src)
        win._video_loaded_path=src
        win._video_project_duration=lambda:12000
        win._auto_subtitle_export=lambda *a:None
        win._video_autosave_session=lambda *a,**kw:None
        win._video_offer_completion=lambda *a:None
        outcome=win._video_recognize_done(cues,src,'en',sig,coverage=cov)
        assert outcome['published'],outcome
        cell=win.video_cues.item(1,2)
        print('original',cell.text(),'tooltip',cell.toolTip(),flush=True)
        assert 'move up' in cell.text() and 'move now' in cell.toolTip()
        table=win._video_collect_cues()
        hints=lookup(win._review_alternatives,sig,table)
        assert 'move now' in hints[1],hints
        rows=list(listening_rows(table,{1:'unresolved_boundary'},set(),hints))
        dlg=SubtitleReviewWorkspace(win,src,rows,title='Nghe',apply_label='Áp dụng')
        dlg.show()
        dlg.choose('all')
        assert not dlg.selected() and 'move now' in dlg.table.item(0,3).text()
        dlg.reject()
        print('PASS ASR publication + listen-only dialog, saved model output replay, no export/autosave',flush=True)
        app.exit(0)
    except BaseException:
        traceback.print_exc()
        app.exit(1)
main(check)
