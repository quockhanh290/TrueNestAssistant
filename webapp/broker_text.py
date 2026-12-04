"""BROKER-EN 03/12/2026 (Khanh): bang chu tieng Anh cua mini app moi gioi v3, khoa bang chinh cau tieng Viet goc.

Nguon duy nhat. App doc ban sinh san webapp/static/v3/i18n-en.js (tools/gen_broker_i18n.py); test kiem hai ban
khop nhau. Mac dinh tieng Viet: cau khong co trong bang thi app giu nguyen tieng Viet.
Cho trong dang {ten} duoc dien boi UI.T(cau, {ten: gia_tri}); ban tieng Anh phai giu dung cac cho trong do.
Moi cau tieng Anh hien cho nguoi dung phai duoc Khanh duyet (bang doi chieu theo nhom man).
"""

EN = {
    # --- Khung chung: đang tải, lỗi mạng, hết phiên ---
    "Đang tải": "Loading",
    "Thử lại": "Try again",
    "Phiên đã hết hạn": "Session expired",
    "Phiên đã hết hạn, __ADDRESS__ đóng ứng dụng rồi mở lại từ bot{bot}.":
        "Your session has expired. Please close the app and open it again from the bot{bot}.",
    "Khi thử trên máy, thêm ?demo=1&broker_id=… vào địa chỉ.":
        "When testing locally, add ?demo=1&broker_id=… to the address.",
    "Không tải được {what}": "Couldn't load {what}",
    "dữ liệu": "data",
    "Không kết nối được máy chủ, __ADDRESS__ kiểm tra mạng rồi thử lại giúp em nhé.":
        "Can't reach the server. Please check your connection and try again.",
    "Máy chủ phản hồi hơi lâu, __ADDRESS__ thử lại giúp em nhé.":
        "The server is taking a while to respond. Please try again.",
    "Máy chủ đang gặp trục trặc, __ADDRESS__ thử lại sau ít phút giúp em nhé.":
        "The server is having trouble. Please try again in a few minutes.",
    "Ảnh vượt quá 10 MB, __ADDRESS__ chọn ảnh nhỏ hơn giúp em nhé.":
        "The photo is over 10 MB. Please choose a smaller one.",
    "__ADDRESS__ chọn ảnh JPEG, PNG hoặc WebP giúp em nhé.": "Please choose a JPEG, PNG or WebP photo.",

    # --- Cài đặt: ngôn ngữ, bộ màu, kiểu danh sách ---
    "Cài đặt": "Settings",
    "cài đặt": "settings",
    "Không tải được cài đặt": "Couldn't load settings",
    "Kiểm tra mạng rồi thử lại. Các lựa chọn vẫn được giữ nguyên.":
        "Check your connection and try again. Your choices are not lost.",
    "Ngôn ngữ · Language": "Language",
    "Bộ màu": "Color theme",
    "Sáng hoặc tối vẫn theo Telegram. Khách thuê luôn thấy bộ mặc định.":
        "Light or dark still follows Telegram. Renters always see the default theme.",
    "Kem cam": "Cream & clay",
    "Nút cam đất sét (mặc định)": "Clay orange buttons (default)",
    "Kem mực": "Cream & ink",
    "Nút đen, cam chỉ làm nhấn": "Black buttons, orange only for accents",
    "Nút ô-liu": "Olive buttons",
    "Xanh khói": "Smoke blue",
    "Nút xanh khói": "Smoke blue buttons",
    "Kiểu danh sách căn": "Listing layout",
    "Dòng ảnh nhỏ": "Small photo rows",
    "Ảnh vuông 48px, ba hàng chữ (hiện tại)": "48px square photo, three lines of text (current)",
    "Dày hơn": "Compact",
    "Gọn, thấy nhiều căn hơn": "Tighter, shows more listings",
    "Lưới 2 cột": "2-column grid",
    "Ảnh to, vài chữ": "Big photos, little text",
    "Thẻ ảnh lớn": "Large photo cards",
    "Ảnh rộng, giá nổi bật": "Wide photos, prominent price",
    "Xem thử": "Preview",
    "Xem thử kiểu danh sách": "Listing layout preview",
    "Căn mới nhất, hiện theo kiểu đang chọn.": "Your newest listing, shown in the selected layout.",
    "Thiết lập": "Preferences",
    "Cài đặt thông báo": "Notification settings",
    "Bài đăng hiện gì": "What your posts show",
    "Mặc định khi đăng căn": "Listing defaults",
    "Cọc, thuê tối thiểu, thú cưng, ngày trống": "Deposit, minimum lease, pets, available date",
    "Thông tin liên hệ": "Contact info",
    "Chọn kênh liên hệ với khách": "Choose how renters reach you",
    "Liên kết Zalo / WhatsApp": "Link Zalo / WhatsApp",
    "Liên kết để chuyển tiếp bài về bot": "Link to forward posts to the bot",
    "Điều khoản nhận khách TrueNest": "TrueNest client terms",
    "Xem lại điều khoản": "Review the terms",
    "Trợ giúp": "Help",
    "Quản trị": "Admin",
    "Hiển thị: Gọi · {list}": "Showing: Call · {list}",
    "Chỉ hiển thị nút Gọi": "Only the Call button is shown",
    "{name} đã liên kết": "{name} linked",
    "{name} chưa liên kết": "{name} not linked",
    "{name} chưa bật": "{name} off",

    # --- VIEWINGTIME 1b: nguồn khách, thêm nhu cầu, căn tương tự (cột English của bảng duyệt 03/12) ---
    "Đặt lịch qua trang chia sẻ · {home}": "Booked via share page · {home}",
    "Đặt lịch qua trang chia sẻ": "Booked via share page",
    "Có nhu cầu riêng": "Has own requirements",
    "Chưa có nhu cầu": "No requirements yet",
    "Thêm nhu cầu": "Add requirements",
    "Khách mới đặt lịch xem, chưa có nhu cầu. Thêm nhu cầu để tìm căn hợp và đăng tìm liên môi giới.":
        "This client only booked a viewing. Add requirements to match homes and post to other agents.",
    "Căn tương tự căn khách đã đặt": "Similar to the booked home",
    "Chọn để gửi thêm": "Pick more to send",

    # --- FEETOGGLE C2: trạng thái thu phí trên trang điều khoản ---
    "Hiện tại TrueNest chưa thu phí giới thiệu khách.":
        "TrueNest does not charge the client introduction fee at the moment.",
    "Hiện tại TrueNest đang thu phí giới thiệu khách, áp dụng cho giao dịch ghi nhận từ {date}.":
        "TrueNest currently charges the client introduction fee on deals recorded from {date}.",

    # --- Nhãn trạng thái căn (dùng chung mọi danh sách căn), nút quay lại ngoài Telegram ---
    "Còn trống": "Available",
    "Đang đăng": "Posted",
    "Cần kiểm tra lại": "Needs re-check",
    "Đã thuê": "Rented",
    "Đã ký HĐ": "Contract signed",
    "Hết hạn": "Expired",
    "Đang thương lượng": "Negotiating",
    "Đã cọc": "Deposit paid",
    "Chưa xác nhận": "Unconfirmed",
    "Bổ sung": "Needs info",
    "Chưa đăng": "Not posted",
    "Chưa rõ": "Unknown",
    "Trang trước": "Back",
    "Trang kho của tôi": "My listings page",
    "3PN trở lên": "3BR or more",
}


def placeholders(text):
    """Ten cac cho trong {ten} trong mot cau."""
    import re
    return sorted(set(re.findall(r"\{(\w+)\}", text)))


def js_source():
    """Noi dung tep webapp/static/v3/i18n-en.js sinh tu bang EN."""
    import json
    body = json.dumps(dict(sorted(EN.items())), ensure_ascii=False, indent=1)
    return ("/* TU SINH tu webapp/broker_text.py bang tools/gen_broker_i18n.py - KHONG SUA TAY.\n"
            " * Bang vi->en cua mini app moi gioi v3 (BROKER-EN 03/12). */\n"
            "window.TrueNestI18nEN = " + body + ";\n")
