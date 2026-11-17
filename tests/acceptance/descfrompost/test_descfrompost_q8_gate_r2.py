"""DESCFROMPOST acceptance, gate round 2, NEW owner decision 23/10 (Q8).

ACCEPTANCE FILE (rule R21): written by the gate; Codex must not edit, rename,
skip or xfail it. Codex makes it pass by changing product code only.

Owner 23/10 (Q8, replaces the coordinator default of _spec_descfrompost.md
section G "a template line edited by hand counts as free text"): when the
free text is extracted, every line that STARTS with one of the icons the post
template writes (post_template.build_post: 🏠 💰 📍 🛏️ 🛁 📐 🌅 ✨ ⭐ 💡 📋 📞 💬)
is dropped, even when the broker edited its text. A line that starts with
another emoji (🔥) or holds a template icon later in the line stays free text
(owner 20/10: never guess from any emoji).

Measured on gate round 2 (main dae7379 + lane): each test below fails with an
AssertionError because an edited template line ends up in the description.
"""
import pytest

from dfp_harness import DESC, PHONE_SHOWN, Harness, lines_of, web_use_ok

EXTRA = "Chủ nhà dễ thương, hỗ trợ dọn vào cuối tuần."


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _save_edited(h, uid, edit, *extra_lines):
    """Generate the vi post, let edit(line) rewrite each line, append extra lines."""
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    edited = "\n".join(edit(line) for line in post.split("\n"))
    assert edited != post, "the edit changed nothing; the probe is void"
    text = edited + ("\n\n" + "\n".join(extra_lines) if extra_lines else "")
    status, body = h.web_save(uid, lid, "vi", text)
    assert status == 200, body
    return lid, text


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_an_edited_price_line_is_dropped(h):
    uid = h.broker(56101)
    lid, text = _save_edited(
        h, uid, lambda l: l + " (thương lượng)" if l.startswith("💰") else l, EXTRA)
    assert any(l.startswith("💰") and l.endswith("(thương lượng)") for l in lines_of(text))
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_an_edited_phone_line_and_title_are_dropped(h):
    uid = h.broker(56102)

    def edit(line):
        if line.startswith("📞"):
            return f"📞 {PHONE_SHOWN} (chỉ Zalo)"
        if line.startswith("🏠"):
            return line + " — giá tốt"
        return line
    lid, _ = _save_edited(h, uid, edit, EXTRA)
    web_use_ok(h, uid, lid)
    desc = h.description(lid)
    assert desc == f"{DESC}\n\n{EXTRA}", desc
    assert PHONE_SHOWN not in desc


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_a_broker_line_starting_with_a_template_icon_is_dropped_with_or_without_fe0f(h):
    uid = h.broker(56103)
    lid, _ = _save_edited_extra(h, uid, "📍 Đi bộ 3 phút ra biển", "🛏 Giường 1m8 mới", EXTRA)
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{EXTRA}"


def _save_edited_extra(h, uid, *extra_lines):
    lid = h.listing(uid)
    post = h.generated(uid, lid, "vi")
    text = post + "\n\n" + "\n".join(extra_lines)
    status, body = h.web_save(uid, lid, "vi", text)
    assert status == 200, body
    return lid, text


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_other_emoji_and_mid_line_icons_stay_free_text(h):
    """Q8 acts on the edited price line while the 🔥 line and the mid-line icon stay (R17)."""
    uid = h.broker(56104)
    promo = "🔥 Giảm 1 triệu tháng đầu"
    mid = "Gần chợ 📍 5 phút đi bộ"
    lid, _ = _save_edited_extra(h, uid, promo, mid, EXTRA)
    # an edited price line forces Q8 to act in the same post
    status, body = h.web_save(uid, lid, "vi", "\n".join(
        (l + " (thương lượng)" if l.startswith("💰") else l)
        for l in (h.stored_posts(lid)["vi"]).split("\n")))
    assert status == 200, body
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{promo}\n{mid}\n{EXTRA}"


@pytest.mark.skip(reason="Thay bởi RAWDESC 08/11: nút Dùng làm mô tả căn / Lấy từ bài đăng đã bỏ (chờ Khanh duyệt xóa, G12)")
def test_must_stay_without_any_edit_other_emoji_and_mid_line_icon_are_kept(h):
    """Must-stay probe (R17), not xfail: green today, must stay green after Q8."""
    uid = h.broker(56105)
    promo = "🔥 Giảm 1 triệu tháng đầu"
    mid = "Gần chợ 📍 5 phút đi bộ"
    lid, _ = _save_edited_extra(h, uid, promo, mid, EXTRA)
    web_use_ok(h, uid, lid)
    assert h.description(lid) == f"{DESC}\n\n{promo}\n{mid}\n{EXTRA}"