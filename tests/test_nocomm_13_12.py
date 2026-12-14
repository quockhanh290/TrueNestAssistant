"""NOCOMM 13/12 (Khanh «Bỏ hỏi hoa hồng đi»): with the fee on rent (TRUENEST_FEE_ON_RENT on) the bot's deal flow never
asks the commission. TrueNest renter + priced home: lease months (B2) -> saved -> N4 + fee text. TrueNest renter + home
with no listed rent while the fee is charged: the rent is asked in the chat (B1 «(vd: 17tr)»), then B2, then saved;
«bỏ qua» on that required rent saves nothing (N7). Own client from the status prompt: «Ghi nhận giao dịch cho khách
này?» first. Switch off: the old commission step, word for word. API and mini app: the commission is optional while on.
Bảng câu: side-session-notes nocomm-cau-chu-13-12.md (N1..N18, M1..M12)."""
import asyncio
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))

import db  # noqa: E402
from deal30_harness import BANK, OWNER, fee_on, h, setting, truenest_renter  # noqa: E402,F401

M = 1_000_000
COMMISSION_WORDS = ("Hoa hồng giao dịch này bao nhiêu", "hoa hồng")


def _cbs(entries):
    out = []
    for e in entries:
        for row in getattr(e.get("markup"), "inline_keyboard", None) or []:
            out += [b.callback_data for b in row if getattr(b, "callback_data", None)]
    return out


def _texts(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def _deals(client_id):
    import sqlite3
    from contextlib import closing
    from core import config
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        ids = [r[0] for r in conn.execute("SELECT id FROM deals WHERE broker_id=? AND client_id=?", (OWNER, client_id))]
    return [db.get_deal(i) for i in ids]


def _no_commission_words(text):
    low = text.lower()
    return not any(w.lower() in low for w in COMMISSION_WORDS)


@pytest.fixture
def on(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    return h


def test_on_priced_home_asks_months_only_then_saves_with_fee(on):
    h = on
    lid = h.listing(building_name="Toà Mới", price_vnd=9_500_000)
    r = truenest_renter(h, [lid])
    asked = h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    text = _texts(asked)
    assert text.startswith("Ghi giao dịch 🎉\n👤 Hoa Renter — 🏠 "), text
    assert "Thời hạn thuê bao nhiêu tháng ạ? Chọn nhanh hoặc gõ số tháng." in text, text
    assert _no_commission_words(text), text
    assert {"deal:lm:3", "deal:lm:12", "deal:lm:skip"} <= set(_cbs(asked)), _cbs(asked)
    assert _deals(r["client_id"]) == []
    out = h.tap(OWNER, "deal:lm:12")
    [deal] = _deals(r["client_id"])
    assert deal["commission_vnd"] is None and deal["lease_months"] == 12
    assert deal["fee_basis"] == "rent" and deal["fee_vnd"] == 2_300_000, deal      # 25% x 9,5tr, max 25% -> 2,3tr
    said = _texts(out)
    assert "Đã lưu giao dịch Hoa Renter 🎉" in said, said                              # N4
    assert "2,3tr" in said and BANK in said and "25% một tháng tiền nhà" in said, said
    assert "Đã lưu giao dịch Hoa Renter:" not in said


def test_on_unpriced_home_asks_rent_in_chat_then_months_then_saves(on):
    h = on
    lid = h.listing(building_name="Toà Không Giá", price_vnd=None)
    r = truenest_renter(h, [lid])
    asked = h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    text = _texts(asked)
    assert "Nhập tiền nhà mỗi tháng để tính phí giới thiệu. (vd: 17tr)" in text, text       # N2 = B1 + ví dụ
    assert _no_commission_words(text) and not any(c.startswith("deal:lm:") for c in _cbs(asked))
    assert not any(getattr(b, "web_app", None) for e in asked
                   for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row), "không đẩy sang app"
    bad = h.text(OWNER, "300tr")
    assert "Giá trị này ngoài khoảng cho phép: 1 triệu đến 200 triệu/tháng." in _texts(bad), _texts(bad)
    months = h.text(OWNER, "12tr")
    assert "Thời hạn thuê bao nhiêu tháng" in _texts(months) and "deal:lm:3" in _cbs(months)
    assert _deals(r["client_id"]) == []
    out = h.tap(OWNER, "deal:lm:3")
    [deal] = _deals(r["client_id"])
    assert deal["commission_vnd"] is None and deal["rent_price_vnd"] == 12 * M and deal["lease_months"] == 3
    assert deal["fee_base_vnd"] == 12 * M and deal["fee_vnd"] == 700_000, deal      # FEEMONTH: 25% x 12tr x 3/12 = 750k, làm tròn xuống
    assert "Đã lưu giao dịch Hoa Renter 🎉" in _texts(out) and "700k" in _texts(out)


def test_on_skip_on_required_rent_saves_nothing(on):
    h = on
    lid = h.listing(building_name="Toà Không Giá", price_vnd=None)
    r = truenest_renter(h, [lid])
    h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    out = h.text(OWNER, "bỏ qua")
    assert "Em tạm gác bước ghi giao dịch nhé — khi nào cần thì vào 💰 Hoa hồng ạ." in _texts(out)   # N7
    assert _deals(r["client_id"]) == [] and "adding_deal" not in h.ctx(OWNER).user_data


def test_on_own_client_status_prompt_asks_first(on):
    from broker_clients import feat_deals
    h = on
    lid = h.listing(building_name="Toà Riêng", price_vnd=9_500_000)
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    db.record_client_choice(cid, lid, broker_id=OWNER)
    cursor = len(h.outbox)
    asyncio.run(feat_deals.prompt_commission_for_client(OWNER, cid, h.ctx(OWNER), "rented"))
    asked = h.outbox[cursor:]
    text = _texts(asked)
    assert "Ghi nhận giao dịch cho khách này?" in text and _no_commission_words(text), text
    assert {"deal:save_auto", "deal:skip_auto"} <= set(_cbs(asked)), _cbs(asked)
    assert _deals(cid) == []
    out = h.tap(OWNER, "deal:save_auto")
    [deal] = _deals(cid)
    assert deal["commission_vnd"] is None and deal["source"] == "own"
    assert "Đã lưu giao dịch Khách Riêng 🎉" in _texts(out), _texts(out)


def test_on_own_client_from_picker_saves_without_question(on):
    h = on
    lid = h.listing(building_name="Toà Riêng", price_vnd=9_500_000)
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    out = h.tap(OWNER, f"deal:pick:{cid}:{lid}")
    [deal] = _deals(cid)
    assert deal["commission_vnd"] is None
    assert "Đã lưu giao dịch Khách Riêng 🎉" in _texts(out) and _no_commission_words(
        _texts(out).replace("💰 Hoa hồng", "")), _texts(out)


def test_off_still_asks_commission_word_for_word(h):
    setting("TRUENEST_FEE_ON_RENT", False)
    fee_on(rate=0.25)
    lid = h.listing(building_name="Toà Cũ", price_vnd=9_500_000)
    r = truenest_renter(h, [lid])
    asked = h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    assert _texts(asked).startswith("Hoa hồng giao dịch này bao nhiêu ạ? 🎉\n"), _texts(asked)
    out = h.text(OWNER, "10tr")
    [deal] = _deals(r["client_id"])
    assert deal["commission_vnd"] == 10 * M
    assert "Đã lưu giao dịch Hoa Renter: hoa hồng" in _texts(out)
    with pytest.raises(db.FieldError):
        from listings import write_core
        write_core.record_deal(OWNER, client_id=r["client_id"], listing_id=lid, commission_vnd=None)


def test_api_on_without_commission_is_201_off_is_400(on):
    h = on
    lid = h.listing(building_name="Toà API", price_vnd=9_500_000)
    cid = db.create_client(OWNER, name="Khách API", phone="0911222444", status="new")
    status, body = h.web("POST", "/api/deals", {"client_id": cid, "listing_id": lid, "rent_price_vnd": 9_500_000})
    assert status == 201, body
    assert body["commission_vnd"] is None and body["rent_vnd"] == 9_500_000, body
    setting("TRUENEST_FEE_ON_RENT", False)
    cid2 = db.create_client(OWNER, name="Khách API 2", phone="0911222555", status="new")
    status, body = h.web("POST", "/api/deals", {"client_id": cid2})
    assert status == 400 and body.get("field") == "commission_amount", body


def _pilot_unpriced(h):
    from db import gate
    from deal30_harness import ADMIN
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    lid = h.listing(building_name="Toà Thử", price_vnd=None)
    return lid, truenest_renter(h, [lid])


def test_q3_trial_asks_rent_in_chat(on):
    """Khanh «Có hỏi đi»: the free trial asks the rent too (B1), with the months step's own «Bỏ qua» button."""
    h = on
    lid, r = _pilot_unpriced(h)
    asked = h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    assert "Nhập tiền nhà mỗi tháng để tính phí giới thiệu. (vd: 17tr)" in _texts(asked), _texts(asked)
    assert "deal:rent_skip" in _cbs(asked)
    months = h.text(OWNER, "12tr")
    assert "Thời hạn thuê bao nhiêu tháng" in _texts(months)
    h.tap(OWNER, "deal:lm:12")
    [deal] = _deals(r["client_id"])
    assert deal["rent_price_vnd"] == 12 * M and deal["fee_reason"] == "pilot" and deal["fee_shadow_vnd"] > 0, deal


def test_q3_trial_typed_skip_still_saves_then_asks_months(on):
    h = on
    lid, r = _pilot_unpriced(h)
    h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    out = h.text(OWNER, "bỏ qua")
    assert "Thời hạn thuê bao nhiêu tháng" in _texts(out) and "tạm gác" not in _texts(out), _texts(out)
    assert _deals(r["client_id"]) == []
    h.tap(OWNER, "deal:lm:12")
    [deal] = _deals(r["client_id"])
    assert deal["rent_price_vnd"] is None and deal["lease_months"] == 12 and deal["fee_reason"] == "pilot", deal


def test_q3_trial_skip_button_also_keeps_deal(on):
    h = on
    lid, r = _pilot_unpriced(h)
    h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    out = h.tap(OWNER, "deal:rent_skip")
    assert "Thời hạn thuê bao nhiêu tháng" in _texts(out), _texts(out)
    h.tap(OWNER, "deal:lm:skip")
    assert len(_deals(r["client_id"])) == 1


def test_q3_charged_skip_still_saves_nothing(on):
    h = on
    lid = h.listing(building_name="Toà Thu Phí", price_vnd=None)
    r = truenest_renter(h, [lid])
    asked = h.tap(OWNER, f"deal:pick:{r['client_id']}:{lid}")
    assert "Nhập tiền nhà mỗi tháng" in _texts(asked) and "deal:rent_skip" not in _cbs(asked)
    out = h.text(OWNER, "bỏ qua")
    assert "Em tạm gác bước ghi giao dịch nhé" in _texts(out)
    assert _deals(r["client_id"]) == []


def test_q3_api_trial_without_rent_is_201_charged_is_400(on):
    h = on
    lid, r = _pilot_unpriced(h)
    status, body = h.web("POST", "/api/deals", {"client_id": r["client_id"], "listing_id": lid})
    assert status == 201, body
    from db import gate
    from deal30_harness import ADMIN
    gate.set_pilot_mode(ADMIN, False)
    lid2 = h.listing(building_name="Toà Thu Phí 2", price_vnd=None)
    r2 = truenest_renter(h, [lid2])
    status, body = h.web("POST", "/api/deals", {"client_id": r2["client_id"], "listing_id": lid2})
    assert status == 400 and body.get("field") == "rent_price_vnd", body


# ---------------------------------------------------------------- mini app v3: ô hoa hồng không bắt buộc khi BẬT
def _v3():
    import _layout  # noqa: F401
    import test_v3_n4a as n4a
    return n4a


def test_miniapp_commission_optional_when_on_required_when_off(tmp_path):
    n4a = _v3()
    import shutil
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    on = n4a.merged(n4a.R7, {"GET /api/terms": {"numbers": {"on_rent": True, "short_months": 6}}})
    r = n4a.v3(tmp_path, n4a.F7_PATH, replies=on, steps=[{"press": "main"}])
    row = [n for n in n4a.tree(r["html"]).nodes if n.attrs.get("data-row") == "commission_amount"]
    assert row, "thiếu ô hoa hồng (Khanh: giữ ô)"
    t = n4a.text_of(r["html"])
    assert "Hoa hồng nhận được" in t and "không bắt buộc" in t, t[:800]
    posts = [w[2] for w in n4a.writes_to(r, "POST", "/api/deals")]
    assert len(posts) == 1 and "commission_amount" not in posts[0], posts
    off = n4a.v3(tmp_path, n4a.F7_PATH, replies=n4a.R7, steps=[{"press": "main"}])
    assert off["afters"][0]["errs"].get("commission_amount") == "Bắt buộc nhập", off["afters"][0]
    assert n4a.writes_to(off, "POST", "/api/deals") == []
