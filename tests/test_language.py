from pathlib import Path

import pytest

from receasy.config import ConfigStore
from receasy.i18n import tr


def test_interface_translations() -> None:
    assert tr("zh_CN", "fullscreen") == "全屏"
    assert tr("en", "fullscreen") == "Full"
    assert tr("en", "saved", path="demo.mp4") == "Saved: demo.mp4"


def test_language_is_saved(tmp_path: Path) -> None:
    store = ConfigStore()
    store.path = tmp_path / "config.json"
    assert store.update({"language": "en"}).language == "en"


def test_invalid_language_is_rejected() -> None:
    store = ConfigStore()
    with pytest.raises(ValueError, match="language"):
        store.update({"language": "invalid"})
