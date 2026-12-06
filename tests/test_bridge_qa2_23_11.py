"""ACCEPTANCE (BRIDGEQA lượt 2, docs/design/bridge-qa-spec-2026-11-23.md mục 3–5) — Codex không sửa.

Khanh 23/11: mức mặc định của môi giới tự điền + ghi rõ trên thẻ (mọi đường nhận tin), đặt ở
Cài đặt (web API) + bot hỏi một lần sau câu trả lời đầu; cầu chờ gom thông minh; bản sao
Telegram gửi im lặng khi phiên cầu mở.
"""
import json
import os
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import pytest

import db
import bridge_save
from core import config
from db import whatsapp as wam
from db import zalo as zdb

ROOT = Path(__file__).resolve().parent.parent
PHOTO_DIR = Path(os.environ.get("E2E_RID_PHOTOS", r"D:\TrueNest\TrueNestAssistant\photos"))
UID = 7_230_022
FOUR = ("deposit_months", "min_lease_months", "pet_policy", "available_from")
ASK_TEXTS = ("Cọc bao nhiêu tháng", "Thuê tối thiểu bao nhiêu tháng",
             "chính sách thú cưng", "Ngày nào căn trống")


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "qa2.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_qa2", "Anh Mac Dinh")
    db.update_broker(UID, pronoun="anh", phone="0905123457", display_name="Anh Định")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(UID, "premium", days=0)
    return UID


def _ld():
    from db import listing_defaults
    return listing_defaults


def _all_four(ld):
    pet = [v for v, _ in ld.choices("pet_policy") if v == "not_allowed"] or \
          [ld.choices("pet_policy")[0][0]]
    return {"deposit_months": "1", "min_lease_months": "6", "pet_policy": pet[0],
            "available_from": "now"}


# ------------------------------------------------------------ M1 một nguồn lựa chọn

def test_four_fields_and_their_choices_are_the_bot_keyboard_source(broker, monkeypatch):
    ld = _ld()
    assert tuple(ld.FIELDS) == FOUR
    assert [v for v, _ in ld.choices("deposit_months")] == ["0", "1", "2", "3"]
    assert [v for v, _ in ld.choices("min_lease_months")] == ["1", "3", "6", "12"]
    assert [v for v, _ in ld.choices("available_from")] == ["now"]
    from listings.listing_codes import options
    assert [v for v, _ in ld.choices("pet_policy")] == [x["code"] for x in options("pet_policy")]
    from intake import feat_intake
    bot_map = feat_intake._missing_choices()
    for f in FOUR:
        assert [tuple(x) for x in bot_map[f]] == [tuple(x) for x in ld.choices(f)], f
    # bàn phím của bot ĐỌC từ nguồn chung, không giữ bản chép
    real = ld.choices
    monkeypatch.setattr(ld, "choices", lambda f: [("9", "Cọc chín tháng")] if f == "deposit_months"
                        else real(f))
    assert [tuple(x) for x in feat_intake._missing_choices()["deposit_months"]] == [("9", "Cọc chín tháng")]


# ------------------------------------------------------------ M2 lưu

def test_set_get_clear_and_refusals_write_nothing(broker):
    ld = _ld()
    assert ld.get_defaults(broker) == {}
    ld.set_default(broker, "deposit_months", "1")
    ld.set_default(broker, "min_lease_months", "6")
    ld.set_default(broker, "deposit_months", "2")                 # ghi đè, không nhân đôi
    assert ld.get_defaults(broker) == {"deposit_months": "2", "min_lease_months": "6"}
    with pytest.raises(db.FieldError) as e:
        ld.set_default(broker, "price_vnd", "5000000")
    assert (e.value.field, e.value.reason) == ("price_vnd", "bad_field")
    with pytest.raises(db.FieldError) as e:
        ld.set_default(broker, "deposit_months", "7")
    assert (e.value.field, e.value.reason) == ("deposit_months", "bad_value")
    assert ld.get_defaults(broker) == {"deposit_months": "2", "min_lease_months": "6"}
    ld.clear_default(broker, "deposit_months")
    assert ld.get_defaults(broker) == {"min_lease_months": "6"}
    assert ld.get_defaults(999_999) == {}                          # môi giới khác không thấy


# ------------------------------------------------------------ M3 điền khi đăng

def test_apply_fills_only_empty_fields_and_never_overwrites_the_post(broker):
    ld = _ld()
    parsed = {"price_vnd": 9_000_000, "deposit_months": 2}
    assert ld.apply_defaults(broker, parsed) == []                  # chưa đặt gì
    assert parsed == {"price_vnd": 9_000_000, "deposit_months": 2} or \
        parsed.get("defaulted_fields") in ([], None)
    for f, v in _all_four(ld).items():
        ld.set_default(broker, f, v)
    filled = ld.apply_defaults(broker, parsed)
    assert sorted(filled) == sorted(["min_lease_months", "pet_policy", "available_from"])
    assert parsed["deposit_months"] == 2                            # tin ghi 2 -> giữ 2
    assert str(int(float(parsed["min_lease_months"]))) == "6"
    assert parsed["defaulted_fields"] == filled
    again = dict(parsed)
    assert ld.apply_defaults(broker, again) == [] or again["min_lease_months"] == parsed["min_lease_months"]


# ------------------------------------------------------------ M5 hỏi một lần

def test_offer_after_answer_once_per_field_and_never_when_default_exists(broker):
    ld = _ld()
    o = ld.offer_after_answer(broker, "deposit_months", "1")
    assert o and "mặc định" in o["text"] and "Cọc 1 tháng" in o["text"]
    datas = [d for _, d in o["options"]]
    assert datas == ["ldef:set:deposit_months:1", "ldef:no:deposit_months", "ldef:stop:deposit_months"]
    assert ld.offer_after_answer(broker, "deposit_months", "2") is None      # đã hỏi rồi
    assert ld.offer_after_answer(broker, "bedrooms", "2") is None            # ngoài 4 trường
    ld.set_default(broker, "min_lease_months", "6")
    assert ld.offer_after_answer(broker, "min_lease_months", "12") is None   # đã có mặc định
    assert ld.offer_after_answer(broker, "pet_policy",
                                 ld.choices("pet_policy")[0][0]) is not None


# ------------------------------------------------------------ M6 web API + bot = web

def _api(method, path, body=None, uid=UID):
    from webapp import server
    for route in server.ROUTES:
        params = route.match(method, path)
        if params is not None:
            assert not route.public
            data, code = route.fn(server.Req(uid, params, {}, body))[:2]
            return code, data
    raise AssertionError(f"no route {method} {path}")


def test_web_api_reads_and_writes_the_same_defaults(broker):
    ld = _ld()
    code, data = _api("GET", "/api/listing-defaults")
    assert code == 200 and [x["field"] for x in data["fields"]] == list(FOUR)
    assert all(x["value"] is None and x["choices"] and x["label"] for x in data["fields"])
    assert _api("PUT", "/api/listing-defaults", {"field": "deposit_months", "value": "1"}) == (200, {"ok": True})
    assert ld.get_defaults(broker) == {"deposit_months": "1"}
    code, data = _api("PUT", "/api/listing-defaults", {"field": "deposit_months", "value": "9"})
    assert code == 400 and data["error"] == "bad_field" and data["reason"] == "bad_value"
    code, data = _api("PUT", "/api/listing-defaults", {"field": "broker_id", "value": "1"})
    assert code == 400 and data["reason"] == "bad_field"
    assert _api("PUT", "/api/listing-defaults", {"field": "deposit_months", "value": None})[0] == 200
    assert ld.get_defaults(broker) == {}
    ld.set_default(broker, "min_lease_months", "12")
    got = {x["field"]: x["value"] for x in _api("GET", "/api/listing-defaults")[1]["fields"]}
    assert got["min_lease_months"] == "12"


def _driver(spec):
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridge_bot_driver.py"),
                          config.DB_PATH, json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.stdout[-2000:], out.stderr[-4000:])
    return json.loads(line[-1][len("BRJSON "):])


def test_bot_macdinh_command_sets_what_the_web_reads(broker):
    res = _driver({"broker": broker, "script": [
        {"cmd": "/macdinh"}, {"tap": "ldef:set:deposit_months:2"}]})
    shown = "\n".join(res["texts"][0])
    assert "Cọc" in shown and "Thuê tối thiểu" in shown, shown
    got = {x["field"]: x["value"] for x in _api("GET", "/api/listing-defaults")[1]["fields"]}
    assert got["deposit_months"] == "2", res["texts"]
    _api("PUT", "/api/listing-defaults", {"field": "min_lease_months", "value": "3"})
    res = _driver({"broker": broker, "script": [{"cmd": "/macdinh"}, {"tap": "ldef:clear:deposit_months"}]})
    assert "Thuê tối thiểu 3 tháng" in "\n".join(res["texts"][0]), res["texts"][0]
    assert _ld().get_defaults(broker) == {"min_lease_months": "3"}


# ------------------------------------------------------------ M3 M4 S1 qua bot thật

def _rid_without_deposit():
    rows = json.loads((ROOT / "tests" / "data" / "fixpack_rid50.json").read_text(encoding="utf-8"))
    if not PHOTO_DIR.is_dir():
        pytest.skip("khong co anh RID")
    ph = sorted(p for p in PHOTO_DIR.glob("*.jpg") if not p.name.endswith(".thumb.jpg"))[:2]
    batch = _py_batcher()
    for r in rows:
        low = r["text"].lower()
        b = batch.Batch(batch_id=1, sender="s", texts=[r["text"]])
        # tin MỘT căn có giá (tin nhiều căn làm bot hỏi "đăng căn nào" trước thẻ)
        if (not b.is_multi and "price_vnd" in b.parsed
                and not any(w in low for w in ("cọc", "coc", "deposit", "đặt trước"))):
            return r["text"], ph
    pytest.skip("khong co tin RID thieu coc")


def _run(uid, photos, answers):
    return _driver({"broker": uid, "photos": [str(p) for p in photos], "answers": answers,
                    "channel": "whatsapp"})


def test_defaults_fill_the_card_say_so_and_are_never_asked(broker):
    ld = _ld()
    for f, v in _all_four(ld).items():
        ld.set_default(broker, f, v)
    text, photos = _rid_without_deposit()
    assert bridge_save.forward_to_bot(broker, text, [p.read_bytes() for p in photos], "whatsapp")["ok"]
    res = _run(broker, photos, [{"pick_label": "lưu tin"}])
    relay = res["relay"]
    # M8: phiên cầu mở -> không đẩy sang form mini app; trường còn thiếu được hỏi bằng câu có lựa chọn
    assert not any("Mở form bổ sung" in (r["text"] or "") for r in relay), [r["text"][:80] for r in relay]
    after_save = [r for r in relay if r["id"] > max(x["id"] for x in relay
                                                    if any(o["data"].startswith("cfm:save:")
                                                           for o in x["options"]))]
    asked_after = [r for r in after_save if r["options"] and any(
        q in (r["text"] or "") for q in ("quận/khu vực nào", "mấy phòng ngủ", "mấy phòng tắm",
                                         "Loại hình căn", "Nội thất căn", "Giá thuê bao nhiêu"))]
    assert asked_after, [r["text"][:80] for r in after_save]
    card = [r for r in relay if any(o["data"].startswith("cfm:save:") for o in r["options"])]
    assert card, [r["text"][:60] for r in relay]
    # DEFAULTS1 L5 (spec docs/specs/defaults1-2026-11-29.md): "(mặc định)" on the field's own line replaces
    # the old last line "Điền theo mặc định: Cọc 1 tháng"
    assert "💵 Cọc: 1 tháng (mặc định)" in card[0]["text"], card[0]["text"]
    asked = [r["text"] for r in relay if any(q.lower() in (r["text"] or "").lower() for q in ASK_TEXTS)]
    assert asked == [], asked
    from contextlib import closing as _c
    with _c(db.core.connect()) as c:
        row = c.execute("SELECT parsed FROM tg_listings WHERE broker_id = ? ORDER BY created_at DESC",
                        (broker,)).fetchone()
    parsed = json.loads(row[0])
    assert str(int(float(parsed["deposit_months"]))) == "1"
    assert "deposit_months" in parsed.get("defaulted_fields", [])
    # S1: phiên cầu mở -> mọi tin gửi Telegram của môi giới đều im lặng
    sends = [c for c in res["calls"] if c["m"] in ("sendMessage", "sendPhoto", "sendMediaGroup")
             and str(c["p"].get("chat_id")) == str(broker)]
    assert sends
    loud = [c["p"].get("text", c["m"])[:50] for c in sends
            if c["p"].get("disable_notification") not in (True, "true", "True")]
    assert loud == [], loud


def test_first_answer_offers_default_once_and_the_number_saves_it(broker):
    text, photos = _rid_without_deposit()
    bridge_save.forward_to_bot(broker, text, [p.read_bytes() for p in photos], "whatsapp")
    res = _run(broker, photos, [
        {"pick_any": ["lưu tin", "Cọc 1 tháng", "Thuê tối thiểu 6 tháng", "Trống ngay",
                      "Đầy đủ", "1PN", "Căn hộ"], "until": "làm mặc định", "max": 12},
        {"pick_label": "Dùng làm mặc định"}])
    assert res["steps"][0]["reached"], res["steps"][0]
    offers = [r for r in res["relay"] if "làm mặc định" in (r["text"] or "")]
    assert len(offers) >= 1
    assert res["steps"][1]["result"]["kind"] == "callback", res["steps"][1]
    saved = _ld().get_defaults(broker)
    assert len(saved) == 1 and set(saved) <= set(FOUR), saved


# ------------------------------------------------------------ G1 chờ gom thông minh

def _py_batcher():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        import importlib
        return importlib.import_module("batch")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


TEXT_PRICE = "Cho thuê căn hộ 2PN Sơn Trà giá 12 triệu/tháng, liên hệ 0905123456"


def _py_run(events, ticks):
    batch = _py_batcher()
    clock = {"t": 0.0}
    b = batch.Batcher(now=lambda: clock["t"])
    assert b.quick_close == 8.0 and b.silence == 15.0
    out = []
    for at, kind, val in events:
        clock["t"] = at
        ev = batch.Event(sender="s", kind=kind, msg_id=f"m{at}",
                         **({"body": val} if kind == "text" else {"photo_id": val}))
        out += [(at, a[0], a[1].reason) for a in b.on_event(ev) if len(a) > 1 and hasattr(a[1], "reason")]
    for at in ticks:
        clock["t"] = at
        out += [(at, a[0], a[1].reason) for a in b.tick() if len(a) > 1 and hasattr(a[1], "reason")]
    return out


def test_python_batch_closes_8s_after_photo_plus_priced_text_else_waits_15s():
    # ảnh trước, chữ có giá sau 8 s -> một đợt, đóng 8 s sau tin cuối (QCLOSE8, Khanh 28/11)
    got = _py_run([(0, "image", "p1"), (8, "text", TEXT_PRICE)], [15.9, 16.1, 30])
    assert got == [(16.1, "flush", "complete")], got
    # chỉ có ảnh -> 15 s
    assert _py_run([(0, "image", "p1")], [3.5, 14.9, 15.1]) == [(15.1, "flush", "silence")]
    # chỉ có chữ có giá -> 15 s (ảnh thường tới sau)
    assert _py_run([(0, "text", TEXT_PRICE)], [3.5, 14.9, 15.1]) == [(15.1, "flush", "silence")]
    # ảnh + chữ KHÔNG có giá -> 15 s
    assert _py_run([(0, "image", "p1"), (1, "text", "Căn này đẹp lắm anh ơi, view biển Mỹ Khê")],
                   [4.5, 15.9, 16.1])[-1][2] == "silence"


def test_zalo_batch_gives_the_same_closes():
    js = r"""
const { Batcher } = require(%s);
function run(events, ticks) {
  let t = 0; const b = new Batcher({ now: () => t }); const out = [];
  if (b.quickClose !== 8.0 || b.silence !== 15.0) out.push(["bad-defaults"]);
  for (const [at, kind, val] of events) {
    t = at;
    const ev = kind === "text" ? { sender: "s", kind, body: val, msg_id: "m" + at }
                               : { sender: "s", kind, photo_id: val, msg_id: "m" + at };
    for (const a of b.onEvent(ev)) if (a[1] && a[1].reason !== undefined) out.push([at, a[0], a[1].reason]);
  }
  for (const at of ticks) { t = at; for (const a of b.tick()) if (a[1] && a[1].reason !== undefined) out.push([at, a[0], a[1].reason]); }
  return out;
}
const P = %s;
console.log(JSON.stringify([
  run([[0, "image", "p1"], [8, "text", P]], [15.9, 16.1, 30]),
  run([[0, "image", "p1"]], [3.5, 14.9, 15.1]),
  run([[0, "text", P]], [3.5, 14.9, 15.1]),
]));
""" % (json.dumps(str(ROOT / "zalo_bridge" / "batch.js")), json.dumps(TEXT_PRICE))
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    assert got == [[[16.1, "flush", "complete"]], [[15.1, "flush", "silence"]],
                   [[15.1, "flush", "silence"]]], got
