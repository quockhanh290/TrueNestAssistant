#!/usr/bin/env python3
"""Run the staging WhatsApp quick tunnel and persist its public URL."""
from __future__ import annotations

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

CLOUDFLARED = os.environ.get("CLOUDFLARED", "/opt/truenest/bin/cloudflared")
_TUNNEL_URL = re.compile(
    r"https://(?!api\.trycloudflare\.com)[a-z0-9-]+\.trycloudflare\.com"
)
_REMEMBERED_URLS: dict[str, str] = {}


def extract_url(line: str) -> str | None:
    """Return the first quick-tunnel URL in a cloudflared output line."""
    match = _TUNNEL_URL.search(line)
    return match.group(0) if match else None


def handle_line(
    line: str,
    state_path: str,
) -> str | None:
    """Persist a newly observed quick-tunnel URL."""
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
        handle_line(line, state_path)
    sys.exit(proc.wait())


if __name__ == "__main__":
    main()
