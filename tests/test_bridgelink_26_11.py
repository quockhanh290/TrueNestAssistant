"""ACCEPTANCE BRIDGELINK (Khanh 26/11, popup "Mở thẳng mọi loại") — viết trước code, Codex không sửa.

Câu nhắc trên cầu khi chỉ còn 1 bài chờ (BRIDGEOPEN, bridge_save._remind) đang kèm t.me/<bot>?startapp=cx (danh sách Cần xem).
Nay link mở thẳng mục Cần xem của bài đó: startapp=cx_<k>_<hex> -> /canxem/<kind>/<id> (router.js fromStartParam).
  k: h=hold, p=photohold, c=cap (id pd:<16hex>), s=stray (ph:<16hex>), d=draft (tg:<12hex>), u=dup (token <12hex>).
Mã chỉ chữ thường/số/gạch dưới (CLAUDE.md B.16). Cầu tra kind qua review_queue.list_items của CHÍNH môi giới đó;
không thấy mục nào -> lùi về startapp=cx. Quyền vẫn kiểm ở máy chủ (get_item lọc theo môi giới), start_param chỉ chọn màn.
Ưu tiên khi một bài có nhiều mục: dup > stray > hold/photohold/cap > draft (câu ghép ảnh hỏi về ẢNH, không về nháp).
"""
import json
import re
import shutil
import subprocess
import time
from contextlib import closing
from pathlib import Path

import pytest

import bridge_save
import db
from core import config
from db import bridge as B
from db import listing_dupupdate
from db import paste_drafts
from db import whatsapp as wam
from db import zalo as zdb
from intake import review_queue

ROOT = Path(__file__).resolve().parents[1]
UID, OTHER = 7_261_101, 7_261_102
BOT = "truenest_test_bot"
CODE = re.compile(r"https://t\.me/" + BOT + r"\?startapp=([a-z0-9_]{1,64})$")


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "link.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "BOT_USERNAME", BOT)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    for uid in (UID, OTHER):
        db.get_or_create_broker(uid, f"cau_link_{uid}", "Anh Link")
        db.update_broker(uid, pronoun="anh")
    B.open_session(UID, "zalo")
    return UID


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        cur = c.execute(query, args)
        c.commit()
        return [tuple(r) for r in cur.fetchall()] if cur.description else []


def _ask(text, datas, mid=20, channel="zalo"):
    opts = [{"n": i, "label": f"chọn {i}", "data": d} for i, d in enumerate(datas, 1)]
    assert B.add_relay(UID, channel, text, opts, mid, now=time.time() - 3600)


def _link_code(channel="zalo"):
    rows = _sql("SELECT text FROM bridge_relay_out WHERE broker_id=? AND channel=? AND tg_message_id IS NULL"
                " ORDER BY id", (UID, channel))
    assert rows, "không có câu nhắc"
    last = rows[-1][0].splitlines()[-1]
    m = CODE.search(last)
    assert m, last
    return m.group(1)


def _hold(uid=UID):
    row, _ = paste_drafts.create_paste_draft(uid, uid, raw_text="Cho thuê căn hộ 2PN Sơn Trà 7tr")
    return row["id"]


def _stray(uid=UID):
    hold = paste_drafts.hold_photos_for_choice(uid, ["AgACAgUAAx0Cfake1", "AgACAgUAAx0Cfake2"])
    return hold["id"] if isinstance(hold, dict) else hold


def _draft(uid=UID):
    out = db.create_listing(uid, raw_text="Căn hộ 2PN Sơn Trà 7tr", parsed={"bedrooms": 2})
    return out["id"] if isinstance(out, dict) else (out[0] if isinstance(out, tuple) else out)


def _kinds(uid=UID):
    return {(i["kind"], str(i["id"])) for i in review_queue.list_items(uid)}


# ------------------------------------------------------------------ cầu: mã đúng loại
def test_hold_draft_link_opens_that_hold(broker):
    pd = _hold()
    assert ("hold", pd) in _kinds(), "tiền đề: nháp có chữ là mục 'hold'"
    _ask("Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này nhé.", [f"paste:cancel:{pd}"])
    assert bridge_save.answer_to_bot(UID, "9", "zalo")["kind"] == "remind"
    assert _link_code() == "cx_h_" + pd[3:]


def test_photo_join_question_links_the_stray_photos_not_the_draft(broker):
    pd, ph = _hold(), _stray()
    assert ("stray", ph) in _kinds()
    _ask("Anh muốn ghép ảnh này vào bài nào ạ?", [f"paste:pick:{pd}:{ph}", f"paste:new:{ph}"])
    bridge_save.answer_to_bot(UID, "9", "zalo")
    assert _link_code() == "cx_s_" + ph[3:]


def test_listing_draft_question_links_the_draft(broker):
    tg = _draft()
    assert ("draft", tg) in _kinds(), "tiền đề: căn status draft là mục 'draft'"
    _ask("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?",
         [f"editval:{tg}:district:{d}:0:s:a:i" for d in ("cam_le", "hai_chau", "son_tra")])
    bridge_save.answer_to_bot(UID, "9", "zalo")
    assert _link_code() == "cx_d_" + tg[3:]


def test_duplicate_hold_wins_over_the_held_post(broker):
    pd = _hold()
    token = listing_dupupdate.create_duplicate_hold(UID, pd, "paste_draft", [])
    token = token if isinstance(token, str) else token["token"]
    kinds = _kinds()
    if ("dup", token) not in kinds:
        pytest.skip(f"tiền đề: tin trùng không có bài cũ không thành mục dup ({sorted(kinds)})")
    _ask("Căn này giống căn đã có", [f"paste:cancel:{pd}"])
    bridge_save.answer_to_bot(UID, "9", "zalo")
    assert _link_code() == "cx_u_" + token


def test_post_of_another_broker_falls_back_to_the_list(broker):
    pd = _hold(OTHER)                         # khoá bài có thật nhưng thuộc môi giới khác
    _ask("Em đã giữ bài của anh rồi 📝", [f"paste:cancel:{pd}"])
    bridge_save.answer_to_bot(UID, "9", "zalo")
    assert _link_code() == "cx"


def test_unknown_or_finished_post_falls_back_to_the_list(broker):
    _ask("Em tóm tắt lại tin này nhé:", ["cfm:save:tg:0a1b2c3d4e5f"])
    bridge_save.answer_to_bot(UID, "9", "zalo")
    assert _link_code() == "cx"


def test_whatsapp_gets_the_same_direct_link(broker):
    B.open_session(UID, "whatsapp")
    pd = _hold()
    _ask("Em đã giữ bài của anh rồi 📝", [f"paste:cancel:{pd}"], channel="whatsapp")
    bridge_save.answer_to_bot(UID, "9", "whatsapp")
    assert _link_code("whatsapp") == "cx_h_" + pd[3:]


def test_two_posts_still_have_no_link(broker):
    pd, tg = _hold(), _draft()
    _ask("Em đã giữ bài của anh rồi 📝", [f"paste:cancel:{pd}"], mid=14)
    _ask("Em tóm tắt lại tin này nhé:", [f"cfm:save:{tg}"], mid=23)
    bridge_save.answer_to_bot(UID, "9", "zalo")
    text = _sql("SELECT text FROM bridge_relay_out WHERE tg_message_id IS NULL ORDER BY id")[-1][0]
    assert text.startswith("Đang có 2 căn chờ hoàn tất.") and "http" not in text


# ------------------------------------------------------------------ router: chạy hàm thật bằng node
def _router_fn():
    src = (ROOT / "webapp/static/v2/router.js").read_text(encoding="utf-8")
    start = src.index("function fromStartParam(p)")
    depth, i = 0, src.index("{", start)
    while True:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        if depth == 0:
            return src[start:i + 1]
        i += 1


def _route(codes):
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    js = _router_fn() + "\nconsole.log(JSON.stringify(" + json.dumps(codes) + ".map(fromStartParam)));"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30, check=True)
    return dict(zip(codes, json.loads(out.stdout)))


H16, H12 = "00aa11bb22cc33dd", "0a1b2c3d4e5f"


def test_router_maps_every_kind_to_its_canxem_detail():
    got = _route([f"cx_h_{H16}", f"cx_p_{H16}", f"cx_c_{H16}", f"cx_s_{H16}", f"cx_d_{H12}", f"cx_u_{H12}"])
    assert got == {
        f"cx_h_{H16}": f"/canxem/hold/pd:{H16}",
        f"cx_p_{H16}": f"/canxem/photohold/pd:{H16}",
        f"cx_c_{H16}": f"/canxem/cap/pd:{H16}",
        f"cx_s_{H16}": f"/canxem/stray/ph:{H16}",
        f"cx_d_{H12}": f"/canxem/draft/tg:{H12}",
        f"cx_u_{H12}": f"/canxem/dup/{H12}",
    }


def test_router_rejects_malformed_codes_and_keeps_old_ones():
    bad = [f"cx_h_{H12}", f"cx_d_{H16}", f"cx_s_{H16.upper()}", f"cx_z_{H16}", "cx_h_", f"cx_h_{H16}x"]
    got = _route(bad + ["cx", f"l_{H12}"])
    assert all(got[b] == "" for b in bad), got
    assert got["cx"] == "/canxem" and got[f"l_{H12}"] == f"/listings/tg:{H12}"
