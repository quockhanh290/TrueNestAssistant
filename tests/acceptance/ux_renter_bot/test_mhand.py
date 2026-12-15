"""BROKERKHO-SHORTLIST (04/12/2026, phần 4): /start m_<mã> của bot khách, mã do «Mở trong Telegram» trên /m/<tên> tạo.

- Mã hỏng / hết hạn / căn không còn: một câu «hết hạn», không tạo gì.
- Khách đang có yêu cầu mở: hỏi gắn (rb:mp:<mã>); bấm thì căn vào danh sách của yêu cầu đó, MG là chủ trang, nguồn broker_page.
- Chưa có yêu cầu: nháp điền sẵn từ căn đầu (giá, phòng ngủ, khu); gửi nháp xong thì căn vào danh sách của yêu cầu mới.
- Không nhắn MG (shortlist thường cũng không nhắn).
"""
import json
import sqlite3
import time
from contextlib import closing

import pytest

from uxr_harness import (A, UID, Renter, add, datas, draft_of, open_requests, prod, rw, seed_kho, world)  # noqa: F401

LANGS = ("en", "vi", "ru", "zh", "ko")


def _page_with(rw, lids):
    seed_kho(rw, lid="tg:aaaaaaaaaaaa")
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE brokers SET tier='premium', tier_expires_at=? WHERE user_id=?", (rw.clock.t + 30 * 86400, A))
        conn.commit()
    for lid in lids:
        add(rw.path, lid, A, price_vnd=11_500_000, district="Hải Châu", bedrooms=2)
    bp = prod("db.broker_page")
    bp.get_or_create_page(A)
    return bp.create_handoff(A, list(lids), now=rw.clock.t)


def _shortlist(rw):
    return rw.q("SELECT request_id, broker_id, listing_id FROM renter_shortlist ORDER BY listing_id")


def _make_request(rw, renter):
    from uxr_harness import confirm_card     # RENTERCOPY 07/12: the typed road asks the move-in date first
    bubble = confirm_card(renter, "Looking for a 2 bedroom apartment in Son Tra under 15 million VND per month")
    renter.tap(bubble, next(d for d in datas(bubble) if d.startswith("rb:ok:")))
    rids = open_requests(rw)
    assert rids, "harness: a typed request is posted"
    return rids[0]


@pytest.mark.parametrize("code", ["m_zz", "m_0123456789ab"])
def test_bad_or_unknown_code_says_gone(world, code):
    renter = Renter(world, UID, "en")
    out = renter.start(code)
    assert any("expired" in (e["text"] or "") for e in out), [e["text"] for e in out]
    assert draft_of(UID) is None or not draft_of(UID).get("parsed_fields", {}).get("kho_mhand")


def test_expired_code_says_gone(world):
    code = _page_with(world, ["tg:bbbbbbbbbbbb"])
    world.clock.t += 8 * 86400
    renter = Renter(world, UID, "vi")
    out = renter.start("m_" + code)
    assert any("hết hạn" in (e["text"] or "") for e in out), [e["text"] for e in out]


def test_open_request_asks_then_attaches_to_the_shortlist(world):
    renter = Renter(world, UID, "en")
    rid = _make_request(world, renter)
    code = _page_with(world, ["tg:bbbbbbbbbbbb", "tg:cccccccccccc"])
    renter.start("m_" + code)
    bubble = renter.newest_with("rb:mp:")
    assert bubble is not None, "an open request: ask before attaching"
    assert NAMES_A in bubble.text and "2" in bubble.text
    assert _shortlist(world) == [], "nothing is attached before the tap"
    renter.tap(bubble, f"rb:mp:{code}")
    assert _shortlist(world) == [{"request_id": rid, "broker_id": A, "listing_id": "tg:bbbbbbbbbbbb"},
                                 {"request_id": rid, "broker_id": A, "listing_id": "tg:cccccccccccc"}]
    events = world.q("SELECT kind, detail FROM pair_events WHERE request_id=? AND kind='home_picked'", rid)
    assert len(events) == 2 and all(json.loads(e["detail"]).get("via") == "broker_page" for e in events), events
    renter.tap(bubble, f"rb:mp:{code}")
    assert len(_shortlist(world)) == 2, "a second tap adds nothing"


def test_no_request_makes_a_prefilled_draft_and_attaches_on_send(world):
    code = _page_with(world, ["tg:bbbbbbbbbbbb"])
    renter = Renter(world, UID, "en")
    renter.start("m_" + code)
    draft = draft_of(UID)
    assert draft and draft["parsed_fields"].get("kho_mhand") == code, draft
    assert draft["parsed_fields"].get("max_price") and "kho_home" not in draft["parsed_fields"]
    first = renter.newest_with("rb:mi:")
    assert first is not None and NAMES_A in first.text, "the draft opens on the move-in question and names the page owner"
    renter.tap(first, next(d for d in datas(first) if d.endswith(":next")))
    asked = renter.newest_with("rb:fr:")      # RBOTFREE 14/12: the last question "anything else?"; skip it
    assert asked is not None
    renter.tap(asked, next(d for d in datas(asked) if d.endswith(":skip")))
    bubble = renter.newest_with("rb:ok:")
    assert bubble is not None, "budget, bedrooms and area come from the home: move-in, free question, then the confirm card"
    renter.tap(bubble, next(d for d in datas(bubble) if d.startswith("rb:ok:")))
    rids = open_requests(world)
    assert len(rids) == 1
    assert _shortlist(world) == [{"request_id": rids[0], "broker_id": A, "listing_id": "tg:bbbbbbbbbbbb"}]
    req = world.q("SELECT parsed_fields FROM renter_requests WHERE id=?", rids[0])[0]
    assert "kho_mhand" not in (req["parsed_fields"] or ""), "draft-only key never reaches the request"


@pytest.mark.parametrize("lang", LANGS)
def test_texts_exist_in_every_language(lang):
    text = prod("renter.renter_text")
    for kind, slots in (("mhand_gone", {}), ("mhand_has_request", {"n": 2, "broker": "X", "homes": "h"}),
                        ("mhand_btn_attach", {}), ("mhand_attached", {"n": 2}),
                        ("mhand_intro", {"n": 2, "broker": "X", "homes": "h", "send": "S"})):
        assert text.get(kind, lang, **slots).strip()


from kho_public_harness import NAMES as _NAMES  # noqa: E402

NAMES_A = _NAMES[A]
