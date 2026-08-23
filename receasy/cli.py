from __future__ import annotations

import argparse
import json

from .ipc import request


def main() -> None:
    parser = argparse.ArgumentParser(prog="receasy-cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    select = sub.add_parser("select")
    select.add_argument("mode", choices=("fullscreen", "rectangle", "freeform", "tracking"))
    sub.add_parser("stop")
    sub.add_parser("discard-last")
    tracking = sub.add_parser("tracking")
    tracking.add_argument("state", choices=("on", "off"))
    sub.add_parser("show-settings")
    sub.add_parser("show-toolbar")
    sub.add_parser("hide-toolbar")
    sub.add_parser("get-settings")
    sub.add_parser("open-output-directory")
    rename = sub.add_parser("rename-last")
    rename.add_argument("name")
    setting = sub.add_parser("set-setting")
    setting.add_argument(
        "key",
        choices=(
            "language",
            "rectangle_hotkey",
            "freeform_hotkey",
            "stop_hotkey",
            "output_dir",
            "fps",
            "record_system_audio",
            "record_microphone",
            "record_cursor",
            "notifications_enabled",
        ),
    )
    setting.add_argument("value")
    args = parser.parse_args()
    command, params = args.command.replace("-", "_"), {}
    if args.command == "discard-last":
        command = "discard_last_recording"
    elif args.command == "tracking":
        command, params = "set_tracking", {"enabled": args.state == "on"}
    elif args.command == "select":
        params = {"mode": args.mode}
    elif args.command == "set-setting":
        command = "set_settings"
        if args.key == "fps":
            value = int(args.value)
        elif args.key in (
            "record_system_audio",
            "record_microphone",
            "record_cursor",
            "notifications_enabled",
        ):
            value = args.value.lower() in ("1", "true", "yes", "on")
        else:
            value = args.value
        params = {"settings": {args.key: value}}
    elif args.command == "rename-last":
        command, params = "rename_last_recording", {"name": args.name}
    print(json.dumps(request(command, **params), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
