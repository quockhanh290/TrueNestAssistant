"""Hand-off from the intake bridges (WhatsApp + Zalo) to the broker bot.

Khanh 23/11: the bridges are only new SOURCES of forwarded posts. Everything
after "a post arrived" is the bot's existing Telegram intake, unchanged:
relevance check, AI/parser read, photo rules, duplicate question, multi-unit
split, the summary card and its [Đúng rồi, lưu tin] approval. Nothing reaches
the inventory before the broker approves that card in Telegram.

So this module decides nothing about listings. It writes the batch's photos
into a spool folder next to the database and queues one outbox row
``bridge_forward``; the bot (intake.feat_bridge) posts the original into the
broker's chat and feeds it to its own handlers as a forwarded post.

Synchronous and UI-free: the Python WhatsApp bridge imports it, the Node Zalo
bridge calls it through zalo_bridge/save_cli.py.
"""
from __future__ import annotations

import logging
import os
import json
import re
import uuid

import db
from core import config

log = logging.getLogger(__name__)

OUTBOX_NTYPE = "bridge_forward"
SOURCES = {"zalo": "Zalo", "whatsapp": "WhatsApp"}


def spool_root() -> str:
    """Folder shared by the bridges and the bot (same machine, same DB)."""
    return os.path.join(os.path.dirname(os.path.abspath(config.DB_PATH)), "bridge_inbox")


def _ext(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ""


def forward_to_bot(telegram_id: int, text: str, photo_datas: list,
                   channel: str) -> dict:
    """Queue one forwarded post (text + photo bytes) for the broker's bot.

    Returns {ok, photos_ok, photos_failed, error}. Non-image bytes are not
    forwarded and are counted as failed."""
    if channel not in SOURCES:
        return {"ok": False, "photos_ok": 0, "photos_failed": 0, "error": "source"}
    if db.get_broker(telegram_id) is None:
        return {"ok": False, "photos_ok": 0, "photos_failed": 0, "error": "no_broker"}
    text = (text or "").strip()
    folder = os.path.join(spool_root(), uuid.uuid4().hex)
    paths, failed = [], 0
    for i, data in enumerate(photo_datas or []):
        ext = _ext(data or b"")
        if not ext:
            failed += 1
            continue
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{i:03d}{ext}")
        with open(path, "wb") as fh:
            fh.write(data)
        paths.append(path)
    if not text and not paths:
        return {"ok": False, "photos_ok": 0, "photos_failed": failed, "error": "empty"}
    db.queue_notification(OUTBOX_NTYPE, request_id=None, payload={
        "broker_id": telegram_id, "source": channel, "text": text,
        "photos": paths, "spool": folder if paths else ""})
    log.info("bridge forward (%s): broker=%s text=%d chars photos %d ok/%d fail",
             channel, telegram_id, len(text), len(paths), failed)
    return {"ok": True, "photos_ok": len(paths), "photos_failed": failed, "error": None}


def answer_to_bot(telegram_id: int, text: str, channel: str) -> dict:
    """Queue a linked bridge reply as either a Telegram tap or typed text."""
    if db.get_broker(telegram_id) is None:
        return {"ok": False, "error": "no_broker"}
    if channel not in SOURCES:
        return {"ok": False, "error": "source"}
    original = "" if text is None else str(text)
    if not original.strip():
        return {"ok": False, "error": "empty"}
    from db import bridge as bridge_db
    if bridge_db.active_channel(telegram_id, channel=channel) is None:
        return {"ok": False, "error": "no_session"}

    payload = {"broker_id": int(telegram_id), "channel": channel}
    numbered = re.fullmatch(r"\s*(\d+)\.?\s*", original)
    option_row = bridge_db.latest_relay(telegram_id, channel, with_options=True)
    selected = None
    if numbered and option_row:
        try:
            options = json.loads(option_row.get("options_json") or "[]")
        except (TypeError, ValueError):
            options = []
        n = int(numbered.group(1))
        selected = next((item for item in options if item.get("n") == n), None)
    if selected:
        payload.update(kind="callback", data=selected.get("data"),
                       tg_message_id=option_row.get("tg_message_id"))
    else:
        latest = bridge_db.latest_relay(telegram_id, channel)
        payload.update(kind="text", text=original,
                       tg_message_id=(latest or {}).get("tg_message_id"))
    bridge_db.queue_answer(payload)
    bridge_db.refresh_session(telegram_id, channel)
    return {"ok": True, "kind": payload["kind"]}
