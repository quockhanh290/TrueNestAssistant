"""SENDNOCLIENT 07/12: «Gửi không chọn khách» trên iPhone/Telegram bấm không thấy gì.
Nguyên nhân: openTelegramShare('', tin) -> t.me/share/url?url=%20 (url rỗng) nên Telegram iOS bỏ lệnh; không toast/rung báo lỗi.
Sửa: url = link trang, báo «Chọn cuộc trò chuyện để gửi»."""
import _layout  # noqa: F401
import json
from urllib.parse import urlparse, parse_qs

from test_copylink2_v3_0712 import world, _open, URL, MESSAGE, FAKE_TG, BROKER  # noqa: F401


def test_send_without_client_share_link_has_real_url_and_gives_feedback(world):
    ctx, page, errs = _open(world, "/send/clients?ids=L1,L2,L3", "webkit", tg=FAKE_TG)
    posts = []
    page.on("request", lambda r: posts.append(r.post_data_json) if r.method == "POST" and r.url.split("?")[0].endswith("/api/share") else None)
    try:
        page.wait_for_selector("[data-client-none]", timeout=8000)
        page.click("[data-client-none]")
        page.wait_for_timeout(900)
        links = page.evaluate("window.__tglinks")
        toasts = page.evaluate("window.__toasts")
        assert not errs, errs
        assert len(links) == 1, links
        q = parse_qs(urlparse(links[0]).query)
        assert q["url"][0].strip() == URL, links
        assert q["text"][0] == MESSAGE, links
        assert "Chọn cuộc trò chuyện để gửi" in toasts, toasts
        # bấm lần hai vẫn chạy (không kẹt nút bận)
        page.click("[data-client-none]")
        page.wait_for_timeout(900)
        assert len(page.evaluate("window.__tglinks")) == 2
        assert [p["listing_ids"] for p in posts] == [["L1", "L2", "L3"]] * 2, posts
    finally:
        ctx.close()
