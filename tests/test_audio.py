from pathlib import Path

from receasy.audio import mux_audio


def test_mux_without_audio_preserves_video(tmp_path: Path) -> None:
    temporary_video = tmp_path / "capture.video.mp4"
    output = tmp_path / "capture.mp4"
    temporary_video.write_bytes(b"video-placeholder")
    mux_audio(temporary_video, output, [])
    assert output.read_bytes() == b"video-placeholder"
    assert not temporary_video.exists()
