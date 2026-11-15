"""AITRANS1-CLEAN gate round 4 (G5): behaviour still wrong at the last code round, kept as strict xfail.

Measured 23/10 on the 9,960 RentInDanang posts (read only): 6,694 posts hold a phone; masking then restoring
with an identity provider changes 2 of them, both a +84 number broken across a line break. The description
path (strip_phone_numbers) is right; only the post retranslation path adds one line.
All provider openers are local fakes; no network.
"""
import json

import pytest

from core import config
import db
from ai import translate
from db import listing_rules

BROKER = 7711


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def _echo(req, timeout):
    # translate.py _anthropic: the prompt ends with a blank line, then the masked text.
    source = json.loads(req.data)["messages"][0]["content"].split("\n\n", 1)[1]
    source = source.replace("SĐT:", "Phone:").replace("Căn hộ 2 phòng", "2-bedroom apartment")
    return FakeResponse({"content": [{"type": "text", "text": source}],
                         "usage": {"input_tokens": 1, "output_tokens": 1}})


def test_retranslate_echo_keeps_phone_broken_across_a_line(tmp_path, monkeypatch):
    path = str(tmp_path / "gate_r4.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(translate.urllib.request, "urlopen", _echo)
    translate.clear_cache()
    db.init_db(path)
    db.get_or_create_broker(BROKER, "gate", "Gate", path=path)
    lid = db.create_listing(
        BROKER, parsed={"description": "Mô tả", "primary_phone": "0905123456", "price_vnd": 9_000_000,
                        "district": "Sơn Trà", "property_type": "apartment", "bedrooms": 2},
        photo_file_ids=["p1"], status="submitted", path=path)
    edited = "SĐT: +84 905 123\n456\n\nCăn hộ 2 phòng"
    db.save_post(lid, edited, "vi", path=path)
    old_post = "Old English"
    listing = db.get_listing(lid, path=path)
    db.save_post(lid, old_post, "en", path=path,
                 meta=listing_rules.post_meta(listing["parsed"],
                                              db.get_post_settings(BROKER, path=path),
                                              old_post))
    assert translate.retranslate_posts(lid, ["en"])["translated"] == ["en"]
    post = db.get_saved_post(lid, "en", path=path)
    assert post.count("\n") == edited.count("\n")  # echo provider: layout must come back unchanged
    assert "+84 905 123\n456" in post
    assert post.endswith("2-bedroom apartment")
