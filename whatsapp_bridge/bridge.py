#!/usr/bin/env python3
"""WhatsApp intake bridge v2 — Cloud API webhook -> Batcher -> broker bot.

Flow (spec: BRIDGE_V2.md in this folder; Khanh 23/11):
  webhook event -> normalized batch.Event -> per-sender Batcher
  -> closed batch -> photos download -> bridge_save.forward_to_bot
  -> the broker bot reads it exactly like a post forwarded in Telegram
  (AI/parser, duplicate question, multi-unit split, summary card) and the
  listing reaches the inventory only when the broker taps save there.

The bridge decides nothing about listings: no confirm card, no merge
question, no undo here. Every bridge message QUOTES the broker's anchor
message; a ✅ reaction marks a batch handed over. Open batches persist
across restarts (state.py); a failed hand-off retries via an outbox before
the broker is told. Stdlib only.

Env: WA_ACCESS_TOKEN, WA_PHONE_NUMBER_ID, WA_VERIFY_TOKEN.
Bot token is read from ../token.txt (pairing notices only, never polled).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# BRIDGEKEEP 06/12: realpath -> ghim vao release that (releases/<hash>), khong qua symlink current/<env>.
# deploy.sh giu cau chay qua cac lan deploy khong doi ma cau; import trong ham luc chay phai lay tu
# release ma cau khoi dong, khong lay tu release moi sau khi symlink doi.
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from db import whatsapp as wam          # noqa: E402
from db import bridge as bridge_db      # noqa: E402
from batch import (Batcher, Event, batch_to_dict, batch_from_dict,  # noqa: E402
                   is_social_greeting, parse_listing)
import state as st                       # noqa: E402
import offtopic as wa_offtopic           # noqa: E402
import bridge_save                       # noqa: E402
from bridge_numbers import parse_number, strip_number_prefix  # noqa: E402
from intake.bridge_relay import wa_format  # noqa: E402
from tgkit import admin_notify           # noqa: E402

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("wa_bridge2")


def msgio_line(direction: str, kind, msg_id, now: float | None = None) -> str:
    """BRIDGEKEEP 06/12: mot dong cho moi tin vao/ra de do khoang im lang.
    Chi gio UTC, kenh, chieu, loai, 8 ky tu cuoi cua id tin; KHONG noi dung, KHONG so dien thoai."""
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() if now is None else now))
    mid = str(msg_id or "")
    short = mid[-8:] if mid else "-"
    k = re.sub(r"[^a-z_]", "", str(kind or "").lower())[:16] or "-"
    return f"msgio {ts} ch=wa dir={direction} kind={k} id={short}"


def _log_msgio(direction: str, kind, msg_id) -> None:
    try:
        log.info(msgio_line(direction, kind, msg_id))
    except Exception:  # noqa: BLE001 - nhat ky khong duoc lam hong luong tin
        pass

GRAPH = "https://graph.facebook.com/v22.0"
ACCESS_TOKEN = os.environ.get("WA_ACCESS_TOKEN", "")
PHONE_NUMBER_ID = os.environ.get("WA_PHONE_NUMBER_ID", "")
VERIFY_TOKEN = os.environ.get("WA_VERIFY_TOKEN", "")
APP_SECRET = os.environ.get("WA_APP_SECRET", "")
HOST = os.environ.get("BRIDGE_HOST", "127.0.0.1")
PORT = int(os.environ.get("BRIDGE_PORT", "8090"))
try:
    QUICK_CLOSE = float(os.environ.get("BRIDGE_QUICK_CLOSE", "8.0"))
except ValueError:
    QUICK_CLOSE = 8.0

OUTBOX_BACKOFF = [60, 300, 900]

def _read_bot_token() -> str:
    try:
        with open(os.path.join(ROOT, "token.txt"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()


BOT_TOKEN = _read_bot_token()

_now = time.monotonic
_last_token_alert: float | None = None
_TOKEN_ALERT_TEXT = (
    "Cầu WhatsApp: token Meta hết hạn hoặc bị thu hồi. Tạo token mới "
    "(system user) rồi cập nhật WA_ACCESS_TOKEN và khởi động lại "
    "truenest-wa@staging."
)


def _alert_token() -> None:
    global _last_token_alert
    try:
        now = _now()
        if (_last_token_alert is not None
                and 0 <= now - _last_token_alert < 3600):
            return
        _last_token_alert = now
        admin_notify.send_ops_sync(_TOKEN_ALERT_TEXT, [])
    except Exception:
        log.warning("Meta token alert failed", exc_info=True)


def _is_token_error(status: int | None, body: bytes = b"") -> bool:
    if status == 401:
        return True
    try:
        # 190 = token expired / revoked; 102 = API session expired (BRIDGETEXT C2, Khanh 03/12).
        return json.loads(body or b"{}").get("error", {}).get("code") in (190, 102)
    except (AttributeError, TypeError, ValueError):
        return False


# BRIDGETEXT C2 (Khanh 03/12): HTTP 429 from Graph = sending too fast / over the number's limit.
_last_rate_alert: float | None = None
_rate_alert_open = False
_RATE_ALERT_TEXT = (
    "⚠️ WhatsApp từ chối vì gửi quá nhanh hoặc quá hạn mức (429). Tin chưa gửi được sẽ thử lại "
    "sau 1, 5, 15 phút. Nên làm: xem lượng tin trong giờ qua; nếu kéo dài quá 1 giờ thì kiểm "
    "hạn mức số WhatsApp ở Meta."
)
_RATE_OK_TEXT = "✅ WhatsApp nhận tin lại bình thường."


def _is_rate_error(status: int | None) -> bool:
    return status == 429


def _alert_rate() -> None:
    """Tell ops once per hour (same guard as _alert_token) that WhatsApp answers 429."""
    global _last_rate_alert, _rate_alert_open
    try:
        now = _now()
        if (_last_rate_alert is not None
                and 0 <= now - _last_rate_alert < 3600):
            return
        _last_rate_alert = now
        _rate_alert_open = True
        admin_notify.send_ops_sync(_RATE_ALERT_TEXT, [])
    except Exception:
        log.warning("Meta rate alert failed", exc_info=True)


def _rate_recovered() -> None:
    """A send went through after a 429 alert was sent: say so once."""
    global _rate_alert_open
    if not _rate_alert_open:
        return
    _rate_alert_open = False
    try:
        admin_notify.send_ops_sync(_RATE_OK_TEXT, [])
    except Exception:
        log.warning("Meta rate recovery notice failed", exc_info=True)


def _alert_for_http_error(exc: Exception, body: bytes | None = None) -> None:
    status = getattr(exc, "code", None)
    if body is None:
        body = b""
    if not body and hasattr(exc, "read"):
        try:
            body = exc.read()
        except Exception:
            body = b""
    if _is_token_error(status, body):
        _alert_token()
    elif _is_rate_error(status):
        _alert_rate()

# ------------------------------------------------------------------ send

_graph_err = threading.local()
# Meta codes where a retry cannot help: 131047 = >24 h since the user's last message
# (re-engagement needed), 131026 = message undeliverable to this recipient.
PERMANENT_GRAPH_CODES = (131047, 131026)


def last_graph_error():
    """Meta error.code of the most recent failed _graph_post on this thread (None if none)."""
    return getattr(_graph_err, "code", None)


def _error_code(body) -> int | None:
    try:
        code = json.loads(body or b"{}").get("error", {}).get("code")
        return int(code) if code is not None else None
    except (AttributeError, TypeError, ValueError):
        return None


SEND_GAP = float(os.environ.get("WA_SEND_GAP", "1.0"))   # WASESSION-D: 1 message per second per chat
_pace_lock = threading.Lock()
_pace_next: dict = {}       # recipient -> earliest time the next message may go out


def _pace(to) -> None:
    """Reserve the next send slot of this chat and wait for it (other chats are not held up)."""
    if SEND_GAP <= 0 or not to:
        return
    with _pace_lock:
        now = time.time()
        slot = max(now, _pace_next.get(to, 0.0))
        _pace_next[to] = slot + SEND_GAP
        if len(_pace_next) > 2000:
            for k in [k for k, t in _pace_next.items() if t < now]:
                _pace_next.pop(k, None)
    if slot > now:
        time.sleep(slot - now)


def _graph_post(payload: dict):
    """POST to Graph. Returns the sent message id (str) on success, True when
    sent but no id could be read, False on failure (the Meta error code, when
    there is one, is then in last_graph_error())."""
    _graph_err.code = None
    if ACCESS_TOKEN and PHONE_NUMBER_ID:
        _pace(payload.get("to"))
    if not ACCESS_TOKEN or not PHONE_NUMBER_ID:
        log.warning("WA creds missing; cannot send: %s", str(payload)[:120])
        return False
    req = urllib.request.Request(
        f"{GRAPH}/{PHONE_NUMBER_ID}/messages",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {ACCESS_TOKEN}",
                 "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read()
            if status != 200:
                _graph_err.code = _error_code(body)
                if _is_token_error(status, body):
                    _alert_token()
                elif _is_rate_error(status):
                    _alert_rate()
                return False
            _rate_recovered()
            mid = ""
            try:
                log.info("graph send ok kind=%s", payload.get("type"))
                mid = json.loads(body or b"{}")["messages"][0]["id"]
                if isinstance(mid, str) and mid:
                    return mid
                mid = ""
            except Exception:  # noqa: BLE001 - id is optional
                mid = ""
            finally:
                _log_msgio("out", payload.get("type"), mid)
            return True
    except Exception as exc:
        err_body = b""
        if hasattr(exc, "read"):
            try:
                err_body = exc.read()
            except Exception:  # noqa: BLE001
                err_body = b""
            _graph_err.code = _error_code(err_body)
        _alert_for_http_error(exc, err_body)
        log.warning("graph send failed code=%s", _graph_err.code, exc_info=True)
        return False


def wa_send_text(to: str, body: str, quote_msg_id: str = ""):
    payload = {"messaging_product": "whatsapp", "recipient_type": "individual",
               "to": to, "type": "text", "text": {"body": body}}
    if quote_msg_id:
        payload["context"] = {"message_id": quote_msg_id}
    return _graph_post(payload)


def wa_send_reaction(to: str, msg_id: str, emoji: str = "✅") -> bool:
    return _graph_post({
        "messaging_product": "whatsapp", "recipient_type": "individual",
        "to": to, "type": "reaction",
        "reaction": {"message_id": msg_id, "emoji": emoji}})


def build_interactive_payload(to_phone: str, body: str, buttons: list,
                              quote_msg_id: str = "") -> dict:
    """Cloud API interactive reply-button payload (max 3, title <= 20)."""
    items = [{"type": "reply",
              "reply": {"id": str(bid)[:256], "title": str(title)[:20]}}
             for bid, title in buttons[:3]]
    payload = {"messaging_product": "whatsapp", "recipient_type": "individual",
               "to": to_phone, "type": "interactive",
               "interactive": {"type": "button", "body": {"text": body},
                               "action": {"buttons": items}}}
    if quote_msg_id:
        payload["context"] = {"message_id": quote_msg_id}
    return payload


LIST_MAX_ROWS = 10          # Cloud API: a list message holds at most 10 rows
LIST_TITLE_MAX = 24
LIST_DESC_MAX = 72
LIST_BUTTON = "Chọn"
ACK_TEXT = "⏳ Em đã nhận, đang đọc tin…"   # same words as the Zalo bridge


def _short(text: str, limit: int) -> str:
    text = str(text or "")
    return text if len(text) <= limit else text[:limit - 1] + "…"


def build_list_payload(to_phone: str, body: str, rows: list,
                       quote_msg_id: str = "") -> dict:
    """Cloud API list message: one tap per choice, like Telegram's inline
    keyboard. Used when the choices do not fit 3 reply buttons of 20 chars.
    A label longer than the row title keeps its words in the row description."""
    items = []
    for rid, label in rows[:LIST_MAX_ROWS]:
        label = str(label or "")
        item = {"id": str(rid)[:200], "title": _short(label, LIST_TITLE_MAX)}
        if len(label) > LIST_TITLE_MAX:
            item["description"] = _short(label, LIST_DESC_MAX)
        items.append(item)
    payload = {"messaging_product": "whatsapp", "recipient_type": "individual",
               "to": to_phone, "type": "interactive",
               "interactive": {"type": "list", "body": {"text": body},
                               "action": {"button": LIST_BUTTON,
                                          "sections": [{"rows": items}]}}}
    if quote_msg_id:
        payload["context"] = {"message_id": quote_msg_id}
    return payload


def relay_payload(to_phone: str, body: str, options: list,
                  quote_msg_id: str = "") -> dict | None:
    """Interactive payload for one bot question, or None for plain text.

    With tappable choices the message reads like Telegram: the trailing
    "Gõ số để chọn: 1. … 2. …" block (written for Zalo, which has no buttons)
    is dropped from the body, and a "1. " the bot put in front of a label is
    dropped from the button/row (typing the number still answers)."""
    labels = [strip_number_prefix(o.get("label")) for o in options]
    ids = [f"n:{o['n']}" for o in options]
    if not 1 <= len(options) <= LIST_MAX_ROWS:
        return None
    short = _tap_words(_without_number_block(body), labels)
    if len(options) <= 3 and all(len(x) <= 20 for x in labels):
        return build_interactive_payload(
            to_phone, short[:1024], list(zip(ids, labels)), quote_msg_id=quote_msg_id)
    return build_list_payload(
        to_phone, short[:4096], list(zip(ids, labels)), quote_msg_id=quote_msg_id)




def _tap_words(body: str, labels: list) -> str:
    """BWFIX I (28/11): bridge_relay turns every "bấm" into "gõ số" for Zalo (no buttons). Here the
    choices ARE buttons, so "gõ số Hủy bài này" (a button label) reads "bấm Hủy bài này" again; a real
    "gõ số" (typing a number) is left alone."""
    for label in sorted((x for x in labels if x), key=len, reverse=True):
        body = re.sub(r"(?i)\bgõ số(\s+)" + re.escape(label),
                      lambda m, lb=label: "bấm" + m.group(1) + lb, body)
    return body


NUMBER_BLOCK_HEAD = "Gõ số để chọn:"
NUMBER_BLOCK_HEADS = (NUMBER_BLOCK_HEAD, "Type a number to choose:")   # PENDSKIP lượt 4: English re-ask


def _without_number_block(body: str) -> str:
    lines = (body or "").split("\n")
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip("*_ ") in NUMBER_BLOCK_HEADS:
            kept = "\n".join(lines[:i]).rstrip()
            return kept or "Chọn một mục:"
    return body or "Chọn một mục:"


def parse_button_reply(msg: dict) -> str | None:
    if (msg or {}).get("type") != "interactive":
        return None
    inter = msg.get("interactive") or {}
    return ((inter.get("button_reply") or inter.get("list_reply") or {})
            .get("id"))


def tg_send(telegram_id: int, text: str):
    if not BOT_TOKEN:
        return
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data=json.dumps({"chat_id": telegram_id, "text": text}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except Exception:
        log.warning("telegram notify failed", exc_info=True)


def download_media(media_id: str) -> bytes | None:
    """Two-step Cloud API media download: id -> temp URL -> bytes."""
    if not ACCESS_TOKEN:
        return None
    try:
        req = urllib.request.Request(
            f"{GRAPH}/{media_id}",
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read()
            if _is_token_error(status, body):
                _alert_token()
            url = json.loads(body)["url"]
        req = urllib.request.Request(
            url, headers={"Authorization": f"Bearer {ACCESS_TOKEN}"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read()
            if _is_token_error(status, body):
                _alert_token()
                return None
            return body
    except Exception as exc:
        _alert_for_http_error(exc)
        log.warning("media download failed for %s", media_id, exc_info=True)
        return None

# ------------------------------------------------------------------ engine

_engines: dict[str, Batcher] = {}
_engines_lock = threading.Lock()
_guide_sent: dict[str, float] = {}
_acked: dict[str, float] = {}           # "<phone>:<batch_id>" -> acked at
_rate: dict[str, list] = {}
RATE_LIMIT = 20          # events per minute per sender
GUIDE_INTERVAL = 3600


def get_engine(sender: str) -> Batcher:
    with _engines_lock:
        eng = _engines.get(sender)
        if eng is None:
            snap = st.load_snapshot(sender)
            eng = (Batcher.restore(snap, quick_close=QUICK_CLOSE) if snap
                   else Batcher(quick_close=QUICK_CLOSE))
            _engines[sender] = eng
        return eng


PERSIST_TRIES = 3
PERSIST_RETRY_DELAY = 0.5
_persist_dirty: set = set()     # senders whose snapshot could not be saved yet


def persist(sender: str) -> bool:
    """WASESSION-A (02/12): saving the state snapshot never raises.

    A locked DB used to raise out of route_event after the message was already in the in-memory
    gatherer, so the broker was told "gửi lại" while the batch was still flushed and forwarded
    (a duplicate post when the broker obeyed).  Now: retry a few times, then remember the sender
    and let the tick loop save again; the message itself is not affected."""
    eng = _engines.get(sender)
    if eng is None:
        return True
    for i in range(PERSIST_TRIES):
        try:
            st.save_snapshot(sender, eng.snapshot(), time.time())
            _persist_dirty.discard(sender)
            return True
        except Exception:
            log.warning("persist failed try=%d", i + 1, exc_info=True)
            if i + 1 < PERSIST_TRIES:
                time.sleep(PERSIST_RETRY_DELAY)
    _persist_dirty.add(sender)
    return False


def _you(tg_id) -> str:
    """The broker's chosen address (anh / chị / bạn), as the Telegram bot uses."""
    if tg_id is None:
        return "anh/chị"
    try:
        from db.brokers import broker_pronoun
        return broker_pronoun(tg_id)
    except Exception:
        return "anh/chị"


def _you_chosen(tg_id) -> str:
    """Broker's chosen address only; "anh/chị" until they have chosen one."""
    if tg_id is None:
        return "anh/chị"
    try:
        from db.brokers import broker_pronoun_choice
        return broker_pronoun_choice(tg_id) or "anh/chị"
    except Exception:
        return "anh/chị"


def _cap(word: str) -> str:
    return word[:1].upper() + word[1:]


def _summary_from_parsed(p: dict, n_photos: int, n_other: int) -> str:
    bits = []
    if p.get("bedrooms"):
        bits.append(f"{p['bedrooms']:g}PN" if isinstance(p["bedrooms"], float)
                    else f"{p['bedrooms']}PN")
    if p.get("district"):
        bits.append(p["district"])
    if p.get("price_vnd"):
        v = p["price_vnd"]
        bits.append(f"{v / 1e6:g}tr" if v >= 1_000_000 else f"{v:,}đ")
    head = " ".join(bits) if bits else "Tin mới"
    tail = f" + {n_photos} ảnh" if n_photos else " (chưa có ảnh)"
    if n_other:
        tail += f" (bỏ qua {n_other} file/video — em chỉ nhận ảnh)"
    return head + tail


def batch_summary(b) -> str:
    return _summary_from_parsed(b.parsed, len(b.photos), len(b.others))


RATE_NOTICE_TEXT = ("{you} gửi nhanh quá, em chưa nhận được các tin vừa rồi ạ. "
                    "{you} chờ 1 phút rồi gửi lại những tin đó giúp em nhé.")
ANSWER_FAILED_TEXT = "Em chưa nhận được câu trả lời, {you} gửi lại hoặc mở Telegram giúp em."
# SILENCE3 (Khanh 02/12): same sentence as the Zalo bridge (core.js TROUBLE_TEXT / BUSY_TEXT).
TROUBLE_TEXT = "Em gặp trục trặc, {you} gửi lại giúp em."
BUSY_TEXT = "Em đang bận một chút, tin của {you} em đã nhận và sẽ xử lý ngay khi em quay lại."
_rate_notice_at: dict = {}
_trouble_at: dict = {}
_busy_told: dict = {}       # phone -> last-heartbeat value of the outage already told


def _rate_notice_due(sender: str) -> bool:
    """SILENCE A5: at most one 'slow down' notice per sender per minute."""
    now = time.time()
    if now - _rate_notice_at.get(sender, 0) < 60:
        return False
    _rate_notice_at[sender] = now
    return True


def _report_trouble(sender_raw: str) -> bool:
    """SILENCE3: handling a webhook event failed; tell the broker (at most once a minute), never raise."""
    try:
        phone = wam.normalize_phone(sender_raw)
        if not phone:
            return False
        now = time.time()
        if now - _trouble_at.get(phone, 0) < 60:
            return False
        _trouble_at[phone] = now
        you = _you(wam.get_telegram_id_by_phone(phone))
        wa_send_text(phone, TROUBLE_TEXT.format(you=you))
        return True
    except Exception:
        log.warning("report trouble failed", exc_info=True)
        return False


def _note_bot_busy(phone: str, tg_id) -> bool:
    """SILENCE3: the main bot's heartbeat is older than 2 minutes -> one line per outage per broker.
    The message itself is processed as usual (it waits in the shared DB). No heartbeat = silent."""
    try:
        stale = bridge_db.stale_beat("bot")
        if stale is None or _busy_told.get(phone) == stale:
            return False
        _busy_told[phone] = stale
        wa_send_text(phone, BUSY_TEXT.format(you=_you(tg_id)))
        return True
    except Exception:
        log.warning("bot busy notice failed", exc_info=True)
        return False


def _rate_ok(sender: str) -> bool:
    now = time.time()
    hits = [t for t in _rate.get(sender, []) if now - t < 60]
    if len(hits) >= RATE_LIMIT:
        _rate[sender] = hits
        return False
    hits.append(now)
    _rate[sender] = hits
    return True

# ------------------------------------------------------------------ actions

def _download_batch_photos(b) -> tuple[list, int]:
    """Returns (photo_bytes_list, failed_count)."""
    datas, failed = [], 0
    for mid in b.photos:
        data = download_media(mid)
        if data:
            datas.append(data)
        else:
            failed += 1
    return datas, failed


def do_forward(sender: str, tg_id: int, b, via_outbox_row: int = None) -> bool:
    """Hand one closed batch to the broker bot (Khanh 23/11: the bot's own
    forward intake reads it, asks its questions and shows the card to save).
    True = fully handled (handed over, or terminally refused with the broker
    told)."""
    datas, dl_failed = _download_batch_photos(b)
    try:
        # WASESSION-C: a text with no listing sign and no photo (English / Korean chat, a rented
        # notice) sits in b.notes; send it as the text so the bot answers in the text's language
        # instead of "no text or photo to forward".
        text = b.combined_text
        if not text.strip() and not b.photos and not b.others and b.notes:
            text = "\n".join(b.notes)
        result = bridge_save.forward_to_bot(
            tg_id, text, datas, channel="whatsapp",
            src_ref=b.anchor_msg_id or None)
    except Exception:
        log.warning("forward failed for batch %s", b.batch_id, exc_info=True)
        result = None

    if result is not None and result.get("ok"):
        if via_outbox_row is not None:
            st.delete_outbox(via_outbox_row)
        if b.anchor_msg_id:
            wa_send_reaction(sender, b.anchor_msg_id, "✅")
        bad = result.get("photos_failed", 0) + dl_failed
        if bad:
            wa_send_text(
                sender,
                f"⚠️ {bad} ảnh không tải được, {_you(tg_id)} gửi lại giúp em nhé.",
                quote_msg_id=b.anchor_msg_id)
        return True

    if result is not None and result.get("error") in ("empty", "no_broker"):
        if via_outbox_row is not None:
            st.delete_outbox(via_outbox_row)
        wa_send_text(sender, "⚠️ Đợt này không có chữ hay ảnh nào chuyển"
                             f" được ạ. {_cap(_you(tg_id))} gửi lại giúp em nhé.",
                     quote_msg_id=b.anchor_msg_id)
        return True

    # transient failure -> outbox retry (or schedule next retry)
    if via_outbox_row is None:
        st.enqueue_outbox(sender, {"type": "forward", "tg_id": tg_id,
                                   "batch": batch_to_dict(b)}, time.time())
        wa_send_text(sender,
                     "⏳ Chuyển tin đang gặp trục trặc, em sẽ tự thử lại và"
                     f" báo {_you(tg_id)} ngay khi xong.",
                     quote_msg_id=b.anchor_msg_id)
    return False


def handle_actions(sender: str, tg_id: int, actions: list):
    eng = get_engine(sender)
    for act in actions:
        kind = act[0]
        if kind in ("flush", "merge_into"):
            do_forward(sender, tg_id, act[1])
        elif kind == "ask_supplement":
            # Late photos: the bot's own intake decides (it already joins
            # late photos to the post they belong to), so no question here.
            eng.resolve_supplement(sender, False)
            do_forward(sender, tg_id, act[1])
        elif kind == "immediate":
            ev = act[1]
            body = (ev.body or "").strip()
            if ev.kind == "text":           # pairing code
                do_pairing(sender, body)
            elif ev.kind == "keyword" and body.upper() == "HUY LINK":
                do_unlink(sender, tg_id)
        elif kind == "offtopic":
            # BRIDGEOFFTOPIC (Khanh 28/11): one fixed sentence, at most once per 10 minutes per phone
            ev = act[1]
            if wa_offtopic.may_answer(sender):
                wa_send_text(sender, wa_offtopic.offtopic_text(ev.body or "", _you(tg_id)),
                             quote_msg_id=ev.msg_id or "")
        elif kind == "short_chat":
            ev = act[1]
            if wa_offtopic.may_answer_short(sender):
                wa_send_text(sender, wa_offtopic.short_chat_text(ev.body or "", _you_chosen(tg_id)),
                             quote_msg_id=ev.msg_id or "")
        # cancel / ignore / ignore_chat / duplicate / retracted: no reply
    persist(sender)

# ------------------------------------------------------------------ pairing

def do_pairing(phone: str, code: str):
    linked = wam.get_telegram_id_by_phone(phone)
    if linked:
        wa_send_text(phone, "Số này đã liên kết với tài khoản Telegram rồi"
                            f" ạ. {_cap(_you(linked))} cứ chuyển tiếp tin vào đây nhé.")
        return
    res = wam.redeem_wa_pairing_code(code, phone)
    if res.get("ok"):
        tg_id = res["telegram_id"]
        you = _you(tg_id)
        wa_send_text(phone, f"✅ Liên kết thành công! Từ giờ {you} chuyển tiếp"
                            " tin căn (chữ + ảnh) vào đây. Em đọc tin, hỏi"
                            f" những chỗ còn thiếu ngay tại đây, {you} trả lời"
                            " là xong; chọn Lưu thì căn mới vào kho.")
        tg_send(tg_id, f"✅ Đã liên kết WhatsApp ({phone}) với tài khoản"
                       f" của {you}. Tin {you} chuyển tiếp vào số WhatsApp của"
                       " TrueNest cũng hiện ở đây; em hỏi và nhận trả lời"
                       " ngay trong WhatsApp.")
    elif res.get("error") == "replaced":
        wa_send_text(phone, "Mã này đã được thay bằng mã mới hơn (mỗi lần gõ"
                            " /linkwhatsapp bot tạo mã mới). Anh/chị gửi mã mới nhất"
                            " trong bot Telegram giúp em nhé.")
    elif res.get("error") == "expired":
        wa_send_text(phone, "Mã đã hết hạn (mã chỉ sống 15 phút). Anh/chị"
                            " lấy mã mới trong bot bằng lệnh /linkwhatsapp nhé.")
    else:
        wa_send_text(phone, "Mã chưa đúng ạ. Anh/chị kiểm tra lại mã từ bot"
                            " Telegram (/linkwhatsapp) nhé.")


def do_unlink(phone: str, tg_id: int):
    if wam.unlink_whatsapp(phone):
        wa_send_text(phone, "✅ Đã hủy liên kết WhatsApp. Tin chuyển tiếp vào đây"
                            " sẽ không vào kho nữa. Muốn liên kết lại, lấy"
                            " mã mới trong bot bằng /linkwhatsapp nhé.")
        tg_send(tg_id, f"Đã hủy liên kết WhatsApp theo yêu cầu của {_you(tg_id)}.")


def _send_guide(phone: str):
    now = time.time()
    if now - _guide_sent.get(phone, 0) < GUIDE_INTERVAL:
        log.info("guide skipped (interval) %s", _mask_phone(phone))
        return
    _guide_sent[phone] = now
    log.info("guide sent %s", _mask_phone(phone))
    wa_send_text(phone, "Chào anh/chị 👋 Em là Daisy, trợ lý TrueNest."
                        " Để chuyển tiếp tin vào kho qua WhatsApp, anh/chị"
                        " liên kết 1 lần trong bot Telegram: mở bot →"
                        " /linkwhatsapp → gửi mã WA-XXXXXX vào đây ạ.")

# ------------------------------------------------------------------ buttons

def _log_answer(res) -> None:
    if isinstance(res, dict) and res.get("ok"):
        log.info("bridge answer kind=%s quote=%s", res.get("kind"), res.get("quote") or "none")
    else:
        # BRIDGEFIX3: an answer is never dropped silently (reason only, no ids / text)
        why = re.sub(r"\W", "_", str((res or {}).get("error") or "unknown")) if isinstance(res, dict) else "unknown"
        log.info("bridge answer drop why=%s", why)


def handle_button(sender: str, button_id: str, quote_id: str = "", src_ref: str = ""):
    phone = wam.normalize_phone(sender)
    tg_id = wam.get_telegram_id_by_phone(phone)
    if tg_id is not None and button_id.startswith("n:") and button_id[2:].isdigit():
        _log_answer(bridge_save.answer_to_bot(
            tg_id, button_id[2:], "whatsapp",
            quote_ids=[quote_id] if quote_id else [], src_ref=src_ref or None))

# ------------------------------------------------------------------ routing

_KEYWORDS = ("HUY LINK", "LUU", "BO")
EXPIRED_ANSWER_TEXT = ("Câu hỏi này đã hết hạn trả lời ở đây. Anh/chị mở bot TrueNest trên Telegram"
                       " để trả lời, hoặc gửi lại bài vào đây nhé.")


def _post_or_status(tg_id, body: str) -> str:
    """WASESSION (02/12): "status" for a rented / deposited notice, "post" for a short full post.

    Either one goes to the gatherer and the bot, never down the answer path, even while the Q&A
    session is open (the bot's own RENTGATE / intake_route decide, as on Telegram).  Anything
    else (a number, a short field answer, a quote) stays an answer; an error means "answer"."""
    try:
        from db import rented_notice, paste_drafts
        if rented_notice.read_notice(body, broker_id=tg_id):
            return "status"
        # the bot's own full-post rule (not has_listing_markers: it misses "14,500,000 VND")
        if paste_drafts.intake_route(body)[0] == "new_post":
            return "post"
    except Exception:
        log.debug("post/status check failed", exc_info=True)
    return ""


def route_event(sender_raw: str, ev: Event):
    phone = wam.normalize_phone(sender_raw)
    if not phone:
        return
    if not _rate_ok(phone):
        if _rate_notice_due(phone):
            tg = wam.get_telegram_id_by_phone(phone)
            you = _you(tg) if tg is not None else "Anh/chị"
            wa_send_text(phone, RATE_NOTICE_TEXT.format(you=_cap(you)))
        return
    tg_id = wam.get_telegram_id_by_phone(phone)
    if tg_id is None:
        from batch import is_pairing_code
        if ev.kind == "text" and is_pairing_code(ev.body or ""):
            do_pairing(phone, (ev.body or "").strip().upper())
        else:
            log.info("unlinked sender %s kind=%s pairing=%s", _mask_phone(phone), ev.kind,
                     bool(ev.kind == "text" and is_pairing_code(ev.body or "")))
            _send_guide(phone)
        return
    _note_bot_busy(phone, tg_id)
    body = (ev.body or "").strip()
    if ev.kind == "text" and re.fullmatch(r"/huy", body, re.IGNORECASE):
        # CHANNELQ (Khanh 27/11): /huy reaches the bot (its "đã huỷ" note comes back here,
        # one message) and cancels a batch still collecting, silently, like BO.
        _log_answer(bridge_save.answer_to_bot(tg_id, "/huy", "whatsapp"))
        ev = Event(sender=phone, kind="keyword", body="BO", msg_id=ev.msg_id)
    # Thử WA staging 27/11 07:05: "HUY LINK" gõ lúc bot đang hỏi bị coi là câu trả lời.
    # Từ khoá (HUY LINK / LUU / BO) và /huy được xét trước nhánh phiên hỏi-đáp.
    if ev.kind == "text" and body.upper() in _KEYWORDS:
        ev = Event(sender=phone, kind="keyword", body=body.upper(), msg_id=ev.msg_id)
    if ev.kind == "text":
        from batch import is_pairing_code
        if is_pairing_code(body):
            do_pairing(phone, body.upper())     # staging 27/11 07:10: mã bị coi là câu trả lời
            return
    if ev.kind == "text" and is_social_greeting(body):
        you = _you(tg_id)
        wa_send_text(phone,
                     f"Chào {you} 👋 {_cap(you)} chuyển tiếp tin căn (chữ + ảnh) vào đây nhé.",
                     quote_msg_id=ev.msg_id or "")
        return
    quote_id = (ev.meta or {}).get("quote_id") if ev.kind == "text" else None
    own = ""
    if ev.kind == "text" and len(body) <= 300 and not quote_id and parse_number(ev.body) is None:
        own = _post_or_status(tg_id, body)
        if own == "status":
            ev.meta = {**(ev.meta or {}), "status_notice": True}
    if ev.kind == "text" and len(body) <= 300 and not own:
        if bridge_db.active_channel(tg_id, channel="whatsapp") is not None:
            res = bridge_save.answer_to_bot(
                tg_id, ev.body or "", "whatsapp",
                quote_ids=[quote_id] if quote_id else [], src_ref=ev.msg_id or None)
            _log_answer(res)
            # staging 27/11 07:09: after "Đã lưu" nothing is waiting -> the text is a new post
            if not (isinstance(res, dict) and res.get("error") == "nothing_waiting"):
                if not (isinstance(res, dict) and res.get("ok")):
                    # SILENCE A4: a failed answer used to vanish (log only); say so.
                    wa_send_text(phone, ANSWER_FAILED_TEXT.format(you=_you(tg_id)),
                                 quote_msg_id=ev.msg_id or "")
                return
        # BRIDGEFIX3: no live WhatsApp session. A short answer (a number, or a quote of a
        # bridge message) gets one fixed notice instead of being swallowed; a post goes on.
        if parse_number(ev.body) is not None or quote_id:
            log.info("bridge answer drop why=no_session")
            wa_send_text(phone, EXPIRED_ANSWER_TEXT)
            return
    if ev.kind == "text" and body.upper() in _KEYWORDS:
        ev = Event(sender=phone, kind="keyword", body=body.upper(),
                   msg_id=ev.msg_id)
    else:
        ev.sender = phone
    eng = get_engine(phone)
    entered = time.time()
    previous = eng.batches.get(phone)
    actions = eng.on_event(ev)
    _ack_new_batch(phone, previous, eng.batches.get(phone), ev, entered)
    handle_actions(phone, tg_id, actions)


def _ack_new_batch(phone: str, previous, opened, ev: Event, entered: float):
    """Like Zalo (BRIDGEACK 25/11): the first message of a new batch gets
    "⏳ Em đã nhận, đang đọc tin…" quoting that message, once per batch."""
    if opened is None or (previous is not None and previous.batch_id == opened.batch_id):
        return
    key = f"{phone}:{opened.batch_id}"
    if key in _acked:
        return
    _acked[key] = entered
    for old in [k for k, t in _acked.items() if entered - t > 3600]:
        _acked.pop(old, None)
    sent = wa_send_text(phone, ACK_TEXT, quote_msg_id=opened.anchor_msg_id or ev.msg_id or "")
    log.info("bridge ack batch=%s ms=%d ok=%d", opened.batch_id,
             max(0, round((time.time() - entered) * 1000)), 1 if sent else 0)


def _extract(event: dict):
    """Split a webhook payload into (intake events, button taps)."""
    events, buttons = [], []
    for entry in event.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                sender = msg.get("from", "")
                mid = msg.get("id", "")
                mtype = msg.get("type")
                ctx = msg.get("context")
                quote_id = ctx.get("id") if isinstance(ctx, dict) else None
                quote_id = quote_id if isinstance(quote_id, str) else ""
                if mtype == "interactive":
                    bid = parse_button_reply(msg)
                    if bid:
                        buttons.append((sender, bid, quote_id, mid))
                elif mtype == "text":
                    events.append((sender, Event(
                        sender=sender, kind="text",
                        body=(msg.get("text") or {}).get("body", ""),
                        msg_id=mid,
                        meta={"quote_id": quote_id} if quote_id else {})))
                elif mtype in ("image", "video", "audio", "document"):
                    media = msg.get(mtype) or {}
                    events.append((sender, Event(
                        sender=sender, kind=mtype,
                        photo_id=media.get("id", ""),
                        caption=media.get("caption", ""), msg_id=mid)))
                elif mtype == "location":
                    loc = msg.get("location") or {}
                    events.append((sender, Event(
                        sender=sender, kind="location", photo_id=mid,
                        msg_id=mid, meta={"lat": loc.get("latitude"),
                                          "lng": loc.get("longitude")})))
                elif mtype == "contacts":
                    events.append((sender, Event(
                        sender=sender, kind="contact", photo_id=mid,
                        msg_id=mid)))
                elif mtype in ("sticker", "reaction", "unsupported"):
                    events.append((sender, Event(
                        sender=sender, kind="reaction", msg_id=mid)))
    return events, buttons

# ------------------------------------------------------------------ tick

def _mask_phone(phone) -> str:
    s = str(phone or "")
    return ("***" + s[-3:]) if len(s) > 3 else "***"


def _relay_failed(row: dict, phone, code, now: float) -> None:
    """WARETRY: count a failed relay send; give up after 3 tries (or at once for a
    permanent Meta code) and fall back to the broker's Telegram chat."""
    permanent = code in PERMANENT_GRAPH_CODES
    failed = bridge_db.record_relay_failure(row["id"], code, permanent=permanent, now=now)
    log.warning("wa relay send failed row=%s broker=%s to=%s code=%s try=%s%s",
                row["id"], row["broker_id"], _mask_phone(phone), code,
                int(row.get("attempts") or 0) + 1, " -> failed" if failed else "")
    if not failed:
        return
    tg_id = row["broker_id"]
    note = (f"WhatsApp chưa nhận được tin này nên em gửi ở đây. {_cap(_you(tg_id))} nhắn 1 tin "
            "bất kỳ vào WhatsApp TrueNest để em gửi tiếp qua đó nhé.")
    # tg_send is a direct Bot API call: it does not go through bridge_relay, so the
    # fallback is never mirrored back to WhatsApp. Text only: the question body already
    # carries its numbered choices, and tg_send has no keyboard support.
    body = f"{note}\n\n{row.get('text') or ''}"
    tg_send(tg_id, body)


def _tick_once():
    now = time.time()
    for row in bridge_db.pending_relays("whatsapp"):
        phone = bridge_db.recipient_for("whatsapp", row["broker_id"])
        if not phone:
            continue
        try:
            options = json.loads(row.get("options_json") or "[]")
        except (TypeError, ValueError):
            options = []
        body = row.get("text") or ""
        if os.environ.get("BRIDGE_ZALO_STYLES") == "1":
            try:
                body = wa_format(body, json.loads(row.get("styles_json") or "[]"))
            except (TypeError, ValueError):
                pass
        quote_ref = str(row.get("quote_ref") or "")
        payload = relay_payload(phone, body, options, quote_msg_id=quote_ref)
        if payload is not None:
            sent = _graph_post(payload)
        else:
            sent = wa_send_text(phone, body, quote_msg_id=quote_ref)
        if sent:
            bridge_db.mark_relay_sent(
                row["id"], now=now,
                ext_msg_id=sent if isinstance(sent, str) and sent else None)
        else:
            _relay_failed(row, phone, last_graph_error(), now)
    for sender, eng in list(_engines.items()):
        tg_id = wam.get_telegram_id_by_phone(sender)
        if tg_id is None:
            continue
        acts = eng.tick()
        if acts:
            handle_actions(sender, tg_id, acts)
    for sender in list(_persist_dirty):
        try:
            st.save_snapshot(sender, _engines[sender].snapshot(), now)
            _persist_dirty.discard(sender)
        except KeyError:
            _persist_dirty.discard(sender)
        except Exception:
            log.warning("persist retry failed", exc_info=True)
    for row in st.due_outbox(now):
        payload = row["payload"]
        b = batch_from_dict(payload["batch"])
        if payload.get("type") != "forward":    # rows from the old save/append flow
            st.delete_outbox(row["id"])
            continue
        if not do_forward(row["sender"], payload["tg_id"], b,
                          via_outbox_row=row["id"]):
            attempts = row["attempts"] + 1
            if attempts > len(OUTBOX_BACKOFF):
                st.delete_outbox(row["id"])
                wa_send_text(row["sender"],
                             "❌ Em không chuyển được đợt này sau nhiều lần"
                             f" thử. {_cap(_you(payload.get('tg_id')))} gửi lại giúp em nhé.",
                             quote_msg_id=b.anchor_msg_id)
            else:
                st.update_outbox(row["id"], attempts,
                                 now + OUTBOX_BACKOFF[attempts - 1])


def _tick_loop():
    while True:
        time.sleep(1)
        try:
            _tick_once()
        except Exception:
            log.warning("tick failed", exc_info=True)

# ------------------------------------------------------------------ http

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        q = parse_qs(urlparse(self.path).query)
        if (q.get("hub.mode", [""])[0] == "subscribe"
                and q.get("hub.verify_token", [""])[0] == VERIFY_TOKEN
                and VERIFY_TOKEN):
            body = q.get("hub.challenge", [""])[0].encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(403)
            self.end_headers()

    def do_POST(self):
        if not self.path.startswith("/wa-webhook"):
            self.send_response(404)
            self.end_headers()
            return
        length_header = self.headers.get("Content-Length")
        try:
            if length_header is None:
                raise ValueError("missing Content-Length")
            length = int(length_header)
            if length < 0:
                raise ValueError("negative Content-Length")
        except (TypeError, ValueError):
            self.send_response(400)
            self.end_headers()
            return
        if length > 1_048_576:
            self.send_response(413)
            self.end_headers()
            return
        raw = self.rfile.read(length)
        expected = "sha256=" + hmac.new(
            APP_SECRET.encode(), raw, hashlib.sha256).hexdigest()
        supplied = self.headers.get("X-Hub-Signature-256", "")
        if not APP_SECRET or not hmac.compare_digest(supplied, expected):
            self.send_response(403)
            self.end_headers()
            return
        try:
            event = json.loads(raw or b"{}")
        except Exception:
            self.send_response(400)
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()
        try:
            events, buttons = _extract(event)
            log.info("webhook in events=%d buttons=%d", len(events), len(buttons))
            for _s, ev in events:
                _log_msgio("in", ev.kind, ev.msg_id)
            for _s, _bid, _q, src_mid in buttons:
                _log_msgio("in", "button", src_mid)
            for sender, ev in events:
                try:
                    route_event(sender, ev)
                except Exception:
                    log.warning("webhook handling failed", exc_info=True)
                    _report_trouble(sender)
            for sender, bid, quote_id, src_ref in buttons:
                try:
                    handle_button(sender, bid, quote_id, src_ref)
                except Exception:
                    log.warning("webhook handling failed", exc_info=True)
                    _report_trouble(sender)
        except Exception:
            log.warning("webhook handling failed", exc_info=True)


def check_config() -> list[str]:
    values = (
        ("WA_ACCESS_TOKEN", ACCESS_TOKEN),
        ("WA_PHONE_NUMBER_ID", PHONE_NUMBER_ID),
        ("WA_VERIFY_TOKEN", VERIFY_TOKEN),
        ("WA_APP_SECRET", APP_SECRET),
    )
    return [name for name, value in values if not value]


def main():
    missing = check_config()
    if missing:
        log.error("Missing required configuration: %s", ", ".join(missing))
        sys.exit(1)
    wam.init_whatsapp_tables()
    for sender in st.load_all_snapshots():
        get_engine(sender)      # preload open batches after a restart
    threading.Thread(target=_tick_loop, daemon=True).start()
    log.info("wa bridge v2 listening on %s:%d", HOST, PORT)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
