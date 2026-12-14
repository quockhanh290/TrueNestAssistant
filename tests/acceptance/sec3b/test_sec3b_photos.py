"""SEC3b section 2: one photo cap per broker per Vietnam day, bot and mini app together.
Spec: tests/acceptance/sec3b/spec.md section 2.  ACCEPTANCE FILE (R21): do not edit/skip/xfail.
"""
import datetime as dt

import pytest

from media import photos
from core import utils
from sec3b_harness import (PHOTO_CAP_EN, PHOTO_CAP_VI, PHOTO_DAILY_CAP, VN, bot_world, events, need, setting, strikes)
from pron_harness import FakeUpdate, run
from sec1_harness import app, sec, world  # noqa: F401  (web fixtures)

T0 = dt.datetime(2026, 11, 11, 10, 0, tzinfo=VN)     # 10:00 Vietnam time


def budget(monkeypatch, t):
    """photo_budget with its clock on a box: t[0] is the current timestamp."""
    mod = need("media.photo_budget")
    for name in ("take", "used_today", "_now"):
        if not hasattr(mod, name):
            pytest.fail(f"photo_budget.{name} chưa có (SEC3b spec 2.1)")
    monkeypatch.setattr(mod, "_now", lambda: t[0])
    return mod


def fill(mod, uid, n, source="bot"):
    for i in range(n):
        assert mod.take(uid, source) is True, ("còn chỗ mà bị từ chối", i)


def no_download(monkeypatch):
    seen = []

    def fetch(fid, *a, **k):
        seen.append(fid)
        return None

    async def upload(fid, *a, **k):
        seen.append(fid)
        return None, None, None
    monkeypatch.setattr(photos, "fetch_photo_sync", fetch)
    monkeypatch.setattr(photos, "upload_photo", upload)
    return seen


def held(fid):
    return fid in repr(utils._buffers) or fid in repr(utils._media_groups)


# ---- 2.1 the counter ----------------------------------------------------------------------------------------------
def test_cap_setting_matches_the_approved_number():
    assert setting("PHOTO_DAILY_CAP") == PHOTO_DAILY_CAP


def test_counter_stops_at_the_cap_and_resets_at_vietnam_midnight(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(7821, "anh")
    t = [T0.timestamp()]
    mod = budget(monkeypatch, t)
    fill(mod, uid, PHOTO_DAILY_CAP)
    assert mod.take(uid, "web") is False and mod.take(uid, "bot") is False
    assert mod.used_today(uid) == PHOTO_DAILY_CAP
    t[0] = dt.datetime(2026, 11, 11, 23, 59, tzinfo=VN).timestamp()
    assert mod.take(uid, "bot") is False, "vẫn cùng ngày VN"
    t[0] = dt.datetime(2026, 11, 12, 0, 1, tzinfo=VN).timestamp()
    assert mod.take(uid, "bot") is True, "00:00 giờ VN đặt lại"
    assert mod.used_today(uid) == 1
    assert mod.take(7822, "bot") is True, "mỗi môi giới một bộ đếm"
    assert strikes(uid) == 0, "hết trần ảnh không phải vi phạm spam"
    h.close()


def test_unlimited_accounts_are_never_refused(monkeypatch, tmp_path):
    from core import config
    h = bot_world(monkeypatch, tmp_path)
    kevin = h.broker(9119079238, "anh")
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset({kevin}), raising=False)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 7829, raising=False)
    t = [T0.timestamp()]
    mod = budget(monkeypatch, t)
    for who in (kevin, 7829):
        for _ in range(PHOTO_DAILY_CAP + 5):
            assert mod.take(who, "bot") is True, who
    h.close()


# ---- 2.2 the bot ----------------------------------------------------------------------------------------------------
def test_bot_photo_over_the_cap_is_dropped_with_one_notice_a_day(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(7823, "anh")
    t = [T0.timestamp()]
    mod = budget(monkeypatch, t)
    seen = no_download(monkeypatch)
    fill(mod, uid, PHOTO_DAILY_CAP - 1)

    async def go():
        since = len(h.outbox)
        await h.photo(uid, "SEC3B_LAST_OK")
        assert held("SEC3B_LAST_OK"), "ảnh cuối trong trần vẫn được nhận"
        assert not any(PHOTO_CAP_VI.format(cap=PHOTO_DAILY_CAP) == m["text"] for m in h.to(uid, since))
        since = len(h.outbox)
        await h.photo(uid, "SEC3B_OVER_1")
        notices = [m["text"] for m in h.to(uid, since)]
        assert notices == [PHOTO_CAP_VI.format(cap=PHOTO_DAILY_CAP)], notices
        since = len(h.outbox)
        await h.photo(uid, "SEC3B_OVER_2")
        assert h.to(uid, since) == [], "ảnh bị bỏ sau tin báo: im lặng tới hết ngày"
        # held() must be read before h.close(): close() clears utils._buffers / _media_groups
        assert held("SEC3B_LAST_OK") and not held("SEC3B_OVER_1") and not held("SEC3B_OVER_2"),             "ảnh ngoài trần không vào bộ đệm/album"
        # spec 2.2: over the cap is not a spam violation (mutation M14)
        assert strikes(uid) == 0, "ảnh vượt trần không tính vi phạm spam"
        assert events(uid, "spam_content") == 0, "ảnh vượt trần không ghi sự kiện spam"
    run(go())
    h.close()
    assert "SEC3B_OVER_1" not in seen and "SEC3B_OVER_2" not in seen, "ảnh ngoài trần không được tải"
    assert mod.used_today(uid) == PHOTO_DAILY_CAP


def test_notice_follows_telegram_language_and_comes_again_next_day(monkeypatch, tmp_path):
    uid = 7824
    h = bot_world(monkeypatch, tmp_path, langs={uid: "en"})
    h.broker(uid, "chị")
    # OFFTOPICLANG 11/12 (2d53ea0d, Khanh chọn A): the photo-cap line follows the broker's app language (ui_lang),
    # no longer the Telegram language_code; the English broker is now one who picked English in Cài đặt.
    from db.core import set_broker_ui_lang
    set_broker_ui_lang(uid, "en")
    t = [T0.timestamp()]
    mod = budget(monkeypatch, t)
    no_download(monkeypatch)
    fill(mod, uid, PHOTO_DAILY_CAP)

    async def go():
        since = len(h.outbox)
        await h.photo(uid, "SEC3B_EN_1")
        assert [m["text"] for m in h.to(uid, since)] == [PHOTO_CAP_EN.format(cap=PHOTO_DAILY_CAP)]
        t[0] = dt.datetime(2026, 11, 12, 9, 0, tzinfo=VN).timestamp()
        h.offset += 23 * 3600
        fill(mod, uid, PHOTO_DAILY_CAP)
        since = len(h.outbox)
        await h.photo(uid, "SEC3B_EN_2")
        assert [m["text"] for m in h.to(uid, since)] == [PHOTO_CAP_EN.format(cap=PHOTO_DAILY_CAP)], "ngày mới báo lại"
    run(go())
    h.close()


def test_album_crossing_the_cap_keeps_the_photos_inside_it(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(7825, "anh")
    t = [T0.timestamp()]
    mod = budget(monkeypatch, t)
    no_download(monkeypatch)
    fill(mod, uid, PHOTO_DAILY_CAP - 3)
    from intake import feat_intake
    ids = [f"SEC3B_ALB_{i}" for i in range(5)]

    async def go():
        since = len(h.outbox)
        for fid in ids:
            msg = h._msg(uid, photo_ids=[fid], media_group_id="SEC3B_MG")
            await feat_intake.on_photo(FakeUpdate(message=msg), h.ctx(uid))
            await h.drain()
        notices = [m["text"] for m in h.to(uid, since) if m["text"] == PHOTO_CAP_VI.format(cap=PHOTO_DAILY_CAP)]
        assert len(notices) == 1, notices
        # held() must be read before h.close(): close() clears utils._buffers / _media_groups
        assert [held(f) for f in ids] == [True, True, True, False, False]
        assert strikes(uid) == 0, "album vượt trần không tính vi phạm spam"
    run(go())
    h.close()
    assert mod.used_today(uid) == PHOTO_DAILY_CAP


def test_restored_album_is_not_counted_again(monkeypatch, tmp_path):
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(7826, "anh")
    t = [T0.timestamp()]
    mod = budget(monkeypatch, t)
    no_download(monkeypatch)
    from intake import feat_intake
    rows = [{"file_id": f"SEC3B_RS_{i}", "caption": "", "media_group_id": "SEC3B_RMG", "forward_source": None,
             "message_id": 100 + i, "chat_id": uid, "sent_at": t[0]} for i in range(3)]
    monkeypatch.setattr(feat_intake.pending_albums, "take_pending_albums",
                        lambda *a, **k: [{"broker_id": uid, "photos": rows}])

    async def go():
        await feat_intake.restore_pending_albums(h.ctx(uid).bot, h.ctx)
        await h.drain()
    run(go())
    h.close()
    assert mod.used_today(uid) == 0, "album khôi phục đã được đếm lúc tới"


# ---- 2.3 the mini app ------------------------------------------------------------------------------------------------
PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
       b"\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")


@pytest.fixture
def web(app, monkeypatch):
    stored = []

    def store(raw, ctype, *a, **k):
        stored.append(len(raw))
        return ("/media/sec3b-test.png", "0" * 16, "0" * 16)
    monkeypatch.setattr(app.server.photos, "store_photo_bytes", store)
    app.stored = stored
    app.t = [T0.timestamp()]
    return app


def test_web_upload_counts_and_is_refused_at_the_cap(web, monkeypatch):
    from sec1_harness import BROKER
    web.budget = budget(monkeypatch, web.t)
    fill(web.budget, BROKER, PHOTO_DAILY_CAP - 1, source="bot")
    status, data = web.call("POST", "/api/photos", BROKER, raw=PNG, ctype="image/png")
    assert status == 201, data
    assert web.budget.used_today(BROKER) == PHOTO_DAILY_CAP, "bot và mini app một bộ đếm"
    status, data = web.call("POST", "/api/photos", BROKER, raw=PNG, ctype="image/png")
    assert status == 429, (status, data)
    assert data.get("error") == "photo_daily_cap", data
    assert data.get("error_vi") == PHOTO_CAP_VI.format(cap=PHOTO_DAILY_CAP), data
    assert web.stored == [len(PNG)], "ảnh bị từ chối không được lưu"


def test_web_unlimited_account_is_not_capped(web, monkeypatch):
    from sec1_harness import KEVIN
    web.budget = budget(monkeypatch, web.t)
    web.db.get_or_create_broker(KEVIN, username="kevin", display_name="Kevin", path=web.path)
    fill(web.budget, KEVIN, PHOTO_DAILY_CAP, source="web")
    status, data = web.call("POST", "/api/photos", KEVIN, raw=PNG, ctype="image/png")
    assert status == 201, data
