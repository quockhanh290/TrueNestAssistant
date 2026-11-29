# -*- coding: utf-8 -*-
"""OPSTHREAD mock: Telegram private chat with topics, drawn by hand (not a screenshot).
Palette = bo cl cua mini app (webapp/static/v3/tokens.css, sang). Chu Segoe UI thay Be Vietnam Pro (PIL khong doc woff2).
Chay: python make.py  -> 01..06 .png 390x844 canh file nay."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))
NOTE = "Ảnh mẫu tự dựng, không phải chụp Telegram · chữ lấy từ code · (mẫu) = số/tên giả"
W, H = 390, 844
S = 2  # supersample
BG = "#f5f4ee"; SURF = "#fbfaf6"; SURF2 = "#ece9de"; LINE = "#d9d5c7"
INK = "#141413"; INK2 = "#4a4943"; INK3 = "#5e5d59"; PRIM = "#b5502d"; LINK = "#a2431f"
ACC = {"blue": "#1a5db3", "orange": "#8f4200", "purple": "#6240b8", "red": "#ab2b26", "green": "#166a32", "teal": "#076862"}
FD = r"C:\Windows\Fonts"


def font(size, bold=False):
    return ImageFont.truetype(os.path.join(FD, "segoeuib.ttf" if bold else "segoeui.ttf"), int(size * S))


def efont(size):
    return ImageFont.truetype(os.path.join(FD, "seguiemj.ttf"), int(size * S))


def is_emoji(ch):
    o = ord(ch)
    return (o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF or 0x2300 <= o <= 0x23FF or o == 0x21A9)


class Canvas:
    def __init__(self):
        self.im = Image.new("RGB", (W * S, H * S), BG)
        self.d = ImageDraw.Draw(self.im)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, r=0, width=1):
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill, outline=outline, width=width * S)

    def cw(self, ch, size, bold):
        if ch == "\ufe0f":
            return 0
        f = efont(size) if is_emoji(ch) else font(size, bold)
        return f.getlength(ch) / S * (1.0 if not is_emoji(ch) else 1.0)

    def tw(self, text, size, bold=False):
        return sum(self.cw(c, size, bold) for c in text)

    def text(self, x, y, text, size=14, fill=INK, bold=False):
        cx = x
        for ch in text:
            if ch == "\ufe0f":
                continue
            if is_emoji(ch):
                f = efont(size)
                self.d.text((cx * S, (y - 1) * S), ch, font=f, embedded_color=True)
            else:
                self.d.text((cx * S, y * S), ch, font=font(size, bold), fill=fill)
            cx += self.cw(ch, size, bold)
        return cx

    def wrap(self, text, size, maxw, bold=False):
        lines = []
        for para in text.split("\n"):
            if para == "":
                lines.append("")
                continue
            cur = ""
            for word in para.split(" "):
                t = (cur + " " + word).strip()
                if self.tw(t, size, bold) <= maxw:
                    cur = t
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
        return lines

    def circle(self, cx, cy, r, fill):
        self.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=fill)

    def save(self, name):
        self.im.resize((W, H), Image.LANCZOS).save(os.path.join(OUT, name))


def chrome(c, title, subtitle, back=True, avatar="T"):
    c.text(20, 12, "9:41", 13, INK, True)
    c.text(330, 12, "5G \u25aa\u25aa\u25aa 87%", 11, INK2)
    c.rect(0, 40, W, 96, fill=BG)
    c.d.line([0, 96 * S, W * S, 96 * S], fill=LINE, width=S)
    if back:
        c.text(14, 52, "\u2039", 30, PRIM)
    c.circle(62, 68, 18, PRIM)
    c.text(55, 55, avatar, 18, "#ffffff", True)
    c.text(90, 53, title, 16, INK, True)
    c.text(90, 75, subtitle, 12, INK3)


def footer(c, note):
    c.rect(0, 770, W, H, fill=BG)
    c.d.line([0, 770 * S, W * S, 770 * S], fill=LINE, width=S)
    c.rect(14, 780, 376, 810, fill=SURF, outline=LINE, r=15)
    c.text(28, 785, "Tin nhắn", 14, INK3)
    c.text(14, 818, note, 9.5, INK3)


def bubble(c, y, text, buttons=(), tag=None, time="08:12", bold_first=False, width=330, label=None):
    """Draw bubble top at y; returns bottom y."""
    size = 13; lh = 17.5; pad = 9; maxw = width - 2 * pad
    lines = c.wrap(text, size, maxw)
    h = len(lines) * lh + 2 * pad + 14
    x0 = 14
    if label:
        c.text(x0 + 4, y, label, 10, PRIM, True)
        y += 14
    c.rect(x0, y, x0 + width, y + h, fill=SURF, outline=LINE, r=14)
    ty = y + pad
    for i, ln in enumerate(lines):
        c.text(x0 + pad, ty, ln, size, INK, bold_first and i == 0)
        ty += lh
    c.text(x0 + width - 38, y + h - 18, time, 10, INK3)
    y += h + 3
    for row in buttons:
        n = len(row); gap = 3; bw = (width - gap * (n - 1)) / n
        for i, b in enumerate(row):
            bx = x0 + i * (bw + gap)
            c.rect(bx, y, bx + bw, y + 30, fill=SURF2, r=9)
            tw = c.tw(b, 12.5, True)
            c.text(bx + (bw - tw) / 2, y + 6, b, 12.5, LINK, True)
        y += 33
    return y + 8


def topics_screen():
    c = Canvas()
    chrome(c, "TrueNest Ops", "bot · 6 chủ đề", back=False)
    rows = [
        ("\U0001F514", ACC["red"], "Cần xử lý", "\U0001F916 AI đã dùng 3.10/5.00 USD lúc 10:42.", "10:42", 3),
        ("\U0001F6E0", ACC["blue"], "Hệ thống", "✅ Ổ đĩa VPS đã về trong ngưỡng.", "04:17", 0),
        ("\U0001F4CB", ACC["purple"], "Báo cáo", "\U0001F4CB Báo cáo sáng 29/11/2026 — 24 giờ tới 08:00 giờ VN", "08:00", 1),
        ("\U0001F3E0", ACC["green"], "Cung", "Kho hôm qua: +42 căn mới (số mẫu)", "08:00", 0),
        ("\U0001F3AF", ACC["orange"], "Cầu", "Hôm qua: 18 yêu cầu khách mới (số mẫu)", "08:00", 0),
        ("\U0001F4E1", ACC["teal"], "Sweep", "#sweeptier15 ✅ 00:52 · 41/42 nhóm OK", "00:52", 0),
    ]
    y = 104
    for ico, col, name, prev, tm, unread in rows:
        c.circle(40, y + 32, 24, col)
        c.text(28, y + 17, ico, 22)
        c.text(76, y + 12, name, 16, INK, True)
        c.text(330, y + 14, tm, 11, INK3)
        pv = prev
        while c.tw(pv, 13) > 232 and len(pv) > 3:
            pv = pv[:-2]
        c.text(76, y + 38, pv + ("…" if pv != prev else ""), 13, INK2)
        if unread:
            c.circle(354, y + 44, 10, PRIM)
            c.text(350.5, y + 35, str(unread), 11, "#ffffff", True)
        c.d.line([76 * S, (y + 66) * S, W * S, (y + 66) * S], fill=LINE, width=S)
        y += 67
    c.text(20, y + 14, "Tin gửi vào chủ đề theo loại. Lệnh gõ ở chủ đề nào thì trả lời ở chủ đề đó.", 11, INK3)
    footer(c, NOTE)
    c.save("01-danh-sach-chu-de.png")


topics_screen()


def render(fn, name, ico, sub, msgs, note):
    c = Canvas()
    chrome(c, f"{ico} {name}", sub)
    y = 106
    for m in msgs:
        y = bubble(c, y, **m)
    footer(c, note)
    if y > 770:
        print("WARN overflow", fn, y)
    c.save(fn)


NOTE = "Ảnh mẫu tự dựng, không phải chụp Telegram · chữ lấy từ code · (mẫu) = số/tên giả"

render("02-chu-de-can-xu-ly.png", "Cần xử lý", "\U0001F514", "TrueNest Ops · việc có nút", [
    dict(text="\U0001F9FE Bill của Lan (mẫu) đã chờ 26 giờ, số phí 1.250.000 ₫.\n\nNếu bỏ mặc: môi giới đã chuyển tiền nhưng vẫn bị tính còn nợ.\n\nNên làm: đối chiếu tài khoản rồi xác nhận hoặc từ chối bill.",
         buttons=[["Đã nhận tiền", "Chưa thấy tiền", "Bỏ qua"]], time="08:12"),
    dict(text="\U0001F9E9 Kho có 7 cặp tin chờ chấm quá 3 ngày, cũ nhất từ 24/11.\n\nNếu bỏ mặc: tin trùng giữa các môi giới vẫn hiện thành nhiều thẻ trên /kho.\n\nNên làm: mở Quản trị chấm cùng căn hay khác căn.",
         buttons=[["Chấm ngay", "Bỏ qua"]], time="09:30"),
    dict(text="\U0001F916 AI đã dùng 3.10/5.00 USD lúc 10:42.\n\nNếu bỏ mặc: có thể chạm trần trong ngày, bot lùi về bộ đọc luật.\n\nNên làm: xem ai dùng nhiều nhất (Minh (mẫu): 212 lượt).",
         buttons=[["Khoá AI Minh tới 0:00"], ["Nâng trần hôm nay", "Bỏ qua"]], time="10:42"),
], NOTE)

render("03-chu-de-he-thong.png", "Hệ thống", "\U0001F6E0", "TrueNest Ops · sự cố và phục hồi", [
    dict(text="⚠️ Ổ đĩa VPS vượt ngưỡng: còn 12 GB (mẫu số). Dọn: sudo /usr/local/sbin/truenest-disk-guard clean", time="03:55"),
    dict(text="✅ Ổ đĩa VPS đã về trong ngưỡng.", time="04:17"),
    dict(text="⚠️ Dịch vụ truenest-backup.service chạy lỗi. Xem /logs trong bot ops.", time="03:02"),
    dict(text="✅ Dịch vụ truenest-backup.service đã chạy lại được.", time="03:40"),
    dict(text="\U0001F4EE 3 tin kẹt, cũ nhất 14 phút (bot môi giới (mẫu)).\n\nNếu bỏ mặc: môi giới hoặc khách không nhận tin.\n\nNên làm: khởi động lại bot rồi xem log.",
         buttons=[["Khởi động lại bot", "Xem log"]], time="11:20"),
    dict(text="\U0001F6A8 [Radar] Lần quét trễ hơn 2 lần liên tiếp (câu chữ MẪU: Radar viết, đang gửi qua bot leads, chờ phiên Radar).",
         label="Từ Radar watchdog", time="14:57"),
], NOTE)

render("04-chu-de-bao-cao.png", "Báo cáo", "\U0001F4CB", "TrueNest Ops · 08:00 mỗi sáng, thứ Hai thêm tuần", [
    dict(text="\U0001F4CB Báo cáo sáng 29/11/2026 — 24 giờ tới 08:00 giờ VN\n\n⚙️ Vận hành\n• Sự cố đang mở: không có\n• Thử khôi phục: chưa chạy\n\n\U0001F4B8 Chi phí AI hôm qua (28/11)\n• 192 lượt gọi, 0 lỗi, 0.08 USD / trần 5.00 USD (số mẫu)\n\n\U0001F4BC Kinh doanh 24 giờ\n• Môi giới hoạt động: 6 · mới: 1 (mẫu)\n• Ghép khách: 4 yêu cầu MG · 18 yêu cầu khách (mẫu)",
         buttons=[["Việc hôm nay", "Báo cáo tuần"]], time="08:00", label="Có sẵn, đổi chỗ gửi"),
    dict(text="\U0001F3E0 Cung (MỚI, số mẫu)\n• Căn mới 24 giờ: 42 · Hải Châu 15 · Sơn Trà 11 · Ngũ Hành Sơn 9 · khác 7\n• Top môi giới: A 12 · B 9 · C 7\n\n\U0001F3AF Cầu (MỚI, số mẫu)\n• Yêu cầu khách mới: 18 · khớp ≥1 căn: 13 · không khớp: 5\n• Không khớp nhiều nhất: dưới 6 triệu ở Sơn Trà (3)",
         time="08:00", label="Đề xuất thêm vào báo cáo sáng"),
], NOTE)

render("05-chu-de-sweep.png", "Sweep", "\U0001F4E1", "TrueNest Ops · kết quả quét Radar (chờ phiên Radar)", [
    dict(text="#sweeptier15 ✅ 00:52 · 41/42 nhóm OK · ⚠️ 1 nhóm lỗi lẻ\n\U0001F441 Xem: 1.204\n\U0001F195 Mới: 37\n♻️ Trùng: 880\n\U0001F3AF Nhu cầu mới: 6\n\U0001F4E4 Đã đẩy: 6 nhu cầu\n\U0001F4E6 Kho: 9.812 bài · 2.978 nhu cầu\n⏱ Thời lượng: 3 phút 20 (số mẫu)",
         time="00:52", label="Từ Radar: hiện ~105 tin/ngày, nên gom 1 tin/giờ"),
    dict(text="Tổng kết 24 giờ tới 07:00 30/11: 134 nhu cầu mới · 410 bài mới · 38/42 nhóm ALIVE. (số mẫu)\n- Nhóm A: 22\n- Nhóm B: 17",
         time="07:00", label="Tổng kết sáng của Radar (có sẵn)"),
], NOTE)

render("06-chu-de-cung.png", "Cung", "\U0001F3E0", "TrueNest Ops · căn mới vào kho (MỚI)", [
    dict(text="\U0001F3E0 Kho 29/11 (số mẫu)\n• Căn mới: 42 (tăng 5 so với hôm trước)\n• Theo khu: Hải Châu 15 · Sơn Trà 11 · Ngũ Hành Sơn 9 · Thanh Khê 4 · khác 3\n• Theo môi giới: A 12 · B 9 · C 7 · 5 người còn lại 14\n• Tin cũ hơn 30 ngày: 120",
         buttons=[["Mở kho", "Xem theo khu"]], time="08:00", label="Chưa có: cần thêm câu hỏi đếm theo khu và môi giới"),
    dict(text="\U0001F3E0 Môi giới mới nhất chưa đăng căn nào sau 3 ngày: Hoa (mẫu).\n\nNên làm: nhắn hỏi xem có vướng bước nào.",
         buttons=[["Nhắn hỏi", "Bỏ qua"]], time="09:10", label="Ví dụ tin cần xử lý nối từ chủ đề này"),
], NOTE)
print("done")
