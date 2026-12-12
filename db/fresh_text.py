"""AVAIL «UI độ tươi» (11/12/2026): câu chữ của dòng «xác nhận … ngày trước», nhóm «căn sắp hết ưu tiên», màn xác nhận
và hai ô Quản trị. BẢN ĐỀ XUẤT, CHƯA DUYỆT (ui/freshness-2026-12-10/cau.md, docs/design/availability-fresh-ui-scope-2026-12-11.md
mục 4). Khanh đổi câu thì chỉ sửa tệp này; không câu nào cần đại từ xưng hô."""

TEXTS = {
    "fresh.ago": {"vi": "xác nhận {n} ngày trước", "en": "confirmed {n}d ago"},
    "fresh.agotoday": {"vi": "xác nhận hôm nay", "en": "confirmed today"},
    "fresh.fall": {"vi": "{n} căn sắp hết ưu tiên", "en": "{n} listings losing priority soon"},
    "fresh.btitle": {"vi": "Căn sắp hết ưu tiên", "en": "Listings losing priority"},
    "fresh.explain": {
        "vi": "Căn xác nhận còn trống trong {p} ngày được ưu tiên khi gợi ý cho khách. Quá {p} ngày, căn bị xếp sau căn mới"
              " xác nhận. Quá {z} ngày, căn không còn hiện cho khách. Bấm «Còn trống» để làm mới.",
        "en": "Listings confirmed as available within {p} days get priority when suggested to clients. After {p} days, a"
              " listing ranks behind newly confirmed ones. After {z} days, it's no longer shown to clients."
              " Tap “Available” to refresh."},
    "fresh.lgtxt": {"vi": "xanh: ưu tiên · vàng: sắp hết ưu tiên · đỏ: xếp sau · ẩn sau {z} ngày",
                    "en": "green: priority · yellow: priority ending soon · red: ranked lower · hidden after {z} days"},
    "fresh.faq": {"vi": "Xem thêm trong Hỏi đáp ›", "en": "More in FAQ ›"},
    "fresh.allavail": {"vi": "Còn trống cả {n}", "en": "All {n} still available"},
    "admin.fresh.p": {"vi": "Số ngày ưu tiên sau khi xác nhận còn trống",
                      "en": "Priority days after confirming availability"},
    "admin.fresh.w": {"vi": "Báo sắp hết ưu tiên trước", "en": "Warn before priority ends"},
    # Hỏi đáp hd.066 (đề xuất viết lại, CHƯA DUYỆT; hd.065/066 đang gỡ khỏi landing theo 80ed4bb3). Khi bật lại: chép vào
    # landing/src/strings.json ({ban} là biến xưng hô như db/availability_text.py; thay {p}/{z} bằng {{n:avail_priority_days}}/{{n:avail_hide_days}}) và gắn lại vào
    # landing/src/pages/TrueNest-hoi-dap.html (test_landing4 đòi mọi câu trong strings.json phải được dùng).
    "hd.066": {"vi": 'Hệ thống ưu tiên căn vừa được xác nhận còn trống. Căn xác nhận trong {p} ngày được gợi ý trước; độ hợp ngang nhau thì căn quá {p} ngày xếp sau. Quá {z} ngày, căn không còn hiện cho khách. Dòng «xác nhận … ngày trước» dưới mỗi căn có màu xanh khi căn đang được ưu tiên, vàng khi sắp hết ưu tiên, đỏ khi đã bị xếp sau. Muốn căn được ưu tiên lại, {ban} bấm «Còn trống» trên căn hoặc xác nhận khi chia sẻ căn. Trang chính có dòng «Căn sắp hết ưu tiên» để xác nhận nhiều căn cùng lúc.',
               "en": 'The system prioritises listings just confirmed as available. Listings confirmed within {p} days are suggested first; at equal fit, listings older than {p} days rank behind. After {z} days, a listing is no longer shown to clients. The “confirmed … ago” line under each listing is green while it has priority, yellow when priority is ending soon, and red once it ranks lower. To get priority back, tap “Available” on the listing or confirm it when you share it. The main page has a “Listings losing priority” line to confirm many listings at once.'},
    # Nhãn công tắc: CHƯA có trong cau.md (đề xuất của người code, chờ duyệt).
    "admin.fresh.on": {"vi": "Bật dòng «xác nhận … ngày trước» và nhóm căn sắp hết ưu tiên",
                       "en": "Turn on the “confirmed … ago” line and the listings-losing-priority group"},
}


def text(code, lang="vi", **kw):
    entry = TEXTS[code]
    value = entry.get(lang) or entry["vi"]
    return value.format(**kw) if kw else value


def pair(code, **kw):
    return {"vi": text(code, "vi", **kw), "en": text(code, "en", **kw)}
