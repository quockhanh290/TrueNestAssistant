"""LF2 acceptance: the receipt-time hook only marks work; it never loads a model or slows photo storage.

Spec .coord/lf2/spec.md sections 3 (queue) and 5 (hook).  ACCEPTANCE FILE (R21).
Owner decisions: photo ack <= 2 s (PHOTOACK 05/11); web/bot processes never load DINOv2 (web cap 500 MB,
deploy/vps/truenest-web@.service:25; LF2 brief item 2).
Real path: media.photo_store.store_new_photos (production per-entry path, photo_store.py:137-186); the network
boundary photos.upload_photo is replaced by a function that stores a real RID photo under PHOTO_DIR, exactly the
(url, dhash, phash) triple photo_store._upload_entry expects (photo_store.py:46).
"""
import asyncio
import sqlite3
import time

import pytest

import lf2_common as h
import db
from media import listing_photos
from media import photo_store
from media import photos


def _bot_listing(n):
    made = []
    for i in range(n):
        made = listing_photos.add_entry(made, telegram_file_id=f"lf2hook_{i}")
    return db.create_listing(h.BROKER, status="submitted", parsed=dict(h.PARSED),
                             raw_text="LF2 hook fixture " + "x" * 40, photos=made)


def _fake_upload(pics):
    served = {}

    async def upload_photo(file_id, bot_token):
        index = int(file_id.rsplit("_", 1)[1])
        pic = pics[index]
        served[file_id] = h.put_media(pic)
        return served[file_id], pic["dhash"], pic["phash"]
    return upload_photo, served


@pytest.fixture
def world(monkeypatch, tmp_path):
    h.fresh_db(monkeypatch, tmp_path)
    monkeypatch.setenv("TRUENEST_EMBEDDER", "lf2_common:FakeEmbedder")  # if anything tried to embed inline
    return tmp_path


def test_bot_photo_receipt_enqueues_each_stored_photo_without_loading_a_model(world, monkeypatch):
    from db import photo_embeddings as pe   # spec 3.2: new module db/photo_embeddings.py
    pics = h.rid_photos(3)
    upload, served = _fake_upload(pics)
    monkeypatch.setattr(photos, "upload_photo", upload)
    blocker = h.block_heavy_imports(monkeypatch)
    lid = _bot_listing(3)

    started = time.perf_counter()
    result = asyncio.run(photo_store.store_new_photos(lid, h.BOT_TOKEN))
    elapsed = time.perf_counter() - started

    assert result == [True, True, True]
    rows = pe.list_queue(listing_id=lid)                       # spec 3.2 list_queue
    assert sorted(r["photo_url"] for r in rows) == sorted(served.values())
    assert {r["status"] for r in rows} == {"pending"}          # spec 3.1 statuses
    assert {r["model_version"] for r in rows} == {pe.MODEL_VERSION}
    assert pe.MODEL_VERSION == "dinov2-vits14-cls-pil-v1"      # spec 3.1 (PIL preprocessing differs from RID cv2)
    assert blocker.attempts == []                               # no torch / dinov2 import on the receipt path
    assert pe.list_embeddings(listing_id=lid) == []             # nothing embedded inline
    assert elapsed < 2.0                                        # PHOTOACK: ack <= 2 s; fake upload is instant
    # hashes still land exactly as before LF2 (photo_store.py:66)
    stored = db.get_listing(lid)
    assert set(stored["photo_hashes"]) == set(served.values())


def test_hook_is_idempotent_and_skips_telegram_only_keys(world):
    from db import photo_embeddings as pe
    pic = h.rid_photos(1)[0]
    url = h.put_media(pic)
    lid = h.legacy_listing([url], [pic])
    assert pe.list_queue(listing_id=lid) == []      # legacy write bypassed the hook (written straight to columns)

    db.add_photo_hash(lid, url, pic["dhash"], pic["phash"])   # same hashes again: add_photo_hash returns False ...
    db.add_photo_hash(lid, url, pic["dhash"], pic["phash"])
    rows = pe.list_queue(listing_id=lid)
    assert [r["photo_url"] for r in rows] == [url]            # ... but the photo is queued exactly once

    # telegram:<file_id> is only a hash key, never bytes we can read (media/photos.py:630-647)
    db.add_photo_hash(lid, "telegram:AgACAgUAAx0", pic["dhash"], pic["phash"])
    assert [r["photo_url"] for r in pe.list_queue(listing_id=lid)] == [url]
    assert pe.is_embeddable_url("telegram:AgACAgUAAx0") is False
    assert pe.is_embeddable_url(url) is True
    assert pe.is_embeddable_url("https://pub-x.r2.dev/broker/" + url.rsplit("/", 1)[1]) is True
    assert pe.is_embeddable_url("/media/../etc/passwd") is False


def test_locked_queue_never_breaks_photo_storage(world, monkeypatch):
    """Spec 5: the hook swallows any queue error; the photo, its URL and its hashes are stored as before."""
    from db import photo_embeddings as pe
    pics = h.rid_photos(2)
    upload, served = _fake_upload(pics)
    monkeypatch.setattr(photos, "upload_photo", upload)

    def locked(*_a, **_k):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(pe, "enqueue", locked)
    lid = _bot_listing(2)

    result = asyncio.run(photo_store.store_new_photos(lid, h.BOT_TOKEN))

    assert result == [True, True]
    stored = db.get_listing(lid)
    assert set(stored["photo_hashes"]) == set(served.values())
    assert sorted(e["web_url"] for e in listing_photos.list_entries(stored)) == sorted(served.values())
