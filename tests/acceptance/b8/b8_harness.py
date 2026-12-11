"""B8 acceptance harness (Opus round 0, 11/11/2026). Spec: _spec_b8_review.md (worktree root) + "Khanh quyết" 6b0ae11.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only. If a test looks wrong, stop and report.

World: the S9ONE / S9 / CB3 world (one temporary SQLite file per test, fixed clock rw.clock.t, fake Telegram, the real
feat_renter.on_callback, the real feat_renter_outbox.renter_tick, the real webapp.server in a thread). Nothing sleeps.
New product code is reached only through need()/prod(): a missing module or function is an AssertionError in that test.

DATA CONTRACT (spec sections 1-4; the gate fixes the names so tests and code agree):
- module broker_review: REVIEW_TAGS (the 8 codes below), due(conn, viewing_id, now) -> bool,
  record_stars(tg_id, request_id, viewing_id, stars_or_None, source, now) -> (body, status) like renter_debrief.record.
  A second write for the same viewing never changes the row.
- table renter_broker_review(viewing_id PK, request_id, broker_id, stars NULL|1..5, tags JSON list, source bot|web,
  created_at, updated_at). stars NULL = the renter pressed Skip.
- renter notice kind notice:review_ask (one per viewing, only when the viewing closed without the renter's tap).
- web: GET /api/renter/debrief/{request} adds "review_due": [{"viewing": viewing_id, "broker_name", "slot_at"}];
  POST /api/renter/review/{request} {"viewing": viewing_id, "stars": 1..5 | null, "tags": [codes]}.
- admin: GET /api/admin/reviews[?days=N] (default 90) -> {"brokers": [row]}, row = {"broker_id", "name", "n", "avg",
  "dist" (counts of 1..5 stars), "skipped", "bad_tags", "good_tags", "enough" (n >= 3), ...}; rows with enough first,
  lowest avg first. GET /api/admin/reviews/{broker}[?days=N] -> {"reviews": [{"stars", "tags", ...}]}.
  Only config.ADMIN_TELEGRAM_ID with a real signature; others 403, unsigned / demo 401.
- bot: the star buttons read "1★".."5★" (a digit 1-5 next to ★ or ⭐), Skip holds "bỏ qua", Send holds "gửi",
  chips are found by a word of their approved vi label (G10: ideas, never whole sentences).
"""
import contextlib
import json
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("s9one", "s9", "cb3"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from s9one_harness import (  # noqa: E402,F401
    DONE, END, LATE, NEXT, L, NAMES, RENTER_TG, ROOT, T, Session, app, booked_one, booked_two, homes, labels, page_ok,
    payload_text, post, prod, rw)
from cb3_harness import BROKER_TOKEN, M, need  # noqa: E402,F401

DAY = 86400
HOUR = 3600
DEBRIEF = "/api/renter/debrief/"
REVIEW = "/api/renter/review/"
ADMIN_URL = "/api/admin/reviews"
GOOD = ("on_time", "as_described", "helpful", "no_pressure")
BAD = ("late", "not_as_described", "pushy_deposit", "extra_fees")
REVIEW_TAGS = GOOD + BAD
# one word of each approved vi chip label (spec section 2), lower case
CHIP_WORD = {"on_time": "đúng giờ", "as_described": "đúng như mô tả", "helpful": "nhiệt tình",
             "no_pressure": "không ép", "late": "muộn", "not_as_described": "khác mô tả",
             "pushy_deposit": "cọc", "extra_fees": "phí"}
# what must never reach a broker: every approved chip label (vi + en draft) and the star mark
LEAK_WORDS = ("Đúng giờ", "Căn đúng như mô tả", "Trả lời rõ", "Không ép", "Đến muộn", "Căn khác mô tả", "Ép đặt cọc",
              "Đòi thêm phí", "On time", "Pushed me to pay", "Asked for extra fees", "No pressure", "★")
_STAR = re.compile(r"(?:^|\D)([1-5])\s*[★⭐]|[★⭐]\s*([1-5])(?:\D|$)")


# ---- the bot screens --------------------------------------------------------------------------------------------------

def stars_on(entry):
    """{1..5: button} of one message; a review question shows all five."""
    out = {}
    for text, btn in labels(entry).items():
        m = _STAR.search(text or "")
        if m:
            out[int(m.group(1) or m.group(2))] = btn
    return out


def is_review_ask(entry):
    return sorted(stars_on(entry)) == [1, 2, 3, 4, 5]


def review_asks(calls):
    """The review questions among the messages a tick sent."""
    return [c for c in calls if is_review_ask(c)]


def assert_asked_once(calls, why=""):
    got = review_asks(calls)
    assert len(got) == 1, f"exactly one review question per viewing, got {len(got)} {why}"
    return got[0]


def assert_never_asked(calls, screen=None, why=""):
    got = review_asks(calls)
    assert not got, f"no review question here, got {len(got)} {why}"
    if screen is not None:
        assert not is_review_ask(screen), f"the screen must not ask for stars {why}"


def on_screen_ask(sess, call):
    """Put a message the tick sent on the renter's screen (to press its buttons)."""
    sess.screen = call
    return sess


def find(btns, *words):
    hits = [label for label in btns if all(w in (label or "").lower() for w in words)]
    assert len(hits) <= 1, f"words {words} match several buttons {hits}"
    return hits[0] if hits else None


def press_words(sess, *words):
    btns = sess.buttons()
    label = find(btns, *words)
    assert label, f"no button with {words} on screen; buttons are {sorted(btns)}"
    return sess.press(label)


def press_star(sess, n):
    found = stars_on(sess.screen)
    assert n in found, f"no {n}★ button on screen; buttons are {sorted(sess.buttons())}"
    return sess.press(found[n].text)


def press_chip(sess, code):
    return press_words(sess, CHIP_WORD[code])


def data_of_star(sess, n):
    found = stars_on(sess.screen)
    assert n in found, f"no {n}★ button on screen; buttons are {sorted(sess.buttons())}"
    return found[n].callback_data


def all_callbacks(entry):
    return [getattr(b, "callback_data", None) for b in labels(entry).values() if getattr(b, "callback_data", None)]


def ticks(sess, times):
    """Run one renter tick + one broker round at each time; return every renter message sent."""
    out = []
    for t in times:
        sess.at(t)
        out += sess.tick()
        sess.deliver()
    return out


# ---- the scenes ---------------------------------------------------------------------------------------------------------

def liked_one(app, rw):
    """One-home viewing of broker L, the renter pressed [Ưng]; returns (session, t0)."""
    s = booked_one(app, rw)
    sess = Session(app, rw, s)
    sess.open_ask()
    t0 = rw.clock.t
    sess.press("Ưng")
    return sess, t0


PRIVATE_WORDS = ("gộp ẩn danh", "điểm công khai")


def _text(entry):
    return (entry.get("text") or (entry.get("kw") or {}).get("text") or "") if entry else ""


def bot_done(app, rw):
    """[Ưng] then [Xong] on the bot (Khanh Q6, popup 11/11, gate-1): the tapped message becomes the S9ONE thanks line
    (or the end message in place) WITHOUT stars; the S9ONE end message + summary leave at the same instant; then ONE
    NEW message (a send, never an edit) asks 1-5 stars + Skip and explains the anonymous public score. That message is put on
    screen. Returns (session, t0)."""
    sess, t0 = liked_one(app, rw)
    out = sess.press(DONE)
    tapped = sess.screen
    assert not is_review_ask(tapped), \
        f"Q6: the Xong message stays the S9ONE thanks / end line, never the star question: {sorted(sess.buttons())}"
    seq = [e for e in out if e.get("kind") != "edit"] + sess.tick()   # same instant, no 2-minute wait
    end_at = -1 if END in _text(tapped) else next(
        (i for i, e in enumerate(seq) if _text(e).startswith(END)), None)
    assert end_at is not None, "harness: the S9ONE end message (summary) leaves right after Xong"
    asks = [i for i, e in enumerate(seq) if is_review_ask(e)]
    assert len(asks) == 1, f"Q6: exactly one new star question after Xong, got {len(asks)}"
    assert asks[0] > end_at, "Q6: the star question comes AFTER the thanks + summary, as its own message"
    ask = seq[asks[0]]
    body = _text(ask).lower()
    assert all(w in body for w in PRIVATE_WORDS), f"the question explains the anonymous public score: {_text(ask)!r}"
    sess.screen = ask
    return sess, t0


def web_done(app, rw):
    """The renter answered the only home on the web and pressed Xong (finish:true); returns the S9 scene."""
    s = booked_one(app, rw)
    Session(app, rw, s).open_ask()
    key = homes(page_ok(app, s.rid))[0]["key"]
    status, body = app.call("POST", DEBRIEF + s.rid, uid=RENTER_TG,
                            body={"home": key, "verdict": "liked", "tags": [], "finish": True})
    assert status == 200, ("harness: web Xong", status, body)
    assert closed_how(rw, s.viewing_id) == "done", "harness: the web Xong closes the viewing"
    return s


def auto_closed(app, rw):
    """[Ưng] on the bot and nothing else: the viewing closes by itself (how=auto); returns (session, calls of the
    ticks from the close to 3 days later)."""
    sess, t0 = liked_one(app, rw)
    calls = ticks(sess, (t0 + LATE, t0 + LATE + 60, t0 + LATE + 600, t0 + HOUR * 3))
    assert closed_how(rw, sess.s.viewing_id) == "auto", "harness: the viewing closes by itself 2 minutes later"
    calls += ticks(sess, (t0 + DAY, t0 + DAY * 3))
    return sess, calls


def closed_how(rw, viewing_id):
    found = rw.q("SELECT how FROM renter_debrief_closed WHERE viewing_id=?", viewing_id)
    return found[0]["how"] if found else None


# ---- reading the data ---------------------------------------------------------------------------------------------------

def migrate(rw):
    rw.bind()
    prod("db.renter").migrate(rw.path)
    rw.table("renter_broker_review")


def reviews(rw, viewing_id=None):
    rw.table("renter_broker_review")
    found = [dict(r) for r in rw.q("SELECT * FROM renter_broker_review ORDER BY created_at, viewing_id")]
    return [r for r in found if viewing_id is None or r["viewing_id"] == viewing_id]


def tags_of(row):
    return sorted(json.loads(row["tags"] or "[]"))


def due(rw, viewing_id, now=None):
    rw.bind()
    fn = need("renter.broker_review", "due")
    with contextlib.closing(prod("db.core").connect(rw.path)) as conn:
        return bool(fn(conn, viewing_id, rw.clock.t if now is None else now))


def record_stars(rw, s, stars, source="web", now=None, tg=RENTER_TG, viewing_id=None):
    rw.bind()
    fn = need("renter.broker_review", "record_stars")
    return fn(tg, s.rid, viewing_id or s.viewing_id, stars, source, rw.clock.t if now is None else now)


def review_due(app, rid, uid=RENTER_TG):
    body = page_ok(app, rid, uid)
    assert "review_due" in body, f"GET debrief must carry review_due (spec 1); keys {sorted(body)}"
    return body["review_due"]


def post_review(app, rid, viewing, stars, tags=(), uid=RENTER_TG):
    return app.call("POST", REVIEW + rid, uid=uid, body={"viewing": viewing, "stars": stars, "tags": list(tags)})


def admin_call(app, path, uid=None, signed=True):
    if uid is None:
        uid = prod("core.config").ADMIN_TELEGRAM_ID
        assert uid, "harness: the world sets config.ADMIN_TELEGRAM_ID"
    if not signed:
        return app.call("GET", path)
    return app.call("GET", path, uid=uid, token=BROKER_TOKEN)


# ---- broker never sees it -----------------------------------------------------------------------------------------------

def leaks(texts):
    """Every review word found in what a broker received."""
    joined = "\n".join(t or "" for t in texts)
    return [w for w in LEAK_WORDS if w in joined]


def broker_views(app, rid, uid=L):
    """What broker uid can read about this renter over the broker API (role broker, broker bot signature)."""
    out = {}
    for path in ("/api/renter-viewing/" + rid, "/api/clients", "/api/viewings", "/api/deals"):
        out[path] = app.call("GET", path, uid=uid, token=BROKER_TOKEN)
    return out


ALLOWED_IMPORTERS = {"renter/broker_review.py", "renter/feat_renter.py", "renter/renter_debrief.py", "webapp/api_renter.py",
                      "renter/renter_notify.py", "webapp/api_admin.py", "renter/renter_profile.py",
                      "webapp/broker_page.py", "webapp/share.py", "db/admin_brokers.py", "db/pair_events.py"}
ALLOWED_TABLE = ALLOWED_IMPORTERS | {"db/renter.py"}
_SKIP_DIRS = {"tests", ".coord", ".git", "__pycache__", "node_modules", ".venv", "venv", "UI", "stitch_ui", "docs"}
_MODULE = re.compile(r"(?<![\w.])broker_review(?!\w)")
_TABLE = re.compile(r"renter_broker_review")


def python_files(root):
    root = pathlib.Path(root)
    for f in root.rglob("*.py"):
        rel = f.relative_to(root)
        if rel.parts and (rel.parts[0] in _SKIP_DIRS or rel.parts[0].startswith(("_", "."))):
            continue
        yield rel.as_posix(), f


def outsiders(root):
    """(files naming the broker_review module, files naming the review table) outside the allowed lists."""
    mod, table = [], []
    for rel, f in python_files(root):
        text = f.read_text(encoding="utf-8", errors="replace")
        if _MODULE.search(text) and rel not in ALLOWED_IMPORTERS:
            mod.append(rel)
        if _TABLE.search(text) and rel not in ALLOWED_TABLE:
            table.append(rel)
    return sorted(mod), sorted(table)


# ---- admin numbers ------------------------------------------------------------------------------------------------------

def dist_of(row):
    """Star counts 1..5 as a list, whatever shape the API chose (dict by "1".."5" / 1..5, or a list of five)."""
    d = row.get("dist")
    if isinstance(d, dict):
        return [int(d.get(str(k), d.get(k, 0)) or 0) for k in range(1, 6)]
    assert isinstance(d, list) and len(d) == 5, f"dist must give the count of each star 1..5: {d!r}"
    return [int(x) for x in d]


def tag_counts(value):
    """{code: count} from a list of {"tag","n"} / [code, n] pairs, or a dict."""
    if isinstance(value, dict):
        return {k: int(v) for k, v in value.items()}
    out = {}
    for item in value or []:
        if isinstance(item, dict):
            out[item.get("tag") or item.get("code")] = int(item.get("n", item.get("count", 0)))
        else:
            out[item[0]] = int(item[1])
    return out


def broker_row(body, broker):
    found = [r for r in body.get("brokers", []) if int(r.get("broker_id", 0)) == broker]
    assert len(found) == 1, f"one row per broker {broker} in {json.dumps(body, ensure_ascii=False)[:400]}"
    return found[0]


def check_row(row, n, avg, dist, skipped, bad, good, enough):
    """The numbers of one admin row (spec 4); raises AssertionError naming the first wrong number."""
    assert int(row["n"]) == n, ("n", row["n"], n)
    assert abs(float(row["avg"]) - avg) <= 0.051, ("avg to one decimal", row["avg"], avg)
    assert dist_of(row) == dist, ("dist 1..5", dist_of(row), dist)
    assert int(row["skipped"]) == skipped, ("skipped", row["skipped"], skipped)
    got_bad, got_good = tag_counts(row.get("bad_tags")), tag_counts(row.get("good_tags"))
    for code, count in bad.items():
        assert got_bad.get(code) == count, ("bad chip", code, got_bad)
    for code, count in good.items():
        assert got_good.get(code) == count, ("good chip", code, got_good)
    assert not set(got_bad) & set(GOOD) and not set(got_good) & set(BAD), ("chips in the wrong group", got_bad, got_good)
    assert bool(row["enough"]) is enough, ("enough", row["enough"], enough)
