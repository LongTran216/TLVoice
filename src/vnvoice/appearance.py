"""Scoped wallpaper overlay; never changes text or media opacity."""
def panel_overlay(background, field, opacity):
    opacity = max(35, min(100, int(opacity)))
    if opacity == 100:
        return ''
    def rgba(color):
        rgb = [int(color[i:i+2], 16) for i in (1, 3, 5)]
        return f'rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, {round(opacity * 255 / 100)})'
    return (f'\nQStackedWidget#studioPages, QTabWidget::pane, QListWidget#studioNav '
            f'{{ background-color: {rgba(background)}; }}'
            f'\nQWidget#studioShell QGroupBox {{ background-color: transparent; }}'
            f'\nQWidget#studioShell QLineEdit, QWidget#studioShell QComboBox, '
            f'QWidget#studioShell QPlainTextEdit, QWidget#studioShell QTextEdit '
            f'{{ background-color: {rgba(field)}; }}'
            f'\nQWidget#studioShell QTextEdit QAbstractScrollArea::viewport, '
            f'QWidget#studioShell QPlainTextEdit QAbstractScrollArea::viewport '
            f'{{ background-color: transparent; }}')
