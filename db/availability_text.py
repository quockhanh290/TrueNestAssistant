"""AVAIL: sentences Khanh approved word for word on 10/12/2026 (docs/design/availability-cau-duyet-2026-12-10.md).
Do not edit a word without a new approval. L1 uses the Quản trị labels (A17, A18, A20-A23, A26-A28); A29/A30 are
for the kho-age page of L2 and are kept here so the approved table lives in one place."""

TEXTS = {
    "A1c": {"vi": "Có khách vừa nói căn {can} đã có người thuê. Căn còn trống không ạ?",
             "en": "A client just said {can} has already been rented. Is it still available?"},
    "A2": {"vi": "Đã thuê", "en": "Rented"},
    "A3": {"vi": "Còn trống", "en": "Available"},
    "A4": {"vi": "Đã ghi căn {can} còn trống ạ.", "en": "Saved: {can} is available."},
    "A5": {"vi": "Đã chuyển căn {can} sang Đã thuê ạ.", "en": "{can} is now marked as rented."},
    "A7": {"vi": "Trước khi gửi: {n} căn này còn trống cả chứ ạ?",
            "en": "Before sending: are all {n} listings still available?"},
    "A8": {"vi": "Còn trống cả {n} căn — gửi", "en": "All {n} available — send"},
    "A9": {"vi": "{can}: đã thuê", "en": "{can}: rented"},
    "A10": {"vi": "Đã bỏ {k} căn đã thuê, đang gửi {m} căn còn lại.",
             "en": "Removed {k} rented listings, sending the other {m}."},
    "A11": {"vi": "Cả {n} căn đã thuê nên không còn căn nào để gửi ạ.",
             "en": "All {n} listings are rented, so there's nothing left to send."},
    "A12": {"vi": "Đang xác nhận và gửi…", "en": "Confirming and sending…"},
    "A13": {"vi": "{ban} vừa gửi căn {can}. Căn còn trống không ạ?",
             "en": "You just sent {can}. Is it still available?"},
    "A16": {"vi": "Câu hỏi này đã xong rồi ạ.", "en": "This question is already settled."},
    "A17": {"vi": "Căn còn trống", "en": "Listing availability"},
    "A18": {"vi": "Lan trạng thái giữa các tin cùng căn của môi giới khác lên kho TrueNest (≥ ảnh chung, giá gần nhau)."
                  " Không đổi tin riêng của môi giới.",
            "en": "Share availability between matching listings of different brokers on the TrueNest catalogue"
                  " (shared photos, close prices). Brokers' own listings are not changed."},
    "A20": {"vi": "Bật lan trạng thái căn", "en": "Turn on availability sharing"},
    "A21": {"vi": "Bài mới làm tươi thẻ kho trong", "en": "New posts refresh the catalogue card within"},
    "A22": {"vi": "Số ảnh chung tối thiểu", "en": "Minimum shared photos"},
    "A23": {"vi": "Giá lệch tối đa", "en": "Maximum price gap"},
    "A26": {"vi": "Gắn «chưa chắc» sau", "en": "Mark \"uncertain\" after"},
    "A27": {"vi": "Ẩn khỏi khách sau", "en": "Hide from clients after"},
    "A28": {"vi": "Tự hiện lại thẻ kho đã ẩn vì báo thuê khi có tin còn trống sau",
            "en": "Show a catalogue card hidden for a rental report again when it is confirmed available after"},
    "A29": {"vi": "Ẩn vì một môi giới báo đã thuê / đã cọc", "en": "Hidden: a broker reported it rented / deposited"},
    "A30": {"vi": "Thẻ kho ẩn vì báo thuê rồi hiện lại trong 7 ngày",
            "en": "Catalogue cards hidden for a rental report and shown again within 7 days"},
    "A19": {"vi": "Cần xác nhận còn trống", "en": "Needs availability check"},
    "S1": {"vi": "Khi chia sẻ căn cho khách", "en": "When sharing listings with clients"},
    "S2": {"vi": "Hỏi còn trống", "en": "Ask if still available"},
    "S3": {"vi": "Luôn coi là còn trống", "en": "Always treat as available"},
    "S4": {"vi": "Lần sau không hỏi nữa", "en": "Don't ask again"},
    "S5": {"vi": "Đã lưu: lần sau em không hỏi nữa. {ban} đổi lại trong Cài đặt nhé.",
           "en": "Saved: I won't ask again. You can change this in Settings."},
    "S6": {"vi": "Mỗi lần chia sẻ được tính là {ban} xác nhận căn còn trống.",
           "en": "Each share counts as you confirming the listing is available."},
}


def text(code, lang="vi"):
    entry = TEXTS[code]
    return entry.get(lang) or entry["vi"]
