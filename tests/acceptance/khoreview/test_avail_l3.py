"""AVAIL L3 (Khanh 10/12/2026): «căn còn trống», lượt 3 = hỏi «còn trống?» mỗi lần chia sẻ. Spec
docs/design/availability-spec-2026-12-10.md mục 2 (E7, E8, E9), 4, 6 (A1c), 9 (A2-A13, A16, A19, S1-S6), 10.2 ca 1
(phần L3) + 20-24, 11 (L3) và «Quyết định Khanh 10/12» cuối tệp (mới nhất thắng: AVAIL_UNCERTAIN_DAYS = 15; «Luôn
coi là còn trống» = xác nhận đầy đủ, tính vào luật phạt khai sai; A báo căn B -> không ẩn).
Câu duyệt nguyên văn: docs/design/availability-cau-duyet-2026-12-10.md (commit c0f52be7).

ACCEPTANCE FILE: written by the gate; the coder makes these pass by changing product code only.

API this file ASSUMES (written out in api_l3.md; the coder may not rename it):
  db.availability
    share_mode(broker_id, path=None) -> "ask" | "auto" | "off"        ("off" only when AVAIL_ENABLED is off)
    set_share_mode(broker_id, mode, path=None)                         mode "ask"|"auto"; anything else ValueError
    share_question(broker_id, listing_ids, lang="vi", path=None) -> {"text": A7, "all_button": A8,
        "rented_buttons": [{"listing_id", "text": A9}], "never_button": S4, "busy_text": A12}
    confirm_before_share(broker_id, listing_ids, rented_ids=(), *, source="bot", lang="vi", path=None)
        -> {"ok", "sendable", "rented", "text"}   E7 for the rest (refresh, check_velocity=False), E9 for rented_ids;
        text = A10 when some were rented, A11 when all were, "" otherwise
    share_auto(broker_id, listing_ids, path=None) -> [ids]           E8: confirmed_at=now, log source 'send_auto'
    stop_asking(broker_id, lang="vi", path=None) -> S5 text           S4 button: mode -> "auto"
    inline_followup(broker_id, listing_id, lang="vi", path=None) -> None (auto: E8 done) |
        {"ask_id", "text": A13, "buttons": [{"text": A3, "answer": "available"}, {"text": A2, "answer": "rented"}]}
    client_said_rented(listing_id, source, path=None) -> ask_id | None (source "debrief" | "report"); A1c, no change
    ask_message(ask_id, lang="vi", path=None) -> {"text", "buttons"}
    answer_ask(broker_id, ask_id, answer, lang="vi", path=None) -> {"ok", "text"}   A4 / A5 / A16
  table availability_asks(id, listing_id, broker_id, reason 'inline'|'client_rented', source, created_at,
    answered_at, answer); brokers.share_avail_mode TEXT NOT NULL DEFAULT 'ask'
  db.availability_text.TEXTS gains A1c, A2-A5, A7-A13, A16, A19, S1-S6 (vi + en, approved words)
  webapp.api.create_share(..., availability=None) and webapp.api.listing_link(broker, id, body={"availability": {}})
    ask mode + missing answers -> 422 {"error": "availability_required", "pending_ids"}; all rented -> 422
    {"error": "all_rented", "error_vi": A11}; some rented -> 200 with "avail_text": A10
  HTTP GET/PUT /api/share-mode {"mode"}; GET also carries {"title": S1, "options": [{key, label, hint}]}
  {can} = db.xbroker_confirm.public_title(listing) (spec 9: public short name, no house number)
  {ban} = db.brokers.broker_pronoun(broker), capitalised at the start of a sentence
"""
import json
import pathlib
import sqlite3
import time
from contextlib import closing

import pytest

from khoreview_harness import A, B, C, DAY, world, app  # noqa: F401

import db as _db_pkg

ROOT = pathlib.Path(_db_pkg.__file__).resolve().parents[1]   # the code tree under test (static checks read it)

PHOTOS = ["P1", "P2", "P3"]
PHOTOS_X = ["X1", "X2", "X3"]
BASE = "https://truenest.test"

# ---- câu duyệt nguyên văn (availability-cau-duyet-2026-12-10.md) ---------------------------------------------------
APPROVED = {
    "A1c": ("Có khách vừa nói căn {can} đã có người thuê. Căn còn trống không ạ?",
            "A client just said {can} has already been rented. Is it still available?"),
    "A2": ("Đã thuê", "Rented"),
    "A3": ("Còn trống", "Available"),
    "A4": ("Đã ghi căn {can} còn trống ạ.", "Saved: {can} is available."),
    "A5": ("Đã chuyển căn {can} sang Đã thuê ạ.", "{can} is now marked as rented."),
    "A7": ("Trước khi gửi: {n} căn này còn trống cả chứ ạ?", "Before sending: are all {n} listings still available?"),
    "A8": ("Còn trống cả {n} căn — gửi", "All {n} available — send"),
    "A9": ("{can}: đã thuê", "{can}: rented"),
    "A10": ("Đã bỏ {k} căn đã thuê, đang gửi {m} căn còn lại.", "Removed {k} rented listings, sending the other {m}."),
    "A11": ("Cả {n} căn đã thuê nên không còn căn nào để gửi ạ.",
            "All {n} listings are rented, so there's nothing left to send."),
    "A12": ("Đang xác nhận và gửi…", "Confirming and sending…"),
    "A13": ("{ban} vừa gửi căn {can}. Căn còn trống không ạ?", "You just sent {can}. Is it still available?"),
    "A16": ("Câu hỏi này đã xong rồi ạ.", "This question is already settled."),
    "A19": ("Cần xác nhận còn trống", "Needs availability check"),
    "S1": ("Khi chia sẻ căn cho khách", "When sharing listings with clients"),
    "S2": ("Hỏi còn trống", "Ask if still available"),
    "S3": ("Luôn coi là còn trống", "Always treat as available"),
    "S4": ("Lần sau không hỏi nữa", "Don't ask again"),
    "S5": ("Đã lưu: lần sau em không hỏi nữa. {ban} đổi lại trong Cài đặt nhé.",
           "Saved: I won't ask again. You can change this in Settings."),
    "S6": ("Mỗi lần chia sẻ được tính là {ban} xác nhận căn còn trống.",
           "Each share counts as you confirming the listing is available."),
}


def T(code, lang="vi", **kw):
    vi, en = APPROVED[code]
    out = vi if lang == "vi" else en
    for key, value in kw.items():
        out = out.replace("{" + key + "}", str(value))
    return out


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "1")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    for key in ("AVAIL_MIN_SHARED_PHOTOS", "AVAIL_MAX_PRICE_GAP_PCT", "AVAIL_NEW_POST_DAYS", "AVAIL_UNCERTAIN_DAYS",
                "AVAIL_HIDE_DAYS", "AVAIL_KHO_MARK_RELEASE_DAYS"):
        monkeypatch.delenv(key, raising=False)
    from db import send_rules
    monkeypatch.setattr(send_rules, "public_base_url", lambda: BASE)


def av():
    from db import availability
    return availability


def need(name):
    mod = av()
    if not hasattr(mod, name):
        pytest.fail(f"db.availability.{name} chưa có (AVAIL L3, spec mục 4; api_l3.md)")
    return getattr(mod, name)


# ---- helpers (same shape as test_avail_l1/l2) ------------------------------------------------------------------------

def _add(world, lid, broker, photos, status="submitted", **over):
    world.add(lid, broker, photos, status=status, **over)
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET raw_text=? WHERE id=?",
                     (f"Cho thuê căn hộ đẹp mã {lid} liên hệ môi giới {broker} xem nhà ngay", lid))
        conn.commit()
    return lid


def _age(world, lid, days, created_days=None):
    ts = time.time() - days * DAY
    made = ts if created_days is None else time.time() - created_days * DAY
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=?, last_shared_at=NULL WHERE id=?",
                     (made, ts, ts, lid))
        conn.commit()


def _cols(world):
    have = {r["name"] for r in world.rows("PRAGMA table_info(tg_listings)")}
    return [c for c in ("status", "confirmed_at", "last_shared_at", "soft_signal_at", "updated_at") if c in have]


def _table(world, name):
    return bool(world.rows("SELECT name FROM sqlite_master WHERE name=?", (name,)))


def _state(world, *lids):
    q = ",".join("?" * len(lids))
    rows = world.rows(f"SELECT id, {', '.join(_cols(world))} FROM tg_listings WHERE id IN ({q}) ORDER BY id", lids)
    logs = {}
    for table in ("listing_refresh_log", "tg_events", "tg_listing_status_log"):
        if _table(world, table):
            logs[table] = world.rows(f"SELECT COUNT(*) AS n FROM {table} WHERE listing_id IN ({q})", lids)[0]["n"]
    return rows, logs


def _refresh_log(world, lid):
    if not _table(world, "listing_refresh_log"):
        return []
    return world.rows("SELECT * FROM listing_refresh_log WHERE listing_id=? ORDER BY id", (lid,))


def _group_fresh(world):
    if not _table(world, "kho_group_fresh"):
        return set()
    return {r["listing_id"] for r in world.rows("SELECT listing_id FROM kho_group_fresh")}


def _open_marks(world):
    if not _table(world, "kho_marks"):
        return []
    rows = world.rows("SELECT * FROM kho_marks WHERE lifted_at IS NULL")
    for r in rows:
        r["ids"] = set(json.loads(r["listing_ids"]))
    return rows


def _asks(world):
    if not _table(world, "availability_asks"):
        return []
    return world.rows("SELECT * FROM availability_asks ORDER BY id")


def _pages(world):
    return world.rows("SELECT COUNT(*) AS n FROM share_pages")[0]["n"] if _table(world, "share_pages") else 0


def _can(world, lid):
    from db.xbroker_confirm import public_title
    return public_title(world.listing(lid))


def _fresh_now(world, lid):
    row = world.listing(lid)
    return abs((row.get("confirmed_at") or 0) - time.time()) < 60


def trio(world, days=2):
    """A shares; B and C hold the same home (3 shared photos, prices within 15 %), confirmed `days` ago, all on kho."""
    _add(world, "ka", A, PHOTOS)
    _add(world, "kb", B, PHOTOS, price_vnd=11_500_000)
    _add(world, "kc", C, PHOTOS, price_vnd=12_500_000)
    for lid in ("ka", "kb", "kc"):
        _age(world, lid, days)
    return "ka", "kb", "kc"


def _second(world, days=1, lid="kx"):
    """A's second listing, a different home (other photos), so a two-listing share has n = 2."""
    _add(world, lid, A, PHOTOS_X, street="9 Tran Phu", building_name="Blue House")
    _age(world, lid, days)
    return lid


def _api():
    from webapp import api
    return api


# ---- 0. câu duyệt nguyên văn ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("code", sorted(APPROVED))
def test_00_l3_sentences_are_the_approved_words(code):
    from db import availability_text
    entry = availability_text.TEXTS.get(code)
    assert entry is not None, f"{code} chưa có trong db/availability_text.TEXTS"
    assert (entry["vi"], entry["en"]) == APPROVED[code]


# ---- ca 1 (phần L3): E7, E8, E9, A1c không đổi căn của B, C ------------------------------------------------------------

def _p_e7(world):
    out = need("confirm_before_share")(A, ["ka"], [], source="bot")
    assert out["ok"] and out["sendable"] == ["ka"], out


def _proof_e7(world):
    assert _fresh_now(world, "ka") and "kb" in _group_fresh(world) and "kc" in _group_fresh(world)
    assert [r["claimed_status"] for r in _refresh_log(world, "ka")][-1:] == ["available"]


def _p_e8(world):
    need("set_share_mode")(A, "auto")
    assert need("share_auto")(A, ["ka"]) == ["ka"]


def _proof_e8(world):
    assert _fresh_now(world, "ka") and {"kb", "kc"} <= _group_fresh(world)
    assert [r.get("source") for r in _refresh_log(world, "ka")][-1:] == ["send_auto"]


def _p_e9(world):
    out = need("confirm_before_share")(A, ["ka"], ["ka"], source="bot")
    assert out["ok"] and out["rented"] == ["ka"] and out["sendable"] == [], out


def _proof_e9(world):
    assert world.listing("ka")["status"] == "rented"
    assert any({"ka", "kb", "kc"} <= m["ids"] for m in _open_marks(world)), _open_marks(world)


def _p_a1c_report(world):
    from db import share
    token = share.create_share_page(A, ["ka"], path=world.path)
    share.create_listing_report(token, "ka", A, "rented", path=world.path)


def _p_a1c_debrief(world):
    need("client_said_rented")("ka", "debrief")


def _proof_a1c(world):
    asks = [a for a in _asks(world) if a["listing_id"] == "ka" and a["reason"] == "client_rented"]
    assert len(asks) == 1 and asks[0]["broker_id"] == A and asks[0]["answered_at"] is None, _asks(world)
    assert not _open_marks(world)


def _p_inline_auto(world):
    need("set_share_mode")(A, "auto")
    assert need("inline_followup")(A, "ka") is None


PATHS = {
    "e7_share_available": (_p_e7, _proof_e7),
    "e8_share_auto": (_p_e8, _proof_e8),
    "e8_inline_auto": (_p_inline_auto, _proof_e8),
    "e9_share_rented": (_p_e9, _proof_e9),
    "a1c_report_on_s": (_p_a1c_report, _proof_a1c),
    "a1c_debrief": (_p_a1c_debrief, _proof_a1c),
}


@pytest.mark.parametrize("name", sorted(PATHS))
def test_01_l3_other_brokers_listings_never_change(world, on, name):
    trio(world)
    step, proof = PATHS[name]
    before = _state(world, "kb", "kc")
    step(world)
    assert _state(world, "kb", "kc") == before, name
    proof(world)                                                     # not a vacuous invariant


@pytest.mark.parametrize("step", [_p_a1c_report, _p_a1c_debrief])
def test_01b_a1c_does_not_change_the_owners_listing_either(world, on, step):
    """Spec 6: a client's «đã có người thuê» only asks the owner (A1c); nothing changes, nothing hides."""
    trio(world)
    before = _state(world, "ka")[0]
    kho_before = world.stock_ids()
    step(world)
    assert _state(world, "ka")[0] == before
    assert world.stock_ids() == kho_before and not _open_marks(world)


def test_01c_a1c_message_and_answers(world, on):
    ka, _, _ = trio(world)
    ask_id = need("client_said_rented")(ka, "report")
    assert ask_id
    msg = need("ask_message")(ask_id, "vi")
    assert msg["text"] == T("A1c", can=_can(world, ka))
    assert [b["text"] for b in msg["buttons"]] == [T("A3"), T("A2")]
    assert need("ask_message")(ask_id, "en")["text"] == T("A1c", "en", can=_can(world, ka))
    out = need("answer_ask")(A, ask_id, "available")
    assert out["ok"] and out["text"] == T("A4", can=_can(world, ka)) and _fresh_now(world, ka)
    again = need("answer_ask")(A, ask_id, "rented")
    assert again["text"] == T("A16") and world.listing(ka)["status"] == "submitted"


def test_01d_a1c_hooks_are_wired_in_both_client_doors():
    """Debrief «căn đã có người thuê» (renter/renter_debrief.py) and the /s/ report (db/share.py) call the domain."""
    for rel in ("renter/renter_debrief.py", "db/share.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "client_said_rented(" in src, rel


def test_01e_debrief_already_rented_asks_the_owner(world, on, monkeypatch):
    """The debrief door: record(... verdict='not_viewed', reason='already_rented') reaches client_said_rented."""
    seen = []
    monkeypatch.setattr(av(), "client_said_rented", lambda lid, source, path=None, **kw: seen.append((lid, source)),
                        raising=False)
    src = (ROOT / "renter/renter_debrief.py").read_text(encoding="utf-8")
    assert "already_rented" in src and "client_said_rented(" in src
    # behaviour of the report door (simpler to drive than a full debrief)
    trio(world)
    from db import share
    token = share.create_share_page(A, ["ka"], path=world.path)
    share.create_listing_report(token, "ka", A, "rented", path=world.path)
    assert ("ka", "report") in seen


# ---- 20. mặc định: mọi lần chia sẻ đều hỏi -------------------------------------------------------------------------

def test_20a_default_mode_asks_even_for_a_one_day_old_listing(world, on):
    ka, _, _ = trio(world, days=1)
    kx = _second(world, days=1)
    assert need("share_mode")(A) == "ask"
    q = need("share_question")(A, [ka, kx], "vi")
    assert q["text"] == T("A7", n=2)
    assert q["all_button"] == T("A8", n=2)
    assert [(b["listing_id"], b["text"]) for b in q["rented_buttons"]] == [
        (ka, T("A9", can=_can(world, ka))), (kx, T("A9", can=_can(world, kx)))]
    assert q["never_button"] == T("S4") and q["busy_text"] == T("A12")
    en = need("share_question")(A, [ka, kx], "en")
    assert en["text"] == T("A7", "en", n=2) and en["all_button"] == T("A8", "en", n=2)
    assert en["never_button"] == T("S4", "en") and en["busy_text"] == T("A12", "en")


def test_20b_a8_confirms_every_listing_and_the_catalogue_card(world, on):
    ka, kb, kc = trio(world, days=5)
    kx = _second(world, days=5)
    out = need("confirm_before_share")(A, [ka, kx], [], source="bot")
    assert out["ok"] and out["sendable"] == [ka, kx] and out["rented"] == [] and not out["text"]
    assert _fresh_now(world, ka) and _fresh_now(world, kx)
    assert {kb, kc} <= _group_fresh(world)
    for lid in (ka, kx):                                            # the false-claim penalty still sees it
        assert [r["claimed_status"] for r in _refresh_log(world, lid)] == ["available"]


def test_20c_a9_one_listing_rents_it_marks_the_card_and_sends_the_rest(world, on):
    ka, kb, kc = trio(world, days=5)
    kx = _second(world, days=5)
    out = need("confirm_before_share")(A, [ka, kx], [ka], source="bot")
    assert out["ok"] and out["sendable"] == [kx] and out["rented"] == [ka]
    assert out["text"] == T("A10", k=1, m=1)
    assert world.listing(ka)["status"] == "rented" and _fresh_now(world, kx)
    assert any({ka, kb, kc} <= m["ids"] for m in _open_marks(world))
    assert kb not in world.stock_ids() and world.listing(kb)["status"] == "submitted"
    en = need("confirm_before_share")(A, [kx], [], source="bot", lang="en")
    assert en["sendable"] == [kx]


def test_20d_all_a9_gives_a11_and_no_page(world, on):
    ka, _, _ = trio(world)
    kx = _second(world)
    pages = _pages(world)
    out = need("confirm_before_share")(A, [ka, kx], [ka, kx], source="bot")
    assert out["sendable"] == [] and sorted(out["rented"]) == [ka, kx]
    assert out["text"] == T("A11", n=2)
    assert _pages(world) == pages


def test_20e_web_send_needs_the_answers_in_ask_mode(world, on):
    """Mini app /send (POST /api/share -> webapp.api.create_share): no answers -> 422, no page, nothing written."""
    ka, _, _ = trio(world)
    kx = _second(world)
    pages, before = _pages(world), _state(world, ka, kx)
    body, status = _api().create_share(A, [ka, kx])
    assert status == 422 and body["error"] == "availability_required", body
    assert sorted(body["pending_ids"]) == [ka, kx]
    assert _pages(world) == pages and _state(world, ka, kx) == before


def test_20f_web_send_with_answers(world, on):
    ka, kb, _ = trio(world, days=5)
    kx = _second(world, days=5)
    body, status = _api().create_share(A, [ka, kx], availability={ka: "rented", kx: "available"})
    assert status == 200 and body.get("token"), body
    assert body["listing_count"] == 1 and body["avail_text"] == T("A10", k=1, m=1)
    assert world.listing(ka)["status"] == "rented" and _fresh_now(world, kx)
    page = world.rows("SELECT listing_ids FROM share_pages WHERE token=?", (body["token"],))[0]
    assert json.loads(page["listing_ids"]) == [kx]


def test_20g_web_send_all_rented_gives_a11_and_no_page(world, on):
    ka, _, _ = trio(world)
    pages = _pages(world)
    body, status = _api().create_share(A, [ka], availability={ka: "rented"})
    assert status == 422 and body["error"] == "all_rented" and body["error_vi"] == T("A11", n=1), body
    assert _pages(world) == pages and world.listing(ka)["status"] == "rented"


# ---- 21. S4 / cài đặt S3 --------------------------------------------------------------------------------------------

def test_21a_s4_saves_the_broker_column_and_answers_s5(world, on):
    assert need("stop_asking")(A, "vi") == T("S5", ban="Bạn")
    row = world.rows("SELECT share_avail_mode FROM brokers WHERE user_id=?", (A,))[0]
    assert row["share_avail_mode"] == "auto"
    assert need("share_mode")(A) == "auto" and need("share_mode")(B) == "ask"
    assert need("stop_asking")(B, "en") == T("S5", "en")


def test_21b_s5_follows_the_brokers_pronoun(world, on):
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE brokers SET pronoun='anh' WHERE user_id=?", (C,))
        conn.commit()
    assert need("stop_asking")(C, "vi") == T("S5", ban="Anh")


def test_21c_always_available_share_confirms_with_send_auto(world, on):
    ka, kb, kc = trio(world, days=6)
    need("set_share_mode")(A, "auto")
    before = _state(world, kb, kc)
    body, status = _api().create_share(A, [ka])                     # no question, no answers
    assert status == 200 and body.get("token"), body
    assert _fresh_now(world, ka)
    assert [r.get("source") for r in _refresh_log(world, ka)] == ["send_auto"]
    assert [r["claimed_status"] for r in _refresh_log(world, ka)] == ["available"]
    assert {kb, kc} <= _group_fresh(world)
    assert _state(world, kb, kc) == before                          # ca 1


def test_21d_bad_mode_is_refused(world, on):
    with pytest.raises(ValueError):
        need("set_share_mode")(A, "sometimes")
    assert need("share_mode")(A) == "ask"


# ---- 22. mọi đường chia sẻ ------------------------------------------------------------------------------------------

SHELLS = {
    # path: files of which at least one must call share_mode( before the page is made
    "send_bot": ("broker_clients/feat_sendclient.py",),
    "send_web": ("webapp/api.py",),
    "link_web": ("webapp/api.py", "db/copylink.py"),
    "secretary": ("broker_clients/feat_secretary.py", "db/secretary.py"),
    "inline": ("broker_clients/feat_inline.py", "db/prepared_share.py"),
}


@pytest.mark.parametrize("name", sorted(SHELLS))
def test_22a_every_share_shell_reads_share_mode(name):
    found = [rel for rel in SHELLS[name] if "share_mode(" in (ROOT / rel).read_text(encoding="utf-8")]
    assert found, f"{name}: không lớp vỏ nào gọi availability.share_mode ({SHELLS[name]})"


def test_22b_create_share_page_does_not_ask():
    """Spec 4: the question is never inside db.share.create_share_page (inline and Guest cannot wait)."""
    src = (ROOT / "db/share.py").read_text(encoding="utf-8")
    start = src.index("def create_share_page(")
    body = src[start:src.index("\ndef ", start + 10)]
    assert "share_mode" not in body and "availability" not in body


def test_22c_copy_link_asks_in_ask_mode(world, on):
    ka, kb, _ = trio(world, days=5)
    body, status = _api().listing_link(A, ka, {})
    assert status == 422 and body["error"] == "availability_required", body
    body, status = _api().listing_link(A, ka, {"availability": {ka: "available"}})
    assert status == 200 and body.get("url"), body
    assert _fresh_now(world, ka) and kb in _group_fresh(world)


def test_22d_copy_link_in_auto_mode_is_e8(world, on):
    ka, kb, _ = trio(world, days=5)
    need("set_share_mode")(A, "auto")
    body, status = _api().listing_link(A, ka, {})
    assert status == 200 and body.get("url"), body
    assert [r.get("source") for r in _refresh_log(world, ka)] == ["send_auto"] and kb in _group_fresh(world)


def test_22e_inline_sends_at_once_old_listings_last_with_a19(world, on):
    from broker_clients import feat_inline
    _add(world, "kold", A, PHOTOS)
    _age(world, "kold", 16, created_days=0)                          # newest post, own age 16 > 15 days
    _second(world, days=1)
    _age(world, "kx", 1, created_days=3)
    ids = [r["id"] for r in feat_inline.search_own_listings(A, "")]
    assert ids == ["kx", "kold"], ids
    cards = {c["id"]: c for c in feat_inline.build_cards(A, feat_inline.search_own_listings(A, ""))}
    descs = [c["desc"] for c in cards.values()]
    old = [d for d in descs if "⏳" in d]
    assert len(old) == 1 and T("A19") in old[0], descs


def test_22f_inline_followup_asks_a13(world, on):
    ka, _, _ = trio(world, days=5)
    out = need("inline_followup")(A, ka, "vi")
    assert out["text"] == T("A13", ban="Bạn", can=_can(world, ka))
    assert [(b["text"], b["answer"]) for b in out["buttons"]] == [(T("A3"), "available"), (T("A2"), "rented")]
    assert need("inline_followup")(A, ka, "en")["text"] == T("A13", "en", can=_can(world, ka))
    assert world.listing(ka)["status"] == "submitted" and not _fresh_now(world, ka)   # sending is not confirming
    res = need("answer_ask")(A, out["ask_id"], "rented")
    assert res["text"] == T("A5", can=_can(world, ka)) and world.listing(ka)["status"] == "rented"
    assert need("answer_ask")(A, out["ask_id"], "available")["text"] == T("A16")


def test_22g_inline_followup_in_auto_mode_is_e8_without_a13(world, on):
    ka, kb, _ = trio(world, days=5)
    need("set_share_mode")(A, "auto")
    assert need("inline_followup")(A, ka, "vi") is None
    assert not _asks(world)
    assert [r.get("source") for r in _refresh_log(world, ka)] == ["send_auto"] and kb in _group_fresh(world)


def test_22h_inline_chosen_result_calls_the_followup():
    src = (ROOT / "broker_clients/feat_inline.py").read_text(encoding="utf-8")
    start = src.index("async def chosen_inline_result_handler")
    assert "inline_followup(" in src[start:start + 3000]


def test_22i_guest_leaves_out_listings_older_than_15_days(world, on):
    from db import guest_reply
    _add(world, "kg1", A, PHOTOS)
    _second(world, lid="kg2")
    _age(world, "kg1", 2)
    client = guest_reply.criteria_client(A, "căn hộ 2pn Hải Châu dưới 15 triệu")
    assert client, "fixture: the guest criteria must read"
    assert {r["id"] for r in guest_reply.own_matches(A, client)} >= {"kg1", "kg2"}   # fixture proof
    _age(world, "kg2", 16)
    before = _state(world, "kg1", "kg2")
    assert [r["id"] for r in guest_reply.own_matches(A, client)] == ["kg1"]
    assert _state(world, "kg1", "kg2") == before                    # Guest is not a confirmation


def test_22j_off_shares_as_before(world, monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    from db import send_rules
    monkeypatch.setattr(send_rules, "public_base_url", lambda: BASE)
    trio(world)
    assert need("share_mode")(A) == "off"
    body, status = _api().create_share(A, ["ka"])
    assert status == 200 and body.get("token"), body
    assert _refresh_log(world, "ka") == []


# ---- 23. không im lặng -----------------------------------------------------------------------------------------------

def test_23a_after_a8_there_is_always_a12_or_a_result(world, on):
    ka, _, _ = trio(world)
    q = need("share_question")(A, [ka], "vi")
    assert q["busy_text"] == T("A12")
    for rented in ([], [ka]):
        out = need("confirm_before_share")(A, [ka], rented, source="bot")
        assert out["sendable"] or out["text"], out                   # something to send, or A11 to say


def test_23b_bot_shell_shows_a12_on_a8():
    """The bot /send shell answers the A8 tap with A12 at once (availability_text code A12 or share_question busy_text)."""
    src = (ROOT / "broker_clients/feat_sendclient.py").read_text(encoding="utf-8")
    assert '"A12"' in src or "busy_text" in src


# ---- 24. cài đặt lưu ở máy chủ ---------------------------------------------------------------------------------------

def test_24a_setting_lives_on_the_server(app, on):
    status, data, _ = app.call("GET", "/api/share-mode", uid=A)
    assert status == 200 and data["mode"] == "ask", data
    assert data["title"] == T("S1")
    opts = {o["key"]: o for o in data["options"]}
    assert opts["ask"]["label"] == T("S2") and opts["auto"]["label"] == T("S3")
    assert opts["auto"]["hint"] == T("S6", ban="bạn")
    status, data, _ = app.call("PUT", "/api/share-mode", uid=A, body={"mode": "auto"})
    assert status == 200 and data["mode"] == "auto", data
    status, data, _ = app.call("GET", "/api/share-mode", uid=A)       # another device: same answer
    assert data["mode"] == "auto"
    assert app.world.rows("SELECT share_avail_mode FROM brokers WHERE user_id=?", (A,))[0]["share_avail_mode"] == "auto"
    status, data, _ = app.call("PUT", "/api/share-mode", uid=A, body={"mode": "maybe"})
    assert status == 400
    assert app.call("GET", "/api/share-mode", uid=A)[1]["mode"] == "auto"
    assert app.call("GET", "/api/share-mode", uid=B)[1]["mode"] == "ask"


def test_24b_no_cloudstorage_key_for_the_setting():
    hits = []
    for path in (ROOT / "webapp" / "static").rglob("*.js"):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            low = line.lower()
            if ("cloudstorage" in low or "localstorage" in low) and ("share_avail" in low or "sharemode" in low
                                                                     or "share-mode" in low):
                hits.append(f"{path.name}: {line.strip()[:80]}")
    assert hits == []
