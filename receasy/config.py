from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from platformdirs import user_config_dir, user_data_dir


@dataclass(slots=True)
class AppConfig:
    language: str = "zh_CN"
    rectangle_hotkey: str = "Ctrl+Shift+1"
    freeform_hotkey: str = "Ctrl+Shift+2"
    stop_hotkey: str = "Ctrl+Shift+0"
    output_dir: str = str(Path(user_data_dir("RecEasy", appauthor=False)) / "recordings")
    fps: int = 30
    record_system_audio: bool = True
    record_microphone: bool = False
    record_cursor: bool = False
    notifications_enabled: bool = True

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class ConfigStore:
    def __init__(self) -> None:
        self.path = Path(user_config_dir("RecEasy", appauthor=False)) / "config.json"
        self._lock = threading.Lock()
        self._config = self._load()

    def get(self) -> AppConfig:
        with self._lock:
            return AppConfig(**self._config.as_dict())

    def update(self, values: dict[str, Any]) -> AppConfig:
        allowed = set(AppConfig.__dataclass_fields__)
        unknown = set(values) - allowed
        if unknown:
            raise ValueError(f"Unknown settings: {', '.join(sorted(unknown))}")
        current = self.get().as_dict()
        current.update(values)
        current["fps"] = int(current["fps"])
        if current["language"] not in ("zh_CN", "en"):
            raise ValueError("language must be zh_CN or en")
        if current["fps"] not in (15, 24, 30, 60):
            raise ValueError("fps must be one of 15, 24, 30, 60")
        for key in ("rectangle_hotkey", "freeform_hotkey", "stop_hotkey"):
            if not str(current[key]).strip():
                raise ValueError(f"{key} cannot be empty")
        for key in ("record_system_audio", "record_microphone", "record_cursor", "notifications_enabled"):
            if not isinstance(current[key], bool):
                raise TypeError(f"{key} must be true or false")
        updated = AppConfig(**current)
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps(updated.as_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self._config = updated
        return self.get()

    def _load(self) -> AppConfig:
        try:
            values = json.loads(self.path.read_text(encoding="utf-8"))
            known = {k: v for k, v in values.items() if k in AppConfig.__dataclass_fields__}
            return AppConfig(**known)
        except (OSError, ValueError, TypeError):
            return AppConfig()


def pynput_hotkey(value: str) -> str:
    aliases = {"ctrl": "<ctrl>", "shift": "<shift>", "alt": "<alt>", "win": "<cmd>"}
    parts = [part.strip().lower() for part in value.split("+") if part.strip()]
    if len(parts) < 2:
        raise ValueError(f"Invalid hotkey: {value}")
    return "+".join(aliases.get(part, part) for part in parts)
