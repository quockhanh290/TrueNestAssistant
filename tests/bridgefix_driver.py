"""BRIDGEFIX (docs/design/bridgefix-2026-11-25.md) driver: real bot.main() in a child process.

Copied from tests/bridge_bot_driver.py (same fake network, same FakeReq) plus a "story" mode
for tests/test_bridgefix_25_11.py. Run only through subprocess from pytest.

    python bridgefix_driver.py <db_path> <json_spec>
spec: {"broker": uid, "photos": [paths], "channel": "zalo", "story": [step, ...]}
"photos" = every photo the story will forward, in order (FakeReq serves downloads by index).
steps (run in order):
  {"forward": {"text": str, "photos": [paths], "src_ref": str|None}}  queue one bridge_forward row
  {"wait_card": s}        wait until a call carries a cfm:save: button (max s)
  {"sleep": s}
  {"quiet": s}            wait until nothing new is mirrored for s seconds
  {"fill": {field: v}}    fill empty parsed fields of the newest listing (stands for the broker's
                          answers to the missing-field questions; keeps the run short)
  {"mark_sent": true}     mark every pending bridge_relay_out row sent, ext_msg_id = "ext<id>"
  {"answer": {"text": str, "quote": "card"|"none"|"<ext id>", "src_ref": str|None}}
                          -> bridge_save.answer_to_bot (src_ref passed only when given: F2b)
BRIDGEFIX3 additions (old stories unchanged):
  "forward": {..., "channel": "whatsapp"}   the post comes from that bridge instead of spec["channel"]
  "answer": {..., "channel": ch}           answer from that bridge; quotes only rows sent there;
                                           "quote": "field:bedrooms" = newest question about that field
  {"mark_sent": true}                      now marks pending rows of every bridge channel
  {"expire_session": ch}                   push one channel's session past its life
  {"legacy_channel": true}                 tg_listings.source_channel -> NULL (pre-migration rows)
Every Bot API call is recorded with a short stack (repo frames only) so the test can show which
code path sent a message. Prints one line "BRJSON {...}". Content goes back to the test
process only (tests never print it).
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

if SPEC.get("mut") == "join_raises":
    # Item K: the photo join inside the bridge outbox job fails.
    from intake import feat_intake as _fi

    async def _boom(*a, **k):
        raise RuntimeError("join failed (test mutation)")
    _fi._complete_kept_photo = _boom
for _mod, _name, _val in SPEC.get("patch") or []:
    # Item C: thresholds must be read from the named constants, not a literal 600.
    import importlib
    setattr(importlib.import_module(_mod), _name, _val)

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


async def _tap(data, n, mid=7, markup=None):
    raw = {"update_id": 900000 + n, "callback_query": {
        "id": str(n), "from": {"id": UID, "is_bot": False, "first_name": "Broker"},
        "chat_instance": "ci", "data": data,
        "message": {"message_id": mid, "date": int(time.time()),
                    "chat": {"id": UID, "type": "private"}, "text": "card"}}}
    if markup:   # the keyboard Telegram shows on that message (a real tap carries it)
        raw["callback_query"]["message"]["reply_markup"] = markup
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



import logging as _logging
import traceback as _tb

LOGS = []


class _Grab(_logging.Handler):
    def emit(self, record):
        try:
            LOGS.append(record.getMessage()[:400])
        except Exception:
            pass


_logging.getLogger().addHandler(_Grab())
_ROOT_N = os.path.normcase(ROOT)


def _stack():
    out = []
    for fr in _tb.extract_stack()[:-2]:
        f = os.path.normcase(fr.filename)
        if (f.startswith(_ROOT_N) and (os.sep + "tests" + os.sep) not in f
                and "site-packages" not in f):
            out.append(f"{os.path.relpath(fr.filename, ROOT)}:{fr.lineno}:{fr.name}")
    # T2RED8 15/12: 8 -> 14. MGFIX (2) put the retry layer (tgkit/tg_retry) outside the wrappers, adding project frames below
    # every send, so the frame this suite looks for (handle_summary_card_supplement) fell out of the last 8.
    return out[-14:]


_orig_do = FakeReq.do_request


async def _do_with_stack(self, url, method, request_data=None, **kw):
    n = len(CALLS)
    res = await _orig_do(self, url, method, request_data=request_data, **kw)
    if len(CALLS) > n:
        CALLS[n]["stack"] = _stack()
        try:
            r = json.loads(res[1]).get("result")
            if isinstance(r, dict):
                CALLS[n]["res_mid"] = r.get("message_id")
        except Exception:
            pass
    return res


FakeReq.do_request = _do_with_stack


def _sources():
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "bridge_source" not in names:
            return None
        cols = [r[1] for r in c.execute("PRAGMA table_info(bridge_source)")]
        return [dict(zip(cols, r)) for r in c.execute("SELECT * FROM bridge_source")]


def _listings_full():
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        return [{"id": r[0], "status": r[1], "n_photos": len(json.loads(r[2] or "[]"))}
                for r in c.execute("SELECT id, status, photos FROM tg_listings "
                                   "WHERE broker_id = ? ORDER BY created_at", (UID,))]


async def _story(steps):
    import bridge_save
    chan = SPEC.get("channel", "zalo")
    log = []
    for st in steps:
        mark = {"step": next(iter(st)), "t": round(time.monotonic() - T0, 3),
                "n_calls": len(CALLS), "n_relay": len(_relay_rows())}
        CALLS.append({"m": "_step", "p": {"step": mark["step"]}, "t": mark["t"]})
        if "forward" in st:
            f = st["forward"]
            # BRIDGEFIX3: {"channel": "whatsapp"} on one step = a post from the OTHER bridge (two
            # sessions open at once); default stays the spec-wide channel.
            payload = {"broker_id": UID, "source": f.get("channel", chan), "text": f.get("text") or "",
                       "photos": [str(p) for p in f.get("photos") or []], "spool": ""}
            if f.get("src_ref") is not None:
                payload["src_ref"] = f["src_ref"]
            db.queue_notification("bridge_forward", None, payload)
        elif "wait_card" in st:
            # BRIDGEFIX3: {"wait_card": s, "new": true} waits for a card with a cfm:save: data not seen
            # before this step (a second post's card), not for any card already on screen.
            seen = ({d for c in CALLS for d in _buttons(c) if d and d.startswith("cfm:save:")}
                    if st.get("new") else None)
            for _ in range(int(st["wait_card"] * 10)):
                await asyncio.sleep(0.1)
                if seen is None and _card()[0]:
                    break
                if seen is not None and any(d and d.startswith("cfm:save:") and d not in seen
                                            for c in CALLS for d in _buttons(c)):
                    break
            await asyncio.sleep(0.5)
        elif "sleep" in st:
            await asyncio.sleep(st["sleep"])
        elif "quiet" in st:
            await _quiet(still=st["quiet"], cap=12.0)
        elif "fill" in st:
            rows = _listings_full()
            if rows:
                row = db.get_listing(rows[-1]["id"]) or {}
                parsed = dict(row.get("parsed") or {})
                parsed.update({k: v for k, v in st["fill"].items() if not parsed.get(k)})
                db.update_listing(rows[-1]["id"], parsed=parsed)
        elif "mark_sent" in st:
            from db import bridge as bridge_db
            for ch in sorted({chan, "zalo", "whatsapp"}):     # BRIDGEFIX3: both bridges at once
                for r in bridge_db.pending_relays(ch):
                    bridge_db.mark_relay_sent(r["id"], ext_msg_id=f"ext{r['id']}")
        elif "age" in st:
            # Contract for F7/F10: "open post <= 10 minutes" is judged from DB timestamps.
            from contextlib import closing
            from db.core import connect
            with closing(connect()) as c:
                for table in ("paste_drafts", "paste_photo_holds", "tg_listings",
                              "bridge_source"):
                    cols = {r[1] for r in c.execute(f"PRAGMA table_info({table})")}
                    for col in ("created_at", "updated_at"):
                        if col in cols:
                            c.execute(f"UPDATE {table} SET {col} = {col} - ? "
                                      f"WHERE broker_id = ? AND {col} IS NOT NULL",
                                      (float(st["age"]), UID))
                c.commit()
        elif "legacy_channel" in st:
            # BRIDGEFIX3: make this broker's listings look like rows from before the migration
            # (tg_listings.source_channel NULL = unknown channel). No-op when the column is missing.
            from contextlib import closing
            from db.core import connect
            with closing(connect()) as c:
                cols = {r[1] for r in c.execute("PRAGMA table_info(tg_listings)")}
                mark["has_column"] = "source_channel" in cols
                if "source_channel" in cols:
                    c.execute("UPDATE tg_listings SET source_channel = NULL WHERE broker_id = ?", (UID,))
                    c.commit()
        elif "expire_session" in st:
            # BRIDGEFIX3: push ONE channel's session past its 30-minute life (other channel untouched).
            from contextlib import closing
            from db.core import connect
            with closing(connect()) as c:
                c.execute("UPDATE bridge_sessions SET last_at = last_at - 7200 "
                          "WHERE broker_id = ? AND channel = ?", (UID, st["expire_session"]))
                c.commit()
        elif "run_job" in st:
            # K1: the "> 10 minutes without photos" job, called directly (contract name in the test).
            from telegram.ext import CallbackContext
            from intake import feat_bridge
            fn = getattr(feat_bridge, st["run_job"], None)
            if fn is None:
                mark["error"] = "missing " + st["run_job"]
            else:
                await fn(CallbackContext(app))
                await asyncio.sleep(0.5)
        elif "tg_text" in st or "tg_photo" in st:
            # A plain Telegram forward (hidden user, NOT a bridge label).
            _seq["mid"] += 1
            msg = {"message_id": 70000 + _seq["mid"], "date": int(time.time()),
                   "chat": {"id": UID, "type": "private"},
                   "from": {"id": UID, "is_bot": False, "first_name": "Broker"},
                   "forward_origin": {"type": "hidden_user", "date": int(time.time()),
                                      "sender_user_name": st.get("label", "Chị Hoa")}}
            if "tg_text" in st:
                msg["text"] = st["tg_text"]
            else:
                k = int(st["tg_photo"])
                msg["photo"] = [{"file_id": f"BRG{k}", "file_unique_id": f"tgu{k}",
                                 "width": 1280, "height": 960, "file_size": 1000}]
            await app.update_queue.put(Update.de_json(
                {"update_id": 700000 + _seq["mid"], "message": msg}, app.bot))
        elif "tap_relay" in st:
            # New step: the broker taps option n of the newest mirrored question ON TELEGRAM
            # (same callback_data the bot put on the button).
            rows = [x for x in _relay_rows() if x["options"]]
            opt = next((o for o in (rows[-1]["options"] if rows else [])
                        if o.get("n") == int(st["tap_relay"])), None)
            mark["tapped"] = (opt or {}).get("data")
            if opt:
                await _tap(opt["data"], 300 + len(log), mid=rows[-1].get("tg_message_id") or 7)
                mark["mid"] = rows[-1].get("tg_message_id")
                await _quiet(still=1.2, cap=10.0)
        elif "tap_text" in st:
            # BRIDGEFIX2 muc 5: tap, ON TELEGRAM, the newest button whose text is st["tap_text"]
            # (on the message that carries it); records the bot's reply and the data before/after.
            hit = None
            for c in reversed(CALLS):
                if c["m"] not in ("sendMessage", "editMessageText", "editMessageReplyMarkup"):
                    continue
                mk = c["p"].get("reply_markup")
                if isinstance(mk, str):
                    try:
                        mk = json.loads(mk)
                    except ValueError:
                        mk = None
                btn = (next((b for row in mk.get("inline_keyboard", []) for b in row
                             if b.get("text") == st["tap_text"]), None)
                       if isinstance(mk, dict) else None)
                if btn:
                    hit = (btn, c["p"].get("message_id") or c.get("res_mid"), mk)
                    break

            def _snap():
                return [[x["id"], x["status"],
                         json.dumps((db.get_listing(x["id"]) or {}).get("parsed"),
                                    sort_keys=True, ensure_ascii=False)]
                        for x in _listings_full()]
            mark["found"] = bool(hit)
            if hit:
                mark["tapped"] = hit[0].get("callback_data")
                mark["mid"] = hit[1]
                mark["before"], mark["relay_before"] = _snap(), len(_relay_rows())
                mark["texts"] = await _tap(hit[0].get("callback_data") or "", 400 + len(log),
                                           mid=hit[1], markup=hit[2])
                await asyncio.sleep(0.5)
                mark["after"], mark["relay_after"] = _snap(), len(_relay_rows())
        elif "tap_data" in st:
            # Tap raw callback_data on a given Telegram message (old buttons, BTNLOCK cross-check).
            mark["before"] = [[x["id"], x["status"],
                               json.dumps((db.get_listing(x["id"]) or {}).get("parsed"),
                                          sort_keys=True, ensure_ascii=False)]
                              for x in _listings_full()]
            data, mid = st["tap_data"], st.get("mid", 7)
            if isinstance(data, dict):
                # {"field": "bedrooms", "n": 2}: option n of the mirrored question about that
                # field, tapped on its own Telegram message.
                row = next((x for x in _relay_rows() if any(
                    f":{data['field']}:" in str(o.get("data") or "") for o in x["options"])), None)
                opt = next((o for o in (row or {}).get("options", []) if o.get("n") == data["n"]), None)
                data, mid = (opt or {}).get("data") or "", (row or {}).get("tg_message_id") or 7
            mark["tapped"] = data
            mark["texts"] = await _tap(data, 500 + len(log), mid=mid)
            await _quiet(still=1.0, cap=6.0)
            mark["after"] = [[x["id"], x["status"],
                              json.dumps((db.get_listing(x["id"]) or {}).get("parsed"),
                                         sort_keys=True, ensure_ascii=False)]
                             for x in _listings_full()]
        elif "tg_album" in st:
            # New step: a plain Telegram album (media_group_id), hidden user NOT a bridge label.
            _seq["mid"] += 1
            mg = f"TGMG{_seq['mid']}"
            for k in st["tg_album"]:
                _seq["mid"] += 1
                msg = {"message_id": 70000 + _seq["mid"], "date": int(time.time()),
                       "chat": {"id": UID, "type": "private"}, "media_group_id": mg,
                       "from": {"id": UID, "is_bot": False, "first_name": "Broker"},
                       "forward_origin": {"type": "hidden_user", "date": int(time.time()),
                                          "sender_user_name": st.get("label", "Chị Hoa")},
                       "photo": [{"file_id": f"BRG{k}", "file_unique_id": f"tga{k}",
                                  "width": 1280, "height": 960, "file_size": 1000}]}
                await app.update_queue.put(Update.de_json(
                    {"update_id": 700000 + _seq["mid"], "message": msg}, app.bot))
        elif "forward_as" in st:
            # New step: a bridge forward for ANOTHER broker (item E4).
            f = st["forward_as"]
            payload = {"broker_id": int(f["broker"]), "source": chan, "text": f.get("text") or "",
                       "photos": [], "spool": ""}
            if f.get("src_ref") is not None:
                payload["src_ref"] = f["src_ref"]
            db.queue_notification("bridge_forward", None, payload)
        elif "age_broker" in st:
            # New step: like "age" but for another broker (item E4).
            from contextlib import closing
            from db.core import connect
            ab = st["age_broker"]
            with closing(connect()) as c:
                for table in ("paste_drafts", "paste_photo_holds", "tg_listings", "bridge_source"):
                    cols = {r[1] for r in c.execute(f"PRAGMA table_info({table})")}
                    for col in ("created_at", "updated_at"):
                        if col in cols:
                            c.execute(f"UPDATE {table} SET {col} = {col} - ? "
                                      f"WHERE broker_id = ? AND {col} IS NOT NULL",
                                      (float(ab["s"]), int(ab["broker"])))
                c.commit()
        elif "run_job_fail" in st:
            # New step: run a job while send_message to `fail_chat` raises (item E3/E4).
            from intake import feat_bridge
            fn = getattr(feat_bridge, st["run_job_fail"], None)
            bad = int(st["fail_chat"])

            class _FailBot:
                def __getattr__(self, name):
                    return getattr(app.bot, name)

                async def send_message(self, chat_id, *a, **k):
                    if int(chat_id) == bad:
                        raise OSError("send failed (test)")
                    return await app.bot.send_message(chat_id, *a, **k)
            try:
                fake_ctx = type("C", (), {"bot": _FailBot(), "application": app,
                                         "job_queue": app.job_queue, "user_data": {}})()
                await fn(fake_ctx)
            except Exception as exc:  # noqa: BLE001 - the test reads it
                mark["error"] = type(exc).__name__ + ": " + str(exc)[:120]
            await asyncio.sleep(0.5)
            if st.get("count_broker"):
                from contextlib import closing
                from db.core import connect
                with closing(connect()) as c:
                    mark["other_texts"] = [r[0] for r in c.execute(
                        "SELECT text FROM bridge_relay_out WHERE broker_id = ? ORDER BY id",
                        (int(st["count_broker"]),))]
        elif "answer" in st:
            a = st["answer"]
            q = a.get("quote", "none")
            ids = None
            # BRIDGEFIX3: {"channel": ch} answers from that bridge and only quotes rows sent there.
            a_chan = a.get("channel", chan)
            mine = [x for x in _relay_rows()
                    if "channel" not in a or x.get("channel") == a_chan]
            if q == "card":
                rows = [x for x in mine
                        if any(str(o.get("data") or "").startswith("cfm:save:")
                               for o in x["options"]) and x.get("ext_msg_id")]
                ids = [rows[-1]["ext_msg_id"]] if rows else ["__no_card__"]
            elif q == "last_options":       # the newest question with options (e.g. join_ask)
                rows = [x for x in mine if x["options"] and x.get("ext_msg_id")]
                ids = [rows[-1]["ext_msg_id"]] if rows else ["__no_question__"]
            elif q.startswith("field:"):    # newest question about that field (":bedrooms:")
                key = ":" + q.split(":", 1)[1] + ":"
                rows = [x for x in mine if x.get("ext_msg_id") and any(
                    key in str(o.get("data") or "") for o in x["options"])]
                ids = [rows[-1]["ext_msg_id"]] if rows else ["__no_question__"]
            elif q != "none":
                ids = [q]
            kw = {}
            if ids is not None:
                kw["quote_ids"] = ids
            if a.get("src_ref") is not None:
                kw["src_ref"] = a["src_ref"]
            n_before = len(_relay_rows())
            try:
                res = bridge_save.answer_to_bot(UID, a["text"], a_chan, **kw)
            except TypeError as exc:          # src_ref= not accepted yet (F2b missing)
                res = {"ok": False, "error": "TypeError: " + str(exc)[:120]}
            mark["result"] = res
            mark["quote_ids"] = ids
            for _ in range(100):
                await asyncio.sleep(0.05)
                if len(_relay_rows()) > n_before:
                    break
            await _quiet(still=1.2, cap=10.0)
        log.append(mark)
    return {"calls": CALLS, "relay": _relay_rows(), "steps": log,
            "listings": _listings_full(), "sources": _sources(),
            "logs": [m for m in LOGS if "intake route" in m or "bridge" in m]}


async def main():
    await app.initialize()
    await app.start()
    out = await _story(SPEC["story"])
    await app.stop()
    await app.shutdown()
    print("BRJSON " + json.dumps(out, ensure_ascii=False, default=str))


asyncio.run(main())
