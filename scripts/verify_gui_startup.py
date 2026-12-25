"""Construct the real application, navigate all pages and exercise native video UI.
No model inference, no real user data, no network download. Run in a subprocess.
"""
import logging
import os
from pathlib import Path
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]


def run():
    with tempfile.TemporaryDirectory(prefix="vnvoice-startup-qa-", ignore_cleanup_errors=True) as folder:
        os.environ.update(VNVOICE_DATA_DIR=folder, LOCALAPPDATA=folder,
                          APPDATA=folder, USERPROFILE=folder, HOME=folder,
                          PYTHON_KEYRING_BACKEND="keyring.backends.null.Keyring")
        if os.getenv("VNVOICE_SAFE_START") == "1":
            os.environ.setdefault("QT_OPENGL", "software")
            os.environ.setdefault("QT_QUICK_BACKEND", "software")
        sys.path.insert(0, str(ROOT / "src"))
        from PySide6.QtCore import QSettings, QTimer
        QSettings.setDefaultFormat(QSettings.IniFormat)
        for scope in (QSettings.UserScope, QSettings.SystemScope):
            QSettings.setPath(QSettings.IniFormat, scope, folder)
        # Simulate prior UI state with the design panel already open, without touching user settings.
        settings = QSettings('VNVoice', 'Studio80')
        settings.setValue('design_panel_open', True)
        settings.setValue('timeline_panel_open', True)
        settings.setValue('source_panel_open', True)
        settings.setValue('last_section', 5)
        settings.sync()
        # Test both normal and safe startup in separate invocations.
        from vnvoice.main import main
        exceptions = []
        previous = sys.excepthook
        def on_error(kind, value, tb):
            exceptions.append(str(value))
            traceback.print_exception(kind, value, tb)
        sys.excepthook = on_error
        complete = False

        def smoke(app, window):
            nonlocal complete
            try:
                assert window.isVisible(), "MainWindow is not visible"
                safe = os.getenv('VNVOICE_SAFE_START') == '1'
                assert not window._video_options_toggle.isChecked()
                assert window.timeline_toggle.isChecked() is not safe
                assert window.source_toggle.isChecked() is not safe
                assert settings.value('design_panel_open', True, type=bool), "Safe startup changed stored panel state"
                for index in range(len(window._workspace_sections)):
                    window._navigate_to_page(index)
                    app.processEvents()
                    assert window.pages.currentWidget() is not None
                    assert window.isVisible(), "Window disappeared during page navigation"
                window._navigate_to_page(5)
                video_tabs = window.pages.currentWidget()
                video_tabs.setCurrentIndex(0)
                # RC94-style browser is shown by default except in safe mode.
                assert window.video_browser_toggle.isChecked() is not safe
                assert window._video_browser_panel.isVisible() is not safe
                from vnvoice.video_tools import Cue
                window._video_append_cue(Cue(100, 1000, 'RC97 test', speaker='A'))
                table = window.video_cues
                ids = window._dialogue_ids()
                window.video_inspector_toggle.setChecked(False)
                window.timeline_toggle.setChecked(True)
                window._timeline_refresh()
                window.pro_timeline.canvas.select.emit(0)
                window.pro_timeline.inspect_cue.emit()
                app.processEvents()
                assert window._video_inspector_panel.isVisible()
                assert window.video_caption_edit.toPlainText() == 'RC97 test'
                for visible in (True, False, True, False):
                    window.video_browser_toggle.setChecked(visible)
                    app.processEvents()
                    assert window._video_browser_panel.isVisible() == visible
                    assert window.video_cues is table and window._dialogue_ids() == ids
                for visible in (True, False):
                    window.pro_timeline.set_track_visible(4, visible)
                    app.processEvents()
                    assert (4 not in window.pro_timeline.canvas.hidden_tracks) == visible
                    assert not window.pro_timeline.canvas.grab().isNull()
                nav = window._video_workspace_tabs
                assert not nav.isVisible(), 'Retired navigation must stay hidden'
                timeline = window.pro_timeline
                panel_states = tuple(t.isChecked() for t in (window.video_browser_toggle, window.video_inspector_toggle, window.timeline_toggle))
                for opened in (True, False, True, False):
                    window._video_options_toggle.setChecked(opened)
                    app.processEvents()
                    assert window._video_editor_surface.isVisible()
                    assert window.video_cues is table and window._dialogue_ids() == ids
                    assert window.pro_timeline is timeline
                    assert tuple(t.isChecked() for t in (window.video_browser_toggle, window.video_inspector_toggle, window.timeline_toggle)) == panel_states
                    assert window.video_audio_mode.isVisible() == opened
                    assert window.video_dub_voice.isVisible() == opened
                window._open_video_options('Phụ đề')
                app.processEvents()
                assert nav.tabText(nav.currentIndex()) == 'Biên tập'
                assert window._video_inspector_tabs.currentIndex() == 1
                assert window._subtitle_style_group.isVisible(), 'Subtitle controls not visible'
                timeline = window.pro_timeline
                for opened in (True, False, True):
                    window.timeline_toggle.setChecked(opened)
                    app.processEvents()
                    assert timeline is window.pro_timeline
                    assert timeline.isVisible() == opened, "Timeline visibility does not match toggle"
                    assert window._timeline_panel_open == opened
                for enabled in (True, False, True, False):
                    window.video_karaoke.setChecked(enabled)
                    app.processEvents()
                    assert window._subtitle_karaoke_color.isVisible() == enabled
                # Verify geometry for the actual font/size pair, not an abstract packing helper.
                assert window.video_font_name.isVisible() and window.video_font.isVisible()
                assert window.video_font_name.parentWidget() is window.video_font.parentWidget()
                assert not window.video_font_name.geometry().intersects(window.video_font.geometry())
                assert not window.grab().isNull(), "MainWindow rendering failed"
                assert not exceptions, exceptions
            except Exception:
                traceback.print_exc()
                app.exit(1)
                return

            def finish():
                nonlocal complete
                if not window.isVisible() or exceptions:
                    print("GUI startup failed: window disappeared or Qt callback error", file=sys.stderr)
                    app.exit(1)
                    return
                complete = True
                window.close()
            QTimer.singleShot(350, finish)

        try:
            try:
                main(smoke_check=smoke)
            except SystemExit as exc:
                if exc.code != 0:
                    return int(exc.code or 1)
            if not complete or exceptions:
                print("GUI startup failed: event loop exited before smoke check completed", file=sys.stderr)
                return 1
            print("MainWindow startup + navigation + Timeline + subtitle controls OK", flush=True)
            return 0
        finally:
            sys.excepthook = previous


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    raise SystemExit(run())
