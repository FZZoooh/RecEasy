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


def test_cursor_setting_round_trip(tmp_path: Path) -> None:
    store = ConfigStore()
    store.path = tmp_path / "config.json"
    assert store.get().record_cursor is False
    updated = store.update({"record_cursor": True})
    assert updated.record_cursor is True
    assert store.get().record_cursor is True


def test_cursor_setting_rejects_non_bool(tmp_path: Path) -> None:
    store = ConfigStore()
    store.path = tmp_path / "config.json"
    with pytest.raises(TypeError, match="record_cursor"):
        store.update({"record_cursor": "yes"})


def test_notifications_setting_round_trip(tmp_path: Path) -> None:
    store = ConfigStore()
    store.path = tmp_path / "config.json"
    assert store.get().notifications_enabled is True
    updated = store.update({"notifications_enabled": False})
    assert updated.notifications_enabled is False
    assert store.get().notifications_enabled is False


def test_notifications_setting_rejects_non_bool(tmp_path: Path) -> None:
    store = ConfigStore()
    store.path = tmp_path / "config.json"
    with pytest.raises(TypeError, match="notifications_enabled"):
        store.update({"notifications_enabled": "off"})
