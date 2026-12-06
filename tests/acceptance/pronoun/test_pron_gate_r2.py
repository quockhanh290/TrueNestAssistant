"""PRONOUN-1 part a, gate round 2: deciding tests (rule G1, items of
_gate_pronoun1a_round2.md in the lane worktree).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything here; make the tests pass in product code.

The owner rule (21/10, 23/10) is unchanged from round 0: the sentence of main
d8ef632 stays as it is and only the address word changes; the word comes from
db.brokers.broker_pronoun of the broker who reads the message; a word that
starts a sentence is capitalised and a word inside a sentence is not. Each
strict xfail below is red on the lane at round 2 (measured by the gate on
24/10) and turns green when the item is fixed.
"""
import _layout  # reorg: topic dirs on sys.path
import ast
import re
from pathlib import Path

import pytest

from core import config
import db
from listings import feat_listings
from account import feat_payment
from account import feat_referral
from intake import followup
from core import hints
from core import utils
from db import listing_rules
from pron_harness import FakeChat, FakeMessage, FakeUser, Harness, run

XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="PRONOUN-1a gate round 2 item")

ROOT = Path(__file__).resolve().parents[3]
PART_B = {"intake/parser.py", "broker_clients/client_request.py", "core/config.py", "broker_clients/feat_clients.py",
          "db/client_rules.py", "db/clients.py", "db/match.py", "db/matching.py",
          "webapp/api.py"}

# taken before Harness replaces them with a no-op
_REAL_HINT = utils.maybe_send_hint
_REAL_HINT_TO_CHAT = utils.maybe_send_hint_to_chat


def W(p):
    return p or "anh/chị"


def C(p):
    return W(p).capitalize()


def product_files():
    files = sorted([*_layout.root_py(ROOT, "*.py"), *ROOT.glob("db/*.py"), *ROOT.glob("webapp/*.py")])
    assert len(files) > 50, files
    return [f for f in files if f.relative_to(ROOT).as_posix() not in PART_B]


def _callee(node):
    f = node.func
    return f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")


def _collect(bad, where, p, got, want):
    if got != want:
        bad.append((where, W(p), got, want))


# A capitalised word inside a sentence: after a lower-case letter, or after a
# comma right behind one ("khi Anh thêm", "của Anh", "em nhé, Anh").
_MID_CAP = re.compile(r"[a-zàáâãèéêìíòóôõùúýăđĩũơưạ-ỹ][,]?\s+(Anh|Chị|Bạn)(?!\w)")


# ---------------------------------------------------------------- item 3
def test_hint_word_stays_lower_case_inside_a_sentence():
    # hints.get_hint_text capitalises {pn} everywhere; main hints.py wrote
    # "mỗi khi anh thêm", "để anh không quên", "anh chỉ cần", "của anh".
    bad = []
    for p in ("anh", "chị", None):
        w, c = W(p), C(p)
        want = {
            "write": f"Bài tiếng Việt được tạo tự động mỗi khi {w} thêm căn mới.",
            "clients": f"{c} thêm khách + nhu cầu tìm nhà, em sẽ tự gợi ý căn phù hợp.",
            "viewings": f"Em sẽ nhắc trước giờ hẹn để {w} không quên.",
            # PHONEGATE 05/12: Khanh duyệt nguyên văn câu hoa hồng mới, không còn xưng hô trong câu.
            "deals": "Theo dõi hoa hồng từ các giao dịch đã chốt. Khách do TrueNest giới thiệu có phí 30% trên hoa hồng"
                     " thực nhận; giai đoạn thử nghiệm được miễn.",
            "profile": f"Điểm uy tín của {w} dựa trên chất lượng",
        }
        for key, line in want.items():
            text = hints.get_hint_text(key, pronoun=w) or ""
            if line not in text.split("\n"):
                bad.append((key, w, text.split("\n")))
    assert not bad, bad


# ---------------------------------------------------------------- item 4
def test_followup_word_stays_lower_case_inside_a_sentence(monkeypatch, tmp_path):
    # followup.build_followup_message formats every {pn} with .capitalize();
    # main followup.py:136-162 "tin {desc} của anh", "giới nghiêm anh?",
    # "tiện ích nào anh nhỉ?".
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9400)
    bad = []
    for p, uid in ids.items():
        listing = {"broker_id": uid, "tg_user_id": uid, "parsed": {}}
        for field in followup.FIELD_TEMPLATES:
            text, _b = followup.build_followup_message(listing, field)
            m = _MID_CAP.search(text)
            if m or not text.startswith(f"{C(p)} ơi, "):
                bad.append((field, W(p), m.group(0) if m else None, text[:120]))
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- item 5
def test_missing_info_refusal_keeps_the_word_lower_case(monkeypatch, tmp_path):
    # main db/listing_rules.py:30 "Tin còn thiếu thông tin bắt buộc, anh bổ sung giúp em nhé."
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9410)
    bad = []
    for p, uid in ids.items():
        _collect(bad, "missing_info", p, listing_rules.listing_status_refusal_text("missing_info", uid),
                 f"Tin còn thiếu thông tin bắt buộc, {W(p)} bổ sung giúp em nhé.")
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- item 6
def test_listing_edit_errors_keep_the_word_lower_case_inside_a_sentence(monkeypatch, tmp_path):
    # main feat_listings.py:1047, 1052, 1059, 1069
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9420)
    bad = []
    for p, uid in ids.items():
        want = {
            "price_vnd": f"Giá này em chưa hiểu, {W(p)} ghi lại giúp em VD: 13tr ạ?",
            "primary_phone": f"Số này em chưa nhận ra, {W(p)} ghi lại 10 số giúp em nhé?",
            "bedrooms": f"{C(p)} ghi số phòng ngủ giúp em VD: 2 (ghi 0 nếu là studio) ạ?",
            "area_m2": f"Diện tích này em chưa hiểu, {W(p)} ghi lại VD: 52m2 ạ?",
        }
        for field, line in want.items():
            _value, err = feat_listings._validate_edit(field, "xyz", uid)
            _collect(bad, field, p, err, line)
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- item 7
_ID_PARAMS = {"broker_id", "uid", "user_id", "tg_user_id", "chat_id", "inviter_id"}


def _defs():
    out = {}
    for path in product_files():
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                names = [a.arg for a in node.args.posonlyargs + node.args.args]
                if names and names[0] in ("self", "cls"):
                    names = names[1:]
                out.setdefault(node.name, []).append(
                    (names, {a.arg for a in node.args.kwonlyargs}))
    return out


def _is_word_call(node):
    return isinstance(node, ast.Call) and _callee(node) in ("get_pronoun", "broker_pronoun")


def test_the_word_is_never_passed_where_an_id_is_expected():
    # feat_intake.py:2175 _validate_edit(field, str(text), get_pronoun(uid)):
    # the word "anh" becomes broker_id, the lookup of id "anh" answers "bạn",
    # so the electricity, water and management fee errors always say "Bạn".
    defs = _defs()
    assert "_validate_edit" in defs
    bad = []
    for path in product_files():
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            for sig_args, sig_kw in defs.get(_callee(node), []):
                for i, arg in enumerate(node.args):
                    if _is_word_call(arg) and i < len(sig_args) and sig_args[i] in _ID_PARAMS:
                        bad.append((path.relative_to(ROOT).as_posix(), node.lineno, sig_args[i]))
                for kw in node.keywords:
                    if _is_word_call(kw.value) and kw.arg in _ID_PARAMS:
                        bad.append((path.relative_to(ROOT).as_posix(), node.lineno, kw.arg))
    assert not bad, sorted(set(bad))


# ---------------------------------------------------------------- item 8
def test_processing_hints_keep_the_readers_word(monkeypatch, tmp_path):
    # main utils.py PROCESSING_HINTS "Anh đợi em 1 xíu nhé, em đang xử lý... ⏳"
    # and "Em đang làm đây, anh đợi xíu nhé 💪"; the lane dropped the word.
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9430)
    monkeypatch.setattr(utils.random, "random", lambda: 0.0)
    bad = []
    for idx, want_of in ((0, lambda p: f"{C(p)} đợi em 1 xíu nhé, em đang xử lý... ⏳"),
                         (3, lambda p: f"Em đang làm đây, {W(p)} đợi xíu nhé 💪")):
        monkeypatch.setattr(utils.random, "choice", lambda seq, i=idx: seq[i])
        for p, uid in ids.items():
            h.outbox.clear()
            run(_REAL_HINT(FakeMessage(h, FakeChat(uid), FakeUser(uid))))
            run(_REAL_HINT_TO_CHAT(h.ctx(uid), uid))
            got = [m["text"] for m in h.outbox]
            if got != [want_of(p)] * 2:
                bad.append((idx, W(p), got))
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- item 9
def test_referral_progress_keeps_ban_moi_for_the_friend(monkeypatch, tmp_path):
    # main feat_referral.py "✅ <b>Bạn mời đã đạt chuẩn!</b>": "bạn" is the
    # invited friend, not the address word.
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9440)
    invitee = h.broker(9449, "anh")
    bad = []
    for p, inviter in ids.items():
        monkeypatch.setattr(db, "get_referral_by_invitee",
                            lambda _b, i=inviter: {"inviter_id": i, "qualified_at": None})
        monkeypatch.setattr(db, "check_invitee_qualified", lambda _b: (True, 5))
        monkeypatch.setattr(db, "run_fraud_checks", lambda _b: {"ok": True, "warnings": [], "reasons": []})
        monkeypatch.setattr(db, "mark_qualified", lambda _b: None)
        monkeypatch.setattr(db, "get_referral_progress", lambda _i: {"qualified": 1, "needed": 3})
        monkeypatch.setattr(db, "maybe_grant_inviter_reward", lambda _i: None)
        h.outbox.clear()
        run(feat_referral.on_listing_submitted(h.ctx(invitee), invitee))
        got = [m["text"].split("\n")[0] for m in h.outbox if m["chat_id"] == inviter]
        if got != ["✅ <b>Bạn mời đã đạt chuẩn!</b>"]:
            bad.append((W(p), got))
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- item 10
def test_bill_caption_for_admin_uses_the_admins_word(monkeypatch, tmp_path):
    # main feat_payment.py "Anh check tài khoản giúp em nhé 👇" is read by the
    # admin, so the word is the admin's, not the broker's who sent the bill.
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9450)
    monkeypatch.setattr(db, "set_deal_bill_sent", lambda *_a, **_k: None)
    bad = []
    for admin_p, admin in ids.items():
        monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", admin)
        for p, uid in ids.items():
            if uid == admin:
                continue
            h.outbox.clear()
            deal = {"id": 1, "commission_vnd": 5_000_000, "closed_at": None,
                    "client_name": "Khách", "broker_id": uid}
            run(feat_payment.forward_receipt_to_admin(h.ctx(uid), uid, deal, "file1"))
            got = [m["text"].split("\n")[-1] for m in h.outbox if m["chat_id"] == admin]
            if got != [f"{C(admin_p)} check tài khoản giúp em nhé 👇"]:
                bad.append((W(admin_p), W(p), got))
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- item 11
def test_rate_limit_lines_add_no_words(monkeypatch, tmp_path):
    # main db/listing_rules.py:201 "Tài khoản đã bị khóa vĩnh viễn. {subject}
    # chưa được lưu." and :213 "Tài khoản đã bị khóa vĩnh viễn." hold no word.
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9460)
    monkeypatch.setattr(listing_rules, "listing_create_gate",
                        lambda *_a, **_k: {"kind": "rate_limited", "limit": 5, "text_vi": "X"})
    monkeypatch.setattr(db, "record_spam_violation", lambda *_a, **_k: "lock")
    monkeypatch.setattr(db, "get_spam_status", lambda *_a, **_k: {"strikes": 4})
    bad = []
    for p, uid in ids.items():
        r1 = listing_rules.listing_rate_limit_attempt(uid, source="bot", subject="Tin này")
        _collect(bad, "subject", p, r1.get("line_vi"),
                 "Tài khoản đã bị khóa vĩnh viễn. Tin này chưa được lưu.")
        r2 = listing_rules.listing_rate_limit_attempt(uid, source="bot")
        _collect(bad, "no subject", p, r2.get("line_vi"),
                 f"Những gì {W(p)} đã nhập vẫn còn. Tài khoản đã bị khóa vĩnh viễn.")
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- guards
# Plain tests (green on the lane at round 2): each one kills a gate mutation
# that survived every other test (see the round 2 report, mutation table).
def test_guard_connect_request_names_the_responder_with_the_responders_word(monkeypatch, tmp_path):
    # mutation M3: get_pronoun(responder_id) -> get_pronoun(uid) survived
    from broker_clients import feat_match
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9470)
    monkeypatch.setattr(db, "set_match_consent", lambda *_a, **_k: ({"id": 1}, False))
    monkeypatch.setattr(db, "get_match_request", lambda *_a, **_k: {"requirements_summary": "2PN"})
    bad = []
    pairs = [(rq, rs) for rq in ids for rs in ids if rq != rs]
    assert len(pairs) == 6
    for rq, rs in pairs:
        h.outbox.clear()
        run(h.call(feat_match.match_connect_request, ids[rq], data=f"mresp:connect:mr1:{ids[rs]}"))
        got = [m["text"] for m in h.outbox if m["chat_id"] == ids[rs]]
        want = (f"🤝 Môi giới đang tìm căn [2PN] muốn kết nối trực tiếp với {W(rs)}. "
                f"Liên hệ chỉ hiện khi cả hai bên đồng ý. {C(rs)} đồng ý không ạ?")
        if got != [want]:
            bad.append((W(rq), W(rs), got))
    h.close()
    assert not bad, bad


def test_guard_referral_reward_uses_the_inviters_word(monkeypatch, tmp_path):
    # mutation M3c: the reward DM read the invitee's word and survived
    from db import vntime
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9480)
    invitee = h.broker(9489, "anh")
    exp = 1893456000
    bad = []
    for p, inviter in ids.items():
        monkeypatch.setattr(db, "get_referral_by_invitee",
                            lambda _b, i=inviter: {"inviter_id": i, "qualified_at": None})
        monkeypatch.setattr(db, "check_invitee_qualified", lambda _b: (True, 5))
        monkeypatch.setattr(db, "run_fraud_checks", lambda _b: {"ok": True, "warnings": [], "reasons": []})
        monkeypatch.setattr(db, "mark_qualified", lambda _b: None)
        monkeypatch.setattr(db, "get_referral_progress", lambda _i: {"qualified": 3, "needed": 3})
        monkeypatch.setattr(db, "maybe_grant_inviter_reward", lambda _i: exp)
        h.outbox.clear()
        run(feat_referral.on_listing_submitted(h.ctx(invitee), invitee))
        got = [m["text"] for m in h.outbox if m["chat_id"] == inviter and "Chúc mừng" in m["text"]]
        want = (f"🎉 <b>Chúc mừng!</b>\n\n{C(p)} đã mời đủ {db.REFERRAL_REQUIRED} người đạt chuẩn!\n"
                f"Tặng {W(p)} <b>1 tháng Pro miễn phí</b> (đến {vntime.fmt(exp, '%d/%m/%Y')}). 🎁")
        if got != [want]:
            bad.append((W(p), got))
    h.close()
    assert not bad, bad


def test_guard_intake_prompt_starts_with_a_capital(monkeypatch, tmp_path):
    # mutation M4: dropping .capitalize() at the 33 feat_intake sites survived
    from intake import feat_intake
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9490)
    bad = []
    for p, uid in ids.items():
        h.outbox.clear()
        run(h.call(feat_intake.guided_mode_free, uid, data="guided:free"))
        got = [m["text"].split("\n")[0] for m in h.outbox if m["chat_id"] == uid and m["kind"] == "edit"]
        if got != [f"{C(p)} chuyển tiếp tin đăng (kèm ảnh) từ Telegram, Zalo, WhatsApp, hoặc chép chữ bài đăng Facebook dán vào đây nhé 📋"]:
            bad.append((W(p), got))
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- item 1, 2
_WORDS = {"anh", "chị", "bạn", "Anh", "Chị", "Bạn"}


def test_no_word_is_spelled_by_a_trick_to_hide_it_from_the_scan():
    # bot.py:143 f"- Free: Việt, {chr(65)}nh" and feat_premium.py:105 "b" + "ạn"
    # (round 1 item 28): write the word as it reads.
    bad = []
    for path in product_files():
        rel = path.relative_to(ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _callee(node) == "chr" and node.args \
                    and isinstance(node.args[0], ast.Constant):
                bad.append((rel, node.lineno, "chr"))
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) \
                    and isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant) \
                    and isinstance(node.left.value, str) and isinstance(node.right.value, str) \
                    and (node.left.value + node.right.value).strip() in _WORDS:
                bad.append((rel, node.lineno, node.left.value + node.right.value))
    assert not bad, bad


# ---------------------------------------------------------------- item 12
def test_a_built_sentence_is_not_passed_through_with_pronoun_again():
    # feat_intake._kept_notice builds the sentence with get_pronoun and then
    # returns with_pronoun(text, broker_id) (round 1 item 29).
    bad = []
    for path in product_files():
        rel = path.relative_to(ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) or fn.name == "with_pronoun":
                continue
            calls = [_callee(n) for n in ast.walk(fn) if isinstance(n, ast.Call)]
            if "with_pronoun" in calls and ({"get_pronoun", "broker_pronoun"} & set(calls)):
                bad.append((rel, fn.lineno, fn.name))
    assert not bad, bad
