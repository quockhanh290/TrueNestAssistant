"""RENTERUI5 acceptance - server side (Opus round 0, 09/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_renterui5.md. Owner decisions 08/11: D1 delete the renter profile (renter side gone, broker side kept,
open request closed by S12 first), D2 kept homes = S12 of main, D3 a closed request's contacts log stays readable while
the profile exists (renter_hub.doors + bot /my, bot = web), D4 (UI file). Coordinator C2/C8/C10 (spec section 1).
Meaning, not sentences (G10): API fields, DB outcomes, paths, counts computed from the same helpers (R15).
"""
import json

import pytest

from rui5_harness import (CONTACT, DELETED_NAME, L, LANGS, NEW_HUB_KEYS, NEW_SCHEDULE_KEYS, RENTER_TABLES_GONE,
                          RENTER_TG, T, Tapper, age_request, answer, booked, bot_paths, card_id, contact_logs,
                          contacts_ok, contacts_paths, delete_profile, end_closed, end_expired, get_kept, get_me,
                          get_profile, history, kept_ok, answer_keep, lang_ok, me_ok, no_false_words, prod,
                          profile_ok, put_web_photo, q, run_all, keep_asks, BROKER_TOKEN, schedule_texts, stage, web_card, seen_ids, HOUR, after)
from rui5_harness import app, rw  # noqa: F401  (fixtures)
from s9_harness import page_ok, post, homes as s9_homes

pytestmark = pytest.mark.xfail(strict=True, reason="RENTERUI5")


def _rr(rw, rid):
    rows = q(rw, "SELECT * FROM renter_requests WHERE id=?", rid)
    assert len(rows) == 1, rid
    return rows[0]


def _doors(rw, rid):
    rw.bind()
    hub = prod("renter_hub")
    return hub.doors(prod("db.renter").get_request(rid), rw.clock.t)


# ---------------------------------------------------------------- D3 contacts log after the request ended

@pytest.mark.parametrize("end", ["closed", "expired"])
def test_d3_contacts_door_stays_open_after_the_request_ended(app, rw, end):
    s = booked(app, rw)
    assert _doors(rw, s.rid)["contacts"] is True, "control: open request with hours sent"
    if end == "closed":
        end_closed(rw, s.rid)
    else:
        end_expired(rw, s.rid)
    assert _doors(rw, s.rid)["contacts"] is True, "D3: the log of an ended request stays readable"
    body = me_ok(app)
    assert body["request"] and body["request"]["id"] == s.rid and body["request"]["ended"] is True
    assert body["privacy"]["contacts"]["open"] is True
    assert body["privacy"]["contacts"]["path"] == "/contacts/" + s.rid
    log = contacts_ok(app, s.rid)
    assert log["ended"] is True and log["items"], "read only, the rows are still there"
    assert ("/contacts/" + s.rid) in bot_paths(rw), "D3: the bot /my follows the same door"


def test_d3_no_hours_sent_means_no_log_even_after_close(app, rw):
    rid, _, _ = rw.scene()
    end_closed(rw, rid)
    assert _doors(rw, rid)["contacts"] is False
    assert contact_logs(rw) == [], "nobody ever got the number: no log to show"


def test_d3_contact_logs_have_no_30_day_limit_and_list_newest_first(app, rw):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    age_request(rw, s.rid, 40)                      # older than the hub's 30-day window (renter_kept.MY_DAYS)
    rw.clock.t += 60
    newer = rw.request()                            # open, no hours sent: no log
    assert me_ok(app)["request"]["id"] == newer, "control: the hub shows the new request"
    logs = contact_logs(rw)
    assert [x["path"] for x in logs] == ["/contacts/" + s.rid], logs
    first = logs[0]
    assert first["request_id"] == s.rid and first["ended"] is True
    assert first["count"] == sum(1 for i in contacts_ok(app, s.rid)["items"] if i.get("released_at")), first
    assert isinstance(first["summary"], str)


def test_d3_bot_my_and_profile_open_the_same_logs(app, rw):
    a = booked(app, rw)                              # A: hours sent, Linh confirmed
    end_closed(rw, a.rid)
    age_request(rw, a.rid, 40)
    rw.clock.t += 60
    b = stage(app, rw)                               # B: open, hours sent
    want = sorted(["/contacts/" + a.rid, "/contacts/" + b.rid])
    assert sorted(x["path"] for x in contact_logs(rw)) == want
    assert contacts_paths(bot_paths(rw)) == want, "bot = web: /my opens exactly these logs"
    assert sorted(x["path"] for x in profile_ok(app)["profile"]["logs"]) == want


def test_d3_bot_my_reads_the_shared_log_function(app, rw, monkeypatch):
    a = booked(app, rw)
    end_closed(rw, a.rid)
    hub = prod("renter_hub")
    assert hasattr(hub, "contact_logs"), "D3: one shared function"
    assert "/contacts/" + a.rid in bot_paths(rw), "control"
    monkeypatch.setattr(hub, "contact_logs", lambda *a_, **k: [])
    assert "/contacts/" + a.rid not in bot_paths(rw), "the bot's ended-request buttons come from contact_logs"


# ---------------------------------------------------------------- C2 / C8 contacts rows

def test_c2_contact_rows_carry_a_photo_per_home_and_the_liked_count(app, rw):
    s = booked(app, rw)                              # Linh's two homes a, d in the viewing
    url = put_web_photo(rw, s.ids["a"])
    answer(app, s, ["liked", "disliked"])
    item = [i for i in contacts_ok(app, s.rid)["items"] if i["state"] in ("viewed", "active", "past")][0]
    assert all("thumb" in h for h in item["homes"]), item["homes"]
    thumbs = sorted((h["thumb"] for h in item["homes"]), key=lambda v: (v is not None, str(v)))
    assert thumbs == [None, url], ("C8: the stored photo of a, nothing for d", thumbs)
    assert item.get("liked") == 1, "one home liked, one not"


def test_c2_liked_counts_may_close_and_ignores_not_liked(app, rw):
    s = booked(app, rw)
    answer(app, s, ["may_close", "liked"])
    item = contacts_ok(app, s.rid)["items"][0]
    assert item.get("liked") == 2


def test_c8_contacts_and_kept_never_send_a_temporary_telegram_photo_link(app, rw):
    s = booked(app, rw)                              # sample homes only have Telegram file ids
    log = contacts_ok(app, s.rid)
    assert all("thumb" in h for i in log["items"] for h in i["homes"]), "C2 field present"
    end_closed(rw, s.rid)
    kept = kept_ok(app, s.rid)
    assert kept["homes"] and all("thumb" in h for h in kept["homes"])
    for body in (contacts_ok(app, s.rid), kept_ok(app, s.rid)):
        assert "/tgphoto/" not in json.dumps(body), "C8: stored web photos only"


# ---------------------------------------------------------------- D2 kept homes (S12 of main)

def test_d2_kept_rows_have_photo_price_area_and_the_until_date(app, rw):
    s = booked(app, rw, uids=(L, T))              # shortlist: Linh a, d + Tuan c (viewdone.booked defaults to Linh only)
    url = put_web_photo(rw, s.ids["c"])
    end_closed(rw, s.rid)
    body = kept_ok(app, s.rid)
    rr = _rr(rw, s.rid)
    money = prod("renter_text").money
    prices = []
    for lid in (s.ids["a"], s.ids["d"], s.ids["c"]):
        parsed = json.loads(q(rw, "SELECT parsed FROM tg_listings WHERE id=?", lid)[0]["parsed"])
        prices.append(money(parsed["price_vnd"] / 1_000_000, body["lang"], short=True))
    assert sorted(str(h.get("price_text")) for h in body["homes"]) == sorted(prices)
    assert all(h.get("area_label") and h.get("area_label") != "—" for h in body["homes"]), "sample homes have a district"
    assert [h.get("thumb") for h in body["homes"]].count(url) == 1
    assert body.get("until") == pytest.approx(rr["ended_at"] + prod("renter_kept").MY_DAYS * 86400)


def test_d2_hub_privacy_hides_kept_while_open_and_shows_it_with_the_question_after(app, rw):
    s = booked(app, rw)
    kept = me_ok(app)["privacy"]["kept"]
    assert kept.get("shown") is False and kept.get("ask") is False and kept.get("homes") == [], "C5: hidden while open"
    end_closed(rw, s.rid)
    kept = me_ok(app)["privacy"]["kept"]
    assert kept["shown"] is True and kept["ask"] is True
    assert [h["title"] for h in kept["homes"]] == [h["title"] for h in kept_ok(app, s.rid)["homes"]]
    assert kept["until"] == kept_ok(app, s.rid)["until"]
    sent = len(q(rw, "SELECT id FROM send_queue"))
    told = len(q(rw, "SELECT id FROM renter_message_queue"))
    assert answer_keep(app, s.rid, "keep")[0] == 200
    kept = me_ok(app)["privacy"]["kept"]
    assert kept["shown"] is True and kept["ask"] is False
    assert len(q(rw, "SELECT id FROM send_queue")) == sent, "D2: keeping tells no broker"
    assert len(q(rw, "SELECT id FROM renter_message_queue")) == told
    assert answer_keep(app, s.rid, "drop")[0] == 200
    kept = me_ok(app)["privacy"]["kept"]
    assert kept["shown"] is False and kept["homes"] == []


# ---------------------------------------------------------------- profile

def test_profile_shows_the_need_counts_and_paths_of_the_newest_request(app, rw):
    s = booked(app, rw)
    answer(app, s, ["liked", None])
    body = profile_ok(app)
    p = body["profile"]
    assert p, "a renter with a request has a profile"
    assert p["name"] == me_ok(app)["renter_name"], "Q3 rule: the signed first_name, same as the hub"
    view = prod("renter_rules").edit_view(prod("db.renter").get_request(s.rid))
    need = p["need"]
    assert need["request_id"] == s.rid and need["open"] is True
    assert need["areas"] == view["areas"] and need["bedrooms"] == view["accepted_bedrooms"]
    assert need["move_in"] == view["move_in"] and need["pets"] is (view["pets"] == "allowed")
    assert isinstance(need["budget_text"], str) and need["summary"] == me_ok(app)["request"]["summary"]
    assert p["language"] == _rr(rw, s.rid)["language"]
    assert p["requests"] == {"path": "/request/" + s.rid, "open": 1, "closed": 0}
    viewed = history(app, s.rid)[1]["homes"]
    assert p["viewings"] == {"path": "/history/" + s.rid, "viewings": len(viewed),
                             "answers": sum(1 for h in viewed if h["verdict"])}
    assert p["viewings"]["answers"] == 1
    assert [x["path"] for x in p["logs"]] == [x["path"] for x in contact_logs(rw)] == ["/contacts/" + s.rid]
    assert p["retention"] == "until_deleted", "C6: kept until the renter deletes it, no month count"


def test_profile_is_null_without_any_request_and_needs_a_session(app, rw):
    status, body = get_profile(app)
    assert status == 200 and body["profile"] is None
    assert body["texts"] and body["lang"]
    assert get_profile(app, uid=None)[0] == 401
    assert me_ok(app).get("profile_path", "missing") is None


def test_profile_outlives_the_hub_window_of_30_days(app, rw):
    s = booked(app, rw)
    end_closed(rw, s.rid)
    age_request(rw, s.rid, 40)
    hub = me_ok(app)
    assert hub["request"] is None and hub["privacy"] is None, "control: the hub forgot it after 30 days"
    assert hub.get("profile_path") == "/me/profile"
    p = profile_ok(app)["profile"]
    assert p["need"]["request_id"] == s.rid and p["need"]["open"] is False
    assert p["requests"]["open"] == 0 and p["requests"]["closed"] == 1
    assert [x["path"] for x in p["logs"]] == ["/contacts/" + s.rid], "D3: still readable"
    assert contacts_ok(app, s.rid)["items"]


def test_new_texts_exist_in_five_languages(app, rw):
    rt = prod("renter_text")
    hub_sets, sched_sets = {}, {}
    for i, lang in enumerate(LANGS):
        tg = 91500100 + i
        rw.request(tg=tg, lang=lang)
        texts = profile_ok(app, uid=tg)["texts"]
        missing = [k for k in NEW_HUB_KEYS if not str(texts.get(k) or "").strip()]
        assert not missing, (lang, missing)
        assert lang_ok(" ".join(texts[k] for k in NEW_HUB_KEYS), lang), lang
        hub_sets[lang] = set(texts) & set(NEW_HUB_KEYS)
        st = schedule_texts(app, lang)
        missing = [k for k in NEW_SCHEDULE_KEYS if not str(st.get(k) or "").strip()]
        assert not missing, (lang, missing)
        sched_sets[lang] = set(st) & set(NEW_SCHEDULE_KEYS)
        assert rt.get("my_ended_log", lang, summary="X").strip()
    assert len({frozenset(v) for v in hub_sets.values()}) == 1
    assert rt.DELETED_RENTER_NAME == DELETED_NAME


def test_new_texts_say_only_what_is_true(app, rw):
    rt = prod("renter_text")
    for tg, lang in ((91500201, "en"), (91500202, "vi")):
        rw.request(tg=tg, lang=lang)
    for tg, lang in ((91500201, "en"), (91500202, "vi")):
        texts = profile_ok(app, uid=tg)["texts"]
        joined = " ".join(texts[k] for k in NEW_HUB_KEYS)
        assert not no_false_words(joined), (lang, no_false_words(joined))
        never = texts["privacy_never_sub"].lower()
        for word in ("note", "budget", "ghi chú", "ngân sách"):
            assert word not in never, ("C9: S9 notes reach the broker; do not promise they do not", lang, word)
        note = texts["profile_delete_note"].lower()
        for word in ("stay with them", "vẫn giữ", "keep your number", "giữ số"):
            assert word not in note, ("D1: closing takes numbers back (S5)", lang, word)
    assert "xoá" in rt.get("profile_delete_confirm", "vi").lower() or "xóa" in rt.get("profile_delete_confirm", "vi").lower()
    assert "số" in rt.get("contacts_held", "vi").lower()


# ---------------------------------------------------------------- D1 delete the profile

def test_d1_delete_closes_the_open_request_by_s12_then_forgets_the_renter(app, rw):
    s = booked(app, rw)                              # Linh confirmed day 1 09:00; now day 0 08:00
    status, body = delete_profile(app)
    assert status == 200, (status, body)
    assert body["deleted"] is True and body["closed"] == [s.rid]
    cancels = q(rw, "SELECT * FROM send_queue WHERE kind='renter_viewing_cancelled' AND broker_id=?", L)
    assert len(cancels) == 1, "S12: the broker with a future viewing is told it is cancelled"
    assert q(rw, "SELECT status FROM viewings WHERE id=?", s.viewing_id)[0]["status"] == "cancelled"
    hub = me_ok(app)
    assert hub["request"] is None and hub["requests"] == [] and hub.get("profile_path", "missing") is None
    assert profile_ok(app)["profile"] is None
    for path in ("request", "offers", "contacts", "kept", "history", "schedule", "debrief"):
        assert app.call("GET", f"/api/renter/{path}/{s.rid}", uid=RENTER_TG)[0] == 404, path
    assert q(rw, "SELECT id FROM renter_requests WHERE renter_telegram_id=?", RENTER_TG) == []
    for table in RENTER_TABLES_GONE:
        assert q(rw, f"SELECT * FROM {table} WHERE request_id=?", s.rid) == [], table
    for table in ("renter_drafts", "renter_contact_share"):
        assert q(rw, f"SELECT * FROM {table} WHERE renter_telegram_id=?", RENTER_TG) == [], table


def test_d1_no_personal_content_is_left_on_the_renter_side(app, rw):
    s = booked(app, rw)
    after(s, HOUR + 60)
    keys = [h["key"] for h in s9_homes(page_ok(app, s.rid))]
    secret_note = "rui5 ghi chu rieng 4471"
    assert post(app, s.rid, keys[0], "liked", note=secret_note)[0] == 200
    original = _rr(rw, s.rid)["original_text"]
    assert delete_profile(app)[0] == 200
    tables = [r["name"] for r in q(rw, "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'renter_%'")]
    dump = json.dumps({t: q(rw, f"SELECT * FROM {t}") for t in tables}, ensure_ascii=False, default=str)
    assert CONTACT not in dump, "the renter's number"
    assert secret_note not in dump, "the renter's S9 note"
    if original and len(original) > 12:
        assert original not in dump, "the request text"
    assert str(RENTER_TG) not in json.dumps([q(rw, f"SELECT * FROM {t}") for t in
                                             ("renter_requests", "renter_drafts", "renter_contact_share")], default=str)


def test_d1_broker_keeps_the_viewing_record_and_the_fee_link(app, rw):
    s = booked(app, rw)
    after(s, 2 * HOUR)
    answer(app, s, ["liked", "liked"])
    cid = card_id(rw, s)
    before = web_card(app, rw, s)
    viewings_before = sorted(v["id"] for v in before["viewings"])
    seen_before = sorted(seen_ids(before))
    assert seen_before, "control: the card lists the homes she saw"
    source = prod("db.deal_source")
    assert source.truenest_link(L, cid) is not None, "control: a deal on this card would pay the fee"
    prod("db").create_deal(L, client_id=cid, client_name="Nguyễn", commission_vnd=5_000_000)
    deal_before = q(rw, "SELECT * FROM deals WHERE client_id=?", cid)
    assert delete_profile(app)[0] == 200
    card = q(rw, "SELECT * FROM clients WHERE id=?", cid)
    assert len(card) == 1, "D1: the broker's client card stays"
    assert card[0]["name"] == DELETED_NAME
    assert CONTACT not in json.dumps(card[0], ensure_ascii=False, default=str)
    status, after_card = app.call("GET", "/api/client/" + cid, uid=L, token=BROKER_TOKEN)
    assert status == 200, (status, after_card)
    assert sorted(v["id"] for v in after_card["viewings"]) == viewings_before, "the viewing record stays"
    assert sorted(seen_ids(after_card)) == seen_before, "the viewed homes stay on the card"
    assert source.truenest_link(L, cid) is not None, "D1: the fee link survives (a later deal still pays)"
    deal_after = q(rw, "SELECT * FROM deals WHERE client_id=?", cid)
    assert len(deal_after) == len(deal_before) == 1
    for col in ("commission_vnd", "status", "broker_id", "listing_id"):
        if col in deal_before[0]:
            assert deal_after[0][col] == deal_before[0][col], col


def test_d1_a_deleted_renter_never_gets_the_keep_question(app, rw):
    s = booked(app, rw)
    assert delete_profile(app)[0] == 200
    rbot, _ = run_all(rw)
    assert keep_asks(rw, rbot) == [], "S12 keep question to a deleted renter"
    assert q(rw, "SELECT * FROM renter_message_queue WHERE renter_telegram_id=?", RENTER_TG) == []


def test_d1_delete_twice_is_404_needs_a_session_and_touches_only_her(app, rw):
    s = booked(app, rw)
    other = rw.request(tg=91500300)
    assert delete_profile(app, uid=None)[0] == 401
    assert delete_profile(app, uid=91500999)[0] == 404, "no request row: nothing to delete"
    assert delete_profile(app)[0] == 200
    assert delete_profile(app)[0] == 404
    assert len(q(rw, "SELECT id FROM renter_requests WHERE id=? AND renter_telegram_id=?", other, 91500300)) == 1
    assert profile_ok(app, uid=91500300)["profile"]["need"]["request_id"] == other


def test_d1_bot_my_after_delete_shows_no_request(app, rw):
    s = booked(app, rw)
    assert any(s.rid in p for p in bot_paths(rw)), "control"
    assert delete_profile(app)[0] == 200
    out = Tapper(rw).my()
    assert out, "control: /my answered"
    assert not any(s.rid in p for p in bot_paths(rw)), "no button opens the deleted request"
    texts = " ".join(str(e.get("text") or "") for e in out if isinstance(e, dict))
    assert prod("renter_text").get("none_open", "vi") in texts
