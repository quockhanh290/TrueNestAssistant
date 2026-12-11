"""AVAIL: sentences Khanh approved word for word on 10/12/2026 (docs/design/availability-cau-duyet-2026-12-10.md).
Do not edit a word without a new approval. L1 uses the Quản trị labels (A17, A18, A20-A23, A26-A28); A29/A30 are
for the kho-age page of L2 and are kept here so the approved table lives in one place."""

TEXTS = {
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
}


def text(code, lang="vi"):
    entry = TEXTS[code]
    return entry.get(lang) or entry["vi"]
