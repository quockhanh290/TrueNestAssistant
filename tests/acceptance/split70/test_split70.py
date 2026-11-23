"""SPLIT70 acceptance tests (Opus, round 0, 23/11/2026). Spec: .coord/split70/spec.md sections 2-5 and 8.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; make the tests pass in
product code. If a test looks wrong, stop and report file:line and the reason.

Decision 70 (Khanh 22/11): a post "1PN 14 triệu và 2PN 16 triệu" gets ONE question
"Bài này có 1PN 14 triệu và 2PN 16 triệu. Anh/chị muốn đăng căn nào?" with the buttons
"1PN · 14 triệu" / "2PN · 16 triệu" / "Cả hai, tách 2 tin"; "Cả hai" = two drafts, right rooms and price, same
photos. Catalog posts and single-home posts are never asked. Bot = mini app (one shared function).

Contract fixed by these tests for the new module ``intake/bundle70.py`` (imported lazily in each test, so a missing
module makes each test FAIL with the spec section, never a collection error):

    unit_options(text: str) -> list[dict]
        [] = do not ask. Each item: {"bedrooms": int (0 = studio), "label": "Studio" | "1PN" | "2PN" | ...,
        "price_vnd": int, "price_max_vnd": int | None}, in the order of the post (spec 2).
    question(options: list[dict], pronoun: str) -> (text: str, buttons: list[(label: str, key: str)])
        Only for exactly 2 options. ``pronoun`` is what core.utils.get_pronoun returns ("anh/chị", "anh", ...);
        the text starts it with a capital letter. Keys are "0", "1", "both" (spec 3).
    apply(broker_id, listing_id, choice: "0" | "1" | "both", *, source: str) -> dict
        Writes the answer on the draft (parsed["bundle70"] = {"answer": choice, "sibling": id | None}); "both"
        also makes draft B (copy of A, same photo entries and hashes) with option 1. Idempotent: a second call,
        a call on an answered draft, a deleted draft or another broker's draft never creates a listing (spec 4).
        The bot callback ``b70:<listing_id>:<0|1|both>`` and the web actions bundle0 / bundle1 / bundleboth of
        POST /api/canxem/draft/<id>/<action> must both go through ``intake.bundle70.apply`` (module attribute).

    From 3 options (Khanh 23/11, spec 2.7, 3, 4.7, 5): ``question`` gives
        "Bài này có {N} loại căn: {label} {giá}, .... {Pn} muốn đăng căn nào?" and buttons ("{label} · {giá}", "<i>")
        + ("Tất cả, tách {N} tin", "all"); the bot adds one web_app button "Chọn vài loại trong mini app" (Cần xem).
        ``apply`` choice may also be "all" or a list of index strings (["0","2"], web action bundlepick with body
        {"keys": [...]}); parsed["bundle70"]["answer"] is "all" / "0,2", "siblings" lists the copies.

Data: tests/acceptance/split70/posts.json (41 real Nhà Tốt posts, phones masked, labelled by hand 23/11) and the 300
RID posts of tests/acceptance/secfix/data/parsegold_posts.json. Photos are REAL RentInDanang photos
(scripts/e2e/fixtures/rid_photo_manifest.json, folder E2E_RID_PHOTOS, default photos/ of the main checkout); the
photo store is replaced by a fake that hashes the real file with the product functions photos.compute_dhash /
compute_phash and stores them with db.add_photo_hash, as media/photo_store._upload_entry does.

Run (PowerShell):  $env:PYTHONIOENCODING='utf-8'; python -m pytest tests/acceptance/split70 -q -p no:cacheprovider
Never import this file outside pytest (tests/conftest.py isolates the DB before bot/config are imported).
"""
import asyncio
import importlib
import json
import os
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
_CANXEM = str(HERE.parent / "canxem")
if _CANXEM not in sys.path:
    sys.path.insert(0, _CANXEM)

from cx_harness import OTHER, OWNER, Harness  # noqa: E402

import db  # noqa: E402

POSTS = json.loads((HERE / "posts.json").read_text(encoding="utf-8"))["cases"]
RID_POSTS = json.loads((ROOT / "tests" / "acceptance" / "secfix" / "data" / "parsegold_posts.json")
                       .read_text(encoding="utf-8"))
BY_ID = {c["id"]: c for c in POSTS}
TWO = [c for c in POSTS if c["kind"] == "two"]
MANY = [c for c in POSTS if c["kind"] == "many"]
CATALOG = [c for c in POSTS if c["kind"] == "catalog"]
SINGLE = [c for c in POSTS if c["kind"] == "single"]

MANIFEST = ROOT / "scripts" / "e2e" / "fixtures" / "rid_photo_manifest.json"
RID_DIR = os.environ.get("E2E_RID_PHOTOS") or r"D:\TrueNest\TrueNestAssistant\photos"
FORWARD = "Kênh thử SPLIT70"
BOTH_LABEL = "Cả hai, tách 2 tin"
SUMMARY_PREFIXES = ("cfm:save:", "cfm:edit:", "cfm:area:", "cfm:hl_done:", "cfm:add_hl:")
TICK_LINE = "Muốn đăng vài loại thì mở mini app để tick."   # Khanh "Giữ" 23/11
OLD_WARNINGS = ("Em đọc bài này có nhiều giá", "Bài có bảng giá theo loại căn")


# ------------------------------------------------------------------ helpers
def b70():
    try:
        return importlib.import_module("intake.bundle70")
    except ImportError as exc:
        raise AssertionError("intake/bundle70.py chưa có (SPLIT70 đặc tả mục 2): " + str(exc)) from None


def vnd(m):
    return None if m is None else int(round(m * 1_000_000))


def num(m):
    return ("%g" % m).replace(".", ",")


def unit(bedrooms):
    return "Studio" if bedrooms == 0 else f"{bedrooms}PN"


def price_words(e):
    if e.get("price_max_m") is not None:
        return f"{num(e['price_m'])}–{num(e['price_max_m'])} triệu"
    return f"{num(e['price_m'])} triệu"


def label_of(e):
    return e.get("label") or unit(e["bedrooms"])


def expected_question(case, pn="Anh"):
    ex = case["expect"]
    if len(ex) == 2:
        a, b = ex
        return f"Bài này có {label_of(a)} {price_words(a)} và {label_of(b)} {price_words(b)}. {pn} muốn đăng căn nào?"
    items = ", ".join(f"{label_of(e)} {price_words(e)}" for e in ex)
    return f"Bài này có {len(ex)} loại căn: {items}. {pn} muốn đăng căn nào?"


def expected_buttons(case):
    ex = case["expect"]
    out = [(f"{label_of(e)} · {price_words(e)}", str(i)) for i, e in enumerate(ex)]
    out.append((BOTH_LABEL, "both") if len(ex) == 2 else (f"Tất cả, tách {len(ex)} tin", "all"))
    return out


def raw_buttons(entry):
    markup = entry.get("markup")
    return [b for row in (getattr(markup, "inline_keyboard", None) or []) for b in row]


def buttons(entry):
    return [(getattr(b, "text", "") or "", getattr(b, "callback_data", "") or "") for b in raw_buttons(entry)]


def all_buttons(entries):
    return [b for e in entries for b in buttons(e)]


def texts(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def field(row, key):
    parsed = row.get("parsed") or {}
    return parsed[key] if key in parsed else row.get(key)


def answer_of(row):
    return ((row.get("parsed") or {}).get("bundle70") or {}).get("answer")


def live(h, uid=OWNER):
    return [db.get_listing(r["id"]) for r in h.live_listings(uid)]


def entries_of(lid):
    from media import listing_photos
    return listing_photos.list_entries(db.get_listing(lid))


_RID = []
_HASHES = {}


def rid_photos(n=3):
    """n real RID photos from different RID posts: [{"file", "path"}]."""
    if len(_RID) < n:
        if not os.path.isdir(RID_DIR):
            raise AssertionError(f"RID photo folder missing: {RID_DIR} (set E2E_RID_PHOTOS)")
        seen = set()
        for item in json.loads(MANIFEST.read_text(encoding="utf-8"))["photos"]:
            if len(_RID) >= n:
                break
            path = os.path.join(RID_DIR, item["file"])
            if item["rid"] in seen or not os.path.isfile(path):
                continue
            seen.add(item["rid"])
            _RID.append({"file": item["file"], "path": path})
    assert len(_RID) >= n, f"only {len(_RID)} RID photos found in {RID_DIR}"
    return _RID[:n]


class FakeStore:
    """Stands in for feat_intake._start_photo_store: hashes the REAL RID file behind each Telegram file id with the
    product hash functions and stores it the way media/photo_store._upload_entry does."""

    def __init__(self):
        self.calls = []
        self.by_file_id = {f"rid70_{p['file']}": p for p in rid_photos(3)}

    def __call__(self, listing_id, entry_ids=None):
        from media import listing_photos, photos
        self.calls.append(listing_id)
        listing = db.get_listing(listing_id)
        entries = listing_photos.list_entries(listing)
        for entry in entries:
            if entry_ids is not None and entry["id"] not in entry_ids:
                continue
            pic = self.by_file_id.get(entry.get("telegram_file_id"))
            if not pic:
                continue
            url = f"/media/rid70/{listing_id}/{pic['file']}"
            entries = listing_photos.set_web_url(entries, entry["id"], url)
            db.update_listing(listing_id, photos=entries)
            if pic["path"] not in _HASHES:          # hashed once per run by the product functions (speed)
                _HASHES[pic["path"]] = (photos.compute_dhash(pic["path"]), photos.compute_phash(pic["path"]))
            db.add_photo_hash(listing_id, url, *_HASHES[pic["path"]])


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    from intake import feat_intake
    harness.store = FakeStore()
    monkeypatch.setattr(feat_intake, "_start_photo_store", harness.store)
    return harness


def paste(h, uid, text, forward=True):
    """The bot path after an album + its text are gathered (feat_intake._process_buffer, the call every bot intake
    test uses). Returns (new listing id, messages sent)."""
    from intake import feat_intake
    before = {r["id"] for r in h.live_listings(uid)}
    cursor = len(h.outbox)
    buf = {"chat_id": uid, "texts": [text], "photos": list(h.store.by_file_id), "deadline": time.time(),
           "forward_source": FORWARD if forward else ""}

    async def go():
        await feat_intake._process_buffer(uid, buf, h.ctx(uid))
        await h._drain()
    asyncio.run(go())
    new = [r["id"] for r in h.live_listings(uid) if r["id"] not in before]
    assert len(new) == 1, f"setup: the post made {len(new)} drafts"
    return new[0], h.outbox[cursor:]


def b70_buttons(entries, lid):
    return [(t, d) for t, d in all_buttons(entries) if d.startswith(f"b70:{lid}:")]


def has_summary(entries, lid):
    return any(d == p + str(lid) for _t, d in all_buttons(entries) for p in SUMMARY_PREFIXES)


# =============================================================== 0. guards (green on main: the harness works)
def test_guard_posts_file_matches_spec_counts():
    assert (len(TWO), len(MANY), len(CATALOG), len(SINGLE), len(RID_POSTS)) == (17, 5, 11, 14, 300)
    assert all(len(c["expect"]) == 2 for c in TWO)
    assert [len(c.get("expect") or []) for c in MANY] == [4, 4, 4, 3, 3]
    assert all(e.get("label") for c in MANY for e in c["expect"])


def test_guard_single_post_gets_the_plain_summary_card(h):
    lid, sent = paste(h, OWNER, BY_ID["nt:4209"]["text"])
    assert has_summary(sent, lid), texts(sent)
    assert len(entries_of(lid)) == 3 and h.store.calls == [lid]


# =============================================================== 1. pure function (spec 2, 3)
@pytest.mark.parametrize("case", TWO, ids=[c["id"] for c in TWO])
def test_two_types_give_two_options_in_post_order(case):
    got = b70().unit_options(case["text"])
    want = [{"bedrooms": e["bedrooms"], "label": unit(e["bedrooms"]), "price_vnd": vnd(e["price_m"]),
             "price_max_vnd": vnd(e.get("price_max_m"))} for e in case["expect"]]
    assert [{k: o.get(k) for k in ("bedrooms", "label", "price_vnd", "price_max_vnd")} for o in got] == want, \
        f"{case['id']}: {got}"


@pytest.mark.parametrize("case", TWO, ids=[c["id"] for c in TWO])
def test_two_types_question_and_buttons_word_for_word(case):
    mod = b70()
    text, btns = mod.question(mod.unit_options(case["text"]), "anh")
    assert text == expected_question(case), case["id"]
    assert [tuple(b) for b in btns] == expected_buttons(case), case["id"]


def test_question_capitalises_the_broker_pronoun():
    mod = b70()
    case = BY_ID["nt:4036"]
    text, _ = mod.question(mod.unit_options(case["text"]), "anh/chị")
    assert text == "Bài này có 1PN 12 triệu và 2PN 14 triệu. Anh/chị muốn đăng căn nào?"
    text, _ = mod.question(mod.unit_options(case["text"]), "chị")
    assert text.endswith(". Chị muốn đăng căn nào?")


@pytest.mark.parametrize("case", MANY, ids=[c["id"] for c in MANY])
def test_many_types_options_labels_and_prices(case):
    """Spec 2.7 (Khanh 23/11 "Ghi chữ của bài"): same room count twice -> the post's own words as label."""
    got = b70().unit_options(case["text"])
    want = [{"bedrooms": e["bedrooms"], "label": e["label"], "price_vnd": vnd(e["price_m"]),
             "price_max_vnd": vnd(e.get("price_max_m"))} for e in case["expect"]]
    assert [{k: o.get(k) for k in ("bedrooms", "label", "price_vnd", "price_max_vnd")} for o in got] == want, \
        f"{case['id']}: {got}"


@pytest.mark.parametrize("case", MANY, ids=[c["id"] for c in MANY])
def test_many_types_question_and_buttons_word_for_word(case):
    """Spec 3, from 3 options (Khanh 23/11, mock ask-3)."""
    mod = b70()
    text, btns = mod.question(mod.unit_options(case["text"]), "anh")
    assert text == expected_question(case), case["id"]
    assert [tuple(b) for b in btns] == expected_buttons(case), case["id"]


def test_many_types_question_example_from_spec():
    mod = b70()
    text, btns = mod.question(mod.unit_options(BY_ID["nt:3662"]["text"]), "anh")
    assert text == ("Bài này có 4 loại căn: Studio 7,5 triệu, 1PN vách kính 9,5–10 triệu, 1PN lớn 12 triệu, "
                    "2PN 14 triệu. Anh muốn đăng căn nào?")
    assert [tuple(b) for b in btns][-1] == ("Tất cả, tách 4 tin", "all")
    assert ("1PN vách kính · 9,5–10 triệu", "1") in [tuple(b) for b in btns]


@pytest.mark.parametrize("name,cases", [("catalog", CATALOG), ("single", SINGLE), ("rid300", RID_POSTS)])
def test_never_asked(name, cases):
    assert cases, f"{name}: empty input set"
    mod = b70()
    wrong = [(c["id"], mod.unit_options(c["text"])) for c in cases if mod.unit_options(c["text"])]
    assert not wrong, f"{name}: {len(wrong)}/{len(cases)} asked: " + "; ".join(f"{i} -> {o}" for i, o in wrong[:10])


RID_CATALOG = [c for c in CATALOG if c["id"].startswith("rid:")]


def test_rid_catalog_posts_with_estimated_prices_not_asked():
    """Spec 2.6b: "Studio <10M | 1BR 8–20M | 2BR 10–20M" and "List of available ..." are catalog lines."""
    assert [c["id"] for c in RID_CATALOG] == ["rid:28730009799985888", "rid:28767864496200418",
                                              "rid:28657616580558544", "rid:28621451820841687"]
    mod = b70()
    wrong = {c["id"]: mod.unit_options(c["text"]) for c in RID_CATALOG if mod.unit_options(c["text"])}
    assert not wrong, wrong


# =============================================================== 2. bot (spec 4)
@pytest.mark.parametrize("pid", ["nt:4036", "nt:187", "nt:4802"])
def test_bot_asks_the_70_question_instead_of_the_card(h, pid):
    case = BY_ID[pid]
    lid, sent = paste(h, OWNER, case["text"])
    asked = [e for e in sent if b70_buttons([e], lid)]
    assert len(asked) == 1, "no b70 question: " + texts(sent)
    assert expected_question(case) in (asked[0]["text"] or ""), asked[0]["text"]
    assert buttons(asked[0]) == [(t, f"b70:{lid}:{k}") for t, k in expected_buttons(case)]
    assert TICK_LINE not in texts(sent) and not any(getattr(b, "web_app", None) for b in raw_buttons(asked[0]))
    assert not has_summary(sent, lid), "summary card sent together with the question"
    for phrase in OLD_WARNINGS:
        assert phrase not in texts(sent), phrase
    assert (h.ctx(OWNER).user_data.get("confirming") or {}).get("bundle70") is True


def test_bot_pick_one_writes_rooms_and_price_then_plain_card(h):
    case = BY_ID["nt:4802"]                       # 1PN 6,5–7 triệu / 2PN 9,5 triệu
    lid, _ = paste(h, OWNER, case["text"])
    sent = h.tap(OWNER, f"b70:{lid}:1")
    row = db.get_listing(lid)
    assert field(row, "bedrooms") == 2 and field(row, "price_vnd") == 9_500_000, row.get("parsed")
    assert (row["parsed"].get("bundle70") or {}).get("answer") == "1"
    assert has_summary(sent, lid), texts(sent)
    for phrase in OLD_WARNINGS:
        assert phrase not in texts(sent), phrase
    assert len(live(h)) == 1


def test_bot_pick_range_option_stores_low_end(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:4802"]["text"])
    h.tap(OWNER, f"b70:{lid}:0")
    row = db.get_listing(lid)
    assert answer_of(row) == "0", row.get("parsed")
    assert field(row, "bedrooms") == 1 and field(row, "price_vnd") == 6_500_000, row.get("parsed")


def test_bot_both_makes_two_drafts_same_photos_second_queued(h):
    case = BY_ID["nt:4036"]                       # 1PN 12 / 2PN 14
    lid, _ = paste(h, OWNER, case["text"])
    calls_before = list(h.store.calls)
    sent = h.tap(OWNER, f"b70:{lid}:both")
    rows = live(h)
    assert len(rows) == 2, [r["id"] for r in rows]
    a = db.get_listing(lid)
    b = next(r for r in rows if r["id"] != lid)
    assert (field(a, "bedrooms"), field(a, "price_vnd")) == (1, 12_000_000)
    assert (field(b, "bedrooms"), field(b, "price_vnd")) == (2, 14_000_000)
    ma, mb = a["parsed"]["bundle70"], b["parsed"]["bundle70"]       # spec 4.6 + 4.7 ("siblings" added)
    assert (ma.get("answer"), ma.get("sibling"), ma.get("siblings")) == ("both", b["id"], [b["id"]]), ma
    assert (mb.get("answer"), mb.get("sibling")) == ("both", lid), mb
    assert b.get("raw_text") == a.get("raw_text") and b.get("status") == "draft"
    assert [e.get("telegram_file_id") for e in entries_of(b["id"])] == \
        [e.get("telegram_file_id") for e in entries_of(lid)] and len(entries_of(lid)) == 3
    assert (b.get("photo_hashes") or {}) == (a.get("photo_hashes") or {}) and a.get("photo_hashes")
    assert (b.get("photo_phashes") or {}) == (a.get("photo_phashes") or {})
    assert h.store.calls == calls_before, "photos of B were fetched again"
    ud = h.ctx(OWNER).user_data
    assert (ud.get("confirming") or {}).get("listing_id") == lid
    assert b["id"] in [q.get("listing_id") for q in ud.get("confirming_queue") or []]
    assert has_summary(sent, lid) and not has_summary(sent, b["id"]), texts(sent)


def test_bot_both_second_draft_is_not_asked_as_duplicate_of_first(h):
    from db import listing_dupupdate
    from intake import feat_intake
    lid, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    h.tap(OWNER, f"b70:{lid}:both")
    others = [r["id"] for r in live(h) if r["id"] != lid]
    assert len(others) == 1, others
    other = others[0]
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("confirming", None)            # A saved or dropped: the queue moves on
    cursor = len(h.outbox)
    asyncio.run(feat_intake._promote_next_confirming(ctx, OWNER, OWNER))
    shown = h.outbox[cursor:]
    assert has_summary(shown, other), texts(shown)
    assert not listing_dupupdate.list_open_duplicate_holds(OWNER)
    assert not any(d.startswith("dup") for _t, d in all_buttons(shown)), all_buttons(shown)
    assert not b70_buttons(shown, other)


def test_bot_both_twice_and_stale_taps_never_make_a_third(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    h.tap(OWNER, f"b70:{lid}:both")
    h.tap(OWNER, f"b70:{lid}:both")
    h.tap(OWNER, f"b70:{lid}:1")
    rows = live(h)
    assert len(rows) == 2
    assert sorted((field(r, "bedrooms"), field(r, "price_vnd")) for r in rows) == [(1, 12_000_000), (2, 14_000_000)]


def test_bot_old_both_button_after_picking_one_does_nothing(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    h.tap(OWNER, f"b70:{lid}:0")
    h.tap(OWNER, f"b70:{lid}:both")
    rows = live(h)
    assert [r["id"] for r in rows] == [lid]
    assert answer_of(db.get_listing(lid)) == "0"


def test_bot_other_broker_tap_changes_nothing(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    before = db.get_listing(lid)
    h.tap(OTHER, f"b70:{lid}:both")
    h.tap(OTHER, f"b70:{lid}:1")
    assert [r["id"] for r in live(h)] == [lid] and not live(h, OTHER)
    after = db.get_listing(lid)
    assert answer_of(after) is None and field(after, "price_vnd") == field(before, "price_vnd")


def test_bot_answered_draft_not_asked_again_on_resume(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    h.tap(OWNER, f"b70:{lid}:1")
    assert answer_of(db.get_listing(lid)) == "1"
    h.ctx(OWNER, fresh=True)
    sent = h.tap(OWNER, "drafts:resume")
    assert has_summary(sent, lid), texts(sent)
    assert not b70_buttons(sent, lid)


def test_bot_unanswered_draft_asked_again_on_resume(h):
    """Spec 4.1: when the queue reaches an unanswered draft, the question shows instead of the card."""
    case = BY_ID["nt:4036"]
    lid, _ = paste(h, OWNER, case["text"])
    h.ctx(OWNER, fresh=True)
    sent = h.tap(OWNER, "drafts:resume")
    assert [d for _t, d in b70_buttons(sent, lid)] == [f"b70:{lid}:0", f"b70:{lid}:1", f"b70:{lid}:both"], \
        texts(sent)
    assert expected_question(case) in texts(sent)
    assert not has_summary(sent, lid)


@pytest.mark.parametrize("pid", [c["id"] for c in MANY])
def test_bot_many_types_asks_instead_of_the_card(h, pid):
    """Spec 3 + 4.7: one button per type, "Tất cả, tách N tin", one web_app button to Cần xem, no old warning."""
    case = BY_ID[pid]
    n = len(case["expect"])
    lid, sent = paste(h, OWNER, case["text"])
    asked = [e for e in sent if b70_buttons([e], lid)]
    assert len(asked) == 1, "no b70 question: " + texts(sent)
    assert expected_question(case) in (asked[0]["text"] or ""), asked[0]["text"]
    assert b70_buttons(asked, lid) == [(t, f"b70:{lid}:{k}") for t, k in expected_buttons(case)]
    apps = [b for b in raw_buttons(asked[0]) if getattr(b, "web_app", None) is not None]
    assert len(apps) == 1 and not getattr(apps[0], "callback_data", None), raw_buttons(asked[0])
    assert apps[0].text == "Chọn vài loại trong mini app"
    assert TICK_LINE in (asked[0]["text"] or ""), asked[0]["text"]
    assert "canxem" in (getattr(apps[0].web_app, "url", "") or "").lower(), apps[0].web_app
    assert len(raw_buttons(asked[0])) == n + 2
    assert not has_summary(sent, lid), "summary card sent together with the question"
    for phrase in OLD_WARNINGS:
        assert phrase not in texts(sent), phrase


def test_bot_many_all_makes_n_drafts_same_photos_rest_queued(h):
    case = BY_ID["nt:3662"]
    lid, _ = paste(h, OWNER, case["text"])
    calls_before = list(h.store.calls)
    sent = h.tap(OWNER, f"b70:{lid}:all")
    rows = live(h)
    want = [(e["bedrooms"], vnd(e["price_m"])) for e in case["expect"]]
    assert sorted((field(r, "bedrooms"), field(r, "price_vnd")) for r in rows) == sorted(want), \
        [(r["id"], field(r, "bedrooms"), field(r, "price_vnd")) for r in rows]
    a = db.get_listing(lid)
    assert (field(a, "bedrooms"), field(a, "price_vnd")) == want[0]
    others = [r["id"] for r in rows if r["id"] != lid]
    mark = a["parsed"]["bundle70"]
    assert mark.get("answer") == "all" and sorted(mark.get("siblings") or []) == sorted(others), mark
    for oid in others:
        o = db.get_listing(oid)
        assert answer_of(o) == "all"
        assert [e.get("telegram_file_id") for e in entries_of(oid)] == \
            [e.get("telegram_file_id") for e in entries_of(lid)] and len(entries_of(oid)) == 3
        assert (o.get("photo_hashes") or {}) == (a.get("photo_hashes") or {}) and a.get("photo_hashes")
    assert h.store.calls == calls_before, "photos of the copies were fetched again"
    ud = h.ctx(OWNER).user_data
    assert (ud.get("confirming") or {}).get("listing_id") == lid
    assert sorted(q.get("listing_id") for q in ud.get("confirming_queue") or []) == sorted(others)
    assert has_summary(sent, lid)
    h.tap(OWNER, f"b70:{lid}:all")                      # tapped twice: still N
    assert len(live(h)) == len(want)


def test_bot_many_pick_one_label_with_same_rooms(h):
    case = BY_ID["nt:7682"]                          # Studio 5 · 1PN 7 · 1PN ban công 7,5
    lid, _ = paste(h, OWNER, case["text"])
    h.tap(OWNER, f"b70:{lid}:2")
    row = db.get_listing(lid)
    assert (field(row, "bedrooms"), field(row, "price_vnd"), answer_of(row)) == (1, 7_500_000, "2"), row["parsed"]
    assert len(live(h)) == 1


@pytest.mark.parametrize("pid", ["nt:6591", "nt:604", "nt:4836", "nt:2321"])
def test_bot_catalog_and_single_posts_not_asked(h, pid):
    lid, sent = paste(h, OWNER, BY_ID[pid]["text"])
    assert not any(d.startswith("b70:") for _t, d in all_buttons(sent))
    assert "muốn đăng căn nào" not in texts(sent)
    assert has_summary(sent, lid)


# =============================================================== 3. core apply (spec 4.5, 4.6)
def test_apply_both_is_idempotent_and_refuses_other_broker(h):
    mod = b70()
    lid, _ = paste(h, OWNER, BY_ID["nt:187"]["text"])     # Studio 4,9 / 1PN 10
    assert not mod.apply(OTHER, lid, "both", source="bot").get("ok")
    assert [r["id"] for r in live(h)] == [lid]
    assert mod.apply(OWNER, lid, "both", source="bot").get("ok")
    mod.apply(OWNER, lid, "both", source="bot")
    rows = live(h)
    assert sorted((field(r, "bedrooms"), field(r, "price_vnd")) for r in rows) == [(0, 4_900_000), (1, 10_000_000)]
    db.update_listing(lid, status="deleted")
    assert not mod.apply(OWNER, lid, "0", source="bot").get("ok")


# =============================================================== 4. web: Cần xem (spec 5)
def test_web_canxem_lists_unanswered_bundle_draft_with_three_options(h):
    case = BY_ID["nt:4036"]
    lid, _ = paste(h, OWNER, case["text"])
    item = h.item("draft", lid)
    assert item, h.items()
    assert item.get("group") == "bundle", item
    assert item.get("title") == expected_question(case), item.get("title")
    assert [(o.get("label"), o.get("key")) for o in item.get("options") or []] == expected_buttons(case)


def test_web_bundleboth_matches_bot(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    status, body = h.act("draft", lid, "bundleboth")
    assert status == 200 and body.get("ok"), (status, body)
    rows = live(h)
    assert sorted((field(r, "bedrooms"), field(r, "price_vnd"), answer_of(r)) for r in rows) == \
        [(1, 12_000_000, "both"), (2, 14_000_000, "both")]
    other = next(r for r in rows if r["id"] != lid)
    assert [e.get("telegram_file_id") for e in entries_of(other["id"])] == \
        [e.get("telegram_file_id") for e in entries_of(lid)]
    groups = {str(i["id"]): i.get("group") for i in h.items() if i.get("kind") == "draft"}
    assert set(groups) == {str(lid), str(other["id"])} and "bundle" not in groups.values(), groups
    status, body = h.act("draft", lid, "bundleboth")        # tapped twice: still two drafts
    assert len(live(h)) == 2, (status, body)


def test_web_bundle0_and_other_broker(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:187"]["text"])
    status, body = h.act("draft", lid, "bundle1", uid=OTHER)
    assert status in (403, 404, 409) and not body.get("ok"), (status, body)
    status, body = h.act("draft", lid, "bundle0")
    assert status == 200 and body.get("ok"), (status, body)
    row = db.get_listing(lid)
    assert (field(row, "bedrooms"), field(row, "price_vnd"), answer_of(row)) == (0, 4_900_000, "0")
    assert len(live(h)) == 1
    assert (h.item("draft", lid) or {}).get("group") != "bundle"


def test_web_answered_in_bot_not_asked_in_canxem(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    h.tap(OWNER, f"b70:{lid}:0")
    assert answer_of(db.get_listing(lid)) == "0"
    item = h.item("draft", lid)
    assert item and item.get("group") != "bundle" and not item.get("options"), item


def test_web_parse_api_returns_options_without_old_warning(h):
    from db import listing_rules
    case = BY_ID["nt:4036"]
    status, body = h.web("POST", "/api/listings/parse", {"text": case["text"]})
    assert status == 200, (status, body)
    opts = body.get("unit_options") or []
    assert [(o.get("bedrooms"), o.get("price_vnd")) for o in opts] == [(1, 12_000_000), (2, 14_000_000)], body
    assert body.get("unit_question") == expected_question(case, pn="Anh"), body.get("unit_question")
    notice = body.get("notice_vi") or ""
    old = listing_rules.several_prices_notice(case["text"])
    assert old and old not in notice
    for phrase in OLD_WARNINGS:
        assert phrase not in notice


# =============================================================== 5. bot = web (spec 4, 5, 8)
@pytest.mark.parametrize("choice", ["1", "both"])
def test_bot_and_web_give_the_same_rows(h, choice):
    text = BY_ID["nt:4802"]["text"]
    lid_bot, _ = paste(h, OWNER, text)
    lid_web, _ = paste(h, OTHER, text)
    h.tap(OWNER, f"b70:{lid_bot}:{choice}")
    status, body = h.act("draft", lid_web, f"bundle{choice}", uid=OTHER)
    assert status == 200 and body.get("ok"), (status, body)

    def shape(uid):
        return sorted((field(r, "bedrooms"), field(r, "price_vnd"), len(entries_of(r["id"])), answer_of(r))
                      for r in live(h, uid))
    want = ([(2, 9_500_000, 3, "1")] if choice == "1"
            else [(1, 6_500_000, 3, "both"), (2, 9_500_000, 3, "both")])
    assert shape(OWNER) == want and shape(OTHER) == want, (shape(OWNER), shape(OTHER))


def test_bot_and_web_both_call_bundle70_apply(h, monkeypatch):
    mod = b70()
    real = mod.apply
    calls = []

    def spy(broker_id, listing_id, choice, *, source, **kw):
        calls.append((broker_id, str(listing_id), choice, source))
        return real(broker_id, listing_id, choice, source=source, **kw)
    monkeypatch.setattr(mod, "apply", spy)
    text = BY_ID["nt:4036"]["text"]
    lid_bot, _ = paste(h, OWNER, text)
    lid_web, _ = paste(h, OTHER, text)
    h.tap(OWNER, f"b70:{lid_bot}:0")
    status, body = h.act("draft", lid_web, "bundle1", uid=OTHER)
    assert status == 200, (status, body)
    assert [(c[0], c[1], c[2]) for c in calls] == [(OWNER, str(lid_bot), "0"), (OTHER, str(lid_web), "1")], calls
    assert calls[0][3] == "bot" and calls[1][3] in ("web", "webapp"), calls


# =============================================================== 6. from 3 options: web tick screen + bot = web (spec 4.7, 5)
def test_web_canxem_many_item_is_multi_with_all_options(h):
    case = BY_ID["nt:3952"]
    lid, _ = paste(h, OWNER, case["text"])
    item = h.item("draft", lid)
    assert item and item.get("group") == "bundle", item
    assert item.get("multi") is True, item
    assert item.get("title") == expected_question(case), item.get("title")
    assert [(o.get("label"), o.get("key")) for o in item.get("options") or []] == expected_buttons(case)
    from intake import review_queue                  # the core behind GET /api/canxem (no second HTTP server)
    lid_two, _ = paste(h, OWNER, BY_ID["nt:4036"]["text"])
    two = next((i for i in review_queue.list_items(OWNER) if str(i.get("id")) == str(lid_two)), None)
    assert two and two.get("group") == "bundle" and not two.get("multi"), two


def test_web_bundlepick_two_of_four(h):
    case = BY_ID["nt:3662"]                          # Studio 7,5 · 1PN vách kính 9,5–10 · 1PN lớn 12 · 2PN 14
    lid, _ = paste(h, OWNER, case["text"])
    status, body = h.act("draft", lid, "bundlepick", {"keys": ["0", "2"]})
    assert status == 200 and body.get("ok"), (status, body)
    rows = live(h)
    assert len(rows) == 2, [r["id"] for r in rows]
    a = db.get_listing(lid)
    assert (field(a, "bedrooms"), field(a, "price_vnd"), answer_of(a)) == (0, 7_500_000, "0,2"), a["parsed"]
    b = next(r for r in rows if r["id"] != lid)
    assert (field(b, "bedrooms"), field(b, "price_vnd"), answer_of(b)) == (1, 12_000_000, "0,2"), b["parsed"]
    assert [e.get("telegram_file_id") for e in entries_of(b["id"])] == \
        [e.get("telegram_file_id") for e in entries_of(lid)]
    assert "bundle" not in {i.get("group") for i in h.items() if i.get("kind") == "draft"}
    h.act("draft", lid, "bundlepick", {"keys": ["1", "3"]})      # answered: no more drafts
    assert len(live(h)) == 2


def test_web_bundlepick_refuses_bad_keys_and_other_broker(h):
    lid, _ = paste(h, OWNER, BY_ID["nt:3662"]["text"])
    for body in ({"keys": []}, {"keys": ["9"]}, {"keys": "0"}, {}):
        status, out = h.act("draft", lid, "bundlepick", body)
        assert status in (400, 409) and not out.get("ok"), (body, status, out)
    status, out = h.act("draft", lid, "bundlepick", {"keys": ["0", "2"]}, uid=OTHER)
    assert status in (403, 404, 409) and not out.get("ok"), (status, out)
    assert [r["id"] for r in live(h)] == [lid] and answer_of(db.get_listing(lid)) is None


def test_bot_all_and_web_bundlepick_go_through_apply_same_rows(h, monkeypatch):
    mod = b70()
    real = mod.apply
    calls = []

    def spy(broker_id, listing_id, choice, *, source, **kw):
        calls.append((broker_id, str(listing_id), choice if isinstance(choice, str) else list(choice), source))
        return real(broker_id, listing_id, choice, source=source, **kw)
    monkeypatch.setattr(mod, "apply", spy)
    text = BY_ID["nt:1664"]["text"]                  # 1PN 4,5 · 2PN gần full 5,2 · 2PN full 5,5 · 3PN 7–8
    lid_bot, _ = paste(h, OWNER, text)
    lid_web, _ = paste(h, OTHER, text)
    h.tap(OWNER, f"b70:{lid_bot}:all")
    status, body = h.act("draft", lid_web, "bundlepick", {"keys": ["0", "1", "2", "3"]}, uid=OTHER)
    assert status == 200 and body.get("ok"), (status, body)
    assert [(c[0], c[1], c[2]) for c in calls] == \
        [(OWNER, str(lid_bot), "all"), (OTHER, str(lid_web), ["0", "1", "2", "3"])], calls
    assert calls[0][3] == "bot" and calls[1][3] in ("web", "webapp"), calls

    def shape(uid):
        return sorted((field(r, "bedrooms"), field(r, "price_vnd"), len(entries_of(r["id"]))) for r in live(h, uid))
    want = [(1, 4_500_000, 3), (2, 5_200_000, 3), (2, 5_500_000, 3), (3, 7_000_000, 3)]
    assert shape(OWNER) == want and shape(OTHER) == want, (shape(OWNER), shape(OTHER))
