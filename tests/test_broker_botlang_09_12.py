"""BOTLANG 09/12 (Khanh 09/12 bỏ TERMSLANG): the broker bot speaks the language the broker chose in the mini app.

- brokers.ui_lang ('vi' default), written by PUT /api/profile {fields: {ui_lang}} and by the terms page;
- core.broker_lang.broker_lang / bt: approved English only, else Vietnamese; Telegram's language_code never read;
- consent gate, consent outbox, group gate follow it; the consent record keeps the language of the text shown.
"""
import asyncio
import inspect
import json
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import types
from contextlib import closing

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "consent"))

from consent_harness import (  # noqa: E402
    BROKER_TOKEN, NEWB, RecBot, app, message_update, new_broker, rw, run_gate,  # noqa: F401
)
from test_consent_review_fixes import good_body, run_outbox_job, sign_init  # noqa: E402

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def _texts():
    from account.consent_text import TEXTS
    return TEXTS


def _set_lang(uid, lang):
    from db.core import set_broker_ui_lang
    set_broker_ui_lang(uid, lang)


# 1. migration ------------------------------------------------------------------------------------------------------
def test_migration_runs_twice_and_defaults_to_vi(tmp_path):
    from db.core import _migrate_broker_ui_lang
    path = tmp_path / "m.db"
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE brokers (user_id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO brokers(user_id, name) VALUES (1, 'old')")
        _migrate_broker_ui_lang(conn)
        _migrate_broker_ui_lang(conn)              # second run: no error, no second column
        conn.execute("INSERT INTO brokers(user_id, name) VALUES (2, 'new')")
        cols = [r[1] for r in conn.execute("PRAGMA table_info(brokers)")]
        assert cols.count("ui_lang") == 1
        assert [r[0] for r in conn.execute("SELECT ui_lang FROM brokers ORDER BY user_id")] == ["vi", "vi"]
    with closing(sqlite3.connect(path)) as conn:   # no brokers table: nothing to do, no error
        conn.execute("DROP TABLE brokers")
        _migrate_broker_ui_lang(conn)


def test_get_set_only_vi_en(rw):
    from db.core import get_broker_ui_lang, set_broker_ui_lang
    rw.named_broker(NEWB)
    assert get_broker_ui_lang(NEWB) == "vi"
    assert get_broker_ui_lang(99999999) == "vi"            # unknown broker
    assert get_broker_ui_lang("abc") == "vi"
    assert set_broker_ui_lang(NEWB, "en") is True
    assert set_broker_ui_lang(NEWB, "en") is False         # unchanged: no write
    assert get_broker_ui_lang(NEWB) == "en"
    for bad in ("fr", "", None, "EN"):
        with pytest.raises(ValueError):
            set_broker_ui_lang(NEWB, bad)
    assert get_broker_ui_lang(NEWB) == "en"


# 2. PUT /api/profile -------------------------------------------------------------------------------------------------
def test_put_profile_accepts_en_vi_and_refuses_other_values(rw, app):
    rw.named_broker(NEWB)
    put = lambda fields: app.call("PUT", "/api/profile", uid=NEWB, token=BROKER_TOKEN, body={"fields": fields})  # noqa: E731
    code, body = put({"ui_lang": "en"})
    assert code == 200 and body.get("ui_lang") == "en", body
    code, prof = app.call("GET", "/api/profile", uid=NEWB, token=BROKER_TOKEN)
    assert code == 200 and prof["ui_lang"] == "en"
    from core.broker_lang import broker_lang
    assert broker_lang(NEWB) == "en"
    code, _ = put({"ui_lang": "vi"})
    assert code == 200
    assert broker_lang(NEWB) == "vi", "the webapp write must clear the cache of this process"
    for bad in ("fr", "", None, 1, ["en"]):
        code, body = put({"ui_lang": bad})
        assert code == 400 and body.get("field") == "ui_lang", (bad, body)
    code, prof = app.call("GET", "/api/profile", uid=NEWB, token=BROKER_TOKEN)
    assert prof["ui_lang"] == "vi"
    # a refused other field writes nothing, ui_lang included
    code, _ = put({"ui_lang": "en", "bio": "x" * 5000})
    assert code == 400
    assert app.call("GET", "/api/profile", uid=NEWB, token=BROKER_TOKEN)[1]["ui_lang"] == "vi"


# 3. bt() ------------------------------------------------------------------------------------------------------------
def test_bt_english_only_with_an_approved_text(rw, monkeypatch):
    from core import broker_lang as bl
    rw.named_broker(NEWB)
    thanks = _texts()["T-THANKS"]
    assert bl.bt(NEWB, thanks["vi"]) == thanks["vi"]                       # default vi
    _set_lang(NEWB, "en")
    assert bl.bt(NEWB, thanks["vi"]) == thanks["en"]                       # en + approved text
    assert bl.bt(NEWB, "Câu chưa có bản dịch nào.") == "Câu chưa có bản dịch nào."   # en, no text -> vi
    _set_lang(NEWB, "vi")
    assert bl.bt(NEWB, thanks["vi"]) == thanks["vi"]
    # pronoun slots: vi = his own address, en = «you»; {name} slots filled after
    monkeypatch.setitem(bl.table(), "<<Pn>> xem {n} căn nhé {pn}.", "{Pn} have {n} listings, {pn}.")
    vi = bl.bt(NEWB, "<<Pn>> xem {n} căn nhé {pn}.", n=3)
    from db.brokers import broker_pronoun
    pn = broker_pronoun(NEWB)
    assert vi == f"{pn[:1].upper() + pn[1:]} xem 3 căn nhé {pn}."
    _set_lang(NEWB, "en")
    assert bl.bt(NEWB, "<<Pn>> xem {n} căn nhé {pn}.", n=3) == "You have 3 listings, you."


def test_bot_table_holds_only_already_approved_english():
    """No new English this round: every BOT_EN value is an English text that already sits in an approved table."""
    from core import broker_lang as bl
    from account import groupgate_text
    from moderation import broker_offtopic
    known = {v["en"] for v in _texts().values() if "en" in v}
    known |= {v["en"] for v in groupgate_text.TEXTS.values() if "en" in v}
    known |= {broker_offtopic.REDIRECT["en"], broker_offtopic.REDIRECT_BESIDE["en"]}
    from core import bot_text_en_enall, bot_text_en_intake      # ENALL / ENALL2 12/12: Khanh duyệt trước
    known |= {en for _, en in bot_text_en_enall.PAIRS} | {en for _, en in bot_text_en_intake.PAIRS}
    table = dict(bl.table())
    assert table, "the table must not be empty (consent texts at least)"
    assert set(table.values()) <= known


def test_cache_is_short_and_cleared_by_set(rw, monkeypatch):
    from core import broker_lang as bl
    rw.named_broker(NEWB)
    reads = []
    import db.core as dbc
    real = dbc.get_broker_ui_lang
    monkeypatch.setattr(dbc, "get_broker_ui_lang", lambda *a, **k: reads.append(1) or real(*a, **k))
    bl.forget()
    for _ in range(5):
        bl.broker_lang(NEWB)
    assert len(reads) == 1, "one DB read for five messages"
    _set_lang(NEWB, "en")
    assert bl.broker_lang(NEWB) == "en" and len(reads) == 2


# 4. language_code is never read in the new path ----------------------------------------------------------------------
def _code_only(src):
    """Python source without docstrings and comments (ast.unparse drops comments); string literals in code stay,
    so getattr(user, "language_code") would still be caught."""
    import ast
    import textwrap
    tree = ast.parse(textwrap.dedent(src))
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (isinstance(body, list) and body and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str)):
            body[0] = ast.Pass()
    return ast.unparse(tree)


def test_no_telegram_language_code_in_the_new_path():
    from core import broker_lang as bl, group_gate
    from account import consent_gate
    import db.core as dbc
    from webapp import api_clients_deals as acd
    sources = {
        "core/broker_lang.py": (ROOT / "core" / "broker_lang.py").read_text(encoding="utf-8"),
        "consent_gate._lang": inspect.getsource(consent_gate._lang),
        "consent_gate.code_lang": inspect.getsource(consent_gate.code_lang),
        "group_gate._lang": inspect.getsource(group_gate._lang),
        "group_gate.send_refusal": inspect.getsource(group_gate.send_refusal),
        "db.core ui_lang": inspect.getsource(dbc.get_broker_ui_lang) + inspect.getsource(dbc.set_broker_ui_lang),
        "update_profile_api": inspect.getsource(acd.update_profile_api),
        "theme.js": (ROOT / "webapp" / "static" / "v3" / "theme.js").read_text(encoding="utf-8"),
    }
    for name, src in sources.items():
        code = src if name.endswith(".js") else _code_only(src)
        for word in ("language_code", "languageCode", "language_from_code", "initDataUnsafe"):
            assert word not in code, (name, word)
    assert bl.broker_lang(None) == "vi"
    # the scan can be red: real use survives _code_only, a docstring mention does not
    assert "language_code" in _code_only('def f(u):\n    """language_code"""\n    return getattr(u, "language_code")')
    assert "language_code" not in _code_only('def f(u):\n    """language_code"""\n    return 1  # language_code')


# 5. consent flow -----------------------------------------------------------------------------------------------------
def _gate_texts(rw, ui_lang, tg_code):
    new_broker(rw)
    if ui_lang:
        _set_lang(NEWB, ui_lang)
    bot = RecBot()
    assert run_gate(message_update(bot, NEWB, "/start", code=tg_code), bot) is True
    return bot.sends(NEWB)


def _check_en_gate(rw):
    sends = _gate_texts(rw, "en", "vi")
    assert [c["text"] for c in sends] == [_texts()["T-START"]["en"]], sends
    btn = sends[0]["markup"].inline_keyboard[0][0].text
    assert btn == _texts()["BTN"]["en"]


def test_english_broker_gets_the_english_terms_message(rw):
    _check_en_gate(rw)


def test_vietnamese_broker_with_english_telegram_stays_vietnamese(rw):
    sends = _gate_texts(rw, None, "en")
    assert [c["text"] for c in sends] == [_texts()["T-START"]["vi"]]
    assert sends[0]["markup"].inline_keyboard[0][0].text == _texts()["BTN"]["vi"]


def _stored(rw):
    return [(r["doc"], r["lang"]) for r in rw.q(
        "SELECT t.doc, t.lang FROM broker_consent c JOIN consent_texts t ON t.id = c.text_id "
        "WHERE c.broker_id = ? ORDER BY t.doc", NEWB)]


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_accept_stores_the_shown_language_and_thanks_in_it(rw, app, monkeypatch, lang):
    new_broker(rw)
    code, _ = app.call("POST", "/api/terms/accept", init=sign_init(NEWB, "vi" if lang == "en" else "en"),
                       body=dict(good_body(), lang=lang))
    assert code == 200
    assert _stored(rw) == [("privacy", lang), ("tos", lang)]
    from db.core import get_broker_ui_lang
    assert get_broker_ui_lang(NEWB) == lang
    bot = RecBot()
    run_outbox_job(monkeypatch, bot)
    assert bot.sends(NEWB)[0]["text"] == _texts()["T-THANKS"][lang]


# 6. group gate (private messages to one person) -----------------------------------------------------------------------
def test_group_gate_refusal_follows_the_broker(rw, monkeypatch):
    from core import group_gate
    from account import groupgate_text as gt
    rw.named_broker(NEWB)
    monkeypatch.setattr(group_gate, "invite_link", lambda: "https://t.me/+x")
    assert group_gate.bot_refusal_text(NEWB) == gt.TEXTS["BOT_REFUSE"]["vi"]
    _set_lang(NEWB, "en")
    assert group_gate._lang(types.SimpleNamespace(id=NEWB, language_code="vi")) == "en"
    assert group_gate.bot_refusal_text(NEWB) == gt.TEXTS["BOT_REFUSE"]["en"]
    bot = RecBot()
    monkeypatch.setattr(group_gate, "notice_due", lambda uid: True)
    assert asyncio.run(group_gate.send_refusal(bot, NEWB)) is True
    sent = bot.sends(NEWB)[0]
    assert sent["text"] == gt.TEXTS["BOT_REFUSE"]["en"]
    assert sent["markup"].inline_keyboard[0][0].text == gt.TEXTS["JOIN_BUTTON"]["en"]
    text, _ = group_gate.join_welcome(NEWB)     # no approved English: stays Vietnamese
    assert "{pn}" not in text and "{Pn}" not in text and "you" not in text.lower().split()


# 7. a mutation: the check above must turn red when the gate ignores the stored language ------------------------------
def test_mutation_gate_ignoring_ui_lang_is_caught(rw, monkeypatch):
    from account import consent_gate
    monkeypatch.setattr(consent_gate, "_lang", lambda update: "vi")      # the old TERMSLANG behaviour
    with pytest.raises(AssertionError):
        _check_en_gate(rw)


# 8. mini app (node) --------------------------------------------------------------------------------------------------
_JS = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[2], 'utf8');
const scen = JSON.parse(process.argv[3]);
const store = Object.assign({}, scen.store || {});
const calls = [];
let reloads = 0;
async function load() {
  const win = {
    TrueNestPlatform: {
      prefGet: k => (k in store ? store[k] : null),
      prefSet: (k, v) => { store[k] = String(v); },
      prefLoad: (keys, cb) => setTimeout(cb, 0),
      reloadPage: () => { reloads++; },
    },
    TrueNestUI: { lang: () => 'vi' },
    TrueNestI18nEN: {},
    TrueNestAPI: { setUiLang: lang => { calls.push(lang); return scen.fail ? Promise.reject(new Error('net')) : Promise.resolve({ ok: true }); } },
  };
  const doc = { documentElement: { setAttribute() {} } };
  vm.runInNewContext(src, { window: win, document: doc, setTimeout, Promise });
  await new Promise(r => setTimeout(r, 30));
  return win;
}
(async () => {
  const out = { loads: [] };
  for (let i = 0; i < (scen.loads || 1); i++) {
    const win = await load();
    if (scen.choose && i === 0) { win.TrueNestTheme.choose('lang', scen.choose); await new Promise(r => setTimeout(r, 30)); }
    out.loads.push(calls.slice());
  }
  out.store = store; out.reloads = reloads;
  console.log(JSON.stringify(out));
})();
"""


def _run_js(tmp_path, scen):
    script = tmp_path / "botlang_theme.js"
    script.write_text(_JS, encoding="utf-8")
    res = subprocess.run(["node", str(script), str(ROOT / "webapp" / "static" / "v3" / "theme.js"), json.dumps(scen)],
                         capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


@needs_node
def test_js_settings_choice_calls_the_api(tmp_path):
    out = _run_js(tmp_path, {"store": {}, "choose": "en"})
    assert out["loads"][0] == ["en"]
    assert out["store"]["tn3.lang"] == "en" and out["store"]["tn3local.langSynced"] == "en"


@needs_node
def test_js_startup_sync_runs_once(tmp_path):
    out = _run_js(tmp_path, {"store": {"tn3.lang": "en"}, "loads": 3})
    assert out["loads"] == [["en"], ["en"], ["en"]], "one push on the first start, none after"


@needs_node
def test_js_startup_sync_retries_after_a_network_error_and_never_pushes_without_a_choice(tmp_path):
    out = _run_js(tmp_path, {"store": {"tn3.lang": "en"}, "loads": 2, "fail": True})
    assert out["loads"] == [["en"], ["en", "en"]], "a failed push is retried on the next start"
    assert "tn3local.langSynced" not in out["store"]
    out = _run_js(tmp_path, {"store": {}, "loads": 2})
    assert out["loads"] == [[], []], "never chose a language: nothing is pushed (the server keeps its value)"


def test_api_layer_has_the_call_and_pages_do_not_fetch():
    api = (ROOT / "webapp" / "static" / "v2" / "api2.js").read_text(encoding="utf-8")
    assert "setUiLang: function (lang) { return request('PUT', '/api/profile', null, { fields: { ui_lang: lang } }); }" in api
    theme = (ROOT / "webapp" / "static" / "v3" / "theme.js").read_text(encoding="utf-8")
    assert "fetch(" not in theme and "window.Telegram" not in theme
