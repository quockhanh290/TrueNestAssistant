"""ENREGRESS (Khanh 10/12): hoi quy cho moi thay doi tieng Anh da gop (BROKER-EN, LEGAL-EN, BOTLANG).

Chi them test, khong sua code san pham. Bo sung cho tests/test_broker_botlang_09_12.py nhung cho con thieu:
- cau Viet cua cong dong y va van ban phap ly Viet giu nguyen tung byte (hash do ngay 10/12 o 219c9c43^ va
  dfacfb24 trung nhau; doi cau Viet phai co Khanh duyet, roi cap nhat hash o day);
- ui_lang la ('', 'xx', 'EN', 'vi ') va dong tao truoc migration: moi tin bot ra tieng Viet;
- PUT /api/profile kieu cu (khong co ui_lang) tra dung {"ok": true} va khong dung toi ui_lang;
- POST /api/terms/accept khong gui lang: ghi ban Viet, khong doi ui_lang;
- nut cua tin dong y / tham gia nhom: dich chu thi dich, dich den (url, web_app) khong doi theo ngon ngu;
- mini app: tn3.lang la (rong, 'xx', 'EN', 'vi') ve y het khi chua chon ngon ngu.
"""
import hashlib
import shutil
import sqlite3
import sys
import pathlib
from contextlib import closing

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "consent"))

from consent_harness import BROKER_TOKEN, NEWB, app, new_broker, rw  # noqa: E402,F401
from test_consent_review_fixes import good_body, sign_init  # noqa: E402

# sha256[:16] cua ban Viet, do 10/12 (tools/enregress_consent_hash.py) o 219c9c43^ (truoc LEGAL-EN) va dfacfb24.
VI_TEXT_SHA = {
    "BTN": "a4a4e7277f4a7b95", "T-BRIDGE": "166f0f5ba8d25cdf", "T-GRACE-DM": "90994aecd285043c",
    "T-HOLD": "0e44607a1ff082e1", "T-HOLD-SHORT": "9977e1642771a4bb", "T-RECONSENT-FEE": "6496d42befe378ff",
    "T-START": "c015cc0af2bbbfd7", "T-THANKS": "8b6a27688889f719",
}
VI_DOC_SHA = {"tos": "9f442718b528f23e", "privacy": "47a85c071fd5daaf"}  # APPROVE15 15/12: them muc Che do thu ky (KHANH DUYET 15/12), ban 2026-12-15
ODD = ("", "xx", "EN", "vi ", "fr")


def _sha(v):
    v = v if isinstance(v, str) else repr(v)
    return hashlib.sha256(v.encode("utf-8")).hexdigest()[:16]


def _raw_ui_lang(uid, value):
    """Ghi thang gia tri la vao cot (gia lap du lieu cu/hong), bo qua set_broker_ui_lang."""
    from db.core import connect
    from core import broker_lang
    with closing(connect()) as conn:
        conn.execute("UPDATE brokers SET ui_lang = ? WHERE user_id = ?", (value, uid))
        conn.commit()
    broker_lang.forget()


# 1. Cau Viet giu nguyen tung byte ------------------------------------------------------------------------------------
def test_vietnamese_consent_texts_are_byte_identical():
    from account.consent_text import TEXTS
    got = {code: _sha(TEXTS[code]["vi"]) for code in TEXTS}
    assert got == VI_TEXT_SHA, "cau Viet cua cong dong y da doi: can Khanh duyet roi cap nhat hash"


def test_vietnamese_legal_documents_are_byte_identical(tmp_path):
    from db import consent
    from db.core import init_db
    path = str(tmp_path / "legal.db")
    init_db(path)
    assert (consent.TOS_VERSION, consent.PRIVACY_VERSION) == ("2026-12-15", "2026-12-15"), \
        "nang phien ban: do lai hash ban Viet (tools/enregress_consent_hash.py)"
    for doc, want in VI_DOC_SHA.items():
        assert _sha(consent._render_text(doc, "vi", path)) == want, doc


# 2. ui_lang la / dong cu -> tieng Viet --------------------------------------------------------------------------------
@pytest.mark.parametrize("value", ODD)
def test_odd_stored_ui_lang_speaks_vietnamese(rw, value):
    from core import broker_lang as bl
    from account.consent_gate import code_lang
    from account.consent_text import TEXTS
    from account import groupgate_text as gt
    from core import group_gate
    rw.named_broker(NEWB)
    _raw_ui_lang(NEWB, value)
    assert bl.broker_lang(NEWB) == "vi"
    assert {code: code_lang(NEWB, code) for code in TEXTS} == {code: "vi" for code in TEXTS}
    for vi in list(bl.table()):
        if not any(s in vi for s in ("{pn}", "{Pn}", "<<pn>>", "<<Pn>>")):
            assert bl.bt(NEWB, vi) == vi
    key = "BOT_REFUSE" if group_gate.invite_link() else "BOT_REFUSE_NO_LINK"
    assert group_gate.bot_refusal_text(NEWB) == gt.text(key, "vi")


def test_broker_row_from_before_the_migration_reads_vietnamese(tmp_path):
    from db.core import get_broker_ui_lang, normalize_ui_lang
    path = str(tmp_path / "old.db")
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE brokers (user_id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO brokers(user_id, name) VALUES (7, 'cu')")
        conn.commit()
    assert get_broker_ui_lang(7, path=path) == "vi"
    assert [normalize_ui_lang(v) for v in (None, "", "xx", "EN", 1)] == ["vi"] * 5


# 7. PUT /api/profile kieu cu ----------------------------------------------------------------------------------------------
def test_old_profile_payload_still_works_and_leaves_ui_lang_alone(rw, app):
    from db.core import get_broker_ui_lang, set_broker_ui_lang
    rw.named_broker(NEWB)
    set_broker_ui_lang(NEWB, "en")
    code, body = app.call("PUT", "/api/profile", uid=NEWB, token=BROKER_TOKEN,
                          body={"fields": {"display_name": "Ten Moi"}})
    assert (code, body) == (200, {"ok": True})
    assert get_broker_ui_lang(NEWB) == "en", "payload khong co ui_lang khong duoc ghi de"
    code, body = app.call("PUT", "/api/profile", uid=NEWB, token=BROKER_TOKEN,
                          body={"fields": {"ui_lang": "vi", "display_name": "Ten Hai"}})
    assert code == 200 and body.get("ui_lang") == "vi"
    assert get_broker_ui_lang(NEWB) == "vi"
    code, _ = app.call("PUT", "/api/profile", uid=NEWB, token=BROKER_TOKEN, body={"fields": {}})
    assert code == 400


# 5. dong y khong gui lang (ban app cu) ---------------------------------------------------------------------------------
def test_accept_without_lang_stores_vietnamese_and_keeps_ui_lang(rw, app):
    from db.core import get_broker_ui_lang, set_broker_ui_lang
    new_broker(rw)
    set_broker_ui_lang(NEWB, "en")
    body = good_body()
    assert "lang" not in body
    code, _ = app.call("POST", "/api/terms/accept", init=sign_init(NEWB, "en"), body=body)
    assert code == 200
    rows = [(r["doc"], r["lang"]) for r in rw.q(
        "SELECT t.doc, t.lang FROM broker_consent c JOIN consent_texts t ON t.id = c.text_id "
        "WHERE c.broker_id = ? ORDER BY t.doc", NEWB)]
    assert rows == [("privacy", "vi"), ("tos", "vi")]
    assert get_broker_ui_lang(NEWB) == "en"


def test_vietnamese_accept_stores_the_same_hash_as_the_vietnamese_render(rw, app):
    new_broker(rw)
    code, _ = app.call("POST", "/api/terms/accept", init=sign_init(NEWB, "vi"), body=dict(good_body(), lang="vi"))
    assert code == 200
    rows = rw.q("SELECT t.doc, t.sha256, t.body FROM broker_consent c JOIN consent_texts t ON t.id = c.text_id "
                "WHERE c.broker_id = ? ORDER BY t.doc", NEWB)
    assert len(rows) == 2
    for r in rows:
        assert hashlib.sha256(r["body"].encode("utf-8")).hexdigest() == r["sha256"]


# 3. nut: chu theo ngon ngu, dich den khong doi -------------------------------------------------------------------------
def _targets(markup):
    out = []
    for row in markup.inline_keyboard:
        for b in row:
            out.append((b.callback_data, b.url, getattr(b.web_app, "url", None)))
    return out


def test_button_targets_do_not_depend_on_language(monkeypatch):
    from account.consent_gate import terms_markup
    from core import group_gate
    assert _targets(terms_markup("vi")) == _targets(terms_markup("en"))
    monkeypatch.setattr(group_gate, "invite_link", lambda: "https://t.me/+x")
    assert _targets(group_gate.join_markup("vi")) == _targets(group_gate.join_markup("en"))


# 2. mini app: tn3.lang la -> ve y het mac dinh -------------------------------------------------------------------------
@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
@pytest.mark.timeout(120)
def test_miniapp_odd_tn3_lang_renders_like_no_choice(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "tests"))
    import test_broker_en_03_12 as en
    import test_v3_n1 as n1
    monkeypatch.setattr(n1, "DRIVER", n1.DRIVER.replace(en._OLD_Q, en._NEW_Q))
    from webapp import broker_text
    table = tmp_path / "i18n-en.js"
    table.write_text(broker_text.js_source(), encoding="utf-8")
    for path in ("/settings", "/listings/1"):
        base = en.render(tmp_path, path, "data", str(table), prefs={})["html"]
        assert base and en.vietnamese_left(base)
        for value in ("", "xx", "EN", "vi"):
            got = en.render(tmp_path, path, "data", str(table), prefs={"tn3.lang": value})["html"]
            assert got == base, (path, value)
