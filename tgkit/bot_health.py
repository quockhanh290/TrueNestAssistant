"""Durable Telegram Bot API heartbeat state shared by bot, web and monitor.

This module is deliberately Telegram/HTTP/DOM-free. Request adapters record
outcomes; web and notification adapters only read the resulting state. Files
live beside BOT_DB_PATH, avoiding high-frequency database writes.
"""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

BOT_KINDS = ("broker", "renter")
BOT_LABELS = {"broker": "Bot môi giới", "renter": "Bot khách"}
DELAY_SECONDS = 5 * 60
WRITE_INTERVAL_SECONDS = 30

_runtime: dict[tuple[str, str], dict] = {}


def _now() -> float:
    return time.time()


def health_dir(override=None) -> Path:
    if override is not None:
        return Path(override)
    explicit = os.environ.get("BOT_HEALTH_DIR", "").strip()
    if explicit:
        return Path(explicit)
    db_path = os.environ.get("BOT_DB_PATH", "").strip()
    return Path(db_path).resolve().parent if db_path else Path("data").resolve()


def _path(kind: str, directory=None) -> Path:
    if kind not in BOT_KINDS:
        raise ValueError("unknown bot kind")
    return health_dir(directory) / f"telegram-heartbeat-{kind}.json"


def _read(kind: str, directory=None) -> dict | None:
    try:
        value = json.loads(_path(kind, directory).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def _write(kind: str, state: dict, directory=None) -> None:
    path = _path(kind, directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(temp, path)


def start_tracking(kind: str, now=None, directory=None) -> None:
    """Persist process start once; missing first success then ages into delayed."""
    stamp = _now() if now is None else float(now)
    key = (str(health_dir(directory)), kind)
    state = {"kind": kind, "started_at": stamp, "last_success": None,
             "failure_started": stamp, "updated_at": stamp}
    _runtime[key] = {"state": state, "last_write": stamp}
    _write(kind, state, directory)


def record_result(kind: str, success: bool, now=None, directory=None) -> bool:
    """Record one final request outcome; return True only when disk was written."""
    stamp = _now() if now is None else float(now)
    key = (str(health_dir(directory)), kind)
    runtime = _runtime.get(key)
    if runtime is None:
        start_tracking(kind, stamp, directory)
        runtime = _runtime[key]
    state = runtime["state"]
    was_failing = state.get("failure_started") is not None
    was_ok = state.get("last_success") is not None
    changed = (success and was_failing) or (not success and not was_failing and was_ok)
    if success:
        state["last_success"] = stamp
        state["failure_started"] = None
    elif state.get("failure_started") is None:
        state["failure_started"] = stamp
    state["updated_at"] = stamp
    if not changed and stamp - runtime["last_write"] < WRITE_INTERVAL_SECONDS:
        return False
    _write(kind, state, directory)
    runtime["last_write"] = stamp
    return True


def status(kind: str, now=None, directory=None) -> dict:
    """Return the small public status contract used by the mini apps."""
    stamp = _now() if now is None else float(now)
    state = _read(kind, directory)
    if not state:
        return {"bot": kind, "known": False, "delayed": False,
                "silence_seconds": 0, "last_success_at": None}
    last_success = state.get("last_success")
    failure_started = state.get("failure_started")
    silence_from = failure_started if failure_started is not None else last_success
    if silence_from is None:
        silence_from = state.get("started_at", stamp)
    silence = max(0, int(stamp - float(silence_from)))
    stale_success = last_success is None or stamp - float(last_success) > DELAY_SECONDS
    delayed = silence > DELAY_SECONDS and stale_success
    return {"bot": kind, "known": True, "delayed": delayed,
            "silence_seconds": silence if delayed else 0,
            "last_success_at": last_success}


def down_text(kind: str) -> str:
    return f"⚠️ {BOT_LABELS[kind]} đã im hơn 5 phút."


def recovered_text(kind: str, silence_seconds: int) -> str:
    minutes = max(1, int(math.ceil(max(0, silence_seconds) / 60)))
    return f"✅ {BOT_LABELS[kind]} đã hồi, im {minutes} phút."


def marker_path(kind: str, directory=None) -> Path:
    return health_dir(directory) / f"telegram-alert-{kind}.json"


def claim_down(kind: str, failure_since: float, directory=None) -> bool:
    """Atomically claim an outage alert across the two bot processes."""
    path = marker_path(kind, directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump({"failure_since": float(failure_since)}, handle)
    return True


def release_down(kind: str, directory=None) -> None:
    try:
        marker_path(kind, directory).unlink()
    except FileNotFoundError:
        pass


def claim_recovery(kind: str, directory=None) -> tuple[Path, float] | None:
    source = marker_path(kind, directory)
    claimed = source.with_name(f".{source.name}.recovering-{os.getpid()}")
    try:
        os.replace(source, claimed)
        data = json.loads(claimed.read_text(encoding="utf-8"))
        return claimed, float(data["failure_since"])
    except (FileNotFoundError, OSError, ValueError, KeyError, TypeError):
        return None


def finish_recovery(claimed: Path, sent: bool, kind: str, directory=None) -> None:
    if sent:
        try:
            claimed.unlink()
        except FileNotFoundError:
            pass
        return
    try:
        os.replace(claimed, marker_path(kind, directory))
    except OSError:
        pass
