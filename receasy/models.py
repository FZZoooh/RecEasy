from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

SelectionMode = Literal["fullscreen", "rectangle", "freeform", "tracking"]


@dataclass(slots=True)
class Region:
    left: int
    top: int
    width: int
    height: int
    points: list[tuple[int, int]] | None = None

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class RecorderState:
    recording: bool = False
    selecting: bool = False
    mode: SelectionMode | None = None
    output: Path | None = None
    error: str | None = None
    tracking: bool = False
    target_found: bool | None = None
    tracking_confidence: float | None = None

    def as_dict(self) -> dict:
        result = asdict(self)
        result["output"] = str(self.output) if self.output else None
        return result
