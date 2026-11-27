"""Bridge -> bot driver: the real bot app (bot.main()) in a child process, fake network.

Run only by tests/test_bridges_draft_23_11.py through subprocess (keeps bot.main()'s
process-wide switches - connection pool, tg_safe, parse cache - out of pytest),
same pattern as tests/acceptance/concfix/cf_driver.py.

The bridge side already ran in the test process and left one outbox row
"bridge_forward" in the DB. Here the real app starts with its real jobs: the
2-second outbox job picks the row, intake.feat_bridge posts the original and
queues the forwarded updates, the normal intake builds the summary card. Then
the broker taps [Đúng rồi, lưu tin] (cfm:save) through the same update queue.

    python bridge_bot_driver.py <db_path> <json_spec>
spec: {"broker": uid, "photos": [paths of the original photos, in order],
       "fill": {field: value}, "mut": ""}
mut="no_feed": the bot posts the original but feeds nothing to intake.
mut="auto_save": a new draft is submitted at once (skips the approval).
Prints one line "BRJSON {...}".
"""
import asyncio
import json
import os
import socket
import sys
import time
import urllib.request
from pathlib import Path

DBP, SPEC = sys.argv[1], json.loads(sys.argv[2])
if os.path.basename(DBP).lower() == "broker_bot.db":
    raise SystemExit("unsafe DB path")
ROOT = str(Path(__file__).resolve().parents[1])
os.environ.update({"BOT_DB_PATH": DBP, "TELEGRAM_BOT_TOKEN": "123456:BRIDGE-ONLY",
                   "TRANSLATION_ENABLED": "0", "WEBAPP_DEV": "0", "LISTING_AI": "0",
                   "R2_PHOTOS_ENABLED": "0"})
os.chdir(ROOT)
sys.path.insert(0, ROOT)


def _blocked(*a, **k):
    raise OSError("network blocked by bridge_bot_driver")


socket.create_connection = _blocked
urllib.request.urlopen = _blocked

from telegram import Update  # noqa: E402
from telegram.ext import Application  # noqa: E402
from telegram.request import BaseRequest  # noqa: E402

import bot  # noqa: E402
import db  # noqa: E402
from core import config  # noqa: E402

assert os.path.abspath(config.DB_PATH) == os.path.abspath(DBP)
UID = SPEC["broker"]
PHOTO_BYTES = [Path(p).read_bytes() for p in SPEC.get("photos", [])]
T0 = time.monotonic()
CALLS = []          # every Bot API call: {"m": method, "p": params (json-safe)}
_seq = {"mid": 9000, "photo": 0}


def _safe(p):
    out = {}
    for k, v in (p or {}).items():
        try:
            json.dumps(v)
            out[k] = v
        except TypeError:
            out[k] = repr(v)[:200]
    return out


def _photo_msg(cid, caption=None, mg=None):
    i = _seq["photo"]
    _seq["photo"] += 1
    _seq["mid"] += 1
    msg = {"message_id": _seq["mid"], "date": int(time.time()),
           "chat": {"id": cid, "type": "private"},
           "photo": [{"file_id": f"BRG{i}", "file_unique_id": f"u{i}",
                      "width": 1280, "height": 960, "file_size": 1000}]}
    if caption:
        msg["caption"] = caption
    if mg:
        msg["media_group_id"] = mg
    return msg


class FakeReq(BaseRequest):
    @property
    def read_timeout(self):
        return 5.0

    async def initialize(self):
        pass

    async def shutdown(self):
        pass

    async def do_request(self, url, method, request_data=None, **kw):
        if "/file/bot" in url:                       # photo download
            i = int(url.rsplit("BRG", 1)[1].split(".")[0])
            return 200, PHOTO_BYTES[i]
        m = url.rsplit("/", 1)[-1]
        p = request_data.parameters if request_data else {}
        if m != "getUpdates":
            CALLS.append({"m": m, "p": _safe(p), "t": round(time.monotonic() - T0, 3)})
        await asyncio.sleep(0.005 if m != "getUpdates" else 0.5)
        cid = int(p.get("chat_id") or 0) if isinstance(p, dict) else 0
        if m == "getMe":
            res = {"id": 1, "is_bot": True, "first_name": "Daisy", "username": "linh_bot"}
        elif m in ("sendMessage", "editMessageText", "editMessageReplyMarkup",
                   "editMessageCaption"):
            _seq["mid"] += 1
            res = {"message_id": int(p.get("message_id") or 0) or _seq["mid"],
                   "date": int(time.time()), "chat": {"id": cid, "type": "private"},
                   "text": p.get("text") or "x"}
        elif m == "sendPhoto":
            res = _photo_msg(cid, p.get("caption"))
        elif m == "sendMediaGroup":
            media = p.get("media") or []
            if isinstance(media, str):
                media = json.loads(media)
            mg = f"MG{_seq['mid']}"
            res = [_photo_msg(cid, x.get("caption"), mg) for x in media]
        elif m == "getFile":
            fid = p.get("file_id")
            res = {"file_id": fid, "file_unique_id": "u", "file_size": 1000,
                   "file_path": f"photos/{fid}.jpg"}
        elif m == "getUpdates":
            res = []
        else:
            res = True
        return 200, json.dumps({"ok": True, "result": res}).encode()


if SPEC.get("mut") == "no_feed":
    from intake import feat_bridge

    async def _no_feed(ctx, payload):
        await feat_bridge._post_original(ctx, payload["broker_id"], payload.get("text") or "",
                                         payload.get("photos") or [], "Zalo")
    feat_bridge.handle_bridge_forward = _no_feed
if SPEC.get("mut") == "auto_save":
    from intake import review_queue
    _orig_draft = review_queue.create_draft_listing

    def _auto(*a, **k):
        made = _orig_draft(*a, **k)
        if made.get("ok"):
            db.update_listing(made["listing_id"], status="submitted")
        return made
    review_queue.create_draft_listing = _auto

_real_builder = Application.builder
Application.builder = staticmethod(lambda: _real_builder().request(FakeReq())
                                   .get_updates_request(FakeReq()))
bot._single_instance_lock = lambda: None
APP = []
Application.run_polling = lambda self, *a, **k: APP.append(self)
bot.main()
app = APP[0]


def _listings():
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        return [{"id": r[0], "status": r[1]} for r in c.execute(
            "SELECT id, status FROM tg_listings WHERE broker_id = ? ORDER BY created_at", (UID,))]


def _buttons(call):
    mk = call["p"].get("reply_markup")
    if isinstance(mk, str):
        try:
            mk = json.loads(mk)
        except ValueError:
            return []
    if not isinstance(mk, dict):
        return []
    return [b.get("callback_data") for row in mk.get("inline_keyboard", []) for b in row]


def _card():
    for c in CALLS:
        for d in _buttons(c):
            if d and d.startswith("cfm:save:"):
                return c, d
    return None, None


async def _tap(data, n):
    raw = {"update_id": 900000 + n, "callback_query": {
        "id": str(n), "from": {"id": UID, "is_bot": False, "first_name": "Broker"},
        "chat_instance": "ci", "data": data,
        "message": {"message_id": 7, "date": int(time.time()),
                    "chat": {"id": UID, "type": "private"}, "text": "card"}}}
    before = len(CALLS)
    CALLS.append({"m": "_tap", "p": {"data": data}, "t": round(time.monotonic() - T0, 3)})
    before = len(CALLS)
    await app.update_queue.put(Update.de_json(raw, app.bot))
    for _ in range(300):
        await asyncio.sleep(0.05)
        if len(CALLS) > before and any(c["m"] in ("sendMessage", "editMessageText")
                                       for c in CALLS[before:]):
            await asyncio.sleep(0.5)
            break
    return [c["p"].get("text") or "" for c in CALLS[before:]]


async def _observe(rows, seconds):
    """Split-batch mode: queue each extra bridge row `after` s from start, tap nothing."""
    async def feed():
        for r in rows:
            await asyncio.sleep(max(0.0, r["after"] - (time.monotonic() - T0)))
            db.queue_notification("bridge_forward", None, r["payload"])
            CALLS.append({"m": "_row_queued", "p": {}, "t": round(time.monotonic() - T0, 3)})
    task = asyncio.create_task(feed())
    await asyncio.sleep(seconds)
    task.cancel()
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        rows_db = [{"id": r[0], "status": r[1], "n_photos": len(json.loads(r[2] or "[]"))}
                   for r in c.execute("SELECT id, status, photos FROM tg_listings "
                                      "WHERE broker_id = ? ORDER BY created_at", (UID,))]
    return rows_db


def _relay_rows():
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        c.row_factory = None
        cols = [r[1] for r in c.execute("PRAGMA table_info(bridge_relay_out)")]
        rows = c.execute("SELECT * FROM bridge_relay_out WHERE broker_id = ? ORDER BY id",
                         (UID,)).fetchall() if cols else []
    out = []
    for r in rows:
        d = dict(zip(cols, r))
        d["options"] = json.loads(d.get("options_json") or "[]")
        out.append(d)
    return out


async def _quiet(still=1.5, cap=10.0):
    """Wait until the bot has mirrored nothing new for `still` s (max `cap` s): under load
    the follow-up question can arrive well after the first reply (a fixed 1 s sleep was flaky)."""
    n, last, start = len(_relay_rows()), time.monotonic(), time.monotonic()
    while time.monotonic() - start < cap:
        await asyncio.sleep(0.1)
        now_n = len(_relay_rows())
        if now_n != n:
            n, last = now_n, time.monotonic()
        elif time.monotonic() - last >= still:
            return


async def _answers(steps):
    """Bridge Q&A mode (spec .coord/bridgeqa/spec.md): no Telegram taps. Wait for the
    card, then answer through bridge_save.answer_to_bot as the bridge would, each step
    {"pick_label": substring of a mirrored option label} or {"text": free text}."""
    import bridge_save
    for _ in range(600):
        await asyncio.sleep(0.1)
        if _card()[0]:
            break
    await asyncio.sleep(1.0)
    log = []
    for st in steps:
        if st.get("pick_any"):
            log.append(await _pick_until(st, bridge_save))
            continue
        mirrored = _relay_rows()
        text = st.get("text")
        if st.get("pick_label"):
            opts = [o for r in mirrored[-3:] for o in r["options"]
                    if st["pick_label"].lower() in (o.get("label") or "").lower()]
            text = str(opts[-1]["n"]) if opts else "__no_option__"
        n_before = len(mirrored)
        t0 = time.monotonic()
        res = bridge_save.answer_to_bot(UID, text, SPEC.get("channel", "whatsapp"))
        reply_s = None
        for _ in range(100):
            await asyncio.sleep(0.05)
            if len(_relay_rows()) > n_before:
                reply_s = round(time.monotonic() - t0, 3)
                break
        await _quiet()
        log.append({"sent": text, "result": res, "reply_s": reply_s})
    return {"calls": CALLS, "relay": _relay_rows(), "steps": log, "listings": _listings()}


async def _pick_until(st, bridge_save):
    """BRIDGEQA lượt 2: answer the newest mirrored question again and again, choosing the
    first option whose label contains one of st["pick_any"] (else option 1), until a
    mirrored text contains st["until"] or st["max"] answers were sent."""
    sent = []
    for _ in range(int(st.get("max", 8))):
        rows = _relay_rows()
        if any(st["until"].lower() in (r["text"] or "").lower() for r in rows):
            break
        with_opts = [r for r in rows if r["options"]]
        if not with_opts:
            break
        opts = with_opts[-1]["options"]
        hit = [o for want in st["pick_any"] for o in opts
               if want.lower() in (o.get("label") or "").lower()]
        choice = (hit or opts)[0]
        n_before = len(rows)
        sent.append(choice.get("label"))
        bridge_save.answer_to_bot(UID, str(choice["n"]), SPEC.get("channel", "whatsapp"))
        for _ in range(100):
            await asyncio.sleep(0.05)
            if len(_relay_rows()) > n_before:
                break
        await _quiet()
    reached = any(st["until"].lower() in (r["text"] or "").lower() for r in _relay_rows())
    return {"pick_any": sent, "reached": reached}


async def _script(steps):
    """BRIDGEQA lượt 2: plain Telegram use - {"cmd": "/macdinh"} types a message,
    {"tap": data} taps an inline button. Returns the bot's texts after each step."""
    out = []
    for i, st in enumerate(steps):
        if st.get("tap"):
            out.append(await _tap(st["tap"], 100 + i))
            continue
        raw = {"update_id": 800000 + i, "message": {
            "message_id": 500 + i, "date": int(time.time()), "text": st["cmd"],
            "chat": {"id": UID, "type": "private"},
            "from": {"id": UID, "is_bot": False, "first_name": "Broker"},
            "entities": ([{"type": "bot_command", "offset": 0, "length": len(st["cmd"].split()[0])}]
                         if st["cmd"].startswith("/") else [])}}
        before = len(CALLS)
        await app.update_queue.put(Update.de_json(raw, app.bot))
        for _ in range(200):
            await asyncio.sleep(0.05)
            if any(c["m"] in ("sendMessage", "editMessageText") for c in CALLS[before:]):
                await asyncio.sleep(0.5)
                break
        out.append([c["p"].get("text") or "" for c in CALLS[before:]])
    return out


async def main():
    await app.initialize()
    await app.start()                  # real jobs, incl. the 2-second outbox job
    if SPEC.get("script") is not None:
        texts = await _script(SPEC["script"])
        await app.stop()
        await app.shutdown()
        print("BRJSON " + json.dumps({"calls": CALLS, "texts": texts}, ensure_ascii=False))
        return
    if SPEC.get("answers") is not None:
        print("BRJSON " + json.dumps(await _answers(SPEC["answers"]), ensure_ascii=False))
        await app.stop()
        await app.shutdown()
        return
    if SPEC.get("rows"):
        listings = await _observe(SPEC["rows"], SPEC.get("observe", 40))
        await app.stop()
        await app.shutdown()
        print("BRJSON " + json.dumps({"calls": CALLS, "listings": listings}, ensure_ascii=False))
        return
    card, data = None, None
    for _ in range(600):               # up to 60 s
        await asyncio.sleep(0.1)
        card, data = _card()
        if card:
            await asyncio.sleep(1.0)   # let late intake writes settle
            break
    before_tap = _listings()
    photos = []
    if data:
        row = db.get_listing(data.split(":", 2)[2]) or {}
        photos = [ph.get("telegram_file_id") or ph.get("file_id") if isinstance(ph, dict) else ph
                  for ph in (row.get("photos") or [])]
    replies, after = [], before_tap
    if data:
        replies = await _tap(data, 1)
        lid = data.split(":", 2)[2]
        row = db.get_listing(lid)
        if row and row["status"] in ("draft", "pending_info") and SPEC.get("fill"):
            parsed = dict(row.get("parsed") or {})
            parsed.update({k: v for k, v in SPEC["fill"].items() if not parsed.get(k)})
            db.update_listing(lid, parsed=parsed)
            replies += await _tap(data, 2)
        after = _listings()
    await app.stop()
    await app.shutdown()
    print("BRJSON " + json.dumps({
        "calls": CALLS, "card": card, "card_data": data, "before_tap": before_tap, "photos": photos,
        "after": after, "replies": replies}, ensure_ascii=False))


asyncio.run(main())
