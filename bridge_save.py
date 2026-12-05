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
import time
import uuid

import db
from bridge_numbers import format_choice, parse_number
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
                   channel: str, src_ref=None) -> dict:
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
        "photos": paths, "spool": folder if paths else "", "src_ref": src_ref})
    log.info("bridge forward (%s): broker=%s text=%d chars photos %d ok/%d fail",
             channel, telegram_id, len(text), len(paths), failed)
    return {"ok": True, "photos_ok": len(paths), "photos_failed": failed, "error": None}


def mini_app_link(start_param):
    """https://t.me/<bot>?startapp=<code>, or None when the bot username is not configured."""
    username = str(getattr(config, "BOT_USERNAME", "") or "").strip().lstrip("@").strip()
    if not username:
        return None
    return f"https://t.me/{username}?startapp={start_param}"


def _remind(telegram_id, channel, number, rows, quote, why) -> dict:
    """Tell the broker which questions are waiting; nothing goes to the bot."""
    from db import bridge as bridge_db
    from db.brokers import broker_pronoun
    pn = broker_pronoun(telegram_id).capitalize()
    if why == "quoted_closed":
        text = "Câu hỏi đó đã xong rồi ạ."
    elif why == "need_quote":
        text = (f"Câu này đang chờ {broker_pronoun(telegram_id)} trả lời — "
                "trả lời vào đây giúp em nhé.")
    else:
        row = rows[0] if rows else None
        text = f"Số {number} không thuộc câu hỏi này."
        if row:
            lines = [text]
            lines.extend(format_choice(o['n'], o.get('label') or '') for o in row.get("options") or [])
            open_rows = bridge_db.open_relays(telegram_id, channel)
            if bridge_db.count_open_posts(open_rows) == 1:
                if mini_app_link("cx"):
                    start_param = "cx"
                    try:
                        from db import listing_dupupdate
                        from intake import review_queue

                        post_keys = bridge_db._post_keys(row.get("options") or [])
                        items = review_queue.list_items(telegram_id)
                        duplicate_holds = {
                            str(hold.get("token")): hold
                            for hold in listing_dupupdate.list_open_duplicate_holds(telegram_id)
                        }
                        priorities = {"dup": 0, "stray": 1, "hold": 2,
                                      "photohold": 2, "cap": 2, "draft": 3}

                        def belongs_to_post(item):
                            kind = item.get("kind")
                            item_id = str(item.get("id") or "")
                            if kind == "dup":
                                hold = duplicate_holds.get(item_id)
                                return bool(hold and str(hold.get("draft_id") or "") in post_keys)
                            return kind in priorities and item_id in post_keys

                        matching = [item for item in items if belongs_to_post(item)]
                        matching.sort(key=lambda item: priorities[item["kind"]])
                        if matching:
                            item = matching[0]
                            kind = item["kind"]
                            item_id = str(item["id"])
                            code = {"hold": "h", "photohold": "p", "cap": "c",
                                    "stray": "s", "draft": "d", "dup": "u"}[kind]
                            raw_id = item_id[3:] if kind != "dup" else item_id
                            start_param = f"cx_{code}_{raw_id}"
                    except Exception:
                        log.warning("bridge reminder link lookup failed: broker=%s channel=%s",
                                    telegram_id, channel)
                    lines.append(f"{pn} mở mini app để làm tiếp căn này: "
                                 f"{mini_app_link(start_param)}")
                else:
                    lines.append(f"{pn} mở mini app TrueNest, mục Cần xem, "
                                 "để làm tiếp căn này.")
            text = "\n".join(lines)

    if why == "need_quote" and len(rows) >= 2:
        if channel == "whatsapp":
            for row in reversed(rows):
                bridge_db.add_relay(telegram_id, channel, text, [], None,
                                    quote_ref=row.get("ext_msg_id"))
        else:
            count = bridge_db.count_open_posts(rows)
            fallback = (f"Đang có {count} căn chờ hoàn tất. {pn} mở mini app TrueNest, "
                        "mục Cần xem, để xem và làm tiếp nhé.\n"
                        "Hoặc trích dẫn đúng câu hỏi rồi gõ số.")
            bridge_db.add_relay(telegram_id, channel, fallback, [], None)
            quote = "self_unavailable"
    else:
        qref = rows[0].get("ext_msg_id") if why == "need_quote" and rows else None
        bridge_db.add_relay(telegram_id, channel, text, [], None, quote_ref=qref)
    bridge_db.refresh_session(telegram_id, channel)
    return {"ok": True, "kind": "remind", "quote": quote, "why": why}


def enrich_link_text(telegram_id) -> str:
    """BRIDGECLIENT2 (3): "Cập nhật ngay" on the bridge answers with the Quản lý căn link.

    The Telegram flow (one listing at a time, a toggle button per highlight) has no numbered form."""
    from db.brokers import broker_pronoun
    pn = broker_pronoun(telegram_id).capitalize()
    link = mini_app_link("l")
    if link:
        return f"{pn} mở Quản lý căn để cập nhật thông tin căn: {link}"
    return f"{pn} mở mini app TrueNest, mục Quản lý căn, để cập nhật thông tin căn."


def _enrich_link(telegram_id, channel, row) -> dict:
    from db import bridge as bridge_db
    bridge_db.add_relay(telegram_id, channel, enrich_link_text(telegram_id), [], None,
                        quote_ref=row.get("ext_msg_id"))
    bridge_db.mark_row_answered(row["id"])
    bridge_db.refresh_session(telegram_id, channel)
    return {"ok": True, "kind": "link"}


def _post_or_status(telegram_id, body: str) -> str:
    """"status_notice" for a rented / deposited notice, "new_post" for a full post, else "".

    Asked of the bot's own rules (rented_notice.read_notice, paste_drafts.intake_route), so the bridge
    holds no copy of them.  Only short texts (<= 300, as the bridge's answer path) and any error means
    "" (stays an answer)."""
    if len(body) > 300:
        return ""
    try:
        from db import paste_drafts, rented_notice
        if rented_notice.read_notice(body, broker_id=telegram_id):
            return "status_notice"
        if paste_drafts.intake_route(body)[0] == "new_post":
            return "new_post"
    except Exception:
        log.debug("post/status check failed", exc_info=True)
    return ""


def answer_to_bot(telegram_id: int, text: str, channel: str, quote_ids=None,
                  src_ref=None) -> dict:
    """Queue a linked bridge reply as a Telegram tap, typed text, or a reminder.

    BRIDGEREPLY (24/11): a quoted message picks the question it quotes; else a
    number is looked up among all open questions (numbers are continuous across
    them); a stray number reminds the broker what is open."""
    if db.get_broker(telegram_id) is None:
        return {"ok": False, "error": "no_broker"}
    if channel not in SOURCES:
        return {"ok": False, "error": "source"}
    original = "" if text is None else str(text)
    if not original.strip():
        return {"ok": False, "error": "empty"}
    from db import bridge as bridge_db
    if re.fullmatch(r"\s*/huy\s*", original, re.IGNORECASE):
        # CHANNELQ (Khanh 27/11 "huy ở bên này thì hiện ở đó chứ"): /huy goes to the bot
        # with or without a Q&A session and never opens one; the bot's own "đã huỷ" note
        # comes back to this channel only.
        bridge_db.queue_answer({"broker_id": int(telegram_id), "channel": channel,
                                "kind": "text", "text": "/huy"})
        return {"ok": True, "kind": "cancel"}
    if bridge_db.active_channel(telegram_id, channel=channel) is None:
        return {"ok": False, "error": "no_session"}

    ids = [str(q) for q in (quote_ids or []) if q is not None and str(q) != ""]
    if not ids and parse_number(original) is None:
        own = _post_or_status(telegram_id, original)
        if own:
            # ZALOSESSION (02/12): a rented/deposited notice or a short full post is not an answer to
            # the open question; the bridge hands it to the gatherer and the bot decides, as on Telegram.
            return {"ok": False, "error": own}
    quoted_old = bridge_db.relay_by_ext_ids(telegram_id, channel, ids) if ids else None
    quoted = (bridge_db.latest_version(telegram_id, channel, quoted_old.get("tg_message_id"))
              if quoted_old and quoted_old.get("tg_message_id") is not None else quoted_old)
    quote = "matched" if quoted else ("unmatched" if ids else "none")
    open_rows = bridge_db.open_relays(telegram_id, channel)
    numbered = parse_number(original)
    normalized = " ".join(original.lower().split())
    if numbered is None and not quoted and not open_rows:
        # Thử WA staging 27/11 07:09: the session stays open 30 min after "Đã lưu ✅", so a new
        # text was taken as an answer. Nothing waiting (the last message sent to this channel
        # is the "Đã lưu" line, no open question) -> not an answer: the bridge batches it as
        # a new post.
        last = bridge_db.latest_relay(telegram_id, channel)
        if last is not None and str(last.get("text") or "").startswith("Đã lưu ✅"):
            return {"ok": False, "error": "nothing_waiting"}

    def pick(row, n):
        return next((o for o in row["options"] if o.get("n") == n), None)

    row = selected = None
    if normalized in {"để sau", "de sau", "bỏ qua", "skip"}:
        skip_choices = [
            (candidate, option)
            for candidate in open_rows
            for option in candidate.get("options") or []
            if str(option.get("data") or "").startswith(("pask:skip:", "pask:skipall:"))
        ]
        if len(skip_choices) == 1 and (not quoted or quoted.get("id") == skip_choices[0][0].get("id")):
            row, selected = skip_choices[0]
    if numbered is not None:
        n = numbered
        if quoted:
            row = quoted
            if (row.get("answered_at") is not None or not row.get("options")
                    or time.time() - float(row.get("created_at") or 0)
                    > bridge_db.RELAY_OPEN_SECONDS):
                return _remind(telegram_id, channel, n, [row], quote, "quoted_closed")
            selected = pick(row, n)
            if not selected:
                return _remind(telegram_id, channel, n, [row], quote,
                               "number_not_in_quoted")
        else:
            if len(open_rows) >= 2:
                recent = open_rows[0]
                if (time.time() - float(recent.get("created_at") or 0)
                        <= bridge_db.RELAY_RECENT_SECONDS):
                    selected = pick(recent, n)
                    if selected:
                        row = recent
                if not selected:
                    if any(str(o.get("data") or "").startswith("pask:")
                           for o in recent.get("options") or []):
                        newest_at = float(recent.get("created_at") or 0)
                        matches = []
                        for cand in open_rows:
                            age = newest_at - float(cand.get("created_at") or 0)
                            option = pick(cand, n)
                            if 0 <= age <= bridge_db.REASK_BATCH_SECONDS and option:
                                matches.append((cand, option))
                        if len(matches) == 1:
                            row, selected = matches[0]
                if not selected:
                    # DUPQNUM: numbers continue across a "Bỏ ảnh vừa thêm" and the card after it
                    for cand in open_rows[1:]:
                        if (bridge_db._is_additive(cand, time.time())
                                or bridge_db._is_additive(recent, time.time())):
                            selected = pick(cand, n)
                            if selected:
                                row = cand
                                break
                if not selected:
                    return _remind(telegram_id, channel, n, open_rows, quote, "need_quote")
            if len(open_rows) == 1:
                row = open_rows[0]
                selected = pick(row, n)
                if not selected:
                    return _remind(telegram_id, channel, n, [row], quote,
                                   "number_not_in_quoted")

    if selected and selected.get("data") == "enrich:start":
        return _enrich_link(telegram_id, channel, row)
    payload = {"broker_id": int(telegram_id), "channel": channel}
    if selected:
        callback_data = selected.get("data")
        if str(callback_data or "").startswith("editval:bridgejoin:"):
            callback_data = str(callback_data)[len("editval:"):]
        payload.update(kind="callback", data=callback_data,
                       tg_message_id=row.get("tg_message_id"))
    else:
        ref = quoted or bridge_db.latest_relay(telegram_id, channel)
        payload.update(kind="text", text=original,
                       tg_message_id=(ref or {}).get("tg_message_id"))
    if src_ref not in (None, ""):
        payload["src_ref"] = src_ref
    bridge_db.queue_answer(payload)
    if selected:
        bridge_db.mark_row_answered(row["id"])
    elif numbered is None and quoted:
        quoted_open = next((r for r in open_rows if r["id"] == quoted.get("id")), None)
        if quoted_open:
            bridge_db.mark_row_answered(quoted_open["id"])
    bridge_db.refresh_session(telegram_id, channel)
    out = {"ok": True, "kind": payload["kind"]}
    # test_bridge_qa_23_11 pins an unquoted callback result to {ok, kind}
    if not (selected and quote == "none"):
        out["quote"] = quote
    return out
