"""Dựng 2 màn minh hoạ «Daisy trong nhóm chat Telegram» (landing không có màn mẫu cho tính năng này) vào khung điện thoại của landing.
- grp-chat: môi giới đăng bài trong nhóm; Daisy là thành viên nhưng không nói gì trong nhóm (core/group_intake.py dòng 580).
- grp-dm: Daisy nhắn riêng thẻ tóm tắt; dòng đầu «Từ nhóm “…”» (core/group_intake.listing_origin_line, intake/feat_intake._confirm_summary).
  Thân thẻ lấy nguyên từ màn mẫu b1 của landing (js/home-3.js), bỏ dòng «chuyển tiếp», số điện thoại đổi sang số minh hoạ 0900000101.
Chạy: python capture_group.py <DIST>/index.html <THƯ_MỤC_RA>
"""
import sys
from playwright.sync_api import sync_playwright

page, out = sys.argv[1], sys.argv[2]
U = "calc(var(--u)*{})".format
GROUP = "Môi giới cho thuê Đà Nẵng"
POST = "Cho thuê căn hộ 2PN view biển Sơn Trà, 65m2, full nội thất. Giá 12tr/tháng. LH 0900000101"
CARD = ("Từ nhóm “" + GROUP + "”\nEm tóm tắt lại tin này nhé:\n\n🏠 Loại: Căn hộ 2PN\n📍 Địa chỉ: Sơn Trà\n💰 Giá: 12tr/tháng\n"
        "💵 Cọc: 1 tháng\n📆 Thuê tối thiểu: 6 tháng\n📐 Diện tích: 65m²\n🛏️ Phòng ngủ: 2 | 🛁 Phòng tắm: 2\n🛋️ Nội thất: Full\n"
        "🐾 Thú cưng: Cho phép\n📱 SĐT: 0900000101\n📅 Tình trạng: Còn trống\n📸 Ảnh: 1 ảnh\n✨ Điểm nổi bật:\n• View biển\n\n"
        "Đúng hết chưa anh? Chỗ nào chưa đúng anh gõ lại luôn (vd: 2PN, giá 13tr).")
BTN = [["✅ Đúng rồi, lưu tin"], ["✨ Thêm điểm nổi bật"], ["✏️ Sửa", "📱 Sửa trong app"]]


def hd(av, name, sub):
    return (f'<div class="inl-hd"><span class="inl-av">{av}</span><div><b>{name}</b>'
            f'<small style="display:block;color:var(--b-ink-3)">{sub}</small></div></div>')


def who(n):
    return f'<b style="display:block;color:var(--b-primary);font-size:{U(13)}">{n}</b>'


grp_chat = ('<div class="inl">' + hd("M", GROUP, "128 thành viên") +
            '<div class="inl-body">'
            f'<div class="inl-in">{who("Trần Minh Quân")}Bên mình còn 2 căn studio Hải Châu, anh chị nào có khách inbox nhé.</div>'
            f'<div class="inl-out" style="padding:{U(4)}"><img src="img/ec80dc21b5b9.webp" alt="" '
            f'style="display:block;width:100%;border-radius:{U(12)};height:{U(150)};object-fit:cover">'
            f'<div style="padding:{U(6)} {U(8)} {U(4)}">{POST}</div></div>'
            '</div><div class="inl-bar" style="color:var(--b-ink-3)">Tin nhắn</div></div>')

kb = "".join('<div style="display:flex;gap:' + U(5) + '">' + "".join(
    f'<span style="flex:1;text-align:center;background:var(--b-surface-2);border-radius:{U(9)};padding:{U(7)};'
    f'font-weight:500;font-size:{U(12.5)}">{b}</span>' for b in row) + '</div>' for row in BTN)
grp_dm = ('<div class="inl">' + hd('<i class="bot-i" aria-hidden="true"></i>', "Daisy", "bot") +
          '<div class="inl-body">'
          f'<div class="inl-in" style="max-width:92%;white-space:pre-wrap;font-size:{U(12.5)};line-height:{U(17)}">{CARD}</div>'
          f'<div style="display:flex;flex-direction:column;gap:{U(5)};width:92%">{kb}</div>'
          '</div><div class="inl-bar" style="color:var(--b-ink-3)">Tin nhắn</div></div>')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=3, reduced_motion="reduce")
    pg = ctx.new_page(); pg.goto("file:///" + page); pg.wait_for_timeout(1200)
    v = pg.query_selector_all(".vis")[0]; v.scroll_into_view_if_needed(); pg.wait_for_timeout(600)
    v.query_selector_all(".dm-bar button")[1].click(); pg.wait_for_timeout(1500)
    ph = [p for p in v.query_selector_all(".dm-phone") if p.is_visible()][0]
    for k, html in (("grp-chat", grp_chat), ("grp-dm", grp_dm)):
        pg.evaluate("([ph,h])=>{const s=ph.querySelector('.scr'); s.innerHTML=h;}", [ph, html])
        pg.wait_for_timeout(900)
        ph.screenshot(path=f"{out}/{k}.png", omit_background=True); print(k)
    b.close()
