"""The single bot-text map for CONSENTGATE section 8."""
TEXTS = {
    "T-START": {"vi": "Chào anh/chị, em là Daisy. Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại, tin và ảnh anh/chị gửi, và dùng AI Claude (Anthropic, Hoa Kỳ) để đọc tin. Chi tiết ở Điều khoản sử dụng và Chính sách quyền riêng tư. Anh/chị bấm nút dưới để đọc và đồng ý.", "en": "Hi, I'm Daisy. To post listings and find clients for you, I keep your name, phone, and the messages and photos you send, and I use the Claude AI (Anthropic, USA) to read them. Details are in the Terms of use and the Privacy policy. Tap below to read and accept."},
    "T-HOLD": {"vi": "Anh/chị đồng ý điều khoản trước giúp em, rồi gửi lại tin này nhé. Em chưa lưu tin vừa rồi.", "en": "Please accept the terms first, then send this again. I haven't kept that message."},
    "T-HOLD-SHORT": {"vi": "Anh/chị đồng ý điều khoản trước giúp em nhé.", "en": "Please accept the terms first."},
    "T-BRIDGE": {"vi": "Anh/chị mở Daisy trên Telegram để đồng ý điều khoản, rồi gửi lại tin này giúp em. Em chưa lưu tin vừa rồi.", "en": "Please open Daisy on Telegram to accept the terms, then send this again. I haven't kept that message."},
    "T-GRACE-DM": {"vi": "TrueNest vừa có Điều khoản sử dụng và Chính sách quyền riêng tư mới. Anh/chị đọc và đồng ý trước ngày {dd/mm} để tiếp tục dùng Daisy.", "en": "TrueNest has new Terms of use and a Privacy policy. Please read and accept them by {dd/mm} to keep using Daisy."},
    "T-THANKS": {"vi": "Cảm ơn anh/chị. Giờ anh/chị gửi tin cho em được rồi.", "en": "Thank you. You can send me messages now."},
    # TERMSYNC 08/12: câu Khanh duyệt nguyên văn, chỉ tiếng Việt (thay bản nháp RECONSENT 06/12). <<Pn>> = xưng hô môi giới chọn
    # (chưa chọn = «bạn»), {dd/mm} = ngày hiệu lực, {changes} = các mục đổi nối bằng «; » (db.terms_sync.changes_text); điền qua db.consent.fee_notice_text.
    "T-RECONSENT-FEE": {"vi": "TrueNest cập nhật Điều khoản từ ngày {dd/mm}: {changes}. <<Pn>> bấm «Đọc và đồng ý» để tiếp tục nhận khách TrueNest mới. Khách đang dở luồng giữ điều khoản cũ."},
    "BTN": {"vi": "Đọc và đồng ý", "en": "Read and accept"},
}
