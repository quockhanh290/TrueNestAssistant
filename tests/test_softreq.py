"""SOFTREQ (owner 30/11/2026): client wishes outside the structured fields.

Rules under test: nine keys read from free text with a negation filter; per-listing
answers written only by the owner and reused for every client; "Khong chac" lapses
after 7 days; "Khong" ranks lower and "Co" higher but never excludes; the bot line
appears only for unanswered keys; the listing's broker only ever sees fixed labels.
"""
import asyncio
import json
import time
from contextlib import closing

import pytest

import db
import db.matching as matching
from core import config
from db import softreq
from db.core import connect
from parity_helpers import web_call

OWNER = 7701      # owns the listings and the clients
OTHER = 7702      # another broker (premium requester / stranger)
SECRET = "0905123456 ZXQ-SECRET"
DAY = 86400


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "softreq.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://example.test")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 0)
    db.init_db()
    for uid in (OWNER, OTHER):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    db.set_tier(OWNER, "pro")
    db.set_tier(OTHER, "premium")


def _listing(broker=OWNER, price=12_000_000):
    lid = db.create_listing(broker, status="submitted",
                            parsed={"price_vnd": price, "bedrooms": 2, "district": "Sơn Trà"},
                            raw_text="", photo_file_ids=["p1", "p2", "p3"])
    now = time.time()
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id=?",
                     (now, now, now, lid))
        conn.commit()
    return lid


def _client(raw, broker=OWNER, name="Lan"):
    cid = db.create_client(broker, name=name, requirements_raw=raw,
                           requirements={"bedrooms": 2, "district": "Sơn Trà",
                                         "min_price": 10_000_000, "max_price": 20_000_000})
    return db.get_client(cid)


# ---------------------------------------------------------------- extraction
@pytest.mark.parametrize("text,key", [
    ("cần căn yên tĩnh gần biển", "quiet"), ("looking for a quiet area", "quiet"),
    ("cần căn gần biển", "near_beach"), ("5 min walk to the beach", "near_beach"),
    ("không gần công trình xây dựng", "no_construction"), ("no construction nearby please", "no_construction"),
    ("không ẩm mốc", "no_mold"), ("no mold or damp", "no_mold"),
    ("gần chợ, siêu thị", "near_amenities"), ("near cafes and shops", "near_amenities"),
    ("bếp riêng", "private_kitchen"), ("private kitchen", "private_kitchen"),
    ("có chỗ làm việc", "workspace"), ("need a workspace", "workspace"),
    ("có chỗ để ô tô", "car"), ("parking for my car", "car"),
    ("wc riêng", "private_bath"), ("private bathroom", "private_bath"),
])
def test_each_key_is_read_from_vietnamese_and_english(text, key):
    assert key in softreq.extract_keys(text)


@pytest.mark.parametrize("text,key", [
    ("we are quiet tenants, no pets", "quiet"),            # measured false hit of the loose regex
    ("a workshop downstairs", "workspace"),
    ("no cafes nearby, I like it empty", "near_amenities"),  # negation filter
    ("without a supermarket around", "near_amenities"),
    ("khong can gan cho", "near_amenities"),
    ("2PN Sơn Trà 15tr", "quiet"), ("", "car"), (None, "car"),
])
def test_must_stay_empty_probes(text, key):
    assert key not in softreq.extract_keys(text)


def test_exactly_the_nine_keys_exist():
    assert softreq.KEYS == ("near_beach", "quiet", "no_construction", "no_mold", "near_amenities",
                            "private_kitchen", "workspace", "car", "private_bath")
    assert set(softreq.LABEL_VI) == set(softreq.LABEL_EN) == set(softreq.KEYS)


def test_keys_are_stored_and_recomputed_when_the_text_changes(world):
    c = _client("cần yên tĩnh")
    assert json.loads(c["soft_keys"])["k"] == ["quiet"]
    assert softreq.client_keys(c) == ["quiet"]
    db.update_client(c["id"], requirements_raw="cần bếp riêng và chỗ để ô tô")
    after = db.get_client(c["id"])
    assert json.loads(after["soft_keys"])["k"] == ["car", "private_kitchen"] or \
        set(json.loads(after["soft_keys"])["k"]) == {"car", "private_kitchen"}
    assert "quiet" not in softreq.client_keys(after)


def test_renter_original_text_feeds_the_keys(world):
    from db import renter
    rid = renter.create_request(555001, "Khách", {"bedrooms": 2}, "need a quiet area near the beach")
    keys = softreq.client_keys({"id": renter.VIRTUAL_CLIENT_PREFIX + rid, "requirements_raw": "{}"})
    assert set(keys) == {"quiet", "near_beach"}


# ---------------------------------------------------------------- answers: owner only, per listing
def test_only_the_owner_may_write_an_answer(world):
    lid = _listing()
    with pytest.raises(softreq.SoftreqError) as err:
        softreq.set_answers(lid, OTHER, {"quiet": "y"})
    assert err.value.kind == "not_found"
    assert softreq.effective_answers(lid) == {}
    softreq.set_answers(lid, OWNER, {"quiet": "y"})
    assert softreq.effective_answers(lid) == {"quiet": "y"}


def test_api_route_enforces_ownership_and_validates(world):
    lid = _listing()
    code, body = web_call("POST", f"/api/listing/{lid}/softreq", {"answers": {"quiet": "y"}}, OTHER)
    assert code == 404 and softreq.effective_answers(lid) == {}
    code, body = web_call("POST", f"/api/listing/{lid}/softreq", {"answers": {"quiet": "y", "car": "n"}}, OWNER)
    assert code == 200 and body["answers"] == {"quiet": "y", "car": "n"}
    code, _ = web_call("POST", f"/api/listing/{lid}/softreq", {"answers": {"nope": "y"}}, OWNER)
    assert code == 400
    code, _ = web_call("POST", f"/api/listing/{lid}/softreq", {"answers": {"quiet": "maybe"}}, OWNER)
    assert code == 400
    assert softreq.effective_answers(lid) == {"quiet": "y", "car": "n"}


def test_answers_are_per_listing_and_reused_for_every_client(world):
    a, b = _listing(), _listing()
    softreq.set_answers(a, OWNER, {"quiet": "n"})
    c1, c2 = _client("cần yên tĩnh", name="A"), _client("yên tĩnh nhé", name="B")
    for c in (c1, c2):
        assert softreq.effective_answers(a) == {"quiet": "n"}
        assert softreq.unanswered_keys(softreq.client_keys(c), softreq.effective_answers(a)) == []
    assert softreq.unanswered_keys(["quiet"], softreq.effective_answers(b)) == ["quiet"]


def test_not_sure_counts_as_unanswered_again_after_seven_days(world):
    lid = _listing()
    t0 = 1_800_000_000.0
    softreq.set_answers(lid, OWNER, {"quiet": "u", "car": "y"}, now=t0)
    assert softreq.effective_answers(lid, now=t0 + 7 * DAY - 60) == {"quiet": "u", "car": "y"}
    assert softreq.effective_answers(lid, now=t0 + 7 * DAY + 60) == {"car": "y"}   # y never lapses


# ---------------------------------------------------------------- ranking: soft, never excludes
def _ids(result):
    return [i["listing"]["id"] for i in result["items"]]


def test_no_ranks_lower_yes_ranks_higher_and_nothing_is_excluded(world):
    yes, none, no = _listing(), _listing(), _listing()
    softreq.set_answers(yes, OWNER, {"quiet": "y"})
    softreq.set_answers(no, OWNER, {"quiet": "n"})
    c = _client("cần yên tĩnh")
    res = matching.client_matches(OWNER, c, limit=None)
    assert _ids(res) == [yes, none, no]                       # all three still present
    by = {i["listing"]["id"]: i for i in res["items"]}
    assert by[no]["raw_score"] < by[none]["raw_score"] < by[yes]["raw_score"]
    assert by[no]["score"] <= by[none]["score"] <= by[yes]["score"] <= 100     # displayed score stays capped
    assert by[no]["softreq_line"] == "Yên tĩnh: không"
    assert by[yes]["softreq_line"] == "Yên tĩnh: có"
    assert "softreq_line" not in by[none]
    # the client without wishes ranks the same listings with no effect at all
    plain = matching.client_matches(OWNER, _client("2PN Sơn Trà", name="P"), limit=None)
    assert len({i["raw_score"] for i in plain["items"]}) == 1


def test_same_rule_from_the_listing_side_and_the_responder_side(world):
    lid = _listing()
    softreq.set_answers(lid, OWNER, {"quiet": "n"})
    wish, plain = _client("cần yên tĩnh", name="W"), _client("2PN Sơn Trà", name="P")
    res = matching.listing_clients(OWNER, {"id": lid}, limit=None)
    assert [i["client"]["name"] for i in res["items"]] == ["P", "W"]         # W lower but present
    softreq.set_answers(lid, OWNER, {"quiet": "y"})
    res = matching.listing_clients(OWNER, {"id": lid}, limit=None)
    assert [i["client"]["name"] for i in res["items"]] == ["W", "P"]
    other = _listing()
    softreq.set_answers(other, OWNER, {"quiet": "n"})
    cand = matching.responder_candidates(OWNER, matching.client_criteria(wish), limit=None)
    assert _ids(cand)[-1] == other and len(cand["items"]) == 2 and _ids(cand)[0] == lid


# ---------------------------------------------------------------- bot lines
def test_match_notice_has_one_line_only_for_unanswered_keys(world):
    from db.listing_match_notice import new_listing_match_notice
    lid = _listing()
    _client(f"yên tĩnh, gần biển {SECRET}")
    out = new_listing_match_notice(OWNER, lid, time.time())
    assert out is not None
    # db/softreq.py BOT_LINE["vi"] (owner-approved text)
    assert "Khách cần thêm: Gần biển, Yên tĩnh — trả lời khi gửi căn." in out["text"]
    assert all("Khách cần thêm" not in b["text"] for b in out["buttons"])
    assert SECRET not in out["text"] and "0905123456" not in out["text"]


def test_match_notice_has_no_line_when_every_key_is_answered_or_client_has_none(world):
    from db.listing_match_notice import new_listing_match_notice
    lid = _listing()
    softreq.set_answers(lid, OWNER, {"quiet": "n"})
    _client("cần yên tĩnh")
    out = new_listing_match_notice(OWNER, lid, time.time())
    assert out is not None and "Khách cần thêm" not in out["text"]


def test_match_notice_has_no_line_for_a_client_without_wishes(world):
    from db.listing_match_notice import new_listing_match_notice
    lid = _listing()
    _client("2PN Sơn Trà", name="Z")
    out = new_listing_match_notice(OWNER, lid, time.time())
    assert out is not None and "Khách cần thêm" not in out["text"]


def test_bot_line_texts_en_vi_and_u_after_seven_days():
    assert softreq.bot_line(["quiet", "car"], {"l": {}}, "vi") == "Khách cần thêm: Yên tĩnh, Chỗ để ô tô — trả lời khi gửi căn."
    assert softreq.bot_line(["quiet"], {"l": {}}, "en") == "Client also wants: Quiet — answer when you send."
    assert softreq.bot_line(["quiet"], {"l": {"quiet": "n"}}) == ""
    assert softreq.bot_line(["quiet"], {"l": {"quiet": "u"}}) == ""          # fresh "not sure" is not asked again


def test_answer_line_texts():
    ans = {"quiet": "y", "car": "n"}
    assert softreq.answer_line(["quiet", "car", "near_beach"], ans) == "Yên tĩnh: có · Chỗ để ô tô: không · Gần biển: chưa rõ"
    assert softreq.answer_line(["quiet", "car", "near_beach"], ans, "en") == "Quiet: yes · Car parking: no · Close to the beach: not sure"
    assert softreq.answer_line(["quiet"], {}) == ""


def test_cross_broker_lead_line_and_privacy(world):
    from broker_clients import feat_match
    lid = _listing(OWNER)
    client = _client(f"cần yên tĩnh {SECRET}", broker=OTHER)
    mr = db.create_match_request(OTHER, client["id"], "2PN Sơn Trà")
    sent = []

    class Bot:
        async def send_message(self, **kw):
            sent.append(kw)

    class Ctx:
        bot = Bot()
        user_data = {}
    n = asyncio.run(feat_match.notify_matching_brokers(Ctx(), mr))
    assert n == 1 and sent[0]["chat_id"] == OWNER
    text = sent[0]["text"]
    assert "Khách cần thêm: Yên tĩnh — trả lời khi gửi căn." in text
    assert "ZXQ-SECRET" not in text and "0905123456" not in text and "Lan" not in text
    assert sent[0]["reply_markup"].inline_keyboard[0][0].text == "📱 Đề xuất ngay"
    assert sum(len(r) for r in sent[0]["reply_markup"].inline_keyboard) == 2     # no new button


# ---------------------------------------------------------------- mini app
def test_propose_screen_block_has_only_fixed_labels(world):
    lid = _listing(OWNER)
    client = _client(f"cần yên tĩnh {SECRET}", broker=OTHER)
    mr = db.create_match_request(OTHER, client["id"], "2PN Sơn Trà")
    softreq.set_answers(lid, OWNER, {"quiet": "u"})
    code, body = web_call("GET", f"/api/propose/{mr}", None, OWNER)
    assert code == 200
    block = [i for i in body["listings"] if i["id"] == lid][0]["softreq"]
    assert block["title"] == "Khách cần thêm"
    assert block["sub"] == "Căn này có đáp ứng không? Bỏ trống vẫn gửi được."
    assert block["choices"] == {"y": "Có", "n": "Không", "u": "Không chắc"}
    assert block["keys"] == [{"key": "quiet", "label": "Yên tĩnh", "answer": "u"}]
    blob = json.dumps(block, ensure_ascii=False)
    assert "ZXQ-SECRET" not in blob and "0905123456" not in blob


def test_send_review_block_prefills_and_poster_sees_answer_line(world):
    lid = _listing(OWNER)
    client = _client("cần yên tĩnh và chỗ để ô tô")
    softreq.set_answers(lid, OWNER, {"car": "n"})
    code, body = web_call("POST", "/api/send/preview", {"listing_ids": [lid], "client_id": client["id"]}, OWNER)
    assert code == 200
    keys = {k["key"]: k["answer"] for k in body["softreq"][lid]["keys"]}
    assert keys == {"quiet": None, "car": "n"}                   # only this client's keys, prefilled
    code, body = web_call("GET", f"/api/client/{client['id']}/matches", None, OWNER)
    assert code == 200
    assert [i for i in body["items"] if i["id"] == lid][0]["softreq_line"] == "Yên tĩnh: chưa rõ · Chỗ để ô tô: không" \
        or [i for i in body["items"] if i["id"] == lid][0]["softreq_line"] == "Chỗ để ô tô: không · Yên tĩnh: chưa rõ"


def test_the_mini_app_uses_the_api_for_answers():
    root = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
    read = lambda p: open(__import__("os").path.join(root, p), encoding="utf-8").read()
    api2, ui3 = read("webapp/static/v2/api2.js"), read("webapp/static/v3/ui3.js")
    assert "'/api/listing/' + seg(listingId) + '/softreq'" in api2
    assert "TrueNestAPI.setSoftreq(" in ui3 and "fetch(" not in ui3
    assert "U3.softreqBlock(" in read("webapp/static/v3/pages-post3.js")
    assert "U3.softreqBlock(" in read("webapp/static/v3/pages-xbroker.js")
