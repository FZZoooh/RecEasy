from __future__ import annotations

LANGUAGES = ("zh_CN", "en")

TEXT = {
    "zh_CN": {
        "fullscreen": "全屏",
        "rectangle": "矩形",
        "freeform": "自由",
        "tracking": "追踪",
        "stop": "停止",
        "settings": "设置",
        "drag": "拖动移动",
        "recording": "● 录制中  ⋮⋮",
        "target_lost": "! 目标丢失  ⋮⋮",
        "start_fullscreen": "开始全屏录制",
        "start_rectangle": "开始矩形录屏",
        "start_freeform": "开始自由区域录屏",
        "start_tracking": "开始追踪录屏",
        "stop_recording": "停止录制",
        "show_radial": "显示圆盘",
        "open_directory": "打开录屏目录",
        "settings_menu": "设置…",
        "quit": "退出",
        "select_hint": "拖动选择录制区域  ·  Esc 取消",
        "recording_started": "录制已开始，可拖动红色边框移动区域",
        "audio_notice": "RecEasy 音频提示",
        "hotkey_error": "RecEasy 快捷键错误",
        "rename_error": "RecEasy 重命名失败",
        "app_error": "RecEasy 错误",
        "moved_to_trash": "录屏已移入回收站",
        "saved": "已保存：{path}",
    },
    "en": {
        "fullscreen": "Full",
        "rectangle": "Rect",
        "freeform": "Free",
        "tracking": "Track",
        "stop": "Stop",
        "settings": "Set",
        "drag": "Drag to move",
        "recording": "● REC  ⋮⋮",
        "target_lost": "! Target lost  ⋮⋮",
        "start_fullscreen": "Start fullscreen recording",
        "start_rectangle": "Start rectangle recording",
        "start_freeform": "Start freeform recording",
        "start_tracking": "Start tracking recording",
        "stop_recording": "Stop recording",
        "show_radial": "Show radial controller",
        "open_directory": "Open recordings folder",
        "settings_menu": "Settings…",
        "quit": "Quit",
        "select_hint": "Drag to select a recording area  ·  Esc to cancel",
        "recording_started": "Recording started; drag the red frame to move the area",
        "audio_notice": "RecEasy audio notice",
        "hotkey_error": "RecEasy hotkey error",
        "rename_error": "RecEasy rename failed",
        "app_error": "RecEasy error",
        "moved_to_trash": "Recording moved to the Recycle Bin",
        "saved": "Saved: {path}",
    },
}


def tr(language: str, key: str, **values: object) -> str:
    selected = language if language in LANGUAGES else "zh_CN"
    value = TEXT[selected].get(key, TEXT["zh_CN"].get(key, key))
    return value.format(**values)
