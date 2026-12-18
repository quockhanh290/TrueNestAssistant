"""V3FIX 27/11/2026: màn "Bài đăng hiện gì" /v3/settings/post theo đặc tả QA3 Q9a-Q9e (Khanh 23/11, thay mẫu 19/11:
bỏ "Cả hai", bỏ "Đóng dấu TrueNest lên ảnh", bỏ "Mẫu mặc định"), cộng phản hồi đã lưu rõ ràng.

Đặc tả: docs/design/v3-qa3-spec-2026-11-23.md mục Q9. Test Q9 lấy nguyên từ bản chấp nhận QA3 (commit 90ee15bf,
tests/test_v3_qa3.py, chưa vào main); thêm test phản hồi đã lưu (V3FIX).
Khuôn như tests/test_v3_qa2.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật, Telegram giả, khung 390x844.
Chạy: python -m pytest tests/test_v3fix_settings_post.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re

import pytest

from test_v3_qa1 import close, ev, world  # noqa: F401  (world = fixture module dùng chung)
from test_v3_qa2 import open_v3


def bottom(page):
    return ev(page, "return [...document.querySelectorAll('.actionbar__btn')].filter(vis).map(b => b.textContent.replace(/\\s+/g, ' ').trim());")


def press(page, text):
    btn = page.locator(".actionbar__btn:visible", has_text=text)
    if btn.count() != 1:
        pytest.fail("không có đúng một nút đáy '%s' (đang có: %s)" % (text, bottom(page)))
    btn.click()
    page.wait_for_timeout(500)


def writes(page, method, path):
    return [json.loads(p[2] or "null") for p in page._qa.posts if p[0] == method and p[1] == path]


def page_text(page):
    return ev(page, "return document.querySelector('.v3-page') ? document.querySelector('.v3-page').innerText : document.body.innerText;")


POST_SETTINGS = {"settings": {"location_level": "full", "show_deposit": True, "show_costs": True, "show_terms": True,
                              "show_phone": True, "default_lang": "vi", "signature": "", "hashtags": False}}
PREVIEW = {"listing": {"id": "L9", "title": "Studio Mỹ Khê"}, "lang": "vi",
           "text": "🏠 Studio Mỹ Khê\n💰 6tr/tháng\nKevin · 0901 234 567"}
PREVIEW_EMPTY = {"listing": None, "lang": "vi", "text": None}
PREVIEW_RE = r"/api/post/preview(\?|$)"


def post_page(world, put=(200, None), preview=(200, PREVIEW)):
    after = dict(POST_SETTINGS["settings"], default_lang="en", hashtags=True, signature="Kevin · 0901 234 567")
    ans = {"GET": (200, POST_SETTINGS), "PUT": (put[0], put[1] if put[1] is not None else {"settings": after})}
    return open_v3(world, "/settings/post", mocks=[(r"/api/post-settings(\?|$)", ans),
                                                   (PREVIEW_RE, {"GET": preview})],
                   wait=".v3-page", settle=800)


def preview_box(page):
    return ev(page, "return [...document.querySelectorAll('.v3-page [data-post-preview]')].filter(vis).map(b => b.innerText);")


def preview_calls(page):
    return [u for u in page._qa.urls if re.search(PREVIEW_RE, u.split("#")[0])]


# ---------------------------------------------------------------------------------------------------- Q9 (nguyên văn QA3)
def test_q9d_preview_read_only_route_once_then_again_after_save(world):
    page = post_page(world)
    try:
        box = preview_box(page)
        assert len(box) == 1, "một khung 'Xem thử bài đăng' [data-post-preview] (Khanh 23/11): %s" % box
        assert "Studio Mỹ Khê" in box[0] and "Kevin · 0901 234 567" in box[0], "khung hiện nguyên văn text + tên căn: %s" % box
        assert len(preview_calls(page)) == 1, "mở màn gọi GET /api/post/preview đúng một lần: %s" % page._qa.urls
        assert not [p for p in page._qa.posts if "/api/post/" in p[1]], \
            "không gọi generate hay lệnh ghi bài nào (route xem thử chỉ đọc): %s" % page._qa.posts
        assert not [u for u in page._qa.urls if "/api/listings" in u], "không cần GET /api/listings: máy chủ tự chọn căn mới nhất"
        assert not writes(page, "PUT", "/api/post-settings"), "mở màn không ghi cài đặt"
        assert bottom(page) == ["Lưu cài đặt"], bottom(page)
        if page.locator('.v3-page [role="switch"][data-post-key="hashtags"]').count() != 1:
            pytest.fail("chưa có công tắc hashtags")
        page.locator('.v3-page [role="switch"][data-post-key="hashtags"]').click()
        page.wait_for_timeout(300)
        assert len(preview_calls(page)) == 1, "đổi tại chỗ chưa lưu thì chưa dựng lại xem thử"
        press(page, "Lưu cài đặt")
        page.wait_for_timeout(500)
        calls = preview_calls(page)
        assert len(calls) == 2, "Lưu cài đặt thành công -> gọi lại GET /api/post/preview một lần: %s" % calls
        # Bản QA3 gốc kiểm "không có '?'"; nhưng ở chế độ demo của test, api2.js luôn gắn ?demo=1&broker_id=... vào MỌI URL,
        # nên ở đây chỉ bỏ hai tham số demo đó rồi kiểm không còn tham số nào (ý gốc: không đưa chữ ký/ghi đè lên URL).
        def extra_params(u):
            q = u.split("#")[0].partition("?")[2]
            return [kv for kv in q.split("&") if kv and kv.split("=")[0] not in ("demo", "broker_id")]
        assert all(not extra_params(u) for u in calls), "không gửi tham số (chữ ký có thể chứa SĐT, không đưa lên URL): %s" % calls
    finally:
        close(page)


@pytest.mark.parametrize("preview,want", [
    ((200, PREVIEW_EMPTY), "Chưa có căn nào để xem trước"),
    ((400, {"error": "fb_multilang", "error_vi": "Bài tiếng Hàn cần gói Pro."}), "Bài tiếng Hàn cần gói Pro."),
], ids=["no_listing", "preview_error"])
def test_q9e_preview_empty_or_error_does_not_block_settings(world, preview, want):
    page = post_page(world, preview=preview)
    try:
        box = preview_box(page)
        assert len(box) == 1 and want in box[0], "khung xem thử ghi trạng thái '%s': %s" % (want, box)
        assert not [p for p in page._qa.posts if "/api/post/" in p[1]], "không gọi generate: %s" % page._qa.posts
        assert bottom(page) == ["Lưu cài đặt"], "cài đặt vẫn lưu được: %s" % bottom(page)
    finally:
        close(page)


def test_q9a_post_settings_fields_like_mock_minus_watermark_and_template(world):
    page = post_page(world)
    try:
        res = ev(page, r"""
          const q = s => [...document.querySelectorAll('.v3-page ' + s)].filter(vis);
          return {langs: q('[data-post-key="default_lang"]').map(b => ({v: b.getAttribute('data-post-value'),
                    on: b.getAttribute('aria-pressed') === 'true' || b.getAttribute('aria-checked') === 'true'})),
                  sw: q('[role="switch"][data-post-key]').map(b => b.getAttribute('data-post-key')),
                  sig: q('textarea[name="signature"]').map(t => t.getAttribute('maxlength')),
                  text: document.querySelector('.v3-page').innerText};""")
        assert sorted(x["v"] for x in res["langs"]) == ["en", "ko", "ru", "vi", "zh"], "một hàng chọn 5 ngôn ngữ bài: %s" % res["langs"]
        assert [x["v"] for x in res["langs"] if x["on"]] == ["vi"], res["langs"]
        assert {"show_phone", "hashtags"} <= set(res["sw"]), "công tắc Thêm số điện thoại + Tự thêm hashtag: %s" % res["sw"]
        assert res["sig"] == ["200"], "ô chữ ký cuối bài (tối đa 200 ký tự): %s" % res["sig"]
        for bad in ("Cả hai", "Đóng dấu", "Mẫu mặc định"):
            assert bad not in res["text"], "Khanh bỏ '%s' (23/11)" % bad
        assert bottom(page) == ["Lưu cài đặt"], bottom(page)
    finally:
        close(page)


def test_q9b_changes_saved_once_with_only_changed_keys(world):
    page = post_page(world)
    try:
        if page.locator('.v3-page [data-post-key="default_lang"][data-post-value="en"]').count() != 1:
            pytest.fail("chưa có chip ngôn ngữ en")
        page.locator('.v3-page [data-post-key="default_lang"][data-post-value="en"]').click()
        page.locator('.v3-page [role="switch"][data-post-key="hashtags"]').click()
        page.locator('.v3-page textarea[name="signature"]').fill("Kevin · 0901 234 567")
        page.wait_for_timeout(300)
        assert not writes(page, "PUT", "/api/post-settings"), "chưa bấm Lưu thì chưa ghi"
        press(page, "Lưu cài đặt")
        got = writes(page, "PUT", "/api/post-settings")
        assert got == [{"default_lang": "en", "hashtags": True, "signature": "Kevin · 0901 234 567"}], got
    finally:
        close(page)


def test_q9c_save_error_shows_server_text(world):
    err = {"error": "invalid_post_settings", "error_vi": "Chữ ký tối đa 3 dòng."}
    page = post_page(world, put=(400, err))
    try:
        if page.locator('.v3-page textarea[name="signature"]').count() != 1:
            pytest.fail("chưa có ô chữ ký")
        page.locator('.v3-page textarea[name="signature"]').fill("a\nb\nc\nd")
        press(page, "Lưu cài đặt")
        assert "Chữ ký tối đa 3 dòng." in page_text(page) or "Chữ ký tối đa 3 dòng." in page.content(), "lỗi máy chủ hiện nguyên văn"
        assert page.evaluate("() => location.pathname").endswith("/settings/post")
    finally:
        close(page)


# ---------------------------------------------------------------------------------------------------- V3FIX: phản hồi đã lưu
def status_line(page):
    return ev(page, "const m = document.querySelector('.v3-page [data-post-msg]'); return m ? m.innerText.trim() : null;")


def test_v3fix_unsaved_then_saved_feedback_visible(world):
    """Trước đây chạm là PUT ngay, không câu báo: môi giới không biết đã lưu chưa. Nay có dòng trạng thái rõ ràng."""
    page = post_page(world)
    try:
        assert status_line(page) is not None, "có dòng trạng thái [data-post-msg] trong màn"
        page.locator('.v3-page [data-post-key="location_level"][data-post-value="district"]').click()
        page.wait_for_timeout(200)
        assert "Chưa lưu" in status_line(page), "đổi mà chưa lưu thì báo 'Chưa lưu': %s" % status_line(page)
        checked = ev(page, "return document.querySelector('.v3-page [data-post-key=\"location_level\"][data-post-value=\"district\"]').getAttribute('aria-checked');")
        assert checked == "true", "chạm đổi trạng thái tại chỗ"
        press(page, "Lưu cài đặt")
        assert writes(page, "PUT", "/api/post-settings") == [{"location_level": "district"}]
        assert "Đã lưu" in status_line(page), "lưu xong báo 'Đã lưu': %s" % status_line(page)
    finally:
        close(page)


def test_v3fix_save_without_change_does_not_write(world):
    page = post_page(world)
    try:
        press(page, "Lưu cài đặt")
        assert not writes(page, "PUT", "/api/post-settings"), "không đổi gì thì không ghi"
        assert "Chưa có thay đổi" in page.content(), "báo 'Chưa có thay đổi'"
    finally:
        close(page)


def test_v3fix_closing_confirmation_follows_unsaved_changes(world):
    page = post_page(world)
    try:
        page.evaluate("""() => { const t = window.Telegram.WebApp; window.__cc = [];
          t.enableClosingConfirmation = () => window.__cc.push('on'); t.disableClosingConfirmation = () => window.__cc.push('off'); }""")
        page.locator('.v3-page [role="switch"][data-post-key="show_costs"]').click()
        page.wait_for_timeout(200)
        assert page.evaluate("() => window.__cc.slice(-1)[0]") == "on", "có đổi chưa lưu -> bật xác nhận khi đóng app"
        press(page, "Lưu cài đặt")
        assert page.evaluate("() => window.__cc.slice(-1)[0]") == "off", "lưu xong -> tắt xác nhận"
    finally:
        close(page)

