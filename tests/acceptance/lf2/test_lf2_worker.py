"""LF2 acceptance: queue, backfill and the embedding worker (with a fake embedder, no torch).

Spec .coord/lf2/spec.md sections 3 (table + queue), 4 (worker).  ACCEPTANCE FILE (R21).
Real path: db.photo_embeddings (queue/table) + media.embed_service.run_once / main, reading real RID photo bytes
from PHOTO_DIR the way the server stores them (/media/<32 hex>.jpg, media/photos.py:460-464).
Clock: every queue function takes now= (epoch seconds; no calendar date is involved, so R12 does not apply).
"""
import os
import sqlite3
import urllib.request

import pytest

import lf2_common as h
import db


@pytest.fixture
def world(monkeypatch, tmp_path):
    h.fresh_db(monkeypatch, tmp_path)
    monkeypatch.delenv("TRUENEST_EMBEDDER", raising=False)

    def no_network(*_a, **_k):
        raise AssertionError("LF2 test: no network")
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    return tmp_path


def _pe():
    from db import photo_embeddings as pe   # spec 3.2
    return pe


def _svc():
    from media import embed_service as svc  # spec 4.1
    return svc


T0 = 1_800_000_000.0


# ------------------------------------------------------------------ backfill
def test_backfill_finds_old_photos_once_and_skips_deleted_and_telegram_keys(world):
    pe = _pe()
    pics = h.rid_photos(4)
    urls = [h.put_media(p) for p in pics]
    live = h.legacy_listing(urls[:3], pics[:3], extra_keys=("telegram:AgACAgUAAx0",))
    gone = h.legacy_listing(urls[3:], pics[3:])
    db.update_listing(gone, status="deleted")

    assert pe.backfill(now=T0) == 3                 # spec 3.2 backfill: count of newly queued photos
    assert pe.backfill(now=T0 + 5) == 0             # idempotent
    rows = pe.list_queue()
    assert sorted(r["photo_url"] for r in rows) == sorted(urls[:3])
    assert {r["listing_id"] for r in rows} == {live}
    assert pe.queue_counts() == {"pending": 3}


def test_worker_embeds_queue_then_second_run_does_nothing(world):
    pe, svc = _pe(), _svc()
    pics = h.rid_photos(3)
    urls = [h.put_media(p) for p in pics]
    lid = h.legacy_listing(urls, pics)
    pe.backfill(now=T0)
    fake = h.FakeEmbedder()

    out = svc.run_once(fake, limit=8, now=T0 + 1)               # spec 4.1 run_once counters
    assert out["embedded"] == 3 and out["failed"] == 0 and out["reused"] == 0
    assert len(fake.calls) == 3
    assert pe.queue_counts() == {"done": 3}
    vectors = pe.listing_vectors(lid)                             # spec 3.2: in photo order
    assert vectors == [pytest.approx(h.unit_vector(p["bytes"]), abs=1e-6) for p in pics]
    assert all(len(v) == 384 for v in vectors)

    again = svc.run_once(fake, limit=8, now=T0 + 2)
    assert again["claimed"] == 0 and len(fake.calls) == 3
    assert pe.backfill(now=T0 + 3) == 0                          # done photos are not queued again


def test_same_bytes_under_two_keys_run_the_model_once(world):
    """A photo re-keyed to R2 (photo_store.move_entry_url) or reused by another home: reuse the vector by sha256."""
    pe, svc = _pe(), _svc()
    pic = h.rid_photos(1)[0]
    first = h.put_media(pic)
    name = os.path.basename(pic["path"])
    second = h.put_bytes(pic["bytes"], "f" * 32 + ".jpg")
    a = h.legacy_listing([first], [pic])
    b = h.legacy_listing([second], [pic])
    pe.backfill(now=T0)
    fake = h.FakeEmbedder()

    out = svc.run_once(fake, limit=8, now=T0 + 1)

    assert len(fake.calls) == 1
    assert out["embedded"] == 1 and out["reused"] == 1
    assert pe.listing_vectors(a) == pe.listing_vectors(b) != []
    assert name != "f" * 32 + ".jpg"


def test_r2_url_reads_the_local_copy_without_network(world):
    """photos.py:42 'a local copy is always kept'; R2 key = broker/<local name> (photos.py:467-473)."""
    svc = _svc()
    pic = h.rid_photos(1)[0]
    h.put_media(pic)
    name = os.path.basename(pic["path"])
    assert svc.read_photo_bytes("https://pub-test.r2.dev/broker/" + name) == pic["bytes"]
    assert svc.read_photo_bytes("/media/" + name) == pic["bytes"]
    assert svc.read_photo_bytes("telegram:AgACAgUAAx0") is None


# ------------------------------------------------------------------ edge cases
def test_broken_image_fails_alone_and_stops_after_three_tries(world):
    pe, svc = _pe(), _svc()
    pic = h.rid_photos(1)[0]
    good = h.put_media(pic)
    bad = h.put_bytes(b"\xff\xd8\xff\xe0 not really a jpeg" * 20, "b" * 32 + ".jpg")
    lid = h.legacy_listing([good, bad], [pic, pic])
    pe.backfill(now=T0)
    fake = h.FakeEmbedder()

    first = svc.run_once(fake, limit=8, now=T0 + 1)
    assert first["embedded"] == 1 and first["failed"] == 1           # one bad photo does not stop the batch
    by_url = {r["photo_url"]: r for r in pe.list_queue(listing_id=lid)}
    assert by_url[good]["status"] == "done"
    assert by_url[bad]["status"] == "pending" and by_url[bad]["attempts"] == 1
    assert "Error" in (by_url[bad]["last_error"] or "")             # error class name kept (spec 3.2 finish)

    # spec 3.1 RETRY_DELAYS = (60, 600): try 2 after 60 s, try 3 after 600 s more, then 'failed'
    assert svc.run_once(fake, limit=8, now=T0 + 30)["claimed"] == 0
    svc.run_once(fake, limit=8, now=T0 + 62)
    svc.run_once(fake, limit=8, now=T0 + 62 + 601)
    row = {r["photo_url"]: r for r in pe.list_queue(listing_id=lid)}[bad]
    assert row["status"] == "failed" and row["attempts"] == 3
    assert svc.run_once(fake, limit=8, now=T0 + 99_999)["claimed"] == 0
    assert pe.listing_vectors(lid) == [pytest.approx(h.unit_vector(pic["bytes"]), abs=1e-6)]


def test_deleted_listing_or_removed_photo_is_gone_without_embedding(world):
    pe, svc = _pe(), _svc()
    pics = h.rid_photos(2)
    urls = [h.put_media(p) for p in pics]
    lid = h.legacy_listing(urls, pics)
    pe.backfill(now=T0)
    db.update_listing(lid, status="deleted")
    fake = h.FakeEmbedder()

    out = svc.run_once(fake, limit=8, now=T0 + 1)

    assert out["gone"] == 2 and fake.calls == []
    assert pe.queue_counts() == {"gone": 2}


def test_worker_killed_mid_batch_rows_come_back_after_lease(world):
    pe, svc = _pe(), _svc()
    pics = h.rid_photos(2)
    urls = [h.put_media(p) for p in pics]
    h.legacy_listing(urls, pics)
    pe.backfill(now=T0)

    claimed = pe.claim(8, now=T0 + 1)                    # the worker claims, then dies before finishing
    assert len(claimed) == 2
    assert pe.claim(8, now=T0 + 1 + pe.LEASE_SECONDS - 1) == []
    assert pe.LEASE_SECONDS == 120                       # spec 3.1
    out = svc.run_once(h.FakeEmbedder(), limit=8, now=T0 + 2 + pe.LEASE_SECONDS)
    assert out["embedded"] == 2
    assert pe.queue_counts() == {"done": 2}


def test_locked_db_on_save_keeps_the_row_for_later(world, monkeypatch):
    pe, svc = _pe(), _svc()
    pic = h.rid_photos(1)[0]
    lid = h.legacy_listing([h.put_media(pic)], [pic])
    pe.backfill(now=T0)
    real_save = pe.save_vector

    def locked(*_a, **_k):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(pe, "save_vector", locked)
    out = svc.run_once(h.FakeEmbedder(), limit=8, now=T0 + 1)      # must not raise
    assert out["errors"] == 1 and out["embedded"] == 0
    assert pe.listing_vectors(lid) == []

    monkeypatch.setattr(pe, "save_vector", real_save)
    out = svc.run_once(h.FakeEmbedder(), limit=8, now=T0 + 2 + pe.LEASE_SECONDS)
    assert out["embedded"] == 1
    assert len(pe.listing_vectors(lid)) == 1


def test_model_version_change_requeues_and_never_mixes_vectors(world):
    pe, svc = _pe(), _svc()
    pics = h.rid_photos(2)
    urls = [h.put_media(p) for p in pics]
    lid = h.legacy_listing(urls, pics)
    pe.backfill(now=T0)
    svc.run_once(h.FakeEmbedder(), limit=8, now=T0 + 1)
    assert len(pe.listing_vectors(lid)) == 2

    v2 = "dinov2-vits14-cls-pil-v2-test"
    assert pe.listing_vectors(lid, model_version=v2) == []
    assert pe.backfill(model_version=v2, now=T0 + 2) == 2
    fake2 = h.FakeEmbedder(model_version=v2)
    out = svc.run_once(fake2, limit=8, now=T0 + 3)
    assert out["embedded"] == 2 and len(fake2.calls) == 2          # no reuse across model versions
    assert len(pe.listing_vectors(lid, model_version=v2)) == 2
    assert pe.queue_counts() == {"done": 2}                          # default = current MODEL_VERSION only
    assert pe.queue_counts(model_version=v2) == {"done": 2}


def test_save_vector_rejects_wrong_shape_or_unnormalised(world):
    pe = _pe()
    pic = h.rid_photos(1)[0]
    h.legacy_listing([h.put_media(pic)], [pic])
    pe.backfill(now=T0)
    row = pe.claim(1, now=T0 + 1)[0]
    with pytest.raises(ValueError):
        pe.save_vector(row, [0.1] * 383, content_sha256="0" * 64, now=T0 + 2)
    with pytest.raises(ValueError):
        pe.save_vector(row, [1.0] * 384, content_sha256="0" * 64, now=T0 + 2)   # norm 19.6, not 1
    with pytest.raises(ValueError):
        pe.save_vector(row, [float("nan")] + [0.0] * 383, content_sha256="0" * 64, now=T0 + 2)
    blob = pe.encode_vector(h.unit_vector(b"x"))
    assert len(blob) == 384 * 4                                      # float32 little-endian (spec 3.1)
    assert pe.decode_vector(blob) == pytest.approx(h.unit_vector(b"x"), abs=1e-6)


def test_listing_vectors_keeps_photo_order_and_caps_at_eight(world):
    pe, svc = _pe(), _svc()
    pics = h.rid_photos(10)
    urls = [h.put_media(p) for p in pics]
    lid = h.legacy_listing(urls, pics)
    pe.backfill(now=T0)
    svc.run_once(h.FakeEmbedder(), limit=20, now=T0 + 1)

    vectors = pe.listing_vectors(lid)                    # RID max_images_per_listing = 8 (matcher __init__)
    assert len(vectors) == 8
    assert vectors == [pytest.approx(h.unit_vector(p["bytes"]), abs=1e-6) for p in pics[:8]]
