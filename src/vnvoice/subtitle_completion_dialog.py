"""Compact task chooser; no inference or project edits in the dialog."""
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QWidget, QFrame, QSizePolicy, QToolButton, QMenu)
from PySide6.QtCore import Qt
from .subtitle_completion import completion_commands


class SubtitleCompletionDialog(QDialog):
    def __init__(self, parent, status, report, actions):
        super().__init__(parent)
        self.action = None
        self.setWindowTitle('Hoàn thiện phụ đề')
        screen = parent.screen().availableGeometry()
        self.resize(min(640, int(screen.width()*.90)), min(440, int(screen.height()*.84)))
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10); root.setSpacing(6)
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame); root.addWidget(scroll, 1)
        panel = QWidget(); scroll.setWidget(panel)
        layout = QVBoxLayout(panel); layout.setContentsMargins(0, 0, 4, 0); layout.setSpacing(6)

        def text(value):
            label = QLabel(value); label.setTextFormat(Qt.PlainText); label.setWordWrap(True)
            return label

        def action_button(item, label):
            key, original, description = item
            button = QPushButton(label)
            button.setMinimumHeight(button.fontMetrics().height() + 10)
            button.setMinimumWidth(min(160, button.fontMetrics().horizontalAdvance(label) + 20))
            button.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
            button.setToolTip(original + '\n' + description)
            button.clicked.connect(lambda checked=False, k=key: self.choose(k))
            return button

        summary = text(status.get('compact_message', status.get('message', '')))
        summary.setStyleSheet('font-weight: 600;'); layout.addWidget(summary)
        for key in ('triage_message', 'quality_gate'):
            if status.get(key): layout.addWidget(text(status[key]))

        for note_text in status.get('setup_notes', ()):
            layout.addWidget(text(note_text))

        for item in actions:
            if item[0]=='risks':
                layout.addWidget(action_button(item,item[1]),0,Qt.AlignLeft)
        pipeline=next((a for a in actions if a[0]=='pipeline'),None)
        if pipeline and status.get('recommended_action')!='pipeline':
            layout.addWidget(action_button(pipeline,pipeline[1]),0,Qt.AlignLeft)
        primary, export, groups = completion_commands([a for a in actions if a[0]!='risks' and (a[0]!='pipeline' or status.get('recommended_action')=='pipeline')], status.get('recommended_action'))
        if primary:
            layout.addWidget(text('Bước tiếp theo · ' + status.get('recommendation_reason', 'Kiểm tra')))
            button = action_button(primary, primary[1])
            layout.addWidget(button, 0, Qt.AlignLeft)
        elif status.get('recommendation_reason'):
            layout.addWidget(text(status['recommendation_reason']))
        # Session controls must remain discoverable even if automatic collection
        # is unavailable. Keep every command in exactly one location.
        session = [item for _, items in groups for item in items
                   if item[0] in ('mixed_review', 'mixed_cancel')]
        if session:
            for item in session:
                layout.addWidget(action_button(item, item[1]), 0, Qt.AlignLeft)
            groups = [(heading, [item for item in items if item[0] not in
                       ('mixed_review', 'mixed_cancel')]) for heading, items in groups]
            groups = [(heading, items) for heading, items in groups if items]
        if groups:
            other = QToolButton(); other.setText('Tác vụ khác')
            other.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(other)
            for heading, items in groups:
                submenu = menu.addMenu(heading)
                for key, label, description in items:
                    action = submenu.addAction(label)
                    action.setToolTip(description)
                    action.triggered.connect(lambda checked=False, k=key: self.choose(k))
            other.setMenu(menu); layout.addWidget(other, 0, Qt.AlignLeft)
        details = QToolButton(); details.setText('Chi tiết kiểm chứng')
        details.setCheckable(True); details.setArrowType(Qt.RightArrow)
        details.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        layout.addWidget(details, 0, Qt.AlignLeft)
        note = text(report); note.hide(); layout.addWidget(note)
        def toggle(opened):
            note.setVisible(opened)
            details.setArrowType(Qt.DownArrow if opened else Qt.RightArrow)
        details.toggled.connect(toggle)
        layout.addStretch(1)
        footer = QHBoxLayout(); footer.setSpacing(6); footer.addStretch(1)
        if export: footer.addWidget(action_button(export, 'Xuất phụ đề'))
        close = QPushButton('Đóng'); close.clicked.connect(self.reject); footer.addWidget(close)
        root.addLayout(footer)

    def choose(self, key):
        self.action = key; self.accept()
