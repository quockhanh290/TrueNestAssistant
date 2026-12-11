"""Bảng câu duy nhất của Bản tin thị trường và bộ sinh bản sao JavaScript."""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

STATUS = "cho_duyet"
SOURCE = "ui/market-bulletin-2026-12-10/cau-duyet-11-12.md"

TOPIC_LABELED = (
    "lease_term", "move_in", "ask_photos", "kitchen", "near_beach", "furnished", "light", "wifi", "quiet", "washer",
    "balcony", "aircon", "pool_gym", "workspace", "view", "pets", "no_noise_construction", "utilities", "deposit",
    "no_mold",
)

MARKET_TEXT = {
    "mk2.screen.subtitle": "Đà Nẵng · số liệu thị trường TrueNest theo dõi",
    "mk2.day.title": "📊 Thị trường hôm qua: {n} việc cho căn của bạn",
    "mk2.day.price": "• {new_n} khách mới tìm {bed_area}. Căn {title} {price} tr cao hơn ngân sách của {over_pct}% khách loại này: xem lại giá",
    "mk2.day.repost": "• {new_n} khách mới tìm {bed_area}: đăng lại bài {title} hôm nay",
    "mk2.day.computed": "Tính lúc {time} sáng nay.",
    "mk2.btn.todo": "Xem việc nên làm",
    "mk2.week.title": "📈 Tuần {week}: {n} việc nên làm",
    "mk2.week.market": "Thị trường: {ask_pct}% khách hỏi thời hạn thuê, chỉ {field_pct}% tin ghi.",
    "mk2.btn.week": "Bản tin thị trường tuần",
    "mk2.todo.lead": "{n} việc nên làm tuần này cho {listing_n} căn của bạn.",
    "mk2.todo.stamp": "Cập nhật 07:00 sáng nay · chỉ bạn thấy",
    "mk2.todo.foot": "Gợi ý suy ra từ số khách hỏi và giá chào trên thị trường; chưa đo được căn làm theo có cho thuê nhanh hơn hay không.",
    "mk2.act.price.title": "Xem lại giá căn {title} ({price} tr)",
    "mk2.act.price.why": "Chỉ {share}% khách tìm {bed_label} ở {district} có ngân sách từ {price} tr. {week_le}% trong {week_n} tin cùng loại tuần này chào bằng hoặc thấp hơn. Tính mọi khu: ở {price} tr có {share_all}% khách {bed_label} đủ ngân sách, hạ {lower_price} tr là {share_all_lower}%.",
    "mk2.act.price.btn": "Sửa giá",
    "mk2.act.threshold.title": "{title}: {new_price} tr thay vì {price} tr mở thêm khách",
    "mk2.act.threshold.why": "{new_price} tr là mốc khách {bed_label} hay đặt: {share_new}% khách có ngân sách từ {new_price} tr, chỉ {share_old}% từ {price} tr. Giá chào trung vị của {week_n} tin {bed_area} tuần này là {week_median} tr.",
    "mk2.act.threshold.btn": "Sửa giá",
    "mk2.act.fields.title": "Ghi {topics_label} cho {listing_n} căn",
    "mk2.act.fields.why": "Tuần này {foreign_n} khách viết tiếng nước ngoài: {ask1}% hỏi wifi, {ask2}% hỏi yên tĩnh. Chỉ {field_pct}% tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.",
    "mk2.act.fields.btn": "Bổ sung",
    "mk2.act.send.title": "Gửi {title} ({price} tr) cho khách của bạn",
    "mk2.act.send.why": "Căn rẻ hơn {cheaper_pct}% tin {bed_area} tuần này (trung vị {week_median} tr). Khách tự tìm {bed_area_with_at} ít ({week_demand_n} bài tuần này), nên gửi cho khách bạn đang có thay vì chờ.",
    "mk2.act.send.btn": "Chọn khách",
    "mk2.act.post.title": "Ghi số tháng cọc ngay trong bài đăng",
    "mk2.act.post.why": "Khách nhắc tới cọc tăng từ {prev_pct}% lên {pct}% tuần này, mức tăng vượt ngưỡng ngẫu nhiên.",
    "mk2.act.post.btn": "Bài đăng sẵn",
    "mk2.sure.budget": "{n} khách có ngân sách, 90 ngày qua",
    "mk2.sure.week": "{n} bài khách, tuần {week}",
    "mk2.sure.low": "chỉ {n} bài khách tuần này: ít số",
    "mk2.card.fine": "Gợi ý phụ thuộc vào độ đầy đủ của dữ liệu thị trường; nhãn độ chắc ở trên cho biết số đủ tới đâu.",
    "mk2.mk.lead": "Tuần {week}: {n} điều đáng biết về thị trường cho thuê Đà Nẵng.",
    "mk2.ins.lease.title": "Khách hỏi thời hạn thuê nhiều nhất, tin đăng hầu như không ghi",
    "mk2.ins.lease.why": "{ask_pct}% khách nhắc thời hạn thuê, chỉ {field_pct}% tin ghi. Khách viết tiếng nước ngoài: {foreign_pct}%.",
    "mk2.ins.gap.title": "Căn {bed_label}: khách trả thấp hơn giá chào khoảng {gap} tr",
    "mk2.ins.gap.why": "Khách tìm {bed_label} chịu trả trung vị {budget_median} tr; căn hộ {bed_label} chào {supply_median} tr. Chỉ {share_ge}% khách {bed_label} có ngân sách từ {supply_median} tr.",
    "mk2.ins.area.title": "{district}: nhiều khách, ít tin",
    "mk2.ins.area.why": "{demand_pct}% khách có nêu khu nhắc tới {district}, nhưng {district} chỉ chiếm {supply_pct}% tin đăng.",
    "mk2.ins.foreign.title": "Khách nước ngoài hỏi những thứ tin đăng ít ghi",
    "mk2.ins.foreign.why": "{foreign_pct}% bài khách viết tiếng nước ngoài. Trong đó {wifi}% hỏi wifi, {quiet}% hỏi yên tĩnh, {workspace}% hỏi chỗ làm việc; chỉ {field_wifi}% tin ghi wifi.",
    "mk2.ins.trend.title": "Khách hỏi về {topic} nhiều hơn",
    "mk2.ins.trend.why": "Khách nhắc tới {topic} tăng từ {prev_pct}% lên {pct}% so với tuần trước, mức tăng vượt ngưỡng ngẫu nhiên.",
    "mk2.ins.link": "→ Việc số {n} cho căn của bạn",
    "mk2.mk.sent": "Bản tuần · gửi sáng Thứ Hai {date}",
    "mk2.mk.none": "Tuần {week}: số tuần này chưa đủ để rút ra điều đáng biết.",
    "mk2.mk.foot": "Nguồn: bài khách tìm nhà và tin cho thuê ở Đà Nẵng mà TrueNest theo dõi. Tỉ lệ khách tính trên bài khách đăng trong tuần.",
    "mk2.lk.select": "Quận · Số phòng ngủ",
    "mk2.lk.chart.title": "Giá chào và khách chịu trả",
    "mk2.lk.supply": "Giá chào trung vị",
    "mk2.lk.demand": "Khách chịu trả trung vị",
    "mk2.lk.levels": "Đặt giá này thì bao nhiêu % khách đủ ngân sách",
    "mk2.lk.compare": "{bed_label}: so các quận",
    "mk2.lk.foot": "Khách trả: ngân sách ghi trong bài khách tìm nhà 90 ngày qua, chỉ hiện khi có từ 30 khách ghi ngân sách.",
    "mk2.data.fine": "Số liệu phụ thuộc vào độ đầy đủ của dữ liệu thị trường, nên có lúc chưa sát; ô ghi «ít khách» là chưa đủ số để dựa vào.",
    "mk2.wk.title": "Số liệu tuần · Tuần {week} so với {prev_week}",
    "mk2.wk.demand": "Khách tìm nhà",
    "mk2.wk.supply": "Tin cho thuê mới",
    "mk2.wk.price": "Giá chào căn hộ (trung vị)",
    "mk2.wk.topics": "Khách nhắc gì",
    "mk2.wk.budget": "Khách chịu trả so với giá chào",
    "mk2.wk.budget.lead": "Khách tìm căn {bed_label} chịu trả trung vị {budget_median} triệu; căn hộ {bed_label} đang chào {supply_median} triệu.",
    "mk2.wk.budget.demand": "Khách",
    "mk2.wk.budget.supply": "Giá chào",
    "mk2.wk.budget.n": "{n} khách",
    "mk2.wk.budget.few": "{n} khách · ít",
    "mk2.wk.fields": "Khách hỏi, tin đăng có ghi không",
    "mk2.wk.fields.ask": "Khách nhắc",
    "mk2.wk.fields.has": "Tin đăng có ghi",
    "mk2.wk.field.lease_term": "Thời hạn thuê",
    "mk2.wk.field.utilities": "Giá điện nước",
    "mk2.wk.field.wifi": "Wifi",
    "mk2.wk.field.pets": "Cho nuôi thú cưng",
    "mk2.wk.areas": "Khu khách tìm và khu có tin",
    "mk2.wk.areas.lead": "{pct}% khách có nêu khu; nhiều khách nêu hơn một khu.",
    "mk2.wk.areas.demand": "Khách nêu khu này",
    "mk2.wk.areas.supply": "Phần tin đăng",
    "mk2.wk.foot": "Giá chào: căn hộ và studio trên tin cho thuê trong tuần. Khách: ngân sách ghi trong bài, mọi loại nhà.",
    "mk2.lk.ruler.supply": "Giá chào {price} tr",
    "mk2.lk.ruler.demand": "Khách {price} tr",
    "mk2.lk.ruler.band": "Phần lớn tin chào {range} tr",
    "mk2.free.title": "{n} việc còn lại có trong gói Premium",
    "mk2.free.body": "Premium xem đủ việc nên làm cho từng căn, bản tin thị trường tuần và số liệu.",
    "mk2.st.empty.title": "Số hôm qua chưa về",
    "mk2.st.empty.body": "Việc nên làm cập nhật lúc 07:00. Bạn xem bản tuần trong lúc chờ.",
    "mk2.st.empty.btn": "Xem bản tuần",
    "mk2.st.net.title": "Không tải được bản tin",
    "mk2.st.net.body": "Kiểm tra kết nối mạng rồi thử lại.",
    "mk2.st.net.btn": "Thử lại",
    "mk2.st.401.title": "Phiên đã hết hạn",
    "mk2.st.401.body": "Đóng mini app rồi mở lại từ bot để tiếp tục.",
    "mk2.topic.lease_term": "Thời hạn thuê",
    "mk2.topic.move_in": "Ngày vào ở",
    "mk2.topic.ask_photos": "Xin ảnh kèm giá",
    "mk2.topic.kitchen": "Bếp riêng",
    "mk2.topic.near_beach": "Gần biển",
    "mk2.topic.furnished": "Nội thất",
    "mk2.topic.light": "Ánh sáng, cửa sổ",
    "mk2.topic.wifi": "Wifi",
    "mk2.topic.quiet": "Yên tĩnh",
    "mk2.topic.washer": "Máy giặt",
    "mk2.topic.balcony": "Ban công",
    "mk2.topic.aircon": "Điều hoà",
    "mk2.topic.pool_gym": "Hồ bơi / gym",
    "mk2.topic.workspace": "Chỗ làm việc",
    "mk2.topic.view": "View",
    "mk2.topic.pets": "Thú cưng",
    "mk2.topic.no_noise_construction": "Không gần công trình",
    "mk2.topic.utilities": "Giá điện nước",
    "mk2.topic.deposit": "Cọc",
    "mk2.topic.no_mold": "Không ẩm mốc",
    "mk2.bed.studio": "studio",
    "mk2.bed.1": "1 phòng ngủ",
    "mk2.bed.2": "2 phòng ngủ",
    "mk2.bed.3+": "3 phòng trở lên",
}


def week_label(start: str, end: str) -> str:
    """«23–29/11» cùng tháng, «30/11–6/12» khác tháng; ngày, tháng không đệm 0."""
    try:
        a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    except (TypeError, ValueError):
        return ""
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day}/{b.month}"
    return f"{a.day}/{a.month}–{b.day}/{b.month}"


def fmt_m(value: float) -> str:
    value = float(value)
    return ("%g" % value).replace(".", ",")


def fmt_n(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")


def fmt_pct1(value: float) -> str:
    # Khanh 11/12: tu 10% tro len hien so nguyen (57%), duoi 10% mot so le (5,8%), nhu mau anh 07.
    value = round(float(value), 1)
    if abs(value) >= 10:
        return str(int(value + 0.5)) if value >= 0 else str(-int(-value + 0.5))
    return f"{value:.1f}".replace(".", ",")


def render_js() -> str:
    payload = json.dumps(MARKET_TEXT, ensure_ascii=False, sort_keys=True, indent=2)
    return f"// Sinh tự động từ db/market/copy.py; không sửa tay.\nwindow.TN_MARKET_TEXT = {payload};\n"


def _main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--js", action="store_true")
    args = parser.parse_args()
    if args.js:
        target = Path(__file__).resolve().parents[2] / "webapp" / "static" / "v3" / "market-copy.js"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_js(), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
