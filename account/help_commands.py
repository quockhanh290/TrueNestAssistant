"""Every broker-bot command a broker can type, in one table (HELPPAGE, Khanh 28/11).

Two readers, one source (bot = mini app):
  - account.feat_menu.MENU_COMMANDS -> the Telegram command menu and the "Lệnh:" line of /help
    (the rows with a `menu` label, in `menu` rank order);
  - GET /api/help -> the mini app's Hướng dẫn page (/help), every group below.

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
        _cmd("/shares", "Xem 5 trang giới thiệu căn gần nhất đã gửi khách."),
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
        _cmd("/hotro", "Gửi câu hỏi, khiếu nại hoặc báo lỗi. TrueNest trả lời qua bot và trong mục Hỗ trợ của app.",
             menu=(10, "Hỏi hoặc báo lỗi cho TrueNest")),          # HOTRO L1/L2; /baoloi là tên khác, không trong menu
        _cmd("/baoloi", "Tên khác của /hotro."),
    ]),
]


# HELPMODES (Khanh duyet mau 29/11): trang Tro giup mo dau bang 4 danh muc; moi che do 3 buoc + 1 dong gioi han.
# Noi dung che do nam o day (cung nguon voi bang lenh) va ra mini app qua GET /api/help; trang khong ghi lai chu.
# Che do chua gop vao main mang nhan "Sap co": gop nhanh nao thi bo khoa cua che do do khoi SOON_MODES (hoac lam rong).
SOON_MODES = ("inline", "guest", "secretary")

# acc = mau nhan cua o so buoc (bo 6 mau nhan); icon = ten icon, lay ten dau tien trang co.
MODES = {
    "forward": {
        "icon": [
            "send"
        ],
        "title": "Thêm căn: chuyển tiếp hoặc dán tin",
        "acc": "blue",
        "steps": [
            "Chuyển tiếp hoặc dán bài vào chat bot",
            "Kiểm thẻ, bấm Đúng rồi, lưu tin",
            "Trả lời tối đa 2 câu hỏi phần thiếu"
        ],
        "limit": "Chưa bấm lưu thì căn chưa vào danh mục"
    },
    "group": {
        "icon": [
            "users"
        ],
        "title": "Thêm bot vào nhóm Telegram",
        "acc": "orange",
        "steps": [
            "Thêm bot vào nhóm (người thêm đã Start)",
            "Bot nhắn riêng một dòng xác nhận",
            "Ai đăng bài, thẻ về chat riêng người đó"
        ],
        "limit": "Bot im trong nhóm; chỉ nhập người đã Start"
    },
    "bridge": {
        "icon": [
            "link"
        ],
        "title": "Cầu Zalo và WhatsApp",
        "acc": "green",
        "steps": [
            "Gõ /linkzalo hoặc /linkwhatsapp",
            "Bấm Mở Zalo hoặc Mở WhatsApp, gửi mã",
            "Chuyển tiếp bài; LUU lưu ngay, BO bỏ"
        ],
        "limit": "Mã dùng một lần, hết hạn sau 15 phút"
    },
    "inline": {
        "icon": [
            "search"
        ],
        "title": "Gõ @bot trong mọi chat",
        "acc": "purple",
        "steps": [
            "Gõ @tênbot và từ khóa: 2pn sơn trà",
            "Chọn căn; đuôi en, ko, zh, ru đổi ngôn ngữ",
            "Thẻ có ảnh, tóm tắt, nút Xem căn"
        ],
        "limit": "Chỉ căn có giá và ảnh; cần bật /setinline"
    },
    "appsend": {
        "icon": [
            "send"
        ],
        "title": "Gửi cho khách bằng mini app",
        "acc": "blue",
        "steps": [
            "Quản lý căn, mở căn, bấm Gửi khách",
            "Hoặc mở khách, bấm Gửi căn",
            "Chọn căn rồi bấm Gửi N căn"
        ],
        "limit": "Bot và app không tự nhắn khách"
    },
    "guest": {
        "icon": [
            "messageCircle"
        ],
        "title": "Gọi @bot trả lời khách",
        "acc": "red",
        "steps": [
            "Trả lời tin khách bằng @bot trong chat",
            "Bot so nhu cầu với danh mục của môi giới",
            "Bot đăng câu trả lời, tối đa 3 căn"
        ],
        "limit": "Khách thấy câu trả lời; cần bật Guest Mode"
    },
    "secretary": {
        "icon": [
            "clock"
        ],
        "title": "Thư ký trong chat riêng",
        "acc": "teal",
        "steps": [
            "Cài đặt > Chat Automation, thêm bot, chọn chat",
            "Khách nhắn, im 60 giây thì có thẻ riêng",
            "Bấm Gửi câu hỏi, Gửi căn phù hợp hoặc Bỏ qua"
        ],
        "limit": "Chỉ trả lời trong 24 giờ sau tin cuối khách"
    },
    "viewing": {
        "icon": [
            "calendar"
        ],
        "title": "Đặt lịch xem",
        "acc": "purple",
        "steps": [
            "Mở căn, bấm Hẹn xem",
            "Chọn khách, ngày và giờ",
            "Lịch hôm nay hiện ở trang chính"
        ],
        "limit": "Lịch sắp tới xem bằng lệnh /viewings"
    },
    "fresh": {
        "icon": [
            "bell"
        ],
        "title": "Giữ tin mới",
        "acc": "green",
        "steps": [
            "Căn quá 7 ngày chưa xác nhận bị nhắc",
            "Nhắc hiện ở trang chính",
            "Xác nhận còn trống hoặc đã thuê"
        ],
        "limit": "Căn quá 60 ngày chưa xác nhận bị ẩn"
    },
    "appmanage": {
        "icon": [
            "home"
        ],
        "title": "Mini app: quản lý căn, khách, lịch",
        "acc": "blue",
        "steps": [
            "Nút Menu hoặc /menu mở trang chính",
            "Quản lý căn, Quản lý khách, Hồ sơ",
            "Cài đặt: bộ màu, kiểu danh sách, liên kết"
        ],
        "limit": "Mọi tin gửi khách do môi giới bấm gửi"
    }
}

# Moi muc cua danh muc la {"mode": khoa} hoac {"cmd": ten lenh}; lenh lay chu tu GROUPS (khoa trung /huy: dong Telegram).
CATEGORIES = [
    {
        "k": "dang",
        "icon": [
            "upload",
            "send"
        ],
        "title": "Đăng căn",
        "items": [
            {
                "mode": "forward"
            },
            {
                "mode": "group"
            },
            {
                "mode": "bridge"
            },
            {
                "cmd": "/macdinh"
            },
            {
                "cmd": "/edit"
            },
            {
                "cmd": "/huy"
            }
        ]
    },
    {
        "k": "gui",
        "icon": [
            "users"
        ],
        "title": "Gửi căn cho khách",
        "items": [
            {
                "mode": "appsend"
            },
            {
                "mode": "inline"
            },
            {
                "cmd": "/shares"
            },
            {
                "cmd": "/templates"
            }
        ]
    },
    {
        "k": "tra",
        "icon": [
            "messageCircle"
        ],
        "title": "Trả lời khách",
        "items": [
            {
                "mode": "guest"
            },
            {
                "mode": "secretary"
            }
        ]
    },
    {
        "k": "quan",
        "icon": [
            "building"
        ],
        "title": "Quản lý",
        "items": [
            {
                "mode": "viewing"
            },
            {
                "mode": "fresh"
            },
            {
                "mode": "appmanage"
            },
            {
                "cmd": "/menu"
            },
            {
                "cmd": "/clients"
            },
            {
                "cmd": "/viewings"
            },
            {
                "cmd": "/contacts"
            },
            {
                "cmd": "/thongbao"
            }
        ]
    }
]


def menu_commands():
    """[(command, label)] for Telegram set_my_commands, in the approved menu order."""
    rows = [c for _, items in GROUPS for c in items if c["menu"]]
    rows.sort(key=lambda c: c["menu"][0])
    return [(c["cmd"].lstrip("/"), c["menu"][1]) for c in rows]


def _item(c):
    return {
        "cmd": c["cmd"], "text": c["text"], "where": c["where"],
        "where_label": " \u00b7 ".join(WHERE_LABELS[w] for w in c["where"]),
        "copy": c["copy"], "in_menu": bool(c["menu"]),
    }


def _cmd_by_name():
    out = {}
    for _, items in GROUPS:
        for c in items:
            out.setdefault(c["cmd"], c)
    return out


def help_payload():
    """The Tr\u1ee3 gi\u00fap page body.

    groups: every command (the "T\u1ea5t c\u1ea3 l\u1ec7nh" sub-page), each {cmd, text, where, where_label, copy, in_menu}.
    categories + modes: the 4 opening categories (HELPMODES); a category item is {"mode": key} or {"cmd": item}.
    """
    by_name = _cmd_by_name()
    modes = {k: dict(m, soon=k in SOON_MODES) for k, m in MODES.items()}
    categories = [{
        "k": c["k"], "icon": c["icon"], "title": c["title"],
        "items": [{"mode": it["mode"]} if "mode" in it else {"cmd": _item(by_name[it["cmd"]])} for it in c["items"]],
    } for c in CATEGORIES]
    return {
        "groups": [{"title": title, "items": [_item(c) for c in items]} for title, items in GROUPS],
        "categories": categories, "modes": modes,
    }
