"""Focused Qt message classification for readable Windows startup logs."""
from __future__ import annotations

import logging
import re

# Qt 6.12.1 started reporting this fallback as a warning. The timer still
# falls back to CoarseTimer as it did before; only the new repetitive notice
# is demoted. Other Qt warnings/errors remain visible.
_TIMER_DOWNGRADE = re.compile(
    r"^QEventDispatcherWin32Private::registerTimer: Failed to create a precise timer "
    r"with interval \d+ ms, downgrading to a coarse one\.\.\.$"
)

# Values from QtMsgType: Debug=0, Warning=1, Critical=2, Fatal=3, Info=4.
_LEVELS = {
    0: logging.DEBUG,
    1: logging.WARNING,
    2: logging.ERROR,
    3: logging.CRITICAL,
    4: logging.INFO,
}


def qt_message_level(mode, message: str) -> int:
    """Map QtMsgType to Python logging, filtering only the known timer notice."""
    message = str(message)
    if _TIMER_DOWNGRADE.fullmatch(message):
        return logging.DEBUG
    if message.startswith("Qt multimedia with FFmpeg version "):
        return logging.DEBUG
    value = getattr(mode, "value", mode)
    try:
        value = int(value)
    except (TypeError, ValueError):
        return logging.WARNING
    return _LEVELS.get(value, logging.WARNING)


def qt_message_handler(mode, context, message: str) -> None:
    """Qt message handler; preserve warnings/errors except known timer fallback."""
    level = qt_message_level(mode, message)
    logging.log(level, "Qt: %s", message)
