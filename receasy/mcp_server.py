from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .ipc import request

mcp = FastMCP("RecEasy")


@mcp.tool()
def get_recorder_status() -> dict:
    """Return whether RecEasy is selecting or recording and its output path."""
    return request("status")


@mcp.tool()
def select_recording_region(mode: str = "rectangle") -> dict:
    """Open interactive selection; mode is fullscreen, rectangle, freeform, or tracking."""
    if mode not in ("fullscreen", "rectangle", "freeform", "tracking"):
        raise ValueError("mode must be fullscreen, rectangle, freeform, or tracking")
    return request("select", mode=mode)


@mcp.tool()
def set_tracking_enabled(enabled: bool) -> dict:
    """Enable or disable visual tracking during the active recording."""
    return request("set_tracking", enabled=enabled)


@mcp.tool()
def get_tracking_status() -> dict:
    """Return tracking mode, target visibility, and confidence."""
    response = request("status")
    state = response.get("state", {})
    return {
        "ok": response.get("ok", False),
        "tracking": state.get("tracking"),
        "target_found": state.get("target_found"),
        "confidence": state.get("tracking_confidence"),
    }


@mcp.tool()
def stop_recording() -> dict:
    """Stop and finalize the active recording."""
    return request("stop")


@mcp.tool()
def discard_last_recording() -> dict:
    """Move the latest completed recording to the system recycle bin."""
    return request("discard_last_recording")


@mcp.tool()
def open_recording_directory() -> dict:
    """Open the configured recording directory in the user's file manager."""
    return request("open_output_directory")


@mcp.tool()
def rename_last_recording(name: str) -> dict:
    """Rename the latest completed recording while keeping its MP4 extension."""
    return request("rename_last_recording", name=name)


@mcp.tool()
def show_floating_controller() -> dict:
    """Show the draggable radial RecEasy controller."""
    return request("show_toolbar")


@mcp.tool()
def hide_floating_controller() -> dict:
    """Hide the radial controller while keeping RecEasy running in the tray."""
    return request("hide_toolbar")


@mcp.tool()
def show_recorder_settings() -> dict:
    """Open the RecEasy settings window."""
    return request("show_settings")


@mcp.tool()
def get_recorder_settings() -> dict:
    """Get hotkeys, output directory, and frame rate."""
    return request("get_settings")


@mcp.tool()
def update_recorder_settings(
    language: str | None = None,
    rectangle_hotkey: str | None = None,
    freeform_hotkey: str | None = None,
    stop_hotkey: str | None = None,
    output_dir: str | None = None,
    fps: int | None = None,
    record_system_audio: bool | None = None,
    record_microphone: bool | None = None,
    record_cursor: bool | None = None,
    notifications_enabled: bool | None = None,
) -> dict:
    """Update supplied settings and reload global hotkeys."""
    values = {
        key: value
        for key, value in {
            "language": language,
            "rectangle_hotkey": rectangle_hotkey,
            "freeform_hotkey": freeform_hotkey,
            "stop_hotkey": stop_hotkey,
            "output_dir": output_dir,
            "fps": fps,
            "record_system_audio": record_system_audio,
            "record_microphone": record_microphone,
            "record_cursor": record_cursor,
            "notifications_enabled": notifications_enabled,
        }.items()
        if value is not None
    }
    if not values:
        raise ValueError("At least one setting is required")
    return request("set_settings", settings=values)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
