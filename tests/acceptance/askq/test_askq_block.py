"""ASKQ: when the block shows, who may write, the quick questions, the approved screen copy (spec 1.0-1.3, 5.1-5.2,
6 T1-T7 T18 T29). Red on main 180d7e0a: the home detail has no askq field and the /ask route does not exist."""
import pytest

from askq_harness import (  # noqa: F401
    BROKER_TOKEN, C, L, OTHER_TG, PHONES, Q, RENTER_TG, T, ai, app, ask, ask_ok, askq_of, booked, dump, expire, get_home,
    home_ok, item_for, one_home, ops, page_of, questions, rw, set_questions, stage,
)


def quick_of(body):
    quick = askq_of(body).get("quick")
    assert isinstance(quick, list) and [q.get("preset") for q in quick] == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"], quick
    return {q["preset"]: q for q in quick}


# ---- T1 / T2: the block is there while the broker's number is still hidden ----------------------------------------

def test_t1_block_is_on_while_the_number_is_hidden_and_no_broker_contact_leaks(app, rw):
    rid, key, _lid = one_home(app, rw)
    body = home_ok(app, rid, key)
    block = askq_of(body)
    assert block["on"] is True, block
    assert block.get("pending") == 0 and (block.get("items") or []) == [], block
    assert PHONES[L] not in dump(body), "the broker's phone is on the detail screen before booking"


def test_t2_a_stock_home_the_renter_picked_opens_with_the_block(app, rw):
    from kho_harness import ask as stock_ask, key_of, stock_ok, stock_world
    rid, _mr, _ids = stock_world(rw)
    stock = stock_ok(app, rid)
    status, body = stock_ask(app, rid, [key_of(stock, 11_000_000)])
    assert status == 200, (status, body)
    keys = [h["key"] for h in page_of(app, rid)["homes"] if h["price_vnd"] == 11_000_000 and not h.get("gone")]
    assert len(keys) == 1, keys
    assert askq_of(home_ok(app, rid, keys[0]))["on"] is True


# ---- T3: booked = the block is gone (decision a: no C14 / C14b) ---------------------------------------------------

def test_t3_after_booking_the_block_is_gone_for_that_broker_only(app, rw):
    s = booked(app, rw, uids=(L, T), uid=L)
    page = page_of(app, s.rid)
    by_broker = {}
    for b in page["brokers"]:
        for k in b["home_keys"]:
            by_broker.setdefault(b["name"], []).append(k)
    from askq_harness import NAMES
    l_key, t_key = by_broker[NAMES[L]][0], by_broker[NAMES[T]][0]
    body = home_ok(app, s.rid, l_key)
    block = body["home"].get("askq")
    assert block is None or block.get("on") is False, block
    assert C["C14"]["vi"] not in dump(body), "decision (a) 07/12: no C14 line once booked, the block just goes"
    status, err = ask(app, s.rid, l_key, text="Có chỗ để xe máy không?")
    assert status == 409 and err.get("error") == "contact_open", (status, err)
    assert questions(rw, s.rid) == []
    # control: the other broker's viewing is not booked, his home still has the block
    assert askq_of(home_ok(app, s.rid, t_key))["on"] is True


# ---- T4: read only ---------------------------------------------------------------------------------------------

def test_t4_expired_request_keeps_old_answers_but_takes_no_new_question(app, rw):
    rid, key, _lid = one_home(app, rw)
    ask_ok(app, rid, key, text="Có chỗ để xe máy không?")
    set_questions(rw, status="answered", answer_vi="Có, miễn phí xe máy", answered_at=rw.clock.t)
    expire(rw, rid)
    status, body = get_home(app, rid, key)
    assert status == 200, (status, body)
    block = askq_of(body)
    assert block["on"] is False, block
    assert "Có, miễn phí xe máy" in dump(block.get("items")), "an old answer must stay readable"
    status, err = ask(app, rid, key, text="Còn câu nữa?")
    assert status == 409, (status, err)
    assert len(questions(rw, rid)) == 1


def test_t4_a_gone_home_takes_no_new_question(app, rw):
    rid, key, lid = one_home(app, rw)
    rw.set_status(lid, "rented")
    status, body = get_home(app, rid, key)
    if status == 200:
        block = body["home"].get("askq")
        assert block is None or block.get("on") is False, block
    status, err = ask(app, rid, key, text="Còn trống không?")
    assert status in (404, 409), (status, err)
    assert questions(rw, rid) == []


# ---- T5: ownership, checked on the server -------------------------------------------------------------------------

def test_t5_another_renter_cannot_ask_on_my_request(app, rw):
    rid, key, _lid = one_home(app, rw)
    status, body = ask(app, rid, key, text="Có chỗ để xe máy không?", uid=OTHER_TG)
    assert status in (403, 404), (status, body)
    assert questions(rw) == []
    status, _ = app.call("GET", f"/api/renter/offers/{rid}/home/{key}/ask", uid=OTHER_TG)
    assert status in (403, 404), status
    # the owner can (so the refusal above is about ownership, not a missing route)
    ask_ok(app, rid, key, text="Có chỗ để xe máy không?")
    assert len(questions(rw, rid)) == 1


def test_t5_a_broker_bot_init_data_is_not_a_renter(app, rw):
    rid, key, _lid = one_home(app, rw)
    status, body = ask(app, rid, key, text="Có chỗ để xe máy không?", uid=RENTER_TG, token=BROKER_TOKEN)
    assert status in (401, 403, 404), (status, body)
    ask_ok(app, rid, key, text="Có chỗ để xe máy không?")
    assert len(questions(rw, rid)) == 1


def test_a_broker_s_own_client_on_the_share_page_gets_the_block(app, rw):
    """Khách của MG (not a TrueNest renter) sees /s/. Was "not this round" (section 8); SASKQ UI 08/12 (e438d270,
    Khanh «Hoi them ve can» on /s/) now ships the block there, so the page carries the approved copy (the strings
    ship as the page's JSON text bundle). The Ember home has it too (control)."""
    rid, key, lid = one_home(app, rw)
    assert askq_of(home_ok(app, rid, key))["on"] is True
    token = rw.db.create_share_page(L, [lid], lang="vi")
    status, body = app.call("GET", "/s/" + token)
    assert status == 200, status
    html = dump(body)
    for code in ("C01", "C04", "C18"):
        assert C[code]["vi"] in html, code


# ---- T6 / T7: quick questions --------------------------------------------------------------------------------

def test_t6_quick_question_the_listing_answers_needs_no_broker(app, rw):
    rid, key, _lid = one_home(app, rw, deposit_months=2)
    body = home_ok(app, rid, key)
    quick = quick_of(body)
    deposit = body["home"].get("deposit_text")
    assert deposit and deposit != "—", body["home"]
    assert quick["Q1"]["answer"] and deposit in quick["Q1"]["answer"], quick["Q1"]
    assert C["C10"]["vi"] in dump(body) and C["C11"]["vi"] in dump(body)
    assert questions(rw, rid) == []


def test_t7_quick_question_without_listing_data_goes_to_the_broker(app, rw):
    rid, key, lid = one_home(app, rw)
    rw.set_parsed(lid, pet_policy=None, pet_friendly=None)
    body = home_ok(app, rid, key)
    assert not quick_of(body)["Q5"]["answer"], quick_of(body)["Q5"]
    sent = ask_ok(app, rid, key, preset="Q5")
    rows = questions(rw, rid)
    assert [(r["status"], r["preset"]) for r in rows] == [("queued", "Q5")], rows
    after = home_ok(app, rid, key)
    block = askq_of(after)
    assert block["pending"] == 1, block
    item = item_for(after, Q["Q5"]["vi"])
    assert C["C18"]["vi"] in dump(item), item
    assert C["C05"]["vi"] in dump(sent) + dump(after.get("texts")) + dump(block), "C05 must reach the page"


def test_quick_question_text_is_in_the_renter_language(app, rw, ai):
    rid, key, _lid = one_home(app, rw, lang="en")
    ask_ok(app, rid, key, preset="Q5")
    item = item_for(home_ok(app, rid, key), Q["Q5"]["en"])
    assert C["C18"]["en"] in dump(item)
    assert ai.calls == [], "the six quick questions are translated in the copy table, no AI"


# ---- T18: same question again ----------------------------------------------------------------------------------

def test_t18_the_same_waiting_question_twice_is_one_row(app, rw):
    rid, key, _lid = one_home(app, rw)
    ask_ok(app, rid, key, text="Có chỗ để xe máy không?")
    ask_ok(app, rid, key, text="  Có chỗ để xe máy không?  ")
    assert len(questions(rw, rid)) == 1


def test_text_length_is_1_to_300(app, rw):
    rid, key, _lid = one_home(app, rw)
    for text in ("", "   ", "x" * 301):
        status, body = ask(app, rid, key, text=text)
        assert status == 400, (text[:5], status, body)
    ask_ok(app, rid, key, text="x" * 300)
    assert len(questions(rw, rid)) == 1


# ---- approved copy reaches the screen (5.1 / 5.2), vi and en -----------------------------------------------------

@pytest.mark.parametrize("lang", ["vi", "en"])
def test_screen_copy_is_the_approved_text(app, rw, lang):
    rid, key, _lid = one_home(app, rw, lang=lang)
    text = dump(home_ok(app, rid, key))
    missing = [code for code in ("C01", "C02", "C03", "C04", "C10", "C11", "C15", "C17", "C19", "C20")
               if C[code][lang] not in text]
    missing += [code for code in Q if Q[code][lang] not in text]
    assert not missing, f"{lang}: approved copy missing from the detail answer: {missing}"
    assert C["C14"][lang] not in text, "decision (a): C14 is not used"


def test_t29_empty_state_is_six_quick_questions_and_no_item(app, rw):
    rid, key, _lid = one_home(app, rw)
    body = home_ok(app, rid, key)
    assert len(quick_of(body)) == 6 and askq_of(body)["items"] == []
