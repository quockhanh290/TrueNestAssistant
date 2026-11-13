"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

TRIALFIX acceptance (4/11): lỗi thấy khi môi giới thử bot trên Telegram thật (.coord/tgtrial/run1).
  b. "Căn còn thiếu: ..." phải gọi mọi trường bằng tiếng Việt, không lộ tên khoá thô (price_vnd, district...).
  c. Không đổi trường nào thì không được báo "Em cập nhật rồi nhé"; có đổi thì thấy trên thẻ.
  d. "khách đang thuê tới 15/12" là tình trạng căn, không phải nhu cầu tìm nhà.
  (e: thời gian chờ không có test, xem rootcause.md; f: luật 5 bài là quyết định của chủ dự án 21/10.)
Kiểm ý, không so nguyên câu. AI tắt (LISTING_AI=0), mô phỏng chạy trong tiến trình con.
Chạy từ gốc cây:
    PYTHONUTF8=1 python -m pytest tests/acceptance/trialfix -q -p no:cacheprovider
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.abspath(os.environ.get("TF_ROOT") or os.getcwd())
_TMP = tempfile.mkdtemp(prefix="trialfix_")

DRIVER = r'''
import json, os, sys
ROOT = sys.argv[1]; P = json.loads(sys.argv[2])
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LISTING_AI"] = "0"
from scripts.e2e import runner
runner.safety_check()
runner.load_corpus = lambda *a, **k: {}
import db; from intake import feat_intake; import bot as botmod
from scripts.e2e import fake_telegram as ft
from scripts.e2e.scenarios import q
sim = runner.Simulation()
r = q._rig(sim, 881700); r.broker("free")
STUDIO = ("Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh, có bếp, máy giặt, ban công. Trống ngay."
          " Giá 5,9tr")
NOPRICE = "Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh, có bếp, máy giặt, ban công. Trống ngay."
out = {}

def card_mid():
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        row = c.execute("select message_id from summary_card_listing_links where broker_id=? "
                        "order by linked_at desc limit 1", (r.uid,)).fetchone()
    return row[0] if row else None

def swipe(text):
    msg = r.bot.message(r.uid, text=text)
    ref = ft.FakeMessage(r.bot, ft.FakeChat(r.uid), ft.FakeUser(0), text="card")
    ref.message_id = card_mid()
    msg.reply_to_message = ref
    return r.bot.run(botmod.on_text(ft.MessageUpdate(msg), r.bot.ctx(r.uid)))

def parsed(lid):
    l = db.get_listing(lid) or {}
    return {k: v for k, v in (l.get("parsed") or {}).items() if k != "description"}

def say(mark):
    return [(it.get("text") or "") for it in r.bot.outbox[mark:]]

with r.bot.session():
    r.watch_loop()
    kind = P["kind"]
    if kind == "missing_list":
        from db.listing_rules import REQUIRED_LISTING_FIELDS as F
        ctx = r.bot.ctx(r.uid); mark = len(r.bot.outbox)
        # CHATFIX Q-A2: a missing price is asked alone first; the "Căn còn thiếu" list is the rest.
        F = [f for f in F if f != "price_vnd"]
        r.bot.run(feat_intake._ask_missing(r.uid, r.uid, "tg:none", F[0], ctx, list(F[1:])))
        out["fields"] = list(F); out["said"] = say(mark)
    elif kind in ("swipe_noop", "swipe_fill", "plain_repeat"):
        r.hand(NOPRICE if kind == "swipe_fill" else STUDIO, ("s0",), save=False)
        lid = r.ls(statuses=None)[0]["id"]
        steps = []
        for text in P["texts"]:
            b = parsed(lid); mark = len(r.bot.outbox)
            if kind == "plain_repeat":
                r.bot.text(r.uid, text)
            else:
                swipe(text)
            a = parsed(lid)
            steps.append({"said": say(mark),
                          "changed": sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))})
        out["steps"] = steps
    out["bg_errors"] = r.bg_errors
print("RESULT=" + json.dumps(out, ensure_ascii=False, default=str))
'''

_cache = {}


def run_sim(**params):
    key = json.dumps(params, sort_keys=True)
    if key not in _cache:
        path = os.path.join(_TMP, "driver.py")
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


# ------------------------------------------------------------------ b. nhãn trường thiếu
def test_missing_list_names_every_required_field_in_vietnamese():
    """Danh sách "Căn còn thiếu" của mọi trường bắt buộc: không lộ tên khoá thô, đủ mục, mỗi mục khác nhau."""
    res = run_sim(kind="missing_list")
    msgs = [t for t in res["said"] if "còn thiếu" in t]
    assert len(msgs) == 1, res["said"]
    body = msgs[0].split(":", 1)[1].strip().rstrip(".")
    items = [x.strip() for x in body.split(",") if x.strip()]
    assert len(items) == len(res["fields"]), (items, res["fields"])
    assert len(set(items)) == len(items), items
    for field in res["fields"]:
        assert field not in body, (field, body)
    for item in items:
        assert not re.search(r"[a-z]+_[a-z0-9_]+", item), item
        assert re.search(r"[^\x00-\x7f]", item), ("nhãn chưa phải tiếng Việt", item)


# ------------------------------------------------------------------ c. "cập nhật rồi" phải thật
def claims_update(texts):
    return any("cập nhật rồi" in t.lower() for t in texts)


def test_swipe_reply_that_changes_nothing_does_not_claim_update():
    """Vuốt-trả lời thẻ Studio bằng "2 phòng ngủ đường Hồ Nghinh": không trường nào đổi thì không báo "cập nhật rồi"."""
    res = run_sim(kind="swipe_noop", texts=["2 phòng ngủ đường Hồ Nghinh"])
    step = res["steps"][0]
    assert step["changed"] == [], ("điều kiện thử không còn đúng: có trường đổi", step)
    assert step["said"], "bot im lặng hoàn toàn: phải nói gì đó (không đổi gì)"
    assert not claims_update(step["said"]), step["said"]
    assert res["bg_errors"] == []


def test_same_swipe_reply_twice_never_claims_update_the_second_time():
    """Gửi lại đúng câu đó lần hai: chắc chắn không đổi gì, không được báo "cập nhật rồi"."""
    res = run_sim(kind="swipe_noop", texts=["2 phòng ngủ đường Hồ Nghinh", "2 phòng ngủ đường Hồ Nghinh"])
    second = res["steps"][1]
    assert second["changed"] == [], second
    assert not claims_update(second["said"]), second["said"]


def test_plain_text_repeated_does_not_claim_update_the_second_time():
    """Gõ (không vuốt) cùng một câu hai lần khi thẻ còn mở: lần hai không đổi gì thì không báo "cập nhật rồi"."""
    res = run_sim(kind="plain_repeat", texts=["2 phòng ngủ đường Hồ Nghinh", "2 phòng ngủ đường Hồ Nghinh"])
    second = res["steps"][1]
    assert second["changed"] == [], second
    assert second["said"], "bot im lặng hoàn toàn"
    assert not claims_update(second["said"]), second["said"]


def test_control_swipe_that_fills_the_missing_price_still_updates_and_shows_it():
    """Đối chứng (phải xanh trước và sau sửa): thẻ chưa có giá, vuốt-trả lời "Giá 5,9tr": giá được ghi và hiện trên thẻ."""
    res = run_sim(kind="swipe_fill", texts=["Giá 5,9tr"])
    step = res["steps"][0]
    assert "price_vnd" in step["changed"], step
    assert any("5,9" in t for t in step["said"]), step["said"]


# ------------------------------------------------------------------ d. "đang thuê tới <ngày>"
@pytest.fixture(scope="module")
def parser_mod():
    sys.path.insert(0, ROOT)
    # Module-scoped: restore LISTING_AI afterwards, otherwise "0" leaks into every
    # later test on the same xdist worker (test_anthropic_workspace listing_ai ones).
    mp = pytest.MonkeyPatch()
    if "LISTING_AI" not in os.environ:
        mp.setenv("LISTING_AI", "0")
    from intake import parser as listing_parser
    yield listing_parser
    mp.undo()


OCCUPIED = [
    "khách đang thuê tới 15/12",
    "khách đang thuê đến 15/12",
    "đang thuê tới 15/12",
    "căn đang thuê đến ngày 15/12",
    "khách đang thuê tới tháng 12",
    "khách thuê tới 15/12",
    "đang có khách tới tháng 12",
    "hết hợp đồng tháng 12",
]
SEEKING = [
    "cần tìm căn 2PN tầm 10tr",
    "Cần thuê căn hộ 2PN dưới 12tr gần biển",
    "đang tìm thuê studio Sơn Trà",
    "Em cần tìm nhà 3PN ở Ngũ Hành Sơn, ngân sách 15tr",
]


@pytest.mark.parametrize("text", OCCUPIED)
def test_occupied_until_phrase_is_not_a_home_search(parser_mod, text):
    """Câu nói căn đang có khách tới ngày X không được xếp vào nhu cầu tìm nhà (cả ba hàm phân loại)."""
    assert parser_mod.looks_like_renter_request(text) is False, text
    assert parser_mod.intake_verdict(text)[0] != "renter_request", text
    from db import paste_drafts
    assert paste_drafts.intake_route(text)[0] != "renter_request", text


@pytest.mark.parametrize("text", SEEKING)
def test_control_real_home_search_is_still_a_renter_request(parser_mod, text):
    """Đối chứng: câu tìm nhà thật vẫn là nhu cầu tìm nhà."""
    assert parser_mod.looks_like_renter_request(text) is True, text
    assert parser_mod.intake_verdict(text)[0] == "renter_request", text
