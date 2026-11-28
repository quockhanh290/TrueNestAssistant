"""Every broker-bot command a broker can type, in one table (HELPPAGE, Khanh 28/11).

Two readers, one source (bot = mini app):
  - account.feat_menu.MENU_COMMANDS -> the Telegram command menu and the "Lệnh:" line of /help
    (the rows with a `menu` label, in `menu` rank order);
  - GET /api/help -> the mini app's Trợ giúp page (/help), every group below.

Admin and test commands (/approve /testtier /pilotmode /metrics /deallog /baocao) are left out on
purpose; /start still works but is not a command people look up.

`where` says where the command is typed: "tg" (Telegram, chat with the bot), "zalo", "wa".
`copy` is the exact text a tap copies; None when the row is a pattern (a code, a number).
"""

TG, ZALO, WA = "tg", "zalo", "wa"
WHERE_LABELS = {TG: "Telegram", ZALO: "Zalo", WA: "WhatsApp"}


def _cmd(name, text, where=(TG,), menu=None, copy=True):
    return {"cmd": name, "text": text, "where": list(where), "menu": menu,
            "copy": (name if copy is True else copy)}


# menu=(rank, label): rank orders the 9-command Telegram menu Khanh approved 27/11.
GROUPS = [
    ("Đăng căn", [
        _cmd("/edit", "Chọn một trong 5 căn mới nhất để sửa tin đã đăng."),
        _cmd("/macdinh", "Đặt sẵn cọc, thuê tối thiểu, thú cưng, ngày trống; bot tự điền khi tin thiếu.",
             menu=(6, "Giá trị mặc định khi đăng căn")),
        _cmd("/huy", "Hủy bước bot đang chờ trả lời, ví dụ đang thêm ảnh hay đang hỏi thông tin."),
        _cmd("/skip", "Giữ nguyên ảnh khi bot đang hỏi xóa ảnh."),
        _cmd("/shares", "Xem 5 trang chia sẻ căn gần nhất đã gửi khách."),
    ]),
    ("Khách và lịch xem", [
        _cmd("/clients", "Danh sách khách, nhu cầu và trạng thái từng khách.", menu=(2, "Khách của tôi")),
        _cmd("/viewings", "Lịch xem nhà sắp tới.", menu=(3, "Lịch xem nhà")),
        _cmd("/templates", "Mẫu tin nhắn gửi khách: chọn mẫu có sẵn hoặc thêm mẫu mới."),
        _cmd("/commission", "Hoa hồng các giao dịch đã chốt, xem theo tháng."),
        _cmd("/matchstats", "Thống kê ghép căn với nhu cầu khách."),
    ]),
    ("Liên kết Zalo / WhatsApp", [
        _cmd("/linkzalo", "Lấy mã liên kết Zalo: dùng một lần, hết hạn sau 15 phút.",
             menu=(4, "Liên kết Zalo")),
        _cmd("/linkwhatsapp", "Lấy mã liên kết WhatsApp: dùng một lần, hết hạn sau 15 phút.",
             menu=(5, "Liên kết WhatsApp")),
        _cmd("ZN-XXXXXX", "Gửi mã Zalo vừa lấy vào Zalo nhận tin của TrueNest để liên kết.",
             where=(ZALO,), copy=None),
        _cmd("WA-XXXXXX", "Gửi mã WhatsApp vừa lấy vào WhatsApp nhận tin của TrueNest để liên kết.",
             where=(WA,), copy=None),
        _cmd("/unlinkzalo", "Hủy liên kết Zalo; tin chuyển tiếp trên Zalo không về bot nữa."),
        _cmd("/unlinkwhatsapp", "Hủy liên kết WhatsApp; tin chuyển tiếp trên WhatsApp không về bot nữa."),
        _cmd("HUY LINK", "Gõ ngay trong Zalo hoặc WhatsApp để hủy liên kết từ phía đó.", where=(ZALO, WA)),
    ]),
    ("Gõ trong Zalo / WhatsApp", [
        _cmd("LUU", "Gom xong: lưu ngay các tin vừa chuyển tiếp thành một bài, không chờ thêm.",
             where=(ZALO, WA)),
        _cmd("BO", "Bỏ các tin đang gom, không gửi sang bot.", where=(ZALO, WA)),
        _cmd("/huy", "Hủy câu bot đang hỏi và bỏ các tin đang gom.", where=(ZALO, WA)),
        _cmd("1, 2, 3…", "Bot hỏi kèm lựa chọn đánh số: gõ số, hoặc trả lời trích đúng tin của bot.",
             where=(ZALO, WA), copy=None),
    ]),
    ("Tài khoản và khác", [
        _cmd("/menu", "Mở menu chính: Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt.",
             menu=(1, "Mở menu chính")),
        _cmd("/contacts", "Xem và sửa tên, số điện thoại, Zalo trong hồ sơ liên hệ."),
        _cmd("/phone", "Đổi nhanh số điện thoại liên hệ."),
        _cmd("/thongbao", "Bật tắt từng loại thông báo của bot.", menu=(7, "Cài đặt thông báo")),
        _cmd("/premium", "Xem gói đang dùng và nâng cấp.", menu=(8, "Gói và nâng cấp")),
        _cmd("/moi", "Lấy link mời môi giới khác và xem tiến độ mời."),
        _cmd("/help", "Hướng dẫn trong bot, kèm nút mở trang này.", menu=(9, "Hướng dẫn")),
    ]),
]


def menu_commands():
    """[(command, label)] for Telegram set_my_commands, in the approved menu order."""
    rows = [c for _, items in GROUPS for c in items if c["menu"]]
    rows.sort(key=lambda c: c["menu"][0])
    return [(c["cmd"].lstrip("/"), c["menu"][1]) for c in rows]


def help_payload():
    """The Trợ giúp page body: groups of {cmd, text, where, where_label, copy, in_menu}."""
    return {"groups": [
        {"title": title, "items": [{
            "cmd": c["cmd"], "text": c["text"], "where": c["where"],
            "where_label": " · ".join(WHERE_LABELS[w] for w in c["where"]),
            "copy": c["copy"], "in_menu": bool(c["menu"]),
        } for c in items]}
        for title, items in GROUPS
    ]}
