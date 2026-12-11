"""BROKER-KHO (03/12/2026): ONE table of every sentence of the /m/<name> page and the /settings/kho screen.

C/K/M/O/N codes = approved text, ui/mock-broker-kho-2026-12-03/COPY.md, VERBATIM. Codes in DRAFT are the six groups Khanh
approved verbatim 03/12/2026 (COPY-DRAFT-2.md). Edit sentences ONLY in this file.
"""
from __future__ import annotations

TABLE = {
    # A. page (guest)
    "K1": ("VI", "EN"), "K1a": ("Ngôn ngữ", "Language"),
    "K2": ("Môi giới · {city} · {n} căn", "Agent · {city} · {n} homes"),
    "K3": ("Đã xác minh", "Verified"),
    "K4": ("{n} căn đã cho thuê", "{n} homes rented"),
    "K5": ("Gọi", "Call"),
    "K6": ("Danh sách", "List"),
    "K7": ("Bản đồ", "Map"),
    "K8": ("Tìm theo tên, khu vực…", "Search by name or area…"),
    "K9": ("Lọc", "Filter"),
    "K10": ("Tất cả", "All"),
    "K11": ("Căn nổi bật", "Featured"),
    "K12": ("Còn trống", "Available"),
    "K13": ("Sắp trống", "Available soon"),
    "K14br": ("{n}PN", "{n}BR"), "K14studio": ("Studio", "Studio"),
    "K14bath": ("{n}WC", "{n} bath"), "K14m2": ("{n} m²", "{n} m²"),
    "K15": ("Chưa ưng căn nào?", "Nothing fits?"),   # Khanh 11/12: chu ben trai
    # Khanh 11/12: o kieu luoi nhan xac nhan bo chu «còn trống» (vi nguyen van Khanh; en cho duyet)
    "K52t": ("Xác nhận hôm nay", "Confirmed today"),
    "K52y": ("Xác nhận hôm qua", "Confirmed yesterday"),
    "K52n": ("Xác nhận {n} ngày trước", "Confirmed {n} days ago"),
    "K51": ("Nhắn Ember", "Message Ember"),   # Khanh 11/12: nut ben phai, icon bot truoc chu Ember
    "K50": ("Powered by", "Powered by"),   # Khanh 11/12: chân trang «Powered by (logo) TrueNest» -> landing
    "K16": ("Xem thêm {n} căn", "Show {n} more"),
    "K17": ("{broker} chưa có căn nào đang cho thuê. Nhắn môi giới để hỏi thêm.",
            "{broker} has no homes for rent right now. Message the agent to ask."),
    "K18": ("Không có căn hợp. Thử bỏ bớt bộ lọc.", "No homes match. Try removing a filter."),
    "K19": ("Chưa tải được trang. Kiểm tra mạng rồi thử lại.", "Couldn't load the page. Check your connection and try again."),
    "K20": ("Thử lại", "Try again"),
    # Filter sheet of /m/ (BROKERKHO-DETAIL 04/12): the button K9 did nothing. Sentences reused VERBATIM from the approved
    # public stock /kho (webapp/static/kho/kho-i18n.js: filters, price, beds, price.*, clear, apply); no new copy.
    "K30": ("Bộ lọc", "Filters"),
    "K31": ("Giá", "Price"),
    "K32": ("Phòng ngủ", "Bedrooms"),
    "K33any": ("Mọi mức giá", "Any price"),
    "K33a": ("Dưới 8 triệu", "Under 8M"),
    "K33b": ("8 - 15 triệu", "8 - 15M"),
    "K33c": ("15 - 25 triệu", "15 - 25M"),
    "K33d": ("Trên 25 triệu", "Over 25M"),
    "K34": ("Xóa", "Clear"),
    "K35": ("Xem kết quả", "Show results"),
    # Compare on /m/ (BROKERKHO-COMPARE): Khanh approved this line verbatim 04/12 (popup). The bottom button reuses the /s/
    # line share_text "compare_n" ("So sánh {n} căn" / "Compare {n} homes"), no new copy.
    "K36": ("Chọn để so sánh", "Select to compare"),
    # BROKERKHO-SHORTLIST (04/12, phương án khuyến nghị của phiên; Khanh duyệt trước mọi câu chờ tới 05/12)
    # M-MAUD 11/12: nút «Lưu căn» và bảng «Căn đã lưu» đã bỏ -> K37/K38/K39/K40/K42 không còn hiện; K41 vẫn dùng ở màn gửi xong.
    "K37": ("Lưu căn", "Save home"),
    "K38": ("Đã lưu", "Saved"),
    "K39": ("Căn đã lưu ({n})", "Saved homes ({n})"),
    "K40": ("Danh sách chỉ lưu trên máy này.", "This list is saved on this device only."),
    "K41": ("Mở trong Telegram", "Open in Telegram"),
    "K42": ("Căn đã lưu", "Saved homes"),
    # MPROFILE (Khanh duyệt nguyên văn 10/12/2026, mẫu ui/mpage-fb-2026-12-10/): dòng số liệu của đầu trang kiểu profile,
    # dòng nghề nghiệp, nhãn nút xem dạng lưới. Số ít tiếng Anh: K2n1/K2k1.
    "K2n": ("{n} căn", "{n} homes"), "K2n1": ("1 căn", "1 home"),
    "K2k": ("{k} khu vực", "{k} areas"), "K2k1": ("1 khu vực", "1 area"),
    "K2c": ("Môi giới · {city}", "Agent · {city}"),
    "K43": ("Xem dạng lưới", "Grid view"),
    # Nút nổi liên hệ + tiêu đề bảng chọn kênh: dùng lại NGUYÊN VĂN câu đã có renter_text «schedule_contact»
    # (vi «Liên hệ», en «Contact»), không câu mới. Tên kênh: «Gọi» = K5, Telegram/Zalo/WhatsApp là tên riêng.
    "K44": ("Liên hệ", "Contact"),
    # PUBRATE 11/12/2026: public aggregate approved verbatim in ui/mock-ratings-2026-12-11/cau-chu.md.
    "PUBRATE_R1": ("{avg} · {n} đánh giá", "{avg} · {n} reviews"),
    "PUBRATE_R2": ("Đánh giá của khách đã thuê", "Reviews from renters who rented through TrueNest platform"),
    "PUBRATE_R3": ("{n} đánh giá", "{n} reviews"),
    "PUBRATE_R4": ("Tốt", "Good"),
    "PUBRATE_R5": ("Cần cải thiện", "Needs improvement"),
    # B. map
    "M1": ("{n} căn ở {k} khu", "{n} homes in {k} areas"),
    # M2 Khanh duyet nguyen van 11/12/2026.
    "M2": ("Vị trí gần đúng, dựa trên thông tin tin đăng.", "Approximate location, based on the listing details."),
    "M2s": ("Mỗi số là một căn, ghim ở giữa khu vực của căn, không phải vị trí chính xác. Chạm số để xem căn.",
            "Each number is one home, pinned to the middle of its area, not its exact location. Tap a number to see the home."),
    "M6": ("Đang tải bản đồ…", "Loading the map…"),
    "M8": ("Chưa có căn nào đủ thông tin khu vực để ghim lên bản đồ.", "No home has enough area information to pin on the map."),
    "M10": ("Đóng", "Close"),
    "M3": ("Vị trí theo khu, không ghi số nhà", "Area only, no street number"),
    "M4": ("{n} căn", "{n} homes"),
    "M5": ("Chưa tải được bản đồ. Xem danh sách khu bên dưới.", "The map didn't load. See the list of areas below."),
    # C. link card
    "O1": ("{broker} · {n} căn cho thuê ở {city}", "{broker} · {n} homes for rent in {city}"),
    "O2": ("{type} ở {area} từ {price}/tháng. Xem ảnh, giá và đặt lịch xem.",
           "{type} in {area} from {price}/month. See photos, prices and book a viewing."),
    "O3": ("TrueNest", "TrueNest"),
    # OGAUDIT 11/12: the drawn card of /m/<name> (draft, Khanh approves: docs/design/og-cau-nhap-2026-12-11.md)
    "O4": ("căn cho thuê ở {city}", "homes for rent in {city}"),
    "O5": ("từ {price} / tháng", "from {price} / month"),
    # D. shared 404
    "N1": ("Trang này không còn", "This page is no longer available"),
    "N2": ("Link có thể đã đổi hoặc trang đang tạm ẩn. Hỏi lại môi giới đã gửi link cho bạn.",
           "The link may have changed or the page is hidden. Ask the agent who sent it to you."),
    "N3": ("Tìm căn qua TrueNest", "Find a home with TrueNest"),
    # F. settings
    "C1": ("Trang Môi giới cá nhân của tôi", "My personal agent page"),
    "C2": ("Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.", "Changes save right away. Clients see them when they reopen the page."),
    "C3": ("{n} căn đang hiện · {k} căn ẩn", "{n} shown · {k} hidden"),
    "C4": ("Xem như khách", "View as client"),
    "C5": ("Chia sẻ link", "Share link"),
    "C6": ("Hồ sơ", "Profile"),
    "C7": ("Ảnh đại diện", "Profile photo"),
    "C8": ("Ảnh người hoặc chữ cái đầu", "Your photo or your initial"),
    "C9": ("Chữ {x}", "Initial {x}"),
    "C10": ("Ảnh bìa", "Cover photo"),
    "C11": ("Bỏ trống thì không có ảnh bìa", "Leave empty for no cover"),
    "C12": ("Chưa có", "None"),
    "C13": ("Giới thiệu", "About"),
    "C14": ("Tên trang", "Page name"),
    # C15/C16 rút gọn để vừa 1 dòng nhãn + 1 dòng phụ ở 390px: ĐÃ DUYỆT 04/12 (Khanh chọn phương án A, cả vi và en).
    "C15": ("Xác minh số", "Verify number"),
    "C16": ("Qua nút chia sẻ của Telegram", "With Telegram's share button"),
    # C17/C18 ĐÃ DUYỆT 04/12 (Khanh chọn A qua popup): ngắn để cột phải vừa 1 dòng ở 360px (≤ 59px)
    "C17": ("Xong", "Verified"),
    "C18": ("Chưa", "Not yet"),
    "C19": ("Hiển thị", "Display"),
    "C20": ("Bộ màu", "Color theme"),
    "C21": ("Kiểu danh sách căn", "Listing layout"),
    "C22a": ("Dòng", "Rows"), "C22b": ("Dày", "Compact"), "C22c": ("Lưới", "Grid"), "C22d": ("Ảnh lớn", "Large photos"),
    "C23": ("Nhóm căn", "Groups"),
    "C23v": ("{n} mục", "{n} groups"),
    "C24": ("Căn ẩn khỏi trang", "Hidden homes"),
    "C24v": ("{n} căn", "{n} homes"),
    "C25": ("Cho Google tìm thấy trang", "Show in Google search"),
    "C26": ("Tắt thì chỉ người có link mới mở được", "When off, only people with the link can open it"),
    "C27": ("Khi dán link lên Zalo, Facebook", "When the link is shared on Zalo, Facebook"),
    "C28": ("Ảnh xem trước", "Preview image"),
    "C28v": ("Ảnh căn nổi bật", "Featured home photo"),
    "C29": ("Dòng mô tả", "Description"),
    "C30": ("Dòng «Đã xác minh · N căn đã cho thuê» do TrueNest tính, không sửa tay. Chỉ đếm căn chốt qua TrueNest; chưa có căn nào thì ẩn số.",
            "The \"Verified · N homes rented\" line is set by TrueNest and can't be edited. Only homes closed through TrueNest count; with none, the number is hidden."),
    "C31": ("Đã chép link trang Môi giới cá nhân.", "Page link copied."),
    "C32": ("Chưa lưu được. Kiểm tra mạng rồi thử lại.", "Couldn't save. Check your connection and try again."),
    "C33": ("Tên này đã có người dùng. Thử {suggest}.", "This name is taken. Try {suggest}."),
    "C34": ("Tên chỉ gồm chữ thường không dấu, số và dấu gạch ngang, dài 3–30 ký tự.", "Use 3–30 lowercase letters, numbers or hyphens."),
    "C35": ("{you} đổi tên được lần nữa sau {date}.", "You can change the name again after {date}."),
    "C36": ("Số Telegram khác số trong hồ sơ. Sửa số trong Hồ sơ rồi xác minh lại.", "Your Telegram number differs from your profile. Update it in Profile, then verify again."),
    "C37": ("Trang Môi giới cá nhân có ở gói Premium. Khách xem được mọi căn của {you} qua một link.", "Your personal agent page comes with Premium. Clients see all your homes from one link."),
    "C38": ("Xem gói Premium", "See Premium"),
    "C39": ("Trang Môi giới cá nhân đang ẩn vì gói Premium đã hết. Tên {slug} vẫn giữ cho {you}.", "Your page is hidden because Premium ended. The name {slug} is still yours."),
    # BROKERKHO-SETTINGS: tên trang = username Telegram. C40, C41 ĐÃ DUYỆT 04/12 cả vi và en (Khanh, nguyên văn).
    "C40": ("Theo username Telegram của {you}", "Your Telegram username"),
    "C41": ("{You} chưa có username Telegram nên link dùng tên tạm. Đặt username trong Telegram (Cài đặt › Tên người dùng)"
            " rồi mở lại màn này, link sẽ đổi theo.",
            "You have no Telegram username, so the link uses a temporary name. Set one in Telegram (Settings › Username),"
            " then open this screen again and the link will follow it."),
}

# ---- APPROVED_2 (Khanh duyet nguyen van 18 cau, 03/12/2026; ui/mock-broker-kho-2026-12-03/COPY-DRAFT-2.md). Sua cau chi o day.
APPROVED_2 = {
    # 1. invite to share the phone number + its button (sent by the bot to the broker)
    "P1": ("Để xác minh số, {you} bấm nút bên dưới. Telegram chỉ gửi số của chính {you}.",
           "To verify your number, tap the button below. Telegram only sends your own number."),
    "P2": ("Chia sẻ số của tôi", "Share my number"),
    "P4": ("Đã gửi tin vào bot. Bấm nút chia sẻ số ở đó.", "Sent to the bot. Tap the share-number button there."),
    # 2. verified success
    "P3": ("Đã xác minh số. Trang Môi giới cá nhân của {you} hiện dấu «Đã xác minh».", "Number verified. Your page now shows the \"Verified\" mark."),
    # 3. title of the remaining-listings section
    "R1": ("Các căn còn lại", "More homes"),
    # 4. package name (FEATURE_NAME_VI["s_stock"])
    "PKG": ("Trang Môi giới cá nhân", "Personal agent page"),
    # 5. Groups / Hidden-homes sub-screens
    "G1": ("Thêm nhóm", "Add group"),
    "G2": ("Tên nhóm", "Group name"),
    "G3": ("Đổi tên nhóm", "Rename group"),
    "G4": ("Xóa nhóm", "Delete group"),
    "G5": ("Xóa nhóm «{title}»? Các căn vẫn ở trang, chỉ bỏ khỏi nhóm.", "Delete the group \"{title}\"? The homes stay on the page, only the group goes."),
    "G6": ("Chưa có nhóm nào. Thêm nhóm để xếp căn theo ý {you}.", "No groups yet. Add a group to arrange your homes."),
    "G7": ("Tên nhóm tối đa 40 ký tự.", "Group names are up to 40 characters."),
    "H1": ("Chưa có căn nào bị ẩn.", "No hidden homes."),
    "H2": ("Hiện lại", "Show again"),
    "H3": ("Căn ẩn không hiện trên trang Môi giới cá nhân. Vẫn thấy trong Quản lý căn.", "Hidden homes don't show on the page. You still see them in Manage listings."),
    # 6. image upload error
    "U1": ("Chưa tải được ảnh. Thử ảnh khác hoặc thử lại.", "Couldn't upload the photo. Try another one or try again."),
    "U2": ("Bỏ ảnh", "Remove photo"),
}
TABLE.update(APPROVED_2)
DRAFT = APPROVED_2   # ten cu, giu cho code cu


def text(code, lang="vi", **vars):
    """The sentence for `code` in vi/en (any other language falls back to en, like the rest of the guest pages)."""
    pair = TABLE[code]
    out = pair[0] if lang == "vi" else pair[1]
    for k, v in vars.items():
        out = out.replace("{%s}" % k, str(v))
    return out


def pairs():
    """{code: [vi, en]} for the mini app (the settings screen picks the language itself)."""
    return {k: list(v) for k, v in TABLE.items()}


def copy_for_client(lang="vi"):
    """Everything the mini app / public JS needs, as {code: sentence} (placeholders kept)."""
    return {k: (v[0] if lang == "vi" else v[1]) for k, v in TABLE.items()}
