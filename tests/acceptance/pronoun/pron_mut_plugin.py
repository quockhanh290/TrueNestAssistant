"""In-process mutations of the PRONOUN reference fix (pytest plugin).

MUT=<name> picks one. Product files on disk are never edited: Python is
patched in the process; for JS and the static scanners a mutated copy of the
tree goes to a temp folder and the test reads that copy (pron_scan.ROOT /
test_pron_miniapp.V2 repointed).
"""
import os
import re
import shutil
import tempfile
from pathlib import Path

import pytest

MUT = os.environ.get("MUT", "")


def _tree_copy(edits):
    """Copy the product .py/.js files to a temp tree and apply text edits."""
    import pron_scan
    src = pron_scan.ROOT
    dst = Path(tempfile.mkdtemp(prefix="pronmut_"))
    for d in ("", "db", "webapp", "webapp/static/v2", "scripts/dev"):
        (dst / d).mkdir(parents=True, exist_ok=True)
        for f in os.listdir(src / d if d else src):
            if f.endswith((".py", ".js")):
                shutil.copy2(src / d / f, dst / d / f)
    (dst / "tests").mkdir(exist_ok=True)
    if (src / "tests" / "test_pron_check.py").exists():
        shutil.copy2(src / "tests" / "test_pron_check.py", dst / "tests" / "test_pron_check.py")
    for rel, old, new in edits:
        p = dst / rel
        s = p.read_text(encoding="utf-8")
        assert old in s, (rel, old)
        p.write_text(s.replace(old, new, 1), encoding="utf-8")
    return dst


@pytest.fixture(autouse=True)
def _mutate(monkeypatch):
    import db
    import db.brokers as brokers
    if MUT == "domain_unset_anh":
        orig = brokers.broker_pronoun_choice
        for mod in (brokers, db):
            monkeypatch.setattr(mod, "broker_pronoun",
                                lambda broker_id=None, broker=None: orig(broker_id, broker) or "anh",
                                raising=False)
    elif MUT == "utils_own_rule":
        from core import utils
        monkeypatch.setattr(utils, "get_pronoun",
                            lambda uid, broker=None: ((broker if broker is not None else db.get_broker(uid)) or {}).get("pronoun") or "bạn")
    elif MUT == "profile_no_address":
        import webapp.api_clients_deals as acd
        orig = acd.get_profile_api

        def no_addr(*a, **k):
            out = orig(*a, **k)
            body = out[0] if isinstance(out, tuple) else out
            if isinstance(body, dict):
                body.pop("address", None)
            return out
        monkeypatch.setattr(acd, "get_profile_api", no_addr)
        import sys
        for name in ("api_clients_deals", "webapp.api_clients_deals"):
            m = sys.modules.get(name)
            if m is not None:
                monkeypatch.setattr(m, "get_profile_api", no_addr)
    elif MUT == "booking_note_fixed":
        import db.share as share
        monkeypatch.setattr(share, "pending_viewing_no_time_note",
                            lambda broker_id: "Khách chưa chọn giờ, anh gọi khách để chốt giờ.")
    elif MUT == "pilot_end_fixed":
        from account import feat_payment
        orig = feat_payment.pilot_ended_text
        monkeypatch.setattr(feat_payment, "pilot_ended_text",
                            lambda plan, broker_id: orig(plan, broker_id).replace(
                                brokers.broker_pronoun(broker_id), "anh"))
    elif MUT == "render_off":
        monkeypatch.setattr(brokers, "render_address", lambda text, broker_id=None, word=None: text)
    elif MUT == "spam_text_fixed":
        import db.spam as spam
        orig = spam.spam_violation_message
        monkeypatch.setattr(spam, "spam_violation_message",
                            lambda *a, **k: orig(*a, **k).replace("⟨P⟩", "Anh").replace("⟨p⟩", "anh"))
        monkeypatch.setattr(db, "spam_violation_message", spam.spam_violation_message)
    elif MUT == "group_back":
        import inspect
        import textwrap
        from broker_clients import feat_match
        fn = inspect.unwrap(feat_match._reveal_contacts)
        src = textwrap.dedent(inspect.getsource(fn))
        assert "2 bạn" in src
        ns = {}
        exec(compile(src.replace("2 bạn", "2 anh"), feat_match.__file__, "exec"), feat_match.__dict__, ns)
        monkeypatch.setattr(feat_match, "_reveal_contacts", ns["_reveal_contacts"])
    elif MUT == "unregistered_back":
        orig = brokers.broker_pronoun_choice

        def bp(broker_id=None, broker=None):
            row = broker if broker is not None else (db.get_broker(broker_id) if broker_id else None)
            return orig(broker_id, broker) or ("bạn" if row else "anh/chị")
        for mod in (brokers, db):
            monkeypatch.setattr(mod, "broker_pronoun", bp, raising=False)
    elif MUT in ("gate_no_renter_site", "gate_c9_reports_old", "gate_reason_empty", "gate_no_c9"):
        edits = {
            "gate_no_renter_site": [("scripts/dev/pron_check.py",
                                     '    ("db/send_message.py", "build_client_message"): "message the broker sends to the renter",\n', "")],
            "gate_c9_reports_old": [("scripts/dev/pregate.py", "for r in head if (r[2], r[3]) not in old]", "for r in head]")],
            "gate_reason_empty": [("scripts/dev/pron_check.py", '"fellow brokers (anh em)"', '""')],
            "gate_no_c9": [("scripts/dev/pregate.py", '"C8", "C9")', '"C8")')],
        }[MUT]
        dst = _tree_copy(edits)
        import sys
        mod = sys.modules.get("test_pron_gate")
        if mod is not None:
            monkeypatch.setattr(mod, "ROOT", dst)
    elif MUT in ("js_no_cache_read", "js_no_cache_write", "js_offline_resets"):
        edits = {
            "js_no_cache_read": [("webapp/static/v2/router.js", "if (kept) root.TrueNestUI.setAddress(kept);", "")],
            "js_no_cache_write": [("webapp/static/v2/router.js", " if (PF.prefSet) PF.prefSet('address', p.address);", "")],
            "js_offline_resets": [("webapp/static/v2/router.js",
                                   "PF.prefSet('address', p.address); }\n      }, function () {});\n",
                                   "PF.prefSet('address', p.address); }\n      }, function () { root.TrueNestUI.setAddress('b\\u1ea1n'); });\n")],
        }[MUT]
        dst = _tree_copy(edits)
        import sys
        mod = sys.modules.get("test_pron_miniapp")
        if mod is not None:
            monkeypatch.setattr(mod, "V2", dst / "webapp" / "static" / "v2")
    elif MUT in ("js_setaddress_noop", "js_no_profile_read", "js_no_say"):
        import pron_scan
        edits = {
            "js_setaddress_noop": [("webapp/static/v2/ui2.js",
                                    "if (typeof w === 'string' && w) ADDRESS = w;", "")],
            "js_no_profile_read": [("webapp/static/v2/router.js",
                                    "root.TrueNestAPI.profile().then", "Promise.reject().then")],
            "js_no_say": [("webapp/static/v2/ui2.js",
                           "function errorText(e) { return say(errorText0(e)); }",
                           "function errorText(e) { return errorText0(e); }")],
        }[MUT]
        dst = _tree_copy(edits)
        import sys
        mod = sys.modules.get("test_pron_miniapp")
        if mod is not None:
            monkeypatch.setattr(mod, "V2", dst / "webapp" / "static" / "v2")
    elif MUT in ("column_read_back", "literal_back", "second_rule_back"):
        import pron_scan
        edits = {
            "column_read_back": [("bot.py", "pn = db.brokers.broker_pronoun(uid)",
                                  'pn = (db.get_broker(uid) or {}).get("pronoun") or "bạn"')],
            "literal_back": [("intake/feat_intake.py", "⟨P⟩ trả lời tin nhắn trên giúp em trước nhé",
                              "Anh trả lời tin nhắn trên giúp em trước nhé")],
            "second_rule_back": [("core/hints.py", "pronoun=db.brokers.P_MARK", 'pronoun="anh"')],
        }[MUT]
        dst = _tree_copy(edits)
        monkeypatch.setattr(pron_scan, "ROOT", dst)
        import sys
        for name in ("test_pron_inventory", "test_pron_column"):
            m = sys.modules.get(name)
            if m is not None and hasattr(m, "_by_file"):
                m._by_file.cache_clear()
        orig_al = pron_scan.address_literals
        orig_cr = pron_scan.column_reads
        orig_sr = pron_scan.second_rule_literals
        monkeypatch.setattr(pron_scan, "address_literals", lambda root=None: orig_al(dst))
        monkeypatch.setattr(pron_scan, "column_reads", lambda root=None: orig_cr(dst))
        monkeypatch.setattr(pron_scan, "second_rule_literals", lambda root=None: orig_sr(dst))
        for name in ("test_pron_column",):
            m = sys.modules.get(name)
            if m is not None:
                monkeypatch.setattr(m, "column_reads", pron_scan.column_reads)
    yield
