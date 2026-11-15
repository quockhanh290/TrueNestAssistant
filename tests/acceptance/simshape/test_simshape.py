"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

SIMSHAPE acceptance (3/11). The broker simulator must feed the bot messages shaped like the
ones Telegram really sent on the owner's phone (bot.log 3/11 07:53): an album FORWARDED FROM A
PERSON (forward_origin=user), 8 photos about 0.3 s apart, caption only on the first photo, each
photo with 4-5 sizes, the loose text ~30 s later. Before this round the simulator forged only
channel forwards, forced the album window to 0.05 s and spaced photos 0.01 s apart.

Contract for Codex (the tests only use names that already exist):
  scenario_support.send_forward_album(sim, uid, files, caption, origin): caption on the FIRST
      photo only, photos 0.3 s apart on the sim clock (sim.bot.advance), each photo with >= 4
      sizes; it must be called by at least one scenario in scripts/e2e/scenarios.
  fake_telegram.origin_user / origin_chat: PTB MessageOriginUser / MessageOriginChat.
  BotLayer.session(): leaves utils/feat_intake MEDIA_GROUP_WINDOW at the product value.
  scenarios/q.py _user_album default gap = 0.3 (was 0.01).
The simulator is driven in a child process (it patches time.time and env); the corpus under
.coord is NOT needed (the driver carries its own post text).
Run from the tree root:
    PYTHONUTF8=1 python -m pytest tests/acceptance/simshape -q -p no:cacheprovider
"""
import ast
import json
import os
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.abspath(os.environ.get("SS_ROOT") or os.getcwd())
SCEN = os.path.join(ROOT, "scripts", "e2e", "scenarios")
_TMP = tempfile.mkdtemp(prefix="simshape_")

DRIVER = r'''
import json, logging, os, sys, time
ROOT, kind, origin_kind = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LISTING_AI"] = "0"
from scripts.e2e import runner
runner.safety_check()
runner.load_corpus = lambda *a, **k: {}
from core import utils; from intake import feat_intake
BEFORE = (utils.MEDIA_GROUP_WINDOW, feat_intake.MEDIA_GROUP_WINDOW)
sim = runner.Simulation()
from scripts.e2e.scenarios import q
from scripts.e2e import fake_telegram as ft
from scripts.e2e.scenario_support import send_forward_album
CAP = "Dự án: \nThông tin chi tiết: Căn hộ cao cấp trung tâm Hải Châu\n2 phòng ngũ - 2 wc\nGiá 22 triệu"
TXT = ("🌉 CĂN HỘ – TRẦN PHÚ | GẦN SÔNG HÀN\n💸 Giá thuê: 5tr9/tháng\n📍 Kiệt Trần Phú, cách sông Hàn ~30m\n"
       "✨ Tòa nhà hiện đại | Thang máy\n📍 Trung tâm, yên tĩnh, an ninh\n📶 Wifi FREE | Giặt phơi chung tầng 1\n"
       "💰 Điện: 4.200đ/kWh\n💧 Nước + phí: 150k/người/tháng\n🧹 Dọn phòng: 50k/lần\n"
       "🐾 Pet <2kg: +500k/thú cưng/tháng\n🚫 Không nhận xe điện\n***")
records = []
class H(logging.Handler):
    def emit(self, rec):
        m = rec.getMessage()
        if m.startswith("intake "):
            records.append({"t": time.time(), "msg": m})
logging.getLogger("linh").addHandler(H()); logging.getLogger("linh").setLevel(logging.INFO)
r = q._rig(sim, 881000)
r.broker("free")
fids = [f"p{i}" for i in range(8)]
origin = ft.origin_user() if origin_kind == "user" else ft.origin_chat()
def snap():
    rows = [{"photos": r.photos(x), "price": r.parsed(x).get("price_vnd")} for x in r.ls()]
    drafts = [{"photos": d.get("photo_file_ids") or [], "raw": (d.get("raw_text") or "")[:40]} for d in r.drafts()]
    return rows, drafts
out = {"before": BEFORE, "fids": fids}
with r.bot.session():
    r.watch_loop()
    out["in_session"] = (utils.MEDIA_GROUP_WINDOW, feat_intake.MEDIA_GROUP_WINDOW)
    if kind == "shape":
        send_forward_album(sim, r.uid, fids, CAP, origin)
        r.bot.advance(3.0)
        r.bot.fwd_text(r.uid, TXT, origin)
        r.bot.advance(1.0)
    elif kind == "caption_then_text":
        send_forward_album(sim, r.uid, fids, CAP, origin)
        r.bot.advance(3.0)
        out["after_album"] = snap()
        r.bot.advance(30.0)
        r.bot.fwd_text(r.uid, TXT, origin)
        r.bot.advance(1.0)
        out["after_text"] = snap()
    elif kind == "plain_then_text":
        send_forward_album(sim, r.uid, fids, None, origin)
        r.bot.advance(13.0)
        r.bot.fwd_text(r.uid, TXT, origin)
        r.bot.advance(1.0)
        out["after_text"] = snap()
    elif kind == "text_first":
        r.bot.fwd_text(r.uid, TXT, origin)
        r.bot.advance(13.0)
        send_forward_album(sim, r.uid, fids, None, origin)
        r.bot.advance(3.0)
        out["after_album"] = snap()
        taps = 1 if r.tap_like("Bài") else 0
        r.bot.advance(2.0)
        out["taps"] = taps
        out["after_text"] = snap()
    out["bg_errors"] = r.bg_errors
out["records"] = records
print("RESULT=" + json.dumps(out, ensure_ascii=False, default=str))
'''

_cache = {}


def run_sim(kind, origin):
    key = (kind, origin)
    if key not in _cache:
        path = os.path.join(_TMP, "driver.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(DRIVER)
        env = {k: v for k, v in os.environ.items() if k != "BOT_DB_PATH"}
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", LISTING_AI="0")
        p = subprocess.run([sys.executable, path, ROOT, kind, origin], cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT=")), None)
        assert line, "driver không chạy được: " + (p.stderr or p.stdout)[-1500:]
        _cache[key] = json.loads(line[len("RESULT="):])
    return _cache[key]


def shape(msg):
    return dict(part.partition("=")[::2] for part in msg.split() if "=" in part)


def photo_records(res):
    return [x for x in res["records"] if x["msg"].startswith("intake photo")]


def all_photo_places(state):
    rows, drafts = state
    return [x["photos"] for x in rows] + [x["photos"] for x in drafts]


ORIGINS = ["user", "chat"]


@pytest.mark.parametrize("origin", ORIGINS)
def test_fake_album_has_real_forward_origin_and_sizes(origin):
    """Tin giả dựng đúng origin user/chat và mỗi ảnh có >= 4 kích cỡ, như tin thật trong bot.log."""
    res = run_sim("shape", origin)
    photos = photo_records(res)
    assert len(photos) == 8
    for rec in photos:
        s = shape(rec["msg"])
        assert s["forward_origin"] == origin
        assert int(s["photo_sizes"]) >= 4
    texts = [shape(x["msg"]) for x in res["records"] if x["msg"].startswith("intake text")]
    assert texts and all(t["forward_origin"] == origin for t in texts)


@pytest.mark.parametrize("origin", ORIGINS)
def test_fake_album_caption_only_on_first_photo_and_one_group(origin):
    """Chú thích chỉ nằm ở ảnh đầu và cả 8 ảnh chung một media_group_id, như album thật."""
    photos = photo_records(run_sim("shape", origin))
    shapes = [shape(x["msg"]) for x in photos]
    assert int(shapes[0]["caption_length"]) > 0
    assert all(int(s["caption_length"]) == 0 for s in shapes[1:])
    groups = {s["media_group_id"] for s in shapes}
    assert len(groups) == 1 and "none" not in groups


def test_fake_album_photos_are_spaced_about_a_third_of_a_second():
    """Ảnh trong album cách nhau ~0,3 s trên đồng hồ sim (thật 0,23-0,32 s), không dồn cùng lúc."""
    times = [x["t"] for x in photo_records(run_sim("shape", "user"))]
    gaps = [b - a for a, b in zip(times, times[1:])]
    assert gaps and all(0.2 <= g <= 0.4 for g in gaps), gaps


def test_sim_does_not_shrink_the_album_window():
    """Sim không ép cửa sổ gom album nhỏ hơn giá trị sản phẩm (trước đây ép 0,05 s)."""
    res = run_sim("shape", "user")
    before = res["before"]
    assert before[0] >= 2 and before[1] >= 2
    assert res["in_session"][0] >= before[0]
    assert res["in_session"][1] >= before[1]


@pytest.mark.parametrize("origin", ORIGINS)
def test_album_with_caption_is_one_listing_with_eight_photos(origin):
    """Album 8 ảnh forward từ người/nhóm có chú thích ở ảnh đầu ra đúng 1 căn 8 ảnh, không nháp rơi."""
    res = run_sim("caption_then_text", origin)
    rows, drafts = res["after_album"]
    assert len(rows) == 1, res["after_album"]
    assert sorted(rows[0]["photos"]) == sorted(res["fids"])
    assert drafts == []
    assert res["bg_errors"] == []


@pytest.mark.parametrize("origin", ORIGINS)
def test_loose_text_30s_later_does_not_make_a_wrong_duplicate_listing(origin):
    """Chữ rời tới 30 s sau album đã lưu không sinh căn thứ hai và không làm mất hay nhân đôi ảnh."""
    res = run_sim("caption_then_text", origin)
    rows, drafts = res["after_text"]
    assert len(rows) == 1, res["after_text"]
    assert sorted(rows[0]["photos"]) == sorted(res["fids"])
    places = all_photo_places(res["after_text"])
    for fid in res["fids"]:
        assert sum(fid in p for p in places) == 1, (fid, places)


@pytest.mark.parametrize("origin", ORIGINS)
def test_plain_album_then_text_joins_into_one_listing(origin):
    """Album không chú thích rồi chữ forward 13 s sau (hành vi Q37 thật + FWDSPLIT) ghép thành 1 căn 8 ảnh + giá."""
    res = run_sim("plain_then_text", origin)
    rows, drafts = res["after_text"]
    assert len(rows) == 1, res["after_text"]
    assert sorted(rows[0]["photos"]) == sorted(res["fids"])
    assert rows[0]["price"] == 5_900_000
    assert drafts == []


@pytest.mark.parametrize("origin", ORIGINS)
def test_text_first_then_album_keeps_every_photo_once(origin):
    """Chữ tới trước, album 13 s sau: không mất ảnh nào, không nhân đôi, tối đa 1 căn, tối đa 1 chạm để xử lý."""
    res = run_sim("text_first", origin)
    state = res["after_text"]
    places = all_photo_places(state)
    for fid in res["fids"]:
        assert sum(fid in p for p in places) == 1, (fid, state)
    assert len(state[0]) <= 1, state
    assert res["taps"] <= 1
    assert res["bg_errors"] == []


def _calls(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else getattr(f, "attr", None)
            if name:
                yield name


def _scenario_trees():
    for fn in sorted(os.listdir(SCEN)):
        if fn.endswith(".py"):
            with open(os.path.join(SCEN, fn), encoding="utf-8") as fh:
                yield fn, ast.parse(fh.read())


def _defined_names():
    names = set()
    for rel in ("fake_telegram.py", "scenario_support.py"):
        with open(os.path.join(ROOT, "scripts", "e2e", rel), encoding="utf-8") as fh:
            names |= {n.name for n in ast.walk(ast.parse(fh.read())) if isinstance(n, ast.FunctionDef)}
    return names


def test_forward_helpers_are_not_dead_code():
    """send_forward_album và origin_user/origin_chat (nếu còn) được ít nhất một kịch bản sim gọi thật."""
    called = set()
    for _fn, tree in _scenario_trees():
        called |= set(_calls(tree))
    defined = _defined_names()
    for name in ("send_forward_album", "origin_user", "origin_chat"):
        if name in defined:
            assert name in called, f"{name} còn định nghĩa nhưng không kịch bản nào gọi"


def test_user_album_helper_gap_is_realistic():
    """Hàm _user_album trong q.py cách ảnh >= 0,2 s (thật ~0,3 s), không còn 0,01 s."""
    with open(os.path.join(SCEN, "q.py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fn = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_user_album"), None)
    if fn is None:
        pytest.skip("_user_album đã được thay bằng helper khác (test_forward_helpers_are_not_dead_code kiểm helper mới)")
    names = [a.arg for a in fn.args.args]
    defaults = dict(zip(names[-len(fn.args.defaults):], fn.args.defaults))
    gap = defaults.get("gap")
    assert isinstance(gap, ast.Constant) and gap.value >= 0.2, "không có gap mặc định >= 0,2"
