#!/usr/bin/env python3
"""Run the staging WhatsApp quick tunnel and announce its public URL."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Callable

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from tgkit import admin_notify  # noqa: E402


CLOUDFLARED = os.environ.get("CLOUDFLARED", "/opt/truenest/bin/cloudflared")
_TUNNEL_URL = re.compile(
    r"https://(?!api\.trycloudflare\.com)[a-z0-9-]+\.trycloudflare\.com"
)
_NOTICE = (
    "Đường hầm WhatsApp bản thử đổi địa chỉ: {url}/wa-webhook\n"
    "Vào Meta › WhatsApp › Configuration › Webhook, sửa Callback URL thành "
    "địa chỉ trên rồi bấm Verify and save."
)
_REMEMBERED_URLS: dict[str, str] = {}


def extract_url(line: str) -> str | None:
    """Return the first quick-tunnel URL in a cloudflared output line."""
    match = _TUNNEL_URL.search(line)
    return match.group(0) if match else None


def handle_line(
    line: str,
    state_path: str,
    notify: Callable[[str], bool],
) -> str | None:
    """Announce and remember a newly observed quick-tunnel URL."""
    url = extract_url(line)
    if url is None:
        return None

    try:
        with open(state_path, encoding="utf-8") as state_file:
            previous = state_file.read().strip()
    except OSError:
        previous = ""
    if previous == url or _REMEMBERED_URLS.get(state_path) == url:
        return None

    try:
        notified = notify(_NOTICE.format(url=url))
    except Exception:
        return None
    if not notified:
        return None

    try:
        parent = os.path.dirname(os.path.abspath(state_path))
        os.makedirs(parent, exist_ok=True)
        fd = os.open(state_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.chmod(state_path, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as state_file:
                fd = -1
                state_file.write(url + "\n")
        finally:
            if fd >= 0:
                os.close(fd)
    except OSError:
        _REMEMBERED_URLS[state_path] = url
        print("warning: could not save WhatsApp tunnel state", file=sys.stderr)
    return url


def notify_ops(text: str) -> bool:
    """Send a tunnel-address notice through the operations bot."""
    return bool(admin_notify.send_ops_sync(text, []))


def main() -> None:
    state_path = os.environ["WA_TUNNEL_STATE"]
    target = os.environ["WA_TUNNEL_TARGET"]
    proc = subprocess.Popen(
        [CLOUDFLARED, "tunnel", "--url", target, "--no-autoupdate"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    for line in proc.stdout or ():
        print(line, end="", flush=True)
        handle_line(line, state_path, notify_ops)
    sys.exit(proc.wait())


if __name__ == "__main__":
    main()
