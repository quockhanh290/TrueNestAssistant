"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

TEXTFIRST acceptance (3/11, owner decision). A broker forwards the TEXT of a post that came from a
PERSON (forward_origin user / hidden_user), then 1-13 s later forwards the photo ALBUM (also from a
person). The bot must ask exactly like it already does for channel/chat forwards: "ghép ảnh này vào
bài nào" with buttons "Bài 1" and "Căn mới". "Bài 1" -> one listing with all photos and the price
from the text; "Căn mới" -> two separate things, no photo lost or duplicated.
Today (origin user) the bot asks nothing and splits into two drafts: db/paste_drafts.py
forward_photo_action returns "start" when the album is from a person (album_starts_new) and
feat_intake._route_forward_loose then never reaches _ask_forward_text_choice.
Must stay true (FWDSPLIT 88fd56c, REPLYJOIN 2b8a6c3): album first then text from a person = one
listing with no question (Q37); a person's album never asks "Ảnh này cho tin ... phải không".

The simulator runs in a child process (it patches time.time and env); the driver carries its own
post text, album window is the real 2 s, photos 0.3 s apart, caption only on the first photo.
Run from the tree root:
    PYTHONUTF8=1 python -m pytest tests/acceptance/textfirst -q -p no:cacheprovider
"""
import json
import os
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.abspath(os.environ.get("TF_ROOT") or os.getcwd())
_TMP = tempfile.mkdtemp(prefix="textfirst_")

DRIVER = r'''
import json, os, sys, time
ROOT = sys.argv[1]; P = json.loads(sys.argv[2])
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LISTING_AI"] = "0"
from scripts.e2e import runner
runner.safety_check()
runner.load_corpus = lambda *a, **k: {}
from core import utils; from intake import feat_intake
sim = runner.Simulation()
from scripts.e2e.scenarios import q
from scripts.e2e import fake_telegram as ft
TXT = ("🌉 CĂN HỘ – TRẦN PHÚ | GẦN SÔNG HÀN\n💸 Giá thuê: 5tr9/tháng\n📍 Kiệt Trần Phú, cách sông Hàn ~30m\n"
       "✨ Tòa nhà hiện đại | Thang máy\n📍 Trung tâm, yên tĩnh, an ninh\n📶 Wifi FREE | Giặt phơi chung tầng 1\n"
       "💰 Điện: 4.200đ/kWh\n💧 Nước + phí: 150k/người/tháng\n🧹 Dọn phòng: 50k/lần\n"
       "🐾 Pet <2kg: +500k/thú cưng/tháng\n🚫 Không nhận xe điện\n***")
def mk(kind, who=0):
    if kind == "user": return ft.origin_user(user_id=880900 + who, first_name="Người gửi %d" % who)
    if kind == "hidden": return ft.origin_hidden("Người gửi ẩn danh %d" % who)
    if kind == "chat": return ft.origin_chat()
    return ft.origin_channel()
r = q._rig(sim, 881500)
r.broker("free")
fids = ["p%d" % i for i in range(8)]
def album(origin, caption=None, files=None):
    files = files or fids
    mg = "mg-textfirst-%d" % int(time.time() * 1000)
    for i, f in enumerate(files):
        r.bot.fwd_photo(r.uid, f, caption=caption if i == 0 else None, media_group_id=mg, origin=origin)
        if i < len(files) - 1:
            r.bot.advance(0.3)
def snap():
    rows = [{"photos": r.photos(x), "price": r.parsed(x).get("price_vnd")} for x in r.ls()]
    drafts = [{"photos": d.get("photo_file_ids") or [], "raw": (d.get("raw_text") or "")[:30],
               "has_text": bool((d.get("raw_text") or "").strip())} for d in r.drafts()]
    return {"rows": rows, "drafts": drafts}
def labels(start):
    out = []
    for it in r.bot.outbox[start:]:
        for row in getattr(it.get("markup"), "inline_keyboard", None) or []:
            out += [b.text for b in row]
    return out
def texts(start):
    return [m.get("text", "") for m in r.bot.outbox[start:]]
out = {"fids": fids}
kind = P["kind"]
with r.bot.session():
    r.watch_loop()
    feat_intake.MEDIA_GROUP_WINDOW = 2.0
    utils.MEDIA_GROUP_WINDOW = 2.0
    if kind == "text_first":
        r.bot.fwd_text(r.uid, TXT, mk(P["otext"], 0))
        r.bot.advance(P["delay"])
        mark = len(r.bot.outbox)
        album(mk(P["oalbum"], P.get("who", 0)), P.get("caption"))
        r.bot.advance(3.0)
        out["labels"] = labels(mark); out["texts"] = texts(mark)
        out["after_album"] = snap()
        act = P.get("tap")
        if act:
            out["tapped"] = r.tap_like(act)
            r.bot.advance(3.0)
        out["final"] = snap()
    elif kind == "album_first":
        mark = len(r.bot.outbox)
        album(mk(P["oalbum"], 0))
        r.bot.advance(P["delay"])
        r.bot.fwd_text(r.uid, TXT, mk(P["otext"], 0))
        r.bot.advance(2.0)
        out["labels"] = labels(mark); out["texts"] = texts(mark)
        out["final"] = snap()
    elif kind == "single":
        r.bot.fwd_text(r.uid, TXT, mk(P["otext"], 0))
        r.bot.advance(P["delay"])
        mark = len(r.bot.outbox)
        r.bot.fwd_photo(r.uid, "p0", origin=mk(P["oalbum"], 0))
        r.bot.advance(3.0)
        out["labels"] = labels(mark); out["texts"] = texts(mark)
        out["final"] = snap()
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


def asks_which_post(res):
    return any("bài nào" in t for t in res["texts"])


def has_buttons(res):
    return (any(x.startswith("Bài ") for x in res["labels"])
            and "Căn mới" in res["labels"])


def places(state):
    return [x["photos"] for x in state["rows"]] + [x["photos"] for x in state["drafts"]]


def each_photo_once(fids, state):
    for fid in fids:
        assert sum(fid in p for p in places(state)) == 1, (fid, state)


DELAYS = [1, 4, 13]
PERSON = ["user", "hidden"]
GROUPISH = ["channel", "chat"]


@pytest.mark.parametrize("delay", DELAYS)
@pytest.mark.parametrize("origin", PERSON)
def test_person_text_then_person_album_asks_which_post(origin, delay):
    """Chữ từ người rồi album từ người sau 1/4/13 giây: bot hỏi ghép vào bài nào, có nút Bài 1 và Căn mới."""
    res = run_sim(kind="text_first", otext=origin, oalbum=origin, delay=delay)
    assert asks_which_post(res), res["texts"]
    assert has_buttons(res), res["labels"]
    assert res["bg_errors"] == []


@pytest.mark.parametrize("delay", DELAYS)
@pytest.mark.parametrize("origin", PERSON)
def test_pick_post_gives_one_listing_with_eight_photos_and_price(origin, delay):
    """Bấm Bài 1: đúng 1 căn 8 ảnh giá 5,9tr lấy từ chữ, không còn nháp mồ côi."""
    res = run_sim(kind="text_first", otext=origin, oalbum=origin, delay=delay, tap="Bài 1")
    assert res.get("tapped"), ("không có nút Bài 1", res["labels"])
    fin = res["final"]
    assert len(fin["rows"]) == 1, fin
    assert sorted(fin["rows"][0]["photos"]) == sorted(res["fids"])
    assert fin["rows"][0]["price"] == 5_900_000
    assert fin["drafts"] == [], fin
    assert res["bg_errors"] == []


@pytest.mark.parametrize("delay", DELAYS)
def test_new_listing_keeps_both_sides_apart_without_losing_photos(delay):
    """Bấm Căn mới: ảnh thành bài riêng, chữ còn bài riêng, đủ 8 ảnh mỗi ảnh đúng một chỗ."""
    res = run_sim(kind="text_first", otext="user", oalbum="user", delay=delay, tap="Căn mới")
    assert res.get("tapped"), ("không có nút Căn mới", res["labels"])
    fin = res["final"]
    each_photo_once(res["fids"], fin)
    assert len(fin["rows"]) + len(fin["drafts"]) >= 2, fin
    assert any(d["has_text"] and not d["photos"] for d in fin["drafts"]) \
        or any(x["price"] == 5_900_000 and not x["photos"] for x in fin["rows"]), fin
    assert res["bg_errors"] == []


@pytest.mark.parametrize("delay", DELAYS)
@pytest.mark.parametrize("origin", GROUPISH)
def test_channel_and_chat_keep_asking_which_post(origin, delay):
    """Hồi quy: origin kênh/nhóm vẫn hỏi Bài 1/Căn mới như cũ; bấm Bài 1 ra 1 căn 8 ảnh giá 5,9tr."""
    res = run_sim(kind="text_first", otext=origin, oalbum=origin, delay=delay, tap="Bài 1")
    assert asks_which_post(res) and has_buttons(res), (res["texts"], res["labels"])
    fin = res["final"]
    assert len(fin["rows"]) == 1 and sorted(fin["rows"][0]["photos"]) == sorted(res["fids"]), fin
    assert fin["rows"][0]["price"] == 5_900_000
    assert fin["drafts"] == []


@pytest.mark.parametrize("origin", PERSON)
def test_album_first_then_text_from_person_still_joins_without_asking(origin):
    """Hồi quy Q37: album từ người trước, chữ sau 13 giây vẫn ra 1 căn 8 ảnh giá 5,9tr, 0 chạm, không hỏi."""
    res = run_sim(kind="album_first", otext=origin, oalbum=origin, delay=13)
    fin = res["final"]
    assert len(fin["rows"]) == 1, fin
    assert sorted(fin["rows"][0]["photos"]) == sorted(res["fids"])
    assert fin["rows"][0]["price"] == 5_900_000
    assert fin["drafts"] == []
    assert not asks_which_post(res) and not any(x.startswith("Bài ") for x in res["labels"])


@pytest.mark.parametrize("origin", PERSON + GROUPISH)
def test_single_photo_six_seconds_after_text_behaves_like_channel(origin):
    """Hồi quy fwdfix: chữ rồi ảnh lẻ sau 6 giây (ngoài cửa sổ 5 giây) cho cùng kết quả với mọi origin, ảnh không mất."""
    res = run_sim(kind="single", otext=origin, oalbum=origin, delay=6)
    ref = run_sim(kind="single", otext="channel", oalbum="channel", delay=6)
    assert asks_which_post(res) == asks_which_post(ref), (res["texts"], ref["texts"])
    assert has_buttons(res) == has_buttons(ref)
    assert len(res["final"]["rows"]) == len(ref["final"]["rows"])
    assert len(res["final"]["drafts"]) == len(ref["final"]["drafts"])
    if not asks_which_post(res):
        each_photo_once(["p0"], res["final"])


@pytest.mark.parametrize("delay", [4, 13])
@pytest.mark.parametrize("origin", PERSON)
def test_other_persons_album_splits_into_new_draft_without_asking(origin, delay):
    """Chủ dự án 3/11: album của người KHÁC người gửi chữ (user khác id, hidden khác tên) tách thẳng nháp ảnh mới, không hỏi, đủ ảnh."""
    res = run_sim(kind="text_first", otext=origin, oalbum=origin, who=5, delay=delay)
    after = res["after_album"]
    assert not asks_which_post(res), res["texts"]
    assert not any(x.startswith("Bài ") for x in res["labels"]), res["labels"]
    each_photo_once(res["fids"], after)
    assert after["rows"] == [], after
    assert len(after["drafts"]) == 2, after
    assert any(d["has_text"] and not d["photos"] for d in after["drafts"]), after
    assert any(not d["has_text"] and sorted(d["photos"]) == sorted(res["fids"]) for d in after["drafts"]), after
    assert res["bg_errors"] == []
