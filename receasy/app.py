from __future__ import annotations

import json
import socketserver
import sys
import threading
from pathlib import Path

from pynput import keyboard
from PySide6.QtCore import QObject, Qt, QUrl, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QDesktopServices,
    QFont,
    QGuiApplication,
    QIcon,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import QApplication, QDialog, QMenu, QSystemTrayIcon
from send2trash import send2trash

from .config import ConfigStore, pynput_hotkey
from .coordinates import ScreenTransform
from .dialogs import SaveRecordingDialog
from .ipc import HOST, PORT
from .models import RecorderState, Region
from .recorder import ScreenRecorder
from .selector import SelectionOverlay
from .settings import SettingsDialog
from .ui import MiniToolbar, RecordingFrame


class Commands(QObject):
    select_requested = Signal(str)
    stop_requested = Signal()
    settings_requested = Signal()
    open_directory_requested = Signal()
    config_changed = Signal()
    tracking_toggle_requested = Signal(bool)
    toolbar_visibility_requested = Signal(bool)


class Controller(QObject):
    def __init__(self, app: QApplication) -> None:
        super().__init__()
        self.app = app
        self.state = RecorderState()
        self.config_store = ConfigStore()
        config = self.config_store.get()
        self.recorder = ScreenRecorder(
            fps=config.fps,
            record_system_audio=config.record_system_audio,
            record_microphone=config.record_microphone,
        )
        self.output_dir = config.output_dir
        self.commands = Commands()
        self.commands.select_requested.connect(self.select)
        self.commands.stop_requested.connect(self.stop)
        self.commands.settings_requested.connect(self.show_settings)
        self.commands.open_directory_requested.connect(self.open_output_directory)
        self.commands.config_changed.connect(self.reload_config)
        self.commands.tracking_toggle_requested.connect(self.set_tracking)
        self.commands.toolbar_visibility_requested.connect(self.set_toolbar_visible)
        self.recorder.stopped.connect(self._finished)
        self.recorder.failed.connect(self._failed)
        self.recorder.tracking_updated.connect(self._tracking_updated)
        self.recorder.warning.connect(
            lambda message: self.tray.showMessage("RecEasy 音频提示", message)
        )
        self.overlay = self.settings_dialog = self.hotkeys = None
        self.recording_frame = None
        self.capture_transform: ScreenTransform | None = None
        self._setup_tray()
        self._setup_toolbar()
        self.reload_config()

    def _setup_tray(self) -> None:
        self.tray, menu = QSystemTrayIcon(self._create_tray_icon(), self), QMenu()
        for label, mode in (
            ("开始全屏录制", "fullscreen"),
            ("开始矩形录屏", "rectangle"),
            ("开始自由区域录屏", "freeform"),
            ("开始追踪录屏", "tracking"),
        ):
            action = QAction(label, menu)
            action.triggered.connect(lambda checked=False, value=mode: self.select(value))
            menu.addAction(action)
        self.stop_action = QAction("停止录制", menu)
        self.stop_action.triggered.connect(self.stop)
        self.stop_action.setEnabled(False)
        menu.addAction(self.stop_action)
        menu.addSeparator()
        show_toolbar = QAction("显示圆盘", menu)
        show_toolbar.triggered.connect(lambda: self.set_toolbar_visible(True))
        menu.addAction(show_toolbar)
        open_directory = QAction("打开录屏目录", menu)
        open_directory.triggered.connect(self.open_output_directory)
        menu.addAction(open_directory)
        settings = QAction("设置…", menu)
        settings.triggered.connect(self.show_settings)
        menu.addAction(settings)
        quit_action = QAction("退出", menu)
        quit_action.triggered.connect(self.app.quit)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("RecEasy")
        self.tray.show()

    def _setup_toolbar(self) -> None:
        self.toolbar = MiniToolbar()
        self.toolbar.fullscreen_requested.connect(self.start_fullscreen)
        self.toolbar.rectangle_requested.connect(lambda: self.select("rectangle"))
        self.toolbar.freeform_requested.connect(lambda: self.select("freeform"))
        self.toolbar.tracking_requested.connect(lambda: self.select("tracking"))
        self.toolbar.stop_requested.connect(self.stop)
        self.toolbar.settings_requested.connect(self.show_settings)
        self.toolbar.hidden_requested.connect(lambda: self.set_toolbar_visible(False))
        self.toolbar.adjustSize()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.toolbar.move(
            screen.right() - self.toolbar.width() - 24, screen.bottom() - self.toolbar.height() - 24
        )
        self.toolbar.show()

    def set_toolbar_visible(self, visible: bool) -> None:
        if visible:
            self.toolbar.show()
            self.toolbar.raise_()
            self.toolbar.activateWindow()
        else:
            self.toolbar.hide()

    @staticmethod
    def _create_tray_icon() -> QIcon:
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#2563EB"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(4, 4, 56, 56, 15, 15)
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Segoe UI", 30, QFont.Weight.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "R")
        painter.end()
        return QIcon(pixmap)

    def reload_config(self) -> None:
        config = self.config_store.get()
        self.recorder.fps, self.output_dir = config.fps, config.output_dir
        self.recorder.record_system_audio = config.record_system_audio
        self.recorder.record_microphone = config.record_microphone
        if self.hotkeys:
            self.hotkeys.stop()
        try:
            self.hotkeys = keyboard.GlobalHotKeys(
                {
                    pynput_hotkey(config.rectangle_hotkey): lambda: (
                        self.commands.select_requested.emit("rectangle")
                    ),
                    pynput_hotkey(config.freeform_hotkey): lambda: (
                        self.commands.select_requested.emit("freeform")
                    ),
                    pynput_hotkey(config.stop_hotkey): self.commands.stop_requested.emit,
                }
            )
            self.hotkeys.start()
        except Exception as exc:
            self.hotkeys = None
            self.tray.showMessage("RecEasy 快捷键错误", str(exc))

    def show_settings(self) -> None:
        if self.settings_dialog and self.settings_dialog.isVisible():
            self.settings_dialog.activateWindow()
            return
        self.settings_dialog = SettingsDialog(self.config_store)
        self.settings_dialog.saved.connect(self.reload_config)
        self.settings_dialog.show()
        self.settings_dialog.activateWindow()

    def open_output_directory(self) -> None:
        folder = Path(self.output_dir)
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def start_fullscreen(self) -> None:
        if self.recorder.active or self.state.selecting:
            return
        geometry = QGuiApplication.primaryScreen().geometry()
        self.state.mode = "fullscreen"
        self._start(Region(geometry.x(), geometry.y(), geometry.width(), geometry.height()))

    def select(self, mode: str) -> None:
        if mode == "fullscreen":
            self.start_fullscreen()
            return
        if self.recorder.active or self.state.selecting:
            return
        self.state.selecting, self.state.mode = True, mode
        self.overlay = SelectionOverlay(mode)
        self.overlay.selected.connect(self._start)
        self.overlay.cancelled.connect(self._cancelled)
        self.overlay.show()
        self.overlay.activateWindow()

    def _start(self, region) -> None:
        self.state.selecting = False
        try:
            self.recorder.output_dir = self.output_dir
            self.capture_transform = ScreenTransform.for_region(region)
            capture_region = self.capture_transform.to_physical(region)
            self.state.output = self.recorder.start(
                capture_region, tracking=self.state.mode == "tracking"
            )
            self.state.recording = True
            self.state.tracking = self.state.mode == "tracking"
            self.state.target_found = True if self.state.tracking else None
            self.stop_action.setEnabled(True)
            self.toolbar.set_recording(True)
            self.recording_frame = RecordingFrame(region)
            self.recording_frame.region_moved.connect(self._frame_moved)
            self.recording_frame.show()
            self.tray.showMessage("RecEasy", "录制已开始，可拖动红色边框移动区域")
        except Exception as exc:
            self._failed(str(exc))

    def _frame_moved(self, region: Region) -> None:
        if self.capture_transform:
            self.recorder.update_region(self.capture_transform.to_physical(region))

    def _tracking_updated(self, left: int, top: int, confidence: float, found: bool) -> None:
        self.state.target_found = found
        self.state.tracking_confidence = round(confidence, 3)
        if self.recording_frame and self.capture_transform:
            logical_left, logical_top = self.capture_transform.position_to_logical(left, top)
            self.recording_frame.set_tracked_position(logical_left, logical_top, found)

    def set_tracking(self, enabled: bool) -> None:
        self.recorder.set_tracking(enabled)
        self.state.tracking = enabled
        self.state.target_found = True if enabled else None

    def stop(self) -> None:
        self.recorder.stop()

    def _cancelled(self) -> None:
        self.state.selecting = False

    def _finished(self, output: str) -> None:
        self.state.recording = False
        self.stop_action.setEnabled(False)
        self.toolbar.set_recording(False)
        if self.recording_frame:
            self.recording_frame.close()
            self.recording_frame = None
        path = Path(output)
        dialog = SaveRecordingDialog(path)
        result = dialog.exec()
        if result == SaveRecordingDialog.DISCARD:
            self.discard_last()
            self.tray.showMessage("RecEasy", "录屏已移入回收站")
            return
        if result == QDialog.Accepted and dialog.filename() != path.stem:
            try:
                path = self.rename_last(dialog.filename())
            except (OSError, ValueError) as exc:
                self.tray.showMessage("RecEasy 重命名失败", str(exc))
        self.state.output = path
        self.tray.showMessage("RecEasy", f"已保存：{path}")

    def discard_last(self) -> str:
        if self.state.recording:
            raise ValueError("请先停止当前录制")
        if not self.state.output:
            raise ValueError("还没有可删除的录屏文件")
        source = Path(self.state.output)
        if not source.exists():
            raise ValueError("录屏文件不存在")
        send2trash(str(source))
        self.state.output = None
        return str(source)

    def rename_last(self, name: str) -> Path:
        if not self.state.output:
            raise ValueError("还没有可重命名的录屏文件")
        clean = name.strip()
        if clean.lower().endswith(".mp4"):
            clean = clean[:-4].strip()
        if not clean or any(char in clean for char in '<>:"/\\|?*'):
            raise ValueError("文件名为空或包含 Windows 不允许的字符")
        source = Path(self.state.output)
        target = source.with_name(f"{clean}.mp4")
        if target.exists() and target != source:
            raise ValueError("同名文件已经存在")
        source.rename(target)
        self.state.output = target
        return target

    def _failed(self, error: str) -> None:
        self.state.recording = self.state.selecting = False
        self.state.error = error
        self.stop_action.setEnabled(False)
        self.toolbar.set_recording(False)
        if self.recording_frame:
            self.recording_frame.close()
            self.recording_frame = None
        self.tray.showMessage("RecEasy 错误", error)


class Handler(socketserver.StreamRequestHandler):
    controller: Controller

    def handle(self) -> None:
        try:
            message = json.loads(self.rfile.readline().decode("utf-8"))
            command = message.get("command")
            if command == "status":
                result = {"ok": True, "state": self.controller.state.as_dict()}
            elif command == "select" and message.get("mode") in (
                "fullscreen",
                "rectangle",
                "freeform",
                "tracking",
            ):
                self.controller.commands.select_requested.emit(message["mode"])
                result = {"ok": True, "message": "selection opened"}
            elif command == "stop":
                self.controller.commands.stop_requested.emit()
                result = {"ok": True, "message": "stop requested"}
            elif command == "discard_last_recording":
                discarded = self.controller.discard_last()
                result = {"ok": True, "discarded": discarded, "recoverable": True}
            elif command == "show_settings":
                self.controller.commands.settings_requested.emit()
                result = {"ok": True, "message": "settings opened"}
            elif command == "open_output_directory":
                self.controller.commands.open_directory_requested.emit()
                result = {"ok": True, "directory": self.controller.output_dir}
            elif command == "rename_last_recording" and isinstance(message.get("name"), str):
                path = self.controller.rename_last(message["name"])
                result = {"ok": True, "output": str(path)}
            elif command == "set_tracking" and isinstance(message.get("enabled"), bool):
                self.controller.commands.tracking_toggle_requested.emit(message["enabled"])
                result = {"ok": True, "tracking": message["enabled"]}
            elif command in ("show_toolbar", "hide_toolbar"):
                visible = command == "show_toolbar"
                self.controller.commands.toolbar_visibility_requested.emit(visible)
                result = {"ok": True, "visible": visible}
            elif command == "get_settings":
                result = {"ok": True, "settings": self.controller.config_store.get().as_dict()}
            elif command == "set_settings" and isinstance(message.get("settings"), dict):
                config = self.controller.config_store.update(message["settings"])
                self.controller.commands.config_changed.emit()
                result = {"ok": True, "settings": config.as_dict()}
            else:
                result = {"ok": False, "error": "unknown command"}
        except Exception as exc:
            result = {"ok": False, "error": str(exc)}
        self.wfile.write(json.dumps(result, ensure_ascii=False).encode("utf-8") + b"\n")


def main() -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    controller = Controller(app)
    Handler.controller = controller
    server = socketserver.ThreadingTCPServer((HOST, PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    exit_code = app.exec()
    if controller.hotkeys:
        controller.hotkeys.stop()
    server.shutdown()
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
