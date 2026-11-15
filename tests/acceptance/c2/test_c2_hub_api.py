"""2C hub data (owner popup 06/11): GET /api/renter/me feeds "Today" (at most 3, priority order) and the five rows;
Kho only when the stock has a matching home; Privacy & profile leads to contacts, kept homes and viewing history;
the bot /my and the hub read one shared door function (bot = web). Spec: .coord/clientbot/2c/spec.md sections 1, 4, 6, 7."""
import pytest

from c2_harness import *  # noqa: F401,F403
from c2_harness import (L, LANGS, OTHER_TG, RENTER_TG, ROW_ORDER, SLOTS, T, TODAY_ORDER, app, at_ask, booked,  # noqa: F401
                        bot_paths, confirm, contacts_ok, get_me, history, homes, jsdump, kinds, lang_ok, me_ok,
                        end_closed, page_of, pick_homes, post, post_times, prod, row, rw, stage, today)
from s9_harness import page_ok as debrief_ok  # noqa: E402
from cb3_harness import N1, leaks  # noqa: E402
from contactlog_harness import cancel_visit  # noqa: E402
from kho_harness import broker_secrets  # noqa: E402
from kho_harness import good, stock_ok  # noqa: E402


# ---- who sees what ---------------------------------------------------------------------------------------------

def test_no_request_gives_an_empty_hub(app, rw):
    body = me_ok(app)
    assert body["request"] is None
    assert body["today"] == [] and body["rows"] == [] and body["privacy"] is None


def test_a_stranger_never_sees_another_renters_request(app, rw):
    rid, _, _ = rw.scene()
    assert me_ok(app)["request"]["id"] == rid, "control: the owner sees her request"
    body = me_ok(app, uid=OTHER_TG)
    assert body["request"] is None and body["rows"] == []
    assert rid not in jsdump(body)


def test_the_hub_needs_a_session(app, rw):
    rw.scene()
    assert get_me(app)[0] == 200, "control: the route exists and a signed session gets in"
    status, _ = get_me(app, uid=None)
    assert status == 401


def test_rows_come_in_the_fixed_order_with_their_pages(app, rw):
    rid, _, _ = rw.scene()
    body = me_ok(app)
    got = kinds(body["rows"])
    assert got == [k for k in ROW_ORDER if k in got], got
    for kind in ("offers", "schedule", "request", "privacy"):
        assert kind in got, got
    assert row(body, "offers")["path"] == "/offers/" + rid
    assert row(body, "schedule")["path"] == "/schedule/" + rid
    assert row(body, "request")["path"] == "/request/" + rid
    assert row(body, "privacy")["path"] == "/me/privacy"


# ---- counts ----------------------------------------------------------------------------------------------------

def test_offers_row_counts_homes_and_new_ones_until_the_renter_looks(app, rw):
    rid, mr, _ = rw.scene()
    body = me_ok(app)
    assert row(body, "offers")["count"] == 5, "sample D: five live homes"
    assert row(body, "offers")["new"] == 5, "none opened yet"
    item = today(body, "new_offers")
    assert item and item["path"] == "/offers/" + rid
    assert row(me_ok(app), "offers")["new"] == 5, "opening the hub is not opening Offers"
    page_of(app, rid)                                      # the renter opens Offers
    body = me_ok(app)
    assert row(body, "offers")["new"] == 0
    assert today(body, "new_offers") is None
    rw.offer(N1, mr, [rw.home(N1, 11_800_000)])            # a fifth broker sends one home later
    body = me_ok(app)
    assert row(body, "offers")["new"] == 1 and row(body, "offers")["count"] == 6
    assert today(body, "new_offers")["path"] == "/offers/" + rid


def test_a_skipped_home_is_not_new(app, rw):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][-1]["key"]
    assert app.call("POST", "/api/renter/offers/" + rid + "/skip", uid=RENTER_TG, body={"key": key})[0] == 200
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(rw.path)) as conn:        # forget the look (spec table renter_page_seen)
        conn.execute("DELETE FROM renter_page_seen WHERE request_id=?", (rid,))
        conn.commit()
    offers_row = row(me_ok(app), "offers")
    assert offers_row["new"] == 4 and offers_row["count"] == 4, offers_row


def test_today_keeps_exactly_three_in_priority_order(app, rw):
    s = booked(app, rw)                                    # Linh tomorrow 09:00 (page_of inside: Offers seen)
    assert confirm(app, s.rid, T, SLOTS[2])[0] == 200      # Tuan tomorrow 14:00
    rw.offer(N1, s.mr, [rw.home(N1, 11_800_000)])          # one new home after the last look
    s.rw = rw
    at_ask(s)                                              # Linh's viewing is over, Tuan's is ahead
    assert kinds(me_ok(app)["today"]) == ["viewing", "debrief", "new_offers"]


def test_keep_question_shows_in_today_after_the_end(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L)                                # ticked homes make the keep list
    end_closed(rw, rid)
    rw.tick()
    assert rw.rr(rid)["ended_at"] and rw.rr(rid)["keep_choice"] is None, "control: asked, not answered"
    item = today(me_ok(app), "keep")
    assert item and item["path"] == "/kept/" + rid


def test_kho_row_is_hidden_when_the_stock_has_no_matching_home(app, rw):
    rid = rw.request()                                     # Hai Chau, 2 bedrooms, up to 15M; no listing yet
    body = me_ok(app)
    assert body["request"]["id"] == rid, "control: the hub found the request"
    assert "kho" not in kinds(body["rows"]), kinds(body["rows"])
    assert today(body, "kho") is None
    assert prod("renter.renter_stock").has_stock(rw.rr(rid)) is False, "control: same answer as the two-hour message"


def test_kho_row_shows_the_matching_count(app, rw):
    rid = rw.request()
    good(rw, L, 11_000_000)
    assert prod("renter.renter_stock").has_stock(rw.rr(rid)) is True, "control: the stock matches"
    body = me_ok(app)
    assert row(body, "kho")["path"] == "/kho/" + rid
    assert row(body, "kho")["count"] == len(stock_ok(app, rid)["items"]) == 1


def test_a_confirmed_viewing_comes_first_in_today(app, rw):
    s = booked(app, rw)                                    # Linh confirmed tomorrow 09:00
    body = me_ok(app)
    assert body["today"], "a booked viewing is something to do"
    assert body["today"][0]["kind"] == "viewing"
    assert body["today"][0]["path"] == "/booked/" + s.rid
    assert row(body, "schedule")["count"] == 1


def test_debrief_shows_after_the_viewing_and_today_keeps_the_priority(app, rw):
    s = booked(app, rw)
    assert confirm(app, s.rid, T, SLOTS[2])[0] == 200      # Tuan: tomorrow 14:00
    s.rw = rw
    at_ask(s)                                              # one hour after Linh's viewing, before Tuan's
    body = me_ok(app)
    got = kinds(body["today"])
    assert len(got) <= 3, got
    assert "debrief" in got and "viewing" in got, got
    assert got == [k for k in TODAY_ORDER if k in got], got
    assert today(body, "debrief")["path"] == "/debrief/" + s.rid


# ---- privacy & profile -----------------------------------------------------------------------------------------

def test_contacts_door_stays_closed_before_times_are_sent(app, rw):
    rid, _, _ = rw.scene()
    privacy = me_ok(app)["privacy"]
    assert privacy["contacts"]["open"] is False and privacy["contacts"]["path"] is None
    assert privacy["contacts"]["count"] == 0


def test_contacts_door_opens_and_counts_released_brokers(app, rw):
    s = booked(app, rw)
    privacy = me_ok(app)["privacy"]
    assert privacy["contacts"]["open"] is True
    assert privacy["contacts"]["path"] == "/contacts/" + s.rid
    released = [i for i in contacts_ok(app, s.rid)["items"] if i.get("released_at")]
    assert privacy["contacts"]["count"] == len(released) == 1, "only Linh confirmed"


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_privacy_note_follows_s5_not_the_mock(app, rw, lang):
    rw.scene(lang=lang)
    note = me_ok(app)["privacy"]["note"]
    assert note == prod("renter.renter_text").get("contacts_hint", lang), "the S5 sentence of the contacts page"
    for wrong in ("không thu hồi", "does not revoke"):
        assert wrong not in note, note


def test_kept_homes_are_reachable_from_privacy(app, rw):
    rid, _, _ = rw.scene()
    kept = me_ok(app)["privacy"]["kept"]
    assert kept["path"] == "/kept/" + rid
    assert kept["count"] == 0, "nothing kept while the request is open (S12)"


def test_history_lists_viewed_homes_with_the_renters_note(app, rw):
    s = booked(app, rw)
    status, body = history(app, s.rid)
    assert status == 200 and body["homes"] == [], "nothing viewed yet"
    s.rw = rw
    at_ask(s)
    key = homes(debrief_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "liked", note="ghi chu 4471")[0] == 200
    status, body = history(app, s.rid)
    assert status == 200 and body["homes"], body
    assert {h["key"] for h in body["homes"]} >= {key}
    assert any(h["note"] == "ghi chu 4471" and h["verdict"] == "liked" for h in body["homes"])
    assert all(h["viewed_at"] for h in body["homes"])
    assert me_ok(app)["privacy"]["history"] == {"path": "/history/" + s.rid, "count": len(body["homes"])}


def test_history_hides_brokers_skips_cancelled_and_leaves_unanswered_empty(app, rw):
    s = booked(app, rw)
    assert confirm(app, s.rid, T, SLOTS[2])[0] == 200
    cancel_visit(app, s, uid=T)                            # Tuan's visit cancelled before it happened
    s.rw = rw
    rw.at(3, 12)                                           # both hours are long past
    status, body = history(app, s.rid)
    assert status == 200 and body["homes"], body
    assert all(h["verdict"] is None for h in body["homes"]), "nothing answered yet"
    titles = {h["title"] for h in body["homes"]}
    linh = {h["title"] for h in homes(debrief_ok(app, s.rid))}
    assert titles == linh, (titles, linh)                  # only Linh's viewed homes, none of Tuan's
    assert not leaks(body, broker_secrets()), "no broker name, phone, id or username"


def test_history_is_the_owners_only(app, rw):
    s = booked(app, rw)
    assert history(app, s.rid)[0] == 200, "control"
    assert history(app, s.rid, uid=OTHER_TG)[0] == 404
    assert history(app, "rr:0123456789ab")[0] == 404
    assert history(app, s.rid, uid=None)[0] == 401


# ---- bot = web ---------------------------------------------------------------------------------------------------

def test_hub_and_bot_my_open_the_same_doors(app, rw):
    rid, _, _ = rw.scene()
    body, paths = me_ok(app), bot_paths(rw)
    assert ("/offers/" + rid in paths) == ("offers" in kinds(body["rows"])) is True
    assert ("/contacts/" + rid in paths) == body["privacy"]["contacts"]["open"] is False
    pick_homes(app, rid, L)
    assert post_times(app, rid)[0] == 200
    body, paths = me_ok(app), bot_paths(rw)
    assert ("/contacts/" + rid in paths) == body["privacy"]["contacts"]["open"] is True


def test_debrief_door_is_the_same_on_bot_and_hub(app, rw):
    s = booked(app, rw)
    s.rw = rw
    at_ask(s)
    body, paths = me_ok(app), bot_paths(rw)
    assert ("/debrief/" + s.rid in paths) == (today(body, "debrief") is not None) is True


def test_bot_my_and_hub_read_one_shared_door_function(app, rw, monkeypatch):
    hub = prod("renter.renter_hub")
    assert hasattr(hub, "doors"), "renter_hub.doors(request, now) is the one rule bot and web call"
    rid, _, _ = rw.scene()
    assert "/offers/" + rid in bot_paths(rw), "control"
    shut = {"edit": False, "offers": False, "contacts": False, "debrief": False, "home": False}
    monkeypatch.setattr(hub, "doors", lambda *a, **k: dict(shut))
    assert "/offers/" + rid not in bot_paths(rw), "the bot reads renter_hub.doors"
    assert "offers" not in kinds(me_ok(app)["rows"]), "the hub reads renter_hub.doors"


# ---- languages (English is the source) ----------------------------------------------------------------------------

def test_hub_texts_exist_in_five_languages(app, rw):
    keysets = {}
    for i, lang in enumerate(LANGS):
        tg = 91000100 + i
        rw.request(tg=tg, lang=lang)
        body = me_ok(app, uid=tg)
        assert body["lang"] == lang
        texts = body["texts"]
        assert texts and all(isinstance(v, str) and v.strip() for v in texts.values()), (lang, texts)
        keysets[lang] = set(texts)
        visible = " ".join(list(texts.values()) + [r["sub"] for r in body["rows"] if r.get("sub")]
                           + [t["title"] for t in body["today"]])
        assert lang_ok(visible, lang), (lang, visible[:200])
    assert all(keysets[lang] == keysets["en"] for lang in LANGS), {k: len(v) for k, v in keysets.items()}


def test_today_new_offers_and_offers_row_chip_are_one_number(app, rw):
    """Khanh 15/11: dong Hom nay '2 can moi' va chip dong De xuat phai cung mot so (cung nguon offer_stats['new'])."""
    rid, mr, _ = rw.scene()
    for _ in range(2):
        body = me_ok(app)
        n = row(body, "offers")["new"]
        assert n and today(body, "new_offers")["sub"] == f"{n} căn mới", (n, today(body, "new_offers"))
        if _ == 0:
            page_of(app, rid)
            rw.offer(N1, mr, [rw.home(N1, 11_800_000)])
