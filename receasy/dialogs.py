from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

_TEXT = {
    "zh_CN": {
        "complete": "录制完成",
        "hint": "视频已安全保存到\n{folder}",
        "discard": "删除录屏",
        "keep": "保留默认名称",
        "save": "保存名称",
        "question": "确定不保存这次录屏吗？文件会移入回收站。",
    },
    "en": {
        "complete": "Recording complete",
        "hint": "Your video is safely saved in\n{folder}",
        "discard": "Discard recording",
        "keep": "Keep default name",
        "save": "Save name",
        "question": "Discard this recording? It will be moved to the Recycle Bin.",
    },
}


class SaveRecordingDialog(QDialog):
    DISCARD = 2

    def __init__(self, output: Path, language: str = "zh_CN") -> None:
        super().__init__()
        labels = _TEXT.get(language, _TEXT["zh_CN"])
        self.labels = labels
        self.setWindowTitle(labels["complete"])
        self.setFixedWidth(560)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setStyleSheet("""
            QDialog { background: #F7F8FC; }
            QLabel#title { color: #171923; font: 600 20px 'Segoe UI'; }
            QLabel#hint { color: #697084; font: 12px 'Segoe UI'; }
            QLineEdit { background: white; color: #171923; border: 1px solid #D8DCE7;
                border-radius: 9px; padding: 10px 12px; font: 14px 'Segoe UI'; }
            QLineEdit:focus { border: 2px solid #2563EB; }
            QPushButton { border: 0; border-radius: 8px; padding: 9px 18px;
                font: 13px 'Segoe UI'; background: #E8EAF1; color: #313647; }
            QPushButton#save { background: #2563EB; color: white; font-weight: 600; }
            QPushButton#discard { background: transparent; color: #C9364D; }
            QPushButton:hover { background: #DDE1EB; }
            QPushButton#save:hover { background: #1D4ED8; }
            QPushButton#discard:hover { background: #FDE8EC; }
        """)
        title = QLabel(labels["complete"])
        title.setObjectName("title")
        hint = QLabel(labels["hint"].format(folder=output.parent))
        hint.setObjectName("hint")
        self.name = QLineEdit(output.stem)
        self.name.selectAll()
        discard = QPushButton(labels["discard"])
        cancel, save = QPushButton(labels["keep"]), QPushButton(labels["save"])
        discard.setMinimumWidth(150)
        cancel.setMinimumWidth(180)
        save.setMinimumWidth(110)
        discard.setObjectName("discard")
        save.setObjectName("save")
        discard.clicked.connect(self._confirm_discard)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.accept)
        self.name.returnPressed.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addWidget(discard)
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addWidget(self.name)
        layout.addLayout(buttons)

    def _confirm_discard(self) -> None:
        answer = QMessageBox.question(
            self,
            self.labels["discard"],
            self.labels["question"],
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.done(self.DISCARD)

    def filename(self) -> str:
        return self.name.text().strip()
