from __future__ import annotations

import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import mss
import numpy as np
from platformdirs import user_videos_dir
from PySide6.QtCore import QObject, Signal

from .audio import AudioCapture, mux_audio
from .cursor import CursorOverlay
from .models import Region
from .tracking import GlobalSubjectTracker, TrackingResult


class ScreenRecorder(QObject):
    stopped = Signal(str)
    failed = Signal(str)
    tracking_updated = Signal(int, int, float, bool)
    warning = Signal(str)

    def __init__(
        self,
        fps: int = 30,
        output_dir: str | None = None,
        record_system_audio: bool = True,
        record_microphone: bool = False,
        record_cursor: bool = False,
    ) -> None:
        super().__init__()
        self.fps = fps
        self.output_dir = output_dir
        self.record_system_audio = record_system_audio
        self.record_microphone = record_microphone
        self.record_cursor = record_cursor
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._startup_error: str | None = None
        self._thread: threading.Thread | None = None
        self._region_lock = threading.Lock()
        self._region: Region | None = None
        self._tracking = False
        self._subject_tracker: GlobalSubjectTracker | None = None
        self.output: Path | None = None

    @property
    def active(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def start(self, region: Region, tracking: bool = False) -> Path:
        if self.active:
            raise RuntimeError("已经在录制")
        if not shutil.which("ffmpeg"):
            raise RuntimeError("找不到 ffmpeg，请安装并加入 PATH")
        folder = Path(self.output_dir) if self.output_dir else Path(user_videos_dir()) / "RecEasy"
        folder.mkdir(parents=True, exist_ok=True)
        self.output = folder / f"RecEasy-{datetime.now():%Y%m%d-%H%M%S}.mp4"
        self._stop.clear()
        self._ready.clear()
        self._startup_error = None
        with self._region_lock:
            self._region = region
            self._tracking = tracking
        self._thread = threading.Thread(target=self._run, args=(region,), daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout=8):
            self._stop.set()
            raise RuntimeError("录制引擎启动超时")
        if self._startup_error:
            raise RuntimeError(self._startup_error)
        return self.output

    def stop(self) -> None:
        self._stop.set()

    def set_tracking(self, enabled: bool) -> None:
        with self._region_lock:
            self._tracking = enabled
        if self._subject_tracker:
            self._subject_tracker.set_enabled(enabled)

    def update_region(self, region: Region) -> None:
        with self._region_lock:
            self._region = region
        if self._subject_tracker:
            self._subject_tracker.reposition(region)

    def _run(self, initial: Region) -> None:
        assert self.output
        width, height = initial.width // 2 * 2, initial.height // 2 * 2
        audio_enabled = self.record_system_audio or self.record_microphone
        video_path = self.output.with_suffix(".video.mp4") if audio_enabled else self.output
        command = [
            "ffmpeg",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "bgra",
            "-video_size",
            f"{width}x{height}",
            "-framerate",
            str(self.fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            str(video_path),
        ]
        process = None
        audio = (
            AudioCapture(
                self.output.with_suffix(".audio"),
                self.record_system_audio,
                self.record_microphone,
            )
            if audio_enabled
            else None
        )
        try:
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=creationflags,
            )
            if audio:
                audio.start()
            cursor = CursorOverlay() if self.record_cursor else None
            mask = self._mask(initial, width, height)
            interval = 1 / self.fps
            with mss.mss() as capture:
                with self._region_lock:
                    tracking = self._tracking
                if tracking:
                    template = np.asarray(
                        capture.grab(
                            {
                                "left": initial.left,
                                "top": initial.top,
                                "width": width,
                                "height": height,
                            }
                        )
                    ).copy()
                    self._subject_tracker = GlobalSubjectTracker(
                        template, initial, self._on_tracking_result, self._stop
                    )
                    self._subject_tracker.start()
                self._ready.set()
                deadline = time.perf_counter()
                while not self._stop.is_set():
                    with self._region_lock:
                        current = self._region
                        tracking = self._tracking
                        assert current is not None
                        left, top = current.left, current.top
                    frame = np.asarray(
                        capture.grab({"left": left, "top": top, "width": width, "height": height})
                    )
                    if cursor is not None and cursor.available:
                        cursor.draw(frame, left, top)
                    if mask is not None:
                        frame[~mask] = (0, 0, 0, 255)
                    assert process.stdin
                    process.stdin.write(frame.tobytes())
                    deadline = max(deadline + interval, time.perf_counter())
                    self._stop.wait(max(0, deadline - time.perf_counter()))
            audio_tracks = audio.stop() if audio else []
            if self._subject_tracker:
                self._subject_tracker.join()
                self._subject_tracker = None
            assert process.stdin
            process.stdin.close()
            process.wait(timeout=15)
            if process.returncode:
                raise RuntimeError(f"ffmpeg 退出码 {process.returncode}")
            if audio:
                try:
                    mux_audio(video_path, self.output, audio_tracks)
                except Exception as exc:
                    video_path.replace(self.output)
                    audio.errors.append(str(exc))
                finally:
                    audio.cleanup()
                if audio.errors:
                    self.warning.emit("；".join(audio.errors))
            self.stopped.emit(str(self.output))
        except Exception as exc:
            if audio:
                audio.stop()
                audio.cleanup()
            self._startup_error = str(exc)
            self._ready.set()
            if process and process.poll() is None:
                process.kill()
            self.failed.emit(str(exc))

    def _on_tracking_result(self, result: TrackingResult) -> None:
        with self._region_lock:
            if self._region:
                dx, dy = result.left - self._region.left, result.top - self._region.top
                self._region.left, self._region.top = result.left, result.top
                if self._region.points:
                    self._region.points = [(x + dx, y + dy) for x, y in self._region.points]
        self.tracking_updated.emit(result.left, result.top, result.confidence, result.found)

    @staticmethod
    def _mask(region: Region, width: int, height: int) -> np.ndarray | None:
        if not region.points:
            return None
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QColor, QImage, QPainter, QPolygon

        image = QImage(width, height, QImage.Format_Grayscale8)
        image.fill(0)
        painter = QPainter(image)
        painter.setBrush(QColor(255, 255, 255))
        local = [QPoint(x - region.left, y - region.top) for x, y in region.points]
        painter.drawPolygon(QPolygon(local))
        painter.end()
        raw = np.frombuffer(image.bits(), dtype=np.uint8, count=image.sizeInBytes())
        return raw.reshape(height, image.bytesPerLine())[:, :width].copy() > 0
