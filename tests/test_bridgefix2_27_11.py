"""ACCEPTANCE BRIDGEFIX2 (Khanh 27/11 "Sửa cả 4 ngay", sau khi thử cầu Zalo bằng nick thật) — viết trước code,
người code không sửa tệp này.

Cơ chế đã đo (staging 27/11, ảnh .coord/zalo-test-27-11/):
1. Thẻ tóm tắt tới Zalo 3 lần, DB chỉ có 1 hàng bridge_relay_out. zalo_bridge/bridge.js gọi core.tick() mỗi 1 s
   (setInterval) mà tick không chặn chạy chồng; hàng đợi gửi (throttle.js) giãn 2 s giữa hai tin, nên khi thẻ đi
   sau một tin khác cùng giây, hai lượt tick sau đọc lại hàng thẻ (chưa markRelaySent) và gửi thêm 2 lần.
2. Trả lời chữ "6 tháng" cho câu "Thuê tối thiểu bao nhiêu tháng?" bị hỏi lại: feat_intake._handle_answer
   (min_lease_months/deposit_months) gọi parser.parse_deposit_lease, bộ này chỉ đọc khi có chữ khoá
   ("thuê tối thiểu 6 tháng", "cọc 2 tháng"), rồi lùi float("6 tháng") -> lỗi. Bot Telegram dính y hệt
   (cùng hàm); sửa trong đường chung, không viết luật riêng cho cầu.
3. Lưu xong, thẻ của bài chờ kế tiếp (_promote_next_confirming) gửi không reply_to -> bridge_relay rơi vào
   nhánh cuối quote_ref = latest_source = tin "4" môi giới vừa gõ. Phải quote bài gốc của chính bài đó
   (confirming_data["reply_to_message_id"] -> bridge_source của tin đó); bài không đến từ cầu thì không quote
   tin trả lời của môi giới.
4. Telegram nhận hai câu xin ảnh cho một bài từ cầu: câu giữ bài ("…Bài được giữ trong 5 ngày…", nút Hủy) và
   câu "Đã nhận tin, anh gửi ảnh trong 10 phút nhé." (feat_intake.py ~2980, gửi lên Telegram chỉ để relay bắt).
   Telegram chỉ còn MỘT câu, nói rõ cả hai mốc (10 phút tự ghép, giữ 5 ngày); Zalo vẫn nhận câu 10 phút
   như cũ (test_bridgefix_25_11 ghim chữ TEXT_WAIT) — ghi thẳng hàng cầu, không gửi lên Telegram.
Lệch bot = cầu "Gợi ý bổ sung sau"/"Dùng … làm mặc định?" không chép sang Zalo: đúng thiết kế BRIDGEFIX 25/11
(docs/design/bridgefix-2026-11-25.md dòng 7-8: Zalo chỉ thẻ, câu hỏi trường thiếu, Lưu) — không test.
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE_JS = ROOT / "zalo_bridge" / "core.js"


# ====================================================================== 1. Zalo: mỗi hàng relay gửi đúng 1 lần
SCRIPT = r'''
const { createCore } = require(process.argv[1]);
const failFirst = process.argv[2] === "fail";
let rows = [{ id: 1, recipient: "z1", text: "TIN_TRUOC" }, { id: 2, recipient: "z1", text: "THE_TOM_TAT" }];
const sent = [], release = [];
let failed = false;
const deps = {
  now: () => 1000000,
  send: (z, text) => {
    sent.push(text);
    if (failFirst && text === "THE_TOM_TAT" && !failed) { failed = true; return Promise.reject(new Error("mạng lỗi")); }
    return new Promise((res) => release.push(() => res({ message: { msgId: "m" + sent.length } })));
  },
  download: async () => null, dbCall: () => ({ ok: false }), forwardPost: async () => null,
  tgSend: () => {}, answerToBot: async () => ({ ok: false }),
  getRelayRows: async () => rows.slice(),
  markRelaySent: async (id) => { rows = rows.filter((r) => r.id !== id); },
  loadState: () => null, storeState: () => {},
};
const flush = () => new Promise((r) => setImmediate(r));
(async () => {
  const core = createCore(deps);
  const ticks = [];
  // setInterval 1 s bắn tick mới trong khi tick trước còn chờ hàng đợi gửi (giãn 2 s).
  for (let i = 0; i < 3; i++) { ticks.push(core.tick()); await flush(); await flush(); }
  for (let k = 0; k < 20; k++) {
    while (release.length) { release.shift()(); await flush(); await flush(); }
    await flush();
  }
  await Promise.all(ticks);
  // vài nhịp sau khi đã yên
  for (let i = 0; i < 3; i++) {
    const t = core.tick();
    for (let k = 0; k < 10; k++) { while (release.length) { release.shift()(); } await flush(); }
    await t;
  }
  console.log(JSON.stringify({ sent, left: rows.map((r) => r.id) }));
})();
'''


def _node(mode=""):
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    out = subprocess.run([node, "-e", SCRIPT, str(CORE_JS), mode], capture_output=True, text=True,
                         encoding="utf-8", timeout=60, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_1_overlapping_ticks_send_each_relay_row_once():
    got = _node()
    assert got["left"] == [], ("mọi hàng phải được đánh dấu đã gửi", got)
    assert got["sent"].count("TIN_TRUOC") == 1, ("tin trước gửi đúng 1 lần", got["sent"])
    assert got["sent"].count("THE_TOM_TAT") == 1, ("thẻ tóm tắt gửi đúng 1 lần (staging 27/11: 3 lần)", got["sent"])


def test_1_failed_send_is_still_retried_on_a_later_tick():
    got = _node("fail")
    assert got["left"] == [], ("gửi lỗi lần đầu thì nhịp sau gửi lại, cuối cùng hết hàng chờ", got)
    assert got["sent"].count("THE_TOM_TAT") == 2, ("đúng 1 lần lỗi + 1 lần gửi lại, không hơn", got["sent"])
    assert got["sent"].count("TIN_TRUOC") == 1, got["sent"]


# ====================================================================== 2. "6 tháng" khớp lựa chọn tháng
UID = 7_270_211
BASE = {"price_vnd": 7_500_000, "primary_phone": "0905123456", "district": "Sơn Trà",
        "bedrooms": 1, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-12-01", "pet_policy": "ask"}


class _Msg:
    def __init__(self, sink):
        self.sink = sink

    async def reply_text(self, text, *a, **k):
        self.sink.append(text)


class _Bot:
    def __init__(self, sink):
        self.sink = sink

    async def send_message(self, chat_id, text, *a, **k):
        self.sink.append(text)


@pytest.fixture
def broker_db(tmp_path, monkeypatch):
    from core import config
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "bf2.db"))
    db.init_db()
    db.get_or_create_broker(UID, "bf2", "BF2 Broker")
    db.update_broker(UID, pronoun="anh")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(UID, "premium", days=0)
    return db


def _typed(db, field, text):
    from intake import feat_intake
    parsed = dict(BASE)
    parsed.update({"min_lease_months": 6, "deposit_months": 1})
    parsed.pop(field, None)
    lid = db.create_listing(UID, parsed=parsed, photo_file_ids=["p"], status="pending_info")
    said = []
    update = SimpleNamespace(effective_user=SimpleNamespace(id=UID), effective_chat=SimpleNamespace(id=UID),
                             message=_Msg(said))
    ctx = SimpleNamespace(user_data={}, bot=_Bot(said))
    awaiting = {"listing_id": lid, "field": field, "remaining": []}
    asyncio.run(feat_intake._handle_answer(update, ctx, awaiting, text))
    return db.get_listing(lid)["parsed"].get(field), said


@pytest.mark.parametrize("text, want", [
    ("6 tháng", 6), ("6", 6), ("Thuê tối thiểu 6 tháng", 6), ("thuê tối thiểu 6 tháng", 6),
    ("12 tháng", 12), ("1 năm", 12), ("3 thang", 3),
])
def test_2_min_lease_typed_answer_reads_short_month_phrases(broker_db, text, want):
    value, said = _typed(broker_db, "min_lease_months", text)
    assert value is not None and float(value) == want, (text, value, said)
    assert not any("hợp lệ" in s for s in said), ("không được hỏi lại", said)


@pytest.mark.parametrize("text, want", [("2 tháng", 2), ("Cọc 2 tháng", 2), ("1", 1), ("cọc 1 tháng", 1)])
def test_2_deposit_typed_answer_reads_short_month_phrases(broker_db, text, want):
    value, said = _typed(broker_db, "deposit_months", text)
    assert value is not None and float(value) == want, (text, value, said)


@pytest.mark.parametrize("field, text", [("min_lease_months", "abc"), ("min_lease_months", "100 tháng"),
                                         ("deposit_months", "20 tháng"), ("min_lease_months", "0 tháng")])
def test_2_nonsense_or_out_of_range_still_asks_again(broker_db, field, text):
    value, said = _typed(broker_db, field, text)
    assert value is None, (text, value)
    assert any("hợp lệ" in s for s in said), said


# ====================================================================== 3 + 4: đường bot thật qua bridgefix_driver
STORY_UID = 7_250_011        # cùng môi giới với tests/bridgefix_driver.py (đọc UID từ spec)
PHOTO_DIR = Path(os.environ.get("E2E_RID_PHOTOS", r"D:\TrueNest\TrueNestAssistant\photos"))
TEXT_WAIT = "Đã nhận tin, anh gửi ảnh trong 10 phút nhé."
_COMPLETE = {"property_type": "apartment", "district": "Sơn Trà", "bedrooms": 1, "bathrooms": 1,
             "furnishing": "full", "available_from": "2026-12-01", "min_lease_months": 6,
             "deposit_months": 1, "pet_policy": "ask", "price_vnd": 15_000_000, "primary_phone": "0905123456"}


@pytest.fixture
def bridge_broker(tmp_path, monkeypatch):
    from core import config
    import db
    from db import bridge as B
    from db import whatsapp as wam
    from db import zalo as zdb
    path = str(tmp_path / "bf2story.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.delenv("BRIDGE_ZALO_STYLES", raising=False)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(STORY_UID, "cau_fix2", "Anh Cau Fix")
    db.update_broker(STORY_UID, pronoun="anh", phone="0905123456", display_name="Anh Fix")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(STORY_UID, "premium", days=0)
    B.open_session(STORY_UID, "zalo")
    return path


def _rid_texts():
    rows = json.loads((ROOT / "tests" / "data" / "fixpack_rid50.json").read_text(encoding="utf-8"))
    return [r["text"] for r in rows]


def _rid_photos(start, n):
    if not PHOTO_DIR.is_dir():
        pytest.skip("không có thư mục ảnh RID")
    files = sorted(p for p in PHOTO_DIR.glob("*.jpg") if not p.name.endswith(".thumb.jpg"))
    if len(files) < start + n:
        pytest.skip("thiếu ảnh RID")
    return [str(p) for p in files[start:start + n]]


def _story(path, photos, story):
    spec = {"broker": STORY_UID, "photos": photos, "channel": "zalo", "story": story}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridgefix_driver.py"), path, json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.returncode, out.stderr[-3000:])
    return json.loads(line[-1][len("BRJSON "):])


def _calls_in_step(res, i):
    marks = [k for k, c in enumerate(res["calls"]) if c["m"] == "_step"]
    hi = marks[i + 1] if i + 1 < len(marks) else len(res["calls"])
    return res["calls"][marks[i]:hi]


def _txt(call):
    p = call.get("p") or {}
    return str(p.get("text") or p.get("caption") or "")


def test_4_bridge_text_without_photo_gets_one_photo_request_on_telegram(bridge_broker):
    texts = _rid_texts()
    res = _story(bridge_broker, [], [
        {"forward": {"text": texts[1], "src_ref": "SRC_TEXT"}},
        {"quiet": 2.0}])
    calls = [c for c in res["calls"] if c["m"] in ("sendMessage", "editMessageText")]
    asks = [c for c in calls if "10 phút" in _txt(c) or "5 ngày" in _txt(c)]
    assert not any(_txt(c).strip() == TEXT_WAIT for c in calls), \
        ("câu 10 phút không được gửi riêng lên Telegram nữa", [_txt(c)[:60] for c in calls])
    final = asks[-1:] if asks else []
    assert len([c for c in asks if c["m"] == "sendMessage"]) <= 1, \
        ("Telegram chỉ một tin xin ảnh (sửa tin nhận bài thành câu giữ bài thì vẫn là một tin)",
         [_txt(c)[:60] for c in asks])
    assert final and "10 phút" in _txt(final[0]) and "5 ngày" in _txt(final[0]), \
        ("một câu nói rõ cả hai mốc 10 phút và 5 ngày", [_txt(c)[:120] for c in asks])
    assert "Hủy bài này" in json.dumps(final[0]["p"].get("reply_markup") or {}, ensure_ascii=False), \
        "vẫn giữ nút Hủy bài này"
    zalo = [r["text"] for r in res["relay"]]
    # Điều phối 27/11 chọn A (sau C1): Zalo nhận đúng một câu, là câu giữ bài; không còn câu 10 phút riêng.
    assert len(zalo) == 1 and zalo[0].startswith("Em đã giữ bài"), ("Zalo: đúng một câu giữ bài", zalo)
    assert "10 phút" in zalo[0] and "5 ngày" in zalo[0] and "Hủy bài này" in zalo[0], zalo[0]


def test_4_telegram_forward_keeps_the_old_kept_notice(bridge_broker):
    """Bài forward thẳng trên Telegram (không qua cầu) không đổi: không thêm câu 10 phút."""
    texts = _rid_texts()
    res = _story(bridge_broker, [], [{"tg_text": texts[1]}, {"quiet": 2.0}])
    calls = [c for c in res["calls"] if c["m"] in ("sendMessage", "editMessageText")]
    assert not any("10 phút" in _txt(c) for c in calls), [_txt(c)[:80] for c in calls]
    assert any("5 ngày" in _txt(c) for c in calls), [_txt(c)[:80] for c in calls]


def _card_rows(relay):
    return [r for r in relay if any(str(o.get("data") or "").startswith("cfm:save:") for o in r["options"])]


def test_3_next_card_after_save_quotes_its_own_post_not_the_brokers_reply(bridge_broker):
    texts = _rid_texts()
    pa, pb = _rid_photos(0, 2), _rid_photos(2, 2)
    res = _story(bridge_broker, pa + pb, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_A"}},
        {"wait_card": 20}, {"quiet": 1.5},
        {"fill": _COMPLETE},
        {"forward": {"text": texts[2], "photos": pb, "src_ref": "SRC_B"}},
        {"quiet": 4.0},
        {"mark_sent": 1},
        {"answer": {"text": "1", "quote": "card", "src_ref": "SRC_REPLY_1"}},
        {"quiet": 3.0}])
    relay = res["relay"]
    saved = [r for r in relay if r["text"].startswith("Đã lưu ✅")]
    assert len(saved) == 1, [r["text"][:40] for r in relay]
    after = [r for r in _card_rows(relay) if r["id"] > saved[0]["id"]]
    if not after:
        return      # không đẩy thẻ kế tiếp cũng đạt yêu cầu ("Nếu có đẩy…")
    assert all(r.get("quote_ref") != "SRC_REPLY_1" for r in after), \
        ("thẻ bài kế tiếp không được quote tin '1' của môi giới", [r.get("quote_ref") for r in after])
    assert after[0].get("quote_ref") == "SRC_B", ("thẻ bài B quote bài gốc B", [r.get("quote_ref") for r in after])


def test_3_next_card_for_a_telegram_post_does_not_quote_the_brokers_reply(bridge_broker):
    texts = _rid_texts()
    pa = _rid_photos(0, 2)
    res = _story(bridge_broker, pa, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_A"}},
        {"wait_card": 20}, {"quiet": 1.5},
        {"fill": _COMPLETE},
        {"tg_text": texts[2]}, {"tg_photo": 1},
        {"quiet": 4.0},
        {"mark_sent": 1},
        {"answer": {"text": "1", "quote": "card", "src_ref": "SRC_REPLY_1"}},
        {"quiet": 3.0}])
    relay = res["relay"]
    saved = [r for r in relay if r["text"].startswith("Đã lưu ✅")]
    assert len(saved) == 1, [r["text"][:40] for r in relay]
    # Chỉ xét thẻ (hàng có nút cfm:save). Hàng ghi sổ khi sửa nút thẻ A (editMessageReplyMarkup, không nút, không
    # gửi lại) được test_bridgefix_25_11::test_quoted_answers_reply_to_card_and_quote_the_answer ghim quote câu trả lời.
    after = [r for r in _card_rows(relay) if r["id"] > saved[0]["id"]]
    assert all(r.get("quote_ref") != "SRC_REPLY_1" for r in after), \
        ("bài từ Telegram: thẻ trên Zalo không được quote tin '1'", [(r["text"][:30], r.get("quote_ref")) for r in after])
