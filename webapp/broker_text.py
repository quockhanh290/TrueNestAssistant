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
    # DASHFEE 07/12: Khanh duyet nguyen van 07/12
    "Hoa hồng ghi nhận": "Commission recorded",
    "Chưa ghi deal nào trong khoảng này.": "No deals recorded in this range.",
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
    "Báo lỗi": "Report a bug",   # PILOTBUG 06/12, Khanh duyet ban en
    "Gửi lỗi gặp phải cho TrueNest": "Send the problem you hit to TrueNest",
    "Nhắc việc nên thử ngày 1, 3, 7 khi đang dùng thử": "Reminders of things to try on days 1, 3 and 7 of your trial",
    "Bài đăng hiện gì": "What your posts show",
    "Mặc định khi đăng căn": "Listing defaults",
    "Cọc, thuê tối thiểu, thú cưng, ngày trống": "Deposit, minimum lease, pets, available date",
    "Thông tin liên hệ": "Contact info",
    "Chọn kênh liên hệ với khách": "Choose how renters reach you",
    "Liên kết Zalo / WhatsApp": "Link Zalo / WhatsApp",
    "Liên kết để chuyển tiếp bài về bot": "Link to forward posts to the bot",
    "Điều khoản nhận khách TrueNest": "TrueNest client terms",
    "Xem lại điều khoản": "Review the terms",
    "Điều khoản và quyền riêng tư": "Terms and privacy",
    "Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} hoa hồng, chỉ áp dụng cho khách giao dịch với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi được quản lý thông qua hệ thống TrueNest.": "I accept the Terms of use, including the {rate} client introduction fee, which applies only to clients who deal with me through the TrueNest system, not to my own clients that I manage in the TrueNest system.",
    "Tôi đồng ý TrueNest xử lý dữ liệu cá nhân của tôi theo Chính sách quyền riêng tư.": "I agree that TrueNest processes my personal data under the Privacy policy.",
    "Đồng ý điều khoản trước {date}": "Accept the terms by {date}",
    "Tôi đồng ý": "I agree",
    "Hướng dẫn": "Guide",   # 07/12 Khanh: «Trợ giúp» đổi tên «Hướng dẫn», bản Anh «Guide»
    "Quản trị": "Admin",
    "Hiển thị: Gọi · {list}": "Showing: Call · {list}",
    "Chỉ hiển thị nút Gọi": "Only the Call button is shown",
    "{name} đã liên kết": "{name} linked",
    "{name} chưa liên kết": "{name} not linked",
    "{name} chưa bật": "{name} off",

    # --- VIEWINGTIME 1b: nguồn khách, thêm nhu cầu, căn tương tự (cột English của bảng duyệt 03/12) ---
    "Đặt lịch qua trang giới thiệu căn · {home}": "Booked via share page · {home}",
    "Đặt lịch qua trang giới thiệu căn": "Booked via share page",
    "Có nhu cầu riêng": "Has own requirements",
    "Chưa có nhu cầu": "No requirements yet",
    "Thêm nhu cầu": "Add requirements",
    "Khách mới đặt lịch xem, chưa có nhu cầu. Thêm nhu cầu để tìm căn hợp và đăng tìm liên môi giới.":
        "This client only booked a viewing. Add requirements to match homes and post to other agents.",
    "Căn tương tự căn khách đã đặt": "Similar to the booked home",
    "Chọn để gửi thêm": "Pick more to send",

    # HIDEBTN 04/12: nút ẩn / hiện lại căn ở chế độ Chọn để gửi (câu Khanh duyệt; tên màn theo tên thật trong Cài đặt)
    "Ẩn khỏi trang công khai": "Hide from public pages",
    "Hiện lại trên trang công khai": "Show on public pages",
    "Đã ẩn {n} căn khỏi trang công khai. Hiện lại ở Cài đặt › Trang Môi giới cá nhân của tôi › Căn ẩn khỏi trang.":
        "Hid {n} listings from public pages. Show them again in Settings › My personal agent page › Hidden homes.",

    # --- PHONEGATE 05/12: chú thích màn xem lại trước khi gửi căn (bản en CHƯA DUYỆT) ---
    "Khách của __ADDRESS__ thấy ngay tên, số điện thoại và Zalo của __ADDRESS__. Khách đến qua TrueNest chỉ thấy số sau khi chốt giờ xem.":
        "Your own clients see your name, phone number and Zalo right away. Clients who come through TrueNest see your number only after a viewing time is confirmed.",

    # --- TERMSYNC 08/12: ngày áp dụng + khối thay đổi chờ hiệu lực trên trang điều khoản (CHỜ Khanh duyệt) ---
    "Áp dụng từ ngày {date}": "Applies from {date}",
    "Thay đổi từ {date}: {changes}.": "Changes from {date}: {changes}.",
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
    "Trang Môi giới cá nhân của tôi": "My personal agent page",
    "3PN trở lên": "3+ beds",

    # --- H7 07/12: khối «Khách xem căn» của Dashboard. Mục 5.1 Khanh duyệt nguyên văn; ba câu cuối là NHÁP mục 8.2. ---
    "Khách xem căn của __ADDRESS__": "How clients see your listings",
    "Lượt mở link": "Link opens",
    "Bấm liên hệ": "Contact taps",
    "Đặt lịch xem": "Viewing requests",
    "{call} gọi · {zalo} Zalo": "{call} call · {zalo} Zalo",
    "Xem nhiều, chưa ai đặt lịch": "Viewed a lot, no booking yet",
    "{n} lượt mở · 0 lịch hẹn · 7 ngày": "{n} opens · 0 bookings · 7 days",
    "lượt mở": "opens",
    "Giá cao hơn thị trường ~{x}%": "Priced ~{x}% above market",
    "Mới có {n} ảnh": "Only {n} photos",
    "Khách mở nhưng chưa hẹn": "Opened, not booked yet",
    "Chưa có khách mở link nào trong khoảng này. Gửi căn cho khách để bắt đầu thấy số.":
        "No client opened your links in this period. Send a listing to start seeing numbers.",
    "Gửi căn cho khách": "Send a listing",
    "Khách của __ADDRESS__ đã mở link": "Your clients who opened links",
    "Mở {n} lần · bấm liên hệ {m} lần": "Opened {n}× · {m} contact taps",
    "Tên chỉ hiện với khách __ADDRESS__ tự thêm và gửi link. Lượt khác chỉ đếm số, không biết ai xem. Không tính lượt __ADDRESS__ mở từ mini app.":
        "Names show only for clients you added and sent a link to. Other opens are counts only. Your own opens from the mini app are not counted.",

    # --- Thanh toán phí (/v3/pay), BILLNOAI 04/12: Khanh duyệt nguyên văn ---
    "Đang gửi ảnh…": "Sending photo…",
    # ACCOUNTBLOCKED 06/12: màn tài khoản bị khoá (/v3/accountblocked). Bản English: CHỜ KHANH DUYỆT SÁNG 07/12.
    "Tài khoản của __ADDRESS__ đang bị tạm khoá.": "Your account is temporarily locked.",
    # HOTRO 07/12: S15 (vi + en Khanh duyệt nguyên văn 07/12) + nút «Gửi yêu cầu hỗ trợ» mở /support/new.
    "Nếu __ADDRESS__ cho rằng đây là nhầm lẫn, bấm Gửi yêu cầu hỗ trợ để TrueNest xem lại.":
        "If you think this is a mistake, tap Send a support request so TrueNest can review it.",
    "Gửi yêu cầu hỗ trợ": "Send a support request",
    # HOTRO A1: dòng Hỗ trợ ở Cài đặt (bản Anh chờ Khanh duyệt).
    "Hỗ trợ": "Support",
    "Hỏi, khiếu nại hoặc báo lỗi cho TrueNest": "Ask a question, make a complaint or report a bug to TrueNest",
    "Gõ /hotro trong chat bot, hoặc gửi ở đây": "Type /hotro in the bot chat, or send it here",

    # --- Nhóm 2: trang chính và Dashboard (Khanh duyệt 08/12: C1 Mon, 8 Dec · C2 Open requests · C3 Listings/Clients · C4 bản ngắn · C5 done) ---
    "Chào {name}": "Hi {name}",
    "Xin chào": "Hello",
    "Phí cần thanh toán": "Fees to pay",
    "{n} khoản quá hạn": "{n} overdue",
    "việc cần xử lý hôm nay": "to do today",
    "Xem tất cả": "See all",
    "Hôm nay chưa có việc cần xử lý.": "Nothing to do today.",
    "Thêm căn đầu tiên để bắt đầu quản lý nguồn nhà.": "Add your first listing to start managing your inventory.",
    "Thêm căn đầu tiên": "Add your first listing",
    "{n} tin chờ __ADDRESS__ xem": "{n} items waiting for your review",
    "Bot đang giữ, __ADDRESS__ chọn cách xử lý": "Held by the bot. Choose what to do.",
    "{n} yêu cầu chờ chốt": "{n} requests to confirm",
    "Khách đã gửi giờ xem, chờ __ADDRESS__ xác nhận": "Clients sent viewing times. Confirm them.",
    "{n} yêu cầu đang tìm căn": "{n} requests looking for a home",
    "Phù hợp với căn trong danh mục cho thuê": "They fit homes in your rental catalog",
    "Tin cần làm mới": "Listings to refresh",
    "{n} căn quá {days} ngày": "{n} listings older than {days} days",
    "{n} căn thiếu thông tin": "{n} listings missing info",
    "Khách cần theo dõi": "Client to follow up",
    "{n} ngày chưa cập nhật": "{n} days without an update",
    "Buổi xem": "Viewing",
    "Đã qua giờ hẹn": "Past the set time",
    "Khách cần căn · {n}": "Open requests · {n}",
    "Xem cả {n}": "See all {n}",
    "Khách": "Client",
    "hôm nay": "today",
    "{n} ngày": "{n}d",
    "{n} căn hợp": "{n} matched",
    "Khách không đến": "No-show",
    "Dùng thử": "Trial",
    "Việc cần thử": "Things to try",
    "{done}/{total} việc": "{done}/{total} done",
    "Quản lý": "Manage",
    "Chấm cặp danh mục": "Review catalog pairs",
    "Lịch xem": "Viewings",
    "{n} chờ chốt": "{n} to confirm",
    "Quản lý căn": "Listings",
    "Quản lý khách": "Clients",
    "Hồ sơ": "Profile",
    "Miễn phí": "Free",
    "Khoảng thời gian": "Time range",
    "Hôm nay": "Today",
    "7 ngày": "7 days",
    "30 ngày": "30 days",
    "so với hôm qua": "vs yesterday",
    "so với 7 ngày trước": "vs previous 7 days",
    "so với 30 ngày trước": "vs previous 30 days",
    "Căn đang đăng": "Active listings",
    "căn mới": "new listings",
    "Khách cần căn": "Open requests",
    "khách mới": "new clients",
    "Hoa hồng đã chốt": "Commission closed",
    "tăng": "up",
    "giảm": "down",
    "không đổi": "unchanged",
    "trong danh mục": "in your catalog",
    "{n} cần theo dõi": "{n} need follow-up",
    "đang chờ căn": "waiting for a home",
    "sắp tới": "upcoming",
    "tháng này": "this month",
    "Trạng thái căn": "Listing status",
    "Đang giao dịch": "In negotiation",
    "Đã cho thuê": "Rented",
    "Chưa đăng / hết hạn": "Not posted / expired",
    "căn": "listings",
    "{n} căn": "{n} listings",
    "Hôm nay chưa có buổi xem nào.": "No viewings today.",
    "Hoa hồng ghi nhận theo cột, tổng {total}": "Commission recorded per period, total {total}",
    "Chưa có số liệu": "No numbers yet",
    "Số liệu sẽ hiện khi __ADDRESS__ có căn hoặc lịch xem.": "Numbers will show once you have listings or viewings.",
    "Cần gói {plan}": "{plan} plan required",
    "Cần nâng cấp gói": "Upgrade required",
    "Thống kê Dashboard cần gói Premium.": "Dashboard statistics need the Premium plan.",
    "Xem các gói": "See plans",
}

# CONSENTGATE 04/12: câu xin đồng ý đã duyệt nguyên văn, xưng hô cố định anh/chị như văn bản điều khoản
# (pron_check miễn trừ <module:CONSENT_EN>, cùng lý do với db/broker_terms.py articles).
CONSENT_EN = {
    "Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại, tin và ảnh anh/chị gửi, và dùng AI Claude (Anthropic, Hoa Kỳ) để đọc tin. Số điện thoại và địa chỉ chi tiết không hiện trên danh mục cho thuê của hệ thống TrueNest. Anh/chị xem, sửa, xóa hoặc rút đồng ý được bất cứ lúc nào qua hotro@truenest.vn.": "To post homes and find clients for you, I keep your name, phone, and the messages and photos you send, and I use the Claude AI (Anthropic, USA) to read them. Your phone and detailed address are not shown on the TrueNest rental catalogue. You can see, correct, delete or withdraw consent any time via hotro@truenest.vn.",
    "Anh/chị đồng ý trước ngày {date} để tiếp tục dùng Daisy.": "Please accept by {date} to keep using Daisy.",
    # BILLNOAI 04/12: câu Khanh duyệt nguyên văn, xưng hô cố định anh/chị (cùng lý do với các câu đồng ý).
    "Đã gửi bill cho admin. TrueNest đối chiếu chuyển khoản rồi báo anh/chị qua bot.":
        "Bill sent to the admin. TrueNest will check the transfer and let you know in the bot.",
}
EN.update(CONSENT_EN)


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
