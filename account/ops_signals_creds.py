"""CREDPROBE 02/12: external credentials are probed every 30 minutes, so a dead key shows up before a user hits it.

Runs inside the ops-act scan (one oneshot process every 5 minutes, ``truenest-ops-act@``); the 30-minute rhythm
is kept in the env DB (table ``cred_probe``), so it survives the process ending.
- Anthropic: GET /v1/models?limit=1 (free). 401/403 -> ``ai_health.failed(module="probe")`` and the existing
  ``ai_broken`` signal reports it; 200 -> ``ai_health.ok``. This reader is listed BEFORE
  ``account.ops_signals_system`` in ``ops_act.MODULES`` so the probe lands before ``ai_broken`` reads.
- Telegram bot tokens (broker bot, renter bot): getMe. 401/404 -> signal ``cred_bad``.
- WhatsApp Cloud API token: GET Graph /<phone number id>. 401 or OAuth code 190/102 -> signal ``cred_bad``.
A missing setting is skipped in silence. Only an authentication answer counts; a timeout or a 5xx changes nothing.
Never logs a key, a token or a URL (the Telegram token is inside its URL).
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from contextlib import closing

from db import vntime
from db.core import connect

log = logging.getLogger(__name__)

PROBE_EVERY = 1800
REPEAT_SECONDS = 3600
AUTH = (401, 403)
_ANTHROPIC = "https://api.anthropic.com/v1/models?limit=1"
_GRAPH = "https://graph.facebook.com/v22.0"
_LABELS = {"tg_broker": "môi giới", "tg_renter": "khách"}


def _http_get(url, headers=None, timeout=8):
    """(status or None, body text <= 2000 chars). Never raises. Seam for tests; no real call under pytest."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None, ""
    try:
        req = urllib.request.Request(url, headers=headers or {}, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(getattr(resp, "status", 200)), resp.read(2000).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(2000).decode("utf-8", "replace")
        except Exception:
            body = ""
        return int(exc.code), body
    except Exception:
        return None, ""


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS cred_probe (name TEXT PRIMARY KEY, at REAL NOT NULL, "
                 "bad_since REAL, status INTEGER)")


def _claim(name, now, path):
    """True for the one scan that may probe `name` now (none in the last PROBE_EVERY seconds)."""
    with closing(connect(path)) as conn:
        _ensure(conn)
        won = conn.execute(
            "INSERT INTO cred_probe (name, at) VALUES (?, ?) ON CONFLICT(name) DO UPDATE SET at=excluded.at "
            "WHERE cred_probe.at <= excluded.at - ?", (name, now, PROBE_EVERY)).rowcount
        conn.commit()
    return bool(won)


def _set(name, path, bad_since, status):
    with closing(connect(path)) as conn:
        _ensure(conn)
        if bad_since is None:
            conn.execute("UPDATE cred_probe SET bad_since=NULL, status=? WHERE name=?", (status, name))
        else:
            conn.execute("UPDATE cred_probe SET bad_since=COALESCE(bad_since, ?), status=? WHERE name=?",
                         (bad_since, status, name))
        conn.commit()


def _row(name, path):
    with closing(connect(path)) as conn:
        _ensure(conn)
        conn.commit()
        return conn.execute("SELECT bad_since, status FROM cred_probe WHERE name=?", (name,)).fetchone()


def _env(name):
    return os.environ.get(name, "").strip()


def _graph_auth(status, body):
    if status == 401:
        return True
    try:
        code = (json.loads(body).get("error") or {}).get("code")
    except (ValueError, AttributeError, TypeError):
        return False
    return status in (400, 403) and code in (190, 102)


def _targets():
    """(name, url, headers, is_auth_failure) of every configured Telegram / WhatsApp credential."""
    out = []
    for name, var in (("tg_broker", "TELEGRAM_BOT_TOKEN"), ("tg_renter", "RENTER_BOT_TOKEN")):
        token = _env(var)
        if token:
            out.append((name, f"https://api.telegram.org/bot{token}/getMe", {}, lambda s, b: s in (401, 404)))
    token, number = _env("WA_ACCESS_TOKEN"), _env("WA_PHONE_NUMBER_ID")
    if token and number:
        out.append(("wa", f"{_GRAPH}/{number}?fields=id", {"Authorization": f"Bearer {token}"}, _graph_auth))
    return out


def probe_anthropic(now, path=None):
    key = _env("ANTHROPIC_API_KEY")
    if not key or not _claim("anthropic", now, path):
        return
    status, _ = _http_get(_ANTHROPIC, {"x-api-key": key, "anthropic-version": "2023-06-01"})
    from ai import ai_health
    if status in AUTH:
        ai_health.failed("probe", status=status, path=path)
    elif status == 200:
        ai_health.ok("probe", path=path)


def _probe_target(name, url, headers, is_auth, now, path):
    if not _claim(name, now, path):
        return
    status, body = _http_get(url, headers)
    if status == 200:
        _set(name, path, None, 200)
    elif status is not None and is_auth(status, body):
        _set(name, path, now, status)


def _at(since, now):
    at = vntime.fmt(since, "%H:%M")
    if vntime.fmt(since, "%Y-%m-%d") != vntime.fmt(now, "%Y-%m-%d"):
        at += vntime.fmt(since, " ngày %d/%m")
    return at


def cred_bad(now, path=None):
    try:
        probe_anthropic(now, path)
    except Exception as exc:
        log.warning("cred probe anthropic failed (%s)", type(exc).__name__)
    items = []
    for name, url, headers, is_auth in _targets():
        try:
            _probe_target(name, url, headers, is_auth, now, path)
            row = _row(name, path)
        except Exception as exc:
            log.warning("cred probe %s failed (%s)", name, type(exc).__name__)
            continue
        if not row or row[0] is None:
            continue
        since = float(row[0])
        bucket = int((now - since) // REPEAT_SECONDS)
        items.append({"key": f"cred_bad:{name}:{int(since)}:{bucket}", "signal": "cred_bad", "target": name,
                      "data": {"name": name, "status": row[1], "since": since, "at": _at(since, now)}})
    return items


READERS = (cred_bad,)


def _text_cred_bad(data):
    name = data.get("name")
    if name == "wa":
        return (f"⚠️ Token WhatsApp bị từ chối ({data.get('status')}) từ {data.get('at')}. "
                "Cầu WhatsApp không nhận và không gửi được tin. "
                "Nên làm: tạo token vĩnh viễn mới ở Meta rồi chạy deploy/vps/set-wa-keys.ps1.")
    who = _LABELS.get(name, "?")
    return (f"⚠️ Token bot Telegram ({who}) bị từ chối ({data.get('status')}) từ {data.get('at')}. "
            "Bot này không nhận và không gửi được tin. "
            "Nên làm: lấy token mới ở BotFather, cập nhật tệp môi trường rồi khởi động lại bot.")


def _resolved(data, now, path):
    name = data.get("name")
    if name not in {t[0] for t in _targets()}:
        return None
    row = _row(name, path)
    if not row or row[0] is not None:
        return None
    what = "WhatsApp" if name == "wa" else f"bot Telegram ({_LABELS.get(name, '?')})"
    return f"✅ Token {what} dùng lại được."


TEXTS = {"cred_bad": _text_cred_bad}
RESOLVED = {"cred_bad": _resolved}
