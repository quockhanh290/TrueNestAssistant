"""LDEFSKIP 06/12: lời mời đặt mặc định có nút «Không hỏi nữa», câu «Không» nêu tên trường,
chạy đúng qua cầu Zalo/WA; thẻ <b> không lọt ra chữ."""
import asyncio
from types import SimpleNamespace

import pytest

import db
from core import config

UID = 7_061_201


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "ldefskip.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "ldefskip", "Anh Skip")
    return UID


def _ld():
    from db import listing_defaults
    return listing_defaults


def _tap(data, ud):
    from intake import feat_intake
    sent, edited = [], []

    async def _noop(*a, **k):
        return None

    async def _edit(text, **kw):
        edited.append(text)

    async def _reply(text, **kw):
        sent.append((text, kw))

    q = SimpleNamespace(from_user=SimpleNamespace(id=UID), data=data, answer=_noop,
                        edit_message_text=_edit, message=SimpleNamespace(reply_text=_reply))
    asyncio.run(feat_intake.ldef_cb(SimpleNamespace(callback_query=q), SimpleNamespace(user_data=ud)))
    return edited, sent


def test_offer_has_three_buttons(broker):
    o = _ld().offer_after_answer(broker, "deposit_months", "1")
    assert [d for _, d in o["options"]] == [
        "ldef:set:deposit_months:1", "ldef:no:deposit_months", "ldef:stop:deposit_months"]
    assert [lab for lab, _ in o["options"]][2] == "Không hỏi nữa"


def test_no_names_the_field_and_next_offer_follows(broker):
    ud = {"pending_default_offers": [("min_lease_months", "6")]}
    edited, sent = _tap("ldef:no:deposit_months", ud)
    assert "«Cọc»" in edited[0] and "/macdinh" in edited[0]
    assert len(sent) == 1 and "Thuê tối thiểu 6 tháng" in sent[0][0]
    # three fields -> three different sentences
    texts = {_tap(f"ldef:no:{f}", {})[0][0] for f in ("deposit_months", "pet_policy", "available_from")}
    assert len(texts) == 3


def test_stop_turns_off_held_and_future_offers_for_good(broker):
    ld = _ld()
    ud = {"pending_default_offers": [("min_lease_months", "6"), ("pet_policy", ld.choices("pet_policy")[0][0])]}
    edited, sent = _tap("ldef:stop:deposit_months", ud)
    assert edited == [ld.copy("said_stop")] and sent == []
    assert "pending_default_offers" not in ud
    assert ld.offers_disabled(broker)
    # fields never offered before are not offered either; the web form offer too
    assert ld.offer_after_answer(broker, "min_lease_months", "6") is None
    assert ld.offer_candidates(broker, [("pet_policy", ld.choices("pet_policy")[0][0])]) == []
    # /macdinh still sets a default
    ld.set_default(broker, "deposit_months", "2")
    assert ld.get_defaults(broker) == {"deposit_months": "2"}
    # other brokers are unaffected
    db.get_or_create_broker(UID + 1, "other", "Khac")
    assert ld.offer_after_answer(UID + 1, "deposit_months", "1") is not None


def test_bridge_turns_the_three_buttons_into_typed_numbers(broker):
    from intake import bridge_relay
    o = _ld().offer_after_answer(broker, "deposit_months", "1")
    rows = [[{"text": lab, "callback_data": d} for lab, d in o["options"]]]
    text, options = bridge_relay.relay_content({"text": o["text"], "reply_markup": {"inline_keyboard": rows}})
    assert [x["data"] for x in options] == [d for _, d in o["options"]]
    assert [x["label"] for x in options] == ["Dùng làm mặc định", "Không", "Không hỏi nữa"]
    out, _ = bridge_relay.build_bridge_text(text, options)
    assert "1️⃣ Dùng làm mặc định" in out and "3️⃣ Không hỏi nữa" in out, out


def test_bridge_answer_after_stop_text_is_relayed_plain(broker):
    from intake import bridge_relay
    out, _ = bridge_relay.build_bridge_text(_ld().copy("said_no", field="Cọc"), [])
    assert "«Cọc»" in out and "<" not in out


def test_save_message_with_bold_tip_is_sent_as_html_and_bridge_strips_tags():
    import inspect
    from core import hints
    from intake import bridge_relay, feat_intake
    tip = hints.tip_after_listing(1, pronoun="anh")
    assert "<b>" in tip                       # the tip does carry tags...
    src = inspect.getsource(feat_intake._try_final_submit_in_channel)
    assert 'parse_mode="HTML"' in src          # ...so the save message must go out as HTML
    msg = "Đã lưu ✅ (X)\n\n" + tip.removeprefix("✅ Đã lưu! ")
    out, _ = bridge_relay.build_bridge_text(msg, [])
    assert "<b>" not in out and "</b>" not in out and "Viết bài đăng" in out


# ---- end to end over the real bot driver (WhatsApp session): the typed number reaches ldef:stop
def test_driver_bridge_third_choice_stops_all_offers(tmp_path, monkeypatch):
    import bridge_save
    from db import whatsapp as wam
    from db import zalo as zdb
    import test_bridge_qa2_23_11 as qa
    path = str(tmp_path / "ldefskip_drv.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db(); zdb.init_zalo_tables(); wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "ldefskipdrv", "Anh Drv")
    db.update_broker(UID, pronoun="anh", phone="0905123457", display_name="Anh Drv")
    db.set_tier(UID, "premium", days=0)
    text, photos = qa._rid_without_deposit()
    bridge_save.forward_to_bot(UID, text, [p.read_bytes() for p in photos], "whatsapp")
    res = qa._run(UID, photos, [
        {"pick_any": ["lưu tin", "Cọc 1 tháng", "Thuê tối thiểu 6 tháng", "Trống ngay",
                      "Đầy đủ", "1PN", "Căn hộ"], "until": "làm mặc định", "max": 12},
        {"pick_label": "Không hỏi nữa"}])
    assert res["steps"][0]["reached"], res["steps"][0]
    offer = [r for r in res["relay"] if "làm mặc định" in (r["text"] or "")][0]
    assert "Không hỏi nữa" in offer["text"] and "<" not in offer["text"]
    assert res["steps"][1]["result"]["kind"] == "callback", res["steps"][1]
    assert _ld().offers_disabled(UID)
    assert not [r for r in res["relay"][offer["id"]:] if "làm mặc định cho các tin" in (r["text"] or "")
                and r["id"] > offer["id"]]
