import logging

from vnvoice.qt_logging import qt_message_level


def test_qt_info_is_not_misreported_as_warning():
    assert qt_message_level(4, "Qt multimedia with FFmpeg version 9.0.2") == logging.DEBUG


def test_known_windows_timer_downgrade_is_demoted_only():
    message = (
        "QEventDispatcherWin32Private::registerTimer: Failed to create a precise timer "
        "with interval 20 ms, downgrading to a coarse one..."
    )
    assert qt_message_level(1, message) == logging.DEBUG


def test_unrelated_qt_warning_remains_warning():
    assert qt_message_level(1, "QMediaPlayer: failed to load media") == logging.WARNING


def test_qt_errors_remain_errors():
    assert qt_message_level(2, "backend failure") == logging.ERROR
    assert qt_message_level(3, "fatal backend failure") == logging.CRITICAL


def test_unknown_message_mode_is_conservatively_warning():
    assert qt_message_level("unknown", "some message") == logging.WARNING
