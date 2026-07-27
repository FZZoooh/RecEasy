from __future__ import annotations

import json
import socket
from typing import Any

HOST = "127.0.0.1"
PORT = 43127


def request(command: str, **params: Any) -> dict[str, Any]:
    payload = json.dumps({"command": command, **params}).encode("utf-8") + b"\n"
    try:
        with socket.create_connection((HOST, PORT), timeout=2) as sock:
            sock.sendall(payload)
            data = b""
            while not data.endswith(b"\n"):
                chunk = sock.recv(65536)
                if not chunk:
                    break
                data += chunk
    except OSError as exc:
        raise RuntimeError("RecEasy 桌面端未运行，请先执行 receasy") from exc
    return json.loads(data.decode("utf-8"))
