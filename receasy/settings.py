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


class SettingsDialog(QDialog):
    saved = Signal()

    def __init__(self, store: ConfigStore) -> None:
        super().__init__()
        self.store = store
        self.setWindowTitle("RecEasy 设置")
        self.setMinimumWidth(420)
        self.setStyleSheet("""
            QDialog { background: #F7F8FC; }
            QLabel { color: #34394A; font: 13px 'Segoe UI'; }
            QLineEdit, QComboBox { background: white; color: #171923; border: 1px solid #D8DCE7;
                border-radius: 8px; padding: 8px 10px; min-height: 18px; }
            QLineEdit:focus, QComboBox:focus { border: 2px solid #2563EB; }
            QPushButton { border: 0; border-radius: 8px; padding: 9px 16px;
                background: #E4E7EF; color: #303547; }
            QPushButton:hover { background: #D8DCE7; }
        """)
        config = store.get()
        self.rectangle = QLineEdit(config.rectangle_hotkey)
        self.freeform = QLineEdit(config.freeform_hotkey)
        self.stop = QLineEdit(config.stop_hotkey)
        self.output = QLineEdit(config.output_dir)
        browse = QPushButton("浏览…")
        browse.clicked.connect(self._browse)
        output_row = QHBoxLayout()
        output_row.addWidget(self.output)
        output_row.addWidget(browse)
        self.fps = QComboBox()
        self.fps.addItems(["15", "24", "30", "60"])
        self.fps.setCurrentText(str(config.fps))
        self.system_audio = QCheckBox("录制系统声音")
        self.system_audio.setChecked(config.record_system_audio)
        self.microphone = QCheckBox("录制麦克风")
        self.microphone.setChecked(config.record_microphone)
        form = QFormLayout()
        form.addRow("矩形录屏快捷键", self.rectangle)
        form.addRow("自由区域快捷键", self.freeform)
        form.addRow("停止录制快捷键", self.stop)
        form.addRow("保存目录", output_row)
        form.addRow("帧率", self.fps)
        form.addRow("音频", self.system_audio)
        form.addRow("", self.microphone)
        save, cancel = QPushButton("保存"), QPushButton("取消")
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
        folder = QFileDialog.getExistingDirectory(self, "选择保存目录", self.output.text())
        if folder:
            self.output.setText(folder)

    def _save(self) -> None:
        try:
            self.store.update(
                {
                    "rectangle_hotkey": self.rectangle.text().strip(),
                    "freeform_hotkey": self.freeform.text().strip(),
                    "stop_hotkey": self.stop.text().strip(),
                    "output_dir": self.output.text().strip(),
                    "fps": int(self.fps.currentText()),
                    "record_system_audio": self.system_audio.isChecked(),
                    "record_microphone": self.microphone.isChecked(),
                }
            )
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "无法保存", str(exc))
            return
        self.saved.emit()
        self.accept()
