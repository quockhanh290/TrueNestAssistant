"""V3FIX 27/11 - Đặt lịch xem /v3/viewings/new, phương án A (Khanh chọn qua popup 27/11: "Giữ bộ chọn 23/11").

Giữ bộ chọn ngày/giờ tự vẽ 23/11 (ô .v3-dtp mở bảng chọn; KHÔNG dải 7 ngày, KHÔNG lưới giờ). Chỉ sửa:
  A1. Ô Ngày và ô Giờ chung một hàng (khung 390x844), tiêu đề nhóm Ghi chú lọt vào khung đầu phía trên nút đáy.
  A2. Dòng "Đã hẹn ngày này: 09:00 · 14:30" đọc từ API.viewings() có sẵn (GET /api/viewings): chỉ buổi
      scheduled/pending cùng ngày VN, cập nhật khi đổi ngày, ẩn khi ngày đó chưa có hẹn hoặc chưa chọn ngày.
  A3. GET /api/viewings lỗi (403 gói Free): không có dòng, không có thông báo lỗi trong form.
  A4. Thân POST giữ y cũ {date, time, client_name|client_id}.
Khuôn: tests/test_v3_qa2.py (server.py thật, Chromium, page.route).
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json

import pytest

from test_v3_qa1 import ev, world  # noqa: F401  (world = fixture module dùng chung)
from test_v3_qa2 import FORM_WAIT, open_v3, vn_day, vn_ts

LINE = '[data-vw-busy]'


def vmock(items, status=200):
    body = {"viewings": items, "awaiting_feedback": []} if status == 200 else {
        "error": "feature_locked", "error_vi": "Cần gói Pro", "feature": "viewings", "required_tier": "pro"}
    return (r"/api/viewings(\?|$)", {"GET": (status, body), "POST": (200, {"id": "v9"})})


def V(i, day, hhmm, status="scheduled"):
    return {"id": "v%d" % i, "client_name": "Khách %d" % i, "scheduled_at": vn_ts(day, hhmm), "status": status, "listing_ids": []}


def set_field(page, name, value):
    page.evaluate("""([n, v]) => { const i = document.querySelector('.v3-form input[name="' + n + '"]');
      i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); }""",
                  [name, value])
    page.wait_for_timeout(150)


def busy_line(page):
    return ev(page, "const e = document.querySelector('" + LINE + "'); return e && vis(e) ? e.textContent.replace(/\\s+/g, ' ').trim() : null;")


def close_page(page):
    page._qa.ctx.close()


def test_a1_date_time_one_row_and_notes_in_first_frame(world):
    page = open_v3(world, "/viewings/new", mocks=[vmock([])], wait=FORM_WAIT, settle=900)
    try:
        r = ev(page, r"""
          const box = s => { const e = document.querySelector(s); if (!e || !vis(e)) return null; const b = e.getBoundingClientRect();
            return {top: b.top, bottom: b.bottom, left: b.left, right: b.right, w: b.width}; };
          const d = box('[data-row="date"] .v3-dtp'), t = box('[data-row="time"] .v3-dtp');
          const btns = [...document.querySelectorAll('button')].filter(b => vis(b) && b.textContent.trim() === 'Đặt lịch xem');
          const bar = btns.length ? Math.min(...btns.map(b => b.getBoundingClientRect().top)) : 844;
          const secs = [...document.querySelectorAll('.v3-form .v3-fg__t, .v3-form .tn-sec')].filter(vis);
          const note = secs.find(s => s.textContent.trim() === 'Ghi chú');
          return {d, t, bar, note: note ? note.getBoundingClientRect().bottom : null,
                  overflow: document.documentElement.scrollWidth, hints: [...document.querySelectorAll(
                  '[data-row="date"] [data-hint], [data-row="time"] [data-hint]')].filter(vis).length};""")
        assert r["d"] and r["t"], ("thiếu ô ngày/giờ .v3-dtp (bộ chọn 23/11 phải giữ)", r)
        assert abs(r["d"]["top"] - r["t"]["top"]) < 2, ("Ngày và Giờ phải chung một hàng", r)
        assert r["d"]["right"] <= r["t"]["left"] and r["d"]["w"] >= 140 and r["t"]["w"] >= 110, r
        assert r["overflow"] <= 390, r
        assert r["hints"] == 0, ("bỏ dòng hướng dẫn 'Bấm vào ô...' dưới ô ngày/giờ cho gọn", r)
        assert r["note"] is not None and r["note"] <= r["bar"], ("tiêu đề Ghi chú phải lọt khung đầu, trên nút đáy", r)
    finally:
        close_page(page)


def test_a2_busy_line_follows_chosen_day(world):
    d1, d2, d3 = vn_day(1), vn_day(2), vn_day(3)
    items = [V(1, d1, "14:30", "pending"), V(2, d1, "09:00"), V(3, d1, "11:00", "cancelled"), V(4, d1, "16:00", "done"),
             V(5, d2, "10:00")]
    page = open_v3(world, "/viewings/new", mocks=[vmock(items)], wait=FORM_WAIT, settle=900)
    try:
        assert busy_line(page) is None, "chưa chọn ngày: chưa hiện dòng"
        set_field(page, "date", d1)
        assert busy_line(page) == "Đã hẹn ngày này: 09:00 · 14:30"
        set_field(page, "date", d3)
        assert busy_line(page) is None, "ngày chưa có hẹn: ẩn dòng"
        set_field(page, "date", d2)
        assert busy_line(page) == "Đã hẹn ngày này: 10:00"
        assert not page._qa.errs, page._qa.errs
    finally:
        close_page(page)


def test_a3_viewings_403_no_line_no_alert(world):
    page = open_v3(world, "/viewings/new", mocks=[vmock([], status=403)], wait=FORM_WAIT, settle=900)
    try:
        set_field(page, "date", vn_day(1))
        assert busy_line(page) is None
        alerts = ev(page, "return [...document.querySelectorAll('.v3-form [role=\"alert\"], .v3-form .tn-banner')]"
                          ".filter(vis).map(a => a.textContent.trim()).filter(Boolean);")
        assert alerts == [], alerts
        assert not page._qa.errs, page._qa.errs
    finally:
        close_page(page)


def test_a4_post_body_unchanged(world):
    d1 = vn_day(1)
    page = open_v3(world, "/viewings/new", mocks=[vmock([V(1, d1, "09:00")])], wait=FORM_WAIT, settle=900)
    try:
        page.fill('.v3-form input[name="client_name"]', "Lan")
        set_field(page, "date", d1)
        set_field(page, "time", "15:30")
        page.evaluate("""() => { const bs = [...document.querySelectorAll('button')].filter(b => b.offsetParent !== null
          && b.textContent.trim() === 'Đặt lịch xem'); bs[bs.length - 1].click(); }""")
        page.wait_for_timeout(800)
        posts = [json.loads(p[2]) for p in page._qa.posts if p[0] == "POST" and p[1].endswith("/api/viewings")]
        assert posts == [{"date": d1, "time": "15:30", "client_name": "Lan"}], posts
    finally:
        close_page(page)
