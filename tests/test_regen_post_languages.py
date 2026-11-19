"""REGEN-A round 3 regressions (outside acceptance, with mutation proofs)."""
import asyncio
import re
from types import SimpleNamespace

import db
from db import translations
from listings import feat_write
from listings import post_template


FIXTURE = {
    "property_type": "apartment", "bedrooms": 2, "bathrooms": 2,
    "price_vnd": 15_000_000, "amenities": ["pool", "gym"],
    "view": ["sea"], "balcony_direction": "east", "management_fee": 500_000,
    "electricity_price": 3_500, "available_from": "2026-11-01",
    "pet_policy": "small_only", "foreigner_ok": "yes", "lease_type": "long_term",
    "deposit_months": 2, "min_lease_months": 6, "water_price": 100_000,
}


def test_foreign_posts_use_local_frame_and_label_fallbacks():
    # Spec A1/A3: foreign posts must use localized frame words and table labels.
    for lang in ("ko", "zh", "ru"):
        text = post_template.build_post(FIXTURE, lang)
        assert not re.search(r"\b(pool|gym|sea|east|small_only|long_term|yes)\b", text)
        assert not re.search(r"\b(deposit|minimum|balcony facing|management|electricity|available from|VND/month|BR|BA|month|person)\b", text, re.I)


def test_one_label_table_and_studio_title():
    # Spec A3: feat_write must consume post_template's one table.
    assert feat_write.PTYPE_KO is post_template.PTYPE_KO
    assert feat_write.FURN_RU is post_template.FURN_RU
    for lang in ("en", "ko", "zh", "ru"):
        title = post_template.build_post({"property_type": "studio", "bedrooms": 0, "price_vnd": 5_000_000}, lang).splitlines()[0]
        assert title.lower().count("studio") == 1 if lang == "en" else title.count("스튜디오" if lang == "ko" else "单间" if lang == "zh" else "студия") == 1


def test_all_and_both_are_composed_from_single_language_posts():
    listing = {"parsed": FIXTURE, "broker_id": None}
    single = {lang: feat_write.generate_post(listing, lang, use_translation=False) for lang in ("vi", "en", "ko", "zh", "ru")}
    assert feat_write.generate_post(listing, "all", use_translation=False).split("\n\n---\n\n") == [single[x] for x in single]
    assert feat_write.generate_post(listing, "both", use_translation=False).split("\n\n---\n\n") == [single["vi"], single["en"]]


def test_highlights_do_not_take_description_translation():
    # POSTLANG D4: each Vietnamese free-text field receives its own translation.
    calls = []
    def translate(text, lang, source_lang=None):
        calls.append((text, lang))
        return {"Căn góc thoáng sáng": "Bright corner home",
                "Gần biển hai trăm mét": "Near the beach"}[text]
    text = post_template.build_post(
        {"description": "Căn góc thoáng sáng", "highlights": ["Gần biển hai trăm mét"]},
        "en", translator=translate)
    assert "⭐ Highlights: Near the beach" in text
    assert "Bright corner home" in text
    assert "⭐ Highlights: Bright corner home" not in text
    assert calls == [("Gần biển hai trăm mét", "en"),
                     ("Căn góc thoáng sáng", "en")]


def test_generate_post_uses_highlight_translation_not_description_translation(tmp_path, monkeypatch):
    broker_id = 77102
    db_path = str(tmp_path / "regen.db")
    db.init_db(db_path)
    db.get_or_create_broker(broker_id, path=db_path)
    listing_id = db.create_listing(broker_id, path=db_path, parsed={
        "description": "Căn góc thoáng sáng", "highlights": ["Gần biển hai trăm mét"],
    })
    from db import rawdesc
    rawdesc.mark_broker(listing_id, db_path)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
    listing = db.get_listing(listing_id, path=db_path)
    source = translations.public_source_text(listing)
    assert translations.save_translation(listing_id, "en", source, "Stored bright home", path=db_path)
    stored_readonly = translations.get_translation_readonly
    monkeypatch.setattr(feat_write.db.translations, "get_translation_readonly",
                        lambda lid, lang: stored_readonly(lid, lang, path=db_path))
    monkeypatch.setattr(feat_write.db, "get_post_settings", lambda _: None)
    calls = []
    monkeypatch.setattr(feat_write.translate, "translate",
                        lambda text, lang, source_lang=None:
                        calls.append((text, lang, source_lang)) or "Near the beach")
    text = feat_write.generate_post({"id": listing_id, "broker_id": broker_id, "parsed": listing["parsed"],
                                    "description_source": "broker"}, "en")  # DESCSRC Khanh 08/11: broker-confirmed description
    assert "⭐ Highlights: Near the beach" in text
    assert "Stored bright home" in text
    assert "⭐ Highlights: Stored bright home" not in text
    assert calls == [("Gần biển hai trăm mét", "en", "vi")]


def test_floor_12a_is_safe_and_foreigner_bool_is_text():
    # Spec A1: non-numeric floor is omitted; Conditions values are text-safe.
    text = post_template.build_post({"price_vnd": 1, "floor_number": "12A", "foreigner_ok": True}, "vi")
    assert "12A" not in text  # post_template.py:124 numeric floor guard
    assert "True" not in text  # post_template.py:111 bool normalization
    assert "nước ngoài" in text


def test_postset_bad_callback_redraws_and_back_returns_switches(monkeypatch):
    # Spec round 2 items 7a/7b: callback enters the real handler with a fake query.
    edits = []
    q = SimpleNamespace(data="postset:lvl:unknown", from_user=SimpleNamespace(id=77),
                        answer=lambda: asyncio.sleep(0),
                        edit_message_text=lambda *args, **kwargs: asyncio.sleep(0, result=edits.append((args, kwargs))))
    monkeypatch.setattr(feat_write.db, "get_post_settings", lambda _: {"location_level": "full", "show_deposit": True, "show_costs": True, "show_terms": True, "show_phone": True})
    asyncio.run(feat_write.on_post_settings(SimpleNamespace(callback_query=q), None))
    assert edits and any("không hợp lệ" in call[0][0] for call in edits)
    q.data = "postset:levels"
    asyncio.run(feat_write.on_post_settings(SimpleNamespace(callback_query=q), None))
    markup = edits[-1][1]["reply_markup"]
    assert markup.inline_keyboard[-1][0].callback_data == "postset:main"  # feat_write.py:435 levels back button
    q.data = "postset:main"
    asyncio.run(feat_write.on_post_settings(SimpleNamespace(callback_query=q), None, "levels"))
    assert edits[-1][0][0] == "Bài đăng hiện gì"  # feat_write.py:440 switches screen title
    switches = edits[-1][1]["reply_markup"]
    assert switches.inline_keyboard[0][0].text.startswith("📍 Địa chỉ:")  # feat_write.py:438 switches screen first button


def test_miniapp_failed_save_and_401_show_error(monkeypatch, tmp_path):
    # Spec round 2 item 7c: the real v2 page must surface both save failures.
    from acceptance.regen.regen_harness import Harness
    import server
    h = Harness(monkeypatch, tmp_path)
    uid = h.broker(77103)
    original = next(r.fn for r in server.ROUTES if r.method == "PUT" and r.pattern == "/api/post-settings")
    failures = iter([({"error": "bad", "error_vi": "Lỗi lưu"}, 400), ({"error": "unauthorized"}, 401)])
    def fail_once(req):
        try:
            return next(failures)
        except StopIteration:
            return original(req)
    route = next(r for r in server.ROUTES if r.method == "PUT" and r.pattern == "/api/post-settings")
    monkeypatch.setattr(route, "fn", fail_once)
    result = h.run_page(uid, "/settings/post", {}, [{"click": "Chỉ quận"}, {"click": "Chỉ quận"}])
    assert result["toasts"][0] == "Lỗi lưu" and "mở lại từ bot" in result["toasts"][1]  # pages-more.js:373-376 save rejection path
