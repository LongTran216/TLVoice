"""Small dialog for editing a mapping of registered same-reader voice variants."""
from pathlib import Path
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QComboBox,QPushButton,QFileDialog,QMessageBox,QLabel)
from .db import list_voices
from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from .emotional_dubbing import load_bank,atomic_json
from .emotion_review import LABELS

def edit_bank(parent, current):
    paths={v['name']:v['reference_path'] for v in list_voices() if Path(v['reference_path']).is_file()}
    names=list(paths)
    if not names: raise ValueError('Cần đăng ký mẫu giọng trước.')
    bank=load_bank(current) if current else {}
    dialog=QDialog(parent);dialog.setWindowTitle('Thư viện giọng cảm xúc');layout=QVBoxLayout(dialog)
    note=QLabel('Chỉ chọn các mẫu của cùng một người đọc đã cho phép sử dụng. Để trống sẽ dùng giọng gốc.');note.setWordWrap(True);layout.addWidget(note)
    form=QFormLayout();layout.addLayout(form);base=QComboBox();base.addItems(names);form.addRow('Giọng gốc',base)
    labels = {"neutral":"Bình thường", "happy":"Vui", "sad":"Buồn", "angry":"Tức giận", "fear":"Sợ hãi", "surprise":"Bất ngờ", "disgust":"Khó chịu"}
    fields={}
    for emotion in LABELS:
        if emotion=='unknown': continue
        field=QComboBox();field.addItem('Giọng gốc','');
        for name in names: field.addItem(name,name)
        fields[emotion]=field;form.addRow(labels.get(emotion, emotion),field)
    audio=QAudioOutput(dialog);player=QMediaPlayer(dialog);player.setAudioOutput(audio)
    preview=QComboBox();preview.addItem('Giọng gốc',''); [preview.addItem(labels.get(e,e),e) for e in fields];form.addRow('Nghe mẫu',preview)
    def play():
        name=fields[preview.currentData()].currentData() if preview.currentData() in fields else base.currentText()
        player.setSource(QUrl.fromLocalFile(str(Path(paths[name or base.currentText()]).resolve())));player.play()
    listen=QPushButton('Nghe thử mẫu');listen.clicked.connect(play);layout.addWidget(listen)
    stop=QPushButton('Dừng nghe');stop.clicked.connect(player.stop);layout.addWidget(stop);dialog.finished.connect(lambda *_:player.stop())
    state=[base.currentText()]
    def store():
        bank[state[0]]={e:f.currentData() for e,f in fields.items() if f.currentData()}
    def refresh():
        for e,f in fields.items(): f.setCurrentIndex(max(0,f.findData(bank.get(state[0],{}).get(e,''))))
    def change(name):
        store();state[0]=name;refresh()
    base.currentTextChanged.connect(change);refresh();result=[]
    def save():
        store();path,_=QFileDialog.getSaveFileName(dialog,'Lưu thư viện',current or 'emotion_bank.json','JSON (*.json)')
        if path:
            try: atomic_json(path,bank);result.append(path);dialog.accept()
            except Exception as exc: QMessageBox.warning(dialog,'Thư viện',str(exc))
    button=QPushButton('Lưu thư viện');button.clicked.connect(save);layout.addWidget(button);dialog.exec()
    return result[0] if result else None
