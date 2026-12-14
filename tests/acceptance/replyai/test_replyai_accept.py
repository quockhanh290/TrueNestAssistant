"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

REPLYAI (quyết định chủ dự án 04/11) — AI hiểu câu trả lời ngắn của môi giới vào thẻ tóm tắt.
Đặc tả: .coord/replyai/spec.md. Kiểm ý, không so nguyên câu. AI giả bằng cách thay reply_ai.call_model
trong tiến trình con (không gọi mạng; urllib.request.urlopen bị chặn). LISTING_AI=0.
Câu mẫu viết mới, KHÔNG lấy từ .coord/replyai/holdout.jsonl (bộ giữ riêng chỉ để chấm AI).

Chạy từ gốc cây:
    PYTHONUTF8=1 python -m pytest tests/acceptance/replyai -q -p no:cacheprovider
(hoặc đặt TF_ROOT=<gốc cây> nếu chạy tệp ở chỗ khác)

Ý được ghim:
  A1 Luật chắc (bộ đọc luật ra trường, không trường nào khác thẻ, không cụm dễ nhầm, hoặc câu nói rõ "sửa/nhầm")
     -> không gọi AI.
  A2 Luật không chắc (không đọc ra gì / khác giá trị thẻ / cụm dễ nhầm) và REPLY_AI=1 -> gọi AI đúng 1 lần, áp kết quả.
  A3 CHỐT HỎI LẠI: ô thẻ đã có giá trị KHÁC giá trị mới -> không ghi, hỏi Đổi/Giữ, bất kể AI trả intent gì.
     Ô đang thiếu trong cùng câu vẫn điền ngay. Bấm Đổi thì ghi.
  A4 Vượt trần mỗi môi giới mỗi ngày -> không gọi AI, về hành vi cũ (hỏi bằng nút).
  A5 AI lỗi / hết giờ / trả rác -> y hệt hành vi khi REPLY_AI tắt.
  A6 REPLY_AI không đặt hoặc khác "1" -> không bao giờ gọi AI.
  A7 Tin hỏi lại trích một thẻ của căn đó (reply_to_message_id + allow_sending_without_reply) — luật TRÍCH TIN TRIALFIX.
  A8 Số điện thoại (trong câu và trên thẻ) bị che trong mọi thứ gửi cho AI; AI không ghi được số điện thoại.
  A9 renter_request / new_listing / status_update "rented" từ AI không sửa trường hay trạng thái của thẻ.
  A10 Không ghi chữ câu trả lời vào log (logging) hay vào sổ đếm lượt gọi AI.
  A11 reply_ai.call_model: khoá, workspace header, model, thinking tắt, che số, hết giờ -> None.
  A12 Điểm nối: hai đường bot (vuốt-trả lời và gõ thường khi thẻ mở) cùng đi qua db.understand_reply.
"""
import ast
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap

import pytest

ROOT = os.path.abspath(os.environ.get("TF_ROOT") or os.getcwd())
_TMP = tempfile.mkdtemp(prefix="replyai_acc_")

BASE = ("Cho thuê căn hộ 1PN đường Lê Quang Đạo, Ngũ Hành Sơn, giá 9tr, full nội thất, "
        "trống ngay. LH 0935 111 222")
CARD_PHONE = "0935111222"

DRIVER = r'''
import json, os, sys, types, logging
ROOT = sys.argv[1]; P = json.loads(sys.argv[2])
sys.path.insert(0, ROOT); os.chdir(ROOT)
for k in ("REPLY_AI", "REPLY_AI_DAILY_CAP", "REPLY_AI_GLOBAL_DAILY_CAP", "ANTHROPIC_WORKSPACE_ID"):
    os.environ.pop(k, None)
os.environ["LISTING_AI"] = "0"
os.environ["ANTHROPIC_API_KEY"] = "sk-test-not-real"
os.environ.update(P.get("env") or {})
import urllib.request
def _no_net(*a, **k):
    raise OSError("network blocked in acceptance test")
urllib.request.urlopen = _no_net

LOGS = []
class _Grab(logging.Handler):
    def emit(self, rec):
        try:
            LOGS.append(rec.getMessage())
        except Exception:
            LOGS.append(str(rec.msg))

from scripts.e2e import runner
runner.safety_check()
runner.load_corpus = lambda *a, **k: {}
import db; from intake import feat_intake; import bot as botmod
from scripts.e2e import fake_telegram as ft
from scripts.e2e.scenarios import q
import mt_harness as mh
logging.getLogger().addHandler(_Grab()); logging.getLogger().setLevel(logging.DEBUG)

try:
    from ai import reply_ai
    MISSING = False
except ImportError:
    reply_ai = types.ModuleType("reply_ai"); sys.modules["reply_ai"] = reply_ai; MISSING = True
CALLS = []
def fake_call_model(context, text, *, timeout=None, **kw):
    CALLS.append({"context": json.loads(json.dumps(context, ensure_ascii=False, default=str)),
                  "text": text, "timeout": timeout})
    mode = P.get("ai_mode", "ok")
    if mode == "raise":
        raise TimeoutError("fake timeout")
    if mode == "none":
        return None
    return P.get("ai")
reply_ai.call_model = fake_call_model
from ai import listing_ai as _lai
LISTING_CALLS = []
_orig_read = _lai.read_listing
def _counting_read(*a, **k):
    LISTING_CALLS.append(1)
    return _orig_read(*a, **k)
_lai.read_listing = _counting_read

def _rt(kw):
    if kw.get("reply_to_message_id"):
        return kw["reply_to_message_id"], bool(kw.get("allow_sending_without_reply"))
    rp = kw.get("reply_parameters")
    if rp is not None and getattr(rp, "message_id", None):
        return rp.message_id, bool(getattr(rp, "allow_sending_without_reply", False))
    return None, False

_orig_reply = mh.FakeMessage.reply_text
async def _reply_text(self, text, reply_markup=None, **kw):
    res = await _orig_reply(self, text, reply_markup, **kw)
    it = self._h.outbox[-1]
    rt, allow = _rt(kw)
    if rt is None and kw.get("quote") is True:
        rt, allow = self.message_id, True
    it["reply_to"], it["allow"] = rt, allow
    return res
mh.FakeMessage.reply_text = _reply_text
_orig_send = mh.FakeBot.send_message
async def _send_message(self, chat_id, text, reply_markup=None, **kw):
    res = await _orig_send(self, chat_id, text, reply_markup, **kw)
    it = self._h.outbox[-1]
    it["reply_to"], it["allow"] = _rt(kw)
    return res
mh.FakeBot.send_message = _send_message

sim = runner.Simulation()
r = q._rig(sim, 881900); r.broker("free")
out = {"reply_ai_missing": MISSING}

def card_ids(lid):
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        return [x[0] for x in c.execute("select message_id from summary_card_listing_links where broker_id=? and listing_id=?", (r.uid, lid)).fetchall()]

def last_card_mid():
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        row = c.execute("select message_id from summary_card_listing_links where broker_id=? order by linked_at desc limit 1", (r.uid,)).fetchone()
    return row[0] if row else None

def swipe(text):
    msg = r.bot.message(r.uid, text=text)
    ref = ft.FakeMessage(r.bot, ft.FakeChat(r.uid), ft.FakeUser(0), text="card")
    ref.message_id = last_card_mid()
    msg.reply_to_message = ref
    return r.bot.run(botmod.on_text(ft.MessageUpdate(msg), r.bot.ctx(r.uid)))

def parsed(lid):
    l = db.get_listing(lid) or {}
    return {k: v for k, v in (l.get("parsed") or {}).items() if k != "description"}

def status(lid):
    return (db.get_listing(lid) or {}).get("status")

def msgs(mark):
    res = []
    for it in r.bot.outbox[mark:]:
        btns = [b.text for row in (getattr(it.get("markup"), "inline_keyboard", None) or []) for b in row]
        res.append({"text": it.get("text") or "", "buttons": btns, "reply_to": it.get("reply_to"),
                    "allow": it.get("allow")})
    return res

def tap_containing(sub):
    for it in reversed(r.bot.outbox):
        for row in (getattr(it.get("markup"), "inline_keyboard", None) or []):
            for b in row:
                if sub in b.text:
                    r.bot.tap(r.uid, b.callback_data); return True
    return False

with r.bot.session():
    r.watch_loop()
    kind = P["kind"]
    if kind == "seq":
        r.hand(P.get("base") or "", ("s0",), save=False)
        lid = r.ls(statuses=None)[0]["id"]
        out["before"] = parsed(lid); out["status_before"] = status(lid)
        out["steps"] = []
        for step in P["steps"]:
            mark = len(r.bot.outbox)
            if step["mode"] == "swipe":
                swipe(step["text"])
            else:
                r.bot.text(r.uid, step["text"])
            rec = {"parsed": parsed(lid), "status": status(lid), "msgs": msgs(mark),
                   "calls": len(CALLS), "listing_calls": len(LISTING_CALLS), "cards": card_ids(lid)}
            if step.get("tap"):
                mark = len(r.bot.outbox)
                rec["tapped"] = tap_containing(step["tap"])
                rec["after_tap"] = parsed(lid); rec["msgs_tap"] = msgs(mark)
            out["steps"].append(rec)
    elif kind == "ledger":
        from db import vntime
        import datetime as dt
        budget = __import__("db.reply_ai_budget", fromlist=["x"])
        tz = dt.timezone(dt.timedelta(hours=7))
        def ts(y, mo, d, h, mi):
            return dt.datetime(y, mo, d, h, mi, tzinfo=tz).timestamp()
        budget.record_call(r.uid, ok=True, cost_usd=0.0014, now=ts(2026, 11, 10, 23, 50))
        budget.record_call(r.uid, ok=False, cost_usd=0.0, now=ts(2026, 11, 11, 0, 10))
        budget.record_call(r.uid + 1, ok=True, cost_usd=0.0014, now=ts(2026, 11, 11, 0, 20))
        out["late"] = budget.calls_today(r.uid, now=ts(2026, 11, 10, 23, 55))
        out["early"] = budget.calls_today(r.uid, now=ts(2026, 11, 11, 0, 30))
        out["other"] = budget.calls_today(r.uid + 1, now=ts(2026, 11, 11, 0, 30))
        from contextlib import closing
        from db.core import connect
        with closing(connect()) as c:
            out["columns"] = [row[1] for row in c.execute("PRAGMA table_info(reply_ai_calls)").fetchall()]
    out["calls"] = CALLS
    out["logs"] = LOGS[-400:]
    out["bg_errors"] = r.bg_errors
print("RESULT=" + json.dumps(out, ensure_ascii=False, default=str))
'''

_cache = {}


def run_sim(**params):
    key = json.dumps(params, sort_keys=True, ensure_ascii=False)
    if key not in _cache:
        path = os.path.join(_TMP, "driver_replyai.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(DRIVER)
        env = {k: v for k, v in os.environ.items() if k != "BOT_DB_PATH"}
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", LISTING_AI="0")
        p = subprocess.run([sys.executable, path, ROOT, key], cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT=")), None)
        assert line, "driver không chạy được: " + (p.stderr or p.stdout)[-1500:]
        _cache[key] = json.loads(line[len("RESULT="):])
    return _cache[key]


def seq(steps, *, ai=None, ai_mode="ok", env=None, base=BASE):
    return run_sim(kind="seq", base=base, steps=steps, ai=ai, ai_mode=ai_mode, env=env or {})


ON = {"REPLY_AI": "1"}


def need_module(res):
    assert not res["reply_ai_missing"], "chưa có module reply_ai (REPLYAI chưa làm)"


def has_choice(msgs):
    """Một tin có cả nút chữ "Đổi" và nút chữ "Giữ"."""
    return any(any("Đổi" in b for b in m["buttons"]) and any("Giữ" in b for b in m["buttons"]) for m in msgs)


def choice_msgs(msgs):
    return [m for m in msgs if any("Đổi" in b for b in m["buttons"])]


def claims_update(msgs):
    return any("cập nhật rồi" in m["text"].lower() for m in msgs)


def num(v):
    return None if v is None else float(v)


def digits(s):
    return re.sub(r"\D", "", str(s))


# ------------------------------------------------------------------ đối chứng (hành vi hiện tại, phải xanh cả trước lẫn sau REPLYAI)
def test_control_ai_off_rule_reply_fills_missing_field():
    res = seq([{"mode": "swipe", "text": "thuê ít nhất 6 tháng"}], env={})
    assert num(res["steps"][0]["parsed"].get("min_lease_months")) == 6, res["steps"][0]["parsed"]
    assert res["calls"] == []


@pytest.mark.parametrize("mode", ["swipe", "plain"])
def test_control_ai_off_different_price_on_pending_card_is_written_quoting_the_card(mode):
    # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ ở đây là thẻ CHỜ LƯU (r.hand save=False); giá trị khác được ghi ngay,
    # trả «Em cập nhật rồi nhé ✓» + thẻ, không hỏi Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py).
    res = seq([{"mode": mode, "text": "chốt giá 9tr8 thôi"}], env={})
    st = res["steps"][0]
    assert num(st["parsed"].get("price_vnd")) == 9800000, st["parsed"]
    assert not has_choice(st["msgs"]), st["msgs"]
    done = [m for m in st["msgs"] if "cập nhật rồi" in m["text"].lower()]
    assert done, st["msgs"]
    assert all(m["reply_to"] in st["cards"] and m["allow"] is True for m in done), (done, st["cards"])
    assert res["calls"] == []


# ------------------------------------------------------------------ A1 luật chắc -> không gọi AI
def test_a1_rule_sure_reply_fills_field_without_calling_ai():
    res = seq([{"mode": "swipe", "text": "thuê ít nhất 6 tháng"}], ai={"intent": "unclear", "fields": {}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert res["before"].get("min_lease_months") in (None, ""), ("điều kiện thử sai", res["before"])
    assert st["calls"] == 0, ("luật đã chắc mà vẫn gọi AI", res["calls"])
    assert num(st["parsed"].get("min_lease_months")) == 6, st["parsed"]


def test_a1_explicit_correction_word_stays_on_rules_and_never_calls_ai():
    """Câu nói rõ "sửa" đi đường luật (không gọi AI); trên thẻ chờ lưu thì ghi luôn."""
    # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ ở đây là thẻ CHỜ LƯU (r.hand save=False); giá trị khác được ghi ngay,
    # trả «Em cập nhật rồi nhé ✓» + thẻ, không hỏi Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py).
    res = seq([{"mode": "swipe", "text": "sửa lại giá 10tr"}],
              ai={"intent": "conflict", "fields": {"price_vnd": 10000000}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert st["calls"] == 0, res["calls"]
    assert num(st["parsed"].get("price_vnd")) == 10000000, st["parsed"]
    assert not has_choice(st["msgs"]), st["msgs"]


# ------------------------------------------------------------------ Q4 (Khanh 5/11): luật chắc thì bỏ cả bộ đọc AI bài đăng
_Q4_CARD = "Cho thuê căn hộ đường Lê Quang Đạo, Ngũ Hành Sơn, full nội thất, LH 0935 111 222"
Q4_CASES = [
    ("Giá 5,9tr", _Q4_CARD + ", trống ngay, 1PN", lambda p: num(p.get("price_vnd")) == 5900000),
    ("2 phòng ngủ", _Q4_CARD + ", giá 9tr, trống ngay", lambda p: num(p.get("bedrooms")) == 2),
    ("trống từ 15/12", _Q4_CARD + ", giá 9tr, 1PN", lambda p: str(p.get("available_from") or "").endswith("-12-15")),
]


@pytest.mark.parametrize("text,base,filled", Q4_CASES, ids=["price", "bedrooms", "available-from"])
def test_q4_certain_reply_skips_listing_ai(text, base, filled):
    res = seq([{"mode": "swipe", "text": text}], ai={"intent": "unclear", "fields": {}}, env=ON, base=base)
    need_module(res)
    st = res["steps"][0]
    assert not filled(res["before"]), ("điều kiện thử sai: ô đã có trên thẻ", res["before"])
    assert filled(st["parsed"]), ("bộ đọc luật không điền ô", st["parsed"])
    assert st["calls"] == 0, ("luật chắc mà vẫn gọi reply_ai", res["calls"])
    assert st["listing_calls"] == 0, ("luật chắc mà vẫn gọi listing_ai.read_listing", st["listing_calls"])


def test_q4_control_uncertain_reply_calls_reply_ai_exactly_once():
    res = seq([{"mode": "swipe", "text": "chủ nhà dễ tính lắm"}], ai={"intent": "unclear", "fields": {}}, env=ON)
    need_module(res)
    assert res["steps"][0]["calls"] == 1, res["calls"]


# ------------------------------------------------------------------ A2 không chắc -> gọi AI, áp kết quả
# BWFIX E 081e1a17: the rules now read "2 phòng tắm" / "2 wc" themselves, so that phrase no longer needs the AI.
# The "rules read nothing, AI fills a missing field" case needs a real reply the rules still cannot read
# (measured 29/11 with db.listing_supplements.reply_rules_certainty -> (False, ['no_fields'])).
UNREAD_BATH = "hai toilet riêng"


def _rules_cannot_read(text):
    from db import listing_supplements as ls
    sure, reasons = ls.reply_rules_certainty({"price_vnd": 9000000}, text)
    assert not sure and "no_fields" in reasons, ("điều kiện thử sai: luật đã đọc được câu này", text, reasons)


def test_a2_nothing_read_by_rules_calls_ai_once_and_fills_missing_field():
    _rules_cannot_read(UNREAD_BATH)
    res = seq([{"mode": "swipe", "text": UNREAD_BATH}],
              ai={"intent": "supplement", "fields": {"bathrooms": 2}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert res["before"].get("bathrooms") in (None, ""), ("điều kiện thử sai", res["before"])
    assert st["calls"] == 1, res["calls"]
    assert num(st["parsed"].get("bathrooms")) == 2, ("không áp kết quả AI vào ô đang thiếu", st["parsed"])
    assert num(st["parsed"].get("price_vnd")) == 9000000, st["parsed"]
    assert claims_update(st["msgs"]), st["msgs"]
    assert res["bg_errors"] == []


def test_a2_ai_unclear_changes_nothing_and_does_not_claim_update():
    res = seq([{"mode": "swipe", "text": "chủ nhà dễ tính lắm"}], ai={"intent": "unclear", "fields": {}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert st["calls"] == 1, res["calls"]
    assert st["parsed"] == res["before"], (res["before"], st["parsed"])
    assert not claims_update(st["msgs"]), st["msgs"]


def test_a2_confusable_phrase_goes_to_ai_even_when_rules_read_a_date():
    res = seq([{"mode": "swipe", "text": "hết hợp đồng 20/1"}],
              ai={"intent": "status_update", "fields": {"occupied_until": "2027-01-20"}}, env=ON)
    need_module(res)
    assert res["steps"][0]["calls"] == 1, res["calls"]


# ------------------------------------------------------------------ A3 CHỐT HỎI LẠI
A3_CASES = [
    ("swipe", "correct"), ("plain", "correct"),
    ("swipe", "supplement"), ("swipe", "conflict"),
]


@pytest.mark.parametrize("mode,intent", A3_CASES, ids=[f"{m}-{i}" for m, i in A3_CASES])
def test_a3_ai_value_on_pending_card_is_written_at_once(mode, intent):
    # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ ở đây là thẻ CHỜ LƯU (r.hand save=False); giá trị khác được ghi ngay,
    # trả «Em cập nhật rồi nhé ✓» + thẻ, không hỏi Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py).
    res = seq([{"mode": mode, "text": "chốt giá 9tr8 thôi"}],
              ai={"intent": intent, "fields": {"price_vnd": 9800000}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert num(res["before"].get("price_vnd")) == 9000000, ("điều kiện thử sai", res["before"])
    assert st["calls"] == 1, ("câu khác giá trị thẻ phải được hỏi AI", res["calls"])
    assert num(st["parsed"].get("price_vnd")) == 9800000, st["parsed"]
    assert not has_choice(st["msgs"]), st["msgs"]
    assert claims_update(st["msgs"]), st["msgs"]


def test_a3_missing_field_and_different_one_are_both_written_on_pending_card():
    # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ ở đây là thẻ CHỜ LƯU (r.hand save=False); giá trị khác được ghi ngay,
    # trả «Em cập nhật rồi nhé ✓» + thẻ, không hỏi Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py).
    res = seq([{"mode": "swipe", "text": "chốt giá 9tr8, thuê ít nhất 6 tháng"}],
              ai={"intent": "correct", "fields": {"price_vnd": 9800000, "min_lease_months": 6}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert num(st["parsed"].get("price_vnd")) == 9800000, st["parsed"]
    assert num(st["parsed"].get("min_lease_months")) == 6, ("ô đang thiếu phải điền ngay", st["parsed"])
    assert not has_choice(st["msgs"]), st["msgs"]


def test_a3_ai_status_date_on_pending_card_is_written_at_once():
    # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ ở đây là thẻ CHỜ LƯU (r.hand save=False); giá trị khác được ghi ngay,
    # trả «Em cập nhật rồi nhé ✓» + thẻ, không hỏi Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py).
    res = seq([{"mode": "swipe", "text": "hết hợp đồng 20/1"}],
              ai={"intent": "status_update", "fields": {"occupied_until": "2027-01-20"}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    before = res["before"].get("available_from")
    assert before and before != "2027-01-20", ("điều kiện thử sai", res["before"])
    assert st["parsed"].get("available_from") == "2027-01-20", st["parsed"]
    assert not has_choice(st["msgs"]), st["msgs"]


# ------------------------------------------------------------------ A4 trần chi phí
def test_a4_over_daily_cap_skips_ai_and_falls_back_to_rules():
    # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ ở đây là thẻ CHỜ LƯU (r.hand save=False); giá trị khác được ghi ngay,
    # trả «Em cập nhật rồi nhé ✓» + thẻ, không hỏi Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py).
    _rules_cannot_read(UNREAD_BATH)
    res = seq([{"mode": "swipe", "text": UNREAD_BATH},
               {"mode": "swipe", "text": "chốt giá 9tr8 thôi"}],
              ai={"intent": "supplement", "fields": {"bathrooms": 2}},
              env={"REPLY_AI": "1", "REPLY_AI_DAILY_CAP": "1"})
    need_module(res)
    first, second = res["steps"]
    assert first["calls"] == 1, res["calls"]
    assert second["calls"] == 1, ("vượt trần mà vẫn gọi AI", res["calls"])
    assert num(second["parsed"].get("price_vnd")) == 9800000, second["parsed"]
    assert not has_choice(second["msgs"]), second["msgs"]


# ------------------------------------------------------------------ A5 AI lỗi -> như khi tắt
A5_TEXTS = ["chốt giá 9tr8 thôi", UNREAD_BATH]


def _shape(st):
    return {"parsed": st["parsed"], "buttons": sorted(b for m in st["msgs"] for b in m["buttons"]),
            "claims": claims_update(st["msgs"])}


@pytest.mark.parametrize("ai_mode,ai", [("raise", None), ("none", None),
                                        ("ok", {"intent": "khong-biet", "fields": {}}),
                                        ("ok", {"intent": "supplement", "fields": "bathrooms=2"})],
                         ids=["timeout", "none", "bad-intent", "bad-fields"])
@pytest.mark.parametrize("text", A5_TEXTS)
def test_a5_ai_failure_behaves_exactly_like_ai_off(text, ai_mode, ai):
    off = seq([{"mode": "swipe", "text": text}], ai=None, env={})
    bad = seq([{"mode": "swipe", "text": text}], ai=ai, ai_mode=ai_mode, env=ON)
    need_module(bad)
    assert bad["steps"][0]["calls"] == 1, ("ca không chắc phải thử gọi AI", bad["calls"])
    assert _shape(bad["steps"][0]) == _shape(off["steps"][0])
    assert bad["bg_errors"] == []


# ------------------------------------------------------------------ A6 cờ tắt
@pytest.mark.parametrize("env", [{}, {"REPLY_AI": "0"}, {"REPLY_AI": "true"}], ids=["unset", "zero", "not-1"])
def test_a6_flag_off_never_calls_ai(env):
    steps = [{"mode": "swipe", "text": t} for t in ("2 phòng tắm", "chốt giá 9tr8 thôi", "chủ nhà dễ tính lắm")]
    steps.append({"mode": "plain", "text": "chốt giá 9tr8 thôi"})
    res = seq(steps, ai={"intent": "supplement", "fields": {"bathrooms": 2}}, env=env)
    need_module(res)
    assert res["calls"] == [], res["calls"]


# ------------------------------------------------------------------ A7 trích tin
@pytest.mark.parametrize("mode,env", [("swipe", ON), ("plain", ON),
                                      ("swipe", {"REPLY_AI": "1", "REPLY_AI_DAILY_CAP": "0"})],
                         ids=["ai-swipe", "ai-plain", "fallback-cap"])
def test_a7_update_reply_quotes_a_card_of_that_home(mode, env):
    # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ ở đây là thẻ CHỜ LƯU (r.hand save=False); giá trị khác được ghi ngay,
    # trả «Em cập nhật rồi nhé ✓» + thẻ, không hỏi Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py).
    res = seq([{"mode": mode, "text": "chốt giá 9tr8 thôi"}],
              ai={"intent": "correct", "fields": {"price_vnd": 9800000}}, env=env)
    need_module(res)
    st = res["steps"][0]
    asks = [m for m in st["msgs"] if "cập nhật rồi" in m["text"].lower()]
    assert asks, st["msgs"]
    for m in asks:
        assert m["reply_to"] in st["cards"], ("tin trả lời không trích thẻ của căn", m, st["cards"])
        assert m["allow"] is True, ("thiếu allow_sending_without_reply", m)


# ------------------------------------------------------------------ A8 che số điện thoại
def test_a8_phones_in_reply_and_on_card_never_reach_ai():
    res = seq([{"mode": "swipe", "text": "giá mới 9tr8, gọi chủ 0905 321 789"}],
              ai={"intent": "conflict", "fields": {"price_vnd": 9800000}}, env=ON)
    need_module(res)
    assert len(res["calls"]) == 1, res["calls"]
    sent = res["calls"][0]
    blob = sent["text"] + json.dumps(sent["context"], ensure_ascii=False)
    assert "0905321789" not in digits(sent["text"]), sent["text"]
    assert CARD_PHONE not in digits(blob), ("số trên thẻ bị gửi cho AI", sent["context"])
    assert not re.search(r"\d(?:[ .-]?\d){8,}", blob), ("còn chuỗi số dạng điện thoại", blob)
    assert "9" in sent["text"], ("che quá tay: mất cả giá", sent["text"])


def test_a8_ai_cannot_write_a_phone_number():
    res = seq([{"mode": "swipe", "text": "2 phòng tắm"}],
              ai={"intent": "supplement", "fields": {"bathrooms": 2, "primary_phone": "0911222333"}}, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert st["parsed"].get("primary_phone") == res["before"].get("primary_phone"), st["parsed"]
    assert num(st["parsed"].get("bathrooms")) == 2, st["parsed"]


# ------------------------------------------------------------------ A9 ý không phải bổ sung thẻ
A9_CASES = [
    ("căn này có người lấy rồi", {"intent": "status_update", "fields": {"status": "rented"}}),
    ("chủ nhà dễ tính lắm", {"intent": "renter_request", "fields": {"budget_vnd": 9000000, "bedrooms": 2}}),
    ("chủ nhà dễ tính lắm", {"intent": "new_listing", "fields": {"price_vnd": 6000000, "bedrooms": 2}}),
]


@pytest.mark.parametrize("text,ai", A9_CASES, ids=["rented", "renter", "new-listing"])
def test_a9_non_supplement_intent_never_edits_the_card(text, ai):
    res = seq([{"mode": "swipe", "text": text}], ai=ai, env=ON)
    need_module(res)
    st = res["steps"][0]
    assert st["calls"] == 1, res["calls"]
    assert st["parsed"] == res["before"], ("thẻ bị sửa", res["before"], st["parsed"])
    assert st["status"] == res["status_before"], ("trạng thái căn bị đổi không hỏi", st["status"])
    assert not claims_update(st["msgs"]), st["msgs"]


# ------------------------------------------------------------------ A10 không lưu chữ câu
def test_a10_reply_text_is_not_written_to_logs():
    res = seq([{"mode": "swipe", "text": "chủ nhà dễ tính lắm"},
               {"mode": "swipe", "text": "giá mới 9tr8, gọi chủ 0905 321 789"}],
              ai={"intent": "unclear", "fields": {}}, env=ON)
    need_module(res)
    assert len(res["calls"]) == 2, res["calls"]
    joined = "\n".join(res["logs"])
    assert "dễ tính" not in joined, [x for x in res["logs"] if "dễ tính" in x][:3]
    assert "0905321789" not in digits(joined), "số điện thoại lọt vào log"


def test_a10_call_ledger_counts_per_vietnam_day_and_has_no_text_column():
    res = run_sim(kind="ledger")
    assert res["late"] == 1 and res["early"] == 1, ("ngày tính theo giờ Việt Nam", res)
    assert res["other"] == 1, ("trần tính riêng từng môi giới", res)
    cols = [c.lower() for c in res["columns"]]
    assert "broker_id" in cols, cols
    assert not any("text" in c or "message" in c or "content" in c for c in cols), cols


# ------------------------------------------------------------------ A11 reply_ai.call_model (trong tiến trình, không mạng)
class _Resp:
    def __init__(self, body):
        self._b = json.dumps(body).encode("utf-8")

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _ok_body(obj):
    return {"content": [{"type": "text", "text": json.dumps(obj)}],
            "usage": {"input_tokens": 600, "output_tokens": 25}}


@pytest.fixture
def ra(monkeypatch):
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    try:
        from ai import reply_ai
    except ImportError:
        pytest.fail("chưa có module reply_ai (REPLYAI chưa làm)")
    monkeypatch.setenv("REPLY_AI", "1")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    monkeypatch.delenv("ANTHROPIC_WORKSPACE_ID", raising=False)
    return reply_ai


CTX = {"reply_to": "card", "card": {"price_vnd": 9000000, "bedrooms": 1}, "missing": ["bathrooms"]}


def test_a11_call_model_request_shape_and_masking(ra, monkeypatch):
    seen = {}

    def fake_urlopen(req, timeout=None, **kw):
        seen["req"], seen["timeout"] = req, timeout
        return _Resp(_ok_body({"intent": "supplement", "fields": {"bathrooms": 2}}))

    monkeypatch.setenv("ANTHROPIC_WORKSPACE_ID", "wrkspc_test")
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    got = ra.call_model(CTX, "2 phòng tắm, gọi 0905.321.789", timeout=4)
    assert got == {"intent": "supplement", "fields": {"bathrooms": 2}}, got
    req = seen["req"]
    headers = {k.lower(): v for k, v in req.header_items()}
    assert headers.get("x-api-key") == "sk-test-not-real"
    assert headers.get("anthropic-workspace-id") == "wrkspc_test"
    body = json.loads(req.data.decode("utf-8"))
    assert body.get("model") == "claude-haiku-5-5", body.get("model")
    assert (body.get("thinking") or {}).get("type") == "disabled", body.get("thinking")
    assert 0 < int(body.get("max_tokens") or 0) <= 400, body.get("max_tokens")
    assert "0905321789" not in digits(json.dumps(body, ensure_ascii=False)), "số điện thoại gửi lên API"
    assert seen["timeout"] is not None and float(seen["timeout"]) <= 5, seen["timeout"]


def test_a11_call_model_without_key_returns_none_and_never_opens_network(ra, monkeypatch):
    called = []
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: called.append(1))
    assert ra.call_model(CTX, "2 phòng tắm", timeout=4) is None
    assert called == []


@pytest.mark.parametrize("failure", ["timeout", "oserror", "not-json", "bad-intent"])
def test_a11_call_model_failures_return_none(ra, monkeypatch, failure):
    def fake_urlopen(req, timeout=None, **kw):
        if failure == "timeout":
            raise socket.timeout("timed out")
        if failure == "oserror":
            raise OSError("down")
        if failure == "not-json":
            return _Resp({"content": [{"type": "text", "text": "xin lỗi"}], "usage": {"input_tokens": 1, "output_tokens": 1}})
        return _Resp(_ok_body({"intent": "ghi-de", "fields": {}}))

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    assert ra.call_model(CTX, "2 phòng tắm", timeout=4) is None


# ------------------------------------------------------------------ A12 điểm nối dùng chung
def _func_src(tree, src, name):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return ast.get_source_segment(src, node) or ""
    return None


def test_a12_both_bot_doors_go_through_the_shared_understand_reply():
    path = os.path.join(ROOT, "intake/feat_intake.py")
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    tree = ast.parse(src)
    for name in ("handle_summary_card_supplement", "_continue_confirm_correction"):
        body = _func_src(tree, src, name)
        assert body is not None, f"không thấy hàm {name}"
        # ea7d6cc1 (BRIDGELANE AI): the call now runs off the event loop as
        # asyncio.to_thread(db.understand_reply, ...). Accept a direct call or the function handed to a call
        # (to_thread / run_in_executor), but it must still be the shared db.understand_reply.
        fn = ast.parse(textwrap.dedent(body))
        uses = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and any(
            isinstance(x, ast.Attribute) and x.attr == "understand_reply"
            and isinstance(x.value, ast.Name) and x.value.id == "db"
            for x in [n.func, *n.args])]
        assert uses, f"{name} chưa gọi db.understand_reply"
        assert "apply_listing_supplement(" not in body, f"{name} còn gọi thẳng apply_listing_supplement"
    with open(os.path.join(ROOT, "db", "listing_supplements.py"), encoding="utf-8") as fh:
        shared = fh.read()
    assert re.search(r"^def understand_reply\(", shared, re.M), "understand_reply phải nằm trong db/listing_supplements.py"
