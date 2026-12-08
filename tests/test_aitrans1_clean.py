"""AITRANS1 gate round 4 (G5): what is not right yet, as strict xfail for AITRANS1-CLEAN.

Owner decision 22/10 (Khanh): retry first; only after the retries fail show Vietnamese.
Coordinator details (fix list round 4): posts use the current Vietnamese description with no
label, /s/ shows it with FALLBACK_LABEL, never a stale old translation, keep the 1 hour block,
replace on the next success, every wait off the bot event loop.
All provider openers are local fakes; no network.
"""
import asyncio
import json
import time

import pytest

from core import config
import db
from listings import feat_write
from ai import translate
from db import translations
from db import listing_rules
from parity_helpers import bot_call, web_call

CLEAN = "AITRANS1-CLEAN: "
BROKER = 7701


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


def _ai(text):
    return {"content": [{"type": "text", "text": text}],
            "usage": {"input_tokens": 3, "output_tokens": 2}}


def _down(req, timeout):
    raise TimeoutError("provider down")


def _setup(tmp_path, monkeypatch, description="Mô tả hiện tại"):
    path = str(tmp_path / "clean.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    translate.clear_cache()
    db.init_db(path)
    db.get_or_create_broker(BROKER, "clean", "Clean", path=path)
    lid = db.create_listing(
        BROKER, parsed={"description": description, "primary_phone": "0905123456",
                        "price_vnd": 12_000_000, "district": "Sơn Trà",
                        "property_type": "apartment"},
        photo_file_ids=["p1"], status="submitted", path=path)
    from db import rawdesc
    rawdesc.mark_broker(lid, path)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
    return path, lid


def _replies(outbox):
    return [item["text"] for item in outbox if item.get("kind") == "reply"]


# ---------------------------------------------------------------- wiring (bot and web)

def test_bot_write_button_translates_without_blocking_event_loop(tmp_path, monkeypatch):
    path, lid = _setup(tmp_path, monkeypatch)

    def slow_ai(req, timeout):
        time.sleep(0.6)  # injected provider latency (fix list round 4 item 2)
        return FakeResponse(_ai("AI English text"))

    monkeypatch.setattr(translate.urllib.request, "urlopen", slow_ai)
    # RANUT 08/12: the fake typing wait (random.uniform sleeps) was removed from writelang; nothing to stub.
    stamps = []

    async def ticker():
        while True:
            stamps.append(time.monotonic())
            await asyncio.sleep(0.05)

    async def run():
        task = asyncio.create_task(ticker())
        await asyncio.sleep(0.06)
        try:
            # feat_write.py on_write_generate: callback "writelang:<listing>:<lang>"
            return await bot_call(feat_write.on_write_generate, BROKER,
                                  callback=f"writelang:{lid}:en")
        finally:
            task.cancel()

    outbox = asyncio.run(run())
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    assert any("AI English text" in text for text in _replies(outbox))
    assert max(gaps) < 0.4


def test_bot_and_web_generate_use_the_same_stored_translation(tmp_path, monkeypatch):
    path, bot_lid = _setup(tmp_path, monkeypatch)
    web_lid = db.create_listing(
        BROKER, parsed=db.get_listing(bot_lid, path=path)["parsed"],
        photo_file_ids=["p1"], status="submitted", path=path)
    from db import rawdesc
    rawdesc.mark_broker(web_lid, path)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
    for lid in (bot_lid, web_lid):
        source = translations.public_source_text(db.get_listing(lid, path=path))
        assert translations.save_translation(lid, "en", source, "Stored English",
                                             path=path, provider="ai")
    monkeypatch.setattr(translate.urllib.request, "urlopen", _down)
    monkeypatch.setattr(feat_write, "natural_delay", lambda *a, **k: asyncio.sleep(0))
    asyncio.run(bot_call(feat_write.on_write_gen_lang, BROKER,
                         callback=f"writegenlang:{bot_lid}:en"))
    status, body = web_call("POST", f"/api/post/{web_lid}/generate", {"lang": "en"}, BROKER)
    assert status == 200, body
    bot_post = db.get_saved_post(bot_lid, "en", path=path)
    assert "Stored English" in body["text"]
    assert "Stored English" in bot_post
    assert bot_post == db.get_saved_post(web_lid, "en", path=path)


def test_failed_translation_posts_have_current_vietnamese_and_no_label(tmp_path, monkeypatch):
    """POSTLANG D3: bot and web refuse instead of saving Vietnamese fallback text."""
    path, bot_lid = _setup(tmp_path, monkeypatch, "Mô tả lỗi dịch")
    web_lid = db.create_listing(
        BROKER, parsed=db.get_listing(bot_lid, path=path)["parsed"],
        photo_file_ids=["p1"], status="submitted", path=path)
    from db import rawdesc
    rawdesc.mark_broker(web_lid, path)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
    monkeypatch.setattr(translate.urllib.request, "urlopen", _down)
    outbox = asyncio.run(bot_call(feat_write.on_write_gen_lang, BROKER,
                                  callback=f"writegenlang:{bot_lid}:en"))
    status, body = web_call("POST", f"/api/post/{web_lid}/generate", {"lang": "en"}, BROKER)
    assert status == 400 and body["error"] == "translation_failed", body
    bot_texts = [item.get("text") for item in outbox if item.get("text")]
    assert body["error_vi"] in bot_texts
    assert db.get_saved_post(bot_lid, "en", path=path) is None
    assert db.get_saved_post(web_lid, "en", path=path) is None


# ---------------------------------------------------------------- translate_listing failure rules

def test_stale_row_failure_keeps_one_hour_block(tmp_path, monkeypatch):
    path, lid = _setup(tmp_path, monkeypatch, "Mô tả cũ")
    assert translations.save_translation(lid, "ko", "Mô tả cũ", "OLD KO", path=path, provider="ai")
    assert listing_rules.edit_listing_field(BROKER, lid, "description", "Mô tả mới",
                                            source="bot")["ok"]
    calls = []
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: calls.append(req.full_url) or _down(req, timeout))
    first = translate.translate_listing(lid, "ko", path=path)
    assert len(calls) == 3  # Claude-only, three attempts (owner decision 22/10)
    second = translate.translate_listing(lid, "ko", path=path)
    assert "OLD KO" not in first and "OLD KO" not in second
    assert len(calls) == 3  # second request inside the hour: no provider call


def test_failed_at_shortcut_never_returns_stale_text(tmp_path, monkeypatch):
    path, lid = _setup(tmp_path, monkeypatch, "Mô tả cũ")
    assert translations.save_translation(lid, "en", "Mô tả cũ", "OLD FREE ENGLISH",
                                         path=path, provider="mymemory")
    monkeypatch.setattr(translate.urllib.request, "urlopen", _down)
    first = translate.translate_listing(lid, "en", path=path)
    assert first == "Mô tả cũ\n" + translations.FALLBACK_LABEL  # owner 30/10: legacy free row is hidden
    assert listing_rules.edit_listing_field(BROKER, lid, "description", "Mô tả mới",
                                            source="bot")["ok"]
    assert "OLD FREE ENGLISH" not in translate.translate_listing(lid, "en", path=path)
    db.save_post(lid, "Bài Việt", "vi", path=path)
    result = translate.retranslate_posts(lid, ["en"])
    post = db.get_saved_post(lid, "en", path=path)
    assert result == {"translated": [], "kept": [], "failed": [], "notice_vi": ""}
    assert post is None


def test_stale_row_all_fail_does_not_generate_a_foreign_post(tmp_path, monkeypatch):
    path, lid = _setup(tmp_path, monkeypatch, "Mô tả cũ")
    assert translations.save_translation(lid, "en", "Mô tả cũ", "Old English", path=path,
                                         provider="ai")
    assert listing_rules.edit_listing_field(BROKER, lid, "description", "Mô tả mới",
                                            source="bot")["ok"]
    db.save_post(lid, "Bài Việt", "vi", path=path)
    monkeypatch.setattr(translate.urllib.request, "urlopen", _down)
    result = translate.retranslate_posts(lid, ["en"])
    assert result == {"translated": [], "kept": [], "failed": [], "notice_vi": ""}
    assert db.get_saved_post(lid, "en", path=path) is None
