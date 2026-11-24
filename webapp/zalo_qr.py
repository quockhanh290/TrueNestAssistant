"""ZALOQR Q3: relay between the admin page and the Zalo bridge's local QR server (127.0.0.1).
Spec: docs/design/zaloqr-2026-11-23.md. The QR is never written to disk or logged here."""
import hashlib
import hmac
import json
import os
import urllib.request

_OFFLINE = {"status": "offline"}


def bridge_key(token):
    """Shared key with zalo_bridge/qrserver.js bridgeKey(): HMAC-SHA256(key=token, msg=label), hex."""
    return hmac.new(str(token).encode("utf-8"), b"truenest-zalo-qr-v1", hashlib.sha256).hexdigest()


def call_bridge(method, path, token, port=None, timeout=3):
    """Call the bridge; any non-200/202 answer, timeout or connection error reads as offline."""
    port = port or int(os.environ.get("ZALO_BRIDGE_PORT") or 8797)
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", method=method,
        data=b"" if method == "POST" else None,
        headers={"X-Bridge-Key": bridge_key(token)})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status not in (200, 202):
                return dict(_OFFLINE)
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return dict(_OFFLINE)
    return data if isinstance(data, dict) else dict(_OFFLINE)
