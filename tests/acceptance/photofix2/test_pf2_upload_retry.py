"""PHOTOFIX2 lỗi 1: tải ảnh lỗi thì thử lại có giới hạn, không mất ảnh âm thầm, hết lượt còn dấu vết (spec mục 1).

Cơ chế trên main (đường thật: photo_store.store_new_photos -> _store_entry -> _upload_entry -> photos.upload_photo):
- R2 lỗi: photos._r2_put thử 2 lần liền nhau, không chờ (photos.py:285-296); hỏng thì upload_photo_sync lùi về bản
  /media/ cục bộ (photos.py:613) và lưu nó làm web_url. Không có dấu vết nào ngoài log; không ai đẩy lại lên R2
  (chỉ có scripts/push_photos_r2.py chạy tay).
- Telegram lỗi (getFile/tải): ảnh ở trạng thái chỉ-Telegram, không mã băm. Số lần thử đếm trong bộ nhớ
  (photo_store._attempts): 1 lần lúc nhận + 1 lần lúc lưu (photo_store.py:62-83); sau đó (và sau khi bot khởi động
  lại) không ai thử nữa.
Giao diện spec 1.1-1.4: photos.R2_PUT_ATTEMPTS / R2_PUT_DELAYS; db.photo_retry (bảng photo_upload_retries,
list_retries, RETRY_DELAYS); photo_store.retry_pending(bot_token, now=...).
ACCEPTANCE FILE (R21).
"""
import os
import time

import pytest

import pf2_common as c
import db
from media import photo_store


@pytest.fixture
def net(monkeypatch, tmp_path):
    c.fresh_db(monkeypatch, tmp_path)
    fake = c.FakeNet()
    c.install_net(monkeypatch, tmp_path, fake)
    photo_store._attempts.clear()
    photo_store._inflight.clear()
    return fake


def _store(lid):
    return c.run(photo_store.store_new_photos(lid, c.BOT_TOKEN))


def _retries(lid):
    from db import photo_retry
    return photo_retry.list_retries(lid)


def _retry(now):
    return c.run(photo_store.retry_pending(c.BOT_TOKEN, now=now))


def _delays():
    from db import photo_retry
    return tuple(photo_retry.RETRY_DELAYS)


def _local_file(url):
    return os.path.join(os.environ["PHOTO_DIR"], url[len("/media/"):])


def test_r2_busy_twice_then_ok_still_lands_on_r2(net):
    """Spec 1.1: ít nhất 3 lần PUT cho một ảnh trong cùng một lần lưu (main: 2 lần, rồi lùi về /media/)."""
    pic = c.rid_photos(1)
    lid, _fids = c.telegram_listing(net, pic)
    net.r2_fail_next = 2
    _store(lid)
    url = c.entries(lid)[0]["web_url"]
    assert url and url.startswith(c.R2_BASE + "/broker/"), url
    assert url[len(c.R2_BASE) + 1:] in net.r2_objects


def test_guard_r2_down_keeps_the_photo_locally(net):
    """Không mất ảnh: R2 hỏng hẳn thì ảnh vẫn có bản cục bộ và mã băm (đúng trên main)."""
    pic = c.rid_photos(1)
    lid, _fids = c.telegram_listing(net, pic)
    net.r2_down = True
    _store(lid)
    url = c.entries(lid)[0]["web_url"]
    assert url and url.startswith("/media/") and os.path.isfile(_local_file(url))
    assert db.get_listing(lid)["photo_hashes"].get(url) == pic[0]["dhash"]


def test_r2_down_leaves_a_retry_row(net):
    pic = c.rid_photos(1)
    lid, _fids = c.telegram_listing(net, pic)
    net.r2_down = True
    _store(lid)
    rows = _retries(lid)
    assert [(r["entry_id"], r["reason"], r["status"]) for r in rows] == [(c.entries(lid)[0]["id"], "r2", "pending")]


def test_retry_pushes_the_local_photo_to_r2_and_moves_its_hashes(net):
    pic = c.rid_photos(1)
    lid, _fids = c.telegram_listing(net, pic)
    net.r2_down = True
    _store(lid)
    local = c.entries(lid)[0]["web_url"]
    net.r2_down = False
    _retry(time.time() + max(_delays()) + 60)
    url = c.entries(lid)[0]["web_url"]
    assert url.startswith(c.R2_BASE + "/broker/"), url
    row = db.get_listing(lid)
    assert local not in row["photo_hashes"] and local not in row["photo_phashes"]
    assert row["photo_hashes"].get(url) == pic[0]["dhash"] and row["photo_phashes"].get(url) == pic[0]["phash"]
    assert [r["status"] for r in _retries(lid)] == ["done"]


def test_retry_waits_for_its_time(net):
    pic = c.rid_photos(1)
    lid, _fids = c.telegram_listing(net, pic)
    net.r2_down = True
    _store(lid)
    local = c.entries(lid)[0]["web_url"]
    net.r2_down = False
    before = len(net.r2_puts)
    _retry(time.time())                      # first wait (RETRY_DELAYS[0] > 0) not over yet
    assert len(net.r2_puts) == before
    assert c.entries(lid)[0]["web_url"] == local
    assert [r["status"] for r in _retries(lid)] == ["pending"]


def test_telegram_fetch_failure_leaves_a_retry_row_and_a_retry_stores_it(net):
    pic = c.rid_photos(1)
    lid, fids = c.telegram_listing(net, pic)
    net.tg_down.add(fids[0])
    _store(lid)
    assert c.entries(lid)[0]["web_url"] is None
    assert [(r["reason"], r["status"]) for r in _retries(lid)] == [("fetch", "pending")]
    net.tg_down.clear()
    _retry(time.time() + max(_delays()) + 60)
    url = c.entries(lid)[0]["web_url"]
    assert url and url.startswith(c.R2_BASE + "/broker/"), url
    assert db.get_listing(lid)["photo_hashes"].get(url) == pic[0]["dhash"]
    assert [r["status"] for r in _retries(lid)] == ["done"]


def test_retries_stop_after_the_last_wait_and_stay_visible(net):
    pic = c.rid_photos(1)
    lid, _fids = c.telegram_listing(net, pic)
    net.r2_down = True
    _store(lid)
    local = c.entries(lid)[0]["web_url"]
    step = max(_delays()) + 60
    start = time.time()
    for k in range(1, len(_delays()) + 1):
        _retry(start + k * step)
    rows = _retries(lid)
    assert [(r["reason"], r["status"]) for r in rows] == [("r2", "failed")]
    puts = len(net.r2_puts)
    _retry(start + (len(_delays()) + 5) * step)
    assert len(net.r2_puts) == puts                       # a failed row is never tried again by the job
    assert c.entries(lid)[0]["web_url"] == local and os.path.isfile(_local_file(local))   # photo not lost


def test_retry_of_a_photo_deleted_meanwhile_writes_nothing(net):
    pic = c.rid_photos(2)
    lid, _fids = c.telegram_listing(net, pic)
    net.r2_down = True
    _store(lid)
    gone = c.entries(lid)[0]
    from listings import write_core
    assert write_core.delete_listing_photos(c.BROKER, lid, [gone["id"]], source="bot")["ok"]
    net.r2_down = False
    _retry(time.time() + max(_delays()) + 60)
    assert gone["id"] not in [e["id"] for e in c.entries(lid)]
    statuses = {r["entry_id"]: r["status"] for r in _retries(lid)}
    assert statuses.get(gone["id"]) != "pending"
    assert not any(key.endswith(gone["web_url"][len("/media/"):]) for key in net.r2_objects)
