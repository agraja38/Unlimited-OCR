from __future__ import annotations

import ipaddress
import os
import threading
from collections.abc import Callable
from typing import Any


def request_is_local(request: Any) -> bool:
    raw_request = getattr(request, "request", request)
    client = getattr(raw_request, "client", None)
    client_host = getattr(client, "host", None)
    if client_host is None and isinstance(client, tuple | list) and client:
        client_host = client[0]
    headers = getattr(raw_request, "headers", {})
    host_header = str(headers.get("host", "")).rsplit(":", 1)[0].strip("[]").lower()
    if host_header not in {"127.0.0.1", "localhost", "::1"}:
        return False
    try:
        return ipaddress.ip_address(str(client_host)).is_loopback
    except ValueError:
        return str(client_host).lower() == "localhost"


def schedule_shutdown(
    terminator: Callable[[], None] = lambda: os._exit(0),
) -> str:
    threading.Timer(0.8, terminator).start()
    return "🛑 Stopping Unlimited OCR. You can close this browser tab."
