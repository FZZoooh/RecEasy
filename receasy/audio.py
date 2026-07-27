from __future__ import annotations

import subprocess
import sys
import threading
import wave
from pathlib import Path

import numpy as np
import soundcard as sc


class AudioCapture:
    SAMPLE_RATE = 48_000
    BLOCK_SIZE = 2_048

    def __init__(self, base_path: Path, system_audio: bool, microphone: bool) -> None:
        self.base_path = base_path
        self.system_audio = system_audio
        self.microphone = microphone
        self.stop_event = threading.Event()
        self.threads: list[threading.Thread] = []
        self.paths: list[Path] = []
        self.errors: list[str] = []

    def start(self) -> None:
        self.stop_event.clear()
        if self.system_audio:
            try:
                speaker = sc.default_speaker()
                if speaker is None:
                    raise RuntimeError("没有默认系统输出设备")
                device = sc.get_microphone(speaker.id, include_loopback=True)
                self._start_device(device, self.base_path.with_suffix(".system.wav"), 2, "系统声音")
            except Exception as exc:
                self.errors.append(f"系统声音：{exc}")
        if self.microphone:
            try:
                device = sc.default_microphone()
                if device is None:
                    raise RuntimeError("没有默认麦克风")
                self._start_device(
                    device, self.base_path.with_suffix(".microphone.wav"), 1, "麦克风"
                )
            except Exception as exc:
                self.errors.append(f"麦克风：{exc}")

    def _start_device(self, device, path: Path, channels: int, label: str) -> None:
        thread = threading.Thread(
            target=self._record, args=(device, path, channels, label), daemon=True
        )
        self.paths.append(path)
        self.threads.append(thread)
        thread.start()

    def _record(self, device, path: Path, channels: int, label: str) -> None:
        try:
            with wave.open(str(path), "wb") as output:
                output.setnchannels(channels)
                output.setsampwidth(2)
                output.setframerate(self.SAMPLE_RATE)
                with device.recorder(
                    samplerate=self.SAMPLE_RATE, channels=channels, blocksize=self.BLOCK_SIZE
                ) as recorder:
                    while not self.stop_event.is_set():
                        block = recorder.record(numframes=self.BLOCK_SIZE)
                        pcm = (np.clip(block, -1.0, 1.0) * 32767).astype("<i2")
                        output.writeframes(pcm.tobytes())
        except Exception as exc:
            self.errors.append(f"{label}：{exc}")
            path.unlink(missing_ok=True)

    def stop(self) -> list[Path]:
        self.stop_event.set()
        for thread in self.threads:
            thread.join(timeout=3)
        return [path for path in self.paths if path.exists() and path.stat().st_size > 44]

    def cleanup(self) -> None:
        for path in self.paths:
            path.unlink(missing_ok=True)


def mux_audio(video: Path, output: Path, audio_tracks: list[Path]) -> None:
    if not audio_tracks:
        video.replace(output)
        return
    command = ["ffmpeg", "-y", "-i", str(video)]
    for track in audio_tracks:
        command.extend(["-i", str(track)])
    if len(audio_tracks) == 1:
        command.extend(["-map", "0:v:0", "-map", "1:a:0"])
    else:
        inputs = "".join(f"[{index}:a]" for index in range(1, len(audio_tracks) + 1))
        command.extend(
            [
                "-filter_complex",
                f"{inputs}amix=inputs={len(audio_tracks)}:duration=longest:normalize=0[a]",
                "-map",
                "0:v:0",
                "-map",
                "[a]",
            ]
        )
    command.extend(["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(output)])
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    completed = subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
        check=False,
    )
    if completed.returncode:
        raise RuntimeError(f"音视频合成失败，FFmpeg 退出码 {completed.returncode}")
    video.unlink(missing_ok=True)
