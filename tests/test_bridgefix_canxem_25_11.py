"""ACCEPTANCE BRIDGEFIX F11 — màn Cần xem gợi ý ghép theo giờ nhận (docs/design/bridgefix-2026-11-25.md F11,
mẫu ui/mock-bridge-canxem-2026-11-25/, Khanh duyệt 25/11). Viết trước code, Codex không sửa.

HỢP ĐỒNG (đặc tả định tên thì dùng đúng; còn lại test chọn):
- review_queue.list_items: mục ảnh lạc (kind "stray") có ``suggest`` = {"target_kind": "hold"|"listing",
  "target_id", "gap_s": int, "label"} khi có ĐÚNG MỘT bài có chữ trong 10 phút TRƯỚC ảnh (giờ = created_at
  trong DB); không thì ``suggest: None`` + ``no_suggest_reason`` = {"nearest_gap_s": int|None, "count": int}.
  nearest_gap_s = khoảng (giây) từ bài có chữ gần nhất nhận TRƯỚC ảnh, kể cả ngoài cửa sổ 10 phút.
- review_queue.get_item(UID, "stray", id): thêm ``timeline`` (khối {block_kind, kind, id, received_at, source,
  title, photo_count, thumbs}) và ``targets`` (mục gợi ý đứng đầu, ``suggested: True``; mỗi target có
  "target_kind" và "target_id").
- webapp/api_canxem.act_api: "attach" như có sẵn; hành động mới "new_post" cho kind stray → giữ ảnh thành nháp
  ảnh chờ chữ, trả {"ok": True, "hold_id"}; thành công thì mục stray biến khỏi list_items.
- webapp/static/v3/pages-canxem.js (màn /canxem/stray/:id): nút đáy duy nhất "Ghép vào bài", tắt khi chưa chọn
  (ca không gợi ý), bật sẵn khi có gợi ý; bảng chọn bài có nút "Chọn bài này"; đủ 4 trạng thái (bộ chạy node
  của tests/test_v3_n2.py, dùng lại qua import, không sửa).
Không ghim bố cục khác (chờ ảnh 390px).
"""
import re
import time
from pathlib import Path

import pytest

import db
from core import config
from db import paste_drafts
from intake import review_queue

try:
    from webapp import api_canxem
except ImportError:  # pragma: no cover - layout without package
    import api_canxem

ROOT = Path(__file__).resolve().parent.parent
UID = 7_250_111
CANXEM = ROOT / "webapp" / "static" / "v3" / "pages-canxem.js"
TEXT = "Cho thuê căn hộ 2PN Sơn Trà, giá 12tr/tháng, nội thất đầy đủ, gần biển"


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "canxem.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "cx_fix", "Anh Can Xem")
    return UID


def _draft(at, text=TEXT):
    row, _ = paste_drafts.create_paste_draft(UID, UID, raw_text=text, forward_source="Zalo", now=at)
    return row["id"]


def _stray(at, n=2):
    return paste_drafts.hold_photos_for_choice(UID, [f"BFX{at}_{i}" for i in range(n)], now=at,
                                              forward_source="Zalo")  # BRIDGEFIX3: anh lac cau mang kenh nhu feat_intake


def _item(kind, rid, now):
    found = [i for i in review_queue.list_items(UID, now=now) if i["kind"] == kind and i["id"] == rid]
    return found[0] if found else None


def _need_key(item, key):
    if key not in item:
        pytest.fail(f"F11: mục {item['kind']} thiếu khóa '{key}' (tính năng chưa có)")
    return item[key]


def test_one_text_post_within_10_minutes_is_suggested(broker):
    t = time.time() - 3600
    d = _draft(t)
    s = _stray(t + 180)
    it = _item("stray", s, now=t + 200)
    sug = _need_key(it, "suggest")
    assert sug and sug["target_kind"] == "hold" and sug["target_id"] == d, sug
    assert sug["gap_s"] == 180, "gap_s theo created_at trong DB"
    assert sug.get("label")


def test_nearest_of_two_candidates_within_10_minutes_is_suggested(broker):
    """Ngưỡng gợi ý = 10 phút (Khanh 25/11): >= 2 bài <= 10 phút -> gợi ý bài GẦN NHẤT."""
    t = time.time() - 7200
    _draft(t)
    near = _draft(t + 60, TEXT + " (bài hai)")
    s = _stray(t + 300)
    it = _item("stray", s, now=t + 400)
    sug = _need_key(it, "suggest")
    assert sug and sug["target_id"] == near and sug["gap_s"] == 240, sug


@pytest.mark.parametrize("case", ["none", "beyond10"])
def test_no_candidate_within_10_minutes_gives_reason(broker, case):
    t = time.time() - 9000
    if case == "beyond10":
        _draft(t)
        s = _stray(t + 1380)                                    # 23 phút: không gợi ý
        want = {"nearest_gap_s": 1380, "count": 0}
    else:
        s = _stray(t)
        want = {"nearest_gap_s": None, "count": 0}
    it = _item("stray", s, now=t + 4100)
    assert _need_key(it, "suggest") is None
    assert _need_key(it, "no_suggest_reason") == want


def test_get_item_has_timeline_and_suggested_target_first(broker):
    t = time.time() - 3600
    d = _draft(t)
    s = _stray(t + 120)
    res = review_queue.get_item(UID, "stray", s, now=t + 200)
    assert res.get("ok"), res
    tl = _need_key({**res, "kind": "stray"}, "timeline")
    kinds = {(b["block_kind"], b["id"]) for b in tl}
    assert ("text", d) in kinds and ("photos", s) in kinds, tl
    for b in tl:
        assert {"block_kind", "kind", "id", "received_at", "source", "title", "photo_count", "thumbs"} <= set(b)
    targets = _need_key({**res, "kind": "stray"}, "targets")
    assert targets and targets[0].get("suggested") is True and targets[0]["target_id"] == d
    assert sum(1 for x in targets if x.get("suggested")) == 1


def test_attach_to_hold_removes_the_item(broker):
    t = time.time() - 600
    d = _draft(t)
    s = _stray(t + 60)
    body, code = api_canxem.act_api(UID, "stray", s, "attach", {"target_kind": "hold", "target_id": d})
    assert code == 200 and body.get("ok"), body
    assert _item("stray", s, now=time.time()) is None


def test_new_post_keeps_photos_as_photo_draft(broker):
    t = time.time() - 600
    s = _stray(t, n=3)
    body, code = api_canxem.act_api(UID, "stray", s, "new_post", {})
    assert code == 200 and body.get("ok") and body.get("hold_id"), ("F11: thiếu hành động new_post", body, code)
    items = review_queue.list_items(UID)
    assert not [i for i in items if i["kind"] == "stray" and i["id"] == s]
    assert any(i["kind"] == "photohold" and i["photo_count"] == 3 for i in items)


# ------------------------------------------------------------------ v3 tĩnh
def _src():
    return CANXEM.read_text(encoding="utf-8")


def test_static_rules_pages_canxem():
    src = _src()
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", src), "màu chỉ qua token"
    assert "fetch(" not in src and "window.Telegram" not in src
    assert "Chọn bài này" in src, "F11: bảng chọn bài có nút 'Chọn bài này'"
    assert len(re.findall(r"text:\s*(?:T\(\s*)?'Ghép vào bài'", src)) == 1, "F11: đúng một nút đáy 'Ghép vào bài'"


# ------------------------------------------------------------------ v3 bộ chạy node
from test_v3_n2 import has_retry, is_loading, needs_node, text_of, v3  # noqa: E402

_NOW = time.time()
_BASE = {"id": "s1", "kind": "stray", "group": "straypick", "title": "Ảnh chờ chọn bài", "expires_at": _NOW + 7200,
         "photo_count": 2, "thumbs": ["https://img.test/s1-1.jpg", "https://img.test/s1-2.jpg"], "candidates": [],
         "timeline": [
             {"block_kind": "text", "kind": "hold", "id": "h1", "received_at": _NOW - 300, "source": "Zalo",
              "title": "Cho thuê 2PN Sơn Trà", "photo_count": 0, "thumbs": []},
             {"block_kind": "photos", "kind": "stray", "id": "s1", "received_at": _NOW - 120, "source": "Zalo",
              "title": "2 ảnh", "photo_count": 2, "thumbs": ["https://img.test/s1-1.jpg"]}]}
_T1 = {"target_kind": "hold", "target_id": "h1", "label": "Cho thuê 2PN Sơn Trà"}
WITH_SUG = {**_BASE, "suggest": {**_T1, "gap_s": 180}, "targets": [{**_T1, "suggested": True}]}
NO_SUG = {**_BASE, "suggest": None, "no_suggest_reason": {"nearest_gap_s": 900, "count": 0},
          "targets": [{**_T1, "suggested": False}]}
PATH = "/canxem/stray/s1"


def _reply(data):
    return {"/api/canxem/stray/s1": data}


@needs_node
def test_bottom_button_disabled_without_suggestion(tmp_path):
    r = v3(tmp_path, PATH, replies=_reply(NO_SUG))
    main = (r["buttons0"] or {}).get("main") or {}
    assert main.get("text") == "Ghép vào bài" and main.get("disabled"), r["buttons0"]
    assert not (r["buttons0"] or {}).get("secondary"), "đúng một nút đáy"


@needs_node
def test_bottom_button_enabled_with_suggestion(tmp_path):
    r = v3(tmp_path, PATH, replies=_reply(WITH_SUG))
    main = (r["buttons0"] or {}).get("main") or {}
    assert main.get("text") == "Ghép vào bài" and not main.get("disabled"), r["buttons0"]
    assert "Bot gợi ý sẵn" in text_of(r["html"])


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401", "data"])
def test_stray_detail_four_states(tmp_path, mode):
    r = v3(tmp_path, PATH, mode=mode, replies=_reply(NO_SUG))
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    elif mode == "401":
        assert not has_retry(html) and re.search(r"mở lại", html, re.I)
    else:
        assert "Cho thuê 2PN Sơn Trà" in text_of(html), "dòng thời gian hiện khối chữ"
    assert "v3-page" in html



# ====================================================================== lượt test bổ sung (người soát 25/11)
def _old_saved_listing(age_s):
    made = db.create_listing(UID, raw_text=TEXT + " (căn cũ)", status="submitted", source_channel="zalo",
                             parsed={"district": "Sơn Trà", "price_vnd": 9_000_000, "bedrooms": 1})
    lid = made if isinstance(made, str) else (made.get("listing_id") or made.get("id"))
    from contextlib import closing
    with closing(db.core.connect()) as c:
        c.execute("UPDATE tg_listings SET created_at=?, updated_at=? WHERE id=?",
                  (time.time() - age_s, time.time() - age_s, lid))
        c.commit()
    return lid


def test_targets_keep_saved_listings_only_within_24_hours(broker):
    """I (F11 targets): "nháp chữ, căn nháp, căn vừa lưu <= 24 giờ, bài mới chỉ có ảnh". Căn đã lưu 3 ngày
    trước không được nằm trong targets. ĐỎ hiện tại: get_item lấy targets = mọi bridge_join_candidates,
    gồm mọi căn submitted/draft/pending_info tạo trước ảnh, không giới hạn tuổi."""
    old = _old_saved_listing(3 * 86400)
    t = time.time() - 600
    d = _draft(t)
    s = _stray(t + 120)
    res = review_queue.get_item(UID, "stray", s, now=t + 200)
    assert res.get("ok"), res
    ids = [x["target_id"] for x in _need_key({**res, "kind": "stray"}, "targets")]
    assert d in ids, ids
    assert old not in ids, ("căn lưu 3 ngày trước không phải 'căn vừa lưu <= 24 giờ'", ids)


def test_photo_waiting_for_text_item_also_gets_suggest(broker):
    """I (F11): "Mục ảnh lạc (kind=stray) VÀ mục ảnh chờ chữ: list_items thêm suggest". ĐỎ hiện tại:
    review_queue chỉ thêm suggest/no_suggest_reason cho mục stray; mục photohold thiếu khóa."""
    t = time.time() - 3600
    d = _draft(t)
    row, _ = paste_drafts.create_paste_draft(UID, UID, raw_text="", photo_file_ids=["PHW1", "PHW2"],
                                             source="photo", forward_source="Zalo", now=t + 120)
    it = _item("photohold", row["id"], now=t + 200)
    assert it, [i["kind"] for i in review_queue.list_items(UID, now=t + 200)]
    sug = _need_key(it, "suggest")
    assert sug and sug["target_id"] == d and sug["gap_s"] == 120, sug


@needs_node
def test_new_photo_only_post_is_picked_then_bottom_button(tmp_path):
    """I (mẫu ui/mock-bridge-canxem-2026-11-25/ 02b, 04): "Bài mới chỉ có ảnh" là một lựa chọn như các bài
    khác; chạm vào thì chọn nó và bật nút đáy "Ghép vào bài", CHƯA gửi gì; bấm nút đáy mới làm.
    ĐỎ hiện tại: pages-canxem.js gắn click của [data-new-post] chạy thẳng run('new_post') -> gửi POST
    ngay khi chạm, nút đáy vẫn tắt."""
    r = v3(tmp_path, PATH, replies=_reply(NO_SUG), steps=[{"click": "text:Bài mới chỉ có ảnh"}])
    after = r["afters"][0]
    assert after["hit"], "có lựa chọn 'Bài mới chỉ có ảnh' trên màn"
    posts = [c for c in r.get("calls", []) if not c.startswith("GET ")]
    assert posts == [], ("chạm lựa chọn chưa được gửi gì", posts)
    main = (after["buttons"] or {}).get("main") or {}
    assert main.get("text") == "Ghép vào bài" and not main.get("disabled"), after["buttons"]
