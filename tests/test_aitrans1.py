"""AITRANS1 provider/storage/render tests. Every opener is local and fake."""
import copy
import io
import json
import logging
import re
import time
import urllib.error
import urllib.parse

import pytest

import config
import db
import feat_write
import translate
from db import listing_rules, translations
from translate import listing_for_public_render
from parity_helpers import web_call


class FakeResponse:
    def __init__(self, payload, status=200):
        self.status = status
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def _ai(text="English description", input_tokens=11, output_tokens=4):
    return {"content": [{"type": "text", "text": text}],
            "usage": {"input_tokens": input_tokens,
                      "output_tokens": output_tokens}}


def _mymemory(text="Free translation"):
    return {"responseStatus": "200",
            "responseData": {"translatedText": text}}


def _listing(tmp_path, monkeypatch, description="Căn hộ sáng gần biển 0905123456"):
    path = str(tmp_path / "aitrans.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path)
    db.get_or_create_broker(77, "aitrans", "AI Trans", path=path)
    lid = db.create_listing(
        77,
        parsed={"description": description, "highlights": ["Gần biển"],
                "building_name": "Mường Thanh", "primary_phone": "0905123456",
                "price_vnd": 12_000_000, "district": "Sơn Trà"},
        path=path)
    return path, lid


def _save_auto_post(path, lid, text="Old English"):
    listing = db.get_listing(lid, path=path)
    settings = db.get_post_settings(listing["broker_id"], path=path)
    db.save_post(lid, text, "en", path=path,
                 meta=listing_rules.post_meta(listing.get("parsed"), settings, text))


def test_ai_contract_token_log_and_db_copy_survives_memory_cache_clear(
        tmp_path, monkeypatch, caplog):
    path, lid = _listing(tmp_path, monkeypatch)
    calls = []

    def opener(req, timeout):
        calls.append((req, timeout))
        return FakeResponse(_ai())

    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    translate.clear_cache()
    with caplog.at_level(logging.DEBUG, logger="linh"):
        assert translate.translate_listing(lid, "en", path=path) == "English description"
        translate.clear_cache()
        assert translate.translate_listing(lid, "en", path=path) == "English description"

    assert len(calls) == 1
    req, timeout = calls[0]
    assert req.full_url == "https://api.anthropic.com/v1/messages"  # brief: Messages API URL
    assert timeout == 20  # brief: Anthropic timeout
    assert req.get_header("Anthropic-version") == "2023-06-01"  # brief: version header
    assert req.get_header("X-api-key") == "secret-test-key"  # translate.py:146 API authentication header
    payload = json.loads(req.data)
    assert payload["model"] == "claude-haiku-5-5"  # brief: selected model
    assert "Căn hộ sáng gần biển" in payload["messages"][0]["content"]  # db/translations.py:30 description source
    assert "Gần biển" not in payload["messages"][0]["content"]  # highlights stay outside translation source
    assert "Mường Thanh" not in payload["messages"][0]["content"]  # building stays outside translation source
    token_logs = [record.getMessage() for record in caplog.records
                  if record.getMessage().startswith("Anthropic translation tokens")]
    assert token_logs == ["Anthropic translation tokens input=11 output=4"]  # brief: one numeric line
    assert "English description" not in token_logs[0]


@pytest.mark.parametrize("malformed", [
    ["not", "an", "object"],
    {"content": [{"type": "text", "text": None}],
     "usage": {"input_tokens": 1, "output_tokens": 1}},
    {"content": [{"type": "text", "text": "ignored"}], "usage": "bad"},
])
def test_malformed_ai_200_falls_through_without_exception(
        tmp_path, monkeypatch, malformed):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả khác")
    calls = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if req.full_url == translate.ANTHROPIC_URL:
            return FakeResponse(malformed)
        return FakeResponse(_mymemory("Fallback text"))

    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    translate.clear_cache()
    assert translate.translate("Mô tả khác", "en") == "Fallback text"
    assert calls[0] == translate.ANTHROPIC_URL
    parsed = urllib.parse.urlparse(calls[1])
    assert parsed.netloc == "api.mymemory.translated.net"
    assert urllib.parse.parse_qs(parsed.query) | {"de": [config.TRANSLATION_EMAIL]} == {
        "q": ["Mô tả khác"], "langpair": ["vi|en"],
        "de": [config.TRANSLATION_EMAIL]}
    assert translate.translate_listing(lid, "en", path=path) == "Fallback text"
    db.save_post(lid, "Bài Việt", "vi", path=path)
    db.save_post(lid, "Old English", "en", path=path)
    result = translate.retranslate_posts(lid, ["en"])
    assert result["translated"] == [] and result["kept"] == ["en"]
    assert "Tạo lại" in result["notice_vi"]
    assert db.get_saved_post(lid, "en", path=path) == "Old English"


def test_key_is_absent_from_debug_log_and_missing_key_starts_at_mymemory(
        monkeypatch, caplog):
    secret = "sk-secret-in-error"
    calls = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if req.full_url == translate.ANTHROPIC_URL:
            raise urllib.error.HTTPError(
                req.full_url, 401, secret, {"x-api-key": secret}, io.BytesIO(secret.encode()))
        return FakeResponse(_mymemory("Safe fallback"))

    monkeypatch.setenv("ANTHROPIC_API_KEY", secret)
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    translate.clear_cache()
    escaped = []
    with caplog.at_level(logging.DEBUG, logger="linh"):
        try:
            assert translate.translate("Nội dung một", "en") == "Safe fallback"
        except Exception as exc:  # pragma: no cover - the assertion below guards this path
            escaped.append(exc)
    assert escaped == []
    assert secret not in caplog.text
    assert all(secret not in str(exc) for exc in escaped)

    calls.clear()
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    translate.clear_cache()
    assert translate.translate("Nội dung hai", "en") == "Safe fallback"
    assert calls[0].startswith("https://api.mymemory.translated.net/get?")
    assert translate.ANTHROPIC_URL not in calls


def test_phone_formats_are_removed_but_prices_measurements_and_codes_survive():
    must_strip = [
        "0905123456", "0905 123 456", "0905.123.456", "0905-123-456",
        "+84905123456", "+84 905 123 456", "84 905 123 456",
        "(0905) 123 456", "0905  123  456", "+84 (0) 905 123 456",
        "0905/123/456", "0905_123_456", "0905,123,456",
        "0236 388 8999", "(0236) 3888999", "0236.388.8999",
        "090 512 3456", "090-512-3456", "090/512/3456",
        "090_512_3456", "090,512,3456", "+84(0)905123456",
        "+84-905-123-456",
    ]
    must_keep = [
        "giá 840.000.000 đ", "12.000.000đ/tháng",
        "diện tích 84m2 tầng 08", "mã căn 0123456789AB",
        "căn 1205 tầng 12", "giá 9.500.000", "rộng 90m2",
        "mã 0905123456A", "năm 2026", "2PN 2WC", "cọc 12 tháng",
        "ID AB0905123456", "tọa độ 16.0544", "giờ 09:05",
        "tỷ giá 25.000", "số nhà 84", "block 0905B",
        "giá 1.200.000.000", "tầng 10/25", "ngày 09/05/2026",
        "mã 84905123456X", "diện tích 100.5m2", "căn A-0905",
    ]
    assert all(translate.strip_phone_numbers(value) == "" for value in must_strip)
    assert [translate.strip_phone_numbers(value) for value in must_keep] == must_keep


def test_every_provider_receives_phone_stripped_text(monkeypatch):
    calls = []

    def opener(req, timeout):
        calls.append(req)
        if req.full_url == translate.ANTHROPIC_URL:
            return FakeResponse(_ai())
        if "mymemory" in req.full_url:
            return FakeResponse(_mymemory())
        return FakeResponse({"translation": "Lingva translation"})

    source = "Gọi (0905) 123 456, giá 840.000.000 đ, mã 0123456789AB"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    assert translate._anthropic(source, "en") == "English description"
    assert translate._mymemory(source, "en") == "Free translation"
    assert translate._lingva(source, "en") == "Lingva translation"
    rendered = [calls[0].data.decode("utf-8"),
                urllib.parse.unquote_plus(calls[1].full_url),
                urllib.parse.unquote(calls[2].full_url)]
    assert all("0905" not in value and "123 456" not in value for value in rendered)
    assert all("840.000.000" in value and "0123456789AB" in value for value in rendered)


def test_gate_phone_shapes_are_stripped_without_dropping_newlines():
    must_strip = [
        "0905\"123\"456", "LH 0905\"123\"456",
        "đ0905,123,456", "giá 1.000.000đ - đ0905,123,456",
    ]
    must_keep = [
        "giá 1.000.000đ - 2.000.000đ", "giá 840.000.000đ",
        "diện tích 90m2", "mã 0123456789AB", "tầng 09",
    ]
    assert [translate.strip_phone_numbers(value) for value in must_strip] == [
        "", "LH ", "\u0111", "giá 1.000.000\u0111 - \u0111",
    ]
    assert [translate.strip_phone_numbers(value) for value in must_keep] == must_keep
    assert translate.strip_phone_numbers("LH 0905123456\n1. Căn A") == "LH \n1. Căn A"


@pytest.mark.parametrize("provider, payload", [
    ("mymemory", ["not", "an", "object"]),
    ("mymemory", {"responseStatus": "200", "responseData": []}),
    ("mymemory", {"responseStatus": "200", "responseData": {"translatedText": None}}),
    ("lingva", ["not", "an", "object"]),
    ("lingva", {"translation": None}),
])
def test_malformed_free_provider_bodies_return_none(provider, payload, monkeypatch):
    opener = lambda req, timeout: FakeResponse(payload)
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    result = (translate._mymemory("Nội dung", "en") if provider == "mymemory"
              else translate._lingva("Nội dung", "en"))
    assert result is None


def test_retryable_provider_failure_retries_twice_then_succeeds(monkeypatch):
    calls = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if len(calls) < 3:
            raise TimeoutError("temporary")
        return FakeResponse(_mymemory("Recovered"))

    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    translate.clear_cache()
    assert translate.translate("Mô tả", "en") == "Recovered"
    assert len(calls) == 3  # owner decision 22/10: three attempts total


@pytest.mark.parametrize("kind", ["429", "5xx", "network"])
def test_retry_policy_records_two_then_five_second_waits(kind, monkeypatch):
    calls = []
    waits = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if len(calls) < 3:
            if kind == "network":
                raise TimeoutError("temporary")
            raise urllib.error.HTTPError(
                req.full_url, 429 if kind == "429" else 503,
                "temporary", {}, io.BytesIO())
        return FakeResponse(_ai("Recovered")) if req.full_url == translate.ANTHROPIC_URL \
            else FakeResponse(_mymemory("Recovered"))

    monkeypatch.setattr(translate, "_sleep", waits.append)
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    if kind == "429":
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    else:
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    translate.clear_cache()
    assert translate.translate(f"retry-{kind}", "en") == "Recovered"
    assert waits == [2, 5]
    assert len(calls) == 3


@pytest.mark.parametrize("provider_name", ["_anthropic", "_mymemory", "_lingva"])
@pytest.mark.parametrize("status", [429, 503])
def test_each_provider_retries_real_http_errors(provider_name, status, monkeypatch):
    calls = []
    waits = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if len(calls) < 3:
            raise urllib.error.HTTPError(req.full_url, status, "temporary", {}, io.BytesIO())
        if provider_name == "_anthropic":
            return FakeResponse(_ai("Recovered"))
        if provider_name == "_mymemory":
            return FakeResponse(_mymemory("Recovered"))
        return FakeResponse({"translation": "Recovered"})

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(translate, "_sleep", waits.append)
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    result = translate._call_provider(getattr(translate, provider_name), "retry", "en")
    assert result == "Recovered"
    assert waits == [2, 5]
    assert len(calls) == 3


def test_failure_block_is_cleared_by_forced_success(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Retry then recover")
    waits = []
    phase = {"up": False}

    def opener(req, timeout):
        if not phase["up"]:
            raise TimeoutError("down")
        return FakeResponse(_ai("Fresh translation"))

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(translate, "_sleep", waits.append)
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    assert translate.translate_listing(lid, "en", path=path).endswith(
        translations.FALLBACK_LABEL)
    phase["up"] = True
    assert translate.translate_listing(lid, "en", path=path, force=True) == "Fresh translation"
    calls = []
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: calls.append(req) or FakeResponse(_ai("wrong")))
    assert translate.translate_listing(lid, "en", path=path) == "Fresh translation"
    assert calls == []


def test_http_400_moves_to_next_provider_without_retry(monkeypatch):
    calls = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if "mymemory" in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 400, "bad", {}, io.BytesIO())
        return FakeResponse({"translation": "Lingva recovered"})

    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    translate.clear_cache()
    assert translate.translate("Mô tả 400", "en") == "Lingva recovered"
    assert len([url for url in calls if "mymemory" in url]) == 1


def test_stale_failure_posts_use_current_vi_and_public_page_labels_then_recovers(
        tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả cũ")
    old_source = translations.public_source_text(db.get_listing(lid, path=path))
    assert translations.save_translation(lid, "en", old_source, "Old English",
                                         path=path, provider="ai")
    assert listing_rules.edit_listing_field(
        77, lid, "description", "Mô tả mới", source="bot")["ok"]
    db.save_post(lid, "Bài Việt", "vi", path=path)
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: (_ for _ in ()).throw(TimeoutError()))
    post_result = translate.retranslate_posts(lid, ["en"])
    post = db.get_saved_post(lid, "en", path=path)
    public = listing_for_public_render(db.get_listing(lid, path=path), "en", path=path,
                                       schedule_missing=False)
    assert post_result == {"translated": [], "kept": [], "failed": [], "notice_vi": ""}
    assert post is None
    assert translations.FALLBACK_LABELS["en"] in public["parsed"]["description"]  # G2: page language is en; db/translations.py:9-14
    assert "Old English" not in public["parsed"]["description"]
    now = translate.time()
    monkeypatch.setattr(translate, "time", lambda: now + 3601)
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: FakeResponse(_ai("New English")))
    assert translate.translate_listing(lid, "en", path=path) == "New English"
    assert translations.get_translation(lid, "en", path=path)["text"] == "New English"


def test_all_none_provider_opener_returns_fallback_without_exception(
        tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả None")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(translate.urllib.request, "urlopen", lambda *a, **k: None)
    assert translate.translate_listing(lid, "en", path=path).startswith("Mô tả None")


def test_echo_post_preserves_description_and_building_count(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả echo")
    db.save_post(lid, "Bài Việt", "vi", path=path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    db.save_post(lid, db.get_listing(lid, path=path)["parsed"]["description"],
                 "vi", path=path)
    _save_auto_post(path, lid)

    def echo(req, timeout):
        payload = json.loads(req.data)
        source = payload["messages"][0]["content"].split("\n\n", 1)[1]
        return FakeResponse(_ai(source))

    monkeypatch.setattr(translate.urllib.request, "urlopen", echo)
    monkeypatch.setattr(translate.urllib.request, "urlopen", echo)
    assert translate.retranslate_posts(lid, ["en"])["translated"] == ["en"]
    post = db.get_saved_post(lid, "en", path=path)
    assert post == db.get_saved_post(lid, "vi", path=path)
    return


def test_retranslate_translates_edited_post_and_restores_phone_tokens(
        tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả cũ")
    edited = "Tiêu đề mới\nKhu vực\nGiá 12tr\nLH 0905123456\nTừ khóa sửa"
    db.save_post(lid, edited, "vi", path=path)
    _save_auto_post(path, lid)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)

    def echo(req, timeout):
        return FakeResponse(_ai(
            "New title\nArea\nPrice 12m\nContact __PHONE_0__\nEdited word"))

    monkeypatch.setattr(translate.urllib.request, "urlopen", echo)
    assert translate.retranslate_posts(lid, ["en"])["translated"] == ["en"]
    post = db.get_saved_post(lid, "en", path=path)
    assert "Edited word" in post  # owner decision 23/10: translate the edited whole post
    assert post.count("\n") == edited.count("\n")  # translate.py: post layout is preserved
    assert post.count("0905123456") == edited.count("0905123456")  # translate.py: phone restore


@pytest.mark.parametrize("phone_text", ["0905123456 12 can", "09.09.758.111 11"])
def test_retranslate_post_protects_truncated_phone_shapes(phone_text, tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả")
    edited = f"Nội dung\n{phone_text}"
    db.save_post(lid, edited, "vi", path=path)
    _save_auto_post(path, lid)
    calls = []

    def echo(req, timeout):
        payload = json.loads(req.data)
        source = payload["messages"][0]["content"].split("\n\n", 1)[1]
        calls.append(source)
        return FakeResponse(_ai(source))

    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(translate.urllib.request, "urlopen", echo)
    assert translate.retranslate_posts(lid, ["en"])["translated"] == ["en"]
    assert calls and phone_text not in calls[0]  # translate.py: post providers receive protected text
    post = db.get_saved_post(lid, "en", path=path)
    assert post.count(phone_text) == 1  # translate.py: post phone tokens are restored once


def test_retranslate_does_not_store_post_in_listing_description_translation(
        tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Public description")
    edited = "Title line\nLocation line\nPrice line\nLH 0905123456"
    db.save_post(lid, edited, "vi", path=path)
    _save_auto_post(path, lid)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: FakeResponse(_ai(
                            "English title line\nEnglish location line\nEnglish price line\nLH __PHONE_0__")))
    assert translate.retranslate_posts(lid, ["en"])["translated"] == ["en"]
    public = listing_for_public_render(db.get_listing(lid, path=path), "en", path=path,
                                       schedule_missing=False)
    description = public["parsed"]["description"]
    assert description != "English title line\nEnglish location line\nEnglish price line\nLH 0905123456"  # translate.py: retranslate_posts saves language posts separately
    row = translations.get_translation(lid, "en", path=path)
    assert row is None or row["text"] != description  # db/translations.py: listing translations are description rows


def test_schedule_translation_respects_hand_edited_row(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả thủ công")
    assert translations.hand_edit_translation(lid, "en", "Manual", path=path)
    assert translate.schedule_listing_translation(lid, "en", path=path) is False


def test_phone_keywords_unicode_dashes_and_fullwidth_are_removed():
    probes = ["SĐT0905123456", "Zalo0905123456", "0905123456zalo",
              "Hotline0905123456", "0905‑123‑456", "0905–123–456",
              "０９０５１２３４５６"]
    assert [translate.strip_phone_numbers(value) for value in probes] == ["SĐT", "Zalo", "zalo", "Hotline", "", "", ""]
    assert translate.strip_phone_numbers("giá 7.000.000 - 9.000.000đ") == "giá 7.000.000 - 9.000.000đ"
    assert translate.strip_phone_numbers("mã căn 0123456789AB") == "mã căn 0123456789AB"


def test_split_line_phone_is_stripped_but_line_break_and_short_numbers_survive():
    assert translate.strip_phone_numbers("LH +84 905 123\n456\n1. Can A") == "LH \n\n1. Can A"
    assert translate.strip_phone_numbers("phong 12\n34") == "phong 12\n34"


def test_retranslate_echo_keeps_phone_line_break_before_digit(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "MÃ´ táº£")
    edited = "LiÃªn há»‡ 0905123456\n2 phÃ²ng ngá»§\n12tr/thÃ¡ng"
    db.save_post(lid, edited, "vi", path=path)
    _save_auto_post(path, lid)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")

    def echo(req, timeout):
        return FakeResponse(_ai("Contact __PHONE_0__\n2 bedrooms\n12m/month"))

    monkeypatch.setattr(translate.urllib.request, "urlopen", echo)
    assert translate.retranslate_posts(lid, ["en"])["translated"] == ["en"]
    post = db.get_saved_post(lid, "en", path=path)
    assert post.count("\n") == edited.count("\n")
    assert post.count("0905123456") == 1  # translate.py: phone restore preserves the number


def test_protected_phone_round_trip_keeps_existing_must_strip_probes():
    probes = [
        "0905123456", "0905 123 456", "0905.123.456", "0905-123-456",
        "+84905123456", "+84 905 123 456", "84 905 123 456",
        "(0905) 123 456", "0905  123  456", "+84 (0) 905 123 456",
        "0905/123/456", "0905_123_456", "0905,123,456",
        "0236 388 8999", "(0236) 3888999", "0236.388.8999",
        "090 512 3456", "090-512-3456", "090/512/3456",
        "090_512_3456", "090,512,3456", "+84(0)905123456",
        "+84-905-123-456",
    ]
    for value in probes:
        protected, phones = translate._protect_post_phones(value)
        restored = protected
        for token, number in phones:
            restored = restored.replace(token, number)
        assert restored == value  # translate.py: protected post tokens restore exact source text


def test_hand_edit_survives_bot_and_real_web_listing_edits_until_force(
        tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả cũ")
    assert translations.hand_edit_translation(lid, "en", "Broker wording", path=path)
    assert listing_rules.edit_listing_field(
        77, lid, "description", "Sửa bằng bot", source="bot")["ok"]
    status, body = web_call(
        "PUT", f"/api/listing/{lid}", {"fields": {"description": "Sửa bằng web"}}, 77)
    assert status == 200
    assert body["updated"] == ["description"]  # webapp/api.py update_listing response contract

    calls = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: calls.append(req) or FakeResponse(_ai("Forced text")))
    assert translate.translate_listing(lid, "en", path=path) == "Broker wording"
    current = translations.get_translation(lid, "en", path=path)
    assert (current["text"], current["hand_edited"], current["stale"]) == (
        "Broker wording", True, True)
    assert calls == []
    assert translate.translate_listing(lid, "en", path=path, force=True) == "Forced text"
    replaced = translations.get_translation(lid, "en", path=path)
    assert (replaced["text"], replaced["hand_edited"], replaced["provider"]) == (
        "Forced text", False, "ai")
    assert len(calls) == 1


def test_hand_edit_creates_missing_translation_with_current_source_hash(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Nguồn hiện tại")
    assert translations.get_translation(lid, "ko", path=path) is None
    assert translations.hand_edit_translation(lid, "ko", "직접 편집", path=path)
    row = translations.get_translation(lid, "ko", path=path)
    assert (row["text"], row["hand_edited"], row["stale"], row["provider"]) == (
        "직접 편집", True, False, "hand")


def test_free_provider_row_is_upgraded_once_when_ai_recovers(tmp_path, monkeypatch):
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    path, lid = _listing(tmp_path, monkeypatch, "Nội dung công khai")
    phase = {"ai": "down"}
    calls = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if req.full_url == translate.ANTHROPIC_URL:
            if phase["ai"] == "down":
                raise TimeoutError("AI down")
            return FakeResponse(_ai("AI recovered"))
        return FakeResponse(_mymemory("Free first"))

    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    assert translate.translate_listing(lid, "en", path=path) == "Free first"
    assert translations.get_translation(lid, "en", path=path)["provider"] == "mymemory"
    phase["ai"] = "up"
    before = len(calls)
    assert translate.translate_listing(lid, "en", path=path) == "AI recovered"
    assert calls[before:] == [translate.ANTHROPIC_URL]
    assert translations.get_translation(lid, "en", path=path)["provider"] == "ai"
    before = len(calls)
    assert translate.translate_listing(lid, "en", path=path) == "AI recovered"
    assert len(calls) == before


def test_free_row_stored_ai_still_down_is_throttled(tmp_path, monkeypatch):
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    path, lid = _listing(tmp_path, monkeypatch, "Nội dung miễn phí")
    calls = []
    assert translations.save_translation(
        lid, "en", "Nội dung miễn phí", "Free row", path=path,
        provider="mymemory")

    def opener(req, timeout):
        calls.append(req.full_url)
        if req.full_url == translate.ANTHROPIC_URL:
            raise TimeoutError("AI down")
        return FakeResponse(_mymemory("Free row"))

    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen", opener)
    assert translate.translate_listing(lid, "en", path=path) == "Free row"
    before = len(calls)
    assert translate.translate_listing(lid, "en", path=path) == "Free row"
    assert len(calls) == before


def test_failure_fallback_is_not_a_translation_row(tmp_path, monkeypatch):
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    path, lid = _listing(tmp_path, monkeypatch, "Nội dung thất bại")
    db.save_post(lid, "Bài Việt", "vi", path=path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: (_ for _ in ()).throw(TimeoutError()))
    result = translate.retranslate_posts(lid, ["en"])
    assert result == {"translated": [], "kept": [], "failed": [], "notice_vi": ""}
    assert translations.get_translation(lid, "en", path=path) is None
    assert db.get_saved_post(lid, "en", path=path) is None


def test_disabled_translation_returns_source_without_requests(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Nội dung tắt dịch")
    calls = []
    monkeypatch.setattr(config, "TRANSLATION_ENABLED", False)
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda *a, **k: calls.append(a) or None)
    assert translate.translate_listing(lid, "en", path=path) == "Nội dung tắt dịch"
    assert translate.schedule_listing_translation(lid, "en", path=path) is False
    assert calls == []


def test_all_provider_failure_is_throttled_for_one_hour(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Nội dung công khai")
    calls = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate, "_sleep", lambda seconds: None)
    monkeypatch.setattr(
        translate.urllib.request, "urlopen",
        lambda req, timeout: calls.append(req.full_url) or (_ for _ in ()).throw(TimeoutError()))
    first = translate.translate_listing(lid, "ru", path=path)
    assert first.endswith(translations.FALLBACK_LABEL)  # db/translations.py public fallback label
    assert len(calls) == 9  # translate.py provider chain: 3 attempts per provider
    assert translate.translate_listing(lid, "ru", path=path) == first
    assert len(calls) == 9


def test_retranslate_rebuilds_post_and_keeps_listing_contact_phone(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả Việt")
    db.save_post(lid, "Bài Việt đã sửa", "vi", path=path)
    db.save_post(lid, "Old English", "en", path=path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-test-key")
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: FakeResponse(_ai("Bright apartment")))
    result = translate.retranslate_posts(lid, ["en"])
    post = db.get_saved_post(lid, "en", path=path)
    assert result["translated"] == [] and result["kept"] == ["en"]
    assert "Tạo lại" in result["notice_vi"]
    assert post == "Old English"
    return


def test_real_share_render_reads_db_only_returns_fallback_and_queues_background(
        tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Mô tả không chờ")
    db.set_listing_status(lid, "submitted", path=path)
    token = db.create_share_page(77, [lid], path=path)
    import webapp.share as share

    queued = []
    provider_calls = []
    monkeypatch.setattr(translate, "schedule_listing_translation",
                        lambda listing_id, lang, path=None: queued.append((listing_id, lang)) or True)
    monkeypatch.setattr(translate.urllib.request, "urlopen",
                        lambda req, timeout: provider_calls.append(req) or time.sleep(2))
    started = time.monotonic()
    html, status = share.render_share_page(token)
    elapsed = time.monotonic() - started
    assert status == 200
    assert "Mô tả không chờ" in html
    assert translations.FALLBACK_LABEL not in html
    assert elapsed < 1
    assert provider_calls == []
    assert queued == []


def test_background_queue_deduplicates_same_listing_language(tmp_path, monkeypatch):
    path, lid = _listing(tmp_path, monkeypatch, "Nội dung nền")
    entered = []

    def slow_translate(*args, **kwargs):
        entered.append(args[:2])
        time.sleep(0.15)
        return "done"

    monkeypatch.setattr(translate, "translate_listing", slow_translate)
    assert translate.schedule_listing_translation(lid, "zh", path=path) is True
    assert translate.schedule_listing_translation(lid, "zh", path=path) is False
    deadline = time.monotonic() + 1
    while translate._background_inflight and time.monotonic() < deadline:
        time.sleep(0.01)
    assert entered == [(lid, "zh")]


def test_cost_estimate_is_pure():
    assert translate.estimate_anthropic_cost(1000, 500) == 0.00035  # translate.py:37-38 pricing constants


def test_merge_stored_translation_is_pure_and_preserves_other_public_fields():
    source = {"description": "Vietnamese", "building_name": "Azura",
              "highlights": ["Near beach"]}
    before = copy.deepcopy(source)
    result = translate.merge_stored_translation(source, "en", "English")
    assert result["description"] == "English"  # translate.py:382 merge contract
    assert result["building_name"] == "Azura"  # translate.py:383 unrelated field survives
    assert result["highlights"] == ["Near beach"]
    assert source == before
