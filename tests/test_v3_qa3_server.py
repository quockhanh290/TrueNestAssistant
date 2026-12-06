"""QA-3 máy chủ (23/11/2026): POST /api/deal/{id}/fee-bill — môi giới tải ảnh bill phí sàn ngay trong mini app.

Đặc tả: docs/design/v3-qa3-spec-2026-11-23.md mục "Server: nộp phí bằng bill" (Khanh chốt 23/11: 'Đã nộp phí sàn' =
tải ảnh bill trong app, tái dùng đường bill của bot: ảnh tới admin kèm nút Đã nhận tiền / Chưa thấy, deal ghi
bill_sent_at = chờ admin duyệt; 'đã nộp' chỉ khi admin bấm Đã nhận tiền).

Khuôn như tests/test_web_photo_upload.py: server.py thật trên cổng tạm, DB tạm trong tmp_path, initData kiểm qua
validate_init_data (thay bằng bảng mã giả), thân request là byte ảnh thô như POST /api/photos. Không đi mạng thật:
admin_notify._post_photo (chỗ duy nhất tải ảnh lên Telegram) được thay bằng bản ghi lại; urlopen bị chặn.

Viết ĐỎ trước khi có code: route chưa có nên mọi ca thành công/từ chối đều đỏ (404/405), ca từ chối còn tự kiểm
route có thật bằng một lần gửi hợp lệ sau đó.
Phần hai (điều phối chốt 23/11 lần 3): GET /api/post/preview — xem thử bài đăng CHỈ ĐỌC từ căn mới nhất của môi giới +
cài đặt bài đăng đã lưu, dựng bằng cùng hàm dựng bài của bot (build_post), không ghi DB, không tốn lượt AI. Đặc tả
cùng tệp, mục "Server: xem thử bài đăng". Đỏ trước khi có code: route chưa có nên GET rơi vào GET /api/post/{listing}
(listing = "preview") -> 404 not_found; ca 401 tự kiểm bằng một lần gọi hợp lệ sau đó.
TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này.
Chạy: python -m pytest tests/test_v3_qa3_server.py -q
"""
import http.client
import json
import threading
import types
import urllib.request
from io import BytesIO

import pytest

from core import config
import db
from account import admin_billing
from db.core import connect
from tgkit import admin_notify
from webapp import server

A, B = 77401, 77402
ADMIN = 99001
AUTH = {"tok-a": A, "tok-b": B}
ROUTE = "/api/deal/%s/fee-bill"


def _jpeg(color="red"):
    from PIL import Image
    out = BytesIO()
    Image.new("RGB", (40, 30), color).save(out, "JPEG")
    return out.getvalue()


def _sql(query, args=()):
    conn = connect()
    try:
        conn.execute(query, args)
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def w(monkeypatch, tmp_path):
    path = str(tmp_path / "feebill.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), "Broker %d" % broker)
        db.update_broker(broker, tier="pro")
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN, raising=False)
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", str(ADMIN))
    monkeypatch.setenv("OPS_BOT_TOKEN", "ops-token")
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "broker-token")
    monkeypatch.setattr(config, "BOT_TOKEN", "broker-token", raising=False)

    state = types.SimpleNamespace(sent=[], ok={"ops-token": True, "broker-token": True})

    def fake_post_photo(token, payload, photo):
        state.sent.append({"token": token, "payload": payload, "photo": bytes(photo)})
        return {"ok": state.ok.get(token, False)}

    def no_network(*_a, **_k):
        raise AssertionError("test không được gọi mạng thật")

    monkeypatch.setattr(admin_notify, "_post_photo", fake_post_photo)
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    monkeypatch.setattr(server, "validate_init_data", lambda value, token: {"id": AUTH[value]} if value in AUTH else None)

    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    state.port = srv.server_address[1]
    try:
        yield state
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def post_bill(w, deal_id, data, ctype="image/jpeg", auth="tok-a", headers=None):
    c = http.client.HTTPConnection("127.0.0.1", w.port, timeout=15)
    h = {"Content-Type": ctype}
    if auth:
        h["X-Telegram-Init-Data"] = auth
    h.update(headers or {})
    try:
        c.request("POST", ROUTE % deal_id, data, h)
        r = c.getresponse()
        raw = r.read()
    finally:
        c.close()
    try:
        return r.status, json.loads(raw or b"{}")
    except ValueError:
        return r.status, raw.decode("utf-8", "replace")


def charged_deal(broker=A, commission=10_000_000, fee=3_000_000):
    """Deal khách TrueNest có phí sàn > 0, chưa nộp, chưa gửi bill (cùng cách test_v3_api5 dựng deal tính phí)."""
    did = db.create_deal(broker, client_id=None, client_name="Lan", commission_vnd=commission,
                         closed_at=__import__("time").time() - 86400)
    _sql("UPDATE deals SET source='truenest', fee_reason='charged', fee_rate=0.3, fee_vnd=? WHERE id = ?", (fee, did))
    assert any(d["id"] == did for d in db.unpaid_deals(broker)), "tiền đề: bot coi deal này là công nợ (unpaid_deals)"
    return did


def callbacks(sent):
    markup = sent["payload"].get("reply_markup") or {}
    if isinstance(markup, str):
        markup = json.loads(markup)
    return [b.get("callback_data") for row in markup.get("inline_keyboard", []) for b in row]


def route_alive(w, broker=A):
    """Sau một lời từ chối, một deal khác của chính chủ vẫn nhận bill hợp lệ (chứng minh route có thật, không bị khoá)."""
    other = charged_deal(broker)
    before = len(w.sent)
    status, body = post_bill(w, other, _jpeg("blue"), auth={A: "tok-a", B: "tok-b"}[broker])
    assert status == 200, "route POST %s phải có và nhận bill hợp lệ: %s %s" % (ROUTE % other, status, body)
    assert len(w.sent) == before + 1


# ------------------------------------------------------------------------------------------------ thành công
def test_owner_bill_reaches_admin_through_ops_bot_and_deal_waits_for_admin(w):
    did = charged_deal()
    photo = _jpeg()
    status, body = post_bill(w, did, photo)
    assert status == 200, "chủ deal gửi ảnh bill hợp lệ -> 200: %s %s" % (status, body)
    assert body.get("id") == did and body.get("bill_pending") is True and body.get("paid") is False, body
    assert body.get("can_edit") is False and body.get("already_sent") is False, body
    assert len(w.sent) == 1, "đúng một ảnh tới admin: %s" % w.sent
    sent = w.sent[0]
    assert sent["token"] == "ops-token" and sent["photo"] == photo, "ảnh gốc đi qua bot ops như đường bot"
    assert str(sent["payload"].get("chat_id")) == str(ADMIN)
    assert "Broker %d" % A in sent["payload"].get("caption", ""), "chú thích giống bot: có tên môi giới"
    row = db.get_deal(did)
    assert row["bill_sent_at"] is not None and not row["paid"], "deal khoá chờ admin (bill_sent_at), chưa 'đã nộp'"
    tok = admin_billing.bill_token(row["bill_sent_at"])
    assert callbacks(sent) == ["bill:staging:confirm:%s.%s" % (did, tok), "bill:staging:reject:%s.%s" % (did, tok)], \
        "nút admin y đường bot ops, mã bill khớp bill_sent_at: %s" % callbacks(sent)


def test_admin_confirm_of_a_web_bill_marks_the_deal_paid_like_a_bot_bill(w):
    did = charged_deal()
    assert post_bill(w, did, _jpeg())[0] == 200
    data = callbacks(w.sent[-1])[0]
    target = data.split(":", 3)[3]
    deal_id, _, token = target.rpartition(".")
    res = admin_billing.decide_bill("confirm", deal_id, token)
    assert res["ok"], res
    assert db.get_deal(did)["paid"], "admin bấm Đã nhận tiền -> deal 'Đã nộp' (cùng luật bill của bot)"


def test_without_ops_bot_the_broker_bot_sends_it_with_pay_buttons(w, monkeypatch):
    monkeypatch.delenv("OPS_BOT_TOKEN", raising=False)
    did = charged_deal()
    status, body = post_bill(w, did, _jpeg())
    assert status == 200, (status, body)
    assert [s["token"] for s in w.sent] == ["broker-token"], "không có bot ops -> lùi về bot môi giới như đường bot"
    tok = admin_billing.bill_token(db.get_deal(did)["bill_sent_at"])
    assert callbacks(w.sent[0]) == ["pay:confirm:%s.%s" % (did, tok), "pay:reject:%s.%s" % (did, tok)], callbacks(w.sent[0])


def test_ops_failure_falls_back_to_broker_bot(w):
    w.ok["ops-token"] = False
    did = charged_deal()
    status, body = post_bill(w, did, _jpeg())
    assert status == 200, (status, body)
    assert [s["token"] for s in w.sent] == ["ops-token", "broker-token"], w.sent
    assert callbacks(w.sent[-1])[0].startswith("pay:confirm:%s." % did)


def test_png_and_webp_are_accepted(w):
    from PIL import Image
    for fmt, ctype in (("PNG", "image/png"), ("WEBP", "image/webp")):
        out = BytesIO()
        Image.new("RGB", (20, 20), "green").save(out, fmt)
        did = charged_deal()
        status, body = post_bill(w, did, out.getvalue(), ctype=ctype)
        assert status == 200, (fmt, status, body)


# ------------------------------------------------------------------------------------------------ lặp lại / lỗi gửi
def test_second_upload_while_pending_sends_nothing_and_keeps_the_first_bill(w):
    did = charged_deal()
    assert post_bill(w, did, _jpeg())[0] == 200
    first = db.get_deal(did)["bill_sent_at"]
    status, body = post_bill(w, did, _jpeg("blue"))
    assert status == 200 and body.get("already_sent") is True and body.get("bill_pending") is True, (status, body)
    assert len(w.sent) == 1, "chạm lại / gửi lại khi đang chờ duyệt: không gửi admin lần hai"
    assert db.get_deal(did)["bill_sent_at"] == first, "mã bill cũ giữ nguyên để nút admin cũ vẫn đúng"


def test_send_failure_is_502_and_the_deal_stays_open(w):
    w.ok = {}
    did = charged_deal()
    status, body = post_bill(w, did, _jpeg())
    assert status == 502 and body.get("error") == "bill_send_failed", (status, body)
    assert isinstance(body.get("error_vi"), str) and body["error_vi"].strip(), body
    assert db.get_deal(did)["bill_sent_at"] is None, "chưa tới admin thì không khoá deal (giống bot)"
    w.ok = {"ops-token": True, "broker-token": True}
    assert post_bill(w, did, _jpeg())[0] == 200, "thử lại được ngay"


def test_admin_not_configured_is_503_and_nothing_is_sent(w, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0, raising=False)
    monkeypatch.delenv("ADMIN_TELEGRAM_ID", raising=False)
    did = charged_deal()
    status, body = post_bill(w, did, _jpeg())
    assert status == 503 and body.get("error") == "admin_not_configured", (status, body)
    assert body.get("error_vi") and not w.sent
    assert db.get_deal(did)["bill_sent_at"] is None


# ------------------------------------------------------------------------------------------------ từ chối
def _refusal_case(w, case):
    if case == "no_auth":
        did = charged_deal()
        return did, post_bill(w, did, _jpeg(), auth=None), 401, None
    if case == "other_broker":
        did = charged_deal(B)
        return did, post_bill(w, did, _jpeg(), auth="tok-a"), 404, "not_found"
    if case == "missing":
        return None, post_bill(w, "deal:000000000000", _jpeg()), 404, "not_found"
    if case == "not_image":
        did = charged_deal()
        return did, post_bill(w, did, b"hello", ctype="text/plain"), 415, "unsupported_media_type"
    if case == "empty":
        did = charged_deal()
        return did, post_bill(w, did, b""), 400, "empty_photo"
    if case == "too_large":
        did = charged_deal()
        # Khai báo 10 MB + 1 nhưng chỉ gửi 1 KB: máy chủ phải từ chối theo Content-Length, không đọc thân (như /api/photos).
        return did, post_bill(w, did, b"\xff" * 1024, headers={"Content-Length": str(10 * 1024 * 1024 + 1)}), 413, "too_large"
    if case == "broken_image":
        did = charged_deal()
        return did, post_bill(w, did, b"\xff\xd8\xff" + b"not really a jpeg" * 10), 400, "invalid_image"
    if case == "paid":
        did = charged_deal()
        _sql("UPDATE deals SET paid = 1 WHERE id = ?", (did,))
        return did, post_bill(w, did, _jpeg()), 409, "deal_paid"
    if case == "own_client_no_fee":
        did = db.create_deal(A, client_id=None, client_name="Khách riêng", commission_vnd=10_000_000,
                             closed_at=__import__("time").time() - 86400)
        assert not any(d["id"] == did for d in db.unpaid_deals(A)), "tiền đề: deal khách riêng không là công nợ"
        return did, post_bill(w, did, _jpeg()), 409, "no_fee_due"
    raise AssertionError(case)


@pytest.mark.parametrize("case", ["no_auth", "other_broker", "missing", "not_image", "empty", "too_large",
                                  "broken_image", "paid", "own_client_no_fee"])
def test_refusals_send_nothing_and_lock_nothing(w, case):
    did, (status, body), want_status, want_error = _refusal_case(w, case)
    assert status == want_status, "%s: muốn %s, được %s %s" % (case, want_status, status, body)
    if want_error:
        assert isinstance(body, dict) and body.get("error") == want_error, (case, body)
    if want_status in (400, 409, 413, 415):
        assert isinstance(body.get("error_vi"), str) and body["error_vi"].strip(), "lỗi 4xx có câu tiếng Việt: %s" % body
    assert not w.sent, "%s: không gửi gì tới admin" % case
    if did:
        row = db.get_deal(did)
        assert row is None or row["bill_sent_at"] is None, "%s: không khoá deal" % case
    route_alive(w)


# ==================================================================================================== GET /api/post/preview
PREVIEW = "/api/post/preview"
PARSED = {"property_type": "apartment", "bedrooms": 2, "bathrooms": 2, "area_m2": 70.0, "price_vnd": 12_000_000,
          "district": "Sơn Trà", "primary_phone": "0901234567"}


def get_preview(w, auth="tok-a"):
    c = http.client.HTTPConnection("127.0.0.1", w.port, timeout=15)
    h = {"X-Telegram-Init-Data": auth} if auth else {}
    try:
        c.request("GET", PREVIEW, headers=h)
        r = c.getresponse()
        raw = r.read()
    finally:
        c.close()
    try:
        return r.status, json.loads(raw or b"{}")
    except ValueError:
        return r.status, raw.decode("utf-8", "replace")


def make_listing(broker, parsed=None, age=0):
    """Căn đã đăng (submitted) của broker; age = số giây lùi created_at để xếp mới/cũ."""
    lid = db.create_listing(broker, raw_text="Cho thuê căn hộ 2PN Sơn Trà 12tr", photo_file_ids=["p1"],
                            parsed=dict(parsed or PARSED), missing_fields=[], status="submitted")
    if age:
        _sql("UPDATE tg_listings SET created_at = created_at - ?, updated_at = updated_at - ? WHERE id = ?", (age, age, lid))
    return lid


def db_dump():
    """Toàn bộ nội dung DB tạm (mọi bảng, mọi dòng) — để chứng minh route xem thử không ghi gì."""
    conn = connect()
    try:
        return list(conn.iterdump())
    finally:
        conn.close()


def preview_alive(w):
    status, body = get_preview(w)
    assert status == 200 and isinstance(body, dict) and "listing" in body, \
        "route GET %s phải có (lần gọi hợp lệ -> 200 có khoá listing): %s %s" % (PREVIEW, status, body)


def test_preview_equals_generate_with_same_saved_settings(w):
    """bot = web: căn chưa có bài -> bài xem thử trùng từng chữ với bài generate_post_for (đường bot + POST generate) sẽ
    tạo với cùng cài đặt đã lưu (chữ ký + hashtag + SĐT)."""
    from db import listing_rules
    db.update_post_settings(A, {"signature": "Kevin · nhắn Zalo", "hashtags": True, "show_phone": True})
    make_listing(A, age=3600)
    lid = make_listing(A)                                   # căn mới nhất
    status, body = get_preview(w)
    assert status == 200, (status, body)
    assert (body.get("listing") or {}).get("id") == lid, "dựng từ căn mới nhất (created_at lớn nhất): %s" % body
    assert body.get("lang") == "vi", "ngôn ngữ = default_lang đã lưu (mặc định vi): %s" % body
    assert db.get_saved_post(lid, "vi") is None, "xem thử không lưu bài"
    gen = listing_rules.generate_post_for(A, lid, "vi")
    assert gen["ok"] and gen["kind"] == "generated", gen
    assert body.get("text") == gen["text"], "xem thử == bài bot/generate dựng cùng cài đặt:\n%r\n%r" % (body.get("text"), gen["text"])
    assert "Kevin · nhắn Zalo" in body["text"] and "#chothue" in body["text"] and "0901" in body["text"], body["text"]


def test_preview_uses_current_settings_not_the_old_saved_post(w):
    """Lý do có route: căn đã có bài cũ -> generate trả bài cũ; xem thử phải hiện chữ ký/hashtag mới, bài cũ giữ nguyên."""
    lid = make_listing(A)
    db.save_post(lid, "BÀI CŨ ĐÃ LƯU", "vi")
    db.update_post_settings(A, {"signature": "Ký mới 23/11", "hashtags": True})
    status, body = get_preview(w)
    assert status == 200, (status, body)
    assert "Ký mới 23/11" in (body.get("text") or "") and "#chothue" in body["text"], body
    assert "BÀI CŨ ĐÃ LƯU" not in body["text"]
    assert db.get_saved_post(lid, "vi") == "BÀI CŨ ĐÃ LƯU", "không ghi đè bài đã lưu"


def test_preview_writes_nothing_to_the_db(w):
    make_listing(A)
    db.update_post_settings(A, {"default_lang": "en", "hashtags": True})

    def get_post_settings():
        c = http.client.HTTPConnection("127.0.0.1", w.port, timeout=15)
        try:
            c.request("GET", "/api/post-settings", headers={"X-Telegram-Init-Data": "tok-a"})
            assert c.getresponse().status == 200
        finally:
            c.close()

    # ADMINBROKERS mục 2 (đã duyệt): mọi yêu cầu MG có chữ ký ghi brokers.last_seen_at, tối đa 1 lần mỗi 5 phút
    # (db.brokers.touch_last_seen). Gọi một GET trước khi chụp để lần ghi đó xảy ra; trong 5 phút sau không ghi nữa,
    # nên phép so cả DB bên dưới vẫn bắt mọi lần ghi khác.
    get_post_settings()
    before = db_dump()
    get_post_settings()
    assert db_dump() == before, "tiền đề: một GET đọc có sẵn (/api/post-settings) không ghi DB, nên so cả DB là công bằng"
    status, body = get_preview(w)
    assert status == 200 and body.get("lang") == "en" and body.get("text"), (status, body)
    after = db_dump()
    changed = sorted(set(before) ^ set(after))
    assert not changed, "GET xem thử không được ghi DB (bài, meta, bản dịch, lượt AI, cài đặt): %s" % changed[:6]


def test_preview_without_valid_init_data_is_401(w):
    make_listing(A)
    status, _ = get_preview(w, auth=None)
    assert status == 401, status
    status, _ = get_preview(w, auth="tok-gia")
    assert status == 401, status
    preview_alive(w)


def test_preview_never_uses_another_brokers_listing(w):
    mine = make_listing(A, age=7200)
    make_listing(B, parsed=dict(PARSED, district="Hải Châu", primary_phone="0988777666"))   # mới hơn, của B
    status, body = get_preview(w)
    assert status == 200 and (body.get("listing") or {}).get("id") == mine, "chỉ căn của chính môi giới: %s" % body
    assert "0988" not in (body.get("text") or ""), body


def test_preview_without_listing_is_empty(w):
    make_listing(B)                                         # B có căn, A thì không
    status, body = get_preview(w)
    assert status == 200, (status, body)
    assert body.get("listing") is None and body.get("text") is None, "chưa có căn -> rỗng (UI ghi câu trống): %s" % body
