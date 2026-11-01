"""COMPARE spec section 6: the Contact button only writes down what the renter wants. Everything else belongs to CB3."""
import pytest

from compare_harness import (H, L, M, NAMES, OTHER_TG, RENTER_PHONE, RENTER_TG, ROUTE, T, app, broker_key, keys_of,
                             need, page_of, post_contact, prod, rw, say)


def test_any_number_of_brokers_goes_into_the_new_table(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    status, body = post_contact(app, rid, keys_of(page, NAMES[L], NAMES[T], NAMES[M], NAMES[H]))
    assert status == 200 and body["ok"] is True, body
    assert sorted(r["broker_id"] for r in rw.intents(rid)) == sorted([L, T, M, H])
    assert all(r["status"] == "pending" for r in rw.intents(rid))


def test_a_broker_appears_as_chosen_and_stops_being_selectable(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    key = broker_key(page, NAMES[T])
    assert post_contact(app, rid, [key])[0] == 200
    after = page_of(app, rid)
    tuan = next(b for b in after["brokers"] if b["key"] == key)
    assert tuan["contacted"] is True and tuan["selectable"] is False
    others = [b for b in after["brokers"] if b["key"] != key]
    assert all(b["contacted"] is False and b["selectable"] is True for b in others)
    assert after["summary"]["contacted"] == 1


def test_the_answer_is_the_fresh_screen_and_a_truthful_sentence(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    key = broker_key(page, NAMES[L])
    _, body = post_contact(app, rid, [key])
    assert body["text"] == say("offer_intent_saved", "vi")
    assert next(b for b in body["brokers"] if b["key"] == key)["contacted"] is True
    assert body["added"] == 1


@pytest.mark.parametrize("words", [("đã gửi",), ("đã nhận",), ("sẽ gọi",), ("đã chuyển",), ("gọi ngay",)])
def test_the_vietnamese_sentence_promises_nothing_that_did_not_happen(rw, words):
    value = say("offer_intent_saved", "vi").lower()
    assert "ghi" in value, "it says the choice was written down"
    assert "tiếp" in value, "it names the next step"
    assert not any(w in value for w in words)


def test_the_english_sentence_promises_nothing_that_did_not_happen(rw):
    value = say("offer_intent_saved", "en").lower()
    assert "saved" in value or "noted" in value or "recorded" in value
    assert "next" in value
    for word in ("has received", "will call", "was sent", "have been sent", "will contact you"):
        assert word not in value


def test_the_label_on_a_chosen_broker_does_not_claim_a_send(rw):
    """The sample said Da gui lien he. Nothing is sent in this lane, so the label must not say it."""
    assert "gửi" not in say("offer_contacted_label", "vi").lower()
    assert "sent" not in say("offer_contacted_label", "en").lower()


def test_sending_twice_changes_nothing(app, rw):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    keys = keys_of(page, NAMES[L], NAMES[M])
    assert post_contact(app, rid, keys)[0] == 200
    first = rw.intents(rid)
    rw.clock.advance(3600)
    status, body = post_contact(app, rid, keys)
    assert status == 200 and body["added"] == 0
    assert rw.intents(rid) == first, "the first moment is kept, no second row"


def test_a_list_with_the_same_key_twice_counts_once(app, rw):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    status, body = post_contact(app, rid, [key, key])
    assert status == 200 and body["added"] == 1 and len(rw.intents(rid)) == 1


def test_one_unknown_key_refuses_the_whole_list(app, rw):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    status, body = post_contact(app, rid, [key, "nosuchkey00"])
    assert status == 404 and body == {"error": "not_found"}
    assert rw.intents(rid) == []


def test_a_real_broker_id_is_not_a_key(app, rw):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)["brokers"]
    assert post_contact(app, rid, [str(L)])[0] == 404
    assert rw.intents(rid) == []


@pytest.mark.parametrize("body", [{}, {"broker_keys": []}, {"broker_keys": "abc"}, {"broker_keys": [1, 2]}])
def test_a_malformed_body_is_a_400_and_writes_nothing(app, rw, body):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)["brokers"]
    status, data = app.call("POST", ROUTE + rid + "/contact", uid=RENTER_TG, body=body)
    assert status == 400 and data["error"] == "bad_field", (status, data)
    assert rw.intents(rid) == []


def test_a_key_of_another_request_is_unknown_here(app, rw):
    rid, _, _ = rw.scene()
    mine = page_of(app, rid)
    other, _, _ = rw.one_home_request(T, tg=OTHER_TG, price=9_000_000)
    theirs = page_of(app, other, uid=OTHER_TG)
    status, body = post_contact(app, rid, [theirs["brokers"][0]["key"]])
    assert status == 404 and mine["brokers"]
    assert rw.intents(rid) == [] and rw.intents(other) == []


def test_another_renter_cannot_write_and_learns_nothing(app, rw):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    s1, b1 = post_contact(app, rid, [key], uid=OTHER_TG)
    s2, b2 = post_contact(app, "rr:doesnotexist", [key], uid=OTHER_TG)
    assert s1 == s2 == 404 and b1 == b2 == {"error": "not_found"}
    assert rw.intents(rid) == []


# ---- the CB3 line ----------------------------------------------------------------------------------------------

def test_the_old_one_broker_functions_are_never_called(app, rw, monkeypatch):
    rid, _, _ = rw.scene()
    renter = prod("db.renter")

    def boom(*a, **k):
        raise AssertionError("choose_broker or set_phone was called")
    monkeypatch.setattr(renter, "choose_broker", boom)
    monkeypatch.setattr(renter, "set_phone", boom)
    key = broker_key(page_of(app, rid), NAMES[L])
    assert post_contact(app, rid, [key])[0] == 200


def test_the_request_itself_does_not_move(app, rw):
    rid, _, _ = rw.scene()
    before = rw.rr(rid)
    key = broker_key(page_of(app, rid), NAMES[L])
    assert post_contact(app, rid, [key])[0] == 200
    after = rw.rr(rid)
    for column in ("status", "chosen_broker_id", "phone", "parsed_fields", "expires_at", "match_request_ids"):
        assert after[column] == before[column], column
    assert after["chosen_broker_id"] is None and after["status"] != "chosen" and after["phone"] == RENTER_PHONE


def test_the_request_can_still_be_edited_afterwards(app, rw):
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    assert post_contact(app, rid, [key])[0] == 200
    assert rw.status(rid)["editable"] is True
    assert rw.edit(RENTER_TG, rid, {"max_price": 14_000_000}).get("ok")


def test_nobody_is_told_anything(app, rw):
    rid, mr, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    queued = len(rw.queue_rows()), len(rw.q("SELECT * FROM renter_message_queue"))
    stats = rw.q("SELECT user_id, match_contacts_unlocked FROM brokers ORDER BY user_id")
    assert post_contact(app, rid, [key])[0] == 200
    assert (len(rw.queue_rows()), len(rw.q("SELECT * FROM renter_message_queue"))) == queued, "a message was queued"
    assert rw.q("SELECT user_id, match_contacts_unlocked FROM brokers ORDER BY user_id") == stats
    consent = rw.q("SELECT requester_consent, responder_consent FROM match_responses WHERE request_id=?", mr)
    assert all(r["requester_consent"] == 0 and r["responder_consent"] == 0 for r in consent), "a contact was unlocked"


def test_a_second_request_can_still_be_made_after_a_choice(app, rw):
    """The old status 'chosen' blocks create_request. Writing an intent must not."""
    rid, _, _ = rw.scene()
    key = broker_key(page_of(app, rid), NAMES[L])
    assert post_contact(app, rid, [key])[0] == 200
    assert not rw.q("SELECT 1 FROM renter_requests WHERE status='chosen'")
    rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t)
    assert rw.request(bridge=False), "a closed request leaves room for a new one"


def test_the_table_allows_many_brokers_for_one_request_and_one_row_per_pair(rw):
    add = need("db.renter", "add_contact_intents")
    rid = rw.request(bridge=False)
    assert add(rid, [L, T], rw.clock.t) == 2
    assert add(rid, [T, M], rw.clock.t + 5) == 1
    assert sorted(r["broker_id"] for r in rw.intents(rid)) == sorted([L, T, M])
    read = need("db.renter", "contact_intents")
    assert sorted(read(rid)) == sorted([L, T, M])


def test_migrate_is_safe_to_run_again(rw):
    rid = rw.request(bridge=False)
    need("db.renter", "add_contact_intents")(rid, [L], rw.clock.t)
    rw.renter.migrate(rw.path)
    assert len(rw.intents(rid)) == 1
    assert rw.intents(rid)[0]["created_at"] == rw.clock.t
