"""BRIDGETEXT (Khanh 03/12): câu duyệt nguyên văn cho bài cũ thương lượng / hết hạn (A), câu tiện ích + dòng
link Sửa căn qua cầu Zalo/WA (B, ca 6a), câu 10 phút một bài (C1), và bot ops khi WhatsApp trả 429 / 102 (C2)."""
import importlib
import io
import json
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BOT = "truenest_test_bot"
HEX = "0123456789ab"


# ------------------------------------------------------------------ A
def _old(status):
    return {"id": "tg:aaaaaaaaaaaa", "status": status, "created_at": None,
            "parsed": {"price_vnd": 12_000_000, "district": "Sơn Trà", "bedrooms": 2}}


@pytest.mark.parametrize("status,words", [("negotiating", "đang thương lượng"), ("expired", "tin đã hết hạn")])
def test_same_post_prompt_names_negotiating_and_expired(status, words):
    from intake import feat_intake
    text = feat_intake._same_post_prompt(_old(status), "anh")
    assert f"({words}, gửi " in text, text
    assert "đang đăng" not in text
    assert text.endswith("Căn còn trống không anh? 👇")


def test_same_post_prompt_keeps_other_statuses():
    from intake import feat_intake
    assert "(đang đăng, gửi " in feat_intake._same_post_prompt(_old("submitted"), "anh")
    assert "(đang ghi là đã thuê, gửi " in feat_intake._same_post_prompt(_old("rented"), "anh")


# ------------------------------------------------------------------ B + 6a
def _card(monkeypatch, with_amenity=True):
    from core import config, utils
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.test")
    monkeypatch.setattr(config, "BOT_USERNAME", BOT)
    parsed = {"price_vnd": 12_000_000, "district": "Sơn Trà", "bedrooms": 2}
    if with_amenity:
        parsed["amenities_auto"] = ["pool"]
    text, kb = utils._confirm_summary({"id": "tg:" + HEX, "broker_id": 1, "parsed": parsed}, pn="anh")
    return {"text": text, "reply_markup": kb.to_dict()}


def test_amenity_sentence_variants():
    from db import listing_rules
    f = {"amenities_auto": ["pool"]}
    tg = listing_rules.auto_amenities_notice(f)
    assert tg.endswith("Mục nào không đúng thì gỡ ở Sửa › Tiện ích.")
    br = listing_rules.auto_amenities_notice(f, bridge=True, pn="chị")
    assert br.startswith("Em tự đọc từ bài và điền tiện ích: ")
    assert br.endswith(". Mục nào không đúng thì chị gỡ ở link bên dưới nhé.")
    for word in ("mini app", "http", "web app", "telegram"):
        assert word not in br.casefold()


def test_bridge_card_carries_edit_link_and_new_amenity_sentence(monkeypatch):
    from intake import bridge_relay
    data = _card(monkeypatch)
    raw, options = bridge_relay.relay_content(data)
    links = bridge_relay.relay_links(data)
    assert links == [f"✏️ Sửa căn: https://t.me/{BOT}?startapp=le_{HEX}"]
    raw = bridge_relay.bridge_amenity_notice(raw, links, "anh")
    text, _ = bridge_relay.build_bridge_text(raw, options, links=links)
    lines = text.splitlines()
    assert any(l.startswith("Em tự đọc từ bài và điền tiện ích: ") and l.endswith(
        "Mục nào không đúng thì anh gỡ ở link bên dưới nhé.") for l in lines), text
    assert "Sửa › Tiện ích" not in text
    assert lines.index(links[0]) > max(i for i, l in enumerate(lines) if l.startswith("Em tự đọc"))
    # 6a: still only «Lưu tin» is numbered (no new choice), the link is one line at the end of the card
    assert [o["data"] for o in options] == [o["data"] for o in options if o["data"].startswith("cfm:save:")]
    assert len(options) == 1


def test_no_edit_link_keeps_old_amenity_sentence():
    from intake import bridge_relay
    from db import listing_rules
    s = listing_rules.auto_amenities_notice({"amenities_auto": ["pool"]})
    assert bridge_relay.bridge_amenity_notice(s, [], "anh") == s


def test_relay_links_only_for_one_own_listing_edit_url(monkeypatch):
    from core import config
    from intake import bridge_relay
    monkeypatch.setattr(config, "BOT_USERNAME", BOT)

    def kb(*urls):
        return {"reply_markup": {"inline_keyboard": [[{"text": "x", "web_app": {"url": u}}] for u in urls]}}
    base = "https://app.example.test/v3/listings/"
    assert bridge_relay.relay_links(kb(base + "tg:" + HEX + "/edit?x=1")) == [
        f"✏️ Sửa căn: https://t.me/{BOT}?startapp=le_{HEX}"]
    assert bridge_relay.relay_links(kb(base + "tg:" + HEX)) == []
    assert bridge_relay.relay_links(kb(base + "tg:" + HEX + "/edit", base + "tg:ffffffffffff/edit")) == []


def _router(codes):
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    src = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    start = src.index("function fromStartParam(p)")
    end = src.index("\n  }\n", start) + 4
    js = src[start:end] + "\nconsole.log(JSON.stringify(" + json.dumps(codes) + ".map(fromStartParam)));"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_router_opens_listing_edit_for_le_code():
    assert _router([f"le_{HEX}", "le_0123", f"l_{HEX}"]) == [
        f"/listings/tg:{HEX}/edit", "", f"/listings/tg:{HEX}"]


# C1: câu một bài / nhiều bài chạy thật trong tests/test_photomerge_28_11.py (hằng TEXT_WAIT_REVIEW_NEW đã đổi
# sang câu duyệt; câu nhiều bài giữ nguyên vì ảnh muộn của nhiều bài vào Cần xem, không hỏi ghép).


# ------------------------------------------------------------------ C2
@pytest.fixture
def wa(monkeypatch):
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    sent = []
    monkeypatch.setattr(bridge.admin_notify, "send_ops_sync", lambda text, rows=None, **k: sent.append(text) or True)
    monkeypatch.setattr(bridge, "ACCESS_TOKEN", "t")
    monkeypatch.setattr(bridge, "PHONE_NUMBER_ID", "p")
    monkeypatch.setattr(bridge, "SEND_GAP", 0)
    monkeypatch.setattr(bridge, "_last_token_alert", None)
    monkeypatch.setattr(bridge, "_last_rate_alert", None)
    monkeypatch.setattr(bridge, "_rate_alert_open", False)
    clock = [1000.0]
    monkeypatch.setattr(bridge, "_now", lambda: clock[0])
    bridge._clock = clock
    return bridge, sent


class _Ok:
    status = 200

    def read(self):
        return json.dumps({"messages": [{"id": "wamid.1"}]}).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fail(monkeypatch, bridge, code, body=None):
    def boom(req, timeout=15):
        raise urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(json.dumps(body or {}).encode()))
    monkeypatch.setattr(bridge.urllib.request, "urlopen", boom)


RATE = ("⚠️ WhatsApp từ chối vì gửi quá nhanh hoặc quá hạn mức (429). Tin chưa gửi được sẽ thử lại sau 1, 5, 15 "
        "phút. Nên làm: xem lượng tin trong giờ qua; nếu kéo dài quá 1 giờ thì kiểm hạn mức số WhatsApp ở Meta.")


def test_429_alerts_ops_once_per_hour(wa, monkeypatch):
    bridge, sent = wa
    _fail(monkeypatch, bridge, 429)
    assert bridge._graph_post({"to": "1"}) is False
    assert sent == [RATE]
    assert bridge._graph_post({"to": "1"}) is False
    assert sent == [RATE], "within 3600 s: no repeat"
    bridge._clock[0] += 3601
    assert bridge._graph_post({"to": "1"}) is False
    assert sent == [RATE, RATE]


def test_102_uses_the_existing_token_alert(wa, monkeypatch):
    bridge, sent = wa
    _fail(monkeypatch, bridge, 400, {"error": {"code": 102}})
    assert bridge._graph_post({"to": "1"}) is False
    assert sent == [bridge._TOKEN_ALERT_TEXT]
    assert bridge._is_token_error(400, b'{"error":{"code":102}}')
    assert not bridge._is_token_error(400, b'{"error":{"code":131047}}')


def test_recovery_line_sent_once_after_a_429_alert(wa, monkeypatch):
    bridge, sent = wa
    monkeypatch.setattr(bridge.urllib.request, "urlopen", lambda req, timeout=15: _Ok())
    assert bridge._graph_post({"to": "1"}) == "wamid.1"
    assert sent == [], "no 429 before: no recovery line"
    _fail(monkeypatch, bridge, 429)
    bridge._graph_post({"to": "1"})
    monkeypatch.setattr(bridge.urllib.request, "urlopen", lambda req, timeout=15: _Ok())
    assert bridge._graph_post({"to": "1"}) == "wamid.1"
    assert bridge._graph_post({"to": "1"}) == "wamid.1"
    assert sent == [RATE, "✅ WhatsApp nhận tin lại bình thường."]
