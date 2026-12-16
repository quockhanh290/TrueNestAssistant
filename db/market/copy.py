"""Bảng câu duy nhất của Bản tin thị trường và bộ sinh bản sao JavaScript."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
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
    "mk2.week.market": "Thị trường: {ask_pct}% khách hỏi thời hạn thuê, chỉ khoảng {field_pct}% tin ghi.",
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
    "mk2.act.fields.why": "Tuần này {foreign_n} khách viết tiếng nước ngoài: {ask1}% hỏi wifi, {ask2}% hỏi yên tĩnh. Chỉ khoảng {field_pct}% tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.",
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
    "mk2.ins.lease.why": "{ask_pct}% khách nhắc thời hạn thuê, chỉ khoảng {field_pct}% tin ghi. Khách viết tiếng nước ngoài: {foreign_pct}%.",
    "mk2.ins.gap.title": "Căn {bed_label}: khách trả thấp hơn giá chào khoảng {gap} tr",
    "mk2.ins.gap.why": "Khách tìm {bed_label} chịu trả trung vị {budget_median} tr; căn hộ {bed_label} chào {supply_median} tr. Chỉ {share_ge}% khách {bed_label} có ngân sách từ {supply_median} tr.",
    "mk2.ins.area.title": "{district}: nhiều khách, ít tin",
    "mk2.ins.area.why": "Nhiều khách tìm mà ít tin, căn ở đây dễ cho thuê hơn.",
    "mk2.ins.foreign.title": "Khách nước ngoài hỏi những thứ tin đăng ít ghi",
    "mk2.ins.foreign.why": "{foreign_pct}% bài khách viết tiếng nước ngoài. Trong đó {wifi}% hỏi wifi, {quiet}% hỏi yên tĩnh, {workspace}% hỏi chỗ làm việc; chỉ khoảng {field_wifi}% tin ghi wifi.",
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

# Bản tiếng Anh Khanh duyệt 12/12 (bang-en-tinh-nang-moi-12-12.md, nhóm 1), tra THEO KHOÁ: 5 khoá cùng chữ Việt với câu
# đã duyệt khác nhưng nghĩa khác nên không tra theo câu Việt. Cùng tập khoá, cùng {chỗ trống} với MARKET_TEXT.
MARKET_TEXT_EN = {
    "mk2.screen.subtitle": "Da Nang · market data tracked by TrueNest",
    "mk2.day.title": "📊 Market yesterday: {n} tasks for your listings",
    "mk2.day.price": "• {new_n} new renters looking for {bed_area}. {title} at {price}M is above the budget of {over_pct}% of these renters: review the price",
    "mk2.day.repost": "• {new_n} new renters looking for {bed_area}: repost {title} today",
    "mk2.day.computed": "Calculated at {time} this morning.",
    "mk2.btn.todo": "See what to do",
    "mk2.week.title": "📈 Week {week}: {n} things to do",
    "mk2.week.market": "Market: {ask_pct}% of renters ask about the lease term, only about {field_pct}% of listings mention it.",
    "mk2.btn.week": "Weekly market bulletin",
    "mk2.todo.lead": "{n} things to do this week for your {listing_n} listings.",
    "mk2.todo.stamp": "Updated 07:00 this morning · only you can see this",
    "mk2.todo.foot": "Suggestions come from what renters ask and from asking prices on the market; we can't yet tell whether listings that follow them rent faster.",
    "mk2.act.price.title": "Review the price of {title} ({price}M)",
    "mk2.act.price.why": "Only {share}% of renters looking for {bed_label} in {district} have a budget of {price}M or more. {week_le}% of the {week_n} similar listings this week ask the same or less. Across all areas: at {price}M, {share_all}% of {bed_label} renters can afford it; at {lower_price}M it's {share_all_lower}%.",
    "mk2.act.price.btn": "Edit price",
    "mk2.act.threshold.title": "{title}: {new_price}M instead of {price}M reaches more renters",
    "mk2.act.threshold.why": "{new_price}M is a common budget mark for {bed_label} renters: {share_new}% have a budget of {new_price}M or more, only {share_old}% have {price}M or more. The median asking price of the {week_n} listings for {bed_area} this week is {week_median}M.",
    "mk2.act.threshold.btn": "Edit price",
    "mk2.act.fields.title": "Add {topics_label} to {listing_n} listings",
    "mk2.act.fields.why": "This week {foreign_n} renters wrote in a foreign language: {ask1}% asked about wifi, {ask2}% about quiet. Only about {field_pct}% of listings on the market mention wifi, so a listing that states it answers a common question up front.",
    "mk2.act.fields.btn": "Add details",
    "mk2.act.send.title": "Send {title} ({price}M) to your clients",
    "mk2.act.send.why": "This listing is cheaper than {cheaper_pct}% of listings for {bed_area} this week (median {week_median}M). Few renters are searching for {bed_area_with_at} on their own ({week_demand_n} posts this week), so send it to the clients you already have instead of waiting.",
    "mk2.act.send.btn": "Choose clients",
    "mk2.act.post.title": "State the deposit (in months) in the post",
    "mk2.act.post.why": "Renters mentioning the deposit rose from {prev_pct}% to {pct}% this week, more than random variation.",
    "mk2.act.post.btn": "Ready-made post",
    "mk2.sure.budget": "{n} renters with a budget, last 90 days",
    "mk2.sure.week": "{n} renter posts, week {week}",
    "mk2.sure.low": "only {n} renter posts this week: thin data",
    "mk2.card.fine": "Suggestions depend on how complete the market data is; the confidence label above shows how solid the numbers are.",
    "mk2.mk.lead": "Week {week}: {n} things worth knowing about the Da Nang rental market.",
    "mk2.ins.lease.title": "Renters ask most about the lease term, yet listings rarely mention it",
    "mk2.ins.lease.why": "{ask_pct}% of renters mention the lease term, only about {field_pct}% of listings do. Renters writing in a foreign language: {foreign_pct}%.",
    "mk2.ins.gap.title": "{bed_label} homes: renters pay about {gap}M less than asking prices",
    "mk2.ins.gap.why": "Renters looking for {bed_label} pay a median {budget_median}M; {bed_label} apartments ask {supply_median}M. Only {share_ge}% of {bed_label} renters have a budget of {supply_median}M or more.",
    "mk2.ins.area.title": "{district}: many renters, few listings",
    "mk2.ins.area.why": "More clients than listings here, so homes rent faster.",
    "mk2.ins.foreign.title": "Foreign renters ask about things listings rarely mention",
    "mk2.ins.foreign.why": "{foreign_pct}% of renter posts are in a foreign language. Of those, {wifi}% ask about wifi, {quiet}% about quiet, {workspace}% about a workspace; only about {field_wifi}% of listings mention wifi.",
    "mk2.ins.trend.title": "More renters ask about {topic}",
    "mk2.ins.trend.why": "Renters mentioning {topic} rose from {prev_pct}% to {pct}% compared with last week, more than random variation.",
    "mk2.ins.link": "→ Task {n} for your listings",
    "mk2.mk.sent": "Weekly edition · sent Monday morning {date}",
    "mk2.mk.none": "Week {week}: not enough data this week to draw anything worth knowing.",
    "mk2.mk.foot": "Source: renter posts and rental listings in Da Nang that TrueNest tracks. Renter shares are based on renter posts during the week.",
    "mk2.lk.select": "District · Bedrooms",
    "mk2.lk.chart.title": "Asking price vs what renters pay",
    "mk2.lk.supply": "Median asking price",
    "mk2.lk.demand": "Median renter budget",
    "mk2.lk.levels": "At this price, what % of renters can afford it",
    "mk2.lk.compare": "{bed_label}: compare districts",
    "mk2.lk.foot": "Renters pay: the budget in renter posts over the last 90 days, shown only when at least 30 renters gave a budget.",
    "mk2.data.fine": "Figures depend on how complete the market data is, so they may be off at times; a cell marked «few renters» doesn't have enough data to rely on.",
    "mk2.wk.title": "Weekly figures · Week {week} vs {prev_week}",
    "mk2.wk.demand": "Renters searching",
    "mk2.wk.supply": "New rental listings",
    "mk2.wk.price": "Apartment asking price (median)",
    "mk2.wk.topics": "What renters mention",
    "mk2.wk.budget": "Renter budget vs asking price",
    "mk2.wk.budget.lead": "Renters looking for {bed_label} pay a median {budget_median}M; {bed_label} apartments are asking {supply_median}M.",
    "mk2.wk.budget.demand": "Renters",
    "mk2.wk.budget.supply": "Asking price",
    "mk2.wk.budget.n": "{n} renters",
    "mk2.wk.budget.few": "{n} renters · few",
    "mk2.wk.fields": "What renters ask vs what listings mention",
    "mk2.wk.fields.ask": "Renters mention",
    "mk2.wk.fields.has": "Listings mention",
    "mk2.wk.field.lease_term": "Lease term",
    "mk2.wk.field.utilities": "Utility prices",
    "mk2.wk.field.wifi": "Wifi",
    "mk2.wk.field.pets": "Pets allowed",
    "mk2.wk.areas": "Where renters search vs where listings are",
    "mk2.wk.areas.lead": "{pct}% of renters name an area; many name more than one.",
    "mk2.wk.foot": "Asking price: apartments and studios in rental listings this week. Renters: budget stated in the post, all property types.",
    "mk2.lk.ruler.supply": "Asking {price}M",
    "mk2.lk.ruler.demand": "Renters {price}M",
    "mk2.lk.ruler.band": "Most listings ask {range}M",
    "mk2.free.title": "{n} more tasks with Premium",
    "mk2.free.body": "Premium shows every task for each listing, the weekly market bulletin and the figures.",
    "mk2.st.empty.title": "Yesterday's numbers aren't in yet",
    "mk2.st.empty.body": "Tasks update at 07:00. See the weekly edition while you wait.",
    "mk2.st.empty.btn": "See the weekly edition",
    "mk2.st.net.title": "Couldn't load the bulletin",
    "mk2.st.net.body": "Check your connection and try again.",
    "mk2.st.net.btn": "Try again",
    "mk2.st.401.title": "Session expired",
    "mk2.st.401.body": "Close the mini app and open it again from the bot to continue.",
    "mk2.topic.lease_term": "Lease term",
    "mk2.topic.move_in": "Move-in date",
    "mk2.topic.ask_photos": "Photos with price",
    "mk2.topic.kitchen": "Private kitchen",
    "mk2.topic.near_beach": "Near the beach",
    "mk2.topic.furnished": "Furnishing",
    "mk2.topic.light": "Light, windows",
    "mk2.topic.wifi": "Wifi",
    "mk2.topic.quiet": "Quiet",
    "mk2.topic.washer": "Washing machine",
    "mk2.topic.balcony": "Balcony",
    "mk2.topic.aircon": "Air conditioning",
    "mk2.topic.pool_gym": "Pool / gym",
    "mk2.topic.workspace": "Workspace",
    "mk2.topic.view": "View",
    "mk2.topic.pets": "Pets",
    "mk2.topic.no_noise_construction": "Away from construction",
    "mk2.topic.utilities": "Utility prices",
    "mk2.topic.deposit": "Deposit",
    "mk2.topic.no_mold": "No damp or mold",
    "mk2.bed.studio": "studio",
    "mk2.bed.1": "1-bedroom",
    "mk2.bed.2": "2-bedroom",
    "mk2.bed.3+": "3+ bedroom",
}

# MARKETVIZ2 13/12: câu Khanh «Duyệt nguyên văn bảng» (market-viz2-13-12/README.md mục 4) + khối Khu đổi thước
# «khách trên 100 tin» (Khanh duyệt nguyên văn qua popup 13/12: thay câu 11, 20 «Tin ở đây», 37, 38 và nhãn
# demand/supply). Giữ nguyên văn, kể cả chỗ biến thể «{tăng/giảm}», «{rose/fell}»: máy thay cả cụm trong ngoặc.
MK3_TEXT = {
    "mk3.week.label": "Tuần {week} so với tuần trước",
    "mk3.week.lead": "Khách tìm nhà {tăng/giảm} {d_pct}, tin cho thuê mới {tăng/giảm} {s_pct}.",
    "mk3.week.prev": "tuần trước {n}",
    "mk3.week.days": "{label} · 7 ngày",
    "mk3.ins.lease.lead": "Cứ 10 khách thì {ask10} người hỏi thời hạn thuê, nhưng {field10} trong 10 tin có ghi.",
    "mk3.x10.under1": "chưa tới 1",
    "mk3.ins.lease.src": "Khách nhắc {ask_pct} · tin ghi khoảng {field_pct} · {n} bài khách tuần này",
    "mk3.ins.gap.label": "Căn {bed_label}",
    "mk3.ins.gap.lead": "Khách trả khoảng {budget_median} tr, tin chào {supply_median} tr: lệch {gap} tr.",
    "mk3.ins.gap.src": "Trung vị · chỉ {share_ge} khách đủ {supply_median} tr · {n} khách ghi ngân sách",
    "mk3.ins.area.lead": "Cứ 100 tin ở {district} có {k} khách đang tìm — cao nhất thành phố.",
    "mk3.ins.area.src": "Một khách có thể nêu nhiều khu",
    "mk3.ins.foreign.label": "Khách nước ngoài",
    "mk3.ins.foreign.lead": "Cứ 10 khách nước ngoài thì {wifi10} người hỏi wifi, nhưng {field10} trong 10 tin ghi wifi.",
    "mk3.ins.foreign.src": "{foreign_pct} bài khách viết tiếng nước ngoài",
    "mk3.ins.foreign.rows": "Hỏi wifi / Hỏi yên tĩnh / Hỏi chỗ làm việc / Tin ghi wifi",
    "mk3.ins.trend.lead": "Khách nhắc tới {topic} tăng từ {prev_pct} lên {pct} trong một tuần.",
    "mk3.ins.trend.src": "Mức tăng vượt ngưỡng ngẫu nhiên",
    "mk3.ins.link": "Việc số {n}",
    "mk3.bars.ask": "Khách hỏi",
    "mk3.bars.has": "Tin có ghi",
    "mk3.area.bar": "Khách / 100 tin",
    "mk3.lk.label": "{bed_label} · {district}",
    "mk3.lk.lead": "Tin chào {supply_median} tr, khách trả {demand_median} tr: lệch {gap} tr.",
    "mk3.lk.src": "Giá chào: {n} tin, 30 ngày · khách: {k} người ghi ngân sách, 90 ngày",
    "mk3.lk.levels.label": "Đặt giá này thì bao nhiêu khách đủ tiền",
    "mk3.lk.levels.lead": "Chào {p1} tr: {x1}/10 khách đủ tiền. Chào {p2} tr: {x2}/10.",
    "mk3.lk.cmp.lead": "Rẻ nhất ở {districts}: {price} tr.",
    "mk3.lk.cmp.few": "{district}: chưa đủ 30 khách ghi ngân sách nên không hiện khách trả",
    "mk3.lk.legend": "Giá chào trung vị / Phần lớn tin / Khách trả / Phần lớn tin chào {range} tr",
    "mk3.wk.price.lead": "Giá {bed_label} {tăng/giảm} {pct}: {prev} tr lên {this} tr. {bed2} {tăng/giảm} {pct2}.",
    "mk3.wk.price.src": "{n} tin căn hộ và studio tuần này",
    "mk3.wk.price.legend": "Tuần trước / Tuần này / {bed_label}: tuần trước ít tin",
    "mk3.wk.topics.lead": "{topic} được nhắc nhiều nhất: {pct} khách.",
    "mk3.wk.topics.src": "▲ ▼ tăng, giảm vượt ngưỡng ngẫu nhiên so tuần trước",
    "mk3.wk.budget.lead": "Khách trả thấp hơn giá chào ở mọi loại phòng; lệch nhiều nhất {bed_label}: {gap} tr.",
    "mk3.wk.budget.few": "{bed_label}: chỉ {n} khách, chưa đủ để dựa vào",
    "mk3.wk.fields.lead": "Khách hỏi {topics} nhiều hơn số tin ghi từ {lo} tới {hi} lần.",
    "mk3.wk.areas.lead": "Số khách đang tìm trên mỗi 100 tin, theo khu.",
    "mk3.wk.section": "Tuần {week} so với {prev_week}",
}
MK3_TEXT_EN = {
    "mk3.week.label": "Week {week} vs the week before",
    "mk3.week.lead": "Renters searching {rose/fell} {d_pct}; new rental listings {rose/fell} {s_pct}.",
    "mk3.week.prev": "last week {n}",
    "mk3.week.days": "{label} · 7 days",
    "mk3.ins.lease.lead": "Of every 10 renters, {ask10} ask about the lease term, but {field10} in 10 listings mention it.",
    "mk3.x10.under1": "fewer than 1",
    "mk3.ins.lease.src": "Renters mention {ask_pct} · listings about {field_pct} · {n} renter posts this week",
    "mk3.ins.gap.label": "{bed_label} homes",
    "mk3.ins.gap.lead": "Renters pay about {budget_median}M, listings ask {supply_median}M: a {gap}M gap.",
    "mk3.ins.gap.src": "Medians · only {share_ge} of renters can pay {supply_median}M · {n} renters gave a budget",
    "mk3.ins.area.lead": "Every 100 listings in {district} have {k} clients looking — the highest in the city.",
    "mk3.ins.area.src": "One renter can name several areas",
    "mk3.ins.foreign.label": "Foreign renters",
    "mk3.ins.foreign.lead": "Of every 10 foreign renters, {wifi10} ask about wifi, but {field10} in 10 listings mention it.",
    "mk3.ins.foreign.src": "{foreign_pct} of renter posts are in a foreign language",
    "mk3.ins.foreign.rows": "Ask about wifi / Ask about quiet / Ask about a workspace / Listings mention wifi",
    "mk3.ins.trend.lead": "Renters mentioning {topic} rose from {prev_pct} to {pct} in one week.",
    "mk3.ins.trend.src": "More than random variation",
    "mk3.ins.link": "Task {n}",
    "mk3.bars.ask": "Renters ask",
    "mk3.bars.has": "Listings mention",
    "mk3.area.bar": "Clients / 100 listings",
    "mk3.lk.label": "{bed_label} · {district}",
    "mk3.lk.lead": "Listings ask {supply_median}M, renters pay {demand_median}M: a {gap}M gap.",
    "mk3.lk.src": "Asking: {n} listings, 30 days · renters: {k} gave a budget, 90 days",
    "mk3.lk.levels.label": "At this price, how many renters can pay",
    "mk3.lk.levels.lead": "At {p1}M: {x1}/10 renters can pay. At {p2}M: {x2}/10.",
    "mk3.lk.cmp.lead": "Cheapest in {districts}: {price}M.",
    "mk3.lk.cmp.few": "{district}: fewer than 30 renters gave a budget, so renter pay isn't shown",
    "mk3.lk.legend": "Median asking / Most listings / Renters pay / Most listings ask {range}M",
    "mk3.wk.price.lead": "{bed_label} prices {rose/fell} {pct}: {prev}M to {this}M. {bed2} {rose/fell} {pct2}.",
    "mk3.wk.price.src": "{n} apartment and studio listings this week",
    "mk3.wk.price.legend": "Last week / This week / {bed_label}: few listings last week",
    "mk3.wk.topics.lead": "{topic} comes up most: {pct} of renters.",
    "mk3.wk.topics.src": "▲ ▼ rise or fall beyond random variation vs last week",
    "mk3.wk.budget.lead": "Renters pay less than asking for every home size; the biggest gap is {bed_label}: {gap}M.",
    "mk3.wk.budget.few": "{bed_label}: only {n} renters, not enough to rely on",
    "mk3.wk.fields.lead": "Renters ask about {topics} {lo} to {hi} times more often than listings mention them.",
    "mk3.wk.areas.lead": "Clients looking per 100 listings, by area.",
    "mk3.wk.section": "Week {week} vs {prev_week}",
}
MARKET_TEXT.update(MK3_TEXT)
MARKET_TEXT_EN.update(MK3_TEXT_EN)


def fill(template: str, **values) -> str:
    """Điền {chỗ trống} bằng thay chuỗi (câu duyệt có «{tăng/giảm}» nên không dùng str.format)."""
    for name, value in values.items():
        template = template.replace("{" + name + "}", str(value))
    return template


# Mảnh ghép tiếng Anh Khanh duyệt 12/12 (nhóm 1b): quận không dấu, loại phòng, chủ đề, ngày.
DISTRICT_EN = {
    "Sơn Trà": "Son Tra", "Ngũ Hành Sơn": "Ngu Hanh Son", "Hải Châu": "Hai Chau", "Thanh Khê": "Thanh Khe",
    "Cẩm Lệ": "Cam Le", "Liên Chiểu": "Lien Chieu", "Hoà Vang": "Hoa Vang", "Hội An": "Hoi An", "Tất cả": "All",
}
TOPIC_PHRASE_VI = {"wifi": "wifi", "quiet": "độ yên tĩnh", "lease_term": "thời hạn thuê", "deposit": "số tháng cọc"}
TOPIC_PHRASE_EN = {"wifi": "wifi", "quiet": "quiet", "lease_term": "the lease term", "deposit": "the deposit (months)"}
MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def is_en(lang) -> bool:
    return lang == "en"


def text(key: str, lang: str = "vi") -> str:
    """Câu theo khoá; lang khác 'en' (kể cả None) trả đúng chữ Việt như trước."""
    return MARKET_TEXT_EN[key] if is_en(lang) else MARKET_TEXT[key]


def text_get(key: str, lang: str = "vi"):
    """Như text() nhưng khoá lạ trả None."""
    return (MARKET_TEXT_EN if is_en(lang) else MARKET_TEXT).get(key)


def district_label(name, lang: str = "vi"):
    return DISTRICT_EN.get(name, name) if is_en(lang) else name


_KIND_EN = (("Mặt bằng", "Commercial space"), ("Căn hộ", "Apartment"), ("Phòng", "Room"), ("Nhà", "House"))
_NO_INFO_VI, _NO_INFO_EN = "Căn chưa đủ thông tin", "Listing with missing details"


def listing_title(title, lang: str = "vi"):
    """ENALL 12/12: tên căn (db.listing_rules.listing_display_name, «2PN · Sơn Trà») cho thẻ tiếng Anh: loại phòng
    sang tiếng Anh («2-bed», «Room»...), quận không dấu như phần còn lại của thẻ; tên đường/toà nhà giữ nguyên
    (tên riêng). Tiếng Việt trả nguyên chữ."""
    if not is_en(lang) or not title:
        return title
    if title == _NO_INFO_VI:
        return _NO_INFO_EN
    kind, sep, place = str(title).partition(" · ")
    if not sep and not re.search(r"\d+(?:\.\d+)?PN\b", kind) and not kind.startswith(tuple(k for k, _ in _KIND_EN)):
        kind, place = "", kind
    for vi, en in _KIND_EN:
        if kind.startswith(vi):
            kind = en + kind[len(vi):]
    kind = re.sub(r"(\d+(?:\.\d+)?)PN\b", r"\1-bed", kind)
    head, comma, last = place.rpartition(", ")
    place = head + comma + district_label(last, lang) if comma else district_label(place, lang)
    return " · ".join(x for x in (kind, place) if x)


def bed_in_district(bed_label: str, district, lang: str = "vi") -> str:
    """{loại phòng} {quận} (Việt) · {bed} in {district} (Anh): dùng cho {bed_area} và {bed_area_with_at}."""
    if is_en(lang):
        return f"{bed_label} in {district_label(district, lang)}"
    return f"{bed_label} {district}"


def bed_in_district_at(bed_label: str, district, lang: str = "vi") -> str:
    if is_en(lang):
        return f"{bed_label} in {district_label(district, lang)}"
    return f"{bed_label} ở {district}"


def topics_label(topics, lang: str = "vi") -> str:
    table = TOPIC_PHRASE_EN if is_en(lang) else TOPIC_PHRASE_VI
    return (" and " if is_en(lang) else " và ").join(table[t] for t in topics)


def week_label(start: str, end: str, lang: str = "vi") -> str:
    """Việt: «23–29/11» cùng tháng, «30/11–6/12» khác tháng. Anh: «23–29 Nov», «30 Nov–6 Dec»."""
    try:
        a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    except (TypeError, ValueError):
        return ""
    if is_en(lang):
        if (a.year, a.month) == (b.year, b.month):
            return f"{a.day}–{b.day} {MONTHS_EN[b.month - 1]}"
        return f"{a.day} {MONTHS_EN[a.month - 1]}–{b.day} {MONTHS_EN[b.month - 1]}"
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day}/{b.month}"
    return f"{a.day}/{a.month}–{b.day}/{b.month}"


def day_label(day: dt.date, lang: str = "vi") -> str:
    return f"{day.day} {MONTHS_EN[day.month - 1]}" if is_en(lang) else f"{day.day}/{day.month}"


def fmt_m(value: float, lang: str = "vi") -> str:
    text_ = "%g" % float(value)
    return text_ if is_en(lang) else text_.replace(".", ",")


def fmt_n(value: int, lang: str = "vi") -> str:
    grouped = f"{int(value):,}"
    return grouped if is_en(lang) else grouped.replace(",", ".")


def fmt_pct1(value: float, lang: str = "vi") -> str:
    # Khanh 11/12 (doi lan 2, nhan thang): mot so le moi cho - 71,2% · 57,0% · 5,8% («đáng tin cậy hơn»); Anh: 71.2%.
    out = f"{float(value):.1f}"
    return out if is_en(lang) else out.replace(".", ",")


def fmt_pct_about(value: float, lang: str = "vi") -> str:
    """MKROUND 16/12 (Khanh): % «tin ghi» do AI đọc (đúng ~90%) → số nguyên, làm tròn nửa lên (< 0,5 ra 0).
    Chữ «khoảng»/«about» nằm trong câu, ngay trước số; hàm này không kèm dấu %."""
    return str(int(float(value) + 0.5))


def render_js() -> str:
    payload = json.dumps(MARKET_TEXT, ensure_ascii=False, sort_keys=True, indent=2)
    payload_en = json.dumps(MARKET_TEXT_EN, ensure_ascii=False, sort_keys=True, indent=2)
    return ("// Sinh tự động từ db/market/copy.py; không sửa tay.\n"
            f"window.TN_MARKET_TEXT = {payload};\n"
            f"window.TN_MARKET_TEXT_EN = {payload_en};\n")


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
