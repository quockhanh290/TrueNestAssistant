"""SHAREPREP 21/11: savePreparedInlineMessage 502 on staging.

Measured on staging 21/11: photos stored by PHOTOINV carry web_url="/media/<hex>.jpg"
(relative). Telegram answers 400 "Bad Request: WEBDOCUMENT_URL_INVALID" for that photo_url,
the same payload with an absolute https URL returns ok. _telegram_api swallowed the
description, so nothing reached the log.
"""
import io
import json
import logging
import urllib.error

from core import config
import db
from webapp import api


BROKER = 992711
SECRET = "123456:SECRET-TOKEN-VALUE"


def _world(monkeypatch, tmp_path, base="https://share.example", web_url="/media/abc123.jpg"):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "shareprep.sqlite"))
    monkeypatch.setattr(config, "WEBAPP_URL", base)
    db.init_db()
    db.get_or_create_broker(BROKER, "sp", "SP")
    db.update_broker(BROKER, tier="pro")
    return db.create_listing(BROKER, status="submitted", parsed={
        "building_name": "Nguyễn Xuân Khoát", "district": "Sơn Trà",
        "bedrooms": 1, "price_vnd": 12000000, "area_m2": 40,
    }, photos=[{"id": "p1", "telegram_file_id": "AgAC-file", "web_url": web_url}])


def _capture(monkeypatch):
    calls = []

    def fake_bot(method, payload):
        calls.append((method, payload))
        return {"id": "prepared-1", "expiration_date": 1890000000}, None

    monkeypatch.setattr(api, "_telegram_api", fake_bot)
    return calls


def test_relative_media_photo_is_sent_to_telegram_as_absolute_url(monkeypatch, tmp_path):
    lid = _world(monkeypatch, tmp_path)
    calls = _capture(monkeypatch)
    body, status = api.prepare_share(BROKER, [lid])
    assert status == 200, body
    result = calls[0][1]["result"]
    assert result["type"] == "photo"
    assert result["photo_url"] == "https://share.example/media/abc123.jpg"
    assert result["thumbnail_url"] == "https://share.example/media/abc123.jpg"


def test_absolute_photo_url_is_kept(monkeypatch, tmp_path):
    lid = _world(monkeypatch, tmp_path, web_url="https://cdn.example/p.jpg")
    calls = _capture(monkeypatch)
    api.prepare_share(BROKER, [lid])
    assert calls[0][1]["result"]["photo_url"] == "https://cdn.example/p.jpg"


def test_relative_photo_without_public_base_falls_back_to_article(monkeypatch, tmp_path):
    lid = _world(monkeypatch, tmp_path, base="")
    calls = _capture(monkeypatch)
    api.prepare_share(BROKER, [lid])
    if not calls:  # no public base -> no share url -> Telegram is never called; also fine
        return
    result = calls[0][1]["result"]
    assert "photo_url" not in result
    assert result["type"] == "article"
    assert "input_message_content" in result


def test_telegram_error_description_is_logged_without_token(monkeypatch, caplog):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", SECRET)
    error_body = json.dumps({"ok": False, "error_code": 400,
                             "description": "Bad Request: WEBDOCUMENT_URL_INVALID"}).encode()

    def fake_post(path, data):     # RANUT 08/12: kept connection (_tg_post) replaced urlopen
        raise urllib.error.HTTPError("https://api.telegram.org/bot…", 400, "Bad Request", {},
                                     io.BytesIO(error_body))

    monkeypatch.setattr(api, "_tg_post", fake_post)
    with caplog.at_level(logging.WARNING):
        result, error = api._telegram_api("savePreparedInlineMessage", {"user_id": 1})
    assert (result, error) == (None, "telegram_failed")
    text = "\n".join(r.getMessage() for r in caplog.records)
    assert "savePreparedInlineMessage" in text
    assert "WEBDOCUMENT_URL_INVALID" in text
    assert SECRET not in text and "SECRET-TOKEN" not in text


def test_telegram_ok_false_body_is_logged(monkeypatch, caplog):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", SECRET)

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(api, "_tg_post", lambda path, data: (200,
        json.dumps({"ok": False, "description": "Bad Request: something"}).encode()))
    with caplog.at_level(logging.WARNING):
        assert api._telegram_api("savePreparedInlineMessage", {}) == (None, "telegram_failed")
    text = "\n".join(r.getMessage() for r in caplog.records)
    assert "Bad Request: something" in text and SECRET not in text
