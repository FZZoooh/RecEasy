from pathlib import Path

import pytest

from receasy.config import AppConfig, ConfigStore, pynput_hotkey


def test_default_output_is_inside_app_data() -> None:
    output = Path(AppConfig().output_dir)
    assert output.name == "recordings"
    assert output.parent.name == "RecEasy"


def test_hotkey_conversion() -> None:
    assert pynput_hotkey("Ctrl+Shift+1") == "<ctrl>+<shift>+1"
    assert pynput_hotkey("Ctrl+Alt+R") == "<ctrl>+<alt>+r"


def test_settings_are_saved_and_reloaded(tmp_path: Path) -> None:
    store = ConfigStore()
    store.path = tmp_path / "config.json"
    updated = store.update({"fps": 60, "output_dir": str(tmp_path / "videos")})
    assert updated.fps == 60
    assert updated.output_dir == str(tmp_path / "videos")
    assert store.path.exists()


def test_invalid_fps_is_rejected() -> None:
    store = ConfigStore()
    with pytest.raises(ValueError, match="fps"):
        store.update({"fps": 25})
