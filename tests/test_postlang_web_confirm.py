import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "acceptance" / "regen"))

import db  # noqa: E402
from regen_harness import Harness  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.translator = lambda text, lang: f"Translated {lang}"
    yield harness
    harness.close()


def _assert_web_confirm(h, uid):
    lid = h.listing(uid, description="Căn góc thoáng")
    h.legacy_post(lid, {"vi": "Bài cũ", "en": "Old English post"})
    status, body = h.web_regenerate(uid, lid)
    # webapp/api.py:864-866 maps domain hand_edited to the HTTP 409 confirm contract.
    assert (status, body.get("error"), set(body.get("langs", []))) == (
        409, "hand_edited", {"vi", "en"})
    status, body = h.web_regenerate(uid, lid, confirm=True)
    # webapp/api.py:859-861 returns the exact successful regenerate collections.
    assert status == 200
    assert set(body["regenerated"]) == {"vi", "en"}
    assert body["failed"] == []


def test_web_regenerate_confirmation_round_trip_uses_real_http(h):
    _assert_web_confirm(h, h.broker(62001, tier="pro"))


def test_mutation_hiding_legacy_provenance_turns_web_confirm_red(h, monkeypatch):
    uid = h.broker(62002, tier="pro")
    original = db.get_saved_post_meta

    def bad_meta(listing_id, lang=None, path=None):
        posts = {item: db.get_saved_post(listing_id, item, path=path) or ""
                 for item in db.get_saved_post_langs(listing_id, path=path)}
        metas = {item: {"built_text_hash": hashlib.sha256(
            text.encode("utf-8")).hexdigest()} for item, text in posts.items()}
        return metas.get(lang) if lang else metas

    monkeypatch.setattr(db, "get_saved_post_meta", bad_meta)
    with pytest.raises(AssertionError):
        _assert_web_confirm(h, uid)
    monkeypatch.setattr(db, "get_saved_post_meta", original)
