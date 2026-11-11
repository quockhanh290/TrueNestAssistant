"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

CHATFIX nhóm B (Khanh chọn sửa 11/11): tin thừa.
B1  c03: chọn quận bằng nút khi đó là trường thiếu duy nhất -> bot gửi "Đã lưu khu vực Sơn Trà ✓"
    rồi sửa tin câu hỏi thành "Đã lưu ✅": hai thay đổi cho một chạm. Phải còn MỘT.
B2  c06: bấm "Cập nhật căn cũ" (trùng căn) -> bot gửi lại tóm tắt căn cũ kèm nút
    "Đúng rồi, lưu tin" (cfm:save:<căn cũ>) dù căn đã lưu. Sau cập nhật không còn nút lưu tin.
Kiểm ý, không kiểm nguyên câu.
"""
from cf_harness import bot_after, buttons, scenario


def test_b1_district_button_gives_one_reply():
    res = scenario("b1_district")
    outs = bot_after(res, res["state"]["mark"])
    assert len(outs) == 1, \
        f"chạm một nút quận ra {len(outs)} tin/sửa tin: {[o['text'][:40] for o in outs]}"


def test_b1_guard_district_saved_and_listing_submitted():
    res = scenario("b1_district")
    rows = res["state"]["listings"]
    assert len(rows) == 1 and rows[0]["district"] == "Sơn Trà", rows
    assert rows[0]["status"] != "draft", f"căn vẫn nháp sau khi trả lời trường thiếu cuối: {rows}"
    outs = bot_after(res, res["state"]["mark"])
    assert outs and any("lưu" in o["text"].lower() for o in outs), "không còn câu báo đã lưu"


def test_b2_no_save_button_after_duplicate_update():
    res = scenario("b2_dupupdate")
    after = buttons(bot_after(res, res["state"]["mark"]))
    saves = [(lab, d) for lab, d in after if d.startswith("cfm:save:") or "lưu tin" in lab.lower()]
    assert not saves, f"sau 'Cập nhật căn cũ' vẫn còn nút lưu tin: {saves}"


def test_b2_guard_old_listing_updated_once():
    res = scenario("b2_dupupdate")
    rows = res["state"]["listings"]
    assert len(rows) == 1, f"cập nhật căn cũ lại sinh thêm căn: {rows}"
    assert rows[0]["photos"] == 2, f"ảnh mới không vào căn cũ: {rows}"
    assert rows[0]["status"] != "draft", rows
    assert bot_after(res, res["state"]["mark"]), "không có câu báo đã cập nhật"


def test_b2_guard_new_post_still_has_save_button():
    """Bảo vệ: bài mới (không trùng) vẫn có nút lưu tin."""
    datas = [d for _, d in buttons(bot_after(scenario("b2_newpost_guard")))]
    assert any(d.startswith("cfm:save:") for d in datas), datas
