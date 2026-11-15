import json

from core import config
import db
from ai import translate
from db import listing_rules


BROKER = 7712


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
    source = json.loads(req.data)["messages"][0]["content"].split("\n\n", 1)[1]
    return FakeResponse({"content": [{"type": "text", "text": source}],
                         "usage": {"input_tokens": 1, "output_tokens": 1}})


def test_retranslate_echo_keeps_plus84_phone_line_break(tmp_path, monkeypatch):
    edited = "Phone: +84 905 123\n456\nApartment"
    assert _assert_retranslation_keeps_layout(edited, tmp_path, monkeypatch) == edited  # translate.py: retranslation restores exact post layout


def test_retranslate_echo_keeps_zero_phone_line_break(tmp_path, monkeypatch):
    edited = "Phone: 0\n905 123 456\nApartment"
    assert _assert_retranslation_keeps_layout(edited, tmp_path, monkeypatch) == edited  # translate.py: retranslation restores exact post layout


def _assert_retranslation_keeps_layout(edited, tmp_path, monkeypatch):
    path = str(tmp_path / "aitrans2.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(translate.urllib.request, "urlopen", _echo)
    translate.clear_cache()
    db.init_db(path)
    db.get_or_create_broker(BROKER, "aitrans2", "AITRANS2", path=path)
    lid = db.create_listing(
        BROKER, parsed={"description": "Mô tả", "primary_phone": "0905123456",
                        "price_vnd": 9_000_000, "district": "Sơn Trà",
                        "property_type": "apartment", "bedrooms": 2},
        photo_file_ids=["p1"], status="submitted", path=path)
    db.save_post(lid, edited, "vi", path=path)
    old_en = "Old English post"
    listing = db.get_listing(lid, path=path)
    settings = db.get_post_settings(BROKER, path=path)
    db.save_post(lid, old_en, "en", path=path,
                 meta=listing_rules.post_meta(listing["parsed"], settings, old_en))

    result = translate.retranslate_posts(lid, ["en"])
    assert result["translated"] == ["en"]
    assert result["kept"] == []
    assert result["failed"] == []
    return db.get_saved_post(lid, "en", path=path)
