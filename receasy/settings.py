from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from .config import ConfigStore

_TEXT = {
    "zh_CN": {
        "title": "RecEasy 设置",
        "browse": "浏览…",
        "rectangle": "矩形录屏快捷键",
        "freeform": "自由区域快捷键",
        "stop": "停止录制快捷键",
        "output": "保存目录",
        "fps": "帧率",
        "audio": "音频",
        "system": "录制系统声音",
        "microphone": "录制麦克风",
        "video": "视频",
        "cursor": "录制鼠标指针",
        "notifications": "通知",
        "notify": "显示托盘通知",
        "save": "保存",
        "cancel": "取消",
        "folder": "选择保存目录",
        "failed": "无法保存",
    },
    "en": {
        "title": "RecEasy Settings",
        "browse": "Browse…",
        "rectangle": "Rectangle hotkey",
        "freeform": "Freeform hotkey",
        "stop": "Stop recording hotkey",
        "output": "Output folder",
        "fps": "Frame rate",
        "audio": "Audio",
        "system": "Record system audio",
        "microphone": "Record microphone",
        "video": "Video",
        "cursor": "Record mouse cursor",
        "notifications": "Notifications",
        "notify": "Show tray notifications",
        "save": "Save",
        "cancel": "Cancel",
        "folder": "Choose output folder",
        "failed": "Unable to save",
    },
}


class SettingsDialog(QDialog):
    saved = Signal()

    def __init__(self, store: ConfigStore) -> None:
        super().__init__()
        self.store = store
        config = store.get()
        labels = _TEXT.get(config.language, _TEXT["zh_CN"])
        self.labels = labels
        self.setWindowTitle(labels["title"])
        self.setMinimumWidth(440)
        self.setStyleSheet("""
            QDialog { background: #F7F8FC; }
            QLabel, QCheckBox { color: #34394A; font: 13px 'Segoe UI'; }
            QLineEdit, QComboBox { background: white; color: #171923; border: 1px solid #D8DCE7;
                border-radius: 8px; padding: 8px 10px; min-height: 18px; }
            QLineEdit:focus, QComboBox:focus { border: 2px solid #2563EB; }
            QPushButton { border: 0; border-radius: 8px; padding: 9px 16px;
                background: #E4E7EF; color: #303547; }
            QPushButton:hover { background: #D8DCE7; }
        """)
        self.language = QComboBox()
        self.language.addItem("简体中文", "zh_CN")
        self.language.addItem("English", "en")
        self.language.setCurrentIndex(max(0, self.language.findData(config.language)))
        self.rectangle = QLineEdit(config.rectangle_hotkey)
        self.freeform = QLineEdit(config.freeform_hotkey)
        self.stop = QLineEdit(config.stop_hotkey)
        self.output = QLineEdit(config.output_dir)
        browse = QPushButton(labels["browse"])
        browse.clicked.connect(self._browse)
        output_row = QHBoxLayout()
        output_row.addWidget(self.output)
        output_row.addWidget(browse)
        self.fps = QComboBox()
        self.fps.addItems(["15", "24", "30", "60"])
        self.fps.setCurrentText(str(config.fps))
        self.system_audio = QCheckBox(labels["system"])
        self.system_audio.setChecked(config.record_system_audio)
        self.microphone = QCheckBox(labels["microphone"])
        self.microphone.setChecked(config.record_microphone)
        self.cursor = QCheckBox(labels["cursor"])
        self.cursor.setChecked(config.record_cursor)
        self.notifications = QCheckBox(labels["notify"])
        self.notifications.setChecked(config.notifications_enabled)
        form = QFormLayout()
        form.addRow("语言 / Language", self.language)
        form.addRow(labels["rectangle"], self.rectangle)
        form.addRow(labels["freeform"], self.freeform)
        form.addRow(labels["stop"], self.stop)
        form.addRow(labels["output"], output_row)
        form.addRow(labels["fps"], self.fps)
        form.addRow(labels["audio"], self.system_audio)
        form.addRow("", self.microphone)
        form.addRow(labels["video"], self.cursor)
        form.addRow(labels["notifications"], self.notifications)
        save, cancel = QPushButton(labels["save"]), QPushButton(labels["cancel"])
        save.clicked.connect(self._save)
        cancel.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, self.labels["folder"], self.output.text())
        if folder:
            self.output.setText(folder)

    def _save(self) -> None:
        try:
            self.store.update(
                {
                    "language": self.language.currentData(),
                    "rectangle_hotkey": self.rectangle.text().strip(),
                    "freeform_hotkey": self.freeform.text().strip(),
                    "stop_hotkey": self.stop.text().strip(),
                    "output_dir": self.output.text().strip(),
                    "fps": int(self.fps.currentText()),
                    "record_system_audio": self.system_audio.isChecked(),
                    "record_microphone": self.microphone.isChecked(),
                    "record_cursor": self.cursor.isChecked(),
                    "notifications_enabled": self.notifications.isChecked(),
                }
            )
        except (ValueError, TypeError, OSError) as exc:
            QMessageBox.warning(self, self.labels["failed"], str(exc))
            return
        self.saved.emit()
        self.accept()
