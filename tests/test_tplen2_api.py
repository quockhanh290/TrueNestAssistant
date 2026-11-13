"""TPLEN part 2 acceptance (server side): the language facts the mini app's VI | EN
switch needs, from one shared rule for bot, API and fill().

Spec: .coord/tplen2/spec.md section 1. Part 1 rules: .coord/tplen/spec.md section 4
(owner 08/11: saved client language en/ko/zh/ru -> en; vi, none saved or no client -> vi;
explicit lang wins).

ACCEPTANCE FILE: Codex must not edit, rename, skip or xfail these tests.
"""
import pytest

from listings import templates_core
from webapp import api_templates

from test_tplen import EXPECTED_EN, EXPECTED_VI, KEYS, _bot_use, _seed


LANGS = [("en", "en"), ("ko", "en"), ("zh", "en"), ("ru", "en"), ("vi", "vi"), (None, "vi")]


@pytest.mark.parametrize("language, expected", LANGS)
def test_context_tells_saved_and_default_language(tmp_path, monkeypatch, language, expected):
    """RED before part 2: context has no client.language / default_lang / lang_requested,
    so the mini app cannot write "Theo ngôn ngữ của khách (English)" or
    "Khách chưa có ngôn ngữ" without guessing."""
    broker_id, client_id, _lid, _custom = _seed(tmp_path, monkeypatch, language)
    data, status = api_templates.list_templates_api(broker_id, client_id)
    assert status == 200
    ctx = data["context"]
    assert ctx["client"]["id"] == client_id
    assert ctx["client"]["language"] == language
    assert ctx["default_lang"] == expected
    assert ctx["lang_requested"] is None


@pytest.mark.parametrize("lang, echoed", [("en", "en"), ("vi", "vi"), ("xx", None), ("ko", None), (None, None)])
def test_lang_requested_echoes_only_valid_choice(tmp_path, monkeypatch, lang, echoed):
    """RED before part 2: no lang_requested field. A strange lang (xx, ko) counts as no
    choice, the same way fill() treats it (part 1 section 2)."""
    broker_id, client_id, _lid, _custom = _seed(tmp_path, monkeypatch, "en")
    data, _ = api_templates.list_templates_api(broker_id, client_id, None, lang=lang)
    assert data["context"]["lang_requested"] == echoed
    assert data["context"]["default_lang"] == "en"      # the client's default does not move
    want = echoed or "en"
    baogia = [i for i in data["items"] if i["key"] == "baogia"][0]
    assert baogia["lang"] == want


def test_no_client_context_defaults_to_vietnamese(tmp_path, monkeypatch):
    """RED before part 2: no default_lang field when no client is chosen."""
    broker_id, _cid, listing_id, _custom = _seed(tmp_path, monkeypatch, "en")
    data, _ = api_templates.list_templates_api(broker_id, None, listing_id)
    assert data["context"]["client"] is None
    assert data["context"]["default_lang"] == "vi"
    assert data["context"]["lang_requested"] is None


@pytest.mark.parametrize("language, expected", LANGS)
def test_shared_default_rule_for_bot_api_and_fill(language, expected):
    """RED before part 2: templates_core.default_lang does not exist (fill computes the
    default inline). One function is the only place the default is decided."""
    assert templates_core.default_lang({"language": language} if language else {}) == expected
    assert templates_core.default_lang(None) == "vi"


def test_fill_and_api_both_take_the_default_from_the_shared_function(tmp_path, monkeypatch):
    """RED before part 2: default_lang does not exist, so the patch raises.
    After: forcing the shared function to answer "en" flips fill(), the API item and the
    API context for a Vietnamese client together - proof no caller decides on its own."""
    broker_id, client_id, _lid, _custom = _seed(tmp_path, monkeypatch, "vi")
    monkeypatch.setattr(templates_core, "default_lang", lambda client: "en")
    assert templates_core.fill(broker_id, "baogia", client_id=client_id)["lang"] == "en"
    data, _ = api_templates.list_templates_api(broker_id, client_id)
    assert data["context"]["default_lang"] == "en"
    assert [i for i in data["items"] if i["key"] == "baogia"][0]["filled"] == EXPECTED_EN["baogia"]


@pytest.mark.parametrize("language, expected", LANGS)
def test_bot_equals_web_for_the_same_client_without_a_choice(tmp_path, monkeypatch, language, expected):
    """Bot = web (GREEN guard from part 1, kept so part 2 cannot split them; the
    context.default_lang assertion is RED before part 2). Same client, no manual choice:
    the bot view, the API item, fill() and context.default_lang agree on language and text."""
    broker_id, client_id, _lid, _custom = _seed(tmp_path, monkeypatch, language)
    want = EXPECTED_EN if expected == "en" else EXPECTED_VI
    data, _ = api_templates.list_templates_api(broker_id, client_id)
    web = {i["key"]: i for i in data["items"]}
    for key in KEYS:
        text, _callbacks = _bot_use(broker_id, f"tpl:use:{key}@{client_id}")
        core = templates_core.fill(broker_id, key, client_id=client_id)
        assert core["lang"] == web[key]["lang"] == expected, (language, key)
        assert core["filled"] == web[key]["filled"] == want[key], (language, key)
        assert web[key]["filled"] in text, (language, key)
    assert data["context"]["default_lang"] == expected


def test_custom_template_has_one_language_whatever_the_client(tmp_path, monkeypatch):
    """GREEN guard (part 1): a broker's own template offers no switch, so the mini app
    must draw no VI | EN bar for it."""
    broker_id, client_id, _lid, custom_id = _seed(tmp_path, monkeypatch, "en")
    data, _ = api_templates.list_templates_api(broker_id, client_id, None, lang="en")
    custom = [i for i in data["items"] if i["key"] == custom_id][0]
    assert custom["langs"] == ["vi"] and custom["lang"] == "vi"
