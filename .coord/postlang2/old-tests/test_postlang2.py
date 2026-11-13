"""POSTLANG2 acceptance (round 0). Spec: .coord/postlang2/_task_postlang2.md.

ACCEPTANCE FILE: the implementer must not edit, skip or xfail it. Offline only:
the translator is a fake passed to build_post, urlopen is faked for _anthropic.
Assertions check meaning (raised / not raised, which marks remain), not whole
sentences. Bad outputs below are the ones measured on 30/10 (real-run files).
"""
import inspect
import json
import unicodedata

import pytest

import config
import translate
import post_template
from db import post_lang
from db.post_lang import TranslationFailed, vietnamese_word_count

LANGS = ["en", "ko", "zh", "ru"]
SRC_AMENITY = "Máy lọc nước RO"
SRC_DESC = "Căn hộ gần cầu Rồng và chợ Hàn. Chủ nhà dễ tính."
ARROW = "→"
DARROW = "⇒"


def build(parsed, lang, fake):
    def translator(text, target, source_lang="vi"):
        return fake(text, target)
    return post_template.build_post(parsed, lang, translator=translator)


def amenity_post(value=SRC_AMENITY):
    return {"property_type": "apartment", "bedrooms": 2, "price_vnd": 15000000,
            "amenities": [value]}


def desc_post(text=SRC_DESC):
    return {"property_type": "apartment", "bedrooms": 2, "price_vnd": 15000000,
            "description": text}


def folded(text):
    t = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in t if not unicodedata.combining(c))


# ---- Loi 1: loi binh cua AI ------------------------------------------------
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("bad", [
    "Water purifier RO " + ARROW + " Obratnoosmoticheskiy filtr",
    "Water purifier RO -> filter",
    "Water purifier RO => filter",
    "Water purifier RO " + DARROW + " filter",
    "Water purifier RO\nWait, correcting: return translation only.",
    "Water purifier RO\n\nNote: I kept the unit name.",
])
def test_amenity_commentary_is_failure(lang, bad):
    with pytest.raises(TranslationFailed):
        build(amenity_post(), lang, lambda t, l: bad)


@pytest.mark.parametrize("lang", LANGS)
def test_one_line_description_with_two_lines_fails(lang):
    with pytest.raises(TranslationFailed):
        build(desc_post(), lang,
              lambda t, l: "Apartment near the bridge.\nLet me know if you need more.")


def test_trailing_blank_lines_are_not_extra_lines():
    out = build(desc_post(), "en", lambda t, l: "Apartment near the bridge.\n\n")
    assert "Apartment near the bridge." in out


def test_multiline_source_keeps_line_count():
    src = "Dòng một về căn hộ.\nDòng hai về chủ nhà."
    ok = build(desc_post(src), "en",
               lambda t, l: "Line one about the flat.\nLine two about the owner.")
    assert "Line two" in ok
    with pytest.raises(TranslationFailed):
        build(desc_post(src), "en", lambda t, l: "Line one and two merged.")
    with pytest.raises(TranslationFailed):
        build(desc_post(src), "en", lambda t, l: "a\nb\nc")


def test_arrow_allowed_when_source_has_one():
    src = "Từ sân bay " + ARROW + " trung tâm 10 phút"
    out = build(desc_post(src), "en", lambda t, l: "Airport " + ARROW + " center 10 minutes")
    assert ARROW in out


def test_clean_translation_passes_all_langs():
    good = {"en": "Water purifier", "ko": "정수기", "zh": "净水器", "ru": "Фильтр для воды"}
    for lang in LANGS:
        out = build(amenity_post(), lang, lambda t, l: good[l])
        assert good[lang] in out


# ---- Loi 2: dia danh con dau duoi nguong -----------------------------------
@pytest.mark.parametrize("lang", LANGS)
def test_marked_words_under_threshold_are_folded(lang):
    pre = {"en": "Near Rồng Bridge and Hàn Market",
           "ko": "용다리 Rồng 근처, Hàn 시장",
           "zh": "靠近 Rồng 桥和 Hàn 市场",
           "ru": "Рядом с мостом Rồng и рынком Hàn"}
    out = build(desc_post(), lang, lambda t, l: pre[l])
    assert vietnamese_word_count(out) == 0
    assert "Rong" in out and "Han" in out
    assert "Rồng" not in out and "Hàn" not in out


def test_street_and_d_stroke_fold():
    # Two separate results: "An Thượng Street, Đà Nẵng" has THREE marked words and
    # would hit the 3-word threshold (spec step 4), so each case stays at <= 2.
    out = build(desc_post(), "en", lambda t, l: "On An Thượng Street")
    assert "An Thuong Street" in out
    assert vietnamese_word_count(out) == 0
    out = build(desc_post(), "en", lambda t, l: "In Đà Nẵng")
    assert "Da Nang" in out
    assert vietnamese_word_count(out) == 0


def test_threshold_of_three_still_fails():
    with pytest.raises(TranslationFailed):
        build(desc_post(), "en", lambda t, l: "Near Rồng Bridge, Hàn Market, An Thượng Street")


def test_exactly_two_marked_words_pass_and_fold():
    out = build(desc_post(), "ko", lambda t, l: "Rồng 다리와 Hàn 시장 근처")
    assert vietnamese_word_count(out) == 0


def test_cyrillic_and_cjk_untouched_by_fold():
    out = build(desc_post(), "ru", lambda t, l: "Озёрный район, Краткий переулок, Rồng")
    assert "Озёрный" in out and "Краткий" in out
    out2 = build(desc_post(), "zh", lambda t, l: "靠近龙桥, Rồng")
    assert "靠近龙桥" in out2


def test_vietnamese_target_is_not_folded():
    vi_text = "Căn hộ gần cầu Rồng và chợ Hàn"
    out = build(desc_post("Apartment near the Dragon Bridge and Han Market"), "vi",
                lambda t, l: vi_text)
    assert "Rồng" in out and "Hàn" in out


def test_finish_translation_direct_contract():
    f = post_lang.finish_translation
    assert "Rong" in f("Cầu Rồng", "Rồng Bridge", "en")
    assert f("Cầu Rồng", "Rồng Bridge", "vi") == "Rồng Bridge"
    with pytest.raises(TranslationFailed):
        f("Cầu Rồng", "", "en")
    with pytest.raises(TranslationFailed):
        f("Cầu Rồng", None, "en")


# ---- Loi 3: nguon tra nguyen van -------------------------------------------
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("variant", [
    lambda s: s,
    lambda s: s.upper(),
    lambda s: s.lower(),
    lambda s: " " + s.replace(" ", "  ") + " ",
    lambda s: folded(s),
])
def test_verbatim_source_is_failure(lang, variant):
    with pytest.raises(TranslationFailed):
        build(amenity_post("Hồ bơi"), lang, lambda t, l: variant(t))


def test_verbatim_description_is_failure():
    with pytest.raises(TranslationFailed):
        build(desc_post(), "en", lambda t, l: t)


def test_source_without_translatable_word_may_pass_unchanged():
    out = build(amenity_post("Karaoke"), "ko", lambda t, l: t)
    assert "Karaoke" in out


def test_same_language_source_is_not_sent_to_translator():
    calls = []
    out = build(amenity_post("Swimming pool"), "en", lambda t, l: calls.append(t) or "x")
    assert not calls and "Swimming pool" in out


# ---- Bot = web: mot ham chung ----------------------------------------------
def test_one_shared_function_used_by_post_template_and_retranslate():
    assert callable(getattr(post_lang, "finish_translation", None))
    assert "finish_translation" in inspect.getsource(post_template._translated)
    assert "finish_translation" in inspect.getsource(translate.retranslate_posts)
    for mod in (post_template, translate):
        assert "def finish_translation" not in inspect.getsource(mod)


def test_listing_path_used_by_bot_and_web_applies_rules(monkeypatch, tmp_path):
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    db.init_db()
    from db.post_build import build_post_for_listing
    listing = {"id": None, "broker_id": None, "parsed": amenity_post()}
    monkeypatch.setattr(translate, "translate",
                        lambda text, lang, source_lang="vi", force=False: "A -> B")
    with pytest.raises(TranslationFailed):
        build_post_for_listing(listing, "ru", {})
    monkeypatch.setattr(translate, "translate",
                        lambda text, lang, source_lang="vi", force=False: "Near Rồng")
    out = build_post_for_listing(
        {"id": None, "broker_id": None, "parsed": desc_post()}, "en", {})
    assert "Rong" in out and "Rồng" not in out


# ---- retranslate_posts: cung ham chung, kiem hanh vi ----------------------
def _saved_en_post(tmp_path, monkeypatch):
    import db
    from db import listing_rules
    path = str(tmp_path / "p2.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path)
    db.get_or_create_broker(77, "p2", "P2", path=path)
    lid = db.create_listing(77, parsed={"description": "Mô tả cũ", "price_vnd": 12000000},
                            path=path)
    db.save_post(lid, "Gần cầu Rồng", "vi", path=path)
    listing = db.get_listing(lid, path=path)
    settings = db.get_post_settings(listing["broker_id"], path=path)
    db.save_post(lid, "Old English", "en", path=path,
                 meta=listing_rules.post_meta(listing.get("parsed"), settings, "Old English"))
    return db, path, lid


def test_retranslate_posts_folds_marked_words_before_saving(tmp_path, monkeypatch):
    db, path, lid = _saved_en_post(tmp_path, monkeypatch)
    monkeypatch.setattr(translate, "translate_post", lambda text, lang: "Flat near Rồng Bridge")
    assert translate.retranslate_posts(lid, ["en"])["translated"] == ["en"]
    saved = db.get_saved_post(lid, "en", path=path)
    assert "Rong Bridge" in saved and "Rồng" not in saved


@pytest.mark.parametrize("bad", ["Flat near the bridge -> Dragon", "Flat\nWait, correcting",
                                 "Gần cầu Rồng"])  # verbatim with only 2 marked words
def test_retranslate_posts_rejects_bad_results_and_keeps_old_post(tmp_path, monkeypatch, bad):
    db, path, lid = _saved_en_post(tmp_path, monkeypatch)
    monkeypatch.setattr(translate, "translate_post", lambda text, lang: bad)
    result = translate.retranslate_posts(lid, ["en"])
    assert result["translated"] == [] and result["failed"] == ["en"]
    assert db.get_saved_post(lid, "en", path=path) == "Old English"


# ---- _anthropic: cau lenh va kiem cau truc ---------------------------------
class _Resp:
    status = 200

    def __init__(self, text):
        self._b = json.dumps({"usage": {"input_tokens": 5, "output_tokens": 5},
                              "content": [{"type": "text", "text": text}]}).encode()

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_urlopen(monkeypatch, text, seen):
    def urlopen(req, timeout=None):
        seen.append(json.loads(req.data.decode("utf-8"))["messages"][0]["content"])
        return _Resp(text)
    monkeypatch.setattr(translate.urllib.request, "urlopen", urlopen)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")


def test_prompt_asks_for_diacritic_free_names_and_single_lines(monkeypatch):
    seen = []
    _fake_urlopen(monkeypatch, "Dragon Bridge", seen)
    translate._anthropic("Cầu Rồng", "en")
    p = seen[0].lower()
    assert "diacritic" in p
    assert "one line" in p or "single line" in p or "same number of lines" in p


@pytest.mark.parametrize("bad", ["Water purifier " + ARROW + " filter",
                                 "Water purifier\nWait, correcting"])
def test_anthropic_rejects_structurally_bad_output(monkeypatch, bad):
    _fake_urlopen(monkeypatch, bad, [])
    assert translate._anthropic("Máy lọc nước", "en") is None


def test_anthropic_keeps_good_output(monkeypatch):
    _fake_urlopen(monkeypatch, "Water purifier", [])
    assert translate._anthropic("Máy lọc nước", "en") == "Water purifier"


def _seq_urlopen(monkeypatch, texts, seen):
    """Each call answers with the next text (the last one repeats)."""
    def urlopen(req, timeout=None):
        seen.append(1)
        return _Resp(texts[min(len(seen) - 1, len(texts) - 1)])
    monkeypatch.setattr(translate.urllib.request, "urlopen", urlopen)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")


def test_anthropic_retries_once_on_structural_violation_and_uses_second(monkeypatch):
    seen = []
    _seq_urlopen(monkeypatch, ["Water purifier -> filter", "Water purifier"], seen)
    assert translate._anthropic("Máy lọc nước", "en") == "Water purifier"
    assert len(seen) == 2


def test_anthropic_gives_none_after_two_bad_outputs_and_never_caches(monkeypatch):
    monkeypatch.setattr(config, "TRANSLATION_ENABLED", True)
    translate.clear_cache()
    seen = []
    _seq_urlopen(monkeypatch, ["Water purifier -> filter", "Water purifier\nWait, no"], seen)
    assert translate._anthropic("Máy lọc nước", "en") is None
    assert len(seen) == 2  # exactly one retry, not more
    monkeypatch.setattr(translate, "_mymemory", lambda *a, **k: None)
    monkeypatch.setattr(translate, "_lingva", lambda *a, **k: None)
    seen.clear()
    assert translate.translate("Máy lọc nước", "en") is None
    assert not translate._cache  # a failed result never enters the cache
    translate.clear_cache()


def test_anthropic_good_first_output_is_not_retried(monkeypatch):
    seen = []
    _seq_urlopen(monkeypatch, ["Water purifier", "Something else"], seen)
    assert translate._anthropic("Máy lọc nước", "en") == "Water purifier"
    assert len(seen) == 1


def test_provider_chain_order_unchanged(monkeypatch):
    monkeypatch.setattr(config, "TRANSLATION_ENABLED", True)
    translate.clear_cache()
    order = []
    monkeypatch.setattr(translate, "_anthropic",
                        lambda t, l, source_lang="vi": order.append("a") or None)
    monkeypatch.setattr(translate, "_mymemory",
                        lambda t, l, source_lang="vi": order.append("m") or None)
    monkeypatch.setattr(translate, "_lingva",
                        lambda t, l, source_lang="vi": order.append("l") or "ok")
    assert translate.translate("Hồ bơi", "en") == "ok"
    assert order == ["a", "m", "l"]  # Loi 4: chuoi nguon khong doi
    translate.clear_cache()
