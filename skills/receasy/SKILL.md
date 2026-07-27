---
name: receasy
description: Control the local RecEasy recorder, select rectangular or freeform regions, stop recordings, inspect status, and manage recorder settings.
---

# RecEasy

Use RecEasy MCP tools when available. The desktop application must be running.

## Workflow

1. Call `get_recorder_status` before changing recorder state.
2. Do not start another capture while one is selecting or recording unless the user asks to replace it.
3. Call `select_recording_region` with `rectangle` or `freeform`. The user draws the region locally.
4. Call `stop_recording` to finish, then call `get_recorder_status` to report the output path.
5. Use `open_recording_directory` or `rename_last_recording` when the user asks to locate or name the completed file.
6. Use `get_recorder_settings`, `update_recorder_settings`, or `show_recorder_settings` for hotkeys, output location, and frame rate.

If MCP is unavailable, use `receasy-cli status`, `receasy-cli select <mode>`,
`receasy-cli stop`, `receasy-cli get-settings`, or `receasy-cli set-setting <key> <value>`.
