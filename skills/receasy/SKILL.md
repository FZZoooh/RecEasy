---
name: receasy
description: Control the local RecEasy recorder, start fullscreen, rectangular, freeform, or target-tracking recordings, stop recordings, inspect status, and manage video and audio settings.
---

# RecEasy

Use RecEasy MCP tools when available. The desktop application must be running.

## Workflow

1. Call `get_recorder_status` before changing recorder state.
2. Do not start another capture while one is selecting or recording unless the user asks to replace it.
3. Call `select_recording_region` with `fullscreen`, `rectangle`, `freeform`, or `tracking`. The user draws the region locally for all modes except fullscreen.
4. Call `stop_recording` to finish, then call `get_recorder_status` to report the output path.
5. Use `open_recording_directory` or `rename_last_recording` when the user asks to locate or name the completed file.
6. Use `get_recorder_settings`, `update_recorder_settings`, or `show_recorder_settings` for hotkeys, output location, frame rate, interface language (`zh_CN` or `en`), system audio, microphone capture, mouse cursor capture, and tray notifications. `record_system_audio`, `record_microphone`, `record_cursor`, and `notifications_enabled` are booleans.

If MCP is unavailable, use `receasy-cli status`, `receasy-cli select <mode>`,
`receasy-cli stop`, `receasy-cli get-settings`, or `receasy-cli set-setting <key> <value>`.
