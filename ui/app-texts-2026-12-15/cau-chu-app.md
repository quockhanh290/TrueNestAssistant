# Toàn bộ câu chữ mini app TrueNest

Quét tự động từ mã nguồn (commit a0d17ce6 2026-12-15), 5027 mục. Dựng bằng `python3 ui/app-texts-2026-12-15/build.py`.

- **Màn**: chữ viết trong giao diện v3 (tiêu đề, nhãn, nút, trạng thái rỗng/lỗi…). Thẻ HTML đã bỏ, các mảnh chữ nối bằng « · ».
- **Máy chủ**: câu máy chủ soạn rồi gửi ra app hoặc trang công khai.
- **Bảng câu**: câu tiếng Việt app người thuê đọc qua khoá từ `renter/renter_text.py` (dùng chung với bot Ember).
- `{…}` là dữ liệu điền lúc chạy; « ⏎ » là xuống dòng. Mỗi dòng ghi `tệp:dòng` và đoạn mã ngay trước chuỗi.

## Mục lục

- [Môi giới · mini app](#môi-giới--mini-app): 2981 chữ trên màn · 70 câu máy chủ · 0 câu bảng · 37 tệp
- [Người thuê · mini app](#người-thuê--mini-app): 12 chữ trên màn · 1 câu máy chủ · 304 câu bảng · 4 tệp
- [Dùng chung · khung app, nút, ô nhập](#dùng-chung--khung-app-nút-ô-nhập): 127 chữ trên màn · 17 câu máy chủ · 0 câu bảng · 7 tệp
- [Quản trị · mini app](#quản-trị--mini-app): 1011 chữ trên màn · 16 câu máy chủ · 0 câu bảng · 10 tệp
- [Trang công khai · trang giới thiệu căn /s/, trang cá nhân /m/, kho, Premium, Điều khoản](#trang-công-khai--trang-giới-thiệu-căn-s-trang-cá-nhân-m-kho-premium-điều-khoản): 0 chữ trên màn · 488 câu máy chủ · 0 câu bảng · 11 tệp

## Môi giới · mini app


### `webapp/static/v3/market-copy.js` (110)

- **Màn** · Bổ sung  
  `market-copy.js:3 · "mk2.act.fields.btn":`
- **Màn** · Ghi {topics_label} cho {listing_n} căn  
  `market-copy.js:4 · "mk2.act.fields.title":`
- **Màn** · Tuần này {foreign_n} khách viết tiếng nước ngoài: {ask1}% hỏi wifi, {ask2}% hỏi yên tĩnh. Chỉ {field_pct}% tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.  
  `market-copy.js:5 · "mk2.act.fields.why":`
- **Màn** · Bài đăng sẵn  
  `market-copy.js:6 · "mk2.act.post.btn":`
- **Màn** · Ghi số tháng cọc ngay trong bài đăng  
  `market-copy.js:7 · "mk2.act.post.title":`
- **Màn** · Khách nhắc tới cọc tăng từ {prev_pct}% lên {pct}% tuần này, mức tăng vượt ngưỡng ngẫu nhiên.  
  `market-copy.js:8 · "mk2.act.post.why":`
- **Màn** · Sửa giá  
  `market-copy.js:9 · "mk2.act.price.btn":`
- **Màn** · Xem lại giá căn {title} ({price} tr)  
  `market-copy.js:10 · "mk2.act.price.title":`
- **Màn** · Chỉ {share}% khách tìm {bed_label} ở {district} có ngân sách từ {price} tr. {week_le}% trong {week_n} tin cùng loại tuần này chào bằng hoặc thấp hơn. Tính mọi khu: ở {price} tr có {share_all}% khách {bed_label} đủ ngân sách, hạ {lower_price} tr là {share_all_lower}%.  
  `market-copy.js:11 · "mk2.act.price.why":`
- **Màn** · Chọn khách  
  `market-copy.js:12 · "mk2.act.send.btn":`
- **Màn** · Gửi {title} ({price} tr) cho khách của bạn  
  `market-copy.js:13 · "mk2.act.send.title":`
- **Màn** · Căn rẻ hơn {cheaper_pct}% tin {bed_area} tuần này (trung vị {week_median} tr). Khách tự tìm {bed_area_with_at} ít ({week_demand_n} bài tuần này), nên gửi cho khách bạn đang có thay vì chờ.  
  `market-copy.js:14 · "mk2.act.send.why":`
- **Màn** · Sửa giá  
  `market-copy.js:15 · "mk2.act.threshold.btn":`
- **Màn** · {title}: {new_price} tr thay vì {price} tr mở thêm khách  
  `market-copy.js:16 · "mk2.act.threshold.title":`
- **Màn** · {new_price} tr là mốc khách {bed_label} hay đặt: {share_new}% khách có ngân sách từ {new_price} tr, chỉ {share_old}% từ {price} tr. Giá chào trung vị của {week_n} tin {bed_area} tuần này là {week_median} tr.  
  `market-copy.js:17 · "mk2.act.threshold.why":`
- **Màn** · 1 phòng ngủ  
  `market-copy.js:18 · "mk2.bed.1":`
- **Màn** · 2 phòng ngủ  
  `market-copy.js:19 · "mk2.bed.2":`
- **Màn** · 3 phòng trở lên  
  `market-copy.js:20 · "mk2.bed.3+":`
- **Màn** · Xem việc nên làm  
  `market-copy.js:22 · "mk2.btn.todo":`
- **Màn** · Bản tin thị trường tuần  
  `market-copy.js:23 · "mk2.btn.week":`
- **Màn** · Gợi ý phụ thuộc vào độ đầy đủ của dữ liệu thị trường; nhãn độ chắc ở trên cho biết số đủ tới đâu.  
  `market-copy.js:24 · "mk2.card.fine":`
- **Màn** · Số liệu phụ thuộc vào độ đầy đủ của dữ liệu thị trường, nên có lúc chưa sát; ô ghi «ít khách» là chưa đủ số để dựa vào.  
  `market-copy.js:25 · "mk2.data.fine":`
- **Màn** · Tính lúc {time} sáng nay.  
  `market-copy.js:26 · "mk2.day.computed":`
- **Màn** · • {new_n} khách mới tìm {bed_area}. Căn {title} {price} tr cao hơn ngân sách của {over_pct}% khách loại này: xem lại giá  
  `market-copy.js:27 · "mk2.day.price":`
- **Màn** · • {new_n} khách mới tìm {bed_area}: đăng lại bài {title} hôm nay  
  `market-copy.js:28 · "mk2.day.repost":`
- **Màn** · 📊 Thị trường hôm qua: {n} việc cho căn của bạn  
  `market-copy.js:29 · "mk2.day.title":`
- **Màn** · Premium xem đủ việc nên làm cho từng căn, bản tin thị trường tuần và số liệu.  
  `market-copy.js:30 · "mk2.free.body":`
- **Màn** · {n} việc còn lại có trong gói Premium  
  `market-copy.js:31 · "mk2.free.title":`
- **Màn** · {district}: nhiều khách, ít tin  
  `market-copy.js:32 · "mk2.ins.area.title":`
- **Màn** · {demand_pct}% khách có nêu khu nhắc tới {district}, nhưng {district} chỉ chiếm {supply_pct}% tin đăng.  
  `market-copy.js:33 · "mk2.ins.area.why":`
- **Màn** · Khách nước ngoài hỏi những thứ tin đăng ít ghi  
  `market-copy.js:34 · "mk2.ins.foreign.title":`
- **Màn** · {foreign_pct}% bài khách viết tiếng nước ngoài. Trong đó {wifi}% hỏi wifi, {quiet}% hỏi yên tĩnh, {workspace}% hỏi chỗ làm việc; chỉ {field_wifi}% tin ghi wifi.  
  `market-copy.js:35 · "mk2.ins.foreign.why":`
- **Màn** · Căn {bed_label}: khách trả thấp hơn giá chào khoảng {gap} tr  
  `market-copy.js:36 · "mk2.ins.gap.title":`
- **Màn** · Khách tìm {bed_label} chịu trả trung vị {budget_median} tr; căn hộ {bed_label} chào {supply_median} tr. Chỉ {share_ge}% khách {bed_label} có ngân sách từ {supply_median} tr.  
  `market-copy.js:37 · "mk2.ins.gap.why":`
- **Màn** · Khách hỏi thời hạn thuê nhiều nhất, tin đăng hầu như không ghi  
  `market-copy.js:38 · "mk2.ins.lease.title":`
- **Màn** · {ask_pct}% khách nhắc thời hạn thuê, chỉ {field_pct}% tin ghi. Khách viết tiếng nước ngoài: {foreign_pct}%.  
  `market-copy.js:39 · "mk2.ins.lease.why":`
- **Màn** · → Việc số {n} cho căn của bạn  
  `market-copy.js:40 · "mk2.ins.link":`
- **Màn** · Khách hỏi về {topic} nhiều hơn  
  `market-copy.js:41 · "mk2.ins.trend.title":`
- **Màn** · Khách nhắc tới {topic} tăng từ {prev_pct}% lên {pct}% so với tuần trước, mức tăng vượt ngưỡng ngẫu nhiên.  
  `market-copy.js:42 · "mk2.ins.trend.why":`
- **Màn** · Giá chào và khách chịu trả  
  `market-copy.js:43 · "mk2.lk.chart.title":`
- **Màn** · {bed_label}: so các quận  
  `market-copy.js:44 · "mk2.lk.compare":`
- **Màn** · Khách chịu trả trung vị  
  `market-copy.js:45 · "mk2.lk.demand":`
- **Màn** · Khách trả: ngân sách ghi trong bài khách tìm nhà 90 ngày qua, chỉ hiện khi có từ 30 khách ghi ngân sách.  
  `market-copy.js:46 · "mk2.lk.foot":`
- **Màn** · Đặt giá này thì bao nhiêu % khách đủ ngân sách  
  `market-copy.js:47 · "mk2.lk.levels":`
- **Màn** · Phần lớn tin chào {range} tr  
  `market-copy.js:48 · "mk2.lk.ruler.band":`
- **Màn** · Khách {price} tr  
  `market-copy.js:49 · "mk2.lk.ruler.demand":`
- **Màn** · Giá chào {price} tr  
  `market-copy.js:50 · "mk2.lk.ruler.supply":`
- **Màn** · Quận · Số phòng ngủ  
  `market-copy.js:51 · "mk2.lk.select":`
- **Màn** · Giá chào trung vị  
  `market-copy.js:52 · "mk2.lk.supply":`
- **Màn** · Nguồn: bài khách tìm nhà và tin cho thuê ở Đà Nẵng mà TrueNest theo dõi. Tỉ lệ khách tính trên bài khách đăng trong tuần.  
  `market-copy.js:53 · "mk2.mk.foot":`
- **Màn** · Tuần {week}: {n} điều đáng biết về thị trường cho thuê Đà Nẵng.  
  `market-copy.js:54 · "mk2.mk.lead":`
- **Màn** · Tuần {week}: số tuần này chưa đủ để rút ra điều đáng biết.  
  `market-copy.js:55 · "mk2.mk.none":`
- **Màn** · Bản tuần · gửi sáng Thứ Hai {date}  
  `market-copy.js:56 · "mk2.mk.sent":`
- **Màn** · Đà Nẵng · số liệu thị trường TrueNest theo dõi  
  `market-copy.js:57 · "mk2.screen.subtitle":`
- **Màn** · Đóng mini app rồi mở lại từ bot để tiếp tục.  
  `market-copy.js:58 · "mk2.st.401.body":`
- **Màn** · Phiên đã hết hạn  
  `market-copy.js:59 · "mk2.st.401.title":`
- **Màn** · Việc nên làm cập nhật lúc 07:00. Bạn xem bản tuần trong lúc chờ.  
  `market-copy.js:60 · "mk2.st.empty.body":`
- **Màn** · Xem bản tuần  
  `market-copy.js:61 · "mk2.st.empty.btn":`
- **Màn** · Số hôm qua chưa về  
  `market-copy.js:62 · "mk2.st.empty.title":`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại.  
  `market-copy.js:63 · "mk2.st.net.body":`
- **Màn** · Thử lại  
  `market-copy.js:64 · "mk2.st.net.btn":`
- **Màn** · Không tải được bản tin  
  `market-copy.js:65 · "mk2.st.net.title":`
- **Màn** · {n} khách có ngân sách, 90 ngày qua  
  `market-copy.js:66 · "mk2.sure.budget":`
- **Màn** · chỉ {n} bài khách tuần này: ít số  
  `market-copy.js:67 · "mk2.sure.low":`
- **Màn** · {n} bài khách, tuần {week}  
  `market-copy.js:68 · "mk2.sure.week":`
- **Màn** · Gợi ý suy ra từ số khách hỏi và giá chào trên thị trường; chưa đo được căn làm theo có cho thuê nhanh hơn hay không.  
  `market-copy.js:69 · "mk2.todo.foot":`
- **Màn** · {n} việc nên làm tuần này cho {listing_n} căn của bạn.  
  `market-copy.js:70 · "mk2.todo.lead":`
- **Màn** · Cập nhật 07:00 sáng nay · chỉ bạn thấy  
  `market-copy.js:71 · "mk2.todo.stamp":`
- **Màn** · Điều hoà  
  `market-copy.js:72 · "mk2.topic.aircon":`
- **Màn** · Xin ảnh kèm giá  
  `market-copy.js:73 · "mk2.topic.ask_photos":`
- **Màn** · Ban công  
  `market-copy.js:74 · "mk2.topic.balcony":`
- **Màn** · Cọc  
  `market-copy.js:75 · "mk2.topic.deposit":`
- **Màn** · Nội thất  
  `market-copy.js:76 · "mk2.topic.furnished":`
- **Màn** · Bếp riêng  
  `market-copy.js:77 · "mk2.topic.kitchen":`
- **Màn** · Thời hạn thuê  
  `market-copy.js:78 · "mk2.topic.lease_term":`
- **Màn** · Ánh sáng, cửa sổ  
  `market-copy.js:79 · "mk2.topic.light":`
- **Màn** · Ngày vào ở  
  `market-copy.js:80 · "mk2.topic.move_in":`
- **Màn** · Gần biển  
  `market-copy.js:81 · "mk2.topic.near_beach":`
- **Màn** · Không ẩm mốc  
  `market-copy.js:82 · "mk2.topic.no_mold":`
- **Màn** · Không gần công trình  
  `market-copy.js:83 · "mk2.topic.no_noise_construction":`
- **Màn** · Thú cưng  
  `market-copy.js:84 · "mk2.topic.pets":`
- **Màn** · Hồ bơi / gym  
  `market-copy.js:85 · "mk2.topic.pool_gym":`
- **Màn** · Yên tĩnh  
  `market-copy.js:86 · "mk2.topic.quiet":`
- **Màn** · Giá điện nước  
  `market-copy.js:87 · "mk2.topic.utilities":`
- **Màn** · Máy giặt  
  `market-copy.js:89 · "mk2.topic.washer":`
- **Màn** · Chỗ làm việc  
  `market-copy.js:91 · "mk2.topic.workspace":`
- **Màn** · Thị trường: {ask_pct}% khách hỏi thời hạn thuê, chỉ {field_pct}% tin ghi.  
  `market-copy.js:92 · "mk2.week.market":`
- **Màn** · 📈 Tuần {week}: {n} việc nên làm  
  `market-copy.js:93 · "mk2.week.title":`
- **Màn** · Khu khách tìm và khu có tin  
  `market-copy.js:94 · "mk2.wk.areas":`
- **Màn** · Khách nêu khu này  
  `market-copy.js:95 · "mk2.wk.areas.demand":`
- **Màn** · {pct}% khách có nêu khu; nhiều khách nêu hơn một khu.  
  `market-copy.js:96 · "mk2.wk.areas.lead":`
- **Màn** · Phần tin đăng  
  `market-copy.js:97 · "mk2.wk.areas.supply":`
- **Màn** · Khách chịu trả so với giá chào  
  `market-copy.js:98 · "mk2.wk.budget":`
- **Màn** · Khách  
  `market-copy.js:99 · "mk2.wk.budget.demand":`
- **Màn** · {n} khách · ít  
  `market-copy.js:100 · "mk2.wk.budget.few":`
- **Màn** · Khách tìm căn {bed_label} chịu trả trung vị {budget_median} triệu; căn hộ {bed_label} đang chào {supply_median} triệu.  
  `market-copy.js:101 · "mk2.wk.budget.lead":`
- **Màn** · {n} khách  
  `market-copy.js:102 · "mk2.wk.budget.n":`
- **Màn** · Giá chào  
  `market-copy.js:103 · "mk2.wk.budget.supply":`
- **Màn** · Khách tìm nhà  
  `market-copy.js:104 · "mk2.wk.demand":`
- **Màn** · Thời hạn thuê  
  `market-copy.js:105 · "mk2.wk.field.lease_term":`
- **Màn** · Cho nuôi thú cưng  
  `market-copy.js:106 · "mk2.wk.field.pets":`
- **Màn** · Giá điện nước  
  `market-copy.js:107 · "mk2.wk.field.utilities":`
- **Màn** · Khách hỏi, tin đăng có ghi không  
  `market-copy.js:109 · "mk2.wk.fields":`
- **Màn** · Khách nhắc  
  `market-copy.js:110 · "mk2.wk.fields.ask":`
- **Màn** · Tin đăng có ghi  
  `market-copy.js:111 · "mk2.wk.fields.has":`
- **Màn** · Giá chào: căn hộ và studio trên tin cho thuê trong tuần. Khách: ngân sách ghi trong bài, mọi loại nhà.  
  `market-copy.js:112 · "mk2.wk.foot":`
- **Màn** · Giá chào căn hộ (trung vị)  
  `market-copy.js:113 · "mk2.wk.price":`
- **Màn** · Tin cho thuê mới  
  `market-copy.js:114 · "mk2.wk.supply":`
- **Màn** · Số liệu tuần · Tuần {week} so với {prev_week}  
  `market-copy.js:115 · "mk2.wk.title":`
- **Màn** · Khách nhắc gì  
  `market-copy.js:116 · "mk2.wk.topics":`

### `webapp/static/v3/pages-broker-page.js` (37)

- **Màn** · Chưa tải được trang. Kiểm tra mạng rồi thử lại.  
  `pages-broker-page.js:22 · tion failure(e) { return U3.failure(e, cp('K19',`
- **Màn** · Chưa lưu được. Kiểm tra mạng rồi thử lại.  
  `pages-broker-page.js:23 · st((e && e.data && e.data.error_vi) || cp('C32',`
- **Màn** · Trang Môi giới cá nhân của tôi  
  `pages-broker-page.js:34 · return UI.msg('lock', cp('C1',`
- **Màn** · Xem gói Premium  
  `pages-broker-page.js:35 · tn" data-go="/profile/upgrade">' + esc(cp('C38',`
- **Màn** · Bộ màu  
  `pages-broker-page.js:53 ·  role="radiogroup" aria-label="' + esc(cp('C20',`
- **Màn** · Kiểu danh sách căn  
  `pages-broker-page.js:58 ·  role="radiogroup" aria-label="' + esc(cp('C21',`
- **Màn** · Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.  
  `pages-broker-page.js:69 · var h = '<p class="v3-sub">' + esc(cp('C2',`
- **Màn** · Xem như khách  
  `pages-broker-page.js:72 · ft" data-act="view">' + I.eye(16) + esc(cp('C4',`
- **Màn** · Chia sẻ link  
  `pages-broker-page.js:73 ·  data-act="share">' + I.share(16) + esc(cp('C5',`
- **Màn** · Hồ sơ  
  `pages-broker-page.js:74 · h += UI.sec(cp('C6',`
- **Màn** · Bộ màu  
  `pages-broker-page.js:87 · h += UI.sec(cp('C20',`
- **Màn** · Kiểu danh sách căn  
  `pages-broker-page.js:87 · u')) + paletteRows(d.palette) + UI.sec(cp('C21',`
- **Màn** · Hiển thị  
  `pages-broker-page.js:88 · h += UI.sec(cp('C19',`
- **Màn** · Cho Google tìm thấy trang  
  `pages-broker-page.js:91 · U3.row({ icon: 'globe', label: cp('C25',`
- **Màn** · Tắt thì chỉ người có link mới mở được  
  `pages-broker-page.js:91 · 5', 'Cho Google tìm thấy trang'), sub: cp('C26',`
- **Màn** · Dòng «Đã xác minh · N căn đã cho thuê» do TrueNest tính, không sửa tay. Chỉ đếm căn chốt qua TrueNest; chưa có căn nào thì ẩn số.  
  `pages-broker-page.js:97 · eturn h + '<p class="tn-fnote">' + esc(cp('C30',`
- **Màn** · Trang Môi giới cá nhân của tôi  
  `pages-broker-page.js:106 · App.route('/settings/kho', cp('C1', T(`
- **Màn** · Trang Môi giới cá nhân của tôi  
  `pages-broker-page.js:107 · ctx.el.innerHTML = U3.page(cp('C1', T(`
- **Màn** · trang Môi giới cá nhân  
  `pages-broker-page.js:110 · what: T(`
- **Màn** · Đang lưu…  
  `pages-broker-page.js:114 · function waiting() { if (busy) { UI.toast(T(`
- **Màn** · Đang tải ảnh lên…  
  `pages-broker-page.js:133 · busy = true; UI.toast(T(`
- **Màn** · Đã chép link trang Môi giới cá nhân.  
  `pages-broker-page.js:151 · f (ok) { PF.haptic.success(); UI.toast(cp('C31',`
- **Màn** · Không chép được, mở trang rồi chép tay link giúp em nhé.  
  `pages-broker-page.js:152 · opy. Open the page and copy the link by hand.' :`
- **Màn** · Lưu  
  `pages-broker-page.js:168 · class="tn-btn" data-act="ogdesc-save">' + esc(T(`
- **Màn** · Nhóm căn  
  `pages-broker-page.js:192 · App.route('/settings/kho/groups', cp('C23', T(`
- **Màn** · Nhóm căn  
  `pages-broker-page.js:193 · ctx.el.innerHTML = U3.page(cp('C23', T(`
- **Màn** · nhóm căn  
  `pages-broker-page.js:196 · what: T(`
- **Màn** · Lưu  
  `pages-broker-page.js:203 · n" class="tn-btn" data-act="add-save">' + esc(T(`
- **Màn** · Đang lưu…  
  `pages-broker-page.js:205 · if (creating) { UI.toast(T(`
- **Màn** · Nhóm căn  
  `pages-broker-page.js:214 · p.route('/settings/kho/groups/:id', cp('C23', T(`
- **Màn** · Nhóm căn  
  `pages-broker-page.js:216 · ctx.el.innerHTML = U3.page(cp('C23', T(`
- **Màn** · nhóm căn  
  `pages-broker-page.js:230 · }, { what: T(`
- **Màn** · Đang lưu…  
  `pages-broker-page.js:257 ·  () { return group ? { main: { text: saving ? T(`
- **Màn** · Lưu thay đổi  
  `pages-broker-page.js:257 · p ? { main: { text: saving ? T('Đang lưu…') : T(`
- **Màn** · Căn ẩn khỏi trang  
  `pages-broker-page.js:263 · App.route('/settings/kho/hidden', cp('C24', T(`
- **Màn** · Căn ẩn khỏi trang  
  `pages-broker-page.js:264 · ctx.el.innerHTML = U3.page(cp('C24', T(`
- **Màn** · căn  
  `pages-broker-page.js:279 · }, { what: T(`

### `webapp/static/v3/pages-canxem.js` (195)

- **Màn** · Bài chờ ảnh  
  `pages-canxem.js:15 · hold: { icon: 'clipboard', name:`
- **Màn** · Ảnh chờ chữ  
  `pages-canxem.js:16 · photohold: { icon: 'camera', name:`
- **Màn** · Ảnh chờ chọn bài  
  `pages-canxem.js:17 · stray: { icon: 'image', name:`
- **Màn** · Tin trùng  
  `pages-canxem.js:18 · dup: { icon: 'refresh', name:`
- **Màn** · Căn nháp  
  `pages-canxem.js:19 · draft: { icon: 'building', name:`
- **Màn** · Chờ trả lời  
  `pages-canxem.js:20 · cap: { icon: 'help', name:`
- **Màn** · Chờ trả lời  
  `pages-canxem.js:24 · cap: { icon: 'help', name:`
- **Màn** · Ảnh chờ chọn bài  
  `pages-canxem.js:26 · straypick: { icon: 'image', name:`
- **Màn** · Ảnh thêm cho căn đã lưu  
  `pages-canxem.js:27 · strayattach: { icon: 'image', name:`
- **Màn** · Nháp cũ  
  `pages-canxem.js:29 · draftold: { icon: 'building', name:`
- **Màn** · Mục này đã được xử lý hoặc hết hạn rồi ạ.  
  `pages-canxem.js:35 · gone:`
- **Màn** · Mục này không còn nữa ạ.  
  `pages-canxem.js:36 · not_found:`
- **Màn** · __ADDRESS__ đăng nhanh quá, đợi một lát rồi thử lại nhé.  
  `pages-canxem.js:37 · rate_limited:`
- **Màn** · Dán chữ mô tả trước đã ạ.  
  `pages-canxem.js:38 · empty_text:`
- **Màn** · Đoạn chữ này chưa giống tin cho thuê ạ.  
  `pages-canxem.js:39 · not_rental:`
- **Màn** · Chọn căn hoặc bài để ghép trước ạ.  
  `pages-canxem.js:40 · bad_target:`
- **Màn** · vừa xong  
  `pages-canxem.js:45 · if (min < 1) return T(`
- **Màn** · {n} phút trước  
  `pages-canxem.js:46 · if (min < 60) return T(`
- **Màn** · {n} giờ trước  
  `pages-canxem.js:47 · if (min < 1440) return T(`
- **Màn** · {n} ngày trước  
  `pages-canxem.js:48 · return T(`
- **Màn** · dưới 1 phút  
  `pages-canxem.js:52 · if (sec < 60) return T(`
- **Màn** · {n} phút  
  `pages-canxem.js:53 · if (sec < 3600) return T(`
- **Màn** · {h} giờ {m} phút  
  `pages-canxem.js:56 · return m > 0 ? T(`
- **Màn** · {h} giờ  
  `pages-canxem.js:56 · > 0 ? T('{h} giờ {m} phút', { h: h, m: m }) : T(`
- **Màn** · {n} ngày  
  `pages-canxem.js:58 · return T(`
- **Màn** · giữ đến khi xử lý  
  `pages-canxem.js:61 · if (item.expires_at == null) return T(`
- **Màn** · sắp hết hạn  
  `pages-canxem.js:63 · if (sec <= 0) return T(`
- **Màn** · còn {n} giờ  
  `pages-canxem.js:64 · if (sec < 86400) return T(`
- **Màn** · còn {n} ngày  
  `pages-canxem.js:65 · return T(`
- **Màn** · Chưa làm được, thử lại giúp em nhé.  
  `pages-canxem.js:70 · return UI.addressText(SV(vi) || ERR[code] ||`
- **Màn** · Đầy đủ  
  `pages-canxem.js:73 · furnishing: { full:`
- **Màn** · Cơ bản  
  `pages-canxem.js:73 · furnishing: { full: 'Đầy đủ', basic:`
- **Màn** · Cơ bản  
  `pages-canxem.js:73 · ing: { full: 'Đầy đủ', basic: 'Cơ bản', partial:`
- **Màn** · Không nội thất  
  `pages-canxem.js:73 · y đủ', basic: 'Cơ bản', partial: 'Cơ bản', none:`
- **Màn** · Không nội thất  
  `pages-canxem.js:73 · artial: 'Cơ bản', none: 'Không nội thất', empty:`
- **Màn** · Cho nuôi  
  `pages-canxem.js:74 · pet_policy: { allowed:`
- **Màn** · Không nuôi  
  `pages-canxem.js:74 · pet_policy: { allowed: 'Cho nuôi', not_allowed:`
- **Màn** · Thương lượng  
  `pages-canxem.js:74 · ho nuôi', not_allowed: 'Không nuôi', negotiable:`
- **Màn** · Thú nhỏ  
  `pages-canxem.js:74 · g nuôi', negotiable: 'Thương lượng', small_only:`
- **Màn** · Hỏi chủ  
  `pages-canxem.js:74 · ble: 'Thương lượng', small_only: 'Thú nhỏ', ask:`
- **Màn** · Căn hộ  
  `pages-canxem.js:75 · property_type: { apartment:`
- **Màn** · Nhà nguyên căn  
  `pages-canxem.js:75 · property_type: { apartment: 'Căn hộ', house:`
- **Màn** · Phòng  
  `pages-canxem.js:75 · ên căn', studio: 'Studio', villa: 'Villa', room:`
- **Màn** · Theo số điện  
  `pages-canxem.js:76 · electricity_unit: { per_kwh:`
- **Màn** · Giá nhà nước  
  `pages-canxem.js:76 · ty_unit: { per_kwh: 'Theo số điện', state_price:`
- **Màn** · đ/người/tháng  
  `pages-canxem.js:76 ·  điện', state_price: 'Giá nhà nước', per_person:`
- **Màn** · Đã gồm  
  `pages-canxem.js:76 · hà nước', per_person: 'đ/người/tháng', included:`
- **Màn** · Theo khối  
  `pages-canxem.js:77 · water_unit: { per_m3:`
- **Màn** · Theo số nước  
  `pages-canxem.js:77 · water_unit: { per_m3: 'Theo khối', per_kwh:`
- **Màn** · Giá nhà nước  
  `pages-canxem.js:77 · heo khối', per_kwh: 'Theo số nước', state_price:`
- **Màn** · đ/người/tháng  
  `pages-canxem.js:77 ·  nước', state_price: 'Giá nhà nước', per_person:`
- **Màn** · Đã gồm  
  `pages-canxem.js:77 · hà nước', per_person: 'đ/người/tháng', included:`
- **Màn** · Cần xem  
  `pages-canxem.js:139 · App.route('/canxem', function () { return T(`
- **Màn** · Cần xem  
  `pages-canxem.js:141 · e" data-canxem-list><h1 class="v3-h1">' + esc(T(`
- **Màn** · Hủy {n} mục "{group}"? Không hoàn tác được.  
  `pages-canxem.js:153 · PF.confirm(TN(`
- **Màn** · Đã hủy {n} mục, {m} mục chưa hủy được, thử lại giúp em ạ.  
  `pages-canxem.js:160 · if (failed) { PF.haptic.error(); UI.toast(TN(`
- **Màn** · Đã hủy {n} mục ạ.  
  `pages-canxem.js:161 · else { PF.haptic.success(); UI.toast(TN(`
- **Màn** · {n} mục bot đang giữ  
  `pages-canxem.js:172 · ar html = '<p class="tn-hint cx-sum">' + esc(TN(`
- **Màn** · Hủy cả nhóm  
  `pages-canxem.js:176 · c__n" data-cx-cancelgroup="' + k + '">' + esc(T(`
- **Màn** · danh sách Cần xem  
  `pages-canxem.js:182 · what:`
- **Màn** · Không có gì cần xem  
  `pages-canxem.js:186 · empty: UI.emptyState('clipboard', T(`
- **Màn** · Bot không đang giữ bài, ảnh hay câu hỏi nào của __ADDRESS__.  
  `pages-canxem.js:186 · oard', T('Không có gì cần xem'), UI.addressText(`
- **Màn** · tháng  
  `pages-canxem.js:200 · var UNIT = { area_m2: ' m²', deposit_months:`
- **Màn** · tháng  
  `pages-canxem.js:200 · m²', deposit_months: ' tháng', min_lease_months:`
- **Màn** · {n} tháng  
  `pages-canxem.js:205 · onths' || key === 'min_lease_months') return TN(`
- **Màn** · Ảnh chưa hiện được.  
  `pages-canxem.js:214 · h) return '<p class="dc-note">' + esc(count ? T(`
- **Màn** · Chưa có ảnh.  
  `pages-canxem.js:214 · e">' + esc(count ? T('Ảnh chưa hiện được.') : T(`
- **Màn** · {label} · ảnh {i}/{n}  
  `pages-canxem.js:216 ·  data-zoom="' + esc(u) + '" data-cap="' + esc(T(`
- **Màn** · Phóng to ảnh {n}  
  `pages-canxem.js:216 · , n: list.length })) + '" aria-label="' + esc(T(`
- **Màn** · Tin mới  
  `pages-canxem.js:225 · otorow="new"><div class="dc-ph__h"><b>' + esc(T(`
- **Màn** · {n} ảnh · {date}  
  `pages-canxem.js:225 · <span class="dc-mut">' + esc(nw.date_label ? TN(`
- **Màn** · {n} ảnh  
  `pages-canxem.js:225 · newCount, { date: dmText(nw.date_label) }) : TN(`
- **Màn** · Tin mới  
  `pages-canxem.js:225 · , newCount)) + '</span></div>' + strip('new', T(`
- **Màn** · Tin cũ  
  `pages-canxem.js:226 · otorow="old"><div class="dc-ph__h"><b>' + esc(T(`
- **Màn** · {n} ảnh · đăng {date}  
  `pages-canxem.js:226 · <span class="dc-mut">' + esc(od.date_label ? TN(`
- **Màn** · {n} ảnh  
  `pages-canxem.js:226 · oldCount, { date: dmText(od.date_label) }) : TN(`
- **Màn** · Tin cũ  
  `pages-canxem.js:226 · , oldCount)) + '</span></div>' + strip('old', T(`
- **Màn** · Tin mới giống {n} căn cũ, chọn căn để so  
  `pages-canxem.js:229 · return '<div class="dc-pick__h">' + esc(TN(`
- **Màn** · Căn cũ để so  
  `pages-canxem.js:229 · c-pick" role="radiogroup" aria-label="' + esc(T(`
- **Màn** · Chưa có giá  
  `pages-canxem.js:232 · ? (UI.fmtPrice(f.price_vnd) || f.price_vnd) : T(`
- **Màn** · Chưa có địa chỉ  
  `pages-canxem.js:233 · '<span>' + esc(f.address || f.district || T(`
- **Màn** · Tin mới  
  `pages-canxem.js:247 · -cmp__h"></div><div class="cx-cmp__h">' + esc(T(`
- **Màn** · Tin cũ  
  `pages-canxem.js:247 · ới')) + '</div><div class="cx-cmp__h">' + esc(T(`
- **Màn** · Khác nhau · {n}  
  `pages-canxem.js:250 · -sec is-diff" data-cx-group="diff"><b>' + esc(T(`
- **Màn** · Giống nhau hoặc thiếu tin · {n}  
  `pages-canxem.js:253 · lass="dc-sec" data-cx-group="same"><b>' + esc(T(`
- **Màn** · Dấu — là tin đó không ghi mục này. Chỉ mục có ở cả hai tin mà khác nhau mới tô màu.  
  `pages-canxem.js:256 · ml += '</div></div><p class="dc-note">' + esc(T(`
- **Màn** · Chữ gốc của tin mới  
  `pages-canxem.js:257 · w v3-disc" data-cx-raw="new"><summary>' + esc(T(`
- **Màn** · Chữ gốc của tin cũ  
  `pages-canxem.js:258 · w v3-disc" data-cx-raw="old"><summary>' + esc(T(`
- **Màn** · Ảnh tin mới  
  `pages-canxem.js:264 · if (!olds.length) return photoGrid(d, T(`
- **Màn** · Đóng  
  `pages-canxem.js:272 · ="dc-lb__x" data-lb-close aria-label="' + esc(T(`
- **Màn** · Chi tiết  
  `pages-canxem.js:278 · ute('/canxem/:kind/:id', function () { return T(`
- **Màn** · Phiên đã hết, mở lại app giúp em nhé.  
  `pages-canxem.js:293 · if (e && e.status === 401) { UI.toast(T(`
- **Màn** · Bài mới  
  `pages-canxem.js:327 · '<div class="tn-card cx-card"><h3>' + esc(T(`
- **Màn** · Câu hỏi này chỉ chờ trả lời trong 10 phút.  
  `pages-canxem.js:329 · '<p class="tn-hint cx-sum">' + esc(T(`
- **Màn** · Bài đã dán  
  `pages-canxem.js:331 · r = '<div class="tn-card cx-card"><h3>' + esc(T(`
- **Màn** · Ảnh đang giữ  
  `pages-canxem.js:332 · photoGrid(d, T(`
- **Màn** · {n} ảnh đang chờ cùng bài này.  
  `pages-canxem.js:333 · ass="tn-hint cx-sum">' + esc(d.photo_count ? TN(`
- **Màn** · Chưa có ảnh. Gửi ảnh vào bot để ghép thành căn.  
  `pages-canxem.js:333 · ảnh đang chờ cùng bài này.', d.photo_count) : T(`
- **Màn** · {n} ảnh đang chờ chữ mô tả  
  `pages-canxem.js:335 · inner = '<p class="cx-ask">' + esc(TN(`
- **Màn** · Ảnh đang giữ  
  `pages-canxem.js:335 ·  tả', d.photo_count)) + '</p>' + photoGrid(d, T(`
- **Màn** · Dán chữ mô tả căn vào đây  
  `pages-canxem.js:336 · cx-text maxlength="4000" placeholder="' + esc(T(`
- **Màn** · {n} ảnh  
  `pages-canxem.js:341 ·  esc(b.title || (b.block_kind === 'photos' ? TN(`
- **Màn** · Bài đã nhận  
  `pages-canxem.js:341 · === 'photos' ? TN('{n} ảnh', b.photo_count) : T(`
- **Màn** · Bot gợi ý sẵn · sau bài {gap}  
  `pages-canxem.js:344 · var hint = d.suggest ? T(`
- **Màn** · Bài gần nhất cách {gap}.  
  `pages-canxem.js:345 · & d.no_suggest_reason.nearest_gap_s != null ? T(`
- **Màn** · Chưa có bài phù hợp trong 10 phút.  
  `pages-canxem.js:345 · pText(d.no_suggest_reason.nearest_gap_s) }) : T(`
- **Màn** · Ảnh đang giữ  
  `pages-canxem.js:346 ·  + esc(hint) + '</p>' + blocks + photoGrid(d, T(`
- **Màn** · Căn  
  `pages-canxem.js:350 · "tn-row__lb">' + esc(c.label ? srv(c.label) : T(`
- **Màn** · Bài đang chờ ảnh  
  `pages-canxem.js:350 · n class="tn-row__sub">' + esc(ck === 'hold' ? T(`
- **Màn** · Căn trong danh mục  
  `pages-canxem.js:350 · + esc(ck === 'hold' ? T('Bài đang chờ ảnh') : T(`
- **Màn** · Chọn bài này  
  `pages-canxem.js:351 · k(14) + '</span><span class="sr-only">' + esc(T(`
- **Màn** · Chưa có căn hay bài nào để ghép.  
  `pages-canxem.js:352 · '</div>' : '<p class="tn-hint cx-sum">' + esc(T(`
- **Màn** · Bài mới chỉ có ảnh  
  `pages-canxem.js:353 · post:') + '"><span class="tn-row__lb">' + esc(T(`
- **Màn** · Chờ bổ sung chữ mô tả  
  `pages-canxem.js:353 · ó ảnh')) + '<span class="tn-row__sub">' + esc(T(`
- **Màn** · Tin này giống một tin đã có  
  `pages-canxem.js:358 · inner = '<p class="cx-ask">' + esc(T(`
- **Màn** · Xem tin cũ ›  
  `pages-canxem.js:359 · ata-go="/listings/' + esc(oldId) + '">' + esc(T(`
- **Màn** · Chọn trường để cập nhật ›  
  `pages-canxem.js:360 ·  '/' + encodeURIComponent(oldId) + '">' + esc(T(`
- **Màn** · Căn nháp này giống một nháp khác  
  `pages-canxem.js:363 · inner = '<p class="cx-ask">' + esc(oldDraft ? T(`
- **Màn** · Căn nháp này giống một căn đã có  
  `pages-canxem.js:363 · aft ? T('Căn nháp này giống một nháp khác') : T(`
- **Màn** · Xem căn cũ ›  
  `pages-canxem.js:365 · listings/' + esc(pickedOldId(d)) + '">' + esc(T(`
- **Màn** · Còn thiếu {n} mục trước khi lưu.  
  `pages-canxem.js:368 · v(d.title)) + '</h3><p>' + esc(miss.length ? TN(`
- **Màn** · Đủ thông tin, mở form để xác nhận.  
  `pages-canxem.js:368 · thiếu {n} mục trước khi lưu.', miss.length) : T(`
- **Màn** · Ảnh của căn  
  `pages-canxem.js:368 · để xác nhận.')) + '</p></div>' + photoGrid(d, T(`
- **Màn** · mục này  
  `pages-canxem.js:405 · what:`
- **Màn** · Mục này đã được xử lý hoặc hết hạn rồi ạ.  
  `pages-canxem.js:405 · what: 'mục này', notFound: T(`
- **Màn** · Khác căn  
  `pages-canxem.js:414 · secondary: { text: T(data.published ?`
- **Màn** · Giữ riêng  
  `pages-canxem.js:414 · xt: T(data.published ? 'Khác căn' : (intoDraft ?`
- **Màn** · Giữ làm căn mới  
  `pages-canxem.js:414 · lished ? 'Khác căn' : (intoDraft ? 'Giữ riêng' :`
- **Màn** · Cùng căn  
  `pages-canxem.js:416 · main: { text: T(data.published ?`
- **Màn** · Gộp vào nháp kia  
  `pages-canxem.js:416 · xt: T(data.published ? 'Cùng căn' : (intoDraft ?`
- **Màn** · Cập nhật căn cũ  
  `pages-canxem.js:416 · ? 'Cùng căn' : (intoDraft ? 'Gộp vào nháp kia' :`
- **Màn** · Có {n} mục khác nhau, em để __ADDRESS__ chọn Đổi hay Giữ.  
  `pages-canxem.js:419 · es && res.conflicts) UI.toast(UI.addressText(TN(`
- **Màn** · Xóa nháp  
  `pages-canxem.js:426 · secondary: { text: T(`
- **Màn** · Xóa căn nháp này? Không hoàn tác được.  
  `pages-canxem.js:426 · ue, loading: busy, onClick: function () { ask(T(`
- **Màn** · Đã xóa nháp ạ.  
  `pages-canxem.js:426 · áp này? Không hoàn tác được.'), 'delete', {}, T(`
- **Màn** · Mở form xác nhận  
  `pages-canxem.js:427 · main: { text: T(`
- **Màn** · Giữ như cũ, không lưu bài mới  
  `pages-canxem.js:430 · secondary: { text: T(`
- **Màn** · Đã giữ như cũ ạ.  
  `pages-canxem.js:430 · busy, onClick: function () { run('capno', {}, T(`
- **Màn** · Bỏ bài cũ, giữ bài mới  
  `pages-canxem.js:431 · main: { text: T(`
- **Màn** · Đã giữ bài mới ạ.  
  `pages-canxem.js:431 · usy, onClick: function () { run('capyes', {}, T(`
- **Màn** · Hủy bài này  
  `pages-canxem.js:434 · secondary: { text: T(`
- **Màn** · Hủy bài này? Bot sẽ bỏ bài đang giữ.  
  `pages-canxem.js:434 · ue, loading: busy, onClick: function () { ask(T(`
- **Màn** · Đã hủy bài ạ.  
  `pages-canxem.js:434 · này? Bot sẽ bỏ bài đang giữ.'), 'cancel', {}, T(`
- **Màn** · Ghép thành căn  
  `pages-canxem.js:435 · main: { text: T(`
- **Màn** · Hủy ảnh  
  `pages-canxem.js:439 · secondary: { text: T(`
- **Màn** · Hủy các ảnh đang chờ? Không hoàn tác được.  
  `pages-canxem.js:439 · ue, loading: busy, onClick: function () { ask(T(`
- **Màn** · Đã hủy ảnh ạ.  
  `pages-canxem.js:439 · ng chờ? Không hoàn tác được.'), 'cancel', {}, T(`
- **Màn** · Dán chữ mô tả  
  `pages-canxem.js:440 · main: { text: T(`
- **Màn** · Ghép vào bài  
  `pages-canxem.js:445 · main: { text: T(`
- **Màn** · Vẫn tạo tin mới  
  `pages-canxem.js:450 · secondary: { text: T(`
- **Màn** · Giữ tin này làm tin mới, không gộp vào tin cũ?  
  `pages-canxem.js:450 · '), loading: busy, onClick: function () { ask(T(`
- **Màn** · Cập nhật căn cũ  
  `pages-canxem.js:451 · main: { text: T(`
- **Màn** · có  
  `pages-canxem.js:468 · if (typeof value === 'boolean') return value ?`
- **Màn** · không  
  `pages-canxem.js:468 · ypeof value === 'boolean') return value ? 'có' :`
- **Màn** · Cập nhật  
  `pages-canxem.js:487 · if (n > 0) return { text:`
- **Màn** · trường  
  `pages-canxem.js:487 · if (n > 0) return { text: 'Cập nhật ' + n +`
- **Màn** · Chỉ thêm ảnh và ô trống  
  `pages-canxem.js:488 · if (ch > 0 && fill && ph) return { text:`
- **Màn** · Thêm  
  `pages-canxem.js:489 · if (ph > 0) return { text:`
- **Màn** · ảnh  
  `pages-canxem.js:489 · if (ph > 0) return { text: 'Thêm ' + ph +`
- **Màn** · Điền  
  `pages-canxem.js:490 · if (fill > 0) return { text:`
- **Màn** · ô trống  
  `pages-canxem.js:490 · if (fill > 0) return { text: 'Điền ' + fill +`
- **Màn** · Giữ nguyên căn cũ  
  `pages-canxem.js:491 · return ch > 0 ? { text:`
- **Màn** · Không có gì để cập nhật  
  `pages-canxem.js:491 ·  'Giữ nguyên căn cũ', disabled: true } : { text:`
- **Màn** · Cập nhật căn cũ  
  `pages-canxem.js:495 · var html =`
- **Màn** · Căn vừa nhập trùng căn đã có.  
  `pages-canxem.js:496 · '<p class="du-hint">' + (src.mode === 'form' ?`
- **Màn** · Tin mới trùng căn đã có.  
  `pages-canxem.js:496 · e === 'form' ? 'Căn vừa nhập trùng căn đã có.' :`
- **Màn** · Bỏ chọn trường nào muốn giữ giá trị cũ.  
  `pages-canxem.js:496 · rùng căn đã có.' : 'Tin mới trùng căn đã có.') +`
- **Màn** · Căn đã có  
  `pages-canxem.js:497 · v class="du-old__t"><strong>' + esc(old.title ||`
- **Màn** · Tin cũ đăng  
  `pages-canxem.js:498 · esc([old.date_label ?`
- **Màn** · Tin cũ  
  `pages-canxem.js:498 · d.date_label ? 'Tin cũ đăng ' + old.date_label :`
- **Màn** · ảnh  
  `pages-canxem.js:498 · cũ', old.photo_count != null ? old.photo_count +`
- **Màn** · Khác nhau  
  `pages-canxem.js:501 · html +=`
- **Màn** · được chọn  
  `pages-canxem.js:501 · ác nhau · ' + sel.length + '/' + change.length +`
- **Màn** · Bỏ chọn hết  
  `pages-canxem.js:502 · on" tabindex="0" data-dupu-all>' + (sel.length ?`
- **Màn** · Chọn hết  
  `pages-canxem.js:502 ·  data-dupu-all>' + (sel.length ? 'Bỏ chọn hết' :`
- **Màn** · Cũ  
  `pages-canxem.js:506 · ?`
- **Màn** · Mới  
  `pages-canxem.js:506 · pan class="du-o">' + esc(dupValue(key, c.old)) +`
- **Màn** · giữ giá cũ  
  `pages-canxem.js:507 · pan class="du-n">' + esc(dupValue(key, c.new)) +`
- **Màn** · Sẽ tự thêm  
  `pages-canxem.js:516 · html +=`
- **Màn** · được chọn  
  `pages-canxem.js:516 · "fill"><span>Sẽ tự thêm · ' + on + '/' + total +`
- **Màn** · Bỏ chọn hết  
  `pages-canxem.js:517 · utton" tabindex="0" data-dupu-fill-all>' + (on ?`
- **Màn** · Chọn hết  
  `pages-canxem.js:517 · "0" data-dupu-fill-all>' + (on ? 'Bỏ chọn hết' :`
- **Màn** · trống · →  
  `pages-canxem.js:525`
- **Màn** · để trống  
  `pages-canxem.js:525 · ass="du-n">' + esc(dupValue(f.field, f.value)) +`
- **Màn** · ảnh mới  
  `pages-canxem.js:530 · var count = '<strong>' + (ph ? '+' + ph +`
- **Màn** · Không có ảnh mới  
  `pages-canxem.js:530 · unt = '<strong>' + (ph ? '+' + ph + ' ảnh mới' :`
- **Màn** · ảnh trùng đã bỏ  
  `pages-canxem.js:531 · (pv.photos_dup ? '<span>' + pv.photos_dup +`
- **Màn** · Mới · <img src="  
  `pages-canxem.js:533 · return`
- **Màn** · Tin mới không có gì khác tin cũ.  
  `pages-canxem.js:539 · if (!change.length && addN === 0 && !ph) html +=`
- **Màn** · Không có trường nào khác nhau, chỉ có phần mới được thêm vào căn cũ.  
  `pages-canxem.js:540 · else if (!change.length) html +=`
- **Màn** · Còn trống  
  `pages-canxem.js:545`
- **Màn** · Đã thuê  
  `pages-canxem.js:546`
- **Màn** · Bỏ tin mới, giữ căn cũ  
  `pages-canxem.js:548 · html +=`
- **Màn** · Căn này vẫn còn trống phải không ạ?  
  `pages-canxem.js:553 · var STILL_FREE_Q =`
- **Màn** · Căn đã có  
  `pages-canxem.js:562 · old: { id: cand.id, title: cand.name ||`

### `webapp/static/v3/pages-clients.js` (100)

- **Màn** · (chưa rõ)  
  `pages-clients.js:21 · if (EN_ && t ===`
- **Màn** · (chưa rõ)  
  `pages-clients.js:21 · if (EN_ && t === '(chưa rõ)') return T(`
- **Màn** · Đặt lịch qua trang giới thiệu căn · {home}  
  `pages-clients.js:28 · king') return clean(c.source_listing_title) ? T(`
- **Màn** · Đặt lịch qua trang giới thiệu căn  
  `pages-clients.js:28 ·  {home}', { home: c.source_listing_title }) : T(`
- **Màn** · Chưa có nhu cầu  
  `pages-clients.js:29 · return c.needs_requirements ? T(`
- **Màn** · Có nhu cầu riêng  
  `pages-clients.js:29 · c.needs_requirements ? T('Chưa có nhu cầu') : T(`
- **Màn** · hẹn xem {when}  
  `pages-clients.js:35 · hone), vw = Number(c.next_viewing) > nowSec ? T(`
- **Màn** · Gấp  
  `pages-clients.js:41 · side: (c.urgency === 'urgent' ? UI.pill(T(`
- **Màn** · Khách  
  `pages-clients.js:45 · App.route('/clients', function () { return TK(`
- **Màn** · Quản lý khách  
  `pages-clients.js:45 · ute('/clients', function () { return TK('Khách',`
- **Màn** · Khách  
  `pages-clients.js:47 · page v3-clients"><h1 class="sr-only">' + esc(TK(`
- **Màn** · Quản lý khách  
  `pages-clients.js:47 · clients"><h1 class="sr-only">' + esc(TK('Khách',`
- **Màn** · Quản lý khách  
  `pages-clients.js:47 · 'Khách', 'Quản lý khách')) + '</h1>' + UI.sec(T(`
- **Màn** · Giao dịch và hoa hồng  
  `pages-clients.js:48 · U3.row({ to: '/deals', icon: 'card', label: T(`
- **Màn** · Mẫu tin nhắn  
  `pages-clients.js:49 · { to: '/tools/templates', icon: 'doc', label: T(`
- **Màn** · Yêu cầu đang tìm  
  `pages-clients.js:50 · U3.row({ to: '/xbroker', icon: 'link', label: T(`
- **Màn** · Khách  
  `pages-clients.js:63 · U3.tile({ icon: 'users', acc: 'blue', label: TK(`
- **Màn** · Quản lý khách  
  `pages-clients.js:63 · { icon: 'users', acc: 'blue', label: TK('Khách',`
- **Màn** · đang theo dõi  
  `pages-clients.js:63 · h', 'Quản lý khách'), value: cs.length, hint: T(`
- **Màn** · Khách gấp  
  `pages-clients.js:64 · U3.tile({ icon: 'alert', acc: 'red', label: T(`
- **Màn** · cần liên hệ sớm  
  `pages-clients.js:64 · T('Khách gấp'), value: urgent, hint: urgent ? T(`
- **Màn** · không có khách gấp  
  `pages-clients.js:64 · urgent, hint: urgent ? T('cần liên hệ sớm') : T(`
- **Màn** · {n} khách  
  `pages-clients.js:65 · unt" style="flex-wrap:wrap"><span><b>' + esc(TN(`
- **Màn** · {n} có lịch xem  
  `pages-clients.js:65 ·  cs.length)) + '</b>' + (booked ? ' · ' + esc(T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-clients.js:68 · pan>' + goLink('/deals/new', I.plus(16) + esc(T(`
- **Màn** · Thêm khách  
  `pages-clients.js:69 · n>' + goLink('/clients/new', I.plus(16) + esc(T(`
- **Màn** · Chưa có khách nào đang theo dõi.  
  `pages-clients.js:71 · : '<div class="tn-card">' + UI.note('users', T(`
- **Màn** · Đã đóng (hủy / đã thuê)  
  `pages-clients.js:72 · if (closedCs.length) h += UI.sec(T(`
- **Màn** · danh sách khách  
  `pages-clients.js:76 · what:`
- **Màn** · danh sách khách  
  `pages-clients.js:76 · lientSkeleton(6, true), errorHtml: U3.loadError(`
- **Màn** · Chưa có khách nào  
  `pages-clients.js:77 · empty: UI.emptyState('users', T(`
- **Màn** · Thêm khách đầu tiên bằng cách gửi yêu cầu của khách cho bot.  
  `pages-clients.js:77 · I.emptyState('users', T('Chưa có khách nào'), T(`
- **Màn** · Thêm khách  
  `pages-clients.js:77 · t.'), goLink('/clients/new', I.plus(16) + esc(T(`
- **Màn** · Căn hộ  
  `pages-clients.js:83 · var PTYPE = { apartment:`
- **Màn** · Nhà phố  
  `pages-clients.js:83 ·  { apartment: 'Căn hộ', studio: 'Studio', house:`
- **Màn** · Biệt thự  
  `pages-clients.js:83 ·  hộ', studio: 'Studio', house: 'Nhà phố', villa:`
- **Màn** · Phòng trọ  
  `pages-clients.js:83 · dio', house: 'Nhà phố', villa: 'Biệt thự', room:`
- **Màn** · Tiếng Việt  
  `pages-clients.js:84 · var LANG = { vi:`
- **Màn** · khoảng  
  `pages-clients.js:92 · if (hi) return (c.budget_approx ? (en ? '~' :`
- **Màn** · Nhận xét chung: {text}  
  `pages-clients.js:103 · if (!ids.length && map._all) out.push(T(`
- **Màn** · Căn đã xem  
  `pages-clients.js:104 · (id, i) { if (map[id]) out.push((titles[i] || T(`
- **Màn** · Khách  
  `pages-clients.js:119 ·  v3-detail v3-cd"><h1 class="sr-only">' + esc(T(`
- **Màn** · Ngân sách / tháng  
  `pages-clients.js:130 · ['budget', 'wallet', T(`
- **Màn** · Phòng ngủ  
  `pages-clients.js:131 · ['bedrooms', 'bed', T(`
- **Màn** · Loại nhà  
  `pages-clients.js:132 · ['property_type', 'building', T(`
- **Màn** · Khu vực  
  `pages-clients.js:133 · ['district', 'pin', T(`
- **Màn** · Dọn vào  
  `pages-clients.js:134 · ['move_in', 'calendar', T(`
- **Màn** · Thú cưng  
  `pages-clients.js:135 · ['pets', 'paw', T(`
- **Màn** · Có  
  `pages-clients.js:135 · ets', 'paw', T('Thú cưng'), c.pets === true ? T(`
- **Màn** · Không  
  `pages-clients.js:135 · .pets === true ? T('Có') : c.pets === false ? T(`
- **Màn** · Hợp đồng  
  `pages-clients.js:136 · ['lease', 'clock', T(`
- **Màn** · {n} tháng  
  `pages-clients.js:136 · e', 'clock', T('Hợp đồng'), c.lease_months ? TN(`
- **Màn** · Cần thêm  
  `pages-clients.js:137 · ['wants', 'target', T(`
- **Màn** · Ngôn ngữ  
  `pages-clients.js:138 · ['language', 'globe', T(`
- **Màn** · Liên hệ khác  
  `pages-clients.js:140 · ['contacts', 'send', T(`
- **Màn** · Tòa ưu tiên  
  `pages-clients.js:141 · ['preferred', 'building', T(`
- **Màn** · Không nhận  
  `pages-clients.js:142 · ['excluded', 'close', T(`
- **Màn** · Khách  
  `pages-clients.js:144 · v class="v3-idc__top">' + UI.avatar(c.name || T(`
- **Màn** · Khách  
  `pages-clients.js:145 · '<h1 class="v3-h1">' + esc(c.name || T(`
- **Màn** · Gấp  
  `pages-clients.js:145 · ntPill(c) + (c.urgency === 'urgent' ? UI.pill(T(`
- **Màn** · Gọi  
  `pages-clients.js:148 · ="' + esc(c.phone) + '">' + I.phone(16) + esc(T(`
- **Màn** · Chưa có số điện thoại  
  `pages-clients.js:149 · __tel--none">' + I.phone(16) + '<span>' + esc(T(`
- **Màn** · Khách mới đặt lịch xem, chưa có nhu cầu. Thêm nhu cầu để tìm căn hợp và đăng tìm liên môi giới.  
  `pages-clients.js:157 · '<p class="tn-hint">' + esc(T(`
- **Màn** · Thêm nhu cầu  
  `pages-clients.js:158 · eURIComponent(id) + '/edit', I.plus(16) + esc(T(`
- **Màn** · Căn tương tự căn khách đã đặt  
  `pages-clients.js:160 · if (sim.length && U3.matchRow) h += UI.sec(T(`
- **Màn** · Chọn để gửi thêm  
  `pages-clients.js:162 · + esc(c.source_listing_id || '') + '">' + esc(T(`
- **Màn** · Đang tìm liên môi giới · Xem đề xuất  
  `pages-clients.js:165 · .open_request_id)) + '">' + I.check(16) + esc(T(`
- **Màn** · Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.  
  `pages-clients.js:166 · : '<p class="tn-hint">' + esc(T(`
- **Màn** · Đăng tìm liên môi giới  
  `pages-clients.js:166 · tn-btn--wide" data-xpost>' + I.send(16) + esc(T(`
- **Màn** · Khách này đã hủy  
  `pages-clients.js:167 · t(20) + '<div class="tn-banner__t"><b>' + esc(T(`
- **Màn** · Bấm Mở lại khách trước rồi mới đặt lịch xem, ghi giao dịch hay gửi căn.  
  `pages-clients.js:167 · ' + esc(T('Khách này đã hủy')) + '</b>' + esc(T(`
- **Màn** · Ghi chú  
  `pages-clients.js:170 · h += UI.sec(T(`
- **Màn** · Lịch xem  
  `pages-clients.js:173 · s="v3-num">' + vs.length + '</b><span>' + esc(T(`
- **Màn** · Căn đã gửi  
  `pages-clients.js:174 ·  class="v3-num">' + sent + '</b><span>' + esc(T(`
- **Màn** · Căn đã xem  
  `pages-clients.js:175 ·  class="v3-num">' + seen + '</b><span>' + esc(T(`
- **Màn** · Lịch xem  
  `pages-clients.js:176 · h += UI.sec(T(`
- **Màn** · Chưa có lịch xem nào với khách này.  
  `pages-clients.js:177 · '<div class="tn-card">' + UI.note('calendar', T(`
- **Màn** · {n} căn  
  `pages-clients.js:180 · var label = titles[0] || (nl ? TN(`
- **Màn** · Buổi xem  
  `pages-clients.js:180 · abel = titles[0] || (nl ? TN('{n} căn', nl) : T(`
- **Màn** · +{n} căn khác  
  `pages-clients.js:181 · var sub = [titles.length > 1 ? T(`
- **Màn** · Mẫu tin nhắn  
  `pages-clients.js:186 · ({ btn: 'data-act="tpl"', icon: 'doc', label: T(`
- **Màn** · Điền sẵn tên khách và căn khách xem  
  `pages-clients.js:186 · , icon: 'doc', label: T('Mẫu tin nhắn'), sub: T(`
- **Màn** · Sửa thông tin khách  
  `pages-clients.js:187 · mponent(id) + '/edit', icon: 'pencil', label: T(`
- **Màn** · Thêm ghi chú  
  `pages-clients.js:188 · { btn: 'data-act="note"', icon: 'doc', label: T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-clients.js:189 · tn: 'data-act="deal"', icon: 'wallet', label: T(`
- **Màn** · Hủy khách  
  `pages-clients.js:192 · cancel"', icon: 'close', danger: true, label: T(`
- **Màn** · Chuyển khách sang Đã hủy, vẫn xem lại được  
  `pages-clients.js:192 · e', danger: true, label: T('Hủy khách'), sub: T(`
- **Màn** · Thao tác  
  `pages-clients.js:193 · h += UI.sec(T(`
- **Màn** · thông tin khách  
  `pages-clients.js:196 · what:`
- **Màn** · thông tin khách  
  `pages-clients.js:196 · eton: detailSkeleton(), errorHtml: U3.loadError(`
- **Màn** · Đã đăng tìm liên môi giới  
  `pages-clients.js:205 · s && res.message_vi && SV(res.message_vi)) || T(`
- **Màn** · Cần nâng cấp gói  
  `pages-clients.js:208 · if (UI.isTier(er)) { UI.sheet(T(`
- **Màn** · Đã thêm ghi chú  
  `pages-clients.js:218 · note') F.noteSheet(id, function () { UI.toast(T(`
- **Màn** · Đã mở lại khách  
  `pages-clients.js:228 · pening = false; PF.haptic.success(); UI.toast(T(`
- **Màn** · Khách này không ở trạng thái đã hủy.  
  `pages-clients.js:232 · if (e.code === 'not_cancelled') { UI.toast(T(`
- **Màn** · Hủy khách này? Khách chuyển sang Đã hủy, em vẫn giữ hồ sơ để __ADDRESS__ xem lại.  
  `pages-clients.js:238 · PF.confirm(UI.addressText(T(`
- **Màn** · Đã hủy khách  
  `pages-clients.js:242 · elling = false; PF.haptic.success(); UI.toast(T(`
- **Màn** · Mở lại khách  
  `pages-clients.js:252 · if (loaded && closed) return { main: { text: T(`
- **Màn** · Gửi căn  
  `pages-clients.js:253 · return loaded ? { main: { text: T(`
- **Màn** · Đặt lịch xem  
  `pages-clients.js:254 · secondary: { text: TK(`

### `webapp/static/v3/pages-credit.js` (43)

- **Màn** · Nạp credit quảng cáo: 1 credit = quảng cáo 1 căn tới 1 khách đang chờ = {gia} ₫. Credit không hết hạn.  
  `pages-credit.js:13 · intro: T(`
- **Màn** · Chuyển khoản tới  
  `pages-credit.js:14 · transfer: T(`
- **Màn** · Chọn ảnh chuyển khoản  
  `pages-credit.js:15 · pick: T(`
- **Màn** · Chỉ 1 ảnh chụp màn hình giao dịch.  
  `pages-credit.js:16 · pickSub: T(`
- **Màn** · Gửi ảnh chuyển khoản  
  `pages-credit.js:17 · send: T(`
- **Màn** · Đã gửi ảnh chuyển khoản, chờ duyệt  
  `pages-credit.js:18 · wait: T(`
- **Màn** · Chưa mở nạp credit  
  `pages-credit.js:19 · closed: T(`
- **Màn** · Hiện TrueNest chưa mở quảng cáo căn ạ.  
  `pages-credit.js:20 · closedBody: T(`
- **Màn** · Đang tải  
  `pages-credit.js:32 · v3-pay__sk" role="status" aria-label="' + esc(T(`
- **Màn** · Phiên đã hết hạn  
  `pages-credit.js:39 · e && e.status === 401) return center(IC.lock, T(`
- **Màn** · Đóng app rồi mở lại từ Telegram để tiếp tục.  
  `pages-credit.js:39 · return center(IC.lock, T('Phiên đã hết hạn'), T(`
- **Màn** · credit quảng cáo  
  `pages-credit.js:40 · tatus !== 408) return U3.fix(UI.errorState(e, T(`
- **Màn** · Không tải được  
  `pages-credit.js:41 · return center(IC.wifi, T(`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại.  
  `pages-credit.js:41 · return center(IC.wifi, T('Không tải được'), T(`
- **Màn** · Thử lại  
  `pages-credit.js:41 · ass="tn-btn v3-pay__retry" data-retry>' + esc(T(`
- **Màn** · Nạp credit quảng cáo  
  `pages-credit.js:44 · App.route('/credit', T(`
- **Màn** · Chép  
  `pages-credit.js:53 · ta-copy="' + esc(copy) + '">' + IC.copy + esc(T(`
- **Màn** · Thông tin chuyển khoản chưa cấu hình. Liên hệ admin để nhận số tài khoản.  
  `pages-credit.js:57 · d) inner = '<div class="v3-pay__miss">' + esc(T(`
- **Màn** · Ngân hàng  
  `pages-credit.js:58 · class="v3-pay__bank">' + (t.account_no ? line(T(`
- **Màn** · Số tài khoản  
  `pages-credit.js:58 · ine(T('Ngân hàng'), t.bank, false, '') + line(T(`
- **Màn** · Chủ tài khoản  
  `pages-credit.js:58 · n'), t.account_no, true, t.account_no) + line(T(`
- **Màn** · Chuyển khoản  
  `pages-credit.js:58 · 'Chủ tài khoản'), t.holder, false, '') : line(T(`
- **Màn** · Nội dung  
  `pages-credit.js:58 · uyển khoản'), t.bank_text, false, '')) + line(T(`
- **Màn** · Chọn số credit  
  `pages-credit.js:62 · return '<div class="v3-pay__gh">' + esc(T(`
- **Màn** · {n} căn  
  `pages-credit.js:64 ·  '</b><span class="v3-credit__homes">' + esc(TN(`
- **Màn** · ảnh chuyển khoản  
  `pages-credit.js:69 · iv class="v3-pay__pb"><b>' + esc(file.name || T(`
- **Màn** · 1 ảnh · {amount} ₫  
  `pages-credit.js:69 · | T('ảnh chuyển khoản')) + '</b><span>' + esc(T(`
- **Màn** · Đổi ảnh  
  `pages-credit.js:69 · tn tn-btn--soft tn-btn--sm" data-pick>' + esc(T(`
- **Màn** · Chờ duyệt  
  `pages-credit.js:72 · -pay__sub"><span class="v3-pay__pill">' + esc(T(`
- **Màn** · Đã gửi ảnh chuyển khoản  
  `pages-credit.js:73 · pan class="v3-pay__n">1</span><div><b>' + esc(T(`
- **Màn** · Chờ bên em duyệt  
  `pages-credit.js:74 · pan class="v3-pay__n">2</span><div><b>' + esc(T(`
- **Màn** · Duyệt xong em nhắn __ADDRESS__ ngay trong bot.  
  `pages-credit.js:74 · (T('Chờ bên em duyệt')) + '</b><span>' + esc(AT(`
- **Màn** · Credit được cộng  
  `pages-credit.js:75 · pan class="v3-pay__n">3</span><div><b>' + esc(T(`
- **Màn** · Số dư hiện ở Hồ sơ, dòng Credit quảng cáo.  
  `pages-credit.js:75 · c(T('Credit được cộng')) + '</b><span>' + esc(T(`
- **Màn** · Trong lúc chờ duyệt, __ADDRESS__ vẫn quảng cáo căn bằng số dư hiện có.  
  `pages-credit.js:76 · '<div class="v3-pay__hint"><span>' + esc(AT(`
- **Màn** · Về trang chính  
  `pages-credit.js:81 · -btn--soft v3-credit__home" data-home>' + esc(T(`
- **Màn** · Nạp credit quảng cáo  
  `pages-credit.js:82 · return '<h1 class="sr-only">' + esc(T(`
- **Màn** · Chưa gửi được ảnh, thử lại giúp em.  
  `pages-credit.js:93 · UI.toast(T((e && e.message) ||`
- **Màn** · Đã chép  
  `pages-credit.js:101 · ok) { if (ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Không chép được, __ADDRESS__ giữ lâu vào số để chép tay nhé.  
  `pages-credit.js:101 · hép')); } else { PF.haptic.error(); UI.toast(AT(`
- **Màn** · credit quảng cáo  
  `pages-credit.js:109 · }, { what: T(`
- **Màn** · Về trang chính  
  `pages-credit.js:114 · (sent || data.pending) return { main: { text: T(`
- **Màn** · Đang gửi ảnh…  
  `pages-credit.js:116 · return { main: { text: busy ? T(`

### `webapp/static/v3/pages-deals.js` (74)

- **Màn** · chưa có ngày chốt  
  `pages-deals.js:15 · mber(ts)) || ts === null || ts === '') return T(`
- **Màn** · Đã trả phí giới thiệu, TrueNest đã xác nhận  
  `pages-deals.js:21 · if (d.paid) return { done: true, text: T(`
- **Màn** · Chờ admin duyệt · đã gửi ảnh hóa đơn  
  `pages-deals.js:22 ·  (d.bill_pending) return { done: false, text: T(`
- **Màn** · Phí giới thiệu được miễn trong giai đoạn thử nghiệm  
  `pages-deals.js:23 · nd === undefined) return { done: false, text: T(`
- **Màn** · Không có phí giới thiệu phải trả  
  `pages-deals.js:25 · orm_fee_vnd) <= 0) return { done: true, text: T(`
- **Màn** · Không có phí giới thiệu phải trả  
  `pages-deals.js:26 · ee_owed_vnd) <= 0) return { done: true, text: T(`
- **Màn** · Chưa trả phí giới thiệu · gửi ảnh chứng từ chuyển khoản cho bot  
  `pages-deals.js:27 · return { done: false, text: T(`
- **Màn** · Các mốc giao dịch  
  `pages-deals.js:35 · tn-card v3-dsteps v3-gap" aria-label="' + esc(T(`
- **Màn** · Chốt thuê  
  `pages-deals.js:36 · stepHtml('closed', true, T(`
- **Màn** · {date} · hoa hồng {amount}  
  `pages-deals.js:36 · closed', true, T('Chốt thuê'), hasAmount(d) ? T(`
- **Màn** · Phí giới thiệu  
  `pages-deals.js:37 · stepHtml('fee', fee.done, T(`
- **Màn** · Giao dịch  
  `pages-deals.js:48 · deURIComponent(d.id), name: d.client_name || TK(`
- **Màn** · Đã trả phí  
  `pages-deals.js:49 · ' + (feeLabel && !noFee(d) ? UI.pill(d.paid ? T(`
- **Màn** · Chờ phí  
  `pages-deals.js:49 · noFee(d) ? UI.pill(d.paid ? T('Đã trả phí') : T(`
- **Màn** · Hoa hồng  
  `pages-deals.js:54 · App.route('/deals', T(`
- **Màn** · Hoa hồng  
  `pages-deals.js:55 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · tháng  
  `pages-deals.js:61 · ngth === 2 ? (EN ? MON[+m[1] - 1] + ' ' + m[0] :`
- **Màn** · tháng này  
  `pages-deals.js:61 ·  ' ' + m[0] : 'tháng ' + m[1] + '/' + m[0]) : T(`
- **Màn** · Giao dịch  
  `pages-deals.js:70 · U3.tile({ icon: 'check', acc: 'blue', label: T(`
- **Màn** · đã chốt trong tháng  
  `pages-deals.js:70 · ', label: T('Giao dịch'), value: total, hint: T(`
- **Màn** · Hoa hồng {month}  
  `pages-deals.js:71 · U3.tile({ icon: 'card', acc: 'green', label: T(`
- **Màn** · tổng {n} giao dịch  
  `pages-deals.js:71 · UI.fmtMoney(data.month_total), hint: total ? TN(`
- **Màn** · chưa có giao dịch  
  `pages-deals.js:71 · nt: total ? TN('tổng {n} giao dịch', total) : T(`
- **Màn** · {n} giao dịch  
  `pages-deals.js:72 · ss="v3-count"><span>' + (total ? '<b>' + esc(TN(`
- **Màn** · Chưa có giao dịch trong tháng  
  `pages-deals.js:72 · sc(TN('{n} giao dịch', total)) + '</b>' : esc(T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-deals.js:73 · goLink('/deals/new', I.plus(16) + esc(T(`
- **Màn** · Chưa có giao dịch trong tháng  
  `pages-deals.js:74 · f (!total) return h + UI.emptyState('wallet', T(`
- **Màn** · Bấm Ghi nhận giao dịch ở trên khi chốt được một căn.  
  `pages-deals.js:74 · 'wallet', T('Chưa có giao dịch trong tháng'), T(`
- **Màn** · Phí giới thiệu còn nợ  
  `pages-deals.js:76 · 3.tile({ icon: 'clock', acc: 'orange', label: T(`
- **Màn** · không còn nợ  
  `pages-deals.js:76 · Money(data.fee_owed_vnd), hint: (owing ? '' : T(`
- **Màn** · đã nộp {amount} trong tháng  
  `pages-deals.js:76 · t: (owing ? '' : T('không còn nợ') + ' · ') + T(`
- **Màn** · Phí giới thiệu còn nợ  
  `pages-deals.js:77 · 3.tile({ icon: 'clock', acc: 'orange', label: T(`
- **Màn** · được miễn  
  `pages-deals.js:77 · e', label: T('Phí giới thiệu còn nợ'), value: T(`
- **Màn** · giai đoạn thử nghiệm miễn phí giới thiệu  
  `pages-deals.js:77 ·  thiệu còn nợ'), value: T('được miễn'), hint: T(`
- **Màn** · Không còn nợ phí giới thiệu  
  `pages-deals.js:79 · osed.length) h += UI.sec(closed.some(noFee) ? T(`
- **Màn** · Đã trả phí giới thiệu  
  `pages-deals.js:79 · e(noFee) ? T('Không còn nợ phí giới thiệu') : T(`
- **Màn** · Còn nợ phí giới thiệu  
  `pages-deals.js:80 · if (pending.length) h += UI.sec(T(`
- **Màn** · Đã chốt  
  `pages-deals.js:82 · h += UI.sec(T(`
- **Màn** · hoa hồng  
  `pages-deals.js:86 · what:`
- **Màn** · hoa hồng  
  `pages-deals.js:86 · lientSkeleton(4, true), errorHtml: U3.loadError(`
- **Màn** · Chưa có giao dịch  
  `pages-deals.js:87 · empty: UI.emptyState('wallet', T(`
- **Màn** · Bấm Ghi nhận giao dịch ở trên khi chốt được một căn.  
  `pages-deals.js:87 · .emptyState('wallet', T('Chưa có giao dịch'), T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-deals.js:87 · căn.'), goLink('/deals/new', I.plus(16) + esc(T(`
- **Màn** · Sửa hoa hồng  
  `pages-deals.js:93 · App.route('/deals/:id', T(`
- **Màn** · Sửa hoa hồng  
  `pages-deals.js:95 · 3-page v3-detail"><h1 class="sr-only">' + esc(T(`
- **Màn** · Giao dịch này đã trả phí giới thiệu nên không sửa hoặc xóa được. Cần chỉnh thì nhắn admin ạ.  
  `pages-deals.js:98 · return d.paid ? T(`
- **Màn** · Hóa đơn của giao dịch này đang chờ admin duyệt. Chờ admin xong hoặc nhắn admin ạ.  
  `pages-deals.js:99 · T(`
- **Màn** · Nhập số tiền hoa hồng.  
  `pages-deals.js:116 · idden = valid; err.textContent = valid ? '' : T(`
- **Màn** · Khách  
  `pages-deals.js:134 · ="v3-idc__top">' + UI.avatar(d.client_name || T(`
- **Màn** · Khách  
  `pages-deals.js:134 · t"><h1 class="v3-h1">' + esc(d.client_name || T(`
- **Màn** · Khách  
  `pages-deals.js:140 · ="v3-idc__top">' + UI.avatar(d.client_name || T(`
- **Màn** · Giao dịch  
  `pages-deals.js:140 · "><h1 class="v3-h1">' + esc(d.client_name || TK(`
- **Màn** · Thông tin giao dịch  
  `pages-deals.js:142 · stepsHtml(d, listData) + UI.sec(T(`
- **Màn** · Hoa hồng nhận được (đồng)  
  `pages-deals.js:142 · n-fr__lb" for="edit-commission"><span>' + esc(T(`
- **Màn** · Ngày chốt  
  `pages-deals.js:143 · -fr__lb" for="edit-closed-date"><span>' + esc(T(`
- **Màn** · Chọn ngày  
  `pages-deals.js:143 · off" lang="vi" class="tn-dt" data-ph="' + esc(T(`
- **Màn** · Ghi chú  
  `pages-deals.js:144 · ss="tn-fr__lb" for="edit-notes"><span>' + esc(T(`
- **Màn** · Xóa giao dịch  
  `pages-deals.js:145 · tn tn-btn--danger v3-gap" data-delete>' + esc(T(`
- **Màn** · Xóa giao dịch này? Thao tác không thể hoàn tác và admin sẽ được báo.  
  `pages-deals.js:151 · PF.haptic.tap(); PF.confirm(T(`
- **Màn** · Đã xóa giao dịch ✓  
  `pages-deals.js:169 · .innerHTML = '<div class="tn-card"><b>' + esc(T(`
- **Màn** · Đã xóa giao dịch ✓  
  `pages-deals.js:180 · .innerHTML = '<div class="tn-card"><b>' + esc(T(`
- **Màn** · Khách {name} đang là Đã thuê. Đổi lại thành:  
  `pages-deals.js:180 · sc(T('Đã xóa giao dịch ✓')) + '</b><p>' + esc(T(`
- **Màn** · Khách này  
  `pages-deals.js:180 · Đổi lại thành:', { name: client.name || (EN ? T(`
- **Màn** · này  
  `pages-deals.js:180 · ', { name: client.name || (EN ? T('Khách này') :`
- **Màn** · Đang đàm phán  
  `pages-deals.js:180 · -btn--soft" data-status="negotiating">' + esc(T(`
- **Màn** · Đã cọc  
  `pages-deals.js:180 · tn-btn--soft" data-status="deposited">' + esc(T(`
- **Màn** · Giữ nguyên  
  `pages-deals.js:180 · -btn tn-btn--soft" data-status="keep">' + esc(T(`
- **Màn** · Đang lưu…  
  `pages-deals.js:184 · if (asking) { UI.toast(T(`
- **Màn** · giao dịch  
  `pages-deals.js:198 · }, { what:`
- **Màn** · giao dịch  
  `pages-deals.js:198 · ientSkeleton(2, false), errorHtml: U3.loadError(`
- **Màn** · Đang lưu…  
  `pages-deals.js:203 · return { main: { text: saving ? T(`
- **Màn** · Lưu thay đổi  
  `pages-deals.js:203 · urn { main: { text: saving ? T('Đang lưu…') : T(`
- **Màn** · Chưa có thay đổi để lưu.  
  `pages-deals.js:206 · if (!Object.keys(body).length) { UI.toast(T(`
- **Màn** · Đã sửa ✓  
  `pages-deals.js:208 · Object.assign({}, deal, res || {})); UI.toast(T(`

### `webapp/static/v3/pages-dupupdate.js` (83)

- **Màn** · Căn này vẫn còn trống phải không ạ?  
  `pages-dupupdate.js:13 · var STILL_FREE_Q =`
- **Màn** · Mục này đã được xử lý hoặc hết hạn rồi ạ.  
  `pages-dupupdate.js:15 · gone:`
- **Màn** · Mục này không còn nữa ạ.  
  `pages-dupupdate.js:16 · not_found:`
- **Màn** · __ADDRESS__ đăng nhanh quá, đợi một lát rồi thử lại nhé.  
  `pages-dupupdate.js:17 · rate_limited:`
- **Màn** · Đầy đủ  
  `pages-dupupdate.js:20 · furnishing: { full:`
- **Màn** · Cơ bản  
  `pages-dupupdate.js:20 · furnishing: { full: 'Đầy đủ', basic:`
- **Màn** · Cơ bản  
  `pages-dupupdate.js:20 · ing: { full: 'Đầy đủ', basic: 'Cơ bản', partial:`
- **Màn** · Không nội thất  
  `pages-dupupdate.js:20 · y đủ', basic: 'Cơ bản', partial: 'Cơ bản', none:`
- **Màn** · Không nội thất  
  `pages-dupupdate.js:20 · artial: 'Cơ bản', none: 'Không nội thất', empty:`
- **Màn** · Cho nuôi  
  `pages-dupupdate.js:21 · pet_policy: { allowed:`
- **Màn** · Không nuôi  
  `pages-dupupdate.js:21 · pet_policy: { allowed: 'Cho nuôi', not_allowed:`
- **Màn** · Thương lượng  
  `pages-dupupdate.js:21 · ho nuôi', not_allowed: 'Không nuôi', negotiable:`
- **Màn** · Thú nhỏ  
  `pages-dupupdate.js:21 · g nuôi', negotiable: 'Thương lượng', small_only:`
- **Màn** · Hỏi chủ  
  `pages-dupupdate.js:21 · ble: 'Thương lượng', small_only: 'Thú nhỏ', ask:`
- **Màn** · Căn hộ  
  `pages-dupupdate.js:22 · property_type: { apartment:`
- **Màn** · Nhà nguyên căn  
  `pages-dupupdate.js:22 · property_type: { apartment: 'Căn hộ', house:`
- **Màn** · Phòng  
  `pages-dupupdate.js:22 · ên căn', studio: 'Studio', villa: 'Villa', room:`
- **Màn** · Theo số điện  
  `pages-dupupdate.js:23 · electricity_unit: { per_kwh:`
- **Màn** · Giá nhà nước  
  `pages-dupupdate.js:23 · ty_unit: { per_kwh: 'Theo số điện', state_price:`
- **Màn** · đ/người/tháng  
  `pages-dupupdate.js:23 ·  điện', state_price: 'Giá nhà nước', per_person:`
- **Màn** · Đã gồm  
  `pages-dupupdate.js:23 · hà nước', per_person: 'đ/người/tháng', included:`
- **Màn** · Theo khối  
  `pages-dupupdate.js:24 · water_unit: { per_m3:`
- **Màn** · Theo số nước  
  `pages-dupupdate.js:24 · water_unit: { per_m3: 'Theo khối', per_kwh:`
- **Màn** · Giá nhà nước  
  `pages-dupupdate.js:24 · heo khối', per_kwh: 'Theo số nước', state_price:`
- **Màn** · đ/người/tháng  
  `pages-dupupdate.js:24 ·  nước', state_price: 'Giá nhà nước', per_person:`
- **Màn** · Đã gồm  
  `pages-dupupdate.js:24 · hà nước', per_person: 'đ/người/tháng', included:`
- **Màn** · có  
  `pages-dupupdate.js:37 · if (typeof value === 'boolean') return T(value ?`
- **Màn** · không  
  `pages-dupupdate.js:37 · eof value === 'boolean') return T(value ? 'có' :`
- **Màn** · {n} tháng  
  `pages-dupupdate.js:40 · if (MONTHS[key]) return TN(`
- **Màn** · Cập nhật căn cũ  
  `pages-dupupdate.js:58 ·  + esc(mode) + '"><h1 class="sr-only">' + esc(T(`
- **Màn** · Cập nhật {n} trường  
  `pages-dupupdate.js:71 · if (n > 0) return { text: TN(`
- **Màn** · Chỉ thêm ảnh và ô trống  
  `pages-dupupdate.js:72 · if (ch > 0 && fill && ph) return { text: T(`
- **Màn** · Thêm {n} ảnh  
  `pages-dupupdate.js:73 · if (ph > 0) return { text: TN(`
- **Màn** · Điền {n} ô trống  
  `pages-dupupdate.js:74 · if (fill > 0) return { text: TN(`
- **Màn** · Giữ nguyên căn cũ  
  `pages-dupupdate.js:75 · return ch > 0 ? { text: T(`
- **Màn** · Không có gì để cập nhật  
  `pages-dupupdate.js:75 · ữ nguyên căn cũ'), disabled: true } : { text: T(`
- **Màn** · Căn vừa nhập trùng căn đã có.  
  `pages-dupupdate.js:85 · ss="v3-dup-hint">' + esc(T(src.mode === 'form' ?`
- **Màn** · Tin mới trùng căn đã có.  
  `pages-dupupdate.js:85 · e === 'form' ? 'Căn vừa nhập trùng căn đã có.' :`
- **Màn** · Bỏ chọn trường nào muốn giữ giá trị cũ.  
  `pages-dupupdate.js:85 · .' : 'Tin mới trùng căn đã có.')) + ' ' + esc(T(`
- **Màn** · Căn đã có  
  `pages-dupupdate.js:87 · old__t"><b>' + esc(UI.titleText(old.title) || T(`
- **Màn** · Tin cũ đăng {date}  
  `pages-dupupdate.js:88 · esc([old.date_label ? T(`
- **Màn** · Tin cũ  
  `pages-dupupdate.js:88 · {date}', { date: dmLabel(old.date_label) }) : T(`
- **Màn** · {n} ảnh  
  `pages-dupupdate.js:88 ·  }) : T('Tin cũ'), old.photo_count != null ? TN(`
- **Màn** · Khác nhau · {sel}/{total}  
  `pages-dupupdate.js:91 · p-sec" data-dupu-group="change"><span>' + esc(T(`
- **Màn** · Bỏ chọn hết  
  `pages-dupupdate.js:92 · v3-dup-all" data-dupu-all>' + esc(T(sel.length ?`
- **Màn** · Chọn hết  
  `pages-dupupdate.js:92 · -dupu-all>' + esc(T(sel.length ? 'Bỏ chọn hết' :`
- **Màn** · Cũ  
  `pages-dupupdate.js:97 · -dup-d"><span class="v3-dup-d__r"><em>' + esc(T(`
- **Màn** · Mới  
  `pages-dupupdate.js:97 · ></span><span class="v3-dup-d__r"><em>' + esc(T(`
- **Màn** · Cũ  
  `pages-dupupdate.js:98 · -dup-d"><span class="v3-dup-d__r"><em>' + esc(T(`
- **Màn** · giữ giá cũ  
  `pages-dupupdate.js:98 · pan></span><small class="v3-dup-keep">' + esc(T(`
- **Màn** · giữ giá cũ  
  `pages-dupupdate.js:102 ·  + '</span><small class="v3-dup-keep">' + esc(T(`
- **Màn** · Sẽ tự thêm · {on}/{total}  
  `pages-dupupdate.js:107 · dup-sec" data-dupu-group="fill"><span>' + esc(T(`
- **Màn** · Bỏ chọn hết  
  `pages-dupupdate.js:107 · s="v3-dup-all" data-dupu-fill-all>' + esc(T(on ?`
- **Màn** · Chọn hết  
  `pages-dupupdate.js:107 · ata-dupu-fill-all>' + esc(T(on ? 'Bỏ chọn hết' :`
- **Màn** · trống  
  `pages-dupupdate.js:111 · ass="v3-dup-v"><span class="v3-dup-e">' + esc(T(`
- **Màn** · trống  
  `pages-dupupdate.js:112 · ass="v3-dup-v"><span class="v3-dup-e">' + esc(T(`
- **Màn** · để trống  
  `pages-dupupdate.js:112 ·  + '</span><small class="v3-dup-keep">' + esc(T(`
- **Màn** · +{n} ẢNH MỚI  
  `pages-dupupdate.js:117 · -dup-f__b"><span class="v3-dup-f__k">' + esc(TN(`
- **Màn** · {n} ảnh trùng đã bỏ  
  `pages-dupupdate.js:119 · os_dup ? '<small class="v3-dup-keep">' + esc(TN(`
- **Màn** · Ảnh  
  `pages-dupupdate.js:124 · p-sec" data-dupu-group="photos"><span>' + esc(T(`
- **Màn** · KHÔNG CÓ ẢNH MỚI  
  `pages-dupupdate.js:124 · 3-dup-f__b"><span class="v3-dup-f__k">' + esc(T(`
- **Màn** · {n} ảnh trùng đã bỏ  
  `pages-dupupdate.js:124 · + '</span><small class="v3-dup-keep">' + esc(TN(`
- **Màn** · Không có gì để cập nhật  
  `pages-dupupdate.js:126 · gth && !addN && !ph) h += stateBlock('check', T(`
- **Màn** · Tin mới không có gì khác tin cũ.  
  `pages-dupupdate.js:126 · eBlock('check', T('Không có gì để cập nhật'), T(`
- **Màn** · Không có trường nào khác nhau, chỉ có phần mới được thêm vào căn cũ.  
  `pages-dupupdate.js:127 · <p class="v3-dup-hint" data-dupu-only>' + esc(T(`
- **Màn** · Đã thuê  
  `pages-dupupdate.js:132 · -btn tn-btn--soft" data-dupu-free="r">' + esc(T(`
- **Màn** · Còn trống  
  `pages-dupupdate.js:132 · on" class="tn-btn" data-dupu-free="a">' + esc(T(`
- **Màn** · Bỏ tin mới, giữ căn cũ  
  `pages-dupupdate.js:134 · utton type="button" data-dupu-keepold>' + esc(T(`
- **Màn** · Căn đã có  
  `pages-dupupdate.js:147 · old: { id: cand.id, title: cand.name || T(`
- **Màn** · Phiên đã hết, mở lại app giúp em nhé.  
  `pages-dupupdate.js:167 · if (e && e.status === 401) { UI.toast(T(`
- **Màn** · Đã cập nhật căn cũ ạ.  
  `pages-dupupdate.js:189 · !alive) return; PF.haptic.success(); UI.toast(T(`
- **Màn** · Giữ tin này làm căn mới, không gộp vào căn cũ?  
  `pages-dupupdate.js:193 · PF.confirm(T(`
- **Màn** · Đã bỏ tin mới, căn cũ vẫn còn trống ạ.  
  `pages-dupupdate.js:208 · UI.toast(T(available ?`
- **Màn** · Đã bỏ tin mới, căn cũ đã chuyển Đã thuê ạ.  
  `pages-dupupdate.js:208 · ble ? 'Đã bỏ tin mới, căn cũ vẫn còn trống ạ.' :`
- **Màn** · Còn trống  
  `pages-dupupdate.js:216 ·  PF.choose(T(STILL_FREE_Q), [{ id: 'a', text: T(`
- **Màn** · Đã thuê  
  `pages-dupupdate.js:216 · 'a', text: T('Còn trống') }, { id: 'r', text: T(`
- **Màn** · tin trùng  
  `pages-dupupdate.js:254 · what:`
- **Màn** · tin trùng  
  `pages-dupupdate.js:254 · , skeleton: skeleton(), errorHtml: U3.loadError(`
- **Màn** · Không còn gì để so sánh  
  `pages-dupupdate.js:255 · empty: stateBlock('check', T(`
- **Màn** · Mở lại form rồi bấm Lưu lần nữa để __ADDRESS__ xem căn trùng nhé.  
  `pages-dupupdate.js:255 · ', T('Không còn gì để so sánh'), UI.addressText(`
- **Màn** · Vẫn tạo căn mới  
  `pages-dupupdate.js:264 · secondary: { text: T(`
- **Màn** · Cập nhật căn cũ  
  `pages-dupupdate.js:271 · .route('/dupupdate/:id', function () { return T(`
- **Màn** · Cập nhật căn cũ  
  `pages-dupupdate.js:272 · e('/dupupdate/:id/:old', function () { return T(`

### `webapp/static/v3/pages-forms-client.js` (93)

- **Màn** · Gấp  
  `pages-forms-client.js:11 ·  CLIENT_BEDS = F3.CLIENT_BEDS, URG = [['urgent',`
- **Màn** · Bình thường  
  `pages-forms-client.js:11 · LIENT_BEDS, URG = [['urgent', 'Gấp'], ['normal',`
- **Màn** · Thấp  
  `pages-forms-client.js:11 · ent', 'Gấp'], ['normal', 'Bình thường'], ['low',`
- **Màn** · Ít nhất bao nhiêu phòng?  
  `pages-forms-client.js:16 · title: T(`
- **Màn** · Chọn {n} nghĩa là khách nhận căn từ {n} phòng ngủ trở lên.  
  `pages-forms-client.js:17 · note: function (n) { return T(`
- **Màn** · Dán tin khách  
  `pages-forms-client.js:29 · s="tn-fr__lb" for="client-paste-text">' + esc(T(`
- **Màn** · Dán tin của khách  
  `pages-forms-client.js:29 · axlength="4096" rows="4" placeholder="' + esc(T(`
- **Màn** · Đọc tin  
  `pages-forms-client.js:29 · "tn-btn tn-btn--soft" data-paste-read>' + esc(T(`
- **Màn** · Khu đọc được: {areas}. Chọn quận ở ô Khu vực để thay.  
  `pages-forms-client.js:32 · function acceptedLine(list) { return T(`
- **Màn** · Không đọc được khu, ngân sách hay số phòng từ tin này. Điền tay các ô dưới.  
  `pages-forms-client.js:55 · if (!any) { setState('empty', T(`
- **Màn** · Đã điền sẵn từ tin nhắn. Kiểm tra lại rồi bấm Lưu khách.  
  `pages-forms-client.js:56 · formApi.refresh(); setState('done', T(`
- **Màn** · Chưa có tin để đọc. Dán tin nhắn của khách vào ô trên.  
  `pages-forms-client.js:62 · !text) { PF.haptic.error(); setState('empty', T(`
- **Màn** · Đang đọc…  
  `pages-forms-client.js:64 · meta.text = text; setState('loading', T(`
- **Màn** · Bấm Đọc tin để thử lại.  
  `pages-forms-client.js:67 · 1)) setState('error', UI.errorText(e) + ' ' + T(`
- **Màn** · Ngân sách tối thiểu  
  `pages-forms-client.js:92 · { name: 'budget_min', label:`
- **Màn** · Ngân sách tối đa  
  `pages-forms-client.js:93 · { name: 'budget_max', label:`
- **Màn** · Số phòng ngủ  
  `pages-forms-client.js:94 ·  'accepted_bedrooms', uiName: 'bedrooms', label:`
- **Màn** · Khu vực (quận)  
  `pages-forms-client.js:95 · { name: 'district', label:`
- **Màn** · Chọn quận…  
  `pages-forms-client.js:95 · elect', options: F3.districtOpts(), placeholder:`
- **Màn** · Phường/xã  
  `pages-forms-client.js:96 · { name: 'ward', label:`
- **Màn** · Chọn phường/xã…  
  `pages-forms-client.js:96 · endsOn: 'district', optional: true, placeholder:`
- **Màn** · Tòa ưu tiên  
  `pages-forms-client.js:97 · { name: 'preferred_buildings', label:`
- **Màn** · Mỗi dòng một tòa.  
  `pages-forms-client.js:97 · 00, placeholder: 'Sun Ponte\nThe Filmore', hint:`
- **Màn** · Không nhận tòa  
  `pages-forms-client.js:98 · { name: 'excluded_buildings', label:`
- **Màn** · Căn trong các tòa này không được gợi ý cho khách.  
  `pages-forms-client.js:98 · 2, maxlength: 1000, placeholder: 'Hiyori', hint:`
- **Màn** · Loại nhà  
  `pages-forms-client.js:99 · { name: 'property_type', label:`
- **Màn** · Ngày dọn vào  
  `pages-forms-client.js:100 · { name: 'move_in_date', label:`
- **Màn** · Thú cưng  
  `pages-forms-client.js:101 · { name: 'pets', label:`
- **Màn** · 1 mèo / không nuôi  
  `pages-forms-client.js:101 · ưng', type: 'text', maxlength: 100, placeholder:`
- **Màn** · Thuê bao lâu (tháng)  
  `pages-forms-client.js:102 · { name: 'lease_months', label:`
- **Màn** · Loại thuê  
  `pages-forms-client.js:103 · { name: 'want_lease_type', label:`
- **Màn** · Tiện ích cần có  
  `pages-forms-client.js:104 · { name: 'want_amenities', label:`
- **Màn** · View cần có  
  `pages-forms-client.js:105 · { name: 'want_views', label:`
- **Màn** · Khách nước ngoài  
  `pages-forms-client.js:106 · { name: 'needs_foreigner_ok', label:`
- **Màn** · Có  
  `pages-forms-client.js:106 ·  type: 'chips', optional: true, options: [[true,`
- **Màn** · Không  
  `pages-forms-client.js:106 ·  optional: true, options: [[true, 'Có'], [false,`
- **Màn** · Có xe điện  
  `pages-forms-client.js:107 · { name: 'needs_ev', label:`
- **Màn** · Có  
  `pages-forms-client.js:107 ·  type: 'chips', optional: true, options: [[true,`
- **Màn** · Không  
  `pages-forms-client.js:107 ·  optional: true, options: [[true, 'Có'], [false,`
- **Màn** · Yêu cầu khác  
  `pages-forms-client.js:108 · { name: 'requirements_raw', label:`
- **Màn** · Gần biển, chỗ đậu ô tô  
  `pages-forms-client.js:108 · al: true, rows: 3, maxlength: 4096, placeholder:`
- **Màn** · Liên hệ  
  `pages-forms-client.js:111 · { title:`
- **Màn** · Tên khách  
  `pages-forms-client.js:112 · { name: 'name', label:`
- **Màn** · Tên gọi  
  `pages-forms-client.js:112 · t', required: true, maxlength: 100, placeholder:`
- **Màn** · Số điện thoại  
  `pages-forms-client.js:113 · { name: 'phone', label:`
- **Màn** · Giới tính  
  `pages-forms-client.js:114 · { name: 'gender', label:`
- **Màn** · Nữ  
  `pages-forms-client.js:114 · : 'chips', options: [['male', 'Nam'], ['female',`
- **Màn** · Liên hệ khác  
  `pages-forms-client.js:115 · { name: 'contacts', label:`
- **Màn** · Mỗi dòng một kênh.  
  `pages-forms-client.js:115 ·  placeholder: 'Telegram @ten\nZalo 0905…', hint:`
- **Màn** · Nhu cầu  
  `pages-forms-client.js:117 · { title:`
- **Màn** · Mức khẩn  
  `pages-forms-client.js:118 · { title:`
- **Màn** · Mức độ ưu tiên  
  `pages-forms-client.js:118 · : 'Mức khẩn', fields: [{ name: 'urgency', label:`
- **Màn** · Trạng thái  
  `pages-forms-client.js:121 · if (edit) secs.push({ title:`
- **Màn** · Trạng thái khách  
  `pages-forms-client.js:121 ·  'Trạng thái', fields: [{ name: 'status', label:`
- **Màn** · Chọn…  
  `pages-forms-client.js:121 · hách', type: 'select', options: [], placeholder:`
- **Màn** · Thêm khách  
  `pages-forms-client.js:144 · App.route('/clients/new', T(`
- **Màn** · Thêm khách  
  `pages-forms-client.js:152 · polish: true, title: T(`
- **Màn** · Lưu khách  
  `pages-forms-client.js:152 · polish: true, title: T('Thêm khách'), mainText:`
- **Màn** · form thêm khách  
  `pages-forms-client.js:152 · e: T('Thêm khách'), mainText: 'Lưu khách', what:`
- **Màn** · Có thể trùng khách  
  `pages-forms-client.js:178 · api.banner('warn', T(`
- **Màn** · Bấm vào một khách để mở khách đó.  
  `pages-forms-client.js:179 · ength ? '<p class="tn-hint v3-dup__t">' + esc(T(`
- **Màn** · Khách  
  `pages-forms-client.js:180 · + encodeURIComponent(c.id), avatar: c.name || T(`
- **Màn** · Khách  
  `pages-forms-client.js:180 · vatar: c.name || T('Khách'), label: c.name || T(`
- **Màn** · Chưa có số điện thoại  
  `pages-forms-client.js:180 ·  label: c.name || T('Khách'), sub: c.phone || T(`
- **Màn** · Vẫn tạo khách mới  
  `pages-forms-client.js:181 · -btn--soft" data-dup-new>' + I.plus(16) + esc(T(`
- **Màn** · Đã lưu khách  
  `pages-forms-client.js:188 · return F.doneCard('check', 'green', T(`
- **Màn** · {name} đã nằm trong danh sách khách.  
  `pages-forms-client.js:188 · Card('check', 'green', T('Đã lưu khách'), esc(T(`
- **Màn** · Khách mới  
  `pages-forms-client.js:188 · ằm trong danh sách khách.', { name: c.name || T(`
- **Màn** · Xem khách  
  `pages-forms-client.js:191 · return { main: { text: T(`
- **Màn** · Thêm khách khác  
  `pages-forms-client.js:192 · secondary: { text: T(`
- **Màn** · Sửa khách  
  `pages-forms-client.js:199 · App.route('/clients/:id/edit', T(`
- **Màn** · Ghi chú  
  `pages-forms-client.js:209 · v class="tn-fg"><div class="v3-fg__t">' + esc(T(`
- **Màn** · Chưa có ghi chú.  
  `pages-forms-client.js:209 · >'; }).join('') : '<p class="tn-hint">' + esc(T(`
- **Màn** · Thêm ghi chú  
  `pages-forms-client.js:210 ·  tn-btn--soft" data-note>' + I.plus(16) + esc(T(`
- **Màn** · Sửa khách  
  `pages-forms-client.js:213 · polish: true, title: T(`
- **Màn** · Lưu thay đổi  
  `pages-forms-client.js:213 · polish: true, title: T('Sửa khách'), mainText:`
- **Màn** · thông tin khách  
  `pages-forms-client.js:213 ·  T('Sửa khách'), mainText: 'Lưu thay đổi', what:`
- **Màn** · Đang nhận các khu: {areas}. Chọn một quận ở đây sẽ thay cả danh sách; không chọn thì giữ nguyên.  
  `pages-forms-client.js:225 · lder = areas.join(', '); districtField.hint = T(`
- **Màn** · Đã hủy. Dùng Mở lại khách ở trang khách  
  `pages-forms-client.js:228 · statusField.placeholder = c.closed ? T(`
- **Màn** · Chọn…  
  `pages-forms-client.js:228 · ('Đã hủy. Dùng Mở lại khách ở trang khách') : T(`
- **Màn** · {status} (cũ)  
  `pages-forms-client.js:229 · atus; })) statusField.options.push([c.status, T(`
- **Màn** · Đã lưu thay đổi  
  `pages-forms-client.js:240 · return F.doneCard('check', 'green', n ? T(`
- **Màn** · Không có gì đổi  
  `pages-forms-client.js:240 · ('check', 'green', n ? T('Đã lưu thay đổi') : T(`
- **Màn** · Đã cập nhật {n} mục của khách.  
  `pages-forms-client.js:240 · ã lưu thay đổi') : T('Không có gì đổi'), n ? TN(`
- **Màn** · Những giá trị __ADDRESS__ nhập giống bản đang có.  
  `pages-forms-client.js:240 · nhật {n} mục của khách.', n) : UI.addressText(T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-forms-client.js:242 · data-comm role="group" aria-label="' + esc(UI.T(`
- **Màn** · Ghi nhận giao dịch cho khách này?  
  `pages-forms-client.js:242 · I.T('Ghi nhận giao dịch')) + '"><b>' + esc(UI.T(`
- **Màn** · {name} vừa chuyển sang {status}.  
  `pages-forms-client.js:243 · '<p class="tn-hint v3-ask__t">' + esc(T(`
- **Màn** · Khách  
  `pages-forms-client.js:243 · vừa chuyển sang {status}.', { name: c.name || T(`
- **Màn** · trạng thái đã chốt  
  `pages-forms-client.js:243 · : c.name || T('Khách'), status: T(c.status_vi ||`
- **Màn** · Ghi nhận giao dịch  
  `pages-forms-client.js:244 · -btn" data-comm-yes>' + I.wallet(16) + esc(UI.T(`
- **Màn** · Để sau  
  `pages-forms-client.js:244 · ss="tn-btn tn-btn--soft" data-comm-no>' + esc(T(`
- **Màn** · Ghi nhận giao dịch cho khách này?  
  `pages-forms-client.js:259 · if (PF.inTelegram()) PF.confirm(UI.T(`

### `webapp/static/v3/pages-forms-listing.js` (198)

- **Màn** · bạn  
  `pages-forms-listing.js:11 · lace(/__ADDRESS__/g, UI.address ? UI.address() :`
- **Màn** · Đầy đủ  
  `pages-forms-listing.js:15 · var FURN = [['full',`
- **Màn** · Cơ bản  
  `pages-forms-listing.js:15 · var FURN = [['full', 'Đầy đủ'], ['basic',`
- **Màn** · Không có  
  `pages-forms-listing.js:15 · full', 'Đầy đủ'], ['basic', 'Cơ bản'], ['empty',`
- **Màn** · Bắc  
  `pages-forms-listing.js:17 · var BALCONY = [['north',`
- **Màn** · Đông Bắc  
  `pages-forms-listing.js:17 · var BALCONY = [['north', 'Bắc'], ['northeast',`
- **Màn** · Đông  
  `pages-forms-listing.js:17 · th', 'Bắc'], ['northeast', 'Đông Bắc'], ['east',`
- **Màn** · Đông Nam  
  `pages-forms-listing.js:17 · t', 'Đông Bắc'], ['east', 'Đông'], ['southeast',`
- **Màn** · Tây Nam  
  `pages-forms-listing.js:17 · t', 'Đông Nam'], ['south', 'Nam'], ['southwest',`
- **Màn** · Tây  
  `pages-forms-listing.js:17 · uth', 'Nam'], ['southwest', 'Tây Nam'], ['west',`
- **Màn** · Tây Bắc  
  `pages-forms-listing.js:17 · est', 'Tây Nam'], ['west', 'Tây'], ['northwest',`
- **Màn** · View biển  
  `pages-forms-listing.js:18 · var HIGHLIGHT_SUGGESTIONS = [`
- **Màn** · Gần biển  
  `pages-forms-listing.js:18 · var HIGHLIGHT_SUGGESTIONS = ['View biển',`
- **Màn** · Mới 100%  
  `pages-forms-listing.js:18 · IGHLIGHT_SUGGESTIONS = ['View biển', 'Gần biển',`
- **Màn** · Mới bàn giao  
  `pages-forms-listing.js:18 · GESTIONS = ['View biển', 'Gần biển', 'Mới 100%',`
- **Màn** · ảnh  
  `pages-forms-listing.js:19 · var MISSING = { photos:`
- **Màn** · giá  
  `pages-forms-listing.js:19 · var MISSING = { photos: 'ảnh', price_vnd:`
- **Màn** · số điện thoại  
  `pages-forms-listing.js:19 ·  photos: 'ảnh', price_vnd: 'giá', primary_phone:`
- **Màn** · khu vực  
  `pages-forms-listing.js:19 · 'giá', primary_phone: 'số điện thoại', district:`
- **Màn** · số phòng ngủ  
  `pages-forms-listing.js:19 ·  'số điện thoại', district: 'khu vực', bedrooms:`
- **Màn** · số phòng tắm  
  `pages-forms-listing.js:19 ·  'khu vực', bedrooms: 'số phòng ngủ', bathrooms:`
- **Màn** · loại nhà  
  `pages-forms-listing.js:19 ·  ngủ', bathrooms: 'số phòng tắm', property_type:`
- **Màn** · nội thất  
  `pages-forms-listing.js:19 · òng tắm', property_type: 'loại nhà', furnishing:`
- **Màn** · ngày trống  
  `pages-forms-listing.js:19 · ại nhà', furnishing: 'nội thất', available_from:`
- **Màn** · thuê tối thiểu  
  `pages-forms-listing.js:19 ·  available_from: 'ngày trống', min_lease_months:`
- **Màn** · tiền cọc  
  `pages-forms-listing.js:19 · _lease_months: 'thuê tối thiểu', deposit_months:`
- **Màn** · thú cưng  
  `pages-forms-listing.js:19 ·  thiểu', deposit_months: 'tiền cọc', pet_policy:`
- **Màn** · diện tích  
  `pages-forms-listing.js:19 · hs: 'tiền cọc', pet_policy: 'thú cưng', area_m2:`
- **Màn** · tên toà nhà  
  `pages-forms-listing.js:19 · 'thú cưng', area_m2: 'diện tích', building_name:`
- **Màn** · mô tả  
  `pages-forms-listing.js:19 · ích', building_name: 'tên toà nhà', description:`
- **Màn** · Phòng ngủ  
  `pages-forms-listing.js:21 · ar STEPS = { bedrooms: { min: 0, max: 10, label:`
- **Màn** · Phòng tắm  
  `pages-forms-listing.js:21 · on: 'bed' }, bathrooms: { min: 1, max: 4, label:`
- **Màn** · Còn thiếu  
  `pages-forms-listing.js:29 · var dot = prefix ===`
- **Màn** · mục  
  `pages-forms-listing.js:30 · ames.length) return prefix + ' ' + list.length +`
- **Màn** · Còn thiếu  
  `pages-forms-listing.js:31 · return T(prefix ===`
- **Màn** · Còn thiếu {n} mục: {names}.  
  `pages-forms-listing.js:31 · return T(prefix === 'Còn thiếu' ?`
- **Màn** · Thiếu {n} mục: {names}  
  `pages-forms-listing.js:31 · == 'Còn thiếu' ? 'Còn thiếu {n} mục: {names}.' :`
- **Màn** · một số thông tin khác  
  `pages-forms-listing.js:36 · if (other) out.push(T(`
- **Màn** · Bớt  
  `pages-forms-listing.js:58 · step-field="' + name + '" aria-label="' + esc(T(`
- **Màn** · Thêm  
  `pages-forms-listing.js:60 · step-field="' + name + '" aria-label="' + esc(T(`
- **Màn** · Ảnh  
  `pages-forms-listing.js:107 · { title:`
- **Màn** · Thông tin chính  
  `pages-forms-listing.js:108 · { title:`
- **Màn** · Giá thuê (đ/tháng)  
  `pages-forms-listing.js:109 · { name: 'price_vnd', label:`
- **Màn** · Loại nhà  
  `pages-forms-listing.js:110 · { name: 'property_type', label:`
- **Màn** · Diện tích (m²)  
  `pages-forms-listing.js:113 · { name: 'area_m2', label:`
- **Màn** · Ví dụ 78  
  `pages-forms-listing.js:113 · : 'Diện tích (m²)', type: 'number', placeholder:`
- **Màn** · Vị trí  
  `pages-forms-listing.js:115 · { title:`
- **Màn** · Đường / địa chỉ  
  `pages-forms-listing.js:116 · { name: 'street', label:`
- **Màn** · Khu vực (quận)  
  `pages-forms-listing.js:117 · { name: 'district', label:`
- **Màn** · Chọn quận…  
  `pages-forms-listing.js:117 · tions: districtOpts(extraDistrict), placeholder:`
- **Màn** · Toà nhà  
  `pages-forms-listing.js:118 · { name: 'building_name', label:`
- **Màn** · Ví dụ The Royal Sông Hàn  
  `pages-forms-listing.js:118 · 'suggest', suggestKind: 'building', placeholder:`
- **Màn** · Chi tiết  
  `pages-forms-listing.js:120 · { title:`
- **Màn** · Nội thất  
  `pages-forms-listing.js:121 · { name: 'furnishing', label:`
- **Màn** · Tiền cọc (số tháng)  
  `pages-forms-listing.js:122 · { name: 'deposit_months', label:`
- **Màn** · Ví dụ 2  
  `pages-forms-listing.js:122 · ền cọc (số tháng)', type: 'number', placeholder:`
- **Màn** · Thuê tối thiểu (tháng)  
  `pages-forms-listing.js:123 · { name: 'min_lease_months', label:`
- **Màn** · Ví dụ 6  
  `pages-forms-listing.js:123 · quired: true, serverRequired: true, placeholder:`
- **Màn** · Nuôi thú cưng  
  `pages-forms-listing.js:124 · { name: 'pet_policy', label:`
- **Màn** · Vào ở từ  
  `pages-forms-listing.js:125 · { name: 'available_from', label:`
- **Màn** · Tiện ích  
  `pages-forms-listing.js:127 · { title:`
- **Màn** · Danh sách tiện ích  
  `pages-forms-listing.js:128 · { name: 'amenities', label:`
- **Màn** · Điểm nổi bật  
  `pages-forms-listing.js:129 · { name: 'highlights', label:`
- **Màn** · Liên hệ chủ nhà  
  `pages-forms-listing.js:131 · { title:`
- **Màn** · Số điện thoại chủ nhà  
  `pages-forms-listing.js:132 · { name: 'primary_phone', label:`
- **Màn** · Số điện thoại  
  `pages-forms-listing.js:132 · quired: true, serverRequired: true, placeholder:`
- **Màn** · Mô tả  
  `pages-forms-listing.js:134 · { title:`
- **Màn** · Nội dung mô tả  
  `pages-forms-listing.js:135 · { name: 'description', label:`
- **Màn** · Ảnh  
  `pages-forms-listing.js:149 · { title:`
- **Màn** · Thông tin chính  
  `pages-forms-listing.js:150 · { title:`
- **Màn** · Giá thuê (đ/tháng)  
  `pages-forms-listing.js:151 · { name: 'price_vnd', label:`
- **Màn** · Ví dụ 14tr hoặc 14000000  
  `pages-forms-listing.js:151 · quired: true, serverRequired: true, placeholder:`
- **Màn** · Loại nhà  
  `pages-forms-listing.js:152 · { name: 'property_type', label:`
- **Màn** · Diện tích (m²)  
  `pages-forms-listing.js:155 · { name: 'area_m2', label:`
- **Màn** · Ví dụ 78  
  `pages-forms-listing.js:155 · : 'Diện tích (m²)', type: 'number', placeholder:`
- **Màn** · Giá và phí  
  `pages-forms-listing.js:157 · { title:`
- **Màn** · Tiền cọc (số tháng)  
  `pages-forms-listing.js:158 · { name: 'deposit_months', label:`
- **Màn** · Ví dụ 2  
  `pages-forms-listing.js:158 · quired: true, serverRequired: true, placeholder:`
- **Màn** · Phí quản lý (đồng/tháng)  
  `pages-forms-listing.js:159 · { name: 'management_fee', label:`
- **Màn** · Ví dụ 2tr hoặc 2000000  
  `pages-forms-listing.js:159 · ản lý (đồng/tháng)', type: 'money', placeholder:`
- **Màn** · Giá điện (đồng)  
  `pages-forms-listing.js:160 · { name: 'electricity_price', label:`
- **Màn** · Ví dụ 3500  
  `pages-forms-listing.js:160 ·  'Giá điện (đồng)', type: 'number', placeholder:`
- **Màn** · Đơn vị điện  
  `pages-forms-listing.js:161 · { name: 'electricity_unit', label:`
- **Màn** · Giá nước (đồng)  
  `pages-forms-listing.js:162 · { name: 'water_price', label:`
- **Màn** · Ví dụ 15000  
  `pages-forms-listing.js:162 ·  'Giá nước (đồng)', type: 'number', placeholder:`
- **Màn** · Đơn vị nước  
  `pages-forms-listing.js:163 · { name: 'water_unit', label:`
- **Màn** · Vị trí  
  `pages-forms-listing.js:165 · { title:`
- **Màn** · Khu vực (quận)  
  `pages-forms-listing.js:166 · { name: 'district', label:`
- **Màn** · Chọn quận…  
  `pages-forms-listing.js:166 · red: true, options: districtOpts(), placeholder:`
- **Màn** · Phường/xã  
  `pages-forms-listing.js:167 · { name: 'ward', label:`
- **Màn** · Chọn phường/xã…  
  `pages-forms-listing.js:167 · endsOn: 'district', optional: true, placeholder:`
- **Màn** · Đường / địa chỉ  
  `pages-forms-listing.js:168 · { name: 'street', label:`
- **Màn** · Tòa nhà  
  `pages-forms-listing.js:169 · { name: 'building_name', label:`
- **Màn** · Số nhà (chỉ __ADDRESS__ thấy)  
  `pages-forms-listing.js:170 · { name: 'house_number', label:`
- **Màn** · Số căn hộ  
  `pages-forms-listing.js:171 · { name: 'unit_number', label:`
- **Màn** · Số tầng  
  `pages-forms-listing.js:172 · { name: 'floor_number', label:`
- **Màn** · Hẻm/mặt tiền  
  `pages-forms-listing.js:173 · { name: 'alley_info', label:`
- **Màn** · Chi tiết căn  
  `pages-forms-listing.js:175 · { title:`
- **Màn** · Nội thất  
  `pages-forms-listing.js:176 · { name: 'furnishing', label:`
- **Màn** · Hướng ban công  
  `pages-forms-listing.js:177 · { name: 'balcony_direction', label:`
- **Màn** · Tầm nhìn  
  `pages-forms-listing.js:178 · { name: 'view', label:`
- **Màn** · Số tầng của nhà  
  `pages-forms-listing.js:179 · { name: 'house_floors', label:`
- **Màn** · Điều kiện thuê  
  `pages-forms-listing.js:181 · { title:`
- **Màn** · Vào ở từ  
  `pages-forms-listing.js:182 · { name: 'available_from', label:`
- **Màn** · Thuê tối thiểu (tháng)  
  `pages-forms-listing.js:183 · { name: 'min_lease_months', label:`
- **Màn** · Ví dụ 6  
  `pages-forms-listing.js:183 · quired: true, serverRequired: true, placeholder:`
- **Màn** · Nuôi thú cưng  
  `pages-forms-listing.js:184 · { name: 'pet_policy', label:`
- **Màn** · Loại hợp đồng  
  `pages-forms-listing.js:185 · { name: 'lease_type', label:`
- **Màn** · Khách nước ngoài  
  `pages-forms-listing.js:186 · { name: 'foreigner_ok', label:`
- **Màn** · Xe điện  
  `pages-forms-listing.js:187 · { name: 'ev_policy', label:`
- **Màn** · Tiện ích và điểm nổi bật  
  `pages-forms-listing.js:189 · { title:`
- **Màn** · Tiện ích  
  `pages-forms-listing.js:190 · { name: 'amenities', label:`
- **Màn** · Điểm nổi bật  
  `pages-forms-listing.js:191 · { name: 'highlights', label:`
- **Màn** · Mô tả  
  `pages-forms-listing.js:193 · { title:`
- **Màn** · Nội dung mô tả  
  `pages-forms-listing.js:193 ·  'Mô tả', fields: [{ name: 'description', label:`
- **Màn** · Liên hệ  
  `pages-forms-listing.js:194 · { title:`
- **Màn** · Chủ nhà  
  `pages-forms-listing.js:195 · { name: 'landlord_phone', label:`
- **Màn** · Số điện thoại  
  `pages-forms-listing.js:195 · ne', label: 'Chủ nhà', type: 'tel', placeholder:`
- **Màn** · Số trong tin  
  `pages-forms-listing.js:196 · { name: 'primary_phone', label:`
- **Màn** · Số điện thoại  
  `pages-forms-listing.js:196 · quired: true, serverRequired: true, placeholder:`
- **Màn** · Ghi chú riêng  
  `pages-forms-listing.js:198 · { title:`
- **Màn** · Nội dung ghi chú riêng  
  `pages-forms-listing.js:198 ·  riêng', fields: [{ name: 'private_note', label:`
- **Màn** · Chỉ môi giới xem được ghi chú này.  
  `pages-forms-listing.js:198 · type: 'textarea', optional: true, rows: 3, hint:`
- **Màn** · Ảnh Telegram chưa có URL web  
  `pages-forms-listing.js:229 · ed = false, hostEl = null, photoPlaceholder = T(`
- **Màn** · Cần có ít nhất 1 ảnh để đăng căn.  
  `pages-forms-listing.js:237 · var reason = bad ? T(`
- **Màn** · Đã đủ tối đa 20 ảnh.  
  `pages-forms-listing.js:237 ·  có ít nhất 1 ảnh để đăng căn.') : (atLimit ? T(`
- **Màn** · Ảnh căn {n}  
  `pages-forms-listing.js:242 ·  + '" src="' + esc(preview) + '" alt="' + esc(T(`
- **Màn** · Ảnh bìa  
  `pages-forms-listing.js:243 · i === 0 ? '<span class="v3-ph__cover">' + esc(T(`
- **Màn** · Đang tải…  
  `pages-forms-listing.js:244 · uploading' ? '<span class="v3-ph__st">' + esc(T(`
- **Màn** · Tải ảnh thất bại  
  `pages-forms-listing.js:245 · "v3-ph__st v3-ph__st--bad">' + esc(x.error || T(`
- **Màn** · Thử lại  
  `pages-forms-listing.js:245 · __retry" data-photo-retry="' + i + '">' + esc(T(`
- **Màn** · Xóa ảnh {n}  
  `pages-forms-listing.js:246 · -photo-remove="' + i + '" aria-label="' + esc(T(`
- **Màn** · Thêm ảnh  
  `pages-forms-listing.js:248 · alse') + '">' + I.camera(20) + '<span>' + esc(T(`
- **Màn** · Thêm ảnh căn  
  `pages-forms-listing.js:249 · ple capture="environment" aria-label="' + esc(T(`
- **Màn** · Ảnh đầu là ảnh bìa. Tối đa 20 ảnh.  
  `pages-forms-listing.js:250 · '<p class="v3-ph__note">' + esc(T(`
- **Màn** · Thêm ít nhất 1 ảnh thì nút Đăng căn mới bật.  
  `pages-forms-listing.js:250 · đa 20 ảnh.') + (needOne && !n && !bad ? ' ' + T(`
- **Màn** · Chỉ nhận ảnh JPEG, PNG hoặc WebP.  
  `pages-forms-listing.js:283 ·  || '')) { item.state = 'error'; item.error = T(`
- **Màn** · Ảnh vượt quá 10 MB.  
  `pages-forms-listing.js:284 ·  * 1024) { item.state = 'error'; item.error = T(`
- **Màn** · Đã xóa ảnh khỏi căn.  
  `pages-forms-listing.js:299 · PF.haptic.success(); UI.toast(T(`
- **Màn** · Chưa xóa được ảnh. {reason}  
  `pages-forms-listing.js:300 · (host); notify(); PF.haptic.error(); UI.toast(T(`
- **Màn** · Xóa ảnh cuối? Căn sẽ thiếu ảnh và ẩn khỏi gửi khách.  
  `pages-forms-listing.js:305 · var message = items.length === 1 ? T(`
- **Màn** · Xóa ảnh đã lưu này?  
  `pages-forms-listing.js:305 · i? Căn sẽ thiếu ảnh và ẩn khỏi gửi khách.') : T(`
- **Màn** · Khách chưa thấy mô tả này  
  `pages-forms-listing.js:324 · class="tn-hint" data-desc-unconfirmed>' + esc(T(`
- **Màn** · Cho khách thấy  
  `pages-forms-listing.js:324 · n--soft tn-btn--sm" data-desc-confirm>' + esc(T(`
- **Màn** · Mô tả vừa đổi ở nơi khác  
  `pages-forms-listing.js:351 · if (conflict) { conflict.textContent = T(`
- **Màn** · Không kết nối được. Thử lại nhé.  
  `pages-forms-listing.js:353 · confirmError.textContent = T(`
- **Màn** · Viết lại từ tin gốc  
  `pages-forms-listing.js:366 · oft tn-btn--sm" data-post-description>' + esc(T(`
- **Màn** · Dòng đã bỏ  
  `pages-forms-listing.js:380 · draft.appendChild(el('div', 'tn-hint', T(`
- **Màn** · Thêm lại  
  `pages-forms-listing.js:386 · l('button', 'tn-btn tn-btn--soft tn-btn--sm', T(`
- **Màn** · Giống lời ra lệnh cho máy, đã bỏ và không thêm lại được.  
  `pages-forms-listing.js:397 · line.appendChild(el('div', 'tn-hint is-bad', T(`
- **Màn** · Dùng  
  `pages-forms-listing.js:404 · button', 'tn-btn tn-btn--primary tn-btn--sm', T(`
- **Màn** · Đang soạn mô tả…  
  `pages-forms-listing.js:425 · var busy = el('div', 'desc-busy', T(`
- **Màn** · Có thể trùng căn  
  `pages-forms-listing.js:469 · api.banner('warn', T(`
- **Màn** · Bấm vào một căn để mở căn đó.  
  `pages-forms-listing.js:470 · ength ? '<p class="tn-hint v3-dup__t">' + esc(T(`
- **Màn** · {price}/tháng  
  `pages-forms-listing.js:471 · _EN(UI.fmtPrice(c.price_vnd)), sub = [price ? T(`
- **Màn** · Căn  
  `pages-forms-listing.js:472 · ent(c.id), icon: 'building', label: c.name || T(`
- **Màn** · Cập nhật căn cũ  
  `pages-forms-listing.js:473 · -btn" data-dup-update>' + I.refresh(16) + esc(T(`
- **Màn** · Vẫn tạo mới  
  `pages-forms-listing.js:474 · -btn--soft" data-dup-new>' + I.plus(16) + esc(T(`
- **Màn** · Chưa rõ quận, chọn một quận bên dưới hoặc ở ô trên.  
  `pages-forms-listing.js:486 · s="tn-fr__hint">' + (esc(options.length > 6 ? T(`
- **Màn** · Đường này có tin ở các quận sau, chạm để chọn.  
  `pages-forms-listing.js:486 · ận, chọn một quận bên dưới hoặc ở ô trên.') : T(`
- **Màn** · Đăng căn mới  
  `pages-forms-listing.js:501 · App.route('/listings/new', T(`
- **Màn** · Đăng căn mới  
  `pages-forms-listing.js:509 · polish: true, title: T(`
- **Màn** · Đăng căn  
  `pages-forms-listing.js:509 · olish: true, title: T('Đăng căn mới'), mainText:`
- **Màn** · form thêm căn  
  `pages-forms-listing.js:509 · : T('Đăng căn mới'), mainText: 'Đăng căn', what:`
- **Màn** · Thêm ít nhất 1 ảnh trước khi lưu.  
  `pages-forms-listing.js:521 · h) return {}; picker.flag(); return { photos: T(`
- **Màn** · Căn đang · chờ ảnh · (chưa đăng). Gửi ảnh qua bot để hoàn tất.  
  `pages-forms-listing.js:551 · var savedText = waiting ? T(`
- **Màn** · Căn đã được đăng.  
  `pages-forms-listing.js:551 · ể hoàn tất.') : (res.status === 'submitted' ? T(`
- **Màn** · Căn đã được lưu nhưng chưa đăng.  
  `pages-forms-listing.js:551 · us === 'submitted' ? T('Căn đã được đăng.') : T(`
- **Màn** · Gửi ảnh cho bot  
  `pages-forms-listing.js:552 · var steps = UI.sec(T(`
- **Màn** · Bấm Gửi ảnh qua bot.  
  `pages-forms-listing.js:553 · , 'blue') + '<span class="tn-row__lb">' + esc(T(`
- **Màn** · Gửi tất cả ảnh của căn này một lần.  
  `pages-forms-listing.js:554 · 'orange') + '<span class="tn-row__lb">' + esc(T(`
- **Màn** · Chưa có nút Gửi ảnh qua bot. Mở chat với bot và gửi ảnh của căn này.  
  `pages-forms-listing.js:555 · : '<div class="tn-card">' + UI.note('camera', T(`
- **Màn** · Đã lưu căn  
  `pages-forms-listing.js:556 · return F.doneCard('check', 'green', T(`
- **Màn** · Chờ ảnh  
  `pages-forms-listing.js:557 · '<div>' + UI.pill(waiting ? T(`
- **Màn** · Còn trống  
  `pages-forms-listing.js:557 · '<div>' + UI.pill(waiting ? T('Chờ ảnh') : T(`
- **Màn** · Điểm tin hiện tại · {score}/100  
  `pages-forms-listing.js:558 · '<p class="tn-hint">' + T(`
- **Màn** · còn thiếu: {items}  
  `pages-forms-listing.js:558 · 0</b>', { score: score }) + (missing.length ? T(`
- **Màn** · Thêm căn khác  
  `pages-forms-listing.js:559 · n-btn--quiet" data-again>' + I.plus(16) + esc(T(`
- **Màn** · Gửi ảnh qua bot  
  `pages-forms-listing.js:568 · us === 'pending_info') return { main: { text: T(`
- **Màn** · Xem căn  
  `pages-forms-listing.js:568 · PF.openBotLink(link); } }, secondary: { text: T(`
- **Màn** · Xem căn  
  `pages-forms-listing.js:569 · return { main: { text: T(`
- **Màn** · Sửa căn  
  `pages-forms-listing.js:576 · App.route('/listings/:id/edit', T(`
- **Màn** · Sửa căn  
  `pages-forms-listing.js:592 · polish: true, title: T(`
- **Màn** · Lưu thay đổi  
  `pages-forms-listing.js:592 · polish: true, title: T('Sửa căn'), mainText:`
- **Màn** · thông tin căn  
  `pages-forms-listing.js:592 · e: T('Sửa căn'), mainText: 'Lưu thay đổi', what:`
- **Màn** · Thiếu  
  `pages-forms-listing.js:611 · + (missing.length ? ' · ' + missingLine(missing,`
- **Màn** · Căn đã được sửa ở nơi khác  
  `pages-forms-listing.js:637 · api.banner('warn', T(`
- **Màn** · Những gì __ADDRESS__ đã nhập vẫn còn nguyên.  
  `pages-forms-listing.js:637 · 'warn', T('Căn đã được sửa ở nơi khác'), ADDR(T(`
- **Màn** · Tải lại  
  `pages-forms-listing.js:637 ·  tn-btn--soft tn-btn--sm" data-reload>' + esc(T(`
- **Màn** · Đã cập nhật {n} mục của căn và ảnh.  
  `pages-forms-listing.js:642 · var text = n ? TN(photosSent ?`
- **Màn** · Đã cập nhật {n} mục của căn.  
  `pages-forms-listing.js:642 · osSent ? 'Đã cập nhật {n} mục của căn và ảnh.' :`
- **Màn** · Đã cập nhật ảnh của căn.  
  `pages-forms-listing.js:642 · ập nhật {n} mục của căn.', n) : (photosSent ? T(`
- **Màn** · Những giá trị __ADDRESS__ nhập giống bản đang có.  
  `pages-forms-listing.js:642 · osSent ? T('Đã cập nhật ảnh của căn.') : ADDR(T(`
- **Màn** · Còn thiếu  
  `pages-forms-listing.js:645 · n-hint">' + (left.length ? esc(missingLine(left,`
- **Màn** · Đã đủ các mục bắt buộc.  
  `pages-forms-listing.js:645 · h ? esc(missingLine(left, 'Còn thiếu')) : esc(T(`
- **Màn** · Đã lưu thay đổi  
  `pages-forms-listing.js:646 · otice) + F.doneCard('check', 'green', saved ? T(`
- **Màn** · Không có gì đổi  
  `pages-forms-listing.js:646 · eck', 'green', saved ? T('Đã lưu thay đổi') : T(`
- **Màn** · Chờ ảnh  
  `pages-forms-listing.js:647 · status === 'pending_info' ? '<div>' + UI.pill(T(`

### `webapp/static/v3/pages-forms-more.js` (83)

- **Màn** · Khách  
  `pages-forms-more.js:24 · return { title: T(`
- **Màn** · Chọn khách  
  `pages-forms-more.js:25 · { name: 'client_id', label: T(`
- **Màn** · Chọn khách…  
  `pages-forms-more.js:25 · T('Chọn khách'), type: 'client', placeholder: T(`
- **Màn** · Hoặc gõ tên khách chưa chọn ở trên  
  `pages-forms-more.js:26 · { name: 'client_name', label: T(`
- **Màn** · Tên khách  
  `pages-forms-more.js:26 ·  optional: true, maxlength: 100, placeholder: T(`
- **Màn** · Chọn khách trong danh sách, hoặc gõ tên khách bên dưới  
  `pages-forms-more.js:31 · v.client_name || '').trim()) errs.client_id = T(`
- **Màn** · Đặt lịch xem  
  `pages-forms-more.js:42 · App.route('/viewings/new', TK(`
- **Màn** · Đã hẹn ngày này: {times}  
  `pages-forms-more.js:59 · line.textContent = times.length ? T(`
- **Màn** · Đặt lịch xem  
  `pages-forms-more.js:75 · polish: true, title: TK(`
- **Màn** · Đặt lịch xem  
  `pages-forms-more.js:75 · lịch xem', 'Đặt lịch xem|button'), mainText: TK(`
- **Màn** · form đặt lịch  
  `pages-forms-more.js:75 · TK('Đặt lịch xem', 'Đặt lịch xem|button'), what:`
- **Màn** · Căn xem  
  `pages-forms-more.js:79 · { title: T(`
- **Màn** · Căn (có thể chọn nhiều)  
  `pages-forms-more.js:79 · xem'), fields: [{ name: 'listing_ids', label: T(`
- **Màn** · Chưa chọn căn nào (không bắt buộc)  
  `pages-forms-more.js:79 · ield: 'client_id', optional: true, emptyText: T(`
- **Màn** · Thời gian (giờ Việt Nam)  
  `pages-forms-more.js:80 · { title: T(`
- **Màn** · Ngày  
  `pages-forms-more.js:81 · { name: 'date', label: T(`
- **Màn** · Giờ  
  `pages-forms-more.js:82 · { name: 'time', label: T(`
- **Màn** · Ghi chú  
  `pages-forms-more.js:84 · { title: T(`
- **Màn** · Ghi chú cho buổi xem  
  `pages-forms-more.js:84 · ('Ghi chú'), fields: [{ name: 'notes', label: T(`
- **Màn** · Đã đặt lịch xem  
  `pages-forms-more.js:121 · return F.doneCard('calendarPlus', 'purple', T(`
- **Màn** · Khách  
  `pages-forms-more.js:122 · F.kv([[T(`
- **Màn** · Ngày  
  `pages-forms-more.js:122 · F.kv([[T('Khách'), clientName], [T(`
- **Màn** · Giờ  
  `pages-forms-more.js:122 · soDay(d[1] + '-' + d[2] + '-' + d[3]) : ''], [T(`
- **Màn** · Trùng giờ  
  `pages-forms-more.js:123 · t(20) + '<div class="tn-banner__t"><b>' + esc(T(`
- **Màn** · Khách  
  `pages-forms-more.js:129 · viewing_id]; return v ? esc((v.client_name || T(`
- **Màn** · Xem lịch xem  
  `pages-forms-more.js:134 · return { main: { text: T(`
- **Màn** · Đặt lịch khác  
  `pages-forms-more.js:134 · replace('/viewings'); } }, secondary: { text: T(`
- **Màn** · Phí tính theo số tháng thuê: 6 tháng bằng nửa phí 12 tháng. Bỏ trống = tính 12 tháng.  
  `pages-forms-more.js:149 · p.textContent = T(`
- **Màn** · Điều khoản (chỉ để ghi)  
  `pages-forms-more.js:151 · var old = T(`
- **Màn** · Điều khoản  
  `pages-forms-more.js:153 · .textContent.trim() === old) el.textContent = T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-forms-more.js:168 · App.route('/deals/new', T(`
- **Màn** · Hoa hồng nhận được  
  `pages-forms-more.js:171 · onField = { name: 'commission_amount', label: T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-forms-more.js:173 · polish: true, title: T(`
- **Màn** · Lưu giao dịch  
  `pages-forms-more.js:173 · ue, title: T('Ghi nhận giao dịch'), mainText: T(`
- **Màn** · form giao dịch  
  `pages-forms-more.js:173 · giao dịch'), mainText: T('Lưu giao dịch'), what:`
- **Màn** · Ngày chốt không được ở tương lai.  
  `pages-forms-more.js:176 · reasons: { closed_date: { too_far: T(`
- **Màn** · Ngày chốt chưa đúng.  
  `pages-forms-more.js:176 · gày chốt không được ở tương lai.'), bad_date: T(`
- **Màn** · Căn đã chốt  
  `pages-forms-more.js:187 · { title: T(`
- **Màn** · Chọn căn đã chốt  
  `pages-forms-more.js:187 · chốt'), fields: [{ name: 'listing_id', label: T(`
- **Màn** · Không gắn căn  
  `pages-forms-more.js:187 · gs', multi: false, optional: true, noneLabel: T(`
- **Màn** · Không gắn căn nào  
  `pages-forms-more.js:187 · ue, noneLabel: T('Không gắn căn'), emptyText: T(`
- **Màn** · Số tiền  
  `pages-forms-more.js:188 · { title: T(`
- **Màn** · Ngày chốt  
  `pages-forms-more.js:190 · { name: 'closed_date', label: T(`
- **Màn** · Điều khoản (chỉ để ghi)  
  `pages-forms-more.js:193 · { title: T(`
- **Màn** · Giá thuê mỗi tháng  
  `pages-forms-more.js:194 · { name: 'rent_price_vnd', label: T(`
- **Màn** · Ngày dọn vào  
  `pages-forms-more.js:195 · { name: 'move_in_date', label: T(`
- **Màn** · Thời hạn thuê (tháng)  
  `pages-forms-more.js:196 · { name: 'lease_months', label: T(`
- **Màn** · Gõ số tháng khác  
  `pages-forms-more.js:196 · ', optional: true, maxlength: 3, placeholder: T(`
- **Màn** · Ghi chú  
  `pages-forms-more.js:198 · { title: T(`
- **Màn** · Nội dung ghi chú  
  `pages-forms-more.js:198 · ('Ghi chú'), fields: [{ name: 'notes', label: T(`
- **Màn** · Khoản này đã ghi trước đó  
  `pages-forms-more.js:221 · api.banner('warn', T(`
- **Màn** · Cùng khách và cùng căn đã có giao dịch trong 30 ngày qua nên không ghi thêm lần nữa.  
  `pages-forms-more.js:221 · anner('warn', T('Khoản này đã ghi trước đó'), T(`
- **Màn** · Xem hoa hồng ›  
  `pages-forms-more.js:221 · + '" data-go="/deals" class="v3-link">' + esc(T(`
- **Màn** · Đã ghi nhận giao dịch.  
  `pages-forms-more.js:230 · var noFee = res.fee_state === 'none' ? esc(T(`
- **Màn** · Đã ghi nhận giao dịch. Trong giai đoạn thử nghiệm, phí giới thiệu được miễn.  
  `pages-forms-more.js:230 ·  + ' ' + esc(SV(res.fee_note_vi || '')) : esc(T(`
- **Màn** · Đã ghi giao dịch  
  `pages-forms-more.js:231 · var card = F.doneCard('wallet', 'green', T(`
- **Màn** · Khoản này đang · chờ trả phí giới thiệu · . Chuyển khoản theo hướng dẫn rồi gửi ảnh chứng từ cho bot.  
  `pages-forms-more.js:231 · allet', 'green', T('Đã ghi giao dịch'), fee ? T(`
- **Màn** · Chờ trả phí giới thiệu  
  `pages-forms-more.js:231 · g từ cho bot.') : noFee, fee ? '<div>' + pill(T(`
- **Màn** · Hoa hồng  
  `pages-forms-more.js:233 · var rows = res.commission_vnd != null ? [[T(`
- **Màn** · Giá thuê mỗi tháng  
  `pages-forms-more.js:234 · [[T(`
- **Màn** · Thời hạn thuê (tháng)  
  `pages-forms-more.js:235 · [T(`
- **Màn** · Phí giới thiệu cần chuyển  
  `pages-forms-more.js:237 · [T(`
- **Màn** · Ngân hàng  
  `pages-forms-more.js:238 · [T(`
- **Màn** · Nội dung chuyển khoản  
  `pages-forms-more.js:238 · 'Ngân hàng'), fee.bank], ['MoMo', fee.momo], [T(`
- **Màn** · Khách đã được chuyển sang trạng thái Đã thuê.  
  `pages-forms-more.js:240 · ted' ? '<p class="tn-hint v3-done__n">' + esc(T(`
- **Màn** · Đã chuyển căn sang Đã cho thuê.  
  `pages-forms-more.js:241 · nted ? '<p class="tn-hint v3-done__n">' + esc(T(`
- **Màn** · Xem hoa hồng  
  `pages-forms-more.js:245 · return { main: { text: T(`
- **Màn** · Ghi khoản khác  
  `pages-forms-more.js:245 · pp.replace('/deals'); } }, secondary: { text: T(`
- **Màn** · Sửa hồ sơ  
  `pages-forms-more.js:260 · App.route('/profile/edit', T(`
- **Màn** · Sửa hồ sơ  
  `pages-forms-more.js:263 · polish: true, title: T(`
- **Màn** · Lưu hồ sơ  
  `pages-forms-more.js:263 · polish: true, title: T('Sửa hồ sơ'), mainText:`
- **Màn** · hồ sơ  
  `pages-forms-more.js:263 · le: T('Sửa hồ sơ'), mainText: 'Lưu hồ sơ', what:`
- **Màn** · Tên và cách xưng hô  
  `pages-forms-more.js:265 · { title:`
- **Màn** · Tên hiển thị  
  `pages-forms-more.js:266 · { name: 'name', label:`
- **Màn** · Cách xưng hô  
  `pages-forms-more.js:267 · { name: 'pronoun', label:`
- **Màn** · chị  
  `pages-forms-more.js:267 ·  hô', type: 'chips', options: [['anh', 'Anh'], [`
- **Màn** · Chị  
  `pages-forms-more.js:267 · type: 'chips', options: [['anh', 'Anh'], ['chị',`
- **Màn** · Liên hệ  
  `pages-forms-more.js:268 · { title:`
- **Màn** · Số điện thoại  
  `pages-forms-more.js:269 · { name: 'phone', label:`
- **Màn** · Để trống ô này để bỏ số Zalo.  
  `pages-forms-more.js:270 · tional: true, placeholder: '0905 123 456', hint:`
- **Màn** · Tên, số điện thoại và Zalo hiện trên trang giới thiệu căn gửi khách.  
  `pages-forms-more.js:275 · return { sub: T(`
- **Màn** · Đã lưu hồ sơ  
  `pages-forms-more.js:306 · return F.doneCard('check', 'green', T(`
- **Màn** · Đã cập nhật {n} mục.  
  `pages-forms-more.js:306 · ard('check', 'green', T('Đã lưu hồ sơ'), esc(TN(`

### `webapp/static/v3/pages-forms-tools.js` (45)

- **Màn** · Tên khách  
  `pages-forms-tools.js:11 · var PLACEHOLDERS = [[T(`
- **Màn** · Tên __ADDRESS__  
  `pages-forms-tools.js:11 · 'Tên khách'), '{client_name}'], [UI.addressText(`
- **Màn** · Số phòng  
  `pages-forms-tools.js:11 · ssText('Tên __ADDRESS__'), '{broker_name}'], [T(`
- **Màn** · Khu vực  
  `pages-forms-tools.js:11 · oker_name}'], [T('Số phòng'), '{bedrooms}'], [T(`
- **Màn** · Giá  
  `pages-forms-tools.js:11 · '{bedrooms}'], [T('Khu vực'), '{district}'], [T(`
- **Màn** · Giờ  
  `pages-forms-tools.js:11 · vực'), '{district}'], [T('Giá'), '{price}'], [T(`
- **Màn** · Ngày  
  `pages-forms-tools.js:11 · [T('Giá'), '{price}'], [T('Giờ'), '{time}'], [T(`
- **Màn** · Nội dung mẫu sẽ hiện ở đây.  
  `pages-forms-tools.js:19 · trim()) return '<span class="tn-hint">' + esc(T(`
- **Màn** · Chỗ cần điền lạ: {list}. Mẫu có chỗ cần điền lạ sẽ không lưu được.  
  `pages-forms-tools.js:27 · bad.length ? '<p class="v3-prev__bad">' + esc(T(`
- **Màn** · Mã trong ngoặc nhọn như {client_name} là chỗ bot tự điền khi gửi: {client_name} = tên khách.  
  `pages-forms-tools.js:34 ·  return '<p class="tn-hint v3-ins__h">' + esc(T(`
- **Màn** · Mã trong ngoặc nhọn là chỗ bot tự điền khi gửi: {list}.  
  `pages-forms-tools.js:35 · return '<p class="tn-hint v3-ins__h">' + T(`
- **Màn** · Tên mẫu  
  `pages-forms-tools.js:42 · { name: 'name', label: T(`
- **Màn** · Ví dụ: Nhắc lịch xem nhà  
  `pages-forms-tools.js:42 · ired: true, maxlength: NAME_MAX, placeholder: T(`
- **Màn** · Nội dung  
  `pages-forms-tools.js:43 · { name: 'content', label: T(`
- **Màn** · Viết câu __ADDRESS__ hay gửi. Bấm nhãn bên dưới để chèn chỗ cần điền như tên khách, giá, giờ hẹn.  
  `pages-forms-tools.js:43 · red: true, rows: 7, placeholder: UI.addressText(`
- **Màn** · Chèn chỗ cần điền  
  `pages-forms-tools.js:47 · return UI.sec(T(`
- **Màn** · Chèn {label}  
  `pages-forms-tools.js:48 ·  'data-ins="' + p[1] + '" aria-label="' + esc(T(`
- **Màn** · Bấm nhãn để chèn vào vị trí con trỏ. Khi dùng, nhãn được thay bằng thông tin thật của khách và căn.  
  `pages-forms-tools.js:49 · '</div><p class="tn-hint v3-ins__h">' + esc(T(`
- **Màn** · Xem trước  
  `pages-forms-tools.js:50 · UI.sec(T(`
- **Màn** · Chỉ tô màu các chỗ cần điền. Câu điền thật xem ở trang chi tiết sau khi lưu.  
  `pages-forms-tools.js:51 · '<p class="tn-hint v3-ins__h">' + esc(T(`
- **Màn** · Tối đa {n} ký tự  
  `pages-forms-tools.js:86 · es.name || '').length > NAME_MAX) errs.name = T(`
- **Màn** · Tối đa 2.000 ký tự  
  `pages-forms-tools.js:87 · t || '').length > CONTENT_MAX) errs.content = T(`
- **Màn** · Đã lưu mẫu  
  `pages-forms-tools.js:90 · rd(res) { return F.doneCard('check', 'green', T(`
- **Màn** · Mẫu  
  `pages-forms-tools.js:90 · ưu mẫu'), esc((res.item && res.item.title) || T(`
- **Màn** · Đã đủ số mẫu riêng  
  `pages-forms-tools.js:96 · code === 'limit_reached') { api.banner('bad', T(`
- **Màn** · Bắt buộc nhập  
  `pages-forms-tools.js:102 · var text = it.reason === 'required' ? T(`
- **Màn** · Tối đa {n} ký tự  
  `pages-forms-tools.js:103 · eason === 'too_long' ? (it.field === 'name' ? T(`
- **Màn** · Tối đa 2.000 ký tự  
  `pages-forms-tools.js:103 · e' ? T('Tối đa {n} ký tự', { n: NAME_MAX }) : T(`
- **Màn** · Chỗ cần điền lạ: {list}. Dùng nhãn bên dưới để chèn chỗ cần điền.  
  `pages-forms-tools.js:104 · : it.reason === 'unknown_placeholder' ? T(`
- **Màn** · không nhận ra  
  `pages-forms-tools.js:104 · iền.', { list: (d.values || []).join(', ') || T(`
- **Màn** · Có {n} ô cần sửa  
  `pages-forms-tools.js:109 · api.banner('bad', TN(`
- **Màn** · Sửa các ô màu đỏ rồi bấm {button} lại.  
  `pages-forms-tools.js:109 · .banner('bad', TN('Có {n} ô cần sửa', shown), T(`
- **Màn** · Lưu mẫu  
  `pages-forms-tools.js:109 · ác ô màu đỏ rồi bấm {button} lại.', { button: T(`
- **Màn** · Thêm mẫu  
  `pages-forms-tools.js:113 · App.route('/tools/templates/new', T(`
- **Màn** · Thêm mẫu  
  `pages-forms-tools.js:116 · polish: true, title: T(`
- **Màn** · Lưu mẫu  
  `pages-forms-tools.js:116 · polish: true, title: T('Thêm mẫu'), mainText:`
- **Màn** · form thêm mẫu  
  `pages-forms-tools.js:116 · title: T('Thêm mẫu'), mainText: 'Lưu mẫu', what:`
- **Màn** · Đã lưu mẫu  
  `pages-forms-tools.js:123 · UI.toast(T(`
- **Màn** · Xem mẫu  
  `pages-forms-tools.js:126 · tons: function (res) { return { main: { text: T(`
- **Màn** · Sửa mẫu  
  `pages-forms-tools.js:130 · App.route('/tools/templates/:id/edit', T(`
- **Màn** · Sửa mẫu  
  `pages-forms-tools.js:133 · title: T(`
- **Màn** · Lưu mẫu  
  `pages-forms-tools.js:133 · title: T('Sửa mẫu'), mainText:`
- **Màn** · mẫu  
  `pages-forms-tools.js:133 · title: T('Sửa mẫu'), mainText: 'Lưu mẫu', what:`
- **Màn** · Mẫu này không còn nữa.  
  `pages-forms-tools.js:138 · !it) throw new API.ApiError(404, 'not_found', T(`
- **Màn** · Đã lưu mẫu  
  `pages-forms-tools.js:148 · afterDone: function () { UI.toast(T(`

### `webapp/static/v3/pages-hub.js` (147)

- **Màn** · Miễn phí  
  `pages-hub.js:10 · var TIER = { free:`
- **Màn** · Đã qua giờ hẹn  
  `pages-hub.js:33 · eturn [item.sub_base, item.state === 'past' ? T(`
- **Màn** · Quản lý  
  `pages-hub.js:51 ·  today: UI.skWrap(UI.skCard(70)), nav: UI.sec(T(`
- **Màn** · Hôm nay chưa có việc cần xử lý.  
  `pages-hub.js:81 · return UI.emptyState('building', T(`
- **Màn** · Thêm căn đầu tiên để bắt đầu quản lý nguồn nhà.  
  `pages-hub.js:81 · lding', T('Hôm nay chưa có việc cần xử lý.'), T(`
- **Màn** · Thêm căn đầu tiên  
  `pages-hub.js:82 · gs/new') + '" data-go="/listings/new">' + esc(T(`
- **Màn** · Hôm nay chưa có việc cần xử lý.  
  `pages-hub.js:84 · oday v3-today--quiet">' + UI.note('calendar', T(`
- **Màn** · việc cần xử lý hôm nay  
  `pages-hub.js:87 · '<span class="v3-today__l">' + esc(T(`
- **Màn** · Xem tất cả  
  `pages-hub.js:87 · length > 3 ? '<small>' + U3.secLink('/today', T(`
- **Màn** · Phí cần thanh toán  
  `pages-hub.js:95 · '<span class="v3-due__l">' + esc(T(`
- **Màn** · {n} khoản quá hạn  
  `pages-hub.js:95 · sc(T('Phí cần thanh toán')) + '<small>' + esc(T(`
- **Màn** · Đồng ý điều khoản trước {date}  
  `pages-hub.js:101 · var label = UI.T ? UI.T(`
- **Màn** · Đồng ý điều khoản trước  
  `pages-hub.js:101 · ng ý điều khoản trước {date}', { date: date }) :`
- **Màn** · Chấm cặp danh mục  
  `pages-hub.js:107 ·  to: '/admin/khoreview', icon: 'grid', label: T(`
- **Màn** · Lịch xem  
  `pages-hub.js:109 · { to: '/viewings', icon: 'calendar', label: T(`
- **Màn** · {n} chờ chốt  
  `pages-hub.js:109 · ịch xem'), val: num(c.viewings_pending) > 0 ? T(`
- **Màn** · Bản tin thị trường  
  `pages-hub.js:111 · { to: '/market', icon: 'gauge', label: T(`
- **Màn** · Quản lý căn  
  `pages-hub.js:112 · { to: '/listings', icon: 'building', label: T(`
- **Màn** · Quản lý khách  
  `pages-hub.js:113 · { to: '/clients', icon: 'users', label: T(`
- **Màn** · Hồ sơ  
  `pages-hub.js:114 · { to: '/profile', icon: 'user', label: T(`
- **Màn** · Cài đặt  
  `pages-hub.js:115 ·  to: '/settings', icon: 'settingsHub', label: T(`
- **Màn** · Tin chờ xem  
  `pages-hub.js:124 · canxem: { ic: 'clipboard', acc: 'purple', lab:`
- **Màn** · bot đang giữ  
  `pages-hub.js:124 · pboard', acc: 'purple', lab: 'Tin chờ xem', sub:`
- **Màn** · Chờ chốt  
  `pages-hub.js:125 · _viewings: { ic: 'calendar', acc: 'orange', lab:`
- **Màn** · yêu cầu  
  `pages-hub.js:125 · 'calendar', acc: 'orange', lab: 'Chờ chốt', sub:`
- **Màn** · Cần làm mới  
  `pages-hub.js:127 · stale: { ic: 'refresh', acc: 'teal', lab:`
- **Màn** · căn  
  `pages-hub.js:127 · 'refresh', acc: 'teal', lab: 'Cần làm mới', sub:`
- **Màn** · Thiếu tin  
  `pages-hub.js:129 · missing_info: { ic: 'alert', acc: 'red', lab:`
- **Màn** · căn  
  `pages-hub.js:129 ·  ic: 'alert', acc: 'red', lab: 'Thiếu tin', sub:`
- **Màn** · Bổ sung để căn được đăng  
  `pages-hub.js:129 ·  acc: 'red', lab: 'Thiếu tin', sub: 'căn', wide:`
- **Màn** · Đang tìm căn  
  `pages-hub.js:130 · xbroker: { ic: 'link', acc: 'green', lab:`
- **Màn** · yêu cầu  
  `pages-hub.js:130 ·  'link', acc: 'green', lab: 'Đang tìm căn', sub:`
- **Màn** · {n} căn cần làm mới  
  `pages-hub.js:166 · var HIDDEN_PART = { stale:`
- **Màn** · {n} căn sắp hết ưu tiên  
  `pages-hub.js:166 · RT = { stale: '{n} căn cần làm mới', fresh_soon:`
- **Màn** · {n} thiếu tin  
  `pages-hub.js:166 · h_soon: '{n} căn sắp hết ưu tiên', missing_info:`
- **Màn** · {n} đang tìm căn  
  `pages-hub.js:166 · u tiên', missing_info: '{n} thiếu tin', xbroker:`
- **Màn** · {n} khách cần theo dõi  
  `pages-hub.js:166 · iếu tin', xbroker: '{n} đang tìm căn', followup:`
- **Màn** · Xem tất cả {n} việc  
  `pages-hub.js:171 · o="/today"><span class="hs-all__b"><b>' + esc(T(`
- **Màn** · Hôm nay chưa có việc cần xử lý.  
  `pages-hub.js:179 · eturn { n: 0, html: UI.emptyState('building', T(`
- **Màn** · Thêm căn đầu tiên để bắt đầu quản lý nguồn nhà.  
  `pages-hub.js:179 · lding', T('Hôm nay chưa có việc cần xử lý.'), T(`
- **Màn** · Thêm căn đầu tiên  
  `pages-hub.js:180 · gs/new') + '" data-go="/listings/new">' + esc(T(`
- **Màn** · Hôm nay không có việc gấp  
  `pages-hub.js:182 · ' + UI.ICON.check(20) + '</span><span>' + esc(T(`
- **Màn** · Trang cá nhân  
  `pages-hub.js:197 · gs/kho">' + UI.ICON.shop(16) + '<span>' + esc(T(`
- **Màn** · Chào {name}  
  `pages-hub.js:199 · row--2"><h1 class="hs-greet">' + (first ? esc(T(`
- **Màn** · Xin chào  
  `pages-hub.js:199 ·  esc(T('Chào {name}', { name: first })) : esc(T(`
- **Màn** · Khách  
  `pages-hub.js:204 · -go="' + esc(to) + '">' + UI.avatar(c.name || T(`
- **Màn** · Khách  
  `pages-hub.js:204 ·  '<span class="hs-lr__b"><b>' + esc(c.name || T(`
- **Màn** · Lịch xem  
  `pages-hub.js:211 · { title:`
- **Màn** · Tin và yêu cầu  
  `pages-hub.js:212 · { title:`
- **Màn** · Danh mục căn  
  `pages-hub.js:213 · { title:`
- **Màn** · Hôm nay không có việc gấp  
  `pages-hub.js:223 ·  (!rows.length) return UI.emptyState('check', T(`
- **Màn** · Việc mới sẽ hiện ở đây khi có khách hoặc căn cần xử lý.  
  `pages-hub.js:223 · tate('check', T('Hôm nay không có việc gấp'), T(`
- **Màn** · Việc hôm nay  
  `pages-hub.js:224 · var head = '<h1 class="v3-h1 hs-tvh">' + esc(T(`
- **Màn** · {n} việc  
  `pages-hub.js:224 · "hs-tvs">' + esc(compactDay(d.date) + ' · ' + T(`
- **Màn** · Việc hôm nay  
  `pages-hub.js:231 · App.route('/today', T(`
- **Màn** · Việc hôm nay  
  `pages-hub.js:232 · ge v3-page hs-tv"><h1 class="sr-only">' + esc(T(`
- **Màn** · việc hôm nay  
  `pages-hub.js:234 · { return API.today(); }, todayScreen, { what: T(`
- **Màn** · Chào mừng đến TrueNest  
  `pages-hub.js:241 · n-empty v3-welcome" role="status"><h2>' + esc(T(`
- **Màn** · Mở chat bot để bắt đầu tài khoản môi giới.  
  `pages-hub.js:241 · 'Chào mừng đến TrueNest')) + '</h2><p>' + esc(T(`
- **Màn** · ">Mở chat bot  
  `pages-hub.js:242 · -btn" data-open-bot="' + esc(d.bot_link || '') +`
- **Màn** · Quản lý  
  `pages-hub.js:270 · nav.innerHTML = UI.sec(T(`
- **Màn** · Khách cần căn  
  `pages-hub.js:280 · ec(UI.lang() === 'en' ? T('Khách cần căn|hub') :`
- **Màn** · Xem cả {n}  
  `pages-hub.js:280 ·  cần căn', total > 2 ? U3.secLink('/clients', T(`
- **Màn** · Quản lý  
  `pages-hub.js:282 · nav.innerHTML = UI.sec(T(`
- **Màn** · Quản lý  
  `pages-hub.js:284 · ().then(function (k) { nav.innerHTML = UI.sec(T(`
- **Màn** · Gửi tin căn đầu tiên  
  `pages-hub.js:292 · [`
- **Màn** · Chuyển tiếp tin Zalo hoặc Facebook cho bot  
  `pages-hub.js:292 · ['Gửi tin căn đầu tiên',`
- **Màn** · Thêm khách cần căn  
  `pages-hub.js:293 · [`
- **Màn** · Ngân sách, khu vực, số phòng  
  `pages-hub.js:293 · ['Thêm khách cần căn',`
- **Màn** · Gửi căn hợp cho khách  
  `pages-hub.js:294 · [`
- **Màn** · Bot gợi ý, chọn rồi gửi  
  `pages-hub.js:294 · ['Gửi căn hợp cho khách',`
- **Màn** · Chào mừng đến TrueNest  
  `pages-hub.js:300 · + '</span><h1 class="v3-h1 v3-center">' + esc(T(`
- **Màn** · Gửi tin căn cho bot, app tự sắp xếp. Ba bước là xong.  
  `pages-hub.js:301 · '<p class="v3-lede">' + esc(T(`
- **Màn** · Đăng căn đầu tiên  
  `pages-hub.js:302 · n-bot="' + esc(d.bot_link || '') + '">' + esc(T(`
- **Màn** · Để sau  
  `pages-hub.js:303 · ss="v3-bbtn v3-bbtn--soft" data-later>' + esc(T(`
- **Màn** · Chào mừng  
  `pages-hub.js:305 · App.route('/welcome', T(`
- **Màn** · Chào mừng  
  `pages-hub.js:306 ·  v3-welcome-page"><h1 class="sr-only">' + esc(T(`
- **Màn** · màn chào  
  `pages-hub.js:312 · }, { what: T(`
- **Màn** · Còn trống  
  `pages-hub.js:325 · { key: 'open', v: num(d.listed_count), label: T(`
- **Màn** · Đang giao dịch  
  `pages-hub.js:326 · num(c.negotiating) + num(c.deposited), label: T(`
- **Màn** · Đã cho thuê  
  `pages-hub.js:327 · { key: 'rented', v: num(c.rented), label: T(`
- **Màn** · Chưa đăng / hết hạn  
  `pages-hub.js:328 ·  num(c.pending_info) + num(c.expired), label: T(`
- **Màn** · Trạng thái căn  
  `pages-hub.js:330 · return UI.sec(T(`
- **Màn** · căn  
  `pages-hub.js:331 · nut({ segs: segs, center: total, centerLabel: T(`
- **Màn** · {n} căn  
  `pages-hub.js:331 · , center: total, centerLabel: T('căn'), aria: T(`
- **Màn** · Hôm nay  
  `pages-hub.js:335 · if (!vs.length) return UI.sec(T(`
- **Màn** · Hôm nay chưa có buổi xem nào.  
  `pages-hub.js:335 · ass="tn-card v3-card">' + UI.note('calendar', T(`
- **Màn** · Hôm nay  
  `pages-hub.js:336 · return UI.sec(T(`
- **Màn** · Buổi xem  
  `pages-hub.js:337 · s', icon: 'calendar', label: v.client_name || T(`
- **Màn** · Hôm nay  
  `pages-hub.js:340 · var RANGES = [['today',`
- **Màn** · so với hôm qua  
  `pages-hub.js:340 · var RANGES = [['today', 'Hôm nay',`
- **Màn** · 7 ngày  
  `pages-hub.js:340 ·  [['today', 'Hôm nay', 'so với hôm qua'], ['7d',`
- **Màn** · so với 7 ngày trước  
  `pages-hub.js:340 · , 'Hôm nay', 'so với hôm qua'], ['7d', '7 ngày',`
- **Màn** · 30 ngày  
  `pages-hub.js:340 · ['7d', '7 ngày', 'so với 7 ngày trước'], ['30d',`
- **Màn** · so với 30 ngày trước  
  `pages-hub.js:340 · gày', 'so với 7 ngày trước'], ['30d', '30 ngày',`
- **Màn** · tăng  
  `pages-hub.js:345 ·  'tn-s-urgent' : 'tn-s-rented', word = T(n > 0 ?`
- **Màn** · giảm  
  `pages-hub.js:345 · 'tn-s-rented', word = T(n > 0 ? 'tăng' : n < 0 ?`
- **Màn** · không đổi  
  `pages-hub.js:345 · ted', word = T(n > 0 ? 'tăng' : n < 0 ? 'giảm' :`
- **Màn** · Khoảng thời gian  
  `pages-hub.js:354 · s="v3-seg" role="tablist" aria-label="' + esc(T(`
- **Màn** · Căn đang đăng  
  `pages-hub.js:362 · tings', icon: 'building', acc: 'blue', label: T(`
- **Màn** · trong danh mục  
  `pages-hub.js:362 · num(d.listed_count) || num(c.listings), hint: T(`
- **Màn** · Khách cần căn  
  `pages-hub.js:363 · lients', icon: 'users', acc: 'orange', label: T(`
- **Màn** · {n} cần theo dõi  
  `pages-hub.js:363 ·  num(d.open_clients_total), hint: fu.length ? T(`
- **Màn** · đang chờ căn  
  `pages-hub.js:363 · h ? T('{n} cần theo dõi', { n: fu.length }) : T(`
- **Màn** · Lịch xem  
  `pages-hub.js:364 · ngs', icon: 'calendar', acc: 'purple', label: T(`
- **Màn** · sắp tới  
  `pages-hub.js:364 · xem'), value: num(c.viewings_upcoming), hint: T(`
- **Màn** · Hoa hồng đã chốt  
  `pages-hub.js:365 ·  '/deals', icon: 'card', acc: 'green', label: T(`
- **Màn** · tháng này  
  `pages-hub.js:365 · fmtMoney(ms.total_commission_vnd || 0), hint: T(`
- **Màn** · Căn đang đăng  
  `pages-hub.js:368 · tings', icon: 'building', acc: 'blue', label: T(`
- **Màn** · căn mới  
  `pages-hub.js:368 ·  t('listings').series }, t('listings').delta, T(`
- **Màn** · Khách cần căn  
  `pages-hub.js:369 · lients', icon: 'users', acc: 'orange', label: T(`
- **Màn** · khách mới  
  `pages-hub.js:369 · s: t('clients').series }, t('clients').delta, T(`
- **Màn** · Lịch xem  
  `pages-hub.js:370 · ngs', icon: 'calendar', acc: 'purple', label: T(`
- **Màn** · Hoa hồng đã chốt  
  `pages-hub.js:371 ·  '/deals', icon: 'card', acc: 'green', label: T(`
- **Màn** · Khách xem căn của __ADDRESS__  
  `pages-hub.js:383 · title:`
- **Màn** · Lượt mở link  
  `pages-hub.js:384 · opens:`
- **Màn** · Bấm liên hệ  
  `pages-hub.js:385 · taps:`
- **Màn** · Đặt lịch xem  
  `pages-hub.js:386 · bookings:`
- **Màn** · {call} gọi · {zalo} Zalo  
  `pages-hub.js:387 · tapsSub:`
- **Màn** · Xem nhiều, chưa ai đặt lịch  
  `pages-hub.js:388 · hotHead:`
- **Màn** · {n} lượt mở · 0 lịch hẹn · 7 ngày  
  `pages-hub.js:389 · hotL2:`
- **Màn** · lượt mở  
  `pages-hub.js:390 · hotUnit:`
- **Màn** · Giá cao hơn thị trường ~{x}%  
  `pages-hub.js:391 · hintPrice:`
- **Màn** · Mới có {n} ảnh  
  `pages-hub.js:392 · hintPhotos:`
- **Màn** · Khách mở nhưng chưa hẹn  
  `pages-hub.js:393 · hintSend:`
- **Màn** · Chưa có khách mở link nào trong khoảng này. Gửi căn cho khách để bắt đầu thấy số.  
  `pages-hub.js:394 · empty:`
- **Màn** · Gửi căn cho khách  
  `pages-hub.js:395 · emptyBtn:`
- **Màn** · Khách của __ADDRESS__ đã mở link  
  `pages-hub.js:396 · clientsHead:`
- **Màn** · Mở {n} lần · bấm liên hệ {m} lần  
  `pages-hub.js:397 · clientL2:`
- **Màn** · Tên chỉ hiện với khách __ADDRESS__ tự thêm và gửi link. Lượt khác chỉ đếm số, không biết ai xem. Không tính lượt __ADDRESS__ mở từ mini app.  
  `pages-hub.js:398 · note:`
- **Màn** · Hoa hồng ghi nhận  
  `pages-hub.js:456 · var head = UI.sec(T(`
- **Màn** · Chưa ghi deal nào trong khoảng này.  
  `pages-hub.js:458 · class="tn-card tn-chart">' + UI.note('chart', T(`
- **Màn** · Hoa hồng ghi nhận theo cột, tổng {total}  
  `pages-hub.js:462 ·  v3-feebars" data-fee-chart>' + UI.bars(data, T(`
- **Màn** · Thị trường  
  `pages-hub.js:465 · var market = UI.sec(T(`
- **Màn** · Bản tin thị trường  
  `pages-hub.js:465 · U3.row({ to: '/market', icon: 'chart', label: T(`
- **Màn** · Việc nên làm, xu hướng và số liệu giá  
  `pages-hub.js:465 · 'chart', label: T('Bản tin thị trường'), sub: T(`
- **Màn** · Thị trường  
  `pages-hub.js:471 · if (d.dashboard_locked) return UI.sec(T(`
- **Màn** · Bản tin thị trường  
  `pages-hub.js:471 · U3.row({ to: '/market', icon: 'chart', label: T(`
- **Màn** · Việc nên làm, xu hướng và số liệu giá  
  `pages-hub.js:471 · 'chart', label: T('Bản tin thị trường'), sub: T(`
- **Màn** · Không tải được {what}  
  `pages-hub.js:477 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Chưa có số liệu  
  `pages-hub.js:478 · empty: UI.emptyState('chart', T(`
- **Màn** · Số liệu sẽ hiện khi __ADDRESS__ có căn hoặc lịch xem.  
  `pages-hub.js:478 · 'chart', T('Chưa có số liệu'), UI.addressText(T(`
- **Màn** · Thêm căn đầu tiên  
  `pages-hub.js:479 · gs/new') + '" data-go="/listings/new">' + esc(T(`
- **Màn** · bản tin  
  `pages-hub.js:522 · ctx.el.innerHTML = UI.errorState(error,`
- **Màn** · Bản tin thị trường  
  `pages-hub.js:530 · App.route('/market',`
- **Màn** · Bản tin thị trường  
  `pages-hub.js:531 · App.route('/market/thitruong',`
- **Màn** · Bản tin thị trường  
  `pages-hub.js:532 · App.route('/market/solieu',`

### `webapp/static/v3/pages-listings.js` (281)

- **Màn** · Còn trống  
  `pages-listings.js:10 · var STATUS_LABEL = { active:`
- **Màn** · Chờ bổ sung  
  `pages-listings.js:10 · r STATUS_LABEL = { active: 'Còn trống', waiting:`
- **Màn** · Đã thuê  
  `pages-listings.js:10 · ve: 'Còn trống', waiting: 'Chờ bổ sung', rented:`
- **Màn** · 3PN trở lên  
  `pages-listings.js:11 · .bed || String)((window.TrueNestUI.T || String)(`
- **Màn** · Còn trống  
  `pages-listings.js:39 · { s: 'submitted', label:`
- **Màn** · Đang thương lượng  
  `pages-listings.js:40 · { s: 'negotiating', label:`
- **Màn** · Đã cọc  
  `pages-listings.js:41 · { s: 'deposited', label:`
- **Màn** · Đã thuê  
  `pages-listings.js:42 · { s: 'rented', label:`
- **Màn** · Chưa chắc còn trống  
  `pages-listings.js:43 · { s: 'uncertain', label:`
- **Màn** · Có thể trùng căn khác  
  `pages-listings.js:53 · var base = pd.label_vi ||`
- **Màn** · Có thể trùng căn {name}  
  `pages-listings.js:54 · le && /^Có thể trùng căn /.test(base)) return T(`
- **Màn** · Xem ở Cần xem  
  `pages-listings.js:64 · n-btn tn-btn--text" data-act="dup-cx">' + esc(T(`
- **Màn** · So sánh  
  `pages-listings.js:65 · n-btn tn-btn--text" data-act="dup-cx">' + esc(T(`
- **Màn** · Đã chuyển trạng thái sang Đã thuê.  
  `pages-listings.js:70 · var h = '<p class="tn-hint">' + esc(T(`
- **Màn** · ⚠️ Căn này còn {n} lịch xem sắp tới:  
  `pages-listings.js:73 · += '<div class="tn-card"><p><b>' + esc(EN_ ? TN(`
- **Màn** · khách  
  `pages-listings.js:74 · e(v.scheduled_at) + ' · ' + (v.client_name || T(`
- **Màn** · Hủy lịch xem  
  `pages-listings.js:75 · t" data-vw-cancel="' + esc(v.id) + '">' + esc(T(`
- **Màn** · Căn đã cho thuê. __ADDRESS__ có muốn hủy các lịch xem này không ạ? Em chưa hủy lịch hay thông báo cho khách.  
  `pages-listings.js:76 · .join('') + '<p class="tn-hint">' + esc(EN_ ? T(`
- **Màn** · Có phải khách {names} thuê căn này không ạ?  
  `pages-listings.js:80 · h += '<div class="tn-card"><p>' + esc(EN_ ? T(`
- **Màn** · khách  
  `pages-listings.js:80 · ames: who.map(function (c) { return c.name || T(`
- **Màn** · Đúng, khách {name}  
  `pages-listings.js:81 · ="' + esc(c.request_id) + '">' + esc(c.name ? T(`
- **Màn** · Đúng, khách  
  `pages-listings.js:81 · ? T('Đúng, khách {name}', { name: c.name }) : T(`
- **Màn** · Không, khách khác  
  `pages-listings.js:82 · lass="tn-btn tn-btn--soft" data-rb="">' + esc(T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-listings.js:84 · -btn tn-btn--primary" data-deal-offer>' + esc(T(`
- **Màn** · Trạng thái tin  
  `pages-listings.js:91 · UI.sheet(T(`
- **Màn** · Xác nhận còn trống  
  `pages-listings.js:93 ·  'data-do="refresh"', icon: 'refresh', label: T(`
- **Màn** · Báo tin vẫn còn trống để tin không bị coi là cũ  
  `pages-listings.js:93 · efresh', label: T('Xác nhận còn trống'), sub: T(`
- **Màn** · Xóa tin  
  `pages-listings.js:98 · eleted"', icon: 'close', danger: true, label: T(`
- **Màn** · Tin biến khỏi danh sách  
  `pages-listings.js:98 · ose', danger: true, label: T('Xóa tin'), sub: T(`
- **Màn** · Đang xử lý…  
  `pages-listings.js:104 · function waiting() { if (busy) { UI.toast(T(`
- **Màn** · Đã xác nhận còn trống  
  `pages-listings.js:114 · _vi && r.velocity_flagged ? T(r.warning_vi) : T(`
- **Màn** · Đã xóa tin  
  `pages-listings.js:123 · ok(s === 'deleted' ? T(`
- **Màn** · Đã đổi trạng thái  
  `pages-listings.js:123 · ok(s === 'deleted' ? T('Đã xóa tin') : T(`
- **Màn** · Hủy lịch xem này? Lịch sẽ chuyển sang Đã hủy.  
  `pages-listings.js:137 · PF.confirm(T(`
- **Màn** · Đã hủy lịch xem  
  `pages-listings.js:140 · (); vw.closest('.tn-card').remove(); UI.toast(T(`
- **Màn** · Đã ghi nhận  
  `pages-listings.js:150 ·  PF.haptic.success(); card.remove(); UI.toast(T(`
- **Màn** · Xóa tin này? Tin sẽ biến khỏi danh sách.  
  `pages-listings.js:157 · if (s === 'deleted') PF.confirm(T(`
- **Màn** · Còn trống  
  `pages-listings.js:165 · { k: 'status', v: 'active', label:`
- **Màn** · Sắp trống  
  `pages-listings.js:166 · { k: 'flag', v: 'soon', label:`
- **Màn** · Cần chú ý  
  `pages-listings.js:167 · { k: 'flag', v: 'attn', label:`
- **Màn** · Đã thuê  
  `pages-listings.js:168 · { k: 'status', v: 'rented', label:`
- **Màn** · Nuôi thú cưng  
  `pages-listings.js:169 · { k: 'pet', v: '1', label:`
- **Màn** · Sắp trống  
  `pages-listings.js:177 · ue) return { key: 'soon', dot: 'soon', label: T(`
- **Màn** · Cần chú ý  
  `pages-listings.js:178 · ) return { key: 'urgent', dot: 'attn', label: T(`
- **Màn** · Còn trống  
  `pages-listings.js:179 · === 'open' ? (UI.availText(l.availability) || T(`
- **Màn** · Đất {land} · Sàn {floor} m²  
  `pages-listings.js:197 · if (bothAreas(l)) return T(`
- **Màn** · hôm nay  
  `pages-listings.js:246 ·  : '') + '">' + (Number(l.age_days) < 1 ? esc(T(`
- **Màn** · {n} ngày  
  `pages-listings.js:246 · ber(l.age_days) < 1 ? esc(T('hôm nay')) : esc(T(`
- **Màn** · Chưa có giá  
  `pages-listings.js:250 · rice ? '' : ' is-none') + '">' + esc(price || T(`
- **Màn** · Thiếu:  
  `pages-listings.js:256 · return T(`
- **Màn** · Chọn {title}  
  `pages-listings.js:269 · ia-disabled="' + bad + '" aria-label="' + esc(T(`
- **Màn** · Quản lý căn  
  `pages-listings.js:282 · App.route('/listings', function () { return T(`
- **Màn** · Tìm theo tên hoặc khu vực  
  `pages-listings.js:294 · type="search" id="search" aria-label="' + esc(T(`
- **Màn** · Tìm theo tên, khu vực…  
  `pages-listings.js:294 · tên hoặc khu vực')) + '" placeholder="' + esc(T(`
- **Màn** · Bộ lọc  
  `pages-listings.js:295 · s="v3-sq" id="filter-btn" aria-label="' + esc(T(`
- **Màn** · Chọn để gửi  
  `pages-listings.js:296 · "v3-sq" data-select-start aria-label="' + esc(T(`
- **Màn** · Chọn để gửi  
  `pages-listings.js:296 · ' + esc(T('Chọn để gửi')) + '" title="' + esc(T(`
- **Màn** · Thêm căn  
  `pages-listings.js:297 · " data-go="/listings/new" aria-label="' + esc(T(`
- **Màn** · Thêm căn  
  `pages-listings.js:297 · l="' + esc(T('Thêm căn')) + '" title="' + esc(T(`
- **Màn** · Căn đã gửi  
  `pages-listings.js:300 · U3.row({ to: '/shares', icon: 'share', label: T(`
- **Màn** · Bài đăng sẵn  
  `pages-listings.js:301 · to: '/tools/marketing', icon: 'image', label: T(`
- **Màn** · Đã ẩn {n} căn khỏi trang công khai. Hiện lại ở Cài đặt › Trang Môi giới cá nhân của tôi › Căn ẩn khỏi trang.  
  `pages-listings.js:328 · if (!show) UI.toast(T(`
- **Màn** · {lo} – {hi} tr/tháng  
  `pages-listings.js:377 · c.push({ key: 'price', label: lo && hi ? T(`
- **Màn** · Từ {lo} tr/tháng  
  `pages-listings.js:377 ·  – {hi} tr/tháng', { lo: lo, hi: hi }) : lo ? T(`
- **Màn** · Đến {hi} tr/tháng  
  `pages-listings.js:377 · }) : lo ? T('Từ {lo} tr/tháng', { lo: lo }) : T(`
- **Màn** · Thiếu thông tin  
  `pages-listings.js:394 · chipsEl.innerHTML = chip(T(`
- **Màn** · Bỏ lọc {label}  
  `pages-listings.js:394 · ttrs: 'id="missing-clear" aria-label="' + esc(T(`
- **Màn** · Thiếu thông tin  
  `pages-listings.js:394 · a-label="' + esc(T('Bỏ lọc {label}', { label: T(`
- **Màn** · Đang xem {n} căn được gửi  
  `pages-listings.js:399 · h += chip(TN(`
- **Màn** · Bỏ lọc  
  `pages-listings.js:400 · chip(T(`
- **Màn** · Bỏ lọc danh sách căn được gửi  
  `pages-listings.js:400 ·  { attrs: 'id="ids-clear" aria-label="' + esc(T(`
- **Màn** · Tất cả  
  `pages-listings.js:402 · h += chip(T(`
- **Màn** · Xem tất cả  
  `pages-listings.js:402 ·  '', attrs: 'data-q="all" aria-label="' + esc(T(`
- **Màn** · Lọc {label}  
  `pages-listings.js:407 · + '" data-v="' + q.v + '" aria-label="' + esc(T(`
- **Màn** · Bỏ lọc {label}  
  `pages-listings.js:410 · : 'data-k="' + c.key + '" aria-label="' + esc(T(`
- **Màn** · Xóa tất cả  
  `pages-listings.js:413 · ton" class="v3-chip" id="chips-clear">' + esc(T(`
- **Màn** · Bộ lọc, {n} đang chọn  
  `pages-listings.js:418 · filterBtn.setAttribute('aria-label', badge ? T(`
- **Màn** · Bộ lọc  
  `pages-listings.js:418 ·  ? T('Bộ lọc, {n} đang chọn', { n: badge }) : T(`
- **Màn** · {n} căn gửi được  
  `pages-listings.js:428 · sum.innerHTML = n ? '<b>' + esc(TN(`
- **Màn** · Hiển thị {a} / {b} căn gửi được  
  `pages-listings.js:429 · footEl.innerHTML = n ? esc(T(`
- **Màn** · {n} căn khớp bộ lọc  
  `pages-listings.js:433 ·  = count ? (anyFilter() ? (EN_ ? '<b>' + esc(TN(`
- **Màn** · căn · khớp bộ lọc  
  `pages-listings.js:433 · khớp bộ lọc', count)) + '</b>' : '<b>' + count +`
- **Màn** · {n} căn  
  `pages-listings.js:433 · ount + ' căn</b> khớp bộ lọc') : '<b>' + esc(TN(`
- **Màn** · Hiển thị {a} / {b} căn  
  `pages-listings.js:434 · innerHTML = items.length && !state.flag ? esc(T(`
- **Màn** · Bộ lọc  
  `pages-listings.js:474 · UI.sheet(T(`
- **Màn** · Tất cả  
  `pages-listings.js:478 · utton" data-v="" aria-pressed="false">' + esc(T(`
- **Màn** · Tình trạng  
  `pages-listings.js:485 · seg(T(`
- **Màn** · Còn trống  
  `pages-listings.js:485 · seg(T('Tình trạng'), 'status', [['active',`
- **Màn** · Chờ bổ sung  
  `pages-listings.js:485 ·  'status', [['active', 'Còn trống'], ['waiting',`
- **Màn** · Đã thuê  
  `pages-listings.js:485 ·  trống'], ['waiting', 'Chờ bổ sung'], ['rented',`
- **Màn** · Phòng ngủ  
  `pages-listings.js:486 · seg(T(`
- **Màn** · Khu vực  
  `pages-listings.js:487 · (dOpts.length ? seg(T(`
- **Màn** · Giá thuê (triệu/tháng)  
  `pages-listings.js:488 · ss="field"><span class="field__label">' + esc(T(`
- **Màn** · Từ  
  `pages-listings.js:489 · imal" min="0" step="0.5" placeholder="' + esc(T(`
- **Màn** · Giá từ, triệu mỗi tháng  
  `pages-listings.js:489 · er="' + esc(T('Từ')) + '" aria-label="' + esc(T(`
- **Màn** · Đến  
  `pages-listings.js:490 · imal" min="0" step="0.5" placeholder="' + esc(T(`
- **Màn** · Giá đến, triệu mỗi tháng  
  `pages-listings.js:490 · r="' + esc(T('Đến')) + '" aria-label="' + esc(T(`
- **Màn** · Khác  
  `pages-listings.js:491 · ss="field"><span class="field__label">' + esc(T(`
- **Màn** · Nuôi thú cưng  
  `pages-listings.js:491 · pet" aria-pressed="' + state.pet + '">' + esc(T(`
- **Màn** · Xóa bộ lọc  
  `pages-listings.js:492 · ype="button" class="btn" id="f-reset">' + esc(T(`
- **Màn** · Áp dụng  
  `pages-listings.js:492 · class="btn btn--primary" id="f-apply">' + esc(T(`
- **Màn** · Đã chọn  
  `pages-listings.js:525 · return '<div class="v3-selhead"><b>' + esc(T(`
- **Màn** · Hủy  
  `pages-listings.js:525 · ton" class="v3-tb" data-select-cancel>' + esc(T(`
- **Màn** · Không có căn nào khớp  
  `pages-listings.js:536 · ? UI.emptyState('search', T(`
- **Màn** · Thử bỏ bớt bộ lọc hoặc đổi từ khoá.  
  `pages-listings.js:536 · tyState('search', T('Không có căn nào khớp'), T(`
- **Màn** · Chưa có căn nào  
  `pages-listings.js:537 · : UI.emptyState('building', T(`
- **Màn** · Nhập căn đầu tiên tại đây, rồi gửi ảnh qua bot.  
  `pages-listings.js:537 · .emptyState('building', T('Chưa có căn nào'), T(`
- **Màn** · Thêm căn  
  `pages-listings.js:538 ·  data-go="/listings/new">' + I.plus(16) + esc(T(`
- **Màn** · danh sách căn gửi được  
  `pages-listings.js:541 · + (sendLoad === 'error' ? UI.errorState(sendErr,`
- **Màn** · Chưa có căn nào gửi được  
  `pages-listings.js:545 · UI.emptyState('send', T(sendEmptyTitle ||`
- **Màn** · Bật công tắc để xem các căn cũ.  
  `pages-listings.js:545 ·  'Chưa có căn nào gửi được'), T(sendEmptyTitle ?`
- **Màn** · Chỉ căn đang đăng mới gửi được cho khách.  
  `pages-listings.js:545 · EmptyTitle ? 'Bật công tắc để xem các căn cũ.' :`
- **Màn** · Xem thêm ({n} căn)  
  `pages-listings.js:558 · e="button" class="v3-more" data-more>' + esc(TN(`
- **Màn** · danh sách căn  
  `pages-listings.js:591 · Html = null; listEl.innerHTML = UI.errorState(e,`
- **Màn** · Căn này chưa gửi được: cần đang đăng, có giá và có ảnh.  
  `pages-listings.js:618 · PF.haptic.error(); UI.toast(T(`
- **Màn** · Tối đa {max} căn; bỏ chọn một căn trước  
  `pages-listings.js:624 · selectToast = T(`
- **Màn** · Tiếp ({n})  
  `pages-listings.js:665 · return { main: { text: T(`
- **Màn** · Hiện lại trên trang công khai  
  `pages-listings.js:667 · } }, secondary: { text: T(allSelectedHidden() ?`
- **Màn** · Ẩn khỏi trang công khai  
  `pages-listings.js:667 · ctedHidden() ? 'Hiện lại trên trang công khai' :`
- **Màn** · Giá thuê  
  `pages-listings.js:677 · UI.sheet(T(`
- **Màn** · Giá thuê mỗi tháng (đồng)  
  `pages-listings.js:679 · l class="field__label" for="price-in">' + esc(T(`
- **Màn** · Ví dụ 13tr hoặc 12,5tr  
  `pages-listings.js:680 · imal" autocomplete="off" placeholder="' + esc(T(`
- **Màn** · Đang là {price}  
  `pages-listings.js:681 · (cur ? '<p class="tn-hint">' + esc(T(`
- **Màn** · Lưu  
  `pages-listings.js:683 · ss="btn btn--primary" data-price-save>' + esc(T(`
- **Màn** · Nhập giá thuê trước khi lưu.  
  `pages-listings.js:690 · if (!raw) { PF.haptic.error(); fail(T(`
- **Màn** · Đang lưu…  
  `pages-listings.js:691 ·  true; btn.disabled = true; btn.textContent = T(`
- **Màn** · Đã cập nhật giá thuê  
  `pages-listings.js:693 · se; PF.haptic.success(); sh.close(); UI.toast(T(`
- **Màn** · Lưu  
  `pages-listings.js:695 · alse; btn.disabled = false; btn.textContent = T(`
- **Màn** · Đang tải  
  `pages-listings.js:717 · eturn '<div role="status" aria-label="' + esc(T(`
- **Màn** · Chưa có  
  `pages-listings.js:725 · return row ? { value: T(`
- **Màn** · Thêm {label} để tăng điểm chất lượng tin (+{points} điểm)  
  `pages-listings.js:727 ·  return x && x.missing ? ' data-tip="' + esc(TN(`
- **Màn** · Bổ sung thông tin này  
  `pages-listings.js:731 · 'alert', label: T(rec.label), sub: T(q.reason ||`
- **Màn** · Nên thêm  
  `pages-listings.js:733 · var moreHtml = more.length ? UI.sec(T(`
- **Màn** · Đã đủ  
  `pages-listings.js:736 · sub: r.ok ? T(`
- **Màn** · Tổng điểm  
  `pages-listings.js:737 · })) + '<div class="tn-score-total">' + esc(T(`
- **Màn** · /tháng  
  `pages-listings.js:739 · undefined || v === '' ? '' : UI.fmtMoney(v) + T(`
- **Màn** · Bắc  
  `pages-listings.js:740 · function fmtDirection(v) { return T(({ north:`
- **Màn** · Đông Bắc  
  `pages-listings.js:740 · rection(v) { return T(({ north:'Bắc', northeast:`
- **Màn** · Đông  
  `pages-listings.js:740 · rn T(({ north:'Bắc', northeast:'Đông Bắc', east:`
- **Màn** · Đông Nam  
  `pages-listings.js:740 · ', northeast:'Đông Bắc', east:'Đông', southeast:`
- **Màn** · Tây Nam  
  `pages-listings.js:740 · ', southeast:'Đông Nam', south:'Nam', southwest:`
- **Màn** · Tây  
  `pages-listings.js:740 · ng Nam', south:'Nam', southwest:'Tây Nam', west:`
- **Màn** · Tây Bắc  
  `pages-listings.js:740 · am', southwest:'Tây Nam', west:'Tây', northwest:`
- **Màn** · Căn hộ  
  `pages-listings.js:741 · function fmtType(v) { return T(({ apartment:`
- **Màn** · Nhà  
  `pages-listings.js:741 · T(({ apartment:'Căn hộ', studio:'Studio', house:`
- **Màn** · Biệt thự  
  `pages-listings.js:741 · t:'Căn hộ', studio:'Studio', house:'Nhà', villa:`
- **Màn** · Phòng  
  `pages-listings.js:741 · o:'Studio', house:'Nhà', villa:'Biệt thự', room:`
- **Màn** · Vui lòng xác nhận khu vực để hiển thị vị trí gần đúng.  
  `pages-listings.js:749 · if (h.kind === 'confirm_area') return T(`
- **Màn** · phường  
  `pages-listings.js:750 · var what = h.kind === 'add_ward' ?`
- **Màn** · tên tòa nhà  
  `pages-listings.js:750 · d_ward' ? 'phường' : h.kind === 'add_building' ?`
- **Màn** · tên đường  
  `pages-listings.js:750 · ing' ? 'tên tòa nhà' : h.kind === 'add_street' ?`
- **Màn** · Thêm  
  `pages-listings.js:752 · return pts ? T(`
- **Màn** · để có vị trí gần đúng và hoàn thiện mục này ({points} điểm).  
  `pages-listings.js:752 · return pts ? T('Thêm ' + what +`
- **Màn** · Thêm  
  `pages-listings.js:752 · mục này ({points} điểm).', { points: pts }) : T(`
- **Màn** · để có vị trí gần đúng.  
  `pages-listings.js:752 · } điểm).', { points: pts }) : T('Thêm ' + what +`
- **Màn** · Chưa đủ dữ liệu để so sánh giá  
  `pages-listings.js:776 · rn '<div class="tn-mkb tn-mkb--empty">' + esc(T(`
- **Màn** · {pct}% so với trung vị căn cùng quận, số PN, loại nhà  
  `pages-listings.js:786 · if (x) return T(x[1] +`
- **Màn** · ngang trung vị căn cùng quận, số PN, loại nhà  
  `pages-listings.js:787 · if (EN_ && label ===`
- **Màn** · Sát trung vị  
  `pages-listings.js:794 · var verdict = Math.abs(pct) < 0.5 ? T(`
- **Màn** · Thấp hơn trung vị {pct}%  
  `pages-listings.js:795 · T(pct < 0 ?`
- **Màn** · Cao hơn trung vị {pct}%  
  `pages-listings.js:795 · T(pct < 0 ? 'Thấp hơn trung vị {pct}%' :`
- **Màn** · {n} căn  
  `pages-listings.js:800 ·  null && m.count !== '' ? '<small> · ' + esc(TN(`
- **Màn** · {pct}% so với trung vị căn cùng quận, số PN, loại nhà  
  `pages-listings.js:815 · if (x) return T(x[1] +`
- **Màn** · Sát trung vị  
  `pages-listings.js:819 · text = Math.abs(pct) < 0.5 ? T(`
- **Màn** · Thấp hơn trung vị {pct}%  
  `pages-listings.js:819 · abs(pct) < 0.5 ? T('Sát trung vị') : T(pct < 0 ?`
- **Màn** · Cao hơn trung vị {pct}%  
  `pages-listings.js:819 ·  vị') : T(pct < 0 ? 'Thấp hơn trung vị {pct}%' :`
- **Màn** · {n} căn tương tự  
  `pages-listings.js:820 · t != null && m.count !== '') text += ' · ' + TN(`
- **Màn** · Có  
  `pages-listings.js:827 · ', 'small_only'].indexOf(policy) >= 0) return T(`
- **Màn** · Không  
  `pages-listings.js:828 · one', 'no_pets'].indexOf(policy) >= 0) return T(`
- **Màn** · bạn chọn  
  `pages-listings.js:834 · n mk(field) { return marks[field] === 'chosen' ?`
- **Màn** · bổ sung  
  `pages-listings.js:834 · osen' ? 'bạn chọn' : marks[field] === 'filled' ?`
- **Màn** · Còn trống  
  `pages-listings.js:838 · ', st, true), heroLabel = st.key === 'open' ? T(`
- **Màn** · Chưa có giá  
  `pages-listings.js:842 · ce) : d.price) || UI.fmtPrice(d.price_vnd) || T(`
- **Màn** · /tháng  
  `pages-listings.js:842 · || T('Chưa có giá')) + '</span><small>' + esc(T(`
- **Màn** · Phòng ngủ  
  `pages-listings.js:845 · ['bed',T(`
- **Màn** · Phòng tắm  
  `pages-listings.js:845 · rooms : cleanLabel(d.bedroom_label)], ['bath',T(`
- **Màn** · Đất · Sàn  
  `pages-listings.js:845 · l ? d.bathrooms : ''], ['area', T(bothAreas(d) ?`
- **Màn** · Diện tích  
  `pages-listings.js:845 · s : ''], ['area', T(bothAreas(d) ? 'Đất · Sàn' :`
- **Màn** · Nội thất  
  `pages-listings.js:845 · floor_area_m2 + ' m²' : areaText(d)], ['sofa',T(`
- **Màn** · Tầm nhìn  
  `pages-listings.js:846 · ['eye',T(`
- **Màn** · Thú cưng  
  `pages-listings.js:846 · nhìn'),'view', tlList(d.view_labels)], ['paw',T(`
- **Màn** · Trống từ  
  `pages-listings.js:847 · ['calendar',T(`
- **Màn** · Cọc  
  `pages-listings.js:847 · ability) || fmtIso(d.available_from)], ['tag',T(`
- **Màn** · {n} tháng  
  `pages-listings.js:847 · ('Cọc'),'deposit_months', d.deposit_months ? TN(`
- **Màn** · Chưa rõ  
  `pages-listings.js:850 · 0], label:x[1], field:x[2], value:v.missing ? T(`
- **Màn** · Chưa rõ  
  `pages-listings.js:850 ·  : { icon:x[0], label:x[1], field:x[2], value:T(`
- **Màn** · Chủ nhà · {name}  
  `pages-listings.js:856 · span class="v3-who__t"><b>' + esc(ownerName ? T(`
- **Màn** · Chủ nhà  
  `pages-listings.js:856 ·  T('Chủ nhà · {name}', { name: ownerName }) : T(`
- **Màn** · Gọi chủ nhà  
  `pages-listings.js:856 · sc(d.landlord_phone) + '" aria-label="' + esc(T(`
- **Màn** · Chủ nhà · Chưa có  
  `pages-listings.js:856 · landlord_phone"><span class="tn-r__t">' + esc(T(`
- **Màn** · Số của __ADDRESS__  
  `pages-listings.js:857 · abel_vi ? '<span class="tn-own">' + esc(EN_ ? T(`
- **Màn** · Số trong tin  
  `pages-listings.js:858 ·  class="tn-r__t"><span class="tn-c-l">' + esc(T(`
- **Màn** · Gọi số trong tin  
  `pages-listings.js:858 · ll="' + esc(d.phone) + '" aria-label="' + esc(T(`
- **Màn** · Số trong tin · Chưa có  
  `pages-listings.js:858 · "primary_phone"><span class="tn-r__t">' + esc(T(`
- **Màn** · Thiếu {n} mục  
  `pages-listings.js:860 · rstMissing.field) + '">' + I.alert(14) + esc(TN(`
- **Màn** · Tiếng Việt  
  `pages-listings.js:861 · var langs = { vi:`
- **Màn** · Khách phù hợp với căn này  
  `pages-listings.js:862 · users(22) + '<span class="tn-r__t"><b>' + esc(T(`
- **Màn** · Sửa thông tin  
  `pages-listings.js:863 · encil(22) + '<span class="tn-r__t"><b>' + esc(T(`
- **Màn** · Thêm ảnh qua bot  
  `pages-listings.js:864 · ink="' + esc(d.photos_deep_link) + '">' + esc(T(`
- **Màn** · Bài đăng  
  `pages-listings.js:865 · I.doc(22) + '<span class="tn-r__t"><b>' + esc(T(`
- **Màn** · Sao chép link  
  `pages-listings.js:866 · .link(22) + '<span class="tn-r__t"><b>' + esc(T(`
- **Màn** · Dán vào Zalo, WhatsApp  
  `pages-listings.js:866 · esc(T('Sao chép link')) + '</b><small>' + esc(T(`
- **Màn** · Mở Google Maps  
  `pages-listings.js:874 · noreferrer">' + UI.ICON.pin(22) + '<b>' + esc(T(`
- **Màn** · Tiện ích  
  `pages-listings.js:876 · if ((d.amenities || []).length) h += UI.sec(T(`
- **Màn** · Mục viền nét đứt: em tự đọc từ bài. Sai thì gỡ ở Sửa.  
  `pages-listings.js:876 · ngth ? '<p class="tn-hint tn-am-note">' + esc(T(`
- **Màn** · Điểm nổi bật  
  `pages-listings.js:877 · if ((d.highlights || []).length) h += UI.sec(T(`
- **Màn** · + Chưa có  
  `pages-listings.js:884 · val:v.missing ? (add ? T(`
- **Màn** · Chưa có  
  `pages-listings.js:884 · val:v.missing ? (add ? T('+ Chưa có') : T(`
- **Màn** · Khu vực  
  `pages-listings.js:887 · abel(d), areaV = detailValue(d, 'ward', area, T(`
- **Màn** · Địa chỉ  
  `pages-listings.js:888 · var posRows = r('pin',`
- **Màn** · Số nhà  
  `pages-listings.js:888 · 'street',d.address) + (d.house_number ? r('pin',`
- **Màn** · Khu vực  
  `pages-listings.js:888 · ,'house_number',d.house_number) : '') + r('map',`
- **Màn** · Tòa nhà  
  `pages-listings.js:888 · + r('map','Khu vực','ward',area) + r('building',`
- **Màn** · Căn số  
  `pages-listings.js:888 · hà','building_name',d.building_name) + r('door',`
- **Màn** · Loại nhà  
  `pages-listings.js:888 · Căn số','unit_number',d.unit_number) + r('home',`
- **Màn** · Hướng ban công  
  `pages-listings.js:888 · ype) || fmtType(d.property_type)) + r('compass',`
- **Màn** · Tầm nhìn  
  `pages-listings.js:888 · n',fmtDirection(d.balcony_direction)) + r('eye',`
- **Màn** · Tầng  
  `pages-listings.js:889 · === 'apartment' || pt === 'studio' ? r('stairs',`
- **Màn** · Hẻm/mặt tiền  
  `pages-listings.js:890 · (pt === 'house' || pt === 'villa' ? r('pin',`
- **Màn** · Số tầng nhà  
  `pages-listings.js:890 · lley_label || d.alley_info || '')) + r('stairs',`
- **Màn** · {n} tầng  
  `pages-listings.js:890 · nhà','house_floors',d.house_floors != null ? TN(`
- **Màn** · Giá thuê  
  `pages-listings.js:892 · var terms = r('wallet',`
- **Màn** · Có thể vào ở từ  
  `pages-listings.js:892 · _vnd',fmtFullMoney(d.price_vnd)) + r('calendar',`
- **Màn** · Thuê tối thiểu  
  `pages-listings.js:892 · ility) || fmtIso(d.available_from)) + r('clock',`
- **Màn** · {n} tháng  
  `pages-listings.js:892 · iểu','min_lease_months',d.min_lease_months ? TN(`
- **Màn** · Nuôi thú cưng  
  `pages-listings.js:892 · {n} tháng', d.min_lease_months) : '') + r('paw',`
- **Màn** · Tiền cọc  
  `pages-listings.js:892 · tl(d.labels && d.labels.pet_policy)) + r('lock',`
- **Màn** · {n} tháng  
  `pages-listings.js:892 · iền cọc','deposit_months',d.deposit_months ? TN(`
- **Màn** · Chưa có  
  `pages-listings.js:894 · etailValue(d, field, value, label) || { value:T(`
- **Màn** · + Chưa có  
  `pages-listings.js:897 · val:v.missing ? (add ? T(`
- **Màn** · Chưa có  
  `pages-listings.js:897 · val:v.missing ? (add ? T('+ Chưa có') : T(`
- **Màn** · Điện  
  `pages-listings.js:900 · var costRows = [cost('bolt',`
- **Màn** · Nước  
  `pages-listings.js:900 · tLabel(d, 'electricity_unit'))), cost('droplet',`
- **Màn** · Phí quản lý  
  `pages-listings.js:900 · e, unitLabel(d, 'water_unit'))), cost('receipt',`
- **Màn** · Thông tin thêm  
  `pages-listings.js:901 · h += UI.sec(T(`
- **Màn** · Vị trí  
  `pages-listings.js:901 · + (posRows ? '<div class="tn-subhead">' + esc(T(`
- **Màn** · Điều kiện thuê  
  `pages-listings.js:901 · ) + (terms ? '<div class="tn-subhead">' + esc(T(`
- **Màn** · Chi phí hằng tháng  
  `pages-listings.js:901 · ows.length ? '<div class="tn-subhead">' + esc(T(`
- **Màn** · Đây là bài đăng đã lưu  
  `pages-listings.js:905 · nd === 'post' ? '<div class="tn-hint">' + esc(T(`
- **Màn** · Khách chưa thấy — mở Sửa, bấm Cho khách thấy  
  `pages-listings.js:906 · class="tn-hint" data-desc-unconfirmed>' + esc(T(`
- **Màn** · Mô tả  
  `pages-listings.js:907 · h += UI.sec(T(`
- **Màn** · + Chưa có  
  `pages-listings.js:909 · v data-desc>' + esc(desc.missing ? (descAdd ? T(`
- **Màn** · Chưa có  
  `pages-listings.js:909 · sc(desc.missing ? (descAdd ? T('+ Chưa có') : T(`
- **Màn** · Xem thêm  
  `pages-listings.js:909 · button type="button" data-more hidden>' + esc(T(`
- **Màn** · Ghi chú riêng  
  `pages-listings.js:910 · r' && cleanLabel(d.private_note)) h += UI.sec(T(`
- **Màn** · Chỉ môi giới thấy, khách không thấy  
  `pages-listings.js:910 · tn-private">' + I.lock(16) + '<div><b>' + esc(T(`
- **Màn** · Đã thuê  
  `pages-listings.js:931 · fx__rent" data-rent="' + esc(id) + '">' + esc(T(`
- **Màn** · Căn sắp hết ưu tiên  
  `pages-listings.js:933 · App.route('/listings/fresh', T(`
- **Màn** · Căn sắp hết ưu tiên  
  `pages-listings.js:940 · h1 class="v3-h1">' + esc(pickPair(d.title) || T(`
- **Màn** · Không có căn nào sắp hết ưu tiên  
  `pages-listings.js:943 · .length) return head + UI.emptyState('check', T(`
- **Màn** · Căn nào gần hết ưu tiên sẽ hiện ở đây.  
  `pages-listings.js:943 · heck', T('Không có căn nào sắp hết ưu tiên'), T(`
- **Màn** · Đã xác nhận {n} căn, {m} căn chưa được.  
  `pages-listings.js:953 · UI.toast(bad ? T(`
- **Màn** · Đã xác nhận còn trống {n} căn  
  `pages-listings.js:953 ·  { n: ((r && r.ok) || []).length, m: bad }) : T(`
- **Màn** · căn sắp hết ưu tiên  
  `pages-listings.js:969 · what: T(`
- **Màn** · Đã đăng tin  
  `pages-listings.js:996 · busy = false; PF.haptic.success(); UI.toast(T(`
- **Màn** · Xem ảnh căn  
  `pages-listings.js:1017 · ', 'true'); viewer.setAttribute('aria-label', T(`
- **Màn** · Ngôn ngữ  
  `pages-listings.js:1068 · UI.sheet(T(`
- **Màn** · Đã chép link  
  `pages-listings.js:1079 · if (c.ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Link của căn  
  `pages-listings.js:1081 · U3.copySheet(T(`
- **Màn** · Vì sao {n}/100  
  `pages-listings.js:1111 · UI.sheet(T(`
- **Màn** · Thu gọn  
  `pages-listings.js:1120 · Content = box.classList.contains('is-open') ? T(`
- **Màn** · Xem thêm  
  `pages-listings.js:1120 · lassList.contains('is-open') ? T('Thu gọn') : T(`
- **Màn** · muốn xem {date}  
  `pages-listings.js:1146 · if (b.preferred_date) sub.push(T(`
- **Màn** · đặt {date}  
  `pages-listings.js:1147 · if (b.created_at) sub.push(T(`
- **Màn** · Khách  
  `pages-listings.js:1150 · avatar: b.name || T(`
- **Màn** · Khách  
  `pages-listings.js:1150 · vatar: b.name || T('Khách'), label: b.name || T(`
- **Màn** · Gọi {name}  
  `pages-listings.js:1151 · ll="' + esc(b.phone) + '" aria-label="' + esc(T(`
- **Màn** · khách  
  `pages-listings.js:1151 · el="' + esc(T('Gọi {name}', { name: b.name || T(`
- **Màn** · căn này  
  `pages-listings.js:1157 · }, render, { what:`
- **Màn** · {n} khách  
  `pages-listings.js:1168 · if (row) row.textContent = TN(`
- **Màn** · {name} hợp {score}  
  `pages-listings.js:1170 · function (x) { return x.match_score != null ? T(`
- **Màn** · Khách  
  `pages-listings.js:1170 · l ? T('{name} hợp {score}', { name: x.name || T(`
- **Màn** · Khách  
  `pages-listings.js:1170 · .round(Number(x.match_score)) }) : (x.name || T(`
- **Màn** · Khách đặt xem qua link  
  `pages-listings.js:1184 · bk.innerHTML = UI.sec(T(`
- **Màn** · {n} lượt  
  `pages-listings.js:1184 · qua link'), '<span class="tn-sec__n">' + esc(TN(`
- **Màn** · Bổ sung thông tin  
  `pages-listings.js:1193 · main: { text: T(`
- **Màn** · Hẹn xem  
  `pages-listings.js:1194 · secondary: { text: T(`
- **Màn** · Đăng tin  
  `pages-listings.js:1199 · main: { text: T(`
- **Màn** · Hẹn xem  
  `pages-listings.js:1200 · secondary: { text: T(`
- **Màn** · Gửi khách  
  `pages-listings.js:1203 · main: { text: T(`
- **Màn** · Hẹn xem  
  `pages-listings.js:1204 · secondary: { text: T(`

### `webapp/static/v3/pages-market.js` (20)

- **Màn** · Nên làm  
  `pages-market.js:44 · ['todo', L(`
- **Màn** · Thị trường  
  `pages-market.js:44 · ['todo', L('Nên làm', 'To do')], ['market', L(`
- **Màn** · Số liệu  
  `pages-market.js:44 · arket', L('Thị trường', 'Market')], ['stats', L(`
- **Màn** · Thị trường cho thuê  
  `pages-market.js:46 · return '<div class="mk3-head"><h1>' + esc(L(`
- **Màn** · {n} tháng  
  `pages-market.js:118 · eturn '<div class="mk3-pair2"><div><b>' + esc(L(`
- **Màn** · {n} tháng  
  `pages-market.js:118 · ) + '</b></div><div class="is-o"><b>≥ ' + esc(L(`
- **Màn** · Xem gói Premium  
  `pages-market.js:156 · e/upgrade" data-go="/profile/upgrade">' + esc(L(`
- **Màn** · Quận  
  `pages-market.js:182 · return '<span class="mk3-label">' + esc(L(`
- **Màn** · Số phòng ngủ  
  `pages-market.js:184 · ('') + '</div><span class="mk3-label">' + esc(L(`
- **Màn** · tin · 30 ngày  
  `pages-market.js:209 ·  '</b><small>' + esc(L(number(lookup.supply_n) +`
- **Màn** · khách ghi ngân sách  
  `pages-market.js:210 · small>' + esc(L(number(lookup.demand_budget_n) +`
- **Màn** · phòng ngủ  
  `pages-market.js:222 · {bed_label}', lookup.bed_label || L(lookup.bed +`
- **Màn** · Giá chào  
  `pages-market.js:223 · table"><table><thead><tr><th></th><th>' + esc(L(`
- **Màn** · Phần lớn  
  `pages-market.js:223 · (L('Giá chào', 'Asking')) + '</th><th>' + esc(L(`
- **Màn** · Khách trả  
  `pages-market.js:223 · sc(L('Phần lớn', 'Most')) + '</th><th>' + esc(L(`
- **Màn** · ít khách  
  `pages-market.js:224 · </td><td>' + (row.demand_median == null ? esc(L(`
- **Màn** · Tuần trước:  
  `pages-market.js:229 · b>' + number(item.this) + '</b><small>' + esc(L(`
- **Màn** · Tuần này  
  `pages-market.js:285 · table"><table><thead><tr><th></th><th>' + esc(L(`
- **Màn** · Tuần trước  
  `pages-market.js:285 · 'Tuần này', 'This week')) + '</th><th>' + esc(L(`
- **Màn** · bản tin  
  `pages-market.js:320 · what: L(`

### `webapp/static/v3/pages-matches.js` (77)

- **Màn** · Cần nâng cấp gói  
  `pages-matches.js:23 · UI.sheet(T(`
- **Màn** · Căn hộ  
  `pages-matches.js:26 · var PTYPE = { apartment:`
- **Màn** · Nhà phố  
  `pages-matches.js:26 ·  { apartment: 'Căn hộ', studio: 'Studio', house:`
- **Màn** · Biệt thự  
  `pages-matches.js:26 ·  hộ', studio: 'Studio', house: 'Nhà phố', villa:`
- **Màn** · Phòng trọ  
  `pages-matches.js:26 · dio', house: 'Nhà phố', villa: 'Biệt thự', room:`
- **Màn** · {price}/tháng  
  `pages-matches.js:35 · if (lo && hi) chips.push(T(`
- **Màn** · khoảng {price}/tháng  
  `pages-matches.js:36 · else if (hi) chips.push(c.budget_approx ? T(`
- **Màn** · {price}/tháng  
  `pages-matches.js:36 · /tháng', { price: UI.fmtPrice(hi) }) : '≤ ' + T(`
- **Màn** · {price}/tháng  
  `pages-matches.js:37 · else if (lo) chips.push('≥ ' + T(`
- **Màn** · Trừ {label}  
  `pages-matches.js:46 · if (label) chips.push(T(`
- **Màn** · Chọn  
  `pages-matches.js:99 ·  'false') + '" aria-label="' + esc(EN_ ? plain :`
- **Màn** · Chưa có giá  
  `pages-matches.js:104 · rice ? '' : ' is-none') + '">' + esc(price || T(`
- **Màn** · Hợp {score}  
  `pages-matches.js:105 · sFinite(score) ? '<span class="v3-bd">' + esc(T(`
- **Màn** · Căn phù hợp với khách  
  `pages-matches.js:116 · ('/clients/:id/matches', function () { return T(`
- **Màn** · Căn phù hợp với khách  
  `pages-matches.js:119 · s="tn-page v3-page"><h1 class="v3-h1">' + esc(T(`
- **Màn** · Đang tìm liên môi giới · Xem đề xuất  
  `pages-matches.js:162 · .open_request_id)) + '">' + I.check(16) + esc(T(`
- **Màn** · Đăng tìm liên môi giới  
  `pages-matches.js:163 · tn-btn--wide" data-xpost>' + I.send(16) + esc(T(`
- **Màn** · Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.  
  `pages-matches.js:165 · open_request_id ? '<p class="tn-hint">' + esc(T(`
- **Màn** · Chưa có căn khớp  
  `pages-matches.js:166 ·  += UI.emptyState('building', T(d.empty_title ||`
- **Màn** · Thử nới tiêu chí hoặc xem danh mục cho thuê còn trống.  
  `pages-matches.js:166 · có căn khớp'), d.empty_state === 'no_match' ? T(`
- **Màn** · Nới tiêu chí  
  `pages-matches.js:167 · nts/' + encodeURIComponent(id) + '/edit', esc(T(`
- **Màn** · Xem tất cả căn còn trống  
  `pages-matches.js:167 · T('Nới tiêu chí'))) + goLink('/listings', esc(T(`
- **Màn** · Khách này đã hủy  
  `pages-matches.js:170 · t(20) + '<div class="tn-banner__t"><b>' + esc(T(`
- **Màn** · Mở lại khách ở trang khách để gửi căn.  
  `pages-matches.js:170 · ' + esc(T('Khách này đã hủy')) + '</b>' + esc(T(`
- **Màn** · Căn tương tự căn khách đã đặt  
  `pages-matches.js:171 · if (hasMatch) h += UI.sec(likeId ? T(`
- **Màn** · {n} căn hợp  
  `pages-matches.js:171 · ikeId ? T('Căn tương tự căn khách đã đặt') : TN(`
- **Màn** · Chọn 3 căn hợp nhất  
  `pages-matches.js:171 · type="button" class="tn-tb" data-best>' + esc(T(`
- **Màn** · Đã chọn {n}  
  `pages-matches.js:171 · tton>' : '') + '<span data-selwrap hidden>' + T(`
- **Màn** · Tất cả căn còn trống ({n})  
  `pages-matches.js:174 · if (unmatchedItems.length) h += UI.sec(T(`
- **Màn** · Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.  
  `pages-matches.js:175 · gap">' + xbHtml + '<p class="tn-hint">' + esc(T(`
- **Màn** · Chạm ô tròn để chọn nhiều căn, gửi chung một tin.  
  `pages-matches.js:176 · += '<p class="tn-hint" data-pick-hint>' + esc(T(`
- **Màn** · {n} căn chưa hoàn tất (nháp hoặc chờ bổ sung) bị ẩn.  
  `pages-matches.js:182 · if (nDraft > 0) notes.push(TN(`
- **Màn** · {n} căn quá cũ (trên 60 ngày chưa xác nhận) đang bị ẩn.  
  `pages-matches.js:183 · if (nStale > 0) notes.push(TN(`
- **Màn** · {n} căn có giá thấp hơn hẳn ngân sách tối thiểu của khách bị ẩn.  
  `pages-matches.js:184 · if (nFloor > 0) notes.push(TN(`
- **Màn** · Đã đăng tìm liên môi giới  
  `pages-matches.js:194 · s && res.message_vi && SV(res.message_vi)) || T(`
- **Màn** · Khách này đã hủy  
  `pages-matches.js:210 · closed__t">' + I.alert(20) + '<div><b>' + esc(T(`
- **Màn** · Mở lại khách  
  `pages-matches.js:211 · e="button" class="tn-btn" data-reopen>' + esc(T(`
- **Màn** · Đã mở lại khách  
  `pages-matches.js:218 · = API.newKey(); PF.haptic.success(); UI.toast(T(`
- **Màn** · Khách này không ở trạng thái đã hủy.  
  `pages-matches.js:221 · er && er.code === 'not_cancelled') { UI.toast(T(`
- **Màn** · danh sách căn hợp  
  `pages-matches.js:225 · var loadErr = U3.loadError(`
- **Màn** · danh sách căn hợp  
  `pages-matches.js:236 · what:`
- **Màn** · Gửi cho {name}  
  `pages-matches.js:243 · return { main: { text: EN_ ? (clientName ? T(`
- **Màn** · Gửi cho khách  
  `pages-matches.js:243 · ? T('Gửi cho {name}', { name: clientName }) : T(`
- **Màn** · Gửi  
  `pages-matches.js:243 · ', { name: clientName }) : T('Gửi cho khách')) :`
- **Màn** · căn  
  `pages-matches.js:243 · ientName }) : T('Gửi cho khách')) : 'Gửi ' + n +`
- **Màn** · Khách phù hợp với căn  
  `pages-matches.js:249 · '/listings/:id/clients', function () { return T(`
- **Màn** · Khách phù hợp với căn  
  `pages-matches.js:251 · s="tn-page v3-page"><h1 class="v3-h1">' + esc(T(`
- **Màn** · Căn đang xem  
  `pages-matches.js:258 · chPhoto(l) + '<span><b>' + esc(listingName || T(`
- **Màn** · Chưa có khách phù hợp  
  `pages-matches.js:260 · .length) return head + UI.emptyState('users', T(`
- **Màn** · Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách hơn.  
  `pages-matches.js:260 · ptyState('users', T('Chưa có khách phù hợp'), T(`
- **Màn** · Sửa căn  
  `pages-matches.js:261 · ngs/' + encodeURIComponent(id) + '/edit', esc(T(`
- **Màn** · Khách phù hợp với căn này  
  `pages-matches.js:262 · return head + UI.sec(T(`
- **Màn** · {n} khách  
  `pages-matches.js:262 ·  căn này'), '<span class="tn-sec__n">' + esc(TN(`
- **Màn** · Hợp {score}  
  `pages-matches.js:266 · _score != null ? '<span class="v3-bd">' + esc(T(`
- **Màn** · Gấp  
  `pages-matches.js:269 · side: (c.urgency === 'urgent' ? UI.pill(T(`
- **Màn** · khách phù hợp  
  `pages-matches.js:272 · }, { what:`
- **Màn** · khách phù hợp  
  `pages-matches.js:272 · : U3.clientSkeleton(3), errorHtml: U3.loadError(`
- **Màn** · Chọn khách  
  `pages-matches.js:277 · p.route('/send/clients', function () { return T(`
- **Màn** · Chọn khách  
  `pages-matches.js:280 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Chưa chọn căn nào  
  `pages-matches.js:280 · ge(T('Chọn khách'), UI.emptyState('building', T(`
- **Màn** · Chọn căn trước khi gửi cho khách.  
  `pages-matches.js:280 · mptyState('building', T('Chưa chọn căn nào'), T(`
- **Màn** · Mở danh sách căn  
  `pages-matches.js:280 · khi gửi cho khách.'), goLink('/listings', esc(T(`
- **Màn** · Chọn khách  
  `pages-matches.js:283 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Căn sẽ gửi  
  `pages-matches.js:294 · .length ? '<div class="v3-sendctx"><b>' + esc(T(`
- **Màn** · Ngôn ngữ  
  `pages-matches.js:296 · var none = UI.sec(T(`
- **Màn** · Gửi không chọn khách  
  `pages-matches.js:297 · ows v3-gap">' + U3.row({ icon: 'send', label: T(`
- **Màn** · Chưa có khách nào  
  `pages-matches.js:298 · n listingHead + none + UI.emptyState('users', T(`
- **Màn** · Thêm khách để gửi căn kèm lời nhắn riêng cho từng người.  
  `pages-matches.js:298 · I.emptyState('users', T('Chưa có khách nào'), T(`
- **Màn** · Thêm khách  
  `pages-matches.js:299 · goLink('/clients/new', I.userPlus(16) + esc(T(`
- **Màn** · Khách đã hủy ({n})  
  `pages-matches.js:307 · ength ? '<div data-cancelled-group>' + UI.sec(T(`
- **Màn** · khách  
  `pages-matches.js:308 · }, { what:`
- **Màn** · khách  
  `pages-matches.js:308 · : U3.clientSkeleton(4), errorHtml: U3.loadError(`
- **Màn** · Đã sao chép tin nhắn  
  `pages-matches.js:344 · .then(function (r) { UI.toast(r.avail_text || T(`
- **Màn** · Lời nhắn  
  `pages-matches.js:347 · PF.haptic.error(); U3.copySheet(T(`
- **Màn** · Chọn cuộc trò chuyện để gửi  
  `pages-matches.js:356 · PF.haptic.success(); UI.toast(r.avail_text || T(`
- **Màn** · Đã sao chép tin nhắn  
  `pages-matches.js:358 · PF.haptic.success(); UI.toast(r.avail_text || T(`
- **Màn** · Lời nhắn  
  `pages-matches.js:359 · PF.haptic.error(); U3.copySheet(T(`

### `webapp/static/v3/pages-page-report.js` (104)

- **Màn** · Xem căn  
  `pages-page-report.js:16 · var OV = {`
- **Màn** · {n} lượt  
  `pages-page-report.js:16 · var OV = { 'Xem căn': ['Listing views'],`
- **Màn** · Chưa tải được trang. Kiểm tra mạng rồi thử lại.  
  `pages-page-report.js:33 · function failure(e) { return U3.failure(e, T(`
- **Màn** · Mở trực tiếp  
  `pages-page-report.js:39 · whatsapp: ['WhatsApp', '--brand-wa'], direct: [`
- **Màn** · Mở trực tiếp  
  `pages-page-report.js:39 · direct: ['Mở trực tiếp', '--b-primary', 1], m: [`
- **Màn** · Không rõ  
  `pages-page-report.js:39 · : ['Mở trực tiếp', '--b-primary', 1], unknown: [`
- **Màn** · Gọi  
  `pages-page-report.js:42 ·  CH = { zalo: ['Zalo', '--brand-zalo'], phone: [`
- **Màn** · Mở trang  
  `pages-page-report.js:43 · var TILES = [['globe', 'blue',`
- **Màn** · Khách xem  
  `pages-page-report.js:43 · , 'Mở trang', 'page_opens'], ['users', 'orange',`
- **Màn** · Xem căn  
  `pages-page-report.js:43 · ge', 'Khách xem', 'visitors'], ['eye', 'purple',`
- **Màn** · Liên hệ  
  `pages-page-report.js:44 · ['phone', 'teal',`
- **Màn** · Lịch xem  
  `pages-page-report.js:44 · ', 'Liên hệ', 'contacts'], ['calendar', 'green',`
- **Màn** · Chốt thuê  
  `pages-page-report.js:44 · reen', 'Lịch xem', 'viewings'], ['check', 'red',`
- **Màn** · Mở bản đồ  
  `pages-page-report.js:45 · var ACTS = [['map',`
- **Màn** · Lọc hoặc tìm căn  
  `pages-page-report.js:45 · ACTS = [['map', 'Mở bản đồ', 'map'], ['sliders',`
- **Màn** · So sánh căn  
  `pages-page-report.js:45 · liders', 'Lọc hoặc tìm căn', 'filter'], ['swap',`
- **Màn** · Lưu căn  
  `pages-page-report.js:45 · ], ['swap', 'So sánh căn', 'compare'], ['heart',`
- **Màn** · Chia sẻ trang  
  `pages-page-report.js:45 · mpare'], ['heart', 'Lưu căn', 'save'], ['share',`
- **Màn** · Giá thuê  
  `pages-page-report.js:46 · var FIELDS = { price_vnd:`
- **Màn** · Số điện thoại  
  `pages-page-report.js:46 · FIELDS = { price_vnd: 'Giá thuê', primary_phone:`
- **Màn** · Quận/khu vực  
  `pages-page-report.js:46 · thuê', primary_phone: 'Số điện thoại', district:`
- **Màn** · Ảnh  
  `pages-page-report.js:46 · ố điện thoại', district: 'Quận/khu vực', photos:`
- **Màn** · Phòng ngủ  
  `pages-page-report.js:46 · strict: 'Quận/khu vực', photos: 'Ảnh', bedrooms:`
- **Màn** · Phòng tắm  
  `pages-page-report.js:46 · photos: 'Ảnh', bedrooms: 'Phòng ngủ', bathrooms:`
- **Màn** · Loại hình  
  `pages-page-report.js:47 · property_type:`
- **Màn** · Nội thất  
  `pages-page-report.js:47 · property_type: 'Loại hình', furnishing:`
- **Màn** · Ngày trống  
  `pages-page-report.js:47 · i hình', furnishing: 'Nội thất', available_from:`
- **Màn** · Thời hạn thuê tối thiểu  
  `pages-page-report.js:47 ·  available_from: 'Ngày trống', min_lease_months:`
- **Màn** · Tiền cọc  
  `pages-page-report.js:48 · deposit_months:`
- **Màn** · Chính sách thú cưng  
  `pages-page-report.js:48 · deposit_months: 'Tiền cọc', pet_policy:`
- **Màn** · Xem khách đến từ đâu, căn nào được xem nhiều, khách bấm gọi, Zalo, Telegram, WhatsApp từ trang của __ADDRESS__.  
  `pages-page-report.js:49 · var LOCK_TEXT =`
- **Màn** · Trang Môi giới cá nhân của tôi  
  `pages-page-report.js:58 · return UI.msg('lock', pairOf(copy, 'C1', T(`
- **Màn** · Xem gói Premium  
  `pages-page-report.js:59 · /profile/upgrade">' + esc(pairOf(copy, 'C38', T(`
- **Màn** · Xem gói Premium  
  `pages-page-report.js:88 · '<div class="lr-foot"><span>' + esc(T(`
- **Màn** · Khách từ {src} liên hệ nhiều nhất: {x} trên {n} lượt mở trang. Dán link trang vào các nhóm {srcp} __ADDRESS__ hay đăng.  
  `pages-page-report.js:94 · return ['target', zf ? UI.addressText(`
- **Màn** · Khách từ {src} liên hệ nhiều nhất: {x} trên {n} lượt mở trang. Chia sẻ trang qua {srcp} nhiều hơn.  
  `pages-page-report.js:95 · : T(`
- **Màn** · {src} mang nhiều lượt mở nhất ({n}) nhưng chỉ {k} liên hệ. Bài {srcp} nên ghi giá và khu vực cụ thể.  
  `pages-page-report.js:98 · return ['alert', T(`
- **Màn** · {n} căn không ai mở 14 ngày qua. Đổi ảnh bìa hoặc cập nhật giá.  
  `pages-page-report.js:101 · return ['clock', TN(`
- **Màn** · Hiệu quả trang  
  `pages-page-report.js:121 · return sec(T(`
- **Màn** · Hiệu quả trang  
  `pages-page-report.js:123 · var h = sec(T(`
- **Màn** · 30 ngày qua  
  `pages-page-report.js:123 · var h = sec(T('Hiệu quả trang'), more(T(`
- **Màn** · Xem báo cáo trang  
  `pages-page-report.js:128 · '<div class="lr-foot"><span>' + esc(T(`
- **Màn** · {n} mở  
  `pages-page-report.js:149 · '<b>' + esc(num(s.opens)) + '</b> ' + esc(unit(`
- **Màn** · {n} liên hệ  
  `pages-page-report.js:150 · b>' + esc(num(s.contacts)) + '</b> ' + esc(unit(`
- **Màn** · chưa liên hệ  
  `pages-page-report.js:150 ·  + esc(unit('{n} liên hệ', s.contacts)) : esc(T(`
- **Màn** · {n} lượt xem  
  `pages-page-report.js:156 · b"><b>' + esc(l.title) + '</b><small>' + esc(TN(`
- **Màn** · {n} liên hệ  
  `pages-page-report.js:157 · esc(l.contacts ? TN(`
- **Màn** · chưa liên hệ  
  `pages-page-report.js:157 · (l.contacts ? TN('{n} liên hệ', l.contacts) : T(`
- **Màn** · Liên hệ theo kênh  
  `pages-page-report.js:169 · ="0 0 120 120" role="img" aria-label="' + esc(T(`
- **Màn** · lượt  
  `pages-page-report.js:170 · y="76" text-anchor="middle" class="u">' + esc(T(`
- **Màn** · Khách làm gì trên trang  
  `pages-page-report.js:178 · return sec(T(`
- **Màn** · lượt mở  
  `pages-page-report.js:185 · ><b>' + esc(num(t.page_opens)) + '</b>' + esc(T(`
- **Màn** · khách  
  `pages-page-report.js:185 · an><b>' + esc(num(t.visitors)) + '</b>' + esc(T(`
- **Màn** · liên hệ  
  `pages-page-report.js:186 · an><b>' + esc(num(t.contacts)) + '</b>' + esc(T(`
- **Màn** · Lượt mở theo ngày  
  `pages-page-report.js:188 · return sec(T(`
- **Màn** · hôm nay  
  `pages-page-report.js:190 · >' + esc(dm(mid.day)) + '</span><span>' + esc(T(`
- **Màn** · Số liệu nguồn và lượt mở trang có từ {date}. Trước ngày đó chỉ có lượt xem từng căn.  
  `pages-page-report.js:194 · _day ? '<p class="lr-note" data-since>' + esc(T(`
- **Màn** · {n} căn đang hiện  
  `pages-page-report.js:199 · lr-subhead">' + esc('/m/' + d.slug + ' · ' + TN(`
- **Màn** · 7 ngày  
  `pages-page-report.js:200 · segBar('data-rng', [['7d', T(`
- **Màn** · 30 ngày  
  `pages-page-report.js:200 · Bar('data-rng', [['7d', T('7 ngày')], ['30d', T(`
- **Màn** · Tất cả  
  `pages-page-report.js:200 ·  T('7 ngày')], ['30d', T('30 ngày')], ['all', T(`
- **Màn** · Trang chưa có lượt mở nào  
  `pages-page-report.js:204 · r-emptycard"><div class="lr-empty"><b>' + esc(T(`
- **Màn** · Chia sẻ link trang lên Zalo, Facebook để khách tìm tới. Số liệu hiện ở đây khi có khách mở trang.  
  `pages-page-report.js:205 · esc(T(`
- **Màn** · Chép link trang  
  `pages-page-report.js:206 · class="lr-foot" data-act="copy"><span>' + esc(T(`
- **Màn** · Gợi ý cho __ADDRESS__  
  `pages-page-report.js:209 · if (tips.length) h += sec(UI.addressText(`
- **Màn** · Khách đến từ đâu  
  `pages-page-report.js:210 · if ((d.sources || []).length) h += sec(T(`
- **Màn** · {n} lượt mở  
  `pages-page-report.js:210 · length) h += sec(T('Khách đến từ đâu'), more(TN(`
- **Màn** · Căn được xem nhiều nhất  
  `pages-page-report.js:211 · if ((d.top_listings || []).length) h += sec(T(`
- **Màn** · Tất cả {n} căn  
  `pages-page-report.js:211 ·  h += sec(T('Căn được xem nhiều nhất'), more(TN(`
- **Màn** · {n} lượt  
  `pages-page-report.js:214 · var cc = d.contact_clients, right = TN2(`
- **Màn** · {n} khách  
  `pages-page-report.js:214 ·  === null || cc === undefined ? '' : ' · ' + TN(`
- **Màn** · Liên hệ theo kênh  
  `pages-page-report.js:215 · h += sec(T(`
- **Màn** · Một khách mở trang nhiều lần trong 30 phút tính một lượt. Lượt __ADDRESS__ tự mở và bot xem trước link không tính. «Xem căn» gồm cả căn mở từ trang này, không gồm link gửi riêng cho khách.  
  `pages-page-report.js:218 ·  h + '<p class="lr-note">' + esc(UI.addressText(`
- **Màn** · Hiệu quả trang cá nhân  
  `pages-page-report.js:220 · App.route('/settings/kho/report', T(`
- **Màn** · Hiệu quả trang cá nhân  
  `pages-page-report.js:221 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Đã chép link trang.  
  `pages-page-report.js:240 · if (ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Không chép được, mở trang rồi chép tay link giúp em nhé.  
  `pages-page-report.js:241 · opy. Open the page and copy the link by hand.' :`
- **Màn** · Giá cao hơn thị trường {p}%  
  `pages-page-report.js:252 · if (r.kind === 'price') m = ['circleDollar', T(`
- **Màn** · Mới có {n} ảnh  
  `pages-page-report.js:253 · else if (r.kind === 'photos') m = ['camera', TN(`
- **Màn** · Chưa gửi khách nào · {n} khách hợp  
  `pages-page-report.js:254 · else if (r.kind === 'send') m = ['send', TN(`
- **Màn** · Thiếu {fields}  
  `pages-page-report.js:255 · e if (r.kind === 'missing') m = ['clipboard', T(`
- **Màn** · Đang ẩn khỏi trang  
  `pages-page-report.js:256 · else if (r.kind === 'hidden') m = ['eyeOff', T(`
- **Màn** · Hiện {n} lần, chưa ai bấm  
  `pages-page-report.js:257 · f (r.kind === 'seen_not_tapped') m = ['eye', TN(`
- **Màn** · Xác nhận còn trống {n} ngày trước  
  `pages-page-report.js:258 · (r.kind === 'stale' && r.days) m = ['clock', TN(`
- **Màn** · Chưa ai xem {n} ngày  
  `pages-page-report.js:264 · if (cold) sub = TN(`
- **Màn** · Chưa ai xem  
  `pages-page-report.js:265 · else if (!r.views) sub = T(`
- **Màn** · {n} liên hệ  
  `pages-page-report.js:266 · else sub = TN('{n} xem', r.views) + ' · ' + TN(`
- **Màn** · {n} lịch xem  
  `pages-page-report.js:266 · iên hệ', r.contacts) + (r.viewings ? ' · ' + TN(`
- **Màn** · Đã chốt  
  `pages-page-report.js:268 · pan class="r"><span class="lr-st won">' + esc(T(`
- **Màn** · Hiệu quả từng căn  
  `pages-page-report.js:272 · App.route(path, T(`
- **Màn** · Hiệu quả từng căn  
  `pages-page-report.js:273 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Hiệu quả từng căn  
  `pages-page-report.js:289 · if (d.free) return UI.msg('lock', T(`
- **Màn** · Xem gói Premium  
  `pages-page-report.js:289 · s="tn-btn" data-go="/profile/upgrade">' + esc(T(`
- **Màn** · {n} căn không ai mở 14 ngày qua  
  `pages-page-report.js:291 · var sub = cold ? TN(`
- **Màn** · {n} căn trên trang  
  `pages-page-report.js:291 · ngày qua', d.total) : (total === null ? '' : TN(`
- **Màn** · 30 ngày qua  
  `pages-page-report.js:291 · ' : TN('{n} căn trên trang', total) + ' · ' + T(`
- **Màn** · Lượt xem  
  `pages-page-report.js:292 · '</p>' : '') + segBar('data-sort', [['views', T(`
- **Màn** · Liên hệ  
  `pages-page-report.js:292 · ort', [['views', T('Lượt xem')], ['contacts', T(`
- **Màn** · Chưa ai xem  
  `pages-page-report.js:292 ·  xem')], ['contacts', T('Liên hệ')], ['cold', T(`
- **Màn** · Căn nào cũng có khách xem  
  `pages-page-report.js:294 · ss="lr-card"><div class="lr-empty"><b>' + esc(T(`
- **Màn** · Mọi căn đang hiện trên trang đều đã có ít nhất một lượt xem.  
  `pages-page-report.js:294 · ('Căn nào cũng có khách xem')) + '</b>' + esc(T(`
- **Màn** · Mỗi căn ghi một lý do có thể làm khách không mở. Chạm để xem đủ gợi ý và sửa ngay.  
  `pages-page-report.js:296 · s, cold) + '<p class="lr-note">' + esc(cold ? T(`
- **Màn** · Chạm một căn để mở báo cáo của căn đó. Lượt xem gồm cả lượt mở từ trang cá nhân và từ link gửi khách.  
  `pages-page-report.js:297 · : T(`
- **Màn** · căn  
  `pages-page-report.js:299 · loader = UI.load(body, load, render, { what: T(`

### `webapp/static/v3/pages-pay.js` (54)

- **Màn** · Đang tải  
  `pages-pay.js:30 · v3-pay__sk" role="status" aria-label="' + esc(T(`
- **Màn** · Phiên đã hết hạn  
  `pages-pay.js:37 · e && e.status === 401) return center(IC.lock, T(`
- **Màn** · Đóng app rồi mở lại từ Telegram để tiếp tục.  
  `pages-pay.js:37 · return center(IC.lock, T('Phiên đã hết hạn'), T(`
- **Màn** · phí cần thanh toán  
  `pages-pay.js:38 · tatus !== 408) return U3.fix(UI.errorState(e, T(`
- **Màn** · Không tải được  
  `pages-pay.js:39 · return center(IC.wifi, T(`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại.  
  `pages-pay.js:39 · return center(IC.wifi, T('Không tải được'), T(`
- **Màn** · Thử lại  
  `pages-pay.js:39 · 3-pay__retry" data-retry>' + IC.refresh + esc(T(`
- **Màn** · Phí cần thanh toán  
  `pages-pay.js:42 · App.route('/pay', T(`
- **Màn** · Tổng cần chuyển  
  `pages-pay.js:53 · urn '<div class="v3-pay__hero"><small>' + esc(T(`
- **Màn** · {n} khoản · 1 ảnh bill trả cả {n} khoản  
  `pages-pay.js:54 · '<span class="v3-pay__sm">' + esc(TN(`
- **Màn** · Các khoản quá hạn  
  `pages-pay.js:60 · '<div class="v3-pay__gh">' + esc(allOverdue ? T(`
- **Màn** · Phí cần thanh toán  
  `pages-pay.js:60 · ' + esc(allOverdue ? T('Các khoản quá hạn') : T(`
- **Màn** · Chốt {date}  
  `pages-pay.js:61 · _fb"><b>' + esc(d.label) + '</b><span>' + esc(T(`
- **Màn** · quá hạn {n} ngày  
  `pages-pay.js:61 · l })) + (d.overdue_days > 0 ? ' · <i>' + esc(TN(`
- **Màn** · Chép  
  `pages-pay.js:67 · ta-copy="' + esc(copy) + '">' + IC.copy + esc(T(`
- **Màn** · Thông tin chuyển khoản chưa cấu hình. Liên hệ admin để nhận số tài khoản.  
  `pages-pay.js:71 · d) inner = '<div class="v3-pay__miss">' + esc(T(`
- **Màn** · Ngân hàng  
  `pages-pay.js:72 · class="v3-pay__bank">' + (t.account_no ? line(T(`
- **Màn** · Số tài khoản  
  `pages-pay.js:72 · ine(T('Ngân hàng'), t.bank, false, '') + line(T(`
- **Màn** · Chủ tài khoản  
  `pages-pay.js:72 · n'), t.account_no, true, t.account_no) + line(T(`
- **Màn** · Chuyển khoản  
  `pages-pay.js:72 · 'Chủ tài khoản'), t.holder, false, '') : line(T(`
- **Màn** · Nội dung  
  `pages-pay.js:72 · uyển khoản'), t.bank_text, false, '')) + line(T(`
- **Màn** · Chuyển khoản tới  
  `pages-pay.js:73 · return '<div class="v3-pay__gh">' + esc(T(`
- **Màn** · Chọn ảnh bill chuyển khoản  
  `pages-pay.js:76 · + '</span><span class="v3-pay__ut"><b>' + esc(T(`
- **Màn** · Chỉ 1 ảnh chụp màn hình giao dịch.  
  `pages-pay.js:76 · ảnh bill chuyển khoản')) + '</b><span>' + esc(T(`
- **Màn** · Đang gửi ảnh…  
  `pages-pay.js:79 · ecking' ? '<span class="v3-pay__pill">' + esc(T(`
- **Màn** · Đổi ảnh  
  `pages-pay.js:79 · ft tn-btn--sm v3-pay__swap" data-pick>' + esc(T(`
- **Màn** · Ảnh bill đã chọn  
  `pages-pay.js:80 · mg src="' + esc(previewUrl) + '" alt="' + esc(T(`
- **Màn** · 1 ảnh · trả cả {n} khoản, {amount}  
  `pages-pay.js:81 · sc(file.name || 'bill') + '</b><span>' + esc(TN(`
- **Màn** · Đã gửi bill, chờ duyệt  
  `pages-pay.js:88 · return '<h1 class="v3-pay__h1">' + esc(T(`
- **Màn** · Chờ duyệt  
  `pages-pay.js:88 · -pay__sub"><span class="v3-pay__pill">' + esc(T(`
- **Màn** · Đã gửi bill cho admin. TrueNest đối chiếu chuyển khoản rồi báo __ADDRESS__ qua bot.  
  `pages-pay.js:89 · <p class="v3-pay__sub" role="status">' + esc(AT(`
- **Màn** · Đã gửi bill  
  `pages-pay.js:90 · pan class="v3-pay__n">1</span><div><b>' + esc(T(`
- **Màn** · {amount} cho {n} khoản  
  `pages-pay.js:90 · + esc(T('Đã gửi bill')) + '</b><span>' + esc(TN(`
- **Màn** · Chờ bên em duyệt  
  `pages-pay.js:91 · pan class="v3-pay__n">2</span><div><b>' + esc(T(`
- **Màn** · Duyệt xong em nhắn __ADDRESS__ ngay trong bot.  
  `pages-pay.js:91 · (T('Chờ bên em duyệt')) + '</b><span>' + esc(AT(`
- **Màn** · Bấm Lưu để đăng tin  
  `pages-pay.js:93 · pan class="v3-pay__n">3</span><div><b>' + esc(T(`
- **Màn** · Em hiện lại tin đang chờ, __ADDRESS__ bấm Lưu.  
  `pages-pay.js:93 · 'Bấm Lưu để đăng tin')) + '</b><span>' + esc(AT(`
- **Màn** · Trong lúc chờ duyệt, tin mới vẫn được giữ ở nháp, chưa đăng. Việc trả lời khách và lịch xem vẫn dùng bình thường.  
  `pages-pay.js:94 · (data.enforced ? hint(T(`
- **Màn** · Không có phí quá hạn  
  `pages-pay.js:97 · data.state === 'none') return center(IC.done, T(`
- **Màn** · __ADDRESS__ đang không nợ khoản nào quá {n} ngày. Cứ đăng tin như bình thường.  
  `pages-pay.js:97 · n center(IC.done, T('Không có phí quá hạn'), AT(`
- **Màn** · Bill chưa được duyệt  
  `pages-pay.js:101 ·  role="alert">' + IC.alert + '<div><b>' + esc(T(`
- **Màn** · Tin vẫn giữ ở nháp, __ADDRESS__ gửi lại ảnh khác.  
  `pages-pay.js:101 · b>' + esc((data.blocking && data.enforced) ? AT(`
- **Màn** · __ADDRESS__ gửi lại ảnh khác.  
  `pages-pay.js:101 · iữ ở nháp, __ADDRESS__ gửi lại ảnh khác.') : AT(`
- **Màn** · Đang gửi ảnh…  
  `pages-pay.js:104 · spin" aria-hidden="true"></span><span>' + esc(T(`
- **Màn** · 1 ảnh này trả cả {n} khoản ({amount}).  
  `pages-pay.js:106 · eturn h + hero() + fees() + preview() + hint(TN(`
- **Màn** · Chưa gửi được bill, thử lại giúp em.  
  `pages-pay.js:117 · errText = T((e && e.message) ||`
- **Màn** · Đã chép  
  `pages-pay.js:131 · ok) { if (ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Không chép được, __ADDRESS__ giữ lâu vào số để chép tay nhé.  
  `pages-pay.js:131 · hép')); } else { PF.haptic.error(); UI.toast(AT(`
- **Màn** · phí cần thanh toán  
  `pages-pay.js:136 · what: T(`
- **Màn** · Về trang chính  
  `pages-pay.js:143 · var home = { main: { text: T(`
- **Màn** · Đang gửi ảnh…  
  `pages-pay.js:145 ·  (mode === 'checking') return { main: { text: T(`
- **Màn** · Chọn ảnh khác  
  `pages-pay.js:146 · if (mode === 'error') return { main: { text: T(`
- **Màn** · Chọn ảnh khác  
  `pages-pay.js:147 · = 'rejected' && !file) return { main: { text: T(`
- **Màn** · Gửi bill  
  `pages-pay.js:148 · return { main: { text: T(`

### `webapp/static/v3/pages-pick.js` (5)

- **Màn** · Chốt giờ xem  
  `pages-pick.js:29 · -page v3-pick"><h1 class="sr-only">' + UI.esc(T(`
- **Màn** · lịch xem  
  `pages-pick.js:63 · 01) shell('session', U3.fix(UI.errorState(error,`
- **Màn** · Không tải được {what}  
  `pages-pick.js:65 · else shell('error', UI.msg('alert', T(`
- **Màn** · lịch xem  
  `pages-pick.js:65 · g('alert', T('Không tải được {what}', { what: T(`
- **Màn** · Thử lại  
  `pages-pick.js:65 · btn" data-retry>' + UI.esc(t('pick_retry') || T(`

### `webapp/static/v3/pages-post3.js` (100)

- **Màn** · Tiếng Việt  
  `pages-post3.js:12 · var LANGS = [['vi',`
- **Màn** · Không sao chép được, nhấn giữ chữ để chép  
  `pages-post3.js:16 ·  (ok === false) { PF.haptic.error(); UI.toast(T(`
- **Màn** · Căn chưa có tiêu đề  
  `pages-post3.js:20 · bel, l.district].filter(Boolean).join(' ') || T(`
- **Màn** · Cần nâng cấp gói  
  `pages-post3.js:22 · UI.sheet(T(`
- **Màn** · Bài đăng  
  `pages-post3.js:38 · te('/listings/:id/post', function () { return T(`
- **Màn** · Bài đăng  
  `pages-post3.js:41 · ctx.el.innerHTML = shell(T(`
- **Màn** · Ảnh kèm bài ({n})  
  `pages-post3.js:42 ·  class="v3-post-ct" data-photos-title>' + esc(T(`
- **Màn** · Đăng ở đâu  
  `pages-post3.js:43 · ata-cfg hidden><h2 class="v3-post-ct">' + esc(T(`
- **Màn** · Kênh  
  `pages-post3.js:44 · '<div class="v3-post-lb">' + esc(T(`
- **Màn** · Kênh  
  `pages-post3.js:44 · ata-channels role="group" aria-label="' + esc(T(`
- **Màn** · Ngôn ngữ  
  `pages-post3.js:45 · '<div class="v3-post-lb">' + esc(T(`
- **Màn** · Ngôn ngữ  
  `pages-post3.js:45 · data-langs role="tablist" aria-label="' + esc(T(`
- **Màn** · Đã chép sẵn chữ bài, dán vào nếu app chưa tự điền  
  `pages-post3.js:76 ·  (textCopied) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Chưa chép được chữ bài: bấm Sao chép bài đăng rồi dán vào  
  `pages-post3.js:77 · else UI.toast(T(`
- **Màn** · Ảnh đã sẵn sàng, bấm Chia sẻ lần nữa  
  `pages-post3.js:79 · else if (res === 'notallowed') UI.toast(T(`
- **Màn** · Đã sao chép, mở {channel} rồi dán bài  
  `pages-post3.js:80 · else if (res === 'error') copyOut(text, T(`
- **Màn** · Đã tải ảnh  
  `pages-post3.js:100 · lse; if (got) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Ảnh kèm bài ({n})  
  `pages-post3.js:117 · if (phTitleEl) phTitleEl.textContent = T(`
- **Màn** · Tải ảnh {n}  
  `pages-post3.js:119 · "' + esc(p.id || '') + '" aria-label="' + esc(T(`
- **Màn** · Ảnh bìa  
  `pages-post3.js:119 ·  (i === 0 ? '<b class="v3-post-cover">' + esc(T(`
- **Màn** · Căn chưa có ảnh. Bài sẽ đăng không kèm ảnh.  
  `pages-post3.js:120 · st-nophoto">' + I.camera(18) + '<span>' + esc(T(`
- **Màn** · Chạm ảnh để tải ảnh kèm tên  
  `pages-post3.js:121 · gth ? '<p class="v3-post-named"><span>' + esc(T(`
- **Màn** · Đổi kiểu  
  `pages-post3.js:121 · /post') + '" data-go="/settings/post">' + esc(T(`
- **Màn** · Tải cả {n} ảnh  
  `pages-post3.js:122 · tn--soft tn-btn--wide" data-named-all>' + esc(T(`
- **Màn** · Đã sao chép, mở {channel} rồi dán bài  
  `pages-post3.js:154 · else copyOut(text, T(`
- **Màn** · Đã sao chép, mở {channel} rồi dán bài  
  `pages-post3.js:160 · copyOut(text, T(`
- **Màn** · Đang chuẩn bị tin để gửi…  
  `pages-post3.js:167 · UI.toast(T(`
- **Màn** · Đã gửi  
  `pages-post3.js:171 · if (ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Chưa gửi  
  `pages-post3.js:171 · ess(); UI.toast(T('Đã gửi')); } else UI.toast(T(`
- **Màn** · Đã sao chép  
  `pages-post3.js:172 · PF.openTelegramShare('', text)) copyOut(text, T(`
- **Màn** · Bài dài quá chú thích ảnh của Telegram, tin gửi chỉ có chữ  
  `pages-post3.js:173 · if (r.kind === 'text') UI.toast(T(`
- **Màn** · Đã sao chép  
  `pages-post3.js:176 · PF.openTelegramShare('', text)) copyOut(text, T(`
- **Màn** · chưa có  
  `pages-post3.js:183 · ">' + esc(l[1]) + (has ? '' : '<small>' + esc(T(`
- **Màn** · Chưa tạo được bài {lang}  
  `pages-post3.js:205 · rr) ? UI.tierPrompt(genErr) : UI.msg('alert', T(`
- **Màn** · Chưa có bài {lang}  
  `pages-post3.js:206 · : UI.emptyState('doc', T(`
- **Màn** · Bấm Tạo bài đăng để em viết bài từ thông tin căn.  
  `pages-post3.js:206 · ('Chưa có bài {lang}', { lang: langName() }), T(`
- **Màn** · Tạo lại bài  
  `pages-post3.js:209 · n tn-btn--soft tn-btn--sm" data-regen>' + esc(T(`
- **Màn** · Thông tin căn đã đổi  
  `pages-post3.js:210 · n : '')) : '') + (outdated ? warn('<b>' + esc(T(`
- **Màn** · Xem trước  
  `pages-post3.js:211 · t-prev"><div class="v3-post-ph"><span>' + esc(T(`
- **Màn** · Sửa bài  
  `pages-post3.js:211 · d-edit" data-edit-post>' + I.pencil(14) + esc(T(`
- **Màn** · Ký tự  
  `pages-post3.js:213 · '<p class="v3-post-meta"><span>' + esc(T(`
- **Màn** · Dòng  
  `pages-post3.js:213 · tn-num">' + chars + '</b></span><span>' + esc(T(`
- **Màn** · Ngôn ngữ  
  `pages-post3.js:213 · tn-num">' + lines + '</b></span><span>' + esc(T(`
- **Màn** · Dùng làm mô tả căn  
  `pages-post3.js:214 · btn--soft tn-btn--wide" data-use-desc>' + esc(T(`
- **Màn** · Ảnh tự tải lên, bài viết đã sao chép, chỉ cần dán vào ô viết bài.  
  `pages-post3.js:215 · fb-hint hidden>' + I.doc(16) + '<span>' + esc(T(`
- **Màn** · Ảnh đầu tiên làm ảnh bìa. Chia sẻ gửi kèm ảnh có tên; máy không hỗ trợ thì chép chữ, tải ảnh ở trên rồi đăng kèm. Bấm Sửa bài để chỉnh lời.  
  `pages-post3.js:216 · -fn">' + I.doc(16) + '<span>' + esc(shareOn ? T(`
- **Màn** · Ảnh đầu tiên làm ảnh bìa. Chia sẻ chỉ gửi chữ của bài; tải ảnh có tên ở trên rồi đăng kèm. Bấm Sửa bài để chỉnh lời.  
  `pages-post3.js:216 · n rồi đăng kèm. Bấm Sửa bài để chỉnh lời.') : T(`
- **Màn** · bài đăng  
  `pages-post3.js:217 · }, { what:`
- **Màn** · bài đăng  
  `pages-post3.js:217 · eleton: postSkeleton(), errorHtml: U3.loadError(`
- **Màn** · Đã tạo bài {lang}  
  `pages-post3.js:226 · = API.newKey(); PF.haptic.success(); UI.toast(T(`
- **Màn** · Bài đăng đã được sửa tay. Tạo lại?  
  `pages-post3.js:244 · PF.confirm(SV((e.data && e.data.error_vi) || T(`
- **Màn** · Thay toàn bộ mô tả căn hiện tại bằng nội dung sau?  
  `pages-post3.js:255 · PF.confirm(T(`
- **Màn** · Đã thay mô tả căn  
  `pages-post3.js:259 · []).length > 0; PF.haptic.success(); UI.toast(T(`
- **Màn** · Sửa bài {lang}  
  `pages-post3.js:272 · UI.sheet(T(`
- **Màn** · Nội dung bài  
  `pages-post3.js:273 · v3-post-fld" for="v3-post-text"><span>' + esc(T(`
- **Màn** · Hủy  
  `pages-post3.js:274 · ass="tn-btn tn-btn--soft" data-cancel>' + esc(T(`
- **Màn** · Lưu bài  
  `pages-post3.js:274 ·  type="button" class="tn-btn" data-ok>' + esc(T(`
- **Màn** · Đã lưu bài  
  `pages-post3.js:281 · .kept || []).length > 0; sh.close(); UI.toast(T(`
- **Màn** · Tạo bài đăng  
  `pages-post3.js:292 · if (!text) return { main: { text: T(`
- **Màn** · Sao chép bài đăng  
  `pages-post3.js:294 · return { main: { text: T(`
- **Màn** · Đã sao chép  
  `pages-post3.js:294 ·  đăng'), onClick: function () { copyOut(text, T(`
- **Màn** · Đang tải ảnh {got}/{n}…  
  `pages-post3.js:294 · dary: { text: shareWaiting && shareProgress ? T(`
- **Màn** · Chia sẻ  
  `pages-post3.js:294 · hareProgress.got, n: shareProgress.total }) : T(`
- **Màn** · Tiếng Việt  
  `pages-post3.js:302 · var NATIVE = { vi:`
- **Màn** · Xem lại  
  `pages-post3.js:303 · pp.route('/send/review', function () { return T(`
- **Màn** · Xem lại  
  `pages-post3.js:307 · ctx.el.innerHTML = shell(T(`
- **Màn** · Chưa chọn căn nào  
  `pages-post3.js:307 · , 'v3-send-review', UI.emptyState('building', T(`
- **Màn** · Chọn căn trước khi gửi cho khách.  
  `pages-post3.js:307 · mptyState('building', T('Chưa chọn căn nào'), T(`
- **Màn** · Mở danh sách căn  
  `pages-post3.js:308 · '/listings') + '" data-go="/listings">' + esc(T(`
- **Màn** · Xem lại trước khi gửi  
  `pages-post3.js:311 · ctx.el.innerHTML = shell(T(`
- **Màn** · {n} căn cho 1 khách  
  `pages-post3.js:311 · end-review', '<div data-review-body></div>', TN(`
- **Màn** · Gửi cho  
  `pages-post3.js:322 · var toHtml = cl ? UI.sec(T(`
- **Màn** · Khách  
  `pages-post3.js:322 · an class="v3-snd-tt"><b>' + esc(clientName || T(`
- **Màn** · {n} căn sẽ gửi  
  `pages-post3.js:323 · return toHtml + UI.sec(TN(`
- **Màn** · {n} ngày  
  `pages-post3.js:326 ·  ? ' class="is-old"' : '') + '>' + (age > 0 ? T(`
- **Màn** · Hôm nay  
  `pages-post3.js:326 · '>' + (age > 0 ? T('{n} ngày', { n: age }) : TK(`
- **Màn** · hôm nay  
  `pages-post3.js:326 ·  > 0 ? T('{n} ngày', { n: age }) : TK('Hôm nay',`
- **Màn** · Bỏ  
  `pages-post3.js:327 · nd-rm" data-remove="' + esc(rid) + '">' + esc(T(`
- **Màn** · Mẫu tin  
  `pages-post3.js:330 · UI.sec(T(`
- **Màn** · Ngôn ngữ  
  `pages-post3.js:333 · UI.sec(T(`
- **Màn** · Lời nhắn  
  `pages-post3.js:336 · nd-msg"><div class="v3-post-ph"><span>' + esc(T(`
- **Màn** · Sao chép  
  `pages-post3.js:336 · button" class="v3-snd-edit" data-copy>' + esc(T(`
- **Màn** · Sửa  
  `pages-post3.js:336 · nd-edit" data-edit-msg>' + I.pencil(14) + esc(T(`
- **Màn** · Nội dung  
  `pages-post3.js:337 · review-message"><span class="sr-only">' + esc(T(`
- **Màn** · Khách của __ADDRESS__ thấy ngay tên, số điện thoại và Zalo của __ADDRESS__. Khách đến qua TrueNest chỉ thấy số sau khi chốt giờ xem.  
  `pages-post3.js:340 · -fn">' + I.lock(16) + '<span>' + UI.addressText(`
- **Màn** · Bỏ nội dung đã sửa?  
  `pages-post3.js:347 · PF.confirm(T(`
- **Màn** · Đang chuẩn bị tin để gửi…  
  `pages-post3.js:355 · if (!copy) say(T(`
- **Màn** · Đã sao chép tin nhắn  
  `pages-post3.js:367 · result) result.textContent = did === 'copy' ? T(`
- **Màn** · Đã gửi {n} căn cho {name}  
  `pages-post3.js:367 · did === 'copy' ? T('Đã sao chép tin nhắn') : TN(`
- **Màn** · khách  
  `pages-post3.js:367 · name}', ids.length, { name: r.client_name || TK(`
- **Màn** · Chưa gửi  
  `pages-post3.js:386 ·  { busy = false; key = API.newKey(); UI.toast(T(`
- **Màn** · Chọn cuộc trò chuyện để gửi  
  `pages-post3.js:389 · UI.toast(r.avail_text || T(`
- **Màn** · Đã sao chép liên kết  
  `pages-post3.js:394 · copied.then(function (c) { if (c.ok) UI.toast(T(`
- **Màn** · Link của căn  
  `pages-post3.js:394 · T('Đã sao chép liên kết')); else U3.copySheet(T(`
- **Màn** · Đã sao chép tin nhắn  
  `pages-post3.js:405 · -message]'); copyOut(tc ? tc.value : message, T(`
- **Màn** · tin nhắn  
  `pages-post3.js:420 · handle = UI.load(body, load, render, { what:`
- **Màn** · tin nhắn  
  `pages-post3.js:420 · n', skeleton: skeleton, errorHtml: U3.loadError(`
- **Màn** · Gửi cho {name}  
  `pages-post3.js:424 · return { main: { text: clientName ? T(`
- **Màn** · Gửi cho khách  
  `pages-post3.js:424 · ? T('Gửi cho {name}', { name: clientName }) : T(`
- **Màn** · Quay lại chọn  
  `pages-post3.js:425 · secondary: { text: T(`

### `webapp/static/v3/pages-report.js` (82)

- **Màn** · 7 ngày  
  `pages-report.js:17 · var RANGES = [['7d',`
- **Màn** · 30 ngày  
  `pages-report.js:17 · var RANGES = [['7d', '7 ngày'], ['30d',`
- **Màn** · Tất cả  
  `pages-report.js:17 · = [['7d', '7 ngày'], ['30d', '30 ngày'], ['all',`
- **Màn** · Đã gửi  
  `pages-report.js:19 · var TILES = [['sent', 'send', 'blue',`
- **Màn** · Lượt xem  
  `pages-report.js:19 · ', 'blue', 'Đã gửi'], ['views', 'eye', 'orange',`
- **Màn** · Liên hệ  
  `pages-report.js:19 · e', 'Lượt xem'], ['contacts', 'phone', 'purple',`
- **Màn** · Lịch xem  
  `pages-report.js:20 · ['viewings', 'calendar', 'teal',`
- **Màn** · Chốt thuê  
  `pages-report.js:20 · 'teal', 'Lịch xem'], ['deals', 'check', 'green',`
- **Màn** · Gọi  
  `pages-report.js:21 · var CHANNEL_NAME = { phone:`
- **Màn** · Trang cá nhân  
  `pages-report.js:23 · ram', whatsapp: 'WhatsApp', google: 'Google', m:`
- **Màn** · Mở trực tiếp  
  `pages-report.js:23 · ', google: 'Google', m: 'Trang cá nhân', direct:`
- **Màn** · Không rõ  
  `pages-report.js:23 · : 'Mở trực tiếp', truenest: 'TrueNest', unknown:`
- **Màn** · Giá đang cao hơn thị trường khoảng {p}%.  
  `pages-report.js:58 · == 'price' && t.pct != null) return ' ' + esc(T(`
- **Màn** · Căn mới có {n} ảnh, thêm ảnh để khách thấy rõ căn.  
  `pages-report.js:59 · 'photos' && t.count != null) return ' ' + esc(T(`
- **Màn** · Bài đăng {src} nên ghi rõ giá và thêm ảnh.  
  `pages-report.js:60 · (t.reason === 'state_price') return ' ' + esc(T(`
- **Màn** · Khách xem qua {src} liên hệ nhiều nhất: {x} trên {n} lượt xem. Gửi căn này cho khách qua {src} trước.  
  `pages-report.js:65 · return sentence(`
- **Màn** · {src} mang {n} lượt xem nhưng chưa ai liên hệ.  
  `pages-report.js:69 · return sentence(`
- **Màn** · {n} khách chưa xem link sau 3 ngày. Nhắc lại họ.  
  `pages-report.js:71 · return sentence(`
- **Màn** · Xem lịch xem, chốt thuê, khách TrueNest giới thiệu, liên hệ theo kênh và nguồn lượt xem của căn này.  
  `pages-report.js:86 · '<p>' + esc(T(`
- **Màn** · Xem gói Premium  
  `pages-report.js:87 · s="lr-btn" data-go="/profile/upgrade">' + esc(T(`
- **Màn** · Chưa gửi căn này cho khách nào  
  `pages-report.js:91 · ata-lr-empty><div class="lr-empty"><b>' + esc(T(`
- **Màn** · Gửi căn cho khách hợp để xem ai xem link, ai liên hệ __ADDRESS__.  
  `pages-report.js:92 · esc(UI.addressText(`
- **Màn** · Hiệu quả của căn  
  `pages-report.js:100 · ght) { return '<div class="lr-sec"><b>' + esc(T(`
- **Màn** · 30 ngày qua  
  `pages-report.js:103 ·  '<span class="lr-more" data-lr-range>' + esc(T(`
- **Màn** · Xem chi tiết  
  `pages-report.js:108 · '<div class="lr-foot"><span>' + esc(T(`
- **Màn** · Chưa tải được trang. Kiểm tra mạng rồi thử lại.  
  `pages-report.js:117 · esc(gone ? UI.sessionExpiredText(e) : T(`
- **Màn** · Thử lại  
  `pages-report.js:118 · lass="tn-btn tn-btn--soft" data-retry>' + esc(T(`
- **Màn** · báo cáo căn  
  `pages-report.js:123 · { what: T(`
- **Màn** · Liên hệ theo kênh  
  `pages-report.js:137 · ="0 0 120 120" role="img" aria-label="' + esc(T(`
- **Màn** · lượt  
  `pages-report.js:138 · y="76" text-anchor="middle" class="u">' + esc(T(`
- **Màn** · Liên hệ theo kênh  
  `pages-report.js:145 · return '<div data-lr-channels>' + sec(T(`
- **Màn** · {n} lượt · {k} khách  
  `pages-report.js:145 · a-lr-channels>' + sec(T('Liên hệ theo kênh'), T(`
- **Màn** · Gợi ý cho __ADDRESS__  
  `pages-report.js:152 · gth ? '<div data-lr-tips>' + sec(UI.addressText(`
- **Màn** · {n} xem · {k} liên hệ  
  `pages-report.js:161 · esc(c ? T(`
- **Màn** · {n} xem · chưa liên hệ  
  `pages-report.js:161 ·  · {k} liên hệ', { n: num(s.views), k: c }) : T(`
- **Màn** · Nguồn lượt xem và liên hệ theo kênh có từ {date}. Trước ngày đó chỉ có tổng lượt xem.  
  `pages-report.js:166 · ? '<p class="lr-hint" data-lr-since>' + esc(T(`
- **Màn** · Nguồn lượt xem  
  `pages-report.js:167 · return '<div data-lr-sources>' + sec(T(`
- **Màn** · Lượt xem theo ngày  
  `pages-report.js:174 · return '<div data-lr-daily>' + sec(T(`
- **Màn** · lượt xem  
  `pages-report.js:174 · class="sum"><span><b>' + views + '</b>' + esc(T(`
- **Màn** · khách xem  
  `pages-report.js:175 · >' + num(t.views.clients_seen) + '</b>' + esc(T(`
- **Màn** · lượt liên hệ  
  `pages-report.js:175 · .contacts && t.contacts.value) + '</b>' + esc(T(`
- **Màn** · hôm nay  
  `pages-report.js:177 ·  + esc(ddmm(mid.day)) + '</span><span>' + esc(T(`
- **Màn** · Khách TrueNest giới thiệu  
  `pages-report.js:181 · ox="0 0 64 64" role="img" aria-label="' + esc(T(`
- **Màn** · Đã chốt  
  `pages-report.js:186 · var STATE = { closed: [`
- **Màn** · Đã liên hệ  
  `pages-report.js:186 · ATE = { closed: ['Đã chốt', 'won'], contacted: [`
- **Màn** · Đã xem  
  `pages-report.js:186 · , 'won'], contacted: ['Đã liên hệ', ''], seen: [`
- **Màn** · Chưa xem  
  `pages-report.js:186 · ã liên hệ', ''], seen: ['Đã xem', ''], unseen: [`
- **Màn** · Gửi {date}  
  `pages-report.js:191 · var parts = [T(`
- **Màn** · xem {n} lần  
  `pages-report.js:192 · if (num(c.opens) > 0) parts.push(TN(`
- **Màn** · Từng khách ({n})  
  `pages-report.js:202 · return '<div data-lr-clients>' + sec(T(`
- **Màn** · Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào.  
  `pages-report.js:203 · '<p class="lr-note" data-lr-note>' + esc(T(`
- **Màn** · Giá {price} cao hơn thị trường {p}%  
  `pages-report.js:213 · return ['chart', sentence(`
- **Màn** · Giá giữa của {n} căn {beds} tương tự ở {district} là {median}.  
  `pages-report.js:214 · T(`
- **Màn** · Sửa giá  
  `pages-report.js:215 · T(`
- **Màn** · Mới có {n} ảnh  
  `pages-report.js:217 · return ['camera', sentence(`
- **Màn** · Thêm ảnh phòng ngủ, bếp, view để khách thấy rõ căn.  
  `pages-report.js:218 · T(`
- **Màn** · Thêm ảnh  
  `pages-report.js:218 · phòng ngủ, bếp, view để khách thấy rõ căn.'), T(`
- **Màn** · {n} khách của __ADDRESS__ hợp căn này nhưng chưa được gửi  
  `pages-report.js:220 · return ['users', sentence(`
- **Màn** · Ngân sách và khu vực khớp với căn.  
  `pages-report.js:221 · T(`
- **Màn** · Gửi {n} khách  
  `pages-report.js:221 · T('Ngân sách và khu vực khớp với căn.'), T(`
- **Màn** · Còn thiếu {fields}  
  `pages-report.js:223 · return ['pencil', sentence(`
- **Màn** · Điền đủ để khách so được căn này với căn khác.  
  `pages-report.js:224 · T(`
- **Màn** · Sửa thông tin  
  `pages-report.js:224 ·  đủ để khách so được căn này với căn khác.'), T(`
- **Màn** · Lần cuối xác nhận còn trống {n} ngày trước  
  `pages-report.js:226 · return ['clock', sentence(`
- **Màn** · Xác nhận lại để khách biết căn vẫn còn.  
  `pages-report.js:227 · T(`
- **Màn** · Xác nhận còn trống  
  `pages-report.js:227 · T('Xác nhận lại để khách biết căn vẫn còn.'), T(`
- **Màn** · Căn đang {word} khỏi trang cá nhân  
  `pages-report.js:229 · return ['eye', sentence(`
- **Màn** · ẩn  
  `pages-report.js:229 · 'Căn đang {word} khỏi trang cá nhân', { word: T(`
- **Màn** · Khách mở trang của __ADDRESS__ không thấy căn này.  
  `pages-report.js:230 · UI.addressText(`
- **Màn** · Hiện lại trên trang  
  `pages-report.js:230 ·  trang của __ADDRESS__ không thấy căn này.'), T(`
- **Màn** · Thẻ căn hiện {n} lần trên trang nhưng chưa ai bấm  
  `pages-report.js:232 · return ['alert', sentence(`
- **Màn** · Thử đổi ảnh bìa hoặc ghi giá rõ hơn.  
  `pages-report.js:233 · T(`
- **Màn** · Đổi ảnh bìa  
  `pages-report.js:233 · T('Thử đổi ảnh bìa hoặc ghi giá rõ hơn.'), T(`
- **Màn** · Vì sao chưa ai xem?  
  `pages-report.js:246 · return '<div data-lr-cold>' + sec(T(`
- **Màn** · Gợi ý tính từ giá, ảnh, thông tin của căn và danh sách khách của __ADDRESS__. Giá thị trường chỉ so khi có từ 5 căn tương tự.  
  `pages-report.js:247 · '<p class="lr-note">' + esc(UI.addressText(`
- **Màn** · Khoảng thời gian  
  `pages-report.js:252 · s="v3-seg" role="tablist" aria-label="' + esc(T(`
- **Màn** · {price} /tháng · chưa ai xem {n} ngày  
  `pages-report.js:257 · var l = d.listing || {}, sub = d.cold ? T(`
- **Màn** · /tháng  
  `pages-report.js:257 · ld.days) }) : priceLine(l.price_text) + ' ' + T(`
- **Màn** · Hiệu quả của căn  
  `pages-report.js:272 · ('/listings/:id/report', function () { return T(`
- **Màn** · báo cáo căn  
  `pages-report.js:280 · what: T(`
- **Màn** · báo cáo căn  
  `pages-report.js:280 · on: screenSkeleton(), errorHtml: U3.loadError(T(`
- **Màn** · Đã xác nhận còn trống {n} căn  
  `pages-report.js:305 · if (kind === 'confirm') UI.toast(T(`

### `webapp/static/v3/pages-settings.js` (306)

- **Màn** · Miễn phí  
  `pages-settings.js:9 · var TIER = { free:`
- **Màn** · Bộ màu  
  `pages-settings.js:25 · v3-grp" role="radiogroup" aria-label="' + esc(T(`
- **Màn** · Kiểu danh sách căn  
  `pages-settings.js:30 · v3-grp" role="radiogroup" aria-label="' + esc(T(`
- **Màn** · Ngôn ngữ · Language  
  `pages-settings.js:36 · v3-grp" role="radiogroup" aria-label="' + esc(T(`
- **Màn** · Xem thử kiểu danh sách  
  `pages-settings.js:49 · urn '<div class="v3-prev" aria-label="' + esc(T(`
- **Màn** · Sắp trống  
  `pages-settings.js:50 ·  aria-hidden="true">' + esc(l.soon === true ? T(`
- **Màn** · Cần chú ý  
  `pages-settings.js:50 · === true ? T('Sắp trống') : l.attn === true ? T(`
- **Màn** · Căn mới nhất, hiện theo kiểu đang chọn.  
  `pages-settings.js:52 · /span></div></div><p class="tn-fnote">' + esc(T(`
- **Màn** · Bộ màu  
  `pages-settings.js:57 · var h = UI.sec(T(`
- **Màn** · Sáng hoặc tối vẫn theo Telegram. Khách thuê luôn thấy bộ mặc định.  
  `pages-settings.js:58 · ss="v3-note">' + I.globe(16) + '<span>' + esc(T(`
- **Màn** · Kiểu danh sách căn  
  `pages-settings.js:59 · UI.sec(T(`
- **Màn** · Ngôn ngữ · Language  
  `pages-settings.js:61 · UI.sec(T(`
- **Màn** · Thiết lập  
  `pages-settings.js:62 · UI.sec(T(`
- **Màn** · Cài đặt thông báo  
  `pages-settings.js:63 · /profile/notifications', icon: 'bell', label: T(`
- **Màn** · Bài đăng hiện gì  
  `pages-settings.js:64 · w({ to: '/settings/post', icon: 'doc', label: T(`
- **Màn** · Mặc định khi đăng căn  
  `pages-settings.js:65 · '/settings/defaults', icon: 'sliders', label: T(`
- **Màn** · Cọc, thuê tối thiểu, thú cưng, ngày trống  
  `pages-settings.js:65 · ers', label: T('Mặc định khi đăng căn'), sub: T(`
- **Màn** · Thông tin liên hệ  
  `pages-settings.js:66 · : '/settings/contacts', icon: 'phone', label: T(`
- **Màn** · Chọn kênh liên hệ với khách  
  `pages-settings.js:66 ·  && p.contacts ? contactSummary(p.contacts) : T(`
- **Màn** · Trang Môi giới cá nhân của tôi  
  `pages-settings.js:67 · ({ to: '/settings/kho', icon: 'globe', label: T(`
- **Màn** · Liên kết Zalo / WhatsApp  
  `pages-settings.js:68 · to: '/settings/bridges', icon: 'link', label: T(`
- **Màn** · Liên kết để chuyển tiếp bài về bot  
  `pages-settings.js:68 · : p && p.bridges ? bridgeSummary(p.bridges) : T(`
- **Màn** · Hỗ trợ  
  `pages-settings.js:69 · 3.row({ to: '/support', icon: 'alert', label: T(`
- **Màn** · Hỏi, khiếu nại hoặc báo lỗi cho TrueNest  
  `pages-settings.js:69 · ort', icon: 'alert', label: T('Hỗ trợ'), sub: T(`
- **Màn** · Điều khoản và quyền riêng tư  
  `pages-settings.js:70 · U3.row({ to: '/terms', icon: 'doc', label: T(`
- **Màn** · Xem lại điều khoản  
  `pages-settings.js:70 · abel: T('Điều khoản và quyền riêng tư'), sub: T(`
- **Màn** · Hướng dẫn  
  `pages-settings.js:71 · U3.row({ to: '/help', icon: 'help', label: T(`
- **Màn** · Quản trị  
  `pages-settings.js:73 · if (p && p.is_admin) h += UI.sec(T(`
- **Màn** · Quản trị  
  `pages-settings.js:73 · .row({ to: '/admin', icon: 'settings', label: T(`
- **Màn** · Cài đặt  
  `pages-settings.js:104 · App.route('/settings', T(`
- **Màn** · Cài đặt  
  `pages-settings.js:105 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · cài đặt  
  `pages-settings.js:108 · what: T(`
- **Màn** · Không tải được cài đặt  
  `pages-settings.js:109 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại. Các lựa chọn vẫn được giữ nguyên.  
  `pages-settings.js:109 · rn U3.failure(e, T('Không tải được cài đặt'), T(`
- **Màn** · Xem thử  
  `pages-settings.js:115 · if (first) slot.innerHTML = UI.sec(T(`
- **Màn** · tài khoản Zalo nhận tin của TrueNest  
  `pages-settings.js:137 · : { name: 'Zalo', icon: 'zalo', acc: 'blue', to:`
- **Màn** · số WhatsApp nhận tin của TrueNest  
  `pages-settings.js:138 ·  'WhatsApp', icon: 'whatsapp', acc: 'green', to:`
- **Màn** · {name} đã liên kết  
  `pages-settings.js:145 · return T(s === 'on' ?`
- **Màn** · {name} chưa liên kết  
  `pages-settings.js:145 · === 'on' ? '{name} đã liên kết' : s === 'none' ?`
- **Màn** · {name} chưa bật  
  `pages-settings.js:145 · n kết' : s === 'none' ? '{name} chưa liên kết' :`
- **Màn** · Nhận tin «Đã liên kết» là xong: tin chuyển tiếp trên {app} sẽ tự về bot Telegram này.  
  `pages-settings.js:153 · if (m) return T(`
- **Màn** · Mở {app}, gửi mã cho {to}.  
  `pages-settings.js:155 · if (m) return T(`
- **Màn** · Đã liên kết  
  `pages-settings.js:160 · e = s === 'on' ? '<span class="v3-bd">' + esc(T(`
- **Màn** · Chưa liên kết  
  `pages-settings.js:160 · e' ? '<span class="v3-bd v3-bd--soft">' + esc(T(`
- **Màn** · Chưa bật  
  `pages-settings.js:160 · >' : '<span class="v3-bd v3-bd--soft">' + esc(T(`
- **Màn** · Liên kết lúc {time}  
  `pages-settings.js:166 · '<span class="v3-brg__t">' + esc(T(`
- **Màn** · Chưa liên kết. Tin chuyển tiếp trên {app} chưa về được bot.  
  `pages-settings.js:169 · h += '<p class="v3-brg__p">' + esc(T(`
- **Màn** · Bot này chưa bật cầu {name} nên chưa liên kết được. Khi bật, mục này sẽ cho lấy mã.  
  `pages-settings.js:171 · h += '<p class="v3-brg__p">' + esc(T(`
- **Màn** · Sao chép mã ở trên.  
  `pages-settings.js:176 · [T(`
- **Màn** · Mở {app}, gửi mã cho {to}.  
  `pages-settings.js:176 · [T('Sao chép mã ở trên.'), T(`
- **Màn** · Nhận tin «Đã liên kết» là xong: tin chuyển tiếp trên {app} sẽ tự về bot Telegram này.  
  `pages-settings.js:176 ·  mã cho {to}.', { app: b.app, to: T(b.to) }), T(`
- **Màn** · Mã liên kết  
  `pages-settings.js:177 · 3-brg__code"><span class="v3-brg__lb">' + esc(T(`
- **Màn** · Sao chép  
  `pages-settings.js:178 · esc(code.code) + '">' + I.clipboard(16) + esc(T(`
- **Màn** · Mã QR mở {app}  
  `pages-settings.js:182 · r) + '" width="168" height="168" alt="' + esc(T(`
- **Màn** · Đang dùng máy tính? Quét mã này bằng điện thoại để mở {app}.  
  `pages-settings.js:183 · '<figcaption>' + esc(T(`
- **Màn** · Số TrueNest  
  `pages-settings.js:188 · fb"><span>' + esc(bridgeText(tx.contact_label ||`
- **Màn** · " data-brg-what="số">  
  `pages-settings.js:189 · -sm" data-brg-copy="' + esc(code.contact_copy) +`
- **Màn** · Sao chép số  
  `pages-settings.js:189 ·  data-brg-what="số">' + I.clipboard(16) + esc(T(`
- **Màn** · Không mở được?  
  `pages-settings.js:191 · = '<p class="tn-fnote v3-brg__resend">' + esc(T(`
- **Màn** · Gửi lại link vào Telegram  
  `pages-settings.js:191 · 3-brg__lnk" data-brg-send="' + k + '">' + esc(T(`
- **Màn** · Mã dùng 1 lần, hiệu lực {n} phút. Lấy mã mới (ở đây hoặc trong bot) thì mã cũ hết dùng.  
  `pages-settings.js:192 · '<p class="tn-fnote">' + esc(T(`
- **Màn** · Lấy mã mới  
  `pages-settings.js:195 · t="get:' + k + '">' + I.link(16) + esc(code ? T(`
- **Màn** · Lấy mã liên kết  
  `pages-settings.js:195 · ' + I.link(16) + esc(code ? T('Lấy mã mới') : T(`
- **Màn** · Hủy liên kết  
  `pages-settings.js:196 · -danger" data-brg-act="off:' + k + '">' + esc(T(`
- **Màn** · Xem gói Premium  
  `pages-settings.js:203 · s="tn-btn" data-go="/profile/upgrade">' + esc(T(`
- **Màn** · Tên người dùng Telegram  
  `pages-settings.js:214 · 'Telegram', icon: 'send', acc: 'blue', label: T(`
- **Màn** · Nhập tên người dùng Telegram dạng @ten_nguoi_dung (5–32 ký tự chữ, số hoặc dấu gạch dưới) hoặc link t.me/ten.  
  `pages-settings.js:215 · bad: T(`
- **Màn** · Số điện thoại hoặc liên kết Zalo  
  `pages-settings.js:216 · me: 'Zalo', icon: 'zalo', acc: 'blue', label: T(`
- **Màn** · 0905 123 456 hoặc zalo.me/...  
  `pages-settings.js:216 · l: T('Số điện thoại hoặc liên kết Zalo'), ph: T(`
- **Màn** · Nhập số điện thoại Zalo gồm 10 chữ số hoặc liên kết dạng zalo.me/...  
  `pages-settings.js:217 · bad: T(`
- **Màn** · Số điện thoại WhatsApp  
  `pages-settings.js:218 · sApp', icon: 'whatsapp', acc: 'green', label: T(`
- **Màn** · Nhập số WhatsApp kèm mã quốc gia, ví dụ +84 905 123 456, hoặc số 0905 123 456.  
  `pages-settings.js:219 · bad: T(`
- **Màn** · Lấy từ số điện thoại trong hồ sơ  
  `pages-settings.js:221 · var CT_SRC = { phone: T(`
- **Màn** · Lấy từ tên người dùng Telegram  
  `pages-settings.js:221 · Lấy từ số điện thoại trong hồ sơ'), telegram: T(`
- **Màn** · Lấy từ tài khoản WhatsApp đã liên kết  
  `pages-settings.js:221 ·  T('Lấy từ tên người dùng Telegram'), bridge: T(`
- **Màn** · Nút Gọi luôn hiển thị nếu hồ sơ có số điện thoại. Các kênh đã tắt sẽ không hiển thị trên trang giới thiệu căn.  
  `pages-settings.js:222 · var CT_IDLE = T(`
- **Màn** · Có thay đổi chưa lưu. Bấm «Lưu thay đổi» để áp dụng cho trang giới thiệu căn.  
  `pages-settings.js:223 · var CT_DIRTY = T(`
- **Màn** · Vui lòng chọn ảnh PNG, JPG hoặc WebP.  
  `pages-settings.js:225 · var QR_BAD_TYPE = T(`
- **Màn** · Ảnh vượt quá 2 MB. Vui lòng chọn ảnh nhỏ hơn.  
  `pages-settings.js:225 · chọn ảnh PNG, JPG hoặc WebP.'), QR_BAD_SIZE = T(`
- **Màn** · Chọn kênh liên hệ với khách  
  `pages-settings.js:234 · if (!c || !c.channels) return T(`
- **Màn** · Hiển thị: Gọi · {list}  
  `pages-settings.js:236 · return on.length ? T(`
- **Màn** · Chỉ hiển thị nút Gọi  
  `pages-settings.js:236 · ị: Gọi · {list}', { list: on.join(' · ') }) : T(`
- **Màn** · Hiện trên trang giới thiệu căn  
  `pages-settings.js:259 · v3-ct__sw"><span id="ct-sw-' + k + '">' + esc(T(`
- **Màn** · Mã QR Zalo  
  `pages-settings.js:264 · return '<span class="v3-ct__qrl">' + esc(T(`
- **Màn** · Mã QR Zalo  
  `pages-settings.js:265 · ct__qrimg" src="' + esc(qr) + '" alt="' + esc(T(`
- **Màn** · Đổi ảnh  
  `pages-settings.js:266 · "tn-btn tn-btn--soft" data-ct-qr-pick>' + esc(T(`
- **Màn** · Xóa ảnh  
  `pages-settings.js:267 · tn-btn tn-btn--danger" data-ct-qr-del>' + esc(T(`
- **Màn** · Tải ảnh lên  
  `pages-settings.js:268 · "tn-btn tn-btn--soft" data-ct-qr-pick>' + esc(T(`
- **Màn** · Định dạng PNG, JPG hoặc WebP, tối đa 2 MB. Khách có thể quét mã QR khi bấm nút Zalo trên trang giới thiệu căn.  
  `pages-settings.js:271 · '<p class="tn-fnote">' + esc(T(`
- **Màn** · Chưa có kênh liên hệ nào  
  `pages-settings.js:279 · ps.join('') : '<span class="tn-fnote">' + esc(T(`
- **Màn** · Chọn các kênh liên hệ hiển thị trên trang giới thiệu căn. Nút Gọi sử dụng số điện thoại trong hồ sơ.  
  `pages-settings.js:282 · ss="v3-note">' + I.phone(16) + '<span>' + esc(T(`
- **Màn** · Xem trước thông tin liên hệ  
  `pages-settings.js:283 · ct-pv"><div class="v3-spost-pv__h"><b>' + esc(T(`
- **Màn** · Thông tin liên hệ  
  `pages-settings.js:287 · App.route('/settings/contacts', T(`
- **Màn** · Thông tin liên hệ  
  `pages-settings.js:288 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · thông tin liên hệ  
  `pages-settings.js:320 · }, { what: T(`
- **Màn** · Không tải được thông tin liên hệ  
  `pages-settings.js:321 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại. Thông tin đã lưu vẫn được giữ nguyên.  
  `pages-settings.js:321 · ure(e, T('Không tải được thông tin liên hệ'), T(`
- **Màn** · Xóa ảnh mã QR Zalo?  
  `pages-settings.js:351 · PF.confirm(T(`
- **Màn** · Đã xóa mã QR ✓  
  `pages-settings.js:353 · n; qrPaint(''); PF.haptic.success(); UI.toast(T(`
- **Màn** · Đang tải ảnh…  
  `pages-settings.js:364 · ibute('aria-busy', 'true'); btn.textContent = T(`
- **Màn** · Đã lưu mã QR ✓  
  `pages-settings.js:369 · & z.qr) || ''); PF.haptic.success(); UI.toast(T(`
- **Màn** · Vui lòng kiểm tra các trường được đánh dấu trước khi lưu.  
  `pages-settings.js:380 · if (bad) { PF.haptic.error(); say(T(`
- **Màn** · Đã lưu lúc {time} ✓. Thay đổi sẽ hiển thị khi khách mở lại trang giới thiệu căn.  
  `pages-settings.js:395 · say(T(`
- **Màn** · Đã lưu thông tin liên hệ ✓  
  `pages-settings.js:396 · UI.toast(T(`
- **Màn** · Vui lòng kiểm tra các trường được đánh dấu trước khi lưu.  
  `pages-settings.js:403 · say(T(`
- **Màn** · Đang lưu…  
  `pages-settings.js:411 · return { main: { text: saving ? T(`
- **Màn** · Lưu thay đổi  
  `pages-settings.js:411 · urn { main: { text: saving ? T('Đang lưu…') : T(`
- **Màn** · Bỏ những thay đổi chưa lưu?  
  `pages-settings.js:418 · PF.confirm(T(`
- **Màn** · Liên kết Zalo / WhatsApp  
  `pages-settings.js:423 · App.route('/settings/bridges', T(`
- **Màn** · Liên kết Zalo / WhatsApp  
  `pages-settings.js:424 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Liên kết một lần, từ đó bài chuyển tiếp trên Zalo hoặc WhatsApp tự về bot để đăng căn.  
  `pages-settings.js:424 · 3-brg__intro">' + I.link(16) + '<span>' + esc(T(`
- **Màn** · trạng thái liên kết  
  `pages-settings.js:437 · what: T(`
- **Màn** · Không tải được trạng thái liên kết  
  `pages-settings.js:438 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại.  
  `pages-settings.js:438 · e(e, T('Không tải được trạng thái liên kết'), T(`
- **Màn** · Chưa có kênh liên kết nào  
  `pages-settings.js:439 · empty: UI.emptyState('link', T(`
- **Màn** · Máy chủ chưa trả về kênh Zalo hay WhatsApp.  
  `pages-settings.js:439 · State('link', T('Chưa có kênh liên kết nào'), T(`
- **Màn** · số  
  `pages-settings.js:446 · var isNum = cp.getAttribute('data-brg-what') ===`
- **Màn** · Đã sao chép số.  
  `pages-settings.js:449 ·  (ok) { PF.haptic.success(); UI.toast(isNum ? T(`
- **Màn** · Đã sao chép mã liên kết.  
  `pages-settings.js:449 · ss(); UI.toast(isNum ? T('Đã sao chép số.') : T(`
- **Màn** · Không sao chép được, anh/chị chép tay giúp em nhé.  
  `pages-settings.js:449 · kết.')); } else { PF.haptic.error(); UI.toast(T(`
- **Màn** · Đã chép mã, dán vào Zalo rồi gửi  
  `pages-settings.js:461 · UI.toast(done ? T(`
- **Màn** · Không chép được mã, anh/chị nhớ mã {code} rồi dán vào Zalo nhé.  
  `pages-settings.js:461 · one ? T('Đã chép mã, dán vào Zalo rồi gửi') : T(`
- **Màn** · Đã gửi link vào chat Telegram với bot.  
  `pages-settings.js:471 · ] = r; paint(); PF.haptic.success(); UI.toast(T(`
- **Màn** · Bot này chưa bật cầu {name} nên chưa lấy mã được.  
  `pages-settings.js:482 · status === 409) { loader.reloadQuietly(); say(T(`
- **Màn** · Hủy liên kết {name}? Tin chuyển tiếp trên {app} sẽ không về bot nữa. Muốn liên kết lại thì lấy mã mới.  
  `pages-settings.js:490 · PF.confirm(T(`
- **Màn** · Đã hủy liên kết {name}.  
  `pages-settings.js:494 · s[ch]; paint(); PF.haptic.success(); UI.toast(T(`
- **Màn** · Chỉ quận  
  `pages-settings.js:508 · var LEVELS = { district: T(`
- **Màn** · Quận + phường  
  `pages-settings.js:508 · var LEVELS = { district: T('Chỉ quận'), ward: T(`
- **Màn** · Thêm tên đường  
  `pages-settings.js:508 · Chỉ quận'), ward: T('Quận + phường'), street: T(`
- **Màn** · Đầy đủ  
  `pages-settings.js:508 ·  phường'), street: T('Thêm tên đường'), full: T(`
- **Màn** · Tiếng Việt  
  `pages-settings.js:509 · var POST_LANGS = [['vi',`
- **Màn** · tiếng Việt  
  `pages-settings.js:510 · var LANG_NAME = { vi: T(`
- **Màn** · tiếng Anh  
  `pages-settings.js:510 · var LANG_NAME = { vi: T('tiếng Việt'), en: T(`
- **Màn** · tiếng Hàn  
  `pages-settings.js:510 ·  vi: T('tiếng Việt'), en: T('tiếng Anh'), ko: T(`
- **Màn** · tiếng Trung  
  `pages-settings.js:510 · , en: T('tiếng Anh'), ko: T('tiếng Hàn'), zh: T(`
- **Màn** · tiếng Nga  
  `pages-settings.js:510 · ko: T('tiếng Hàn'), zh: T('tiếng Trung'), ru: T(`
- **Màn** · Thêm số điện thoại  
  `pages-settings.js:511 · var POST_SWITCHES = [['show_phone', 'phone', T(`
- **Màn** · Hiện ở cuối bài đăng  
  `pages-settings.js:511 · how_phone', 'phone', T('Thêm số điện thoại'), T(`
- **Màn** · Tự thêm hashtag khu vực  
  `pages-settings.js:512 · ['hashtags', 'tag', T(`
- **Màn** · Ví dụ #chothue #danang #sontra  
  `pages-settings.js:512 · shtags', 'tag', T('Tự thêm hashtag khu vực'), T(`
- **Màn** · Cọc và thuê tối thiểu  
  `pages-settings.js:513 · var POST_SHOWS = [['show_deposit', T(`
- **Màn** · Chi phí  
  `pages-settings.js:513 · , T('Cọc và thuê tối thiểu')], ['show_costs', T(`
- **Màn** · Điều kiện thuê  
  `pages-settings.js:513 ·  ['show_costs', T('Chi phí')], ['show_terms', T(`
- **Màn** · Thẻ kem  
  `pages-settings.js:516 · var NAMEBAR_STYLES = [['kem', T(`
- **Màn** · Dải kem ghép dưới ảnh, không che ảnh  
  `pages-settings.js:516 · var NAMEBAR_STYLES = [['kem', T('Thẻ kem'), T(`
- **Màn** · Thẻ trong suốt  
  `pages-settings.js:516 · em ghép dưới ảnh, không che ảnh')], ['trong', T(`
- **Màn** · Dải kính mờ đè lên mép dưới ảnh  
  `pages-settings.js:516 · ng che ảnh')], ['trong', T('Thẻ trong suốt'), T(`
- **Màn** · Đổi xong bấm Lưu cài đặt. Bài đăng mới dùng cài đặt đã lưu.  
  `pages-settings.js:518 · var POST_IDLE = T(`
- **Màn** · Nội dung  
  `pages-settings.js:531 · d v3-card v3-spost"><b class="v3-sub">' + esc(T(`
- **Màn** · Ngôn ngữ bài đăng  
  `pages-settings.js:532 ·  class="v3-spost__lb" id="spost-lang">' + esc(T(`
- **Màn** · Chữ ký cuối bài  
  `pages-settings.js:537 ·  class="v3-spost__lb" for="spost-sig">' + esc(T(`
- **Màn** · Ví dụ: Kevin · 09xx xxx 123 · Zalo  
  `pages-settings.js:538 · maxlength="200" rows="2" placeholder="' + esc(T(`
- **Màn** · Tối đa 200 ký tự, 3 dòng.  
  `pages-settings.js:539 · '<p class="tn-fnote">' + esc(T(`
- **Màn** · Địa chỉ  
  `pages-settings.js:543 · var address = UI.sec(T(`
- **Màn** · Hiển thị  
  `pages-settings.js:547 · var shows = UI.sec(T(`
- **Màn** · Ảnh kèm bài  
  `pages-settings.js:551 · var photo = UI.sec(T(`
- **Màn** · Hiện logo TrueNest  
  `pages-settings.js:554 · }).concat([U3.row({ label: T(`
- **Màn** · Hiện logo TrueNest  
  `pages-settings.js:555 · ss="switch" role="switch" aria-label="' + esc(T(`
- **Màn** · Hiện logo TrueNest  
  `pages-settings.js:555 · 'photo_namebar_brand', s.photo_namebar_brand, T(`
- **Màn** · Gói Premium mới tắt được  
  `pages-settings.js:556 · (locked ? '<p class="tn-fnote">' + esc(T(`
- **Màn** · Xem gói Premium  
  `pages-settings.js:556 · ade') + '" data-go="/profile/upgrade">' + esc(T(`
- **Màn** · Xem thử bài đăng  
  `pages-settings.js:563 · ead = '<div class="v3-spost-pv__h"><b>' + esc(T(`
- **Màn** · Đang dựng bài xem thử…  
  `pages-settings.js:564 · ') return head + '<p class="tn-fnote">' + esc(T(`
- **Màn** · Chưa có căn nào để xem thử. Thêm căn đầu tiên để thấy bài đăng mẫu.  
  `pages-settings.js:566 · t) return head + '<p class="tn-fnote">' + esc(T(`
- **Màn** · Căn: {name}  
  `pages-settings.js:567 · n head + '<p class="v3-spost-pv__src">' + esc(T(`
- **Màn** · Bài đăng hiện gì  
  `pages-settings.js:569 · App.route('/settings/post', T(`
- **Màn** · Bài đăng hiện gì  
  `pages-settings.js:570 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Chưa lưu: bấm Lưu cài đặt để áp dụng cho bài đăng mới.  
  `pages-settings.js:588 · say(d ? T(`
- **Màn** · Không tải được bài xem thử  
  `pages-settings.js:593 · nerHTML = state === 'session' ? U3.failure(r, T(`
- **Màn** · Chưa tải được bài xem thử  
  `pages-settings.js:603 ·  'string' && d.error_vi.trim() ? d.error_vi : T(`
- **Màn** · cài đặt bài đăng  
  `pages-settings.js:612 · }, { what: T(`
- **Màn** · Không tải được cài đặt bài đăng  
  `pages-settings.js:613 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Gói Premium mới tắt được  
  `pages-settings.js:617 · ebar-locked]')) { PF.haptic.error(); UI.toast(T(`
- **Màn** · Chưa có thay đổi  
  `pages-settings.js:641 · if (!Object.keys(patch).length) { UI.toast(T(`
- **Màn** · Chưa có thay đổi để lưu.  
  `pages-settings.js:641 · ength) { UI.toast(T('Chưa có thay đổi')); say(T(`
- **Màn** · Đã lưu ✓ lúc {time}. Bài đăng mới sẽ dùng cài đặt này.  
  `pages-settings.js:653 · say(T(`
- **Màn** · Đã lưu cài đặt bài đăng ✓  
  `pages-settings.js:654 · UI.toast(T(`
- **Màn** · Đang lưu…  
  `pages-settings.js:664 · return { main: { text: saving ? T(`
- **Màn** · Lưu cài đặt  
  `pages-settings.js:664 · urn { main: { text: saving ? T('Đang lưu…') : T(`
- **Màn** · Bỏ những thay đổi chưa lưu?  
  `pages-settings.js:671 · PF.confirm(T(`
- **Màn** · Không đặt (hỏi từng căn)  
  `pages-settings.js:682 · var DEF_NONE = T(`
- **Màn** · Chọn xong bấm Lưu mặc định. Em tự điền các mục này khi tin thiếu và ghi «(mặc định)» trên thẻ; chữ trong bài luôn được ưu tiên.  
  `pages-settings.js:683 · var DEF_IDLE = T(`
- **Màn** · Cọc {n} tháng  
  `pages-settings.js:687 ·  = /^Cọc (\d+) tháng$/.exec(t); if (m) return T(`
- **Màn** · Thuê tối thiểu {n} tháng  
  `pages-settings.js:688 · ối thiểu (\d+) tháng$/.exec(t); if (m) return T(`
- **Màn** · Mặc định khi đăng căn  
  `pages-settings.js:703 · App.route('/settings/defaults', T(`
- **Màn** · Mặc định khi đăng căn  
  `pages-settings.js:704 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Chưa lưu: bấm Lưu mặc định để áp dụng cho căn mới.  
  `pages-settings.js:722 · say(d ? T(`
- **Màn** · mặc định khi đăng căn  
  `pages-settings.js:729 · }, { what: T(`
- **Màn** · Không tải được mặc định  
  `pages-settings.js:730 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại. Mặc định đã lưu chưa mất.  
  `pages-settings.js:730 · n U3.failure(e, T('Không tải được mặc định'), T(`
- **Màn** · Chưa có thay đổi  
  `pages-settings.js:746 · if (!todo.length) { UI.toast(T(`
- **Màn** · Chưa có thay đổi để lưu.  
  `pages-settings.js:746 · ength) { UI.toast(T('Chưa có thay đổi')); say(T(`
- **Màn** · Đã lưu ✓. Căn mới sẽ tự điền theo mặc định.  
  `pages-settings.js:752 · say(T(`
- **Màn** · Đã lưu mặc định ✓  
  `pages-settings.js:752 ·  tự điền theo mặc định.'), 'is-ok'); UI.toast(T(`
- **Màn** · Đang lưu…  
  `pages-settings.js:767 · return { main: { text: saving ? T(`
- **Màn** · Lưu mặc định  
  `pages-settings.js:767 · urn { main: { text: saving ? T('Đang lưu…') : T(`
- **Màn** · Bỏ những thay đổi chưa lưu?  
  `pages-settings.js:774 · PF.confirm(T(`
- **Màn** · Khi có khách của môi giới khác khớp căn của __ADDRESS__  
  `pages-settings.js:783 · notify_match: ['users',`
- **Màn** · Nhắc lại khi khách đặt lịch qua trang giới thiệu căn mà __ADDRESS__ chưa phản hồi  
  `pages-settings.js:784 · notify_booking: ['calendar',`
- **Màn** · Nhắc lịch xem nhà sắp tới  
  `pages-settings.js:785 · notify_viewing: ['clock',`
- **Màn** · Nhắc khách và tin cũ cần xử lý  
  `pages-settings.js:786 · notify_followup: ['bell',`
- **Màn** · Khi một tin sắp bị trừ điểm vì quá cũ  
  `pages-settings.js:787 · notify_quality: ['alert',`
- **Màn** · Nhắc khi sắp hết lượt thử liên môi giới, và khi gói Premium hết hạn  
  `pages-settings.js:788 · notify_trial: ['tag',`
- **Màn** · Bản tin tóm tắt sáng, trưa và tối  
  `pages-settings.js:789 · notify_digest: ['doc',`
- **Màn** · Tính năng mới của TrueNest  
  `pages-settings.js:790 · notify_news: ['bolt',`
- **Màn** · Nhắc việc nên thử ngày 1, 3, 7 khi đang dùng thử  
  `pages-settings.js:792 · notify_pilot: ['clipboard',`
- **Màn** · Việc cần làm  
  `pages-settings.js:794 · var NOTIFY_GROUPS = [[T(`
- **Màn** · Khác  
  `pages-settings.js:794 · ing', 'notify_viewing', 'notify_followup']], [T(`
- **Màn** · Tắt  
  `pages-settings.js:801 · var QUIET_MODES = [['off', T(`
- **Màn** · Tuỳ chọn  
  `pages-settings.js:801 · ('Tắt')], ['night', '23:00-6:00'], ['custom', T(`
- **Màn** · Giờ yên lặng  
  `pages-settings.js:804 · card v3-quiet-card"><b class="v3-sub">' + esc(T(`
- **Màn** · Giờ yên lặng  
  `pages-settings.js:804 · -quiet" role="radiogroup" aria-label="' + esc(T(`
- **Màn** · Từ  
  `pages-settings.js:806 · m' ? '<div class="v3-quiet__t"><label>' + esc(T(`
- **Màn** · Đến  
  `pages-settings.js:807 · '<label>' + esc(T(`
- **Màn** · Tính theo giờ Việt Nam.  
  `pages-settings.js:808 · '<p class="tn-fnote">' + esc(T(`
- **Màn** · Khác  
  `pages-settings.js:820 · if (rest.length) h += UI.sec(T(`
- **Màn** · Thông báo gửi qua tin nhắn của bot trong Telegram.  
  `pages-settings.js:821 · ass="tn-fnote" data-msg role="status">' + esc(T(`
- **Màn** · Thông báo  
  `pages-settings.js:823 · App.route('/profile/notifications', T(`
- **Màn** · Thông báo  
  `pages-settings.js:824 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · cài đặt thông báo  
  `pages-settings.js:827 · what: T(`
- **Màn** · Không tải được cài đặt thông báo  
  `pages-settings.js:828 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Chưa có cài đặt thông báo  
  `pages-settings.js:829 · empty: UI.emptyState('alert', T(`
- **Màn** · Máy chủ chưa trả về loại thông báo nào.  
  `pages-settings.js:829 · tate('alert', T('Chưa có cài đặt thông báo'), T(`
- **Màn** · Thông báo gửi qua tin nhắn của bot trong Telegram.  
  `pages-settings.js:832 · var NORMAL = T(`
- **Màn** · Đã sao chép liên kết mời.  
  `pages-settings.js:880 · ok) { if (ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Không sao chép được, anh/chị chép tay giúp em nhé.  
  `pages-settings.js:880 · mời.')); } else { PF.haptic.error(); UI.toast(T(`
- **Màn** · đến {date}  
  `pages-settings.js:885 · .tier !== 'free' && p.tier_expires_at ? ' ' + T(`
- **Màn** · Môi giới  
  `pages-settings.js:886 · = '<div class="v3-id">' + UI.avatar(p.name || T(`
- **Màn** · Môi giới  
  `pages-settings.js:886 · v3-id__t"><h1 class="v3-h1">' + esc(p.name || T(`
- **Màn** · Gói  
  `pages-settings.js:887 · '<span class="v3-bd">' + esc(T(`
- **Màn** · Chưa có số điện thoại  
  `pages-settings.js:887 · span><div class="v3-mono">' + esc((p.phone || T(`
- **Màn** · Căn đang đăng  
  `pages-settings.js:889 · .tile({ icon: 'building', acc: 'blue', label: T(`
- **Màn** · trên {n} căn  
  `pages-settings.js:889 · đăng'), value: num(s.active_listings), hint: TN(`
- **Màn** · Căn đã thuê  
  `pages-settings.js:890 · U3.tile({ icon: 'check', acc: 'green', label: T(`
- **Màn** · đã chốt  
  `pages-settings.js:890 ·  thuê'), value: num(s.rented_listings), hint: T(`
- **Màn** · Điểm uy tín  
  `pages-settings.js:891 · h += UI.sec(T(`
- **Màn** · Điểm uy tín chưa có  
  `pages-settings.js:892 · e, centerLabel: '/100', aria: score == null ? T(`
- **Màn** · Điểm uy tín {n} trên 100  
  `pages-settings.js:892 · a: score == null ? T('Điểm uy tín chưa có') : T(`
- **Màn** · Tin đầy đủ (60%)  
  `pages-settings.js:893 · '<div class="v3-bars">' + bar(T(`
- **Màn** · Độ mới của tin (40%)  
  `pages-settings.js:893 · s == null ? null : num(p.completeness)) + bar(T(`
- **Màn** · Trừ {n} điểm do báo sai trạng thái  
  `pages-settings.js:894 · _reports) > 0 ? '<div class="tn-hint">' + esc(T(`
- **Màn** · Mời bạn bè dùng TrueNest  
  `pages-settings.js:899 ·  36, 20) + '<div class="tn-ref__t"><b>' + esc(T(`
- **Màn** · Đã mời {a} · đủ điều kiện {b}/{c}  
  `pages-settings.js:899 · eNest')) + '</b><span class="tn-hint">' + esc(T(`
- **Màn** · Tiến độ giới thiệu  
  `pages-settings.js:900 · UI.meter(need ? ok / need * 100 : 0, T(`
- **Màn** · Sao chép liên kết mời  
  `pages-settings.js:901 · py="' + esc(r.link) + '">' + I.link(16) + esc(T(`
- **Màn** · Credit quảng cáo: {n}  
  `pages-settings.js:907 · var row = { icon: 'circleDollar', label: T(`
- **Màn** · Quảng cáo căn  
  `pages-settings.js:909 · return UI.sec(T(`
- **Màn** · Hồ sơ  
  `pages-settings.js:911 · App.route('/profile', T(`
- **Màn** · Hồ sơ  
  `pages-settings.js:912 · "tn-page v3-page"><h1 class="sr-only">' + esc(T(`
- **Màn** · Giới thiệu bạn bè  
  `pages-settings.js:912 · v data-b="me"></div><div data-zref>' + UI.sec(T(`
- **Màn** · Tài khoản  
  `pages-settings.js:912 · ) + '<div data-b="ref"></div></div>' + UI.sec(T(`
- **Màn** · hồ sơ  
  `pages-settings.js:923 · what: T(`
- **Màn** · thông tin giới thiệu  
  `pages-settings.js:926 · link.b({ what: T(`
- **Màn** · Dùng thử  
  `pages-settings.js:931 · (U3.row({ to: '/trial', icon: 'check', label: T(`
- **Màn** · Sửa hồ sơ  
  `pages-settings.js:932 · { to: '/profile/edit', icon: 'pencil', label: T(`
- **Màn** · Tên, số điện thoại, Zalo, Facebook, cách xưng hô  
  `pages-settings.js:932 · , icon: 'pencil', label: T('Sửa hồ sơ'), sub: T(`
- **Màn** · Nâng cấp gói  
  `pages-settings.js:933 · to: '/profile/upgrade', icon: 'crown', label: T(`
- **Màn** · Thêm quyền lợi cho tài khoản  
  `pages-settings.js:933 · icon: 'crown', label: T('Nâng cấp gói'), sub: T(`
- **Màn** · Liên môi giới: trả lời yêu cầu không giới hạn  
  `pages-settings.js:949 · var FEATURE = { xbroker_match:`
- **Màn** · Chưa cài thông tin chuyển khoản  
  `pages-settings.js:951 · var NO_TRANSFER =`
- **Màn** · Gói của tôi  
  `pages-settings.js:953 · var SAFE_TITLE = T(`
- **Màn** · Mã tài khoản:  
  `pages-settings.js:953 · ar SAFE_TITLE = T('Gói của tôi'), SAFE_CODE = T(`
- **Màn** · Gói hiện tại  
  `pages-settings.js:957 · l.tier === cur ? '<span class="v3-bd">' + esc(T(`
- **Màn** · Đang chờ duyệt  
  `pages-settings.js:957 · nd ? '<span class="v3-bd v3-bd--soft">' + esc(T(`
- **Màn** · mỗi tháng  
  `pages-settings.js:958 · .price_vnd ? '<div class="v3-plan__u">' + esc(T(`
- **Màn** · Chuyển khoản  
  `pages-settings.js:962 · "tn-plan__bank"><span class="tn-hint">' + esc(T(`
- **Màn** · Nâng cấp gói  
  `pages-settings.js:965 · le/upgrade', function (data) { return data || T(`
- **Màn** · Nâng cấp gói  
  `pages-settings.js:966 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Đã bắt đầu 14 ngày dùng thử Premium.  
  `pages-settings.js:973 · asking = false; PF.haptic.success(); UI.toast(T(`
- **Màn** · Đã gửi yêu cầu nâng cấp {plan}  
  `pages-settings.js:981 · asking = false; PF.haptic.success(); UI.toast(T(`
- **Màn** · Gói đang dùng: {plan}  
  `pages-settings.js:998 · var planLine = !(exp && cur !== 'free') ? T(`
- **Màn** · Gói đang dùng: {plan} · đến {date} (còn {n} ngày)  
  `pages-settings.js:998 · lan}', { plan: tierName(cur) }) : days > 0 ? TN(`
- **Màn** · Gói đang dùng: {plan} · đến {date}  
  `pages-settings.js:998 · n: tierName(cur), date: UI.dayShort(exp) }) : T(`
- **Màn** · Yêu cầu nâng cấp {plan} đang chờ duyệt (gửi {date}).  
  `pages-settings.js:1000 · >' + UI.note('clock', st.pending.created_at ? T(`
- **Màn** · Yêu cầu nâng cấp {plan} đang chờ duyệt.  
  `pages-settings.js:1000 · date: UI.dayShort(st.pending.created_at) }) : T(`
- **Màn** · Thanh toán trước theo chu kỳ 30 ngày, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán.  
  `pages-settings.js:1005 · if (!safe) h += '<p class="tn-fnote">' + esc(T(`
- **Màn** · Lượt thử của __ADDRESS__  
  `pages-settings.js:1008 · h += UI.sec(UI.addressText(`
- **Màn** · Không giới hạn  
  `pages-settings.js:1011 · pill: UI.pill(unl ? T(`
- **Màn** · còn {r}/{l} lượt  
  `pages-settings.js:1011 · pill: UI.pill(unl ? T('Không giới hạn') : T(`
- **Màn** · Yêu cầu nâng cấp được admin duyệt thủ công sau khi nhận chuyển khoản.  
  `pages-settings.js:1014 · ass="v3-note">' + I.lock(16) + '<span>' + esc(T(`
- **Màn** · Nâng cấp {plan}  
  `pages-settings.js:1018 · main" data-ask="' + esc(up.tier) + '">' + esc(T(`
- **Màn** · Thử 14 ngày  
  `pages-settings.js:1019 · ss="v3-bbtn v3-bbtn--soft" data-trial>' + esc(T(`
- **Màn** · Dùng thử Premium 14 ngày  
  `pages-settings.js:1021 · ss="v3-bbtn v3-bbtn--main" data-trial>' + esc(T(`
- **Màn** · thông tin gói  
  `pages-settings.js:1024 · }, { what: T(`
- **Màn** · Chép {cmd}  
  `pages-settings.js:1042 · opy="' + esc(c.copy) + '" aria-label="' + esc(T(`
- **Màn** · Chạm một lệnh để chép, rồi dán vào khung chat. Cột phải ghi nơi gõ lệnh.  
  `pages-settings.js:1048 · v3-note">' + I.clipboard(16) + '<span>' + esc(T(`
- **Màn** · Sắp có  
  `pages-settings.js:1060 · ({ label: ht(m.title), pill: m.soon ? UI.pill(T(`
- **Màn** · Chép {cmd}  
  `pages-settings.js:1066 · opy="' + esc(c.copy) + '" aria-label="' + esc(T(`
- **Màn** · Hỗ trợ  
  `pages-settings.js:1070 · 3.row({ to: '/support', icon: 'alert', label: T(`
- **Màn** · Gõ /hotro trong chat bot, hoặc gửi ở đây  
  `pages-settings.js:1070 · ort', icon: 'alert', label: T('Hỗ trợ'), sub: T(`
- **Màn** · Chưa có hướng dẫn  
  `pages-settings.js:1072 · urn UI.rows([report]) + UI.emptyState('help', T(`
- **Màn** · Máy chủ chưa trả về nội dung hướng dẫn.  
  `pages-settings.js:1072 · UI.emptyState('help', T('Chưa có hướng dẫn'), T(`
- **Màn** · Tất cả lệnh  
  `pages-settings.js:1083 · ({ to: '/help/all', icon: 'clipboard', label: T(`
- **Màn** · Đã chép {cmd}  
  `pages-settings.js:1099 · if (ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Không chép được, hãy gõ tay lệnh này.  
  `pages-settings.js:1099 · ext })); } else { PF.haptic.error(); UI.toast(T(`
- **Màn** · danh sách lệnh  
  `pages-settings.js:1107 · what: T(`
- **Màn** · Không tải được danh sách lệnh  
  `pages-settings.js:1108 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại.  
  `pages-settings.js:1108 · ailure(e, T('Không tải được danh sách lệnh'), T(`
- **Màn** · Hướng dẫn  
  `pages-settings.js:1114 · App.route('/help', T(`
- **Màn** · Hướng dẫn  
  `pages-settings.js:1115 · return helpLoad(ctx, T(`
- **Màn** · Chưa có hướng dẫn  
  `pages-settings.js:1116 · UI.emptyState('help', T(`
- **Màn** · Máy chủ chưa trả về nội dung hướng dẫn.  
  `pages-settings.js:1116 · UI.emptyState('help', T('Chưa có hướng dẫn'), T(`
- **Màn** · Tất cả lệnh  
  `pages-settings.js:1119 · App.route('/help/all', T(`
- **Màn** · Tất cả lệnh  
  `pages-settings.js:1120 · return helpLoad(ctx, T(`
- **Màn** · Chưa có lệnh nào  
  `pages-settings.js:1121 · UI.emptyState('help', T(`
- **Màn** · Máy chủ chưa trả về lệnh của bot.  
  `pages-settings.js:1121 · UI.emptyState('help', T('Chưa có lệnh nào'), T(`

### `webapp/static/v3/pages-shares.js` (64)

- **Màn** · Đã sao chép liên kết  
  `pages-shares.js:15 · n(function () { PF.haptic.success(); UI.toast(T(`
- **Màn** · Đã hủy  
  `pages-shares.js:18 · ion shareStateLabel(s) { return s.cancelled ? T(`
- **Màn** · Hết hạn  
  `pages-shares.js:18 · eturn s.cancelled ? T('Đã hủy') : s.expired ? T(`
- **Màn** · Khách  
  `pages-shares.js:23 · s="v3-vw__top">' + UI.avatar(s.client_name || T(`
- **Màn** · Trang giới thiệu căn  
  `pages-shares.js:24 · -vw__who">' + esc(s.client_name || s.title || T(`
- **Màn** · {n} căn  
  `pages-shares.js:24 · n')) + '</b><span class="v3-vw__sub">' + esc(TN(`
- **Màn** · {n} lượt xem  
  `pages-shares.js:26 · (off ? UI.pill(label, 'rented') : UI.pill(TN(`
- **Màn** · Căn đã gửi  
  `pages-shares.js:36 · App.route('/shares', T(`
- **Màn** · Căn đã gửi  
  `pages-shares.js:37 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Khách đặt xem qua trang giới thiệu căn  
  `pages-shares.js:37 · v data-list></div><div data-bkzone>' + UI.sec(T(`
- **Màn** · khách đặt xem  
  `pages-shares.js:42 · what: T(`
- **Màn** · Chưa có khách đặt xem. Khi khách đặt lịch từ trang giới thiệu căn, họ hiện ở đây.  
  `pages-shares.js:43 · '<div class="tn-card">' + UI.note('calendar', T(`
- **Màn** · đang mở · {n} đã hủy hoặc hết hạn  
  `pages-shares.js:59 · , label: T('Trang'), value: live, hint: off ? T(`
- **Màn** · đang mở  
  `pages-shares.js:59 ·  mở · {n} đã hủy hoặc hết hạn', { n: off }) : T(`
- **Màn** · Lượt xem  
  `pages-shares.js:60 · U3.tile({ icon: 'eye', acc: 'blue', label: T(`
- **Màn** · {n} đặt lịch từ khách  
  `pages-shares.js:60 · ', label: T('Lượt xem'), value: views, hint: TN(`
- **Màn** · Tất cả  
  `pages-shares.js:61 · var tabs = [['all', T(`
- **Màn** · Đang mở  
  `pages-shares.js:61 ·  = [['all', T('Tất cả'), ss.length], ['open', T(`
- **Màn** · Hết hạn  
  `pages-shares.js:61 · ength], ['open', T('Đang mở'), live], ['off', T(`
- **Màn** · Lọc trang giới thiệu căn  
  `pages-shares.js:62 · s="v3-seg" role="tablist" aria-label="' + esc(T(`
- **Màn** · Không có trang nào ở mục này.  
  `pages-shares.js:68 · : '<div class="tn-card">' + UI.note('nodes', T(`
- **Màn** · các trang đã chia sẻ  
  `pages-shares.js:75 · what: T(`
- **Màn** · các trang đã chia sẻ  
  `pages-shares.js:75 · s:20px') + '</div>'), errorHtml: U3.loadError(T(`
- **Màn** · Chưa chia sẻ trang nào  
  `pages-shares.js:76 · empty: UI.emptyState('share', T(`
- **Màn** · Bấm Chia sẻ trên thẻ căn để tạo trang gửi cho khách.  
  `pages-shares.js:76 · tyState('share', T('Chưa chia sẻ trang nào'), T(`
- **Màn** · Mở danh sách căn  
  `pages-shares.js:77 · '/listings') + '" data-go="/listings">' + esc(T(`
- **Màn** · Trang giới thiệu căn  
  `pages-shares.js:84 · App.route('/shares/:token', T(`
- **Màn** · Trang giới thiệu căn  
  `pages-shares.js:86 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Hủy trang giới thiệu căn này? Khách mở liên kết sẽ không xem được nữa.  
  `pages-shares.js:90 · PF.confirm(T(`
- **Màn** · Đã hủy trang giới thiệu căn  
  `pages-shares.js:95 · se; key = null; PF.haptic.success(); UI.toast(T(`
- **Màn** · Căn #{id}  
  `pages-shares.js:118 · urn U3.listingHead(l) || cleanTxt(l.title) || T(`
- **Màn** · Đặt xem  
  `pages-shares.js:127 · var st = booked ? UI.pill(T(`
- **Màn** · Chưa mở  
  `pages-shares.js:127 ·  xem'), 'open') : !n0(s.view_count) ? UI.pill(T(`
- **Màn** · chưa đặt  
  `pages-shares.js:127 · , 'soon') : '<span class="v3-shl__no">' + esc(T(`
- **Màn** · Chưa có giá  
  `pages-shares.js:133 · rice ? '' : ' is-none') + '">' + esc(price || T(`
- **Màn** · muốn xem {date}  
  `pages-shares.js:136 · ext(b.listing_title) : '', b.preferred_date ? T(`
- **Màn** · đặt {date}  
  `pages-shares.js:136 · ate: b.preferred_date }) : '', b.created_at ? T(`
- **Màn** · Gửi {when}  
  `pages-shares.js:142 · var when = [s.created_at ? T(`
- **Màn** · hết hạn {date}  
  `pages-shares.js:142 · reated_at) }) : '', s.expires_at ? T(s.expired ?`
- **Màn** · hạn {date}  
  `pages-shares.js:142 ·  s.expires_at ? T(s.expired ? 'hết hạn {date}' :`
- **Màn** · lần mở trang  
  `pages-shares.js:144 · "v3-num">' + n0(s.view_count) + '</b>' + esc(TN(`
- **Màn** · đặt xem  
  `pages-shares.js:145 · -num">' + n0(s.booking_count) + '</b>' + esc(TN(`
- **Màn** · căn  
  `pages-shares.js:146 · -num">' + n0(s.listing_count) + '</b>' + esc(TN(`
- **Màn** · Mở trang  
  `pages-shares.js:147 · ata-token="' + tok + '">' + I.share(16) + esc(T(`
- **Màn** · Sao chép  
  `pages-shares.js:148 · data-token="' + tok + '">' + I.link(16) + esc(T(`
- **Màn** · Hủy trang  
  `pages-shares.js:149 · ata-token="' + tok + '">' + I.close(16) + esc(T(`
- **Màn** · Khách  
  `pages-shares.js:150 · ="v3-vwd__top">' + UI.avatar(s.client_name || T(`
- **Màn** · Khách  
  `pages-shares.js:151 ·  class="v3-vwd__who">' + esc(s.client_name || T(`
- **Màn** · Trang giới thiệu căn  
  `pages-shares.js:151 · v3-vw__sub v3-num">' + esc(when || s.title || T(`
- **Màn** · Đang mở  
  `pages-shares.js:152 · (off ? UI.pill(label, 'rented') : UI.pill(T(`
- **Màn** · Căn đã gửi · {n}  
  `pages-shares.js:154 · h += UI.sec(T(`
- **Màn** · Các căn trong trang này đã bị xóa khỏi danh mục.  
  `pages-shares.js:156 · : '<div class="tn-card">' + UI.note('home', T(`
- **Màn** · Căn đã gửi · {n}  
  `pages-shares.js:158 · h += UI.sec(T(`
- **Màn** · Trang gửi {n} căn.  
  `pages-shares.js:158 · + '<div class="tn-card">' + UI.note('share', TN(`
- **Màn** · Trang đã đóng nên khách không mở được nữa.  
  `pages-shares.js:159 · (off ? T(`
- **Màn** · Bấm Mở trang để xem đúng những căn khách thấy.  
  `pages-shares.js:159 · rang đã đóng nên khách không mở được nữa.') : T(`
- **Màn** · Khách đặt xem  
  `pages-shares.js:162 · h += UI.sec(T(`
- **Màn** · Khách  
  `pages-shares.js:163 · return UI.row({ avatar: b.name || T(`
- **Màn** · Khách  
  `pages-shares.js:163 · vatar: b.name || T('Khách'), label: b.name || T(`
- **Màn** · trang giới thiệu căn  
  `pages-shares.js:182 · what: T(`
- **Màn** · trang chia sẻ  
  `pages-shares.js:182 · s:20px') + '</div>'), errorHtml: U3.loadError(T(`
- **Màn** · Không tìm thấy trang giới thiệu căn  
  `pages-shares.js:183 · empty: UI.msg('search', T(`
- **Màn** · Trang này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập.  
  `pages-shares.js:183 · T('Không tìm thấy trang giới thiệu căn'), esc(T(`
- **Màn** · Về Căn đã gửi  
  `pages-shares.js:184 · ref('/shares') + '" data-go="/shares">' + esc(T(`

### `webapp/static/v3/pages-sponsor.js` (31)

- **Màn** · Số dư khả dụng  
  `pages-sponsor.js:13 · balance:`
- **Màn** · Quảng cáo căn này  
  `pages-sponsor.js:14 · send:`
- **Màn** · Nạp credit  
  `pages-sponsor.js:15 · topup:`
- **Màn** · Sửa căn  
  `pages-sponsor.js:16 · edit:`
- **Màn** · Các căn còn thiếu thông tin. Bổ sung là quảng cáo được.  
  `pages-sponsor.js:17 · empty:`
- **Màn** · Chưa mở nạp credit  
  `pages-sponsor.js:18 · closedTitle:`
- **Màn** · Hiện TrueNest chưa mở quảng cáo căn ạ.  
  `pages-sponsor.js:19 · closedBody:`
- **Màn** · Khách này không nhận căn quảng cáo.  
  `pages-sponsor.js:23 · renter_off:`
- **Màn** · Yêu cầu này còn chỗ cho các căn thường, nên chưa quảng cáo được.  
  `pages-sponsor.js:24 · natural_open:`
- **Màn** · __ADDRESS__ đã quảng cáo một căn cho khách này rồi.  
  `pages-sponsor.js:25 · already_sent:`
- **Màn** · Khách này đã đủ 3 căn quảng cáo.  
  `pages-sponsor.js:26 · cap_full:`
- **Màn** · Yêu cầu này không còn nữa.  
  `pages-sponsor.js:27 · not_found:`
- **Màn** · Đang tải  
  `pages-sponsor.js:43 · "v3-sp__sk" role="status" aria-label="' + esc(T(`
- **Màn** · Phiên đã hết hạn  
  `pages-sponsor.js:50 · e && e.status === 401) return center(IC.lock, T(`
- **Màn** · Đóng app rồi mở lại từ Telegram để tiếp tục.  
  `pages-sponsor.js:50 · return center(IC.lock, T('Phiên đã hết hạn'), T(`
- **Màn** · Về trang chính  
  `pages-sponsor.js:51 · class="tn-btn tn-btn--soft" data-home>' + esc(T(`
- **Màn** · căn quảng cáo  
  `pages-sponsor.js:52 · e.status !== 408) return U3.fix(UI.errorState(e,`
- **Màn** · Không tải được  
  `pages-sponsor.js:53 · return center(IC.wifi, T(`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại.  
  `pages-sponsor.js:53 · return center(IC.wifi, T('Không tải được'), T(`
- **Màn** · Thử lại  
  `pages-sponsor.js:53 · ass="tn-btn v3-pay__retry" data-retry>' + esc(T(`
- **Màn** · Vào ở từ {date}  
  `pages-sponsor.js:65 · if (m) return T(`
- **Màn** · thuê {n} tháng  
  `pages-sponsor.js:67 · return m ? T(`
- **Màn** · Quảng cáo căn cho khách  
  `pages-sponsor.js:71 · App.route('/sponsor/:mr', T(`
- **Màn** · Chưa quảng cáo được  
  `pages-sponsor.js:88 · state !== 'no_credit') return center(IC.info, T(`
- **Màn** · Khách cần {summary}  
  `pages-sponsor.js:89 ·  '</span><span class="v3-sp__reqt"><b>' + esc(T(`
- **Màn** · anh/chị  
  `pages-sponsor.js:91 · ">' + IC.info + '<span>' + esc(SV(cap(data.pn ||`
- **Màn** · đã hết credit quảng cáo. Nạp thêm để quảng cáo căn này.  
  `pages-sponsor.js:91 ·  + '<span>' + esc(SV(cap(data.pn || 'anh/chị') +`
- **Màn** · Quảng cáo căn này cho khách? Em giữ 1 credit; chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}.  
  `pages-sponsor.js:99 · PF.confirm(T(`
- **Màn** · Em đã gửi căn quảng cáo cho khách. Em đang giữ 1 credit, chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}.  
  `pages-sponsor.js:104 · UI.toast(T(`
- **Màn** · Chưa gửi được, thử lại giúp em.  
  `pages-sponsor.js:108 · UI.toast(SV((e && e.message) || '') || T(`
- **Màn** · căn quảng cáo  
  `pages-sponsor.js:126 · }, { what:`

### `webapp/static/v3/pages-support.js` (82)

- **Màn** · Không tải được yêu cầu hỗ trợ  
  `pages-support.js:27 · function failure(e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại.  
  `pages-support.js:27 · ailure(e, T('Không tải được yêu cầu hỗ trợ'), T(`
- **Màn** · từ chat bot  
  `pages-support.js:37 · nction source(t) { return T(t.source === 'bot' ?`
- **Màn** · từ app  
  `pages-support.js:37 ·  { return T(t.source === 'bot' ? 'từ chat bot' :`
- **Màn** · Tạo yêu cầu mới  
  `pages-support.js:38 · ort/new') + '" data-go="/support/new">' + esc(T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:45 · App.route('/support', T(`
- **Màn** · Yêu cầu hỗ trợ của tôi  
  `pages-support.js:46 · .innerHTML = shell('<h1 class="v3-h1">' + esc(T(`
- **Màn** · __ADDRESS__ chưa gửi yêu cầu nào  
  `pages-support.js:52 · h) return UI.emptyState('check', UI.addressText(`
- **Màn** · Cần hỏi hay gặp lỗi thì bấm Tạo yêu cầu mới, hoặc gõ /hotro trong chat bot.  
  `pages-support.js:52 · ressText('__ADDRESS__ chưa gửi yêu cầu nào'), T(`
- **Màn** · yêu cầu hỗ trợ  
  `pages-support.js:54 · }, { what: T(`
- **Màn** · Tạo yêu cầu hỗ trợ  
  `pages-support.js:59 · App.route('/support/new', T(`
- **Màn** · Tạo yêu cầu hỗ trợ  
  `pages-support.js:61 · .innerHTML = shell('<h1 class="v3-h1">' + esc(T(`
- **Màn** · Hôm nay __ADDRESS__ đã gửi đủ {n} yêu cầu. Mai __ADDRESS__ gửi thêm được.  
  `pages-support.js:63 · function limitText(n) { return UI.addressText(`
- **Màn** · Chưa gửi được yêu cầu vì mất kết nối. Nội dung vẫn giữ nguyên, __ADDRESS__ bấm Gửi lại.  
  `pages-support.js:64 · function lostText() { return UI.addressText(`
- **Màn** · Xóa ảnh  
  `pages-support.js:70 · data-rm-photo="' + i + '" aria-label="' + esc(T(`
- **Màn** · Thêm ảnh  
  `pages-support.js:71 · a-add-photo>' + I.camera(22) + '<span>' + esc(T(`
- **Màn** · __ADDRESS__ cần hỗ trợ về việc gì?  
  `pages-support.js:78 · ML = '<p class="pb-lead">' + esc(UI.addressText(`
- **Màn** · Nội dung  
  `pages-support.js:85 · class="tn-fr__lb" for="hs-text"><span>' + esc(T(`
- **Màn** · Ví dụ: gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu  
  `pages-support.js:85 · ows="4" maxlength="2000" placeholder="' + esc(T(`
- **Màn** · Ghi __ADDRESS__ đang làm gì và cần TrueNest giúp gì.  
  `pages-support.js:86 · '<p class="tn-fr__hint">' + esc(UI.addressText(`
- **Màn** · Ảnh chụp màn hình (tối đa 3)  
  `pages-support.js:87 · ="tn-fr"><div class="tn-fr__lb"><span>' + esc(T(`
- **Màn** · Gửi kèm tự động  
  `pages-support.js:88 · '<div class="pb-auto"><h3>' + esc(T(`
- **Màn** · Mã môi giới  
  `pages-support.js:88 · Gửi kèm tự động')) + '</h3><ul><li><b>' + esc(T(`
- **Màn** · Màn đang mở  
  `pages-support.js:89 · '<li><b>' + esc(T(`
- **Màn** · Tin bot gần nhất  
  `pages-support.js:89 ·  esc(PF.path()) + '</span></li><li><b>' + esc(T(`
- **Màn** · Phiên bản  
  `pages-support.js:90 · '<li><b>' + esc(T(`
- **Màn** · yêu cầu hỗ trợ  
  `pages-support.js:135 · }, { what: T(`
- **Màn** · Gửi lại  
  `pages-support.js:139 · return { main: { text: retry ? T(`
- **Màn** · Gửi yêu cầu  
  `pages-support.js:139 · return { main: { text: retry ? T('Gửi lại') : T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:144 · App.route('/support/sent', T(`
- **Màn** · Đã gửi yêu cầu #{n}  
  `pages-support.js:146 · ctx.el.innerHTML = shell(UI.msg('check', T(`
- **Màn** · TrueNest sẽ trả lời qua bot và tại đây.  
  `pages-support.js:146 · 'check', T('Đã gửi yêu cầu #{n}', { n: id }), T(`
- **Màn** · Xem yêu cầu  
  `pages-support.js:147 · '" data-go="/support/' + esc(id) + '">' + esc(T(`
- **Màn** · TrueNest trả lời  
  `pages-support.js:154 · ly') return '<div class="pb-reply"><b>' + esc(T(`
- **Màn** · Gửi lúc {time}  
  `pages-support.js:160 · '<small style="margin-top:0">' + esc(T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:164 · te('/support/:id', function (x) { return x || T(`
- **Màn** · Yêu cầu #{id}  
  `pages-support.js:170 · if (ctx.setTitle) ctx.setTitle(T(`
- **Màn** · Hỏi thêm  
  `pages-support.js:172 · class="tn-fr__lb" for="hs-more"><span>' + esc(T(`
- **Màn** · Yêu cầu đã đóng.  
  `pages-support.js:174 · : '<p class="pb-foot">' + esc(T(`
- **Màn** · Cần hỏi tiếp thì tạo yêu cầu mới ›  
  `pages-support.js:174 · ort/new') + '" data-go="/support/new">' + esc(T(`
- **Màn** · Chưa gửi được vì mất kết nối. Nội dung vẫn giữ nguyên, __ADDRESS__ bấm Gửi lại.  
  `pages-support.js:185 · tus === 0) || !e || !e.message ? UI.addressText(`
- **Màn** · yêu cầu hỗ trợ  
  `pages-support.js:192 · }, { what:`
- **Màn** · Gửi lại  
  `pages-support.js:195 · return { main: { text: T(error ?`
- **Màn** · Gửi  
  `pages-support.js:195 · return { main: { text: T(error ? 'Gửi lại' :`
- **Màn** · Trang này chỉ dành cho quản trị  
  `pages-support.js:201 · if (e && e.status === 403) return UI.msg('lock',`
- **Màn** · Tài khoản này không có quyền xem màn này.  
  `pages-support.js:201 · I.msg('lock', 'Trang này chỉ dành cho quản trị',`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:209 · App.route('/admin/support',`
- **Màn** · Yêu cầu hỗ trợ môi giới  
  `pages-support.js:211 · ctx.el.innerHTML = shell(`
- **Màn** · Mới  
  `pages-support.js:214 · var names = [['new',`
- **Màn** · Đang xử lý  
  `pages-support.js:214 · var names = [['new', 'Mới'], ['doing',`
- **Màn** · Đã trả lời  
  `pages-support.js:214 · w', 'Mới'], ['doing', 'Đang xử lý'], ['replied',`
- **Màn** · Đã đóng  
  `pages-support.js:214 · g xử lý'], ['replied', 'Đã trả lời'], ['closed',`
- **Màn** · Tất cả  
  `pages-support.js:214 · ', 'Đã trả lời'], ['closed', 'Đã đóng'], ['all',`
- **Màn** · Không có yêu cầu nào ở mục này  
  `pages-support.js:218 · UI.emptyState('check',`
- **Màn** · Môi giới gửi yêu cầu bằng /hotro hoặc từ mini app; bot ops nhắn anh ngay khi có.  
  `pages-support.js:218 · State('check', 'Không có yêu cầu nào ở mục này',`
- **Màn** · yêu cầu hỗ trợ  
  `pages-support.js:220 · eturn API.adminSupport(status); }, view, { what:`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:224 · '/admin/support/:id', function (x) { return x ||`
- **Màn** · Mới  
  `pages-support.js:227 · var STATUS = [['new',`
- **Màn** · Đang xử lý  
  `pages-support.js:227 · var STATUS = [['new', 'Mới'], ['doing',`
- **Màn** · Đã trả lời  
  `pages-support.js:227 · w', 'Mới'], ['doing', 'Đang xử lý'], ['replied',`
- **Màn** · Đã đóng  
  `pages-support.js:227 · g xử lý'], ['replied', 'Đã trả lời'], ['closed',`
- **Màn** · Yêu cầu #  
  `pages-support.js:230 · if (ctx.setTitle) ctx.setTitle(`
- **Màn** · Môi giới  
  `pages-support.js:233 · '<span><b>' + esc(data.broker_name ||`
- **Màn** · Mã  
  `pages-support.js:233 · pan><b>' + esc(data.broker_name || 'Môi giới') +`
- **Màn** · gửi  
  `pages-support.js:233 · giới') + '</b><span>Mã ' + esc(data.broker_id) +`
- **Màn** · màn  
  `pages-support.js:234 · headHtml(data, data.screen ?`
- **Màn** · Môi giới  
  `pages-support.js:234 · en) : '') + threadHtml(data, data.broker_name ||`
- **Màn** · Gửi kèm tự động · Màn đang mở  
  `pages-support.js:235`
- **Màn** · Tin bot gần nhất  
  `pages-support.js:235 · n đang mở</b><span>' + esc(data.screen || '—') +`
- **Màn** · Phiên bản  
  `pages-support.js:235 · ot gần nhất</b><span>' + esc(auto.text || '—') +`
- **Màn** · Trạng thái  
  `pages-support.js:236 · UI.sec(`
- **Màn** · Câu trả lời gửi môi giới  
  `pages-support.js:237 · (closed ? '' :`
- **Màn** · yêu cầu hỗ trợ  
  `pages-support.js:248 · { what:`
- **Màn** · Đóng yêu cầu #  
  `pages-support.js:254 · PF.confirm(`
- **Màn** · Gửi trả lời  
  `pages-support.js:261 · return { main: { text:`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:267 · App.route('/report', T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:268 · App.route('/report/new', T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:269 · App.route('/report/sent', T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:270 · App.route('/report/mine', T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:271 · App.route('/report/mine/:id', T(`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:272 · App.route('/admin/bugs',`
- **Màn** · Yêu cầu hỗ trợ  
  `pages-support.js:273 · App.route('/admin/bugs/:id',`

### `webapp/static/v3/pages-terms.js` (31)

- **Màn** · Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại, tin và ảnh anh/chị gửi, và dùng AI Claude (Anthropic, Hoa Kỳ) để đọc tin. Số điện thoại và địa chỉ chi tiết không hiện trên danh mục cho thuê của hệ thống TrueNest. Anh/chị xem, sửa, xóa hoặc rút đồng ý được bất cứ lúc nào qua hotro@truenest.vn.  
  `pages-terms.js:9 · sum:`
- **Màn** · Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} hoa hồng, chỉ áp dụng cho khách giao dịch với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi được quản lý thông qua hệ thống TrueNest.  
  `pages-terms.js:10 · tos:`
- **Màn** · Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} một tháng tiền nhà cho mỗi 12 tháng thuê, chỉ áp dụng cho khách giao dịch với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi được quản lý thông qua hệ thống TrueNest.  
  `pages-terms.js:11 · tosRent:`
- **Màn** · Tôi đồng ý TrueNest xử lý dữ liệu cá nhân của tôi theo Chính sách quyền riêng tư.  
  `pages-terms.js:12 · privacy:`
- **Màn** · Anh/chị đồng ý trước ngày {date} để tiếp tục dùng Daisy.  
  `pages-terms.js:13 · grace:`
- **Màn** · Tôi đồng ý  
  `pages-terms.js:14 · agree:`
- **Màn** · Áp dụng từ ngày {date}  
  `pages-terms.js:15 · eff:`
- **Màn** · Thay đổi từ {date}: {changes}.  
  `pages-terms.js:16 · pend:`
- **Màn** · Điều khoản và quyền riêng tư  
  `pages-terms.js:29 · App.route('/terms', T(`
- **Màn** · Điều khoản và quyền riêng tư  
  `pages-terms.js:33 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Hiện tại TrueNest đang thu phí giới thiệu khách, áp dụng cho giao dịch ghi nhận từ {date}.  
  `pages-terms.js:39 · sc(d.fee_status && d.fee_status.charging ? UI.T(`
- **Màn** · Hiện tại TrueNest chưa thu phí giới thiệu khách.  
  `pages-terms.js:39 · 0, 10).split('-').reverse().join('/') }) : UI.T(`
- **Màn** · Điều khoản sử dụng  
  `pages-terms.js:47 · h += UI.rows([linkRow('/terms/tos',`
- **Màn** · Chính sách quyền riêng tư  
  `pages-terms.js:47 · 'Điều khoản sử dụng'), linkRow('/terms/privacy',`
- **Màn** · Anh/chị đã đồng ý ngày {date} (bản {version}).  
  `pages-terms.js:49 · lass="tn-card v3-card v3-cg__card"><p>' + esc(T(`
- **Màn** · Muốn rút đồng ý hoặc xóa dữ liệu: hotro@truenest.vn  
  `pages-terms.js:49 ·  version: d.tos_version })) + '</p><p>' + esc(T(`
- **Màn** · điều khoản  
  `pages-terms.js:71 · what: T(`
- **Màn** · Không tải được điều khoản  
  `pages-terms.js:72 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại.  
  `pages-terms.js:72 · U3.failure(e, T('Không tải được điều khoản'), T(`
- **Màn** · văn bản pháp lý  
  `pages-terms.js:109 · }, { what: T(`
- **Màn** · Không tải được văn bản  
  `pages-terms.js:110 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại.  
  `pages-terms.js:110 · rn U3.failure(e, T('Không tải được văn bản'), T(`
- **Màn** · Điều khoản sử dụng  
  `pages-terms.js:114 · legalPage('tos', '/terms/tos',`
- **Màn** · Chính sách quyền riêng tư  
  `pages-terms.js:115 · legalPage('privacy', '/terms/privacy',`
- **Màn** · Không tải được trang  
  `pages-terms.js:137 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại.  
  `pages-terms.js:137 · turn U3.failure(e, T('Không tải được trang'), T(`
- **Màn** · Tài khoản của __ADDRESS__ đang bị tạm khoá.  
  `pages-terms.js:163 · esc(UI.addressText(T(`
- **Màn** · Nếu __ADDRESS__ cho rằng đây là nhầm lẫn, bấm Gửi yêu cầu hỗ trợ để TrueNest xem lại.  
  `pages-terms.js:164 · esc(UI.addressText(T(`
- **Màn** · Gửi yêu cầu hỗ trợ  
  `pages-terms.js:165 ·  + '" data-go="/support/new?cat=khoa">' + esc(T(`
- **Màn** · Không tải được trang  
  `pages-terms.js:167 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra mạng rồi thử lại.  
  `pages-terms.js:167 · turn U3.failure(e, T('Không tải được trang'), T(`

### `webapp/static/v3/pages-tools3.js` (114)

- **Màn** · Còn {n} chỗ cần điền  
  `pages-tools3.js:28 · return n ? UI.pill(TN(`
- **Màn** · Sẵn sàng gửi  
  `pages-tools3.js:28 · òn {n} chỗ cần điền', n), 'rented') : UI.pill(T(`
- **Màn** · Đã sao chép. Còn {n} chỗ cần điền.  
  `pages-tools3.js:36 · UI.toast(n ? TN(`
- **Màn** · Đã sao chép  
  `pages-tools3.js:36 · TN('Đã sao chép. Còn {n} chỗ cần điền.', n) : T(`
- **Màn** · Không sao chép tự động được. Nhấn giữ vào chữ để sao chép.  
  `pages-tools3.js:39 · UI.toast(T(`
- **Màn** · Điền cho: khách hoặc căn đã chọn  
  `pages-tools3.js:54 · o.label = T(`
- **Màn** · Chưa tải được. Bấm Thử lại ở dưới.  
  `pages-tools3.js:55 · o.sub = T(`
- **Màn** · Khách  
  `pages-tools3.js:57 · o.avatar = cl.name || T(`
- **Màn** · Điền cho: {name}  
  `pages-tools3.js:58 · o.label = T(`
- **Màn** · Khách  
  `pages-tools3.js:58 · l = T('Điền cho: {name}', { name: (cl.name || T(`
- **Màn** · Căn khách xem gần nhất  
  `pages-tools3.js:59 ·  = li ? (c.listing_source === 'last_viewed' ? T(`
- **Màn** · Căn đã chọn  
  `pages-tools3.js:59 · last_viewed' ? T('Căn khách xem gần nhất') : TK(`
- **Màn** · Khách chưa xem căn nào. Giá, khu vực, số phòng để [ ]  
  `pages-tools3.js:59 · ') : TK('Căn đã chọn', 'Căn đã chọn|fill')) : T(`
- **Màn** · Điền cho: {name}  
  `pages-tools3.js:62 · o.label = T(`
- **Màn** · Chưa chọn khách. Tên khách để [ ]  
  `pages-tools3.js:63 · o.sub = T(`
- **Màn** · Không tìm thấy khách này  
  `pages-tools3.js:66 · o.label = T(`
- **Màn** · Chỗ cần điền sẽ để [ ]. Bấm để chọn lại.  
  `pages-tools3.js:67 · o.sub = T(`
- **Màn** · Chưa chọn khách  
  `pages-tools3.js:70 · o.label = T(`
- **Màn** · Chỗ cần điền sẽ để [ ]. Bấm để chọn khách hoặc căn.  
  `pages-tools3.js:71 · o.sub = T(`
- **Màn** · Điền cho  
  `pages-tools3.js:78 · UI.sheet(T(`
- **Màn** · Khách  
  `pages-tools3.js:82 · UI.chip(T(`
- **Màn** · Căn  
  `pages-tools3.js:83 · UI.chip(T(`
- **Màn** · Không chọn khách  
  `pages-tools3.js:89 · a-pc=""', icon: 'close', danger: true, label: T(`
- **Màn** · Tên khách để [ ]  
  `pages-tools3.js:89 · ger: true, label: T('Không chọn khách'), sub: T(`
- **Màn** · Khách  
  `pages-tools3.js:91 ·  + esc(c.name || '') + '"', avatar: c.name || T(`
- **Màn** · Khách  
  `pages-tools3.js:91 · vatar: c.name || T('Khách'), label: c.name || T(`
- **Màn** · Đang chọn  
  `pages-tools3.js:92 · pill: c.id === st.client_id ? UI.pill(T(`
- **Màn** · danh sách khách  
  `pages-tools3.js:96 · what: T(`
- **Màn** · danh sách khách  
  `pages-tools3.js:96 · : UI.skRows(4, 'av'), errorHtml: U3.loadError(T(`
- **Màn** · Chưa có khách nào  
  `pages-tools3.js:97 · empty: UI.emptyState('users', T(`
- **Màn** · Thêm khách trước, rồi quay lại chọn.  
  `pages-tools3.js:97 · I.emptyState('users', T('Chưa có khách nào'), T(`
- **Màn** · Thêm khách  
  `pages-tools3.js:97 · n.'), goLink('/clients/new', I.plus(16) + esc(T(`
- **Màn** · Tìm theo tên, khu vực…  
  `pages-tools3.js:101 ·  + '<input type="search" placeholder="' + esc(T(`
- **Màn** · Tìm căn  
  `pages-tools3.js:101 · heo tên, khu vực…')) + '" aria-label="' + esc(T(`
- **Màn** · Không chọn căn  
  `pages-tools3.js:109 · a-pl=""', icon: 'close', danger: true, label: T(`
- **Màn** · Dùng căn khách xem gần nhất  
  `pages-tools3.js:109 · anger: true, label: T('Không chọn căn'), sub: T(`
- **Màn** · Không có căn nào khớp  
  `pages-tools3.js:114 ·  : UI.emptyState('building', q.value.trim() ? T(`
- **Màn** · Chưa có căn nào  
  `pages-tools3.js:114 · q.value.trim() ? T('Không có căn nào khớp') : T(`
- **Màn** · Thử đổi từ khoá.  
  `pages-tools3.js:114 · ớp') : T('Chưa có căn nào'), q.value.trim() ? T(`
- **Màn** · Thêm căn trước, rồi quay lại chọn.  
  `pages-tools3.js:114 · o'), q.value.trim() ? T('Thử đổi từ khoá.') : T(`
- **Màn** · danh sách căn  
  `pages-tools3.js:117 · res.innerHTML = U3.fix(UI.errorState(e, T(`
- **Màn** · Chưa có bài  
  `pages-tools3.js:164 · angs"><span class="tn-tg tn-tg--warn">' + esc(T(`
- **Màn** · Sao chép bài tiếng Việt  
  `pages-tools3.js:166 · + esc(p.listing_id) + '">' + I.link(16) + esc(T(`
- **Màn** · /tháng  
  `pages-tools3.js:168 · ="tn-price">' + esc(price) + ' <small>' + esc(T(`
- **Màn** · Chưa có giá  
  `pages-tools3.js:168 · <span class="tn-price tn-price--none">' + esc(T(`
- **Màn** · Căn chưa có tiêu đề  
  `pages-tools3.js:169 · k__t">' + esc(UI.titleText(clean(p.title)) || T(`
- **Màn** · Bài đăng sẵn  
  `pages-tools3.js:177 · App.route('/tools/marketing', T(`
- **Màn** · Bài đăng sẵn  
  `pages-tools3.js:179 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Tất cả  
  `pages-tools3.js:183 · var chips = [['all', T(`
- **Màn** · Đã có bài  
  `pages-tools3.js:183 ·  [['all', T('Tất cả'), items.length], ['has', T(`
- **Màn** · Chưa có bài  
  `pages-tools3.js:183 · , ['has', T('Đã có bài'), withText], ['none', T(`
- **Màn** · Lọc bài đăng  
  `pages-tools3.js:185 · s="v3-seg" role="tablist" aria-label="' + esc(T(`
- **Màn** · {n} căn  
  `pages-tools3.js:188 · '<div class="v3-count"><span><b>' + TN(`
- **Màn** · {n} đã có bài tiếng Việt  
  `pages-tools3.js:188 · n} căn', shown.length) + '</b>' + esc(' · ' + T(`
- **Màn** · bài đăng sẵn  
  `pages-tools3.js:196 · what: T(`
- **Màn** · bài đăng sẵn  
  `pages-tools3.js:196 · eton: postSkeleton(), errorHtml: U3.loadError(T(`
- **Màn** · Chưa có căn nào để lên bài  
  `pages-tools3.js:197 · empty: UI.emptyState('image', T(`
- **Màn** · Bài đăng chỉ có cho các căn đang cho thuê của __ADDRESS__. Thêm căn, rồi tạo bài đăng cho căn đó.  
  `pages-tools3.js:197 · T('Chưa có căn nào để lên bài'), UI.addressText(`
- **Màn** · Mở danh sách căn  
  `pages-tools3.js:198 · goLink('/listings', esc(T(`
- **Màn** · Đã sao chép bài đăng  
  `pages-tools3.js:208 · if (ok) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Không sao chép tự động được. Mở bài đăng rồi nhấn giữ vào chữ để sao chép.  
  `pages-tools3.js:209 · else { PF.haptic.error(); UI.toast(T(`
- **Màn** · Sao chép mẫu {name}  
  `pages-tools3.js:222 · opy="' + esc(it.key) + '" aria-label="' + esc(T(`
- **Màn** · Sao chép  
  `pages-tools3.js:222 · {name}', { name: tplName(it) })) + '">' + esc(T(`
- **Màn** · Mẫu tin nhắn  
  `pages-tools3.js:224 · App.route('/tools/templates', T(`
- **Màn** · Mẫu tin nhắn  
  `pages-tools3.js:228 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Mẫu có sẵn  
  `pages-tools3.js:234 · h += UI.sec(T(`
- **Màn** · + Thêm mẫu  
  `pages-tools3.js:234 · '' : ' ' + U3.secLink('/tools/templates/new', T(`
- **Màn** · Mẫu của __ADDRESS__  
  `pages-tools3.js:235 · h += UI.sec(UI.addressText(`
- **Màn** · __ADDRESS__ chưa có mẫu riêng. Mẫu riêng giúp gửi nhanh câu __ADDRESS__ hay dùng.  
  `pages-tools3.js:237 · ass="tn-card">' + UI.note('doc', UI.addressText(`
- **Màn** · Thêm mẫu  
  `pages-tools3.js:238 · Link('/tools/templates/new', I.plus(16) + esc(T(`
- **Màn** · Đã đủ {n} mẫu riêng. Xóa bớt một mẫu để thêm mẫu mới.  
  `pages-tools3.js:239 · full) h += '<p class="tn-hint v3-gap">' + esc(T(`
- **Màn** · danh sách mẫu  
  `pages-tools3.js:242 · what: T(`
- **Màn** · danh sách mẫu  
  `pages-tools3.js:242 · on: plainSkeleton(4), errorHtml: U3.loadError(T(`
- **Màn** · Chi tiết mẫu  
  `pages-tools3.js:278 · 3-page v3-detail"><h1 class="sr-only">' + esc(T(`
- **Màn** · Còn {n} chỗ cần điền  
  `pages-tools3.js:290 · <b class="v3-tt__st v3-tt__st--todo">' + esc(TN(`
- **Màn** · Sửa thẳng trong ô trên. Thay đổi ở đây không lưu vào mẫu.  
  `pages-tools3.js:290 · n(' ') + '</span><div class="tn-hint">' + esc(T(`
- **Màn** · Sẵn sàng gửi  
  `pages-tools3.js:291 · : '<b class="v3-tt__st">' + esc(T(`
- **Màn** · Không còn chỗ cần điền.  
  `pages-tools3.js:291 · ) + '</b><span class="tn-hint v3-mkl">' + esc(T(`
- **Màn** · Tiếng Việt  
  `pages-tools3.js:295 · if (code === 'vi') return TK(`
- **Màn** · tiếng Hàn  
  `pages-tools3.js:297 · if (code === 'ko') return T(`
- **Màn** · tiếng Trung  
  `pages-tools3.js:298 · if (code === 'zh') return T(`
- **Màn** · tiếng Nga  
  `pages-tools3.js:299 · if (code === 'ru') return T(`
- **Màn** · Chưa chọn khách, mặc định {lang}  
  `pages-tools3.js:305 · en' && item.lang === 'en') return { html: esc(T(`
- **Màn** · Đã chọn tay  
  `pages-tools3.js:307 · m.lang === c.default_lang) return { html: esc(T(`
- **Màn** · Đã chọn tay · khách dùng {lang}  
  `pages-tools3.js:308 · return { html: esc(cl ? T(`
- **Màn** · Đã chọn tay  
  `pages-tools3.js:308 ·  · khách dùng {lang}', { lang: lname(cl) }) : T(`
- **Màn** · Đặt lại theo khách  
  `pages-tools3.js:308 · <button type="button" data-lang-reset>' + esc(T(`
- **Màn** · Chưa chọn khách, mặc định tiếng Việt  
  `pages-tools3.js:310 · if (!c.client) return { html: esc(T(`
- **Màn** · Khách chưa có ngôn ngữ, mặc định tiếng Việt  
  `pages-tools3.js:311 · if (!cl) return { html: esc(T(`
- **Màn** · Theo ngôn ngữ của khách ({lang})  
  `pages-tools3.js:312 · l === 'vi' || cl === 'en') return { html: esc(T(`
- **Màn** · Theo ngôn ngữ của khách ({lang} → English)  
  `pages-tools3.js:313 · return { html: esc(T(`
- **Màn** · Ngôn ngữ tin nhắn  
  `pages-tools3.js:317 ·  tn-langbar" role="group" aria-label="' + esc(T(`
- **Màn** · Tiếng Việt  
  `pages-tools3.js:318 · ed="' + (item.lang === l) + '">' + (l === 'vi' ?`
- **Màn** · Có sẵn  
  `pages-tools3.js:332 · UI.pill(item.builtin ? T(`
- **Màn** · Mẫu của __ADDRESS__  
  `pages-tools3.js:332 · (item.builtin ? T('Có sẵn') : UI.addressText(TK(`
- **Màn** · Nội dung tin nhắn đã điền  
  `pages-tools3.js:337 · '<textarea data-text aria-label="' + esc(T(`
- **Màn** · Nội dung gốc  
  `pages-tools3.js:339 · 3-tt__src"><summary>' + UI.ICON.doc(18) + esc(T(`
- **Màn** · Tùy chỉnh  
  `pages-tools3.js:342 · h += UI.sec(T(`
- **Màn** · Sửa mẫu  
  `pages-tools3.js:343 · lue', 30) + '<span class="tn-row__lb">' + esc(T(`
- **Màn** · Mẫu của __ADDRESS__  
  `pages-tools3.js:345 · h += UI.sec(UI.addressText(TK(`
- **Màn** · Sửa mẫu  
  `pages-tools3.js:346 · t(item.key) + '/edit', icon: 'pencil', label: T(`
- **Màn** · Xóa mẫu  
  `pages-tools3.js:347 · 0) + '<span class="tn-row__lb v3-bad">' + esc(T(`
- **Màn** · mẫu  
  `pages-tools3.js:358 · what: T(`
- **Màn** · mẫu  
  `pages-tools3.js:363 · tatus === 401) return U3.fix(UI.errorState(e, T(`
- **Màn** · mẫu  
  `pages-tools3.js:364 · ull, st) + '</div>' + U3.fix(UI.errorState(e, T(`
- **Màn** · mẫu  
  `pages-tools3.js:391 · f (bd) bd.innerHTML = U3.fix(UI.errorState(e, T(`
- **Màn** · Đổi ngôn ngữ sẽ bỏ phần __ADDRESS__ đã sửa trong ô. Tiếp tục?  
  `pages-tools3.js:398 · PF.confirm(UI.addressText(`
- **Màn** · Xóa mẫu này? Việc này không hoàn tác được.  
  `pages-tools3.js:412 · PF.confirm(T(`
- **Màn** · Đã xóa mẫu  
  `pages-tools3.js:414 · nction gone() { PF.haptic.success(); UI.toast(T(`
- **Màn** · {name} (bản sao)  
  `pages-tools3.js:424 · F.open('/tools/templates/new', { name: T(`
- **Màn** · Mẫu  
  `pages-tools3.js:424 · in ? tplName(item) : (item.name || item.title ||`
- **Màn** · Điền lại sẽ bỏ phần __ADDRESS__ đã sửa trong ô. Tiếp tục?  
  `pages-tools3.js:438 · PF.confirm(UI.addressText(`
- **Màn** · Sao chép tin  
  `pages-tools3.js:447 · var spec = { main: { text: T(`
- **Màn** · Gửi qua Telegram  
  `pages-tools3.js:448 ·  (PF.canShareText()) spec.secondary = { text: T(`

### `webapp/static/v3/pages-viewing-outcome.js` (51)

- **Màn** · Căn đã xem  
  `pages-viewing-outcome.js:11 · function nm(s) { return s ===`
- **Màn** · Căn đã xem  
  `pages-viewing-outcome.js:11 · function nm(s) { return s === 'Căn đã xem' ? TK(`
- **Màn** · Chốt  
  `pages-viewing-outcome.js:26 · var OPTS = [['closed',`
- **Màn** · Sắp chốt  
  `pages-viewing-outcome.js:26 · var OPTS = [['closed', 'Chốt'], ['closing',`
- **Màn** · Cân nhắc  
  `pages-viewing-outcome.js:26 · Chốt'], ['closing', 'Sắp chốt'], ['considering',`
- **Màn** · Loại  
  `pages-viewing-outcome.js:26 · chốt'], ['considering', 'Cân nhắc'], ['dropped',`
- **Màn** · khách đã chốt  
  `pages-viewing-outcome.js:28 · var DONE = { closed:`
- **Màn** · đang tiến tới chốt  
  `pages-viewing-outcome.js:28 · var DONE = { closed: 'khách đã chốt', closing:`
- **Màn** · khách còn cân nhắc  
  `pages-viewing-outcome.js:28 · ốt', closing: 'đang tiến tới chốt', considering:`
- **Màn** · khách đã loại  
  `pages-viewing-outcome.js:28 · ốt', considering: 'khách còn cân nhắc', dropped:`
- **Màn** · Kết quả buổi xem  
  `pages-viewing-outcome.js:41 · App.route('/viewings/:id/outcome', T(`
- **Màn** · Khách  
  `pages-viewing-outcome.js:48 · rd v3-oc__who">' + UI.avatar(d.client_name || T(`
- **Màn** · Khách  
  `pages-viewing-outcome.js:48 · class="v3-oc__wb"><b>' + esc(d.client_name || T(`
- **Màn** · Khách từ TrueNest  
  `pages-viewing-outcome.js:49 · UI.pill(T(`
- **Màn** · Căn {i}/{n}  
  `pages-viewing-outcome.js:55 · >' + (n > 1 ? '<span class="v3-oc__n">' + esc(T(`
- **Màn** · Đã ghi: {result}  
  `pages-viewing-outcome.js:58 · s="v3-oc__done">' + IC.check + '<span>' + esc(T(`
- **Màn** · Ghi nhận giao dịch luôn để TrueNest tính phí nhé?  
  `pages-viewing-outcome.js:61 · ) body += '<div class="v3-oc__ask"><b>' + esc(T(`
- **Màn** · Ghi nhận giao dịch  
  `pages-viewing-outcome.js:61 ·  + esc(h.listing_id) + '">' + IC.wallet + esc(T(`
- **Màn** · Khách thế nào ạ?  
  `pages-viewing-outcome.js:63 · __opts" role="radiogroup" aria-label="' + esc(T(`
- **Màn** · Lưu xong sẽ hỏi ghi nhận giao dịch để TrueNest tính phí.  
  `pages-viewing-outcome.js:66 · ss="v3-oc__hint">' + IC.info + '<span>' + esc(T(`
- **Màn** · Kết quả buổi xem  
  `pages-viewing-outcome.js:72 · return head(T(`
- **Màn** · Khách thế nào ạ?  
  `pages-viewing-outcome.js:72 · return head(T('Kết quả buổi xem'), T(`
- **Màn** · Đã lưu kết quả  
  `pages-viewing-outcome.js:77 · return head(T(`
- **Màn** · Buổi xem với {name} · {when}  
  `pages-viewing-outcome.js:77 · return head(T('Đã lưu kết quả'), T(`
- **Màn** · Đã ghi khách không đến  
  `pages-viewing-outcome.js:82 · return head(T(`
- **Màn** · Buổi xem chuyển sang Đã hủy với ghi chú Khách không đến.  
  `pages-viewing-outcome.js:82 · return head(T('Đã ghi khách không đến'), T(`
- **Màn** · Có muốn hẹn lại với {name} không?  
  `pages-viewing-outcome.js:83 ·  '<div class="tn-card v3-oc__ask2"><b>' + esc(T(`
- **Màn** · Hẹn lại  
  `pages-viewing-outcome.js:84 · " class="tn-btn" data-rebook>' + IC.cal + esc(T(`
- **Màn** · Để sau  
  `pages-viewing-outcome.js:85 · goBtn('/viewings?tab=past', esc(T(`
- **Màn** · Về lịch xem  
  `pages-viewing-outcome.js:85 · -oc__col">' + goBtn('/viewings?tab=past', esc(T(`
- **Màn** · Lịch này đã hủy  
  `pages-viewing-outcome.js:89 · = 'cancelled' && !no) return UI.msg('search', T(`
- **Màn** · Buổi xem này đã bị hủy nên không ghi kết quả được. Xem lại ở Lịch xem.  
  `pages-viewing-outcome.js:89 · rn UI.msg('search', T('Lịch này đã hủy'), esc(T(`
- **Màn** · Về lịch xem  
  `pages-viewing-outcome.js:89 · Lịch xem.')), goBtn('/viewings?tab=past', esc(T(`
- **Màn** · Buổi xem này đã ghi khách không đến  
  `pages-viewing-outcome.js:90 · return UI.msg('check', T(no ?`
- **Màn** · Buổi xem này đã có kết quả  
  `pages-viewing-outcome.js:90 · , T(no ? 'Buổi xem này đã ghi khách không đến' :`
- **Màn** · Lịch đã chuyển sang Đã hủy. Xem lại ở Lịch xem.  
  `pages-viewing-outcome.js:91 · esc(T(no ?`
- **Màn** · Câu này đã xử lý rồi. Xem lại kết quả ở Lịch xem.  
  `pages-viewing-outcome.js:91 · ch đã chuyển sang Đã hủy. Xem lại ở Lịch xem.' :`
- **Màn** · Về lịch xem  
  `pages-viewing-outcome.js:91 · Lịch xem.')), goBtn('/viewings?tab=past', esc(T(`
- **Màn** · Lịch này không còn nữa  
  `pages-viewing-outcome.js:94 · return UI.msg('search', T(`
- **Màn** · Buổi xem này có thể đã bị hủy hoặc không phải khách từ TrueNest của tài khoản đang đăng nhập.  
  `pages-viewing-outcome.js:94 · sg('search', T('Lịch này không còn nữa'), esc(T(`
- **Màn** · Về lịch xem  
  `pages-viewing-outcome.js:94 · ản đang đăng nhập.')), goBtn('/viewings', esc(T(`
- **Màn** · Khách  
  `pages-viewing-outcome.js:104 · .client_id, client_label: data.client_name || T(`
- **Màn** · Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến.  
  `pages-viewing-outcome.js:128 · PF.confirm(T(`
- **Màn** · Khách  
  `pages-viewing-outcome.js:147 · .client_id, client_label: data.client_name || T(`
- **Màn** · buổi xem  
  `pages-viewing-outcome.js:154 · what:`
- **Màn** · buổi xem  
  `pages-viewing-outcome.js:155 ·  === 409) ? notFound() : U3.fix(UI.errorState(e,`
- **Màn** · Ghi nhận giao dịch  
  `pages-viewing-outcome.js:164 · return fc && data.client_id ? { main: { text: T(`
- **Màn** · Để sau  
  `pages-viewing-outcome.js:164 · nDeal(fc.listing_id); } }, secondary: { text: T(`
- **Màn** · Lưu kết quả · {n}/{total} căn  
  `pages-viewing-outcome.js:169 · total} căn|total1', { n: n, total: total }) : T(`
- **Màn** · Lưu kết quả  
  `pages-viewing-outcome.js:169 ·  {n}/{total} căn', { n: n, total: total })) : T(`
- **Màn** · Khách không đến  
  `pages-viewing-outcome.js:170 · secondary: { text: T(`

### `webapp/static/v3/pages-viewings.js` (140)

- **Màn** · Căn đã xem  
  `pages-viewings.js:12 · function viewedTitle() { return TK(`
- **Màn** · sáng  
  `pages-viewings.js:13 · function bandWord(b) { var w = { morning:`
- **Màn** · chiều  
  `pages-viewings.js:13 · dWord(b) { var w = { morning: 'sáng', afternoon:`
- **Màn** · tối  
  `pages-viewings.js:13 ·  { morning: 'sáng', afternoon: 'chiều', evening:`
- **Màn** · {n} căn  
  `pages-viewings.js:25 ·  (nl > 1 && (homes[0] || titles[0])) return [TN(`
- **Màn** · {n} căn  
  `pages-viewings.js:26 · 1 ? ' +' + (titles.length - 1) : '') : (nl ? TN(`
- **Màn** · Căn đã xóa  
  `pages-viewings.js:46 · __l1"><span class="v3-lr__t">' + esc(title || T(`
- **Màn** · Căn không còn để mở  
  `pages-viewings.js:46 · ss="v3-lr__l3"><span class="v3-where">' + esc(T(`
- **Màn** · Xem được  
  `pages-viewings.js:50 · var HOME_PILL = { ok: [`
- **Màn** · Chờ xác nhận  
  `pages-viewings.js:50 ·  { ok: ['Xem được', 'open', 'check'], pending: [`
- **Màn** · Không xem được  
  `pages-viewings.js:50 · ding: ['Chờ xác nhận', 'urgent', 'clock'], no: [`
- **Màn** · {n} căn · {ok} xem được · {pending} chờ  
  `pages-viewings.js:55 · return TN(`
- **Màn** · {no} không xem được  
  `pages-viewings.js:55 · : n.ok, pending: n.pending }) + (n.no ? ' ' + T(`
- **Màn** · Chờ xác nhận  
  `pages-viewings.js:60 · pending: [`
- **Màn** · Xem được  
  `pages-viewings.js:61 · ok: [`
- **Màn** · Không xem được  
  `pages-viewings.js:62 · no: [`
- **Màn** · Xem được  
  `pages-viewings.js:78 · home-rc v3-vwhome-rc--ok" aria-label="' + esc(T(`
- **Màn** · Không xem được  
  `pages-viewings.js:79 · ton" class="v3-vwhome-rc" aria-label="' + esc(T(`
- **Màn** · Chưa gắn căn  
  `pages-viewings.js:84 · mes.length && !ids.length) return '<b>' + esc(T(`
- **Màn** · Gọi  
  `pages-viewings.js:108 · function channelName(v) { return ({ call: T(`
- **Màn** · Gọi  
  `pages-viewings.js:109 · ); return c ? (v.contact_channel === 'call' ? T(`
- **Màn** · Khách chọn {channel}  
  `pages-viewings.js:109 ·  ? (v.contact_channel === 'call' ? T('Gọi') : T(`
- **Màn** · Nhận xét chung: {text}  
  `pages-viewings.js:112 · if (!ids.length && map._all) out.push(T(`
- **Màn** · Ghi kết quả  
  `pages-viewings.js:150 · >' + goLink(outcomePath(v), I.check(16) + esc(T(`
- **Màn** · Nhắn {channel}  
  `pages-viewings.js:154 · ct-link="' + esc(v.contact_link) + '">' + esc(T(`
- **Màn** · Đổi giờ cả buổi  
  `pages-viewings.js:161 · text); if (multi && act === 'resched') text = T(`
- **Màn** · Đổi giờ  
  `pages-viewings.js:162 · ') acts = [b('resched', 'tn-btn--soft', 'clock',`
- **Màn** · Từ chối  
  `pages-viewings.js:162 · i giờ'), b('decline', 'tn-btn--danger', 'close',`
- **Màn** · Chốt giờ và căn  
  `pages-viewings.js:163 · firm', '', multi ? 'clock' : 'check', multi ? T(`
- **Màn** · Xác nhận  
  `pages-viewings.js:163 · clock' : 'check', multi ? T('Chốt giờ và căn') :`
- **Màn** · Đổi giờ  
  `pages-viewings.js:164 · ') acts = [b('resched', 'tn-btn--soft', 'clock',`
- **Màn** · Từ chối  
  `pages-viewings.js:164 · i giờ'), b('decline', 'tn-btn--danger', 'close',`
- **Màn** · Đã xem  
  `pages-viewings.js:165 · ait') acts = [b('done', 'tn-btn--soft', 'check',`
- **Màn** · Khách không đến  
  `pages-viewings.js:165 · Đã xem'), b('noshow', 'tn-btn--danger', 'close',`
- **Màn** · Ghi phản hồi  
  `pages-viewings.js:166 · red') acts = [b('done', 'tn-btn--soft', 'check',`
- **Màn** · Ghi nhận giao dịch  
  `pages-viewings.js:166 · ent_id ? [b('deal', 'tn-btn--primary', 'wallet',`
- **Màn** · Hẹn lại  
  `pages-viewings.js:167 ·  acts = [b('rebook', 'tn-btn--soft', 'calendar',`
- **Màn** · Đã xem  
  `pages-viewings.js:171 · early ? [] : [b('done', 'tn-btn--soft', 'check',`
- **Màn** · Đổi giờ  
  `pages-viewings.js:171 · ]).concat([b('resched', 'tn-btn--soft', 'clock',`
- **Màn** · Hủy lịch  
  `pages-viewings.js:171 · ổi giờ'), b('cancel', 'tn-btn--danger', 'close',`
- **Màn** · Sau giờ hẹn mới ghi kết quả  
  `pages-viewings.js:172 · ts) + '</div><div class="v3-vw__hint">' + esc(T(`
- **Màn** · đã quá giờ  
  `pages-viewings.js:179 · g' ? '' : dt.s + ' ') + (kind === 'overdue' ? T(`
- **Màn** · đã qua giờ hẹn  
  `pages-viewings.js:179 · erdue' ? T('đã quá giờ') : kind === 'await' ? T(`
- **Màn** · Khách  
  `pages-viewings.js:202 · UI.sheet(v.client_name || T(`
- **Màn** · Khách nói gì về căn này?  
  `pages-viewings.js:205 · d) + '" maxlength="1000" placeholder="' + esc(T(`
- **Màn** · Nhận xét chung  
  `pages-viewings.js:206 · div class="field"><label for="fb-all">' + esc(T(`
- **Màn** · Khách nói gì về căn này?  
  `pages-viewings.js:206 · ="_all" maxlength="1000" placeholder="' + esc(T(`
- **Màn** · Lưu lại ý kiến của khách để tiện theo dõi sau buổi xem.  
  `pages-viewings.js:207 · ss="tn-hint tn-feedback-sheet__intro">' + esc(T(`
- **Màn** · 👍 Khách thích  
  `pages-viewings.js:208 · " class="btn btn--primary" data-liked>' + esc(T(`
- **Màn** · Bỏ qua, chỉ ghi đã xem  
  `pages-viewings.js:208 · " class="btn tn-btn--quiet" data-skip>' + esc(T(`
- **Màn** · Lưu phản hồi  
  `pages-viewings.js:209 · n" class="btn btn--primary" data-save>' + esc(T(`
- **Màn** · Lưu phản hồi  
  `pages-viewings.js:218 · PF.setButtons({ main: { text: T(`
- **Màn** · Đã ghi buổi xem đã diễn ra  
  `pages-viewings.js:220 · c.success(); teardown(); sh.close(); UI.toast(T(`
- **Màn** · Lưu phản hồi  
  `pages-viewings.js:223 · env.sheet({ text: T(`
- **Màn** · Đã ghi khách thích  
  `pages-viewings.js:230 · c.success(); teardown(); sh.close(); UI.toast(T(`
- **Màn** · Lưu phản hồi  
  `pages-viewings.js:239 · env.sheet({ text: T(`
- **Màn** · Chọn giờ xem  
  `pages-viewings.js:247 · UI.sheet(T(`
- **Màn** · {name} · khách chọn buổi {band} ngày {date} (giờ Việt Nam)  
  `pages-viewings.js:249 · body.innerHTML = '<p class="tn-hint">' + esc(T(`
- **Màn** · Khách  
  `pages-viewings.js:249 · te} (giờ Việt Nam)', { name: v.client_name || T(`
- **Màn** · Giờ khác  
  `pages-viewings.js:251 ·  type="button" class="btn" data-other>' + esc(T(`
- **Màn** · Đã xác nhận lịch xem  
  `pages-viewings.js:256 · ) { return API.confirmViewing(v.id, k, t); }, T(`
- **Màn** · Chốt giờ và căn  
  `pages-viewings.js:263 · UI.sheet(T(`
- **Màn** · {name} · khách chọn buổi {band} {date} (giờ Việt Nam)  
  `pages-viewings.js:269 · body.innerHTML = '<p class="tn-hint">' + esc(T(`
- **Màn** · Khách  
  `pages-viewings.js:269 · te} (giờ Việt Nam)', { name: v.client_name || T(`
- **Màn** · Chủ nhà đồng ý  
  `pages-viewings.js:273 · /span><small style="color:var(--b-ink-3)">' + T(`
- **Màn** · Mặc định tích hết các căn. Bỏ tích căn nào thì căn đó thành «Không xem được» (khách thấy trên trang). Một giờ cho các căn đã tích.  
  `pages-viewings.js:275 · '<p class="tn-hint">' + T(`
- **Màn** · Giờ khác  
  `pages-viewings.js:276 · tton type="button" class="btn" data-other>' + T(`
- **Màn** · Xác nhận buổi · {n} căn  
  `pages-viewings.js:276 · ata-ok' + (n ? '' : ' disabled') + '>' + esc(TN(`
- **Màn** · Chọn một giờ trong buổi.  
  `pages-viewings.js:286 · querySelector('[data-err]'); er.textContent = T(`
- **Màn** · Đã xác nhận lịch xem  
  `pages-viewings.js:288 · osen) : API.confirmViewing(v.id, k, pick); }, T(`
- **Màn** · Chưa dùng được, hãy cập nhật ứng dụng.  
  `pages-viewings.js:293 · if (!API.answerViewingListing) { UI.toast(T(`
- **Màn** · Đã ghi: xem được cùng buổi  
  `pages-viewings.js:294 · swerViewingListing(v.id, lid, ok, k); }, ok ? T(`
- **Màn** · Đã ghi: không xem được  
  `pages-viewings.js:294 · k); }, ok ? T('Đã ghi: xem được cùng buổi') : T(`
- **Màn** · Đổi giờ xem  
  `pages-viewings.js:297 · UI.sheet(T(`
- **Màn** · {name} · giờ hiện tại {datetime} (giờ Việt Nam)  
  `pages-viewings.js:299 · body.innerHTML = '<p class="tn-hint">' + esc(T(`
- **Màn** · Khách  
  `pages-viewings.js:299 · me} (giờ Việt Nam)', { name: v.client_name || T(`
- **Màn** · Ngày  
  `pages-viewings.js:300 · '<div class="field"><label for="rs-d">' + esc(T(`
- **Màn** · Giờ  
  `pages-viewings.js:301 · '<div class="field"><label for="rs-t">' + esc(T(`
- **Màn** · Đóng  
  `pages-viewings.js:302 · type="button" class="btn" data-cancel>' + esc(T(`
- **Màn** · Đổi giờ  
  `pages-viewings.js:302 · ton" class="btn btn--primary" data-ok>' + esc(T(`
- **Màn** · Chọn ngày và giờ.  
  `pages-viewings.js:309 · if (!d.value || !t.value) { err.textContent = T(`
- **Màn** · Đã đổi giờ xem  
  `pages-viewings.js:312 · PF.haptic.success(); sh.close(); UI.toast(T(`
- **Màn** · Đã xác nhận lịch xem  
  `pages-viewings.js:330 ·  (k) { return API.confirmViewing(v.id, k); }, T(`
- **Màn** · Từ chối lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để __ADDRESS__ xem lại.  
  `pages-viewings.js:333 · f (act === 'decline') PF.confirm(UI.addressText(`
- **Màn** · Đã từ chối lịch xem  
  `pages-viewings.js:333 ·  (k) { return API.declineViewing(v.id, k); }, T(`
- **Màn** · Hủy lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để __ADDRESS__ xem lại.  
  `pages-viewings.js:334 · if (act === 'cancel') PF.confirm(UI.addressText(`
- **Màn** · Đã hủy lịch xem  
  `pages-viewings.js:334 ·  return API.cancelViewing(v.id, false, k); }, T(`
- **Màn** · Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến.  
  `pages-viewings.js:335 · else if (act === 'noshow') PF.confirm(T(`
- **Màn** · Đã ghi khách không đến  
  `pages-viewings.js:335 · { return API.cancelViewing(v.id, true, k); }, T(`
- **Màn** · Khách  
  `pages-viewings.js:336 · : v.client_id, client_label: v.client_name || T(`
- **Màn** · Khách  
  `pages-viewings.js:340 · : v.client_id, client_label: v.client_name || T(`
- **Màn** · Lưu ý  
  `pages-viewings.js:349 · t(20) + '<div class="tn-banner__t"><b>' + esc(T(`
- **Màn** · Khách  
  `pages-viewings.js:359 · b class="v3-vw__who">' + esc(v.client_name || T(`
- **Màn** · Ghi kết quả  
  `pages-viewings.js:360 ·  + '</span>' : '') + '</div>' + (oc ? UI.pill(T(`
- **Màn** · Đã ghi kết quả  
  `pages-viewings.js:360 · n', 'clock') : outcomeDone(v, kind) ? UI.pill(T(`
- **Màn** · Lịch xem  
  `pages-viewings.js:371 · App.route('/viewings', T(`
- **Màn** · Lịch xem  
  `pages-viewings.js:372 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Đặt lịch  
  `pages-viewings.js:372 · >' + goLink('/viewings/new', I.plus(16) + esc(T(`
- **Màn** · Sắp tới  
  `pages-viewings.js:398 · var tabs = [['upcoming', T(`
- **Màn** · Chờ chốt  
  `pages-viewings.js:398 · ', T('Sắp tới'), m.sched.length], ['pending', T(`
- **Màn** · Đã xem  
  `pages-viewings.js:398 · ng', T('Chờ chốt'), m.pend.length], ['past', TK(`
- **Màn** · Lịch xem  
  `pages-viewings.js:399 · s="v3-seg" role="tablist" aria-label="' + esc(T(`
- **Màn** · Chờ __ADDRESS__ xác nhận  
  `pages-viewings.js:403 · h += m.pend.length ? sec(UI.addressText(`
- **Màn** · {n} lịch  
  `pages-viewings.js:403 · (UI.addressText('Chờ __ADDRESS__ xác nhận'), TN(`
- **Màn** · Không có lịch chờ xác nhận.  
  `pages-viewings.js:404 ·  m.kind[v.id]); }).join('') + '</div>' : none(T(`
- **Màn** · Chưa ghi kết quả  
  `pages-viewings.js:406 · if (m.aw.length) h += sec(T(`
- **Màn** · {n} lịch  
  `pages-viewings.js:406 · m.aw.length) h += sec(T('Chưa ghi kết quả'), TN(`
- **Màn** · Đã qua  
  `pages-viewings.js:407 · if (m.past.length) h += sec(T(`
- **Màn** · {n} lịch  
  `pages-viewings.js:407 · if (m.past.length) h += sec(T('Đã qua'), TN(`
- **Màn** · Chưa có buổi xem nào đã qua.  
  `pages-viewings.js:408 · if (!m.aw.length && !m.past.length) h += none(T(`
- **Màn** · {day} · Hôm nay  
  `pages-viewings.js:417 · h += sec(g.k === today ? T(`
- **Màn** · {n} buổi  
  `pages-viewings.js:417 · , { day: UI.fmtDay(g.k) }) : UI.fmtDay(g.k), TN(`
- **Màn** · Chưa có lịch sắp tới.  
  `pages-viewings.js:419 · if (!groups.length) h += none(T(`
- **Màn** · lịch xem  
  `pages-viewings.js:444 · what:`
- **Màn** · lịch xem  
  `pages-viewings.js:444 · , skeleton: skeleton(), errorHtml: U3.loadError(`
- **Màn** · Chưa có lịch xem sắp tới  
  `pages-viewings.js:447 · empty: UI.emptyState('calendar', T(`
- **Màn** · Đặt lịch xem cho khách, hoặc đặt từ thẻ căn.  
  `pages-viewings.js:447 · te('calendar', T('Chưa có lịch xem sắp tới'), T(`
- **Màn** · Đặt lịch xem  
  `pages-viewings.js:448 · goLink('/viewings/new', I.plus(16) + esc(TK(`
- **Màn** · Gửi căn cho khách  
  `pages-viewings.js:448 · em|button'))) + ' ' + goLink('/listings', esc(T(`
- **Màn** · Buổi xem  
  `pages-viewings.js:455 · App.route('/viewings/:id', T(`
- **Màn** · Buổi xem  
  `pages-viewings.js:457 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Đã chép. Dán vào {channel} gửi khách nhé.  
  `pages-viewings.js:470 · n(function () { PF.haptic.success(); UI.toast(T(`
- **Màn** · Chưa chép được, __ADDRESS__ giữ và chọn tin bên dưới.  
  `pages-viewings.js:470 · () { PF.haptic.error(); UI.toast(UI.addressText(`
- **Màn** · Khách  
  `pages-viewings.js:479 · var who = esc(v.client_name || T(`
- **Màn** · Giờ hẹn  
  `pages-viewings.js:484 · <div class="v3-vwd__facts"><div><span>' + esc(T(`
- **Màn** · Số căn  
  `pages-viewings.js:484 · ' · ' + dt.s) + '</b></div><div><span>' + esc(T(`
- **Màn** · Căn sẽ xem  
  `pages-viewings.js:485 · padding-top:0"><div' + wide + '><span>' + esc(T(`
- **Màn** · Căn sẽ xem  
  `pages-viewings.js:485 · ng-top:0">' : '<div' + wide + '><span>' + esc(T(`
- **Màn** · Chưa gắn căn  
  `pages-viewings.js:485 · ' + esc(T('Căn sẽ xem')) + '</span><b>' + esc(T(`
- **Màn** · Liên hệ  
  `pages-viewings.js:486 · act_channel ? '<div' + wide + '><span>' + esc(T(`
- **Màn** · Nhắn {channel}  
  `pages-viewings.js:486 · ct-link="' + esc(v.contact_link) + '">' + esc(T(`
- **Màn** · Số hiện sau khi __ADDRESS__ xác nhận giờ  
  `pages-viewings.js:486 · v.contact_link ? '<small>' + esc(UI.addressText(`
- **Màn** · Ghi chú  
  `pages-viewings.js:487 · an(v.notes) ? '<div' + wide + '><span>' + esc(T(`
- **Màn** · Phản hồi  
  `pages-viewings.js:488 · (fb ? '<div' + wide + '><span>' + esc(T(`
- **Màn** · 📋 Chép tin gửi {channel}  
  `pages-viewings.js:488 · --soft v3-vwd__copy" data-copy-notice>' + esc(T(`
- **Màn** · buổi xem  
  `pages-viewings.js:502 · what:`
- **Màn** · buổi xem  
  `pages-viewings.js:502 · 6px;margin-top:12px')), errorHtml: U3.loadError(`
- **Màn** · Không tìm thấy buổi xem  
  `pages-viewings.js:503 · empty: UI.msg('search', T(`
- **Màn** · Buổi xem này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập.  
  `pages-viewings.js:503 · g('search', T('Không tìm thấy buổi xem'), esc(T(`
- **Màn** · Về lịch xem  
  `pages-viewings.js:504 · goLink('/viewings', esc(T(`

### `webapp/static/v3/pages-xboard.js` (78)

- **Màn** · Đầy đủ  
  `pages-xboard.js:15 · var FURN = { full:`
- **Màn** · Cơ bản  
  `pages-xboard.js:15 · var FURN = { full: 'Đầy đủ', partial:`
- **Màn** · Cơ bản  
  `pages-xboard.js:15 · RN = { full: 'Đầy đủ', partial: 'Cơ bản', basic:`
- **Màn** · Trống  
  `pages-xboard.js:15 · y đủ', partial: 'Cơ bản', basic: 'Cơ bản', none:`
- **Màn** · Cho phép  
  `pages-xboard.js:16 · var PETS = { allowed:`
- **Màn** · Hỏi chủ  
  `pages-xboard.js:16 · var PETS = { allowed: 'Cho phép', ask:`
- **Màn** · Hỏi chủ  
  `pages-xboard.js:16 · allowed: 'Cho phép', ask: 'Hỏi chủ', negotiable:`
- **Màn** · Không  
  `pages-xboard.js:16 · : 'Hỏi chủ', negotiable: 'Hỏi chủ', not_allowed:`
- **Màn** · Cho phép  
  `pages-xboard.js:19 · function petText(v) { return v ===`
- **Màn** · Cho phép  
  `pages-xboard.js:19 · ction petText(v) { return v === 'Cho phép' ? TK(`
- **Màn** · Cho nuôi  
  `pages-xboard.js:19 · xt(v) { return v === 'Cho phép' ? TK('Cho phép',`
- **Màn** · Đề xuất nhận được  
  `pages-xboard.js:20 · ge v3-page v3-xb"><h1 class="sr-only">' + esc(T(`
- **Màn** · /tháng  
  `pages-xboard.js:34 · xb-price tn-num">' + esc(p) + '<small>' + esc(T(`
- **Màn** · Chưa có giá  
  `pages-xboard.js:34 · class="v3-xb-price v3-xb-price--none">' + esc(T(`
- **Màn** · Đề xuất nhận được  
  `pages-xboard.js:37 · te('/xbroker/board/:id', function () { return T(`
- **Màn** · Đã thuê  
  `pages-xboard.js:53 · if (it.rented) tag = UI.pill(T(`
- **Màn** · Đã xác nhận  
  `pages-xboard.js:54 · else if (it.confirmed) tag = UI.pill(T(`
- **Màn** · Trống ngay  
  `pages-xboard.js:55 · .availability.label && it.availability.label !==`
- **Màn** · Đã shortlist  
  `pages-xboard.js:58 · .id) + '" aria-label="' + esc(T(it.shortlisted ?`
- **Màn** · Chi tiết  
  `pages-xboard.js:59 · ill" data-detail="' + esc(it.id) + '">' + esc(T(`
- **Màn** · Hợp {score}  
  `pages-xboard.js:63 · re != null ? '<span class="v3-xb-fit">' + esc(T(`
- **Màn** · Môi giới {label}  
  `pages-xboard.js:68 · var sub = [T(`
- **Màn** · Môi giới  
  `pages-xboard.js:69 · return U3.row({ avatar: c.name || T(`
- **Màn** · Môi giới {label}  
  `pages-xboard.js:69 · ar: c.name || T('Môi giới'), label: c.name || T(`
- **Màn** · {listings} từ {agents}  
  `pages-xboard.js:74 · var line = c.proposed ? T(`
- **Màn** · {n} căn  
  `pages-xboard.js:74 · ed ? T('{listings} từ {agents}', { listings: TN(`
- **Màn** · {m} môi giới  
  `pages-xboard.js:74 · listings: TN('{n} căn', c.proposed), agents: TN(`
- **Màn** · đã mở liên hệ  
  `pages-xboard.js:74 · brokers, { m: c.brokers }) }) + ' · ' + T(open ?`
- **Màn** · liên hệ chưa mở  
  `pages-xboard.js:74 · okers }) }) + ' · ' + T(open ? 'đã mở liên hệ' :`
- **Màn** · 0 căn · chưa có môi giới nào gửi  
  `pages-xboard.js:74 · open ? 'đã mở liên hệ' : 'liên hệ chưa mở') : T(`
- **Màn** · còn {n} ngày  
  `pages-xboard.js:75 · var left = r.state === 'open' ? T(`
- **Màn** · đã hết hạn  
  `pages-xboard.js:75 ·  { n: r.days_left }) : T(r.state === 'expired' ?`
- **Màn** · đã đóng  
  `pages-xboard.js:75 · ft }) : T(r.state === 'expired' ? 'đã hết hạn' :`
- **Màn** · Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được.  
  `pages-xboard.js:76 · var note = open ? T(`
- **Màn** · Tên và số điện thoại môi giới chỉ hiện sau khi __ADDRESS__ xác nhận (số nhà không hiện). Căn đã xác nhận không rút lại được.  
  `pages-xboard.js:77 · : UI.addressText(`
- **Màn** · Yêu cầu đã hết 7 ngày, chỉ xem được.  
  `pages-xboard.js:78 · == 'open' ? '' : ' ' + T(r.state === 'expired' ?`
- **Màn** · Yêu cầu đã đóng, chỉ xem được.  
  `pages-xboard.js:78 · ired' ? 'Yêu cầu đã hết 7 ngày, chỉ xem được.' :`
- **Màn** · Khách  
  `pages-xboard.js:79 · ="v3-xb-head__l1"><b>' + esc(r.client_name || T(`
- **Màn** · Chưa ai đề xuất  
  `pages-xboard.js:85 · ems.length) return h + UI.emptyState('clock', T(`
- **Màn** · Em báo ngay khi có môi giới gửi căn cho yêu cầu này.  
  `pages-xboard.js:85 ·  UI.emptyState('clock', T('Chưa ai đề xuất'), T(`
- **Màn** · {n} căn đã xác nhận  
  `pages-xboard.js:88 · h += UI.sec(T(`
- **Màn** · {m} môi giới  
  `pages-xboard.js:88 · n đã xác nhận', { n: yes.length }) + ' · ' + TN(`
- **Màn** · Chưa xác nhận  
  `pages-xboard.js:90 · if (rest.length) h += UI.sec(T(`
- **Màn** · Căn được đề xuất · {n}  
  `pages-xboard.js:92 · h += UI.sec(T(`
- **Màn** · Đóng yêu cầu  
  `pages-xboard.js:95 · lass="tn-btn tn-btn--soft" data-close>' + esc(T(`
- **Màn** · Chọn ít nhất 2 căn để so sánh  
  `pages-xboard.js:104 · list.length < 2) return UI.emptyState('grid', T(`
- **Màn** · Quay lại và shortlist thêm căn. Xác nhận 1 căn vẫn được từ màn danh sách.  
  `pages-xboard.js:104 · e('grid', T('Chọn ít nhất 2 căn để so sánh'), T(`
- **Màn** · Quay lại  
  `pages-xboard.js:105 · ype="button" class="tn-btn" data-back>' + esc(T(`
- **Màn** · Giá  
  `pages-xboard.js:108 · var rows = crow('price', T(`
- **Màn** · /tháng  
  `pages-xboard.js:108 · ), it.price_vnd ? UI.fmtPrice(it.price_vnd) + T(`
- **Màn** · /tháng  
  `pages-xboard.js:108 · e_vnd) + T('/tháng') : (it.price ? it.price + T(`
- **Màn** · Hợp  
  `pages-xboard.js:108 · ('/tháng') : ''), cheap[it.id]) + crow('fit', T(`
- **Màn** · Diện tích  
  `pages-xboard.js:109 · crow('size', T(`
- **Màn** · Phòng  
  `pages-xboard.js:109 · 2 ? it.area_m2 + ' m²' : '') + crow('rooms', TK(`
- **Màn** · Số phòng  
  `pages-xboard.js:109 · rea_m2 + ' m²' : '') + crow('rooms', TK('Phòng',`
- **Màn** · Cọc  
  `pages-xboard.js:110 · crow('deposit', T(`
- **Màn** · {n} tháng  
  `pages-xboard.js:110 · osit', T('Cọc'), it.deposit_months != null ? TN(`
- **Màn** · Nội thất  
  `pages-xboard.js:110 · mber(it.deposit_months)) : '') + crow('furn', T(`
- **Màn** · Thú cưng  
  `pages-xboard.js:110 · ? T(FURN[it.furnishing]) : '') + crow('pets', T(`
- **Màn** · Trống  
  `pages-xboard.js:111 · crow('avail', TK(`
- **Màn** · Tình trạng trống  
  `pages-xboard.js:111 · crow('avail', TK('Trống',`
- **Màn** · Môi giới {label}  
  `pages-xboard.js:112 · le)) + '</b><small>' + I.user(14) + ' ' + esc(T(`
- **Màn** · Giá rẻ hơn và điểm hợp cao hơn được tô nhấn. Số nhà vẫn ẩn. Xác nhận sẽ mở liên hệ với môi giới của các căn này.  
  `pages-xboard.js:114 · "v3-xb-note">' + I.check(14) + '<span>' + esc(T(`
- **Màn** · Chi tiết  
  `pages-xboard.js:144 · UI.sheet(T(`
- **Màn** · Hoàn tác bỏ qua  
  `pages-xboard.js:149 · esc(T(item.skipped ?`
- **Màn** · Bỏ qua  
  `pages-xboard.js:149 · esc(T(item.skipped ? 'Hoàn tác bỏ qua' :`
- **Màn** · Bỏ shortlist  
  `pages-xboard.js:150 · esc(T(item.shortlisted ?`
- **Màn** · Xác nhận {n} căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được.  
  `pages-xboard.js:160 · PF.confirm(TN(`
- **Màn** · Đã mở liên hệ  
  `pages-xboard.js:164 ·  view = 'list'; PF.haptic.success(); UI.toast(T(`
- **Màn** · Đóng yêu cầu này? Các môi giới khác sẽ nhận một dòng thông báo.  
  `pages-xboard.js:169 · PF.confirm(T(`
- **Màn** · Đã đóng yêu cầu  
  `pages-xboard.js:172 · { busy = false; PF.haptic.success(); UI.toast(T(`
- **Màn** · đề xuất nhận được  
  `pages-xboard.js:177 · { what:`
- **Màn** · đề xuất nhận được  
  `pages-xboard.js:177 · , skeleton: skeleton(), errorHtml: U3.loadError(`
- **Màn** · Xác nhận {n} căn  
  `pages-xboard.js:196 · ew === 'compare') return n ? { main: { text: TN(`
- **Màn** · Quay lại  
  `pages-xboard.js:196 · ed: busy, loading: busy }, secondary: { text: T(`
- **Màn** · So sánh {n} căn  
  `pages-xboard.js:197 · if (n >= 2) return { main: { text: T(`
- **Màn** · Xác nhận {n} căn  
  `pages-xboard.js:197 · compare'; repaint(); } }, secondary: { text: TN(`
- **Màn** · Xác nhận {n} căn  
  `pages-xboard.js:198 · if (n === 1) return { main: { text: TN(`

### `webapp/static/v3/pages-xbroker.js` (153)

- **Màn** · Đã hết lượt thử trả lời yêu cầu. Cần gói {plan} để trả lời tiếp.  
  `pages-xbroker.js:25 · ? T(`
- **Màn** · Đã hết lượt thử trả lời yêu cầu. Cần gói cao hơn để trả lời tiếp.  
  `pages-xbroker.js:26 · : T(`
- **Màn** · Xem các gói  
  `pages-xbroker.js:27 · go="/profile/upgrade" class="v3-link">' + esc(T(`
- **Màn** · Còn {n} lượt thử trả lời yêu cầu.  
  `pages-xbroker.js:29 ·  class="tn-card v3-gap">' + UI.note('clock', TN(`
- **Màn** · Yêu cầu  
  `pages-xbroker.js:37 · in(' · ') || UI.reqText(clean(r.summary)) || TK(`
- **Màn** · Yêu cầu tìm căn  
  `pages-xbroker.js:37 · || UI.reqText(clean(r.summary)) || TK('Yêu cầu',`
- **Màn** · đến {price}  
  `pages-xbroker.js:38 · var price = r.budget_max ? T(`
- **Màn** · Gấp · còn {n} ngày  
  `pages-xbroker.js:39 · var l2 = T(urg ?`
- **Màn** · Từ môi giới khác · còn {n} ngày  
  `pages-xbroker.js:39 · var l2 = T(urg ? 'Gấp · còn {n} ngày' :`
- **Màn** · Đã gửi {n} căn  
  `pages-xbroker.js:40 · '<span class="tn-sent">' + I.check(14) + esc(TN(`
- **Màn** · {n} căn hợp  
  `pages-xbroker.js:40 · {n} căn', mine)) + '</span>' : '<span>' + esc(T(`
- **Màn** · {n}/{cap} căn đã đề xuất  
  `pages-xbroker.js:40 · , { n: fit })) + '</span>') + ' <span>' + esc(T(`
- **Màn** · Gấp · {seen}  
  `pages-xbroker.js:42 · if (mine && r.seen_label) l2 = urg ? T(`
- **Màn** · Phù hợp với danh mục cho thuê · {n}  
  `pages-xbroker.js:48 · if (fit.length) h += UI.sec(T(`
- **Màn** · Đã đề xuất · {n}  
  `pages-xbroker.js:49 · if (sent.length) h += UI.sec(T(`
- **Màn** · Xếp theo thời gian đăng. Tên và số điện thoại khách không hiện.  
  `pages-xbroker.js:50 · return h + '<div class="tn-fnote">' + esc(T(`
- **Màn** · Đã đóng  
  `pages-xbroker.js:55 · if (state === 'closed') side = UI.pill(T(`
- **Màn** · Hết hạn  
  `pages-xbroker.js:56 · else if (state === 'expired') side = UI.pill(T(`
- **Màn** · còn {n} ngày  
  `pages-xbroker.js:58 · side = '<span class="v3-dl__pr">' + esc(T(`
- **Màn** · {n} căn đề xuất  
  `pages-xbroker.js:59 · l3 = TN(`
- **Màn** · Khách  
  `pages-xbroker.js:63 · name: clean(r.client_name) || T(`
- **Màn** · Yêu cầu tìm căn  
  `pages-xbroker.js:64 · l2: UI.reqText(clean(r.summary)) || T(`
- **Màn** · Yêu cầu đang tìm  
  `pages-xbroker.js:70 · App.route('/xbroker', function () { return T(`
- **Màn** · Yêu cầu đang tìm  
  `pages-xbroker.js:71 · ctx.el.innerHTML = U3.page(T(`
- **Màn** · Yêu cầu liên môi giới  
  `pages-xbroker.js:72 · s="v3-seg" role="tablist" aria-label="' + esc(T(`
- **Màn** · Tôi gửi  
  `pages-xbroker.js:73 · ta-xb-tab="mine" aria-selected="true">' + esc(T(`
- **Màn** · Gửi tới tôi  
  `pages-xbroker.js:74 · -tab="incoming" aria-selected="false">' + esc(T(`
- **Màn** · yêu cầu đã gửi  
  `pages-xbroker.js:99 · what:`
- **Màn** · yêu cầu đã gửi  
  `pages-xbroker.js:99 · ientSkeleton(3, false), errorHtml: U3.loadError(`
- **Màn** · Chưa gửi yêu cầu nào  
  `pages-xbroker.js:101 · empty: UI.emptyState('link', T(`
- **Màn** · Mở một khách rồi bấm Đăng tìm liên môi giới để gửi yêu cầu.  
  `pages-xbroker.js:101 · emptyState('link', T('Chưa gửi yêu cầu nào'), T(`
- **Màn** · Chọn khách để đăng tìm  
  `pages-xbroker.js:102 · f('/clients') + '" data-go="/clients">' + esc(T(`
- **Màn** · Yêu cầu  
  `pages-xbroker.js:117 · U3.tile({ icon: 'link', acc: 'blue', label: T(`
- **Màn** · từ môi giới khác  
  `pages-xbroker.js:117 ·  label: T('Yêu cầu'), value: rs.length, hint: T(`
- **Màn** · Gấp  
  `pages-xbroker.js:118 · U3.tile({ icon: 'alert', acc: 'red', label: T(`
- **Màn** · cần trả lời sớm  
  `pages-xbroker.js:118 · abel: T('Gấp'), value: urgent, hint: urgent ? T(`
- **Màn** · không có yêu cầu gấp  
  `pages-xbroker.js:118 · urgent, hint: urgent ? T('cần trả lời sớm') : T(`
- **Màn** · Còn chỗ: {n}  
  `pages-xbroker.js:119 · '<div class="v3-count"><span>' + esc(T(`
- **Màn** · {n} yêu cầu  
  `pages-xbroker.js:121 · h += '<div class="v3-count"><span><b>' + esc(TN(`
- **Màn** · Chưa giữ được chỗ  
  `pages-xbroker.js:122 · t(20) + '<div class="tn-banner__t"><b>' + esc(T(`
- **Màn** · đến {price}  
  `pages-xbroker.js:126 · if (r.budget_max) bits.push(T(`
- **Màn** · Yêu cầu  
  `pages-xbroker.js:128 · ext(clean(r.summary)) || bits.join(' · ') || TK(`
- **Màn** · Yêu cầu tìm căn  
  `pages-xbroker.js:128 · r.summary)) || bits.join(' · ') || TK('Yêu cầu',`
- **Màn** · {n}/{max} môi giới đã trả lời  
  `pages-xbroker.js:129 · mmary && bits.length ? bits.join(' · ') : '', T(`
- **Màn** · Đã gửi căn  
  `pages-xbroker.js:130 · if (r.has_slot) sub.push(r.answered ? T(`
- **Màn** · Đang giữ chỗ  
  `pages-xbroker.js:130 · slot) sub.push(r.answered ? T('Đã gửi căn') : T(`
- **Màn** · còn {n} phút  
  `pages-xbroker.js:130 · hỗ') + (r.slot_minutes_left != null ? ' · ' + T(`
- **Màn** · Gấp  
  `pages-xbroker.js:131 · tle, l2: sub.join(' · '), side: urg ? UI.pill(T(`
- **Màn** · Giữ chỗ  
  `pages-xbroker.js:132 · tn--sm" data-hold="' + esc(r.id) + '">' + esc(T(`
- **Màn** · yêu cầu từ môi giới khác  
  `pages-xbroker.js:135 · what:`
- **Màn** · yêu cầu từ môi giới khác  
  `pages-xbroker.js:135 · lientSkeleton(4, true), errorHtml: U3.loadError(`
- **Màn** · Chưa có yêu cầu nào  
  `pages-xbroker.js:136 · empty: UI.emptyState('link', T(`
- **Màn** · Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật thông báo Khách khớp căn đang có.  
  `pages-xbroker.js:136 · .emptyState('link', T('Chưa có yêu cầu nào'), T(`
- **Màn** · Cài đặt thông báo  
  `pages-xbroker.js:137 · + '" data-go="/profile/notifications">' + esc(T(`
- **Màn** · Căn hộ  
  `pages-xbroker.js:155 · var PTYPE = { apartment:`
- **Màn** · Nhà phố  
  `pages-xbroker.js:155 ·  { apartment: 'Căn hộ', studio: 'Studio', house:`
- **Màn** · Biệt thự  
  `pages-xbroker.js:155 ·  hộ', studio: 'Studio', house: 'Nhà phố', villa:`
- **Màn** · Phòng trọ  
  `pages-xbroker.js:155 · dio', house: 'Nhà phố', villa: 'Biệt thự', room:`
- **Màn** · {lo} – {hi}/tháng  
  `pages-xbroker.js:164 · if (lo && hi) chips.push(T(`
- **Màn** · khoảng {price}  
  `pages-xbroker.js:165 · else if (hi) chips.push(c.budget_approx ? T(`
- **Màn** · /tháng  
  `pages-xbroker.js:165 · hoảng {price}', { price: UI.fmtPrice(hi) }) + T(`
- **Màn** · ≤ {price}/tháng  
  `pages-xbroker.js:165 · , { price: UI.fmtPrice(hi) }) + T('/tháng') : T(`
- **Màn** · ≥ {price}/tháng  
  `pages-xbroker.js:166 · else if (lo) chips.push(T(`
- **Màn** · Trừ {label}  
  `pages-xbroker.js:175 · if (label) chips.push(T(`
- **Màn** · số phòng ngủ  
  `pages-xbroker.js:181 · var CRIT = { bedrooms:`
- **Màn** · ngân sách  
  `pages-xbroker.js:181 · var CRIT = { bedrooms: 'số phòng ngủ', budget:`
- **Màn** · khu vực  
  `pages-xbroker.js:181 · : 'số phòng ngủ', budget: 'ngân sách', district:`
- **Màn** · loại nhà  
  `pages-xbroker.js:181 · 'ngân sách', district: 'khu vực', property_type:`
- **Màn** · loại nhà  
  `pages-xbroker.js:182 · ritLabel(k) { return k === 'property_type' ? TK(`
- **Màn** · loại nhà (tiêu chí cứng)  
  `pages-xbroker.js:182 ·  { return k === 'property_type' ? TK('loại nhà',`
- **Màn** · Mới  
  `pages-xbroker.js:183 · var FRESH_KEY = {`
- **Màn** · Cần cập nhật  
  `pages-xbroker.js:183 · var FRESH_KEY = { 'Mới': 'open',`
- **Màn** · Cũ  
  `pages-xbroker.js:183 · H_KEY = { 'Mới': 'open', 'Cần cập nhật': 'soon',`
- **Màn** · Rất cũ  
  `pages-xbroker.js:183 · ': 'open', 'Cần cập nhật': 'soon', 'Cũ': 'soon',`
- **Màn** · Quá cũ  
  `pages-xbroker.js:183 · p nhật': 'soon', 'Cũ': 'soon', 'Rất cũ': 'soon',`
- **Màn** · Mới  
  `pages-xbroker.js:187 · return UI.pill(l.freshness_label ===`
- **Màn** · Mới  
  `pages-xbroker.js:187 · return UI.pill(l.freshness_label === 'Mới' ? TK(`
- **Màn** · Tin còn mới  
  `pages-xbroker.js:187 ·  UI.pill(l.freshness_label === 'Mới' ? TK('Mới',`
- **Màn** · hôm nay  
  `pages-xbroker.js:188 · l ? ' <span class="tn-hint">' + esc(age < 1 ? T(`
- **Màn** · {n} ngày trước  
  `pages-xbroker.js:188 · ss="tn-hint">' + esc(age < 1 ? T('hôm nay') : T(`
- **Màn** · Quá cũ  
  `pages-xbroker.js:201 · )) + (l.freshness_label && l.freshness_label !==`
- **Màn** · Chọn {name}  
  `pages-xbroker.js:203 ·  ? 'true' : 'false') + '" aria-label="' + esc(T(`
- **Màn** · Chưa có giá  
  `pages-xbroker.js:206 · rice ? '' : ' is-none') + '">' + esc(price || T(`
- **Màn** · Đã gửi  
  `pages-xbroker.js:207 · (sent ? UI.pill(T(`
- **Màn** · Quá cũ  
  `pages-xbroker.js:207 · ck') : (isFinite(score) && l.freshness_label !==`
- **Màn** · Khớp {score}  
  `pages-xbroker.js:207 ·  !== 'Quá cũ' ? '<span class="v3-bd">' + esc(TK(`
- **Màn** · Hợp {score}  
  `pages-xbroker.js:207 ·  '<span class="v3-bd">' + esc(TK('Khớp {score}',`
- **Màn** · Đề xuất căn  
  `pages-xbroker.js:219 · 3-page v3-detail"><h1 class="sr-only">' + esc(T(`
- **Màn** · Yêu cầu đã đóng  
  `pages-xbroker.js:222 · var REFUSAL_TITLE = { closed:`
- **Màn** · Yêu cầu đã đóng  
  `pages-xbroker.js:222 · AL_TITLE = { closed: 'Yêu cầu đã đóng', expired:`
- **Màn** · Đã đủ môi giới  
  `pages-xbroker.js:222 ·  cầu đã đóng', expired: 'Yêu cầu đã đóng', full:`
- **Màn** · Đang trong lượt ưu tiên  
  `pages-xbroker.js:222 ·  đóng', full: 'Đã đủ môi giới', priority_window:`
- **Màn** · Tin chưa đủ điểm ưu tiên  
  `pages-xbroker.js:222 · ow: 'Đang trong lượt ưu tiên', priority_listing:`
- **Màn** · Còn nợ phí sàn  
  `pages-xbroker.js:222 · ority_listing: 'Tin chưa đủ điểm ưu tiên', debt:`
- **Màn** · Tạm khoá đề xuất  
  `pages-xbroker.js:222 · ủ điểm ưu tiên', debt: 'Còn nợ phí sàn', banned:`
- **Màn** · Tạm khoá đề xuất  
  `pages-xbroker.js:222 · ', banned: 'Tạm khoá đề xuất', propose_cooldown:`
- **Màn** · Cần xác nhận còn trống  
  `pages-xbroker.js:223 · availability_required:`
- **Màn** · Các căn đã thuê  
  `pages-xbroker.js:223 · _required: 'Cần xác nhận còn trống', all_rented:`
- **Màn** · Đủ 3 căn cho yêu cầu này  
  `pages-xbroker.js:223 · ống', all_rented: 'Các căn đã thuê', broker_cap:`
- **Màn** · Yêu cầu đã đủ căn  
  `pages-xbroker.js:223 · r_cap: 'Đủ 3 căn cho yêu cầu này', request_full:`
- **Màn** · Chưa giữ chỗ  
  `pages-xbroker.js:223 · ày', request_full: 'Yêu cầu đã đủ căn', no_slot:`
- **Màn** · Hết giờ giữ chỗ  
  `pages-xbroker.js:223 ·  đủ căn', no_slot: 'Chưa giữ chỗ', slot_expired:`
- **Màn** · Có căn quá cũ  
  `pages-xbroker.js:223 · iữ chỗ', slot_expired: 'Hết giờ giữ chỗ', stale:`
- **Màn** · Không có căn hợp lệ  
  `pages-xbroker.js:223 · ờ giữ chỗ', stale: 'Có căn quá cũ', no_eligible:`
- **Màn** · Chưa gửi được  
  `pages-xbroker.js:226 · __t"><b>' + esc(T(REFUSAL_TITLE[refusal.kind] ||`
- **Màn** · Xác nhận căn còn trống  
  `pages-xbroker.js:236 · data-confirm role="group" aria-label="' + esc(T(`
- **Màn** · Căn còn trống không ạ?  
  `pages-xbroker.js:236 · (T('Xác nhận căn còn trống')) + '"><b>' + esc(T(`
- **Màn** · Xác nhận từng căn trước khi gửi. Căn chọn Đã thuê sẽ chuyển sang Đã thuê và không gửi.  
  `pages-xbroker.js:237 · '<div class="tn-hint">' + esc(T(`
- **Màn** · /tháng  
  `pages-xbroker.js:240 · rice ? '<span class="tn-hint">' + esc(price + T(`
- **Màn** · Còn trống  
  `pages-xbroker.js:241 ·  'available' ? 'true' : 'false') + '">' + esc(T(`
- **Màn** · Đã thuê  
  `pages-xbroker.js:242 · === 'rented' ? 'true' : 'false') + '">' + esc(T(`
- **Màn** · Quay lại chọn căn  
  `pages-xbroker.js:243 · ss="tn-btn tn-btn--soft" data-av-back>' + esc(T(`
- **Màn** · Đã gửi {n} căn đề xuất  
  `pages-xbroker.js:285 · UI.toast(TN(`
- **Màn** · ; {n} căn đã chuyển Đã thuê  
  `pages-xbroker.js:285 · ull ? r.submitted_count : ids.length) + (rn ? T(`
- **Màn** · Gấp  
  `pages-xbroker.js:316 · if (urg) pills += UI.pill(T(`
- **Màn** · Yêu cầu đã đóng  
  `pages-xbroker.js:317 · if (rq.open === false) pills += UI.pill(T(`
- **Màn** · Hết giờ giữ chỗ  
  `pages-xbroker.js:318 · if (d.slot_expired) pills += UI.pill(T(`
- **Màn** · Còn {n} phút giữ chỗ  
  `pages-xbroker.js:319 · else if (minsLeft !== null) pills += UI.pill(T(`
- **Màn** · Đang giữ chỗ  
  `pages-xbroker.js:320 · has_slot && !d.slot_expired) pills += UI.pill(T(`
- **Màn** · Chưa giữ chỗ  
  `pages-xbroker.js:321 ·  !d.x2 && rq.open !== false) pills += UI.pill(T(`
- **Màn** · Còn {n} ngày  
  `pages-xbroker.js:322 · 2_info && rq.open !== false) pills += UI.pill(T(`
- **Màn** · Tạm khoá đến {date}  
  `pages-xbroker.js:323 · if (cd > now) pills += UI.pill(T(`
- **Màn** · căn khớp  
  `pages-xbroker.js:328 · s="tn-num">' + ls.length + '</b><span>' + esc(T(`
- **Màn** · đã chọn  
  `pages-xbroker.js:328 · ount>' + picked().length + '</b><span>' + esc(T(`
- **Màn** · căn đã đề xuất  
  `pages-xbroker.js:329 ·  + Number(d.x2_info.cap) + '</b><span>' + esc(T(`
- **Màn** · phút giữ chỗ  
  `pages-xbroker.js:329 · ss="tn-num">' + minsLeft + '</b><span>' + esc(T(`
- **Màn** · tối đa chọn  
  `pages-xbroker.js:329 ·  class="tn-num">' + maxN + '</b><span>' + esc(T(`
- **Màn** · Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này.  
  `pages-xbroker.js:331 · iv class="tn-card v3-gap">' + UI.note('lock', T(`
- **Màn** · Đã gửi {n} căn đề xuất cho yêu cầu này. Đổi lựa chọn rồi gửi lại sẽ thay danh sách đã gửi.  
  `pages-xbroker.js:333 · d v3-gap" role="status">' + UI.note('check', TN(`
- **Màn** · Nhả chỗ đã giữ  
  `pages-xbroker.js:334 · ger tn-btn--wide v3-gap" data-release>' + esc(T(`
- **Màn** · __ADDRESS__ chưa có căn nào khớp  
  `pages-xbroker.js:336 · h += UI.emptyState('building', UI.addressText(`
- **Màn** · Thêm căn mới phù hợp yêu cầu này, rồi quay lại để đề xuất.  
  `pages-xbroker.js:336 · ressText('__ADDRESS__ chưa có căn nào khớp'), T(`
- **Màn** · Thêm căn mới  
  `pages-xbroker.js:337 · gs/new') + '" data-go="/listings/new">' + esc(T(`
- **Màn** · {n} căn khớp  
  `pages-xbroker.js:339 · h += '<div class="v3-count"><span><b>' + esc(TN(`
- **Màn** · Chọn tối đa {n} căn  
  `pages-xbroker.js:339 ·  + '</b></span><span class="tn-hint">' + esc(TN(`
- **Màn** · Hiện 30 căn khớp nhất trong {n} căn.  
  `pages-xbroker.js:341 · gth > 30) h += '<div class="tn-fnote">' + esc(T(`
- **Màn** · Đã ghi: __ADDRESS__ không có căn hợp khách này. Lần này không tính là bỏ lỡ khách.  
  `pages-xbroker.js:345 · ta-declined>' + UI.note('check', UI.addressText(`
- **Màn** · Không có căn hợp  
  `pages-xbroker.js:346 · oft tn-btn--wide v3-gap" data-decline>' + esc(T(`
- **Màn** · Đã ẩn các căn không khớp tiêu chí cứng: {list}.  
  `pages-xbroker.js:349 · if (hard.length) notes.push(T(`
- **Màn** · {n} căn không còn trống bị ẩn.  
  `pages-xbroker.js:351 · if (off > 0) notes.push(TN(`
- **Màn** · {n} căn quá cũ (trên 60 ngày) bị ẩn.  
  `pages-xbroker.js:352 · if (Number(d.stale_count) > 0) notes.push(TN(`
- **Màn** · đề xuất căn  
  `pages-xbroker.js:355 · }, { what:`
- **Màn** · Chưa thể đề xuất căn  
  `pages-xbroker.js:360 ·  U3.fix(UI.msg('alert', T(REFUSAL_TITLE[kind] ||`
- **Màn** · đề xuất căn  
  `pages-xbroker.js:362 · return U3.fix(UI.errorState(e,`
- **Màn** · Chỉ chọn tối đa {n} căn  
  `pages-xbroker.js:376 · ength >= maxN) { PF.haptic.error(); UI.toast(TN(`
- **Màn** · Đã ghi  
  `pages-xbroker.js:384 · uccess(); UI.toast(UI.sv(r.text_vi || '') || TK(`
- **Màn** · Đã ghi nhận  
  `pages-xbroker.js:384 ·  UI.toast(UI.sv(r.text_vi || '') || TK('Đã ghi',`
- **Màn** · Nhả chỗ đã giữ cho môi giới khác?  
  `pages-xbroker.js:391 · PF.confirm(T(`
- **Màn** · Đã nhả chỗ đã giữ  
  `pages-xbroker.js:397 ·  (r.released) { PF.haptic.success(); UI.toast(T(`
- **Màn** · Chỗ này không nhả được nữa  
  `pages-xbroker.js:398 · else { PF.haptic.error(); UI.toast(T(`
- **Màn** · Gửi đề xuất  
  `pages-xbroker.js:412 · f (isX2 && confirming) return { main: { text: T(`
- **Màn** · Đã gửi {n} căn  
  `pages-xbroker.js:414 · return { main: { text: same ? TN(`
- **Màn** · Gửi {n} căn đề xuất  
  `pages-xbroker.js:414 · in: { text: same ? TN('Đã gửi {n} căn', n) : TN(`

### `webapp/api.py` (25)

- **Máy chủ** · Số của {broker_pronoun(detail_broker_id)}  
  `api.py:255`
- **Máy chủ** · Thiếu câu trả lời.  
  `api.py:569 · khoá «error_vi»`
- **Máy chủ** · Câu trả lời không hợp lệ.  
  `api.py:575 · khoá «error_vi»`
- **Máy chủ** · Không thấy căn cũ này nữa ạ.  
  `api.py:829 · khoá «error_vi»`
- **Máy chủ** · Căn này có vẻ giống một căn đã đăng. {pronoun} xem căn cũ, hoặc bấm Vẫn tạo mới nếu đây là căn khác.  
  `api.py:867 · khoá «error_vi»`
- **Máy chủ** · Bài này {pn.capitalize()} đã đăng thành căn {candidate['name']} rồi. Căn còn trống không {pn}?  
  `api.py:889 · khoá «error_vi»`
- **Máy chủ** · Dữ liệu đối chiếu không hợp lệ, {broker_pronoun(broker_id)} thử lại nhé.  
  `api.py:978 · khoá «error_vi»`
- **Máy chủ** · Căn đã được sửa ở nơi khác, {broker_pronoun(broker_id)} tải lại giúp em nhé.  
  `api.py:994 · khoá «error_vi»`
- **Máy chủ** · Trạng thái không hợp lệ.  
  `api.py:1265 · khoá «error_vi»`
- **Máy chủ** · Đã chuyển sang «Đã thuê».  
  `api.py:1269 · khoá «message_vi»`
- **Máy chủ** · Nút này đã bỏ. Dùng nút Viết lại từ tin gốc ở ô Mô tả.  
  `api.py:1463 · khoá «error_vi»`
- **Máy chủ** · Căn chưa có tiêu đề  
  `api.py:1546 · item['title']`
- **Máy chủ** · Chế độ chia sẻ không hợp lệ.  
  `api.py:1683 · khoá «reason»`
- **Máy chủ** · Liên hệ để biết giá  
  `api.py:1838 · price`
- **Máy chủ** · Mở căn  
  `api.py:1845 · khoá «text»`
- **Máy chủ** · Lần gửi này không dùng hộp chia sẻ Telegram.  
  `api.py:1876 · khoá «error_vi»`
- **Máy chủ** · Quá cũ (>60 ngày)  
  `api.py:2106 · khoá «label»`
- **Máy chủ** · Yêu cầu này không gửi cho {broker_pronoun(broker_id)}.  
  `api.py:2136 · khoá «error_vi»`
- **Máy chủ** · Nâng gói Premium  
  `api.py:2231 · khoá «upgrade_text»`
- **Máy chủ** · Không có tin nào đạt tiêu chí cứng của lead.  
  `api.py:2297 · khoá «error_vi»`
- **Máy chủ** · Các căn này đã chuyển sang Đã thuê nên chưa gửi được ạ.  
  `api.py:2317 · khoá «error_vi»`
- **Máy chủ** · Đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé.  
  `api.py:2344 · khoá «error_vi»`
- **Máy chủ** · Đã dùng hết 3 lượt thử liên môi giới. Nâng gói Premium để trả lời tiếp nhé.  
  `api.py:2349 · khoá «error_vi»`
- **Máy chủ** · Văn bản pháp lý không hợp lệ.  
  `api.py:2671 · khoá «error_vi»`
- **Máy chủ** · Điều khoản vừa được cập nhật, {broker_pronoun(broker_id)} mở lại để đọc bản mới.  
  `api.py:2710 · khoá «error_vi»`

### `webapp/api_canxem.py` (2)

- **Máy chủ** · Chọn ít nhất một loại căn ạ.  
  `api_canxem.py:61 · khoá «error_vi»`
- **Máy chủ** · Chọn căn hoặc bài để ghép trước ạ.  
  `api_canxem.py:74 · khoá «error_vi»`

### `webapp/api_clients_deals.py` (9)

- **Máy chủ** · Nhập tiền nhà mỗi tháng để tính phí giới thiệu.  
  `api_clients_deals.py:31 · RENT_REQUIRED_VI`
- **Máy chủ** · Nội dung này có vẻ là nhu cầu tìm thuê nhà.  
  `api_clients_deals.py:70`
- **Máy chủ** · Nội dung này không giống một bài cho thuê.  
  `api_clients_deals.py:72`
- **Máy chủ** · Khách thuê  
  `api_clients_deals.py:770`
- **Máy chủ** · Trang giới thiệu căn  
  `api_clients_deals.py:771`
- **Máy chủ** · ✓ Đã ghi: {deal_outcome.OUTCOME_DONE_VI.get(outcome, str(outcome))}  
  `api_clients_deals.py:1503 · text`
- **Máy chủ** · ✓ Khách không đến  
  `api_clients_deals.py:1505 · text`
- **Máy chủ** · Buổi này đã có căn ghi kết quả nên không ghi khách không đến được.  
  `api_clients_deals.py:1526 · khoá «error_vi»`
- **Máy chủ** · Căn đã xem  
  `api_clients_deals.py:1556 · khoá «title»`

### `webapp/api_market.py` (20)

- **Máy chủ** · Sơn Trà  
  `api_market.py:21 · DISTRICTS`
- **Máy chủ** · Ngũ Hành Sơn  
  `api_market.py:21 · DISTRICTS`
- **Máy chủ** · Hải Châu  
  `api_market.py:21 · DISTRICTS`
- **Máy chủ** · Thanh Khê  
  `api_market.py:21 · DISTRICTS`
- **Máy chủ** · Cẩm Lệ  
  `api_market.py:21 · DISTRICTS`
- **Máy chủ** · Liên Chiểu  
  `api_market.py:21 · DISTRICTS`
- **Máy chủ** · Tất cả  
  `api_market.py:21 · DISTRICTS`
- **Máy chủ** · Sơn Trà  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Ngũ Hành Sơn  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Hải Châu  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Thanh Khê  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Cẩm Lệ  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Liên Chiểu  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Hoà Vang  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Hội An  
  `api_market.py:23 · ALL_DISTRICTS`
- **Máy chủ** · Sơn Trà  
  `api_market.py:280`
- **Máy chủ** · Số thị trường chưa về.  
  `api_market.py:329 · khoá «error_vi»`
- **Máy chủ** · Quận không hợp lệ.  
  `api_market.py:338 · khoá «error_vi»`
- **Máy chủ** · Số phòng ngủ không hợp lệ.  
  `api_market.py:343 · khoá «error_vi»`
- **Máy chủ** · Thẻ không hợp lệ.  
  `api_market.py:358 · khoá «error_vi»`

### `webapp/api_support.py` (6)

- **Máy chủ** · Không thấy yêu cầu này.  
  `api_support.py:42 · khoá «error_vi»`
- **Máy chủ** · Không thấy yêu cầu này.  
  `api_support.py:64 · khoá «error_vi»`
- **Máy chủ** · Cần đăng nhập bằng Telegram.  
  `api_support.py:70 · khoá «error_vi»`
- **Máy chủ** · Trang này chỉ dành cho quản trị.  
  `api_support.py:72 · khoá «error_vi»`
- **Máy chủ** · Không thấy yêu cầu này.  
  `api_support.py:94 · khoá «error_vi»`
- **Máy chủ** · Không thấy yêu cầu này.  
  `api_support.py:113 · khoá «error_vi»`

### `webapp/api_templates.py` (3)

- **Máy chủ** · Giá trị phải là chữ.  
  `api_templates.py:90`
- **Máy chủ** · Trường này không được hỗ trợ.  
  `api_templates.py:139`
- **Máy chủ** · Trường này không được hỗ trợ.  
  `api_templates.py:161`

### `webapp/broker_text.py` (5)

- **Máy chủ** · đ/person/month  
  `broker_text.py:477 · khoá «đ/người/tháng»`
- **Máy chủ** · e.g. The Royal Sông Hàn  
  `broker_text.py:1407 · khoá «Ví dụ The Royal Sông Hàn»`
- **Máy chủ** · Ghi hoa hồng  
  `broker_text.py:1749`
- **Máy chủ** · Ghi nhận hoa hồng  
  `broker_text.py:1749`
- **Máy chủ** · Type @botname and keywords: 2pn sơn trà  
  `broker_text.py:2195 · khoá «Gõ @tênbot và từ khóa: 2pn sơn trà»`

## Người thuê · mini app


### `webapp/static/v3/pages-r3-me.js` (1)

- **Màn** · Tiếng Việt  
  `pages-r3-me.js:11 · var LANGUAGE_NAMES = { vi:`

### `webapp/static/v3/pages-schedule3.js` (11)

- **Màn** · Đóng  
  `pages-schedule3.js:27 · return { title: title, close: lang === 'vi' ?`
- **Màn** · Tháng trước  
  `pages-schedule3.js:27 · = 'vi' ? 'Đóng' : 'Close', prev: lang === 'vi' ?`
- **Màn** · Tháng sau  
  `pages-schedule3.js:27 · trước' : 'Previous month', next: lang === 'vi' ?`
- **Màn** · Hôm nay  
  `pages-schedule3.js:27 · háng sau' : 'Next month', today: lang === 'vi' ?`
- **Màn** · Thứ 2  
  `pages-schedule3.js:63 · label = { Mon:`
- **Màn** · Thứ 3  
  `pages-schedule3.js:63 · label = { Mon: 'Thứ 2', Tue:`
- **Màn** · Thứ 4  
  `pages-schedule3.js:63 · label = { Mon: 'Thứ 2', Tue: 'Thứ 3', Wed:`
- **Màn** · Thứ 5  
  `pages-schedule3.js:63 · { Mon: 'Thứ 2', Tue: 'Thứ 3', Wed: 'Thứ 4', Thu:`
- **Màn** · Thứ 6  
  `pages-schedule3.js:63 · , Tue: 'Thứ 3', Wed: 'Thứ 4', Thu: 'Thứ 5', Fri:`
- **Màn** · Thứ 7  
  `pages-schedule3.js:63 · , Wed: 'Thứ 4', Thu: 'Thứ 5', Fri: 'Thứ 6', Sat:`
- **Màn** · Chủ nhật  
  `pages-schedule3.js:63 · , Thu: 'Thứ 5', Fri: 'Thứ 6', Sat: 'Thứ 7', Sun:`

### `renter/renter_text.py` (304)

- **Bảng câu** · Sửa nhu cầu thuê  
  `renter_text.py:282 · khoá «edit_title» · bộ khoá gửi app`
- **Bảng câu** · Đang tải nhu cầu…  
  `renter_text.py:285 · khoá «edit_loading» · bộ khoá gửi app`
- **Bảng câu** · Không thể mở nhu cầu này.  
  `renter_text.py:285 · khoá «edit_empty» · bộ khoá gửi app`
- **Bảng câu** · Mạng đang gián đoạn. Vui lòng thử lại.  
  `renter_text.py:286 · khoá «edit_error_network» · bộ khoá gửi app`
- **Bảng câu** · Phiên đã hết hạn. Hãy mở lại ứng dụng nhỏ từ bot.  
  `renter_text.py:287 · khoá «edit_session_expired» · bộ khoá gửi app`
- **Bảng câu** · Khu vực  
  `renter_text.py:296 · khoá «edit_field_areas» · pages-r3-request.js`
- **Bảng câu** · Thử lại  
  `renter_text.py:309 · khoá «edit_retry» · bộ khoá gửi app`
- **Bảng câu** · So sánh đề xuất  
  `renter_text.py:545 · khoá «offer_title» · bộ khoá gửi app`
- **Bảng câu** · Đang tải đề xuất…  
  `renter_text.py:546 · khoá «offer_loading» · bộ khoá gửi app`
- **Bảng câu** · Chưa có đề xuất nào. Mở lại màn này sau nhé.  
  `renter_text.py:546 · khoá «offer_empty» · bộ khoá gửi app`
- **Bảng câu** · Mạng đang gián đoạn. Vui lòng thử lại.  
  `renter_text.py:547 · khoá «offer_error_network» · bộ khoá gửi app`
- **Bảng câu** · Phiên đã hết hạn. Hãy mở lại ứng dụng nhỏ từ bot.  
  `renter_text.py:548 · khoá «offer_session_expired» · bộ khoá gửi app`
- **Bảng câu** · Thử lại  
  `renter_text.py:549 · khoá «offer_retry» · bộ khoá gửi app`
- **Bảng câu** · — căn của — môi giới  
  `renter_text.py:681 · khoá «schedule_summary» · bộ khoá gửi app`
- **Bảng câu** · — căn  
  `renter_text.py:682 · khoá «schedule_home_one» · bộ khoá gửi app`
- **Bảng câu** · — căn  
  `renter_text.py:683 · khoá «schedule_home_many» · bộ khoá gửi app`
- **Bảng câu** · — môi giới  
  `renter_text.py:683 · khoá «schedule_broker_one» · bộ khoá gửi app`
- **Bảng câu** · — môi giới  
  `renter_text.py:683 · khoá «schedule_broker_many» · bộ khoá gửi app`
- **Bảng câu** · Xác nhận —  
  `renter_text.py:692 · khoá «pick_confirm» · bộ khoá gửi app`
- **Bảng câu** · Zalo  
  `renter_text.py:697 · khoá «channel_zalo» · bộ khoá gửi app`
- **Bảng câu** · WhatsApp  
  `renter_text.py:697 · khoá «channel_whatsapp» · bộ khoá gửi app`
- **Bảng câu** · Telegram  
  `renter_text.py:697 · khoá «channel_telegram» · bộ khoá gửi app`
- **Bảng câu** · Còn — giờ  
  `renter_text.py:700 · khoá «pick_available_count» · bộ khoá gửi app`
- **Bảng câu** · Nhận lúc —  
  `renter_text.py:704 · khoá «contacts_received» · bộ khoá gửi app`
- **Bảng câu** · mở lại lần —  
  `renter_text.py:709 · khoá «contacts_reopened» · bộ khoá gửi app`
- **Bảng câu** · Đặt lịch xem — căn  
  `renter_text.py:718 · khoá «btn_schedule_n» · bộ khoá gửi app`
- **Bảng câu** · Chưa chọn căn nào.  
  `renter_text.py:718 · khoá «schedule_empty» · bộ khoá gửi app`
- **Bảng câu** · Về màn so sánh  
  `renter_text.py:719 · khoá «schedule_back» · bộ khoá gửi app`
- **Bảng câu** · Yêu cầu đã khóa.  
  `renter_text.py:719 · khoá «schedule_locked» · bộ khoá gửi app`
- **Bảng câu** · Bạn rảnh lúc nào?  
  `renter_text.py:720 · khoá «schedule_title» · bộ khoá gửi app`
- **Bảng câu** · Liên hệ  
  `renter_text.py:723 · khoá «schedule_contact» · bộ khoá gửi app`
- **Bảng câu** · Mở giờ  
  `renter_text.py:723 · khoá «schedule_open_hours» · bộ khoá gửi app`
- **Bảng câu** · Đang tải…  
  `renter_text.py:723 · khoá «schedule_loading» · bộ khoá gửi app`
- **Bảng câu** · Phiên đã hết.  
  `renter_text.py:724 · khoá «schedule_session» · bộ khoá gửi app`
- **Bảng câu** · Không tải được.  
  `renter_text.py:724 · khoá «schedule_error» · bộ khoá gửi app`
- **Bảng câu** · lịch xem  
  `renter_text.py:724 · khoá «schedule_error_context» · bộ khoá gửi app`
- **Bảng câu** · Thử lại  
  `renter_text.py:724 · khoá «schedule_retry» · bộ khoá gửi app`
- **Bảng câu** · Gửi lịch rảnh  
  `renter_text.py:725 · khoá «schedule_send» · bộ khoá gửi app`
- **Bảng câu** · Liên hệ  
  `renter_text.py:725 · khoá «schedule_contact_placeholder» · bộ khoá gửi app`
- **Bảng câu** · Dùng số Telegram  
  `renter_text.py:726 · khoá «schedule_share_phone» · bộ khoá gửi app`
- **Bảng câu** · Sáng  
  `renter_text.py:726 · khoá «schedule_band_morning» · bộ khoá gửi app`
- **Bảng câu** · Chiều  
  `renter_text.py:727 · khoá «schedule_band_afternoon» · bộ khoá gửi app`
- **Bảng câu** · Tối  
  `renter_text.py:727 · khoá «schedule_band_evening» · bộ khoá gửi app`
- **Bảng câu** · Không còn giờ chọn được.  
  `renter_text.py:728 · khoá «pick_empty» · bộ khoá gửi app`
- **Bảng câu** · Khách muốn xem — căn của bạn  
  `renter_text.py:728 · khoá «pick_title» · bộ khoá gửi app`
- **Bảng câu** · Đang tải…  
  `renter_text.py:729 · khoá «pick_loading» · bộ khoá gửi app`
- **Bảng câu** · Phiên đã hết.  
  `renter_text.py:729 · khoá «pick_session» · bộ khoá gửi app`
- **Bảng câu** · Không tìm thấy.  
  `renter_text.py:729 · khoá «pick_not_found» · bộ khoá gửi app`
- **Bảng câu** · Thử lại  
  `renter_text.py:730 · khoá «pick_retry» · bộ khoá gửi app`
- **Bảng câu** · Từ chối  
  `renter_text.py:730 · khoá «pick_decline» · bộ khoá gửi app`
- **Bảng câu** · Từ chối lịch xem này?  
  `renter_text.py:730 · khoá «pick_decline_confirm» · bộ khoá gửi app`
- **Bảng câu** · Chọn tất cả giờ phù hợp. Môi giới sẽ xác nhận một giờ.  
  `renter_text.py:732 · khoá «schedule_subtitle» · bộ khoá gửi app`
- **Bảng câu** · Hôm nay  
  `renter_text.py:732 · khoá «schedule_today» · bộ khoá gửi app`
- **Bảng câu** · giờ đã chọn  
  `renter_text.py:733 · khoá «schedule_hours_picked» · bộ khoá gửi app`
- **Bảng câu** · Đã chọn  
  `renter_text.py:733 · khoá «schedule_legend_selected» · bộ khoá gửi app`
- **Bảng câu** · Đã chọn một phần  
  `renter_text.py:733 · khoá «schedule_legend_partial» · bộ khoá gửi app`
- **Bảng câu** · Không thể chọn  
  `renter_text.py:733 · khoá «schedule_legend_locked» · bộ khoá gửi app`
- **Bảng câu** · Môi giới chỉ nhận liên hệ này sau khi lịch xem được xác nhận.  
  `renter_text.py:734 · khoá «schedule_contact_note» · bộ khoá gửi app`
- **Bảng câu** · Sẽ dùng liên hệ — từ tài khoản Telegram.  
  `renter_text.py:735 · khoá «schedule_telegram_account» · bộ khoá gửi app`
- **Bảng câu** · Số điện thoại  
  `renter_text.py:736 · khoá «channel_phone» · bộ khoá gửi app`
- **Bảng câu** · Chọn một giờ rảnh của khách thuê.  
  `renter_text.py:737 · khoá «pick_subtitle» · bộ khoá gửi app`
- **Bảng câu** · Căn sẽ xem  
  `renter_text.py:737 · khoá «pick_homes_section» · bộ khoá gửi app`
- **Bảng câu** · Thông tin liên hệ của khách được giữ kín đến khi xác nhận giờ xem.  
  `renter_text.py:738 · khoá «pick_privacy_note» · bộ khoá gửi app`
- **Bảng câu** · Giờ rảnh  
  `renter_text.py:738 · khoá «pick_times_section» · bộ khoá gửi app`
- **Bảng câu** · Đã chọn  
  `renter_text.py:739 · khoá «pick_legend_selected» · bộ khoá gửi app`
- **Bảng câu** · Không thể chọn  
  `renter_text.py:739 · khoá «pick_legend_busy» · bộ khoá gửi app`
- **Bảng câu** · Ảnh căn hộ  
  `renter_text.py:740 · khoá «pick_photo_alt» · bộ khoá gửi app`
- **Bảng câu** · Ai có số của bạn  
  `renter_text.py:741 · khoá «contacts_title» · bộ khoá gửi app`
- **Bảng câu** · Ai đã nhận liên hệ  
  `renter_text.py:741 · khoá «contacts_head» · bộ khoá gửi app`
- **Bảng câu** · môi giới đã nhận liên hệ  
  `renter_text.py:742 · khoá «contacts_count» · bộ khoá gửi app`
- **Bảng câu** · Số điện thoại — · mở khi môi giới chốt giờ  
  `renter_text.py:742 · khoá «contacts_phone_note» · bộ khoá gửi app`
- **Bảng câu** · Mới nhất trước  
  `renter_text.py:743 · khoá «contacts_newest» · bộ khoá gửi app`
- **Bảng câu** · Lịch còn hiệu lực  
  `renter_text.py:745 · khoá «contacts_active» · bộ khoá gửi app`
- **Bảng câu** · Chờ chốt giờ mới · chưa gửi số  
  `renter_text.py:745 · khoá «contacts_pending» · bộ khoá gửi app`
- **Bảng câu** · Lịch đã hủy  
  `renter_text.py:746 · khoá «contacts_cancelled» · bộ khoá gửi app`
- **Bảng câu** · Đã xem  
  `renter_text.py:746 · khoá «contacts_viewed» · bộ khoá gửi app`
- **Bảng câu** · Đã qua giờ hẹn  
  `renter_text.py:747 · khoá «contacts_past» · bộ khoá gửi app`
- **Bảng câu** · Nhu cầu đã đóng  
  `renter_text.py:747 · khoá «contacts_closed» · bộ khoá gửi app`
- **Bảng câu** · Chưa ai có số của bạn  
  `renter_text.py:750 · khoá «contacts_empty_title» · bộ khoá gửi app`
- **Bảng câu** · Môi giới chỉ thấy liên hệ sau khi chốt giờ xem nhà với bạn. Khi có, tên và thời điểm hiện ở đây.  
  `renter_text.py:750 · khoá «contacts_empty_body» · bộ khoá gửi app`
- **Bảng câu** · Không tải được danh sách  
  `renter_text.py:751 · khoá «contacts_error_title» · bộ khoá gửi app`
- **Bảng câu** · Kiểm tra mạng rồi thử lại. Liên hệ của bạn không bị ảnh hưởng.  
  `renter_text.py:751 · khoá «contacts_error_body» · bộ khoá gửi app`
- **Bảng câu** · Thử lại  
  `renter_text.py:752 · khoá «contacts_retry» · bộ khoá gửi app`
- **Bảng câu** · Phiên đã hết hạn  
  `renter_text.py:752 · khoá «contacts_session_title» · bộ khoá gửi app`
- **Bảng câu** · Đóng rồi mở lại từ bot để xem danh sách.  
  `renter_text.py:752 · khoá «contacts_session_body» · bộ khoá gửi app`
- **Bảng câu** · Đóng  
  `renter_text.py:753 · khoá «contacts_close» · bộ khoá gửi app`
- **Bảng câu** · Ai có số của bạn  
  `renter_text.py:753 · khoá «contacts_link» · bộ khoá gửi app`
- **Bảng câu** · Ai có số của bạn  
  `renter_text.py:753 · khoá «btn_contacts» · bộ khoá gửi app`
- **Bảng câu** · Căn bạn đã ưng  
  `renter_text.py:874 · khoá «keep_title» · bộ khoá gửi app`
- **Bảng câu** · đã gỡ số  
  `renter_text.py:879 · khoá «contacts_kept» · bộ khoá gửi app`
- **Bảng câu** · Môi giới chỉ giữ số của bạn khi còn lịch xem đã chốt. Hủy lịch là số được gỡ. Danh sách này chỉ để xem.  
  `renter_text.py:880 · khoá «contacts_hint» · bộ khoá gửi app`
- **Bảng câu** · Môi giới này không còn số của bạn  
  `renter_text.py:882 · khoá «contacts_removed» · bộ khoá gửi app`
- **Bảng câu** · Nhu cầu đã kết thúc: không môi giới nào còn giữ số của bạn. Danh sách giữ lại để tra cứu.  
  `renter_text.py:883 · khoá «contacts_ended» · bộ khoá gửi app`
- **Bảng câu** · Nhu cầu của bạn đã kết thúc. Bạn có muốn giữ danh sách căn đã ưng để xem lại sau không?  
  `renter_text.py:884 · khoá «keep_ask» · bộ khoá gửi app`
- **Bảng câu** · Giữ danh sách  
  `renter_text.py:885 · khoá «keep_yes» · bộ khoá gửi app`
- **Bảng câu** · Không giữ  
  `renter_text.py:885 · khoá «keep_no» · bộ khoá gửi app`
- **Bảng câu** · đã cho thuê  
  `renter_text.py:886 · khoá «keep_gone» · bộ khoá gửi app`
- **Bảng câu** · Không có căn nào được giữ  
  `renter_text.py:886 · khoá «keep_empty» · bộ khoá gửi app`
- **Bảng câu** · Chào bạn 👋 Có — căn mới hợp nhu cầu của bạn. Bấm <b>So sánh đề xuất</b> để xem.  
  `renter_text.py:986 · khoá «notice_proposals» · bộ khoá gửi app`
- **Bảng câu** · Bạn có căn đề xuất từ hôm qua mà chưa lưu căn nào. Ưng căn nào bạn bấm lưu rồi chọn giờ rảnh; chưa ưng thì sửa nhu cầu để mình tìm sát hơn.  
  `renter_text.py:987 · khoá «notice_nudge» · bộ khoá gửi app`
- **Bảng câu** · Hiện chưa có đề xuất căn mới.  
  `renter_text.py:997 · khoá «notice_no_offer» · bộ khoá gửi app`
- **Bảng câu** · Yêu cầu thuê nhà của bạn đã hết hạn sau 7 ngày. Bạn vẫn đang tìm nhà? Bấm <b>Tạo yêu cầu mới</b>, mình tìm tiếp ngay.  
  `renter_text.py:998 · khoá «notice_expired» · bộ khoá gửi app`
- **Bảng câu** · Lịch xem đã được chốt: —  
  `renter_text.py:998 · khoá «notice_booked» · bộ khoá gửi app`
- **Bảng câu** · Một môi giới chưa trả lời yêu cầu xem nhà của bạn sau 24 giờ. Mình vẫn chờ thêm; tới 48 giờ mà chưa có tin thì yêu cầu này hết hạn. Bạn có thể gửi giờ rảnh cho môi giới khác ngay trong <b>So sánh đề xuất</b>.  
  `renter_text.py:999 · khoá «notice_broker_silent» · bộ khoá gửi app`
- **Bảng câu** · Các giờ rảnh bạn gửi đã quá sát (môi giới cần ít nhất 4 tiếng để xác nhận) nên chưa dùng được. Bạn chọn giúp mình giờ mới nhé.  
  `renter_text.py:999 · khoá «notice_slots_gone» · bộ khoá gửi app`
- **Bảng câu** · Lịch xem đã chuyển sang —.  
  `renter_text.py:1000 · khoá «notice_viewing_changed» · bộ khoá gửi app`
- **Bảng câu** · Lịch xem lúc — đã bị hủy. Bạn bấm <b>Đặt lịch khác</b> để chọn giờ mới, mình sẽ gửi lại cho môi giới.  
  `renter_text.py:1000 · khoá «notice_viewing_cancelled» · bộ khoá gửi app`
- **Bảng câu** · Đặt lịch khác  
  `renter_text.py:1000 · khoá «schedule_book_other» · bộ khoá gửi app`
- **Bảng câu** · Yêu cầu xem nhà này đã đóng.  
  `renter_text.py:1001 · khoá «pick_closed» · bộ khoá gửi app`
- **Bảng câu** · Không thể xác nhận. Vui lòng thử lại.  
  `renter_text.py:1001 · khoá «pick_error_confirm» · bộ khoá gửi app`
- **Bảng câu** · Không thể từ chối. Vui lòng thử lại.  
  `renter_text.py:1001 · khoá «pick_error_decline» · bộ khoá gửi app`
- **Bảng câu** · Hãy nhập liên hệ hợp lệ.  
  `renter_text.py:1002 · khoá «schedule_error_contact» · bộ khoá gửi app`
- **Bảng câu** · Không còn môi giới đã chọn nào khả dụng.  
  `renter_text.py:1002 · khoá «schedule_error_no_broker» · bộ khoá gửi app`
- **Bảng câu** · Không thể gửi giờ rảnh. Vui lòng thử lại.  
  `renter_text.py:1002 · khoá «schedule_error_send» · bộ khoá gửi app`
- **Bảng câu** · Môi giới này không thể được hỏi lại thêm lần nữa.  
  `renter_text.py:1003 · khoá «schedule_rebook_limit» · bộ khoá gửi app`
- **Bảng câu** · Hủy lịch xem  
  `renter_text.py:1003 · khoá «schedule_cancel_booking» · bộ khoá gửi app`
- **Bảng câu** · Hủy lịch xem này?  
  `renter_text.py:1003 · khoá «schedule_cancel_confirm» · bộ khoá gửi app`
- **Bảng câu** · Đang chờ môi giới  
  `renter_text.py:1004 · khoá «offer_viewing_pending» · bộ khoá gửi app`
- **Bảng câu** · Đã chốt lúc —  
  `renter_text.py:1004 · khoá «offer_viewing_booked» · bộ khoá gửi app`
- **Bảng câu** · Môi giới đã từ chối  
  `renter_text.py:1004 · khoá «offer_viewing_declined» · bộ khoá gửi app`
- **Bảng câu** · Đã có đủ — môi giới trả lời nhu cầu của bạn (mình giới hạn để không làm phiền). Muốn thêm lựa chọn, bấm <b>Mở thêm — môi giới</b>.  
  `renter_text.py:1037 · khoá «notice_round_full» · bộ khoá gửi app`
- **Bảng câu** · Đã ghi: —. Thêm vài điểm nếu muốn (bỏ qua cũng được):  
  `renter_text.py:1235 · khoá «debrief_optional» · pages-r3-debrief.js`
- **Bảng câu** · Vì sao chưa xem được căn này?  
  `renter_text.py:1236 · khoá «debrief_why» · pages-r3-debrief.js`
- **Bảng câu** · Căn tiếp ›  
  `renter_text.py:1238 · khoá «debrief_next» · pages-r3-debrief.js`
- **Bảng câu** · Tóm tắt các căn bạn đã xem:  
  `renter_text.py:1238 · khoá «debrief_done» · pages-r3-debrief.js`
- **Bảng câu** · Gõ thêm ghi chú  
  `renter_text.py:1239 · khoá «debrief_note» · pages-r3-debrief.js`
- **Bảng câu** · Xem thêm căn khác  
  `renter_text.py:1239 · khoá «debrief_more» · pages-r3-debrief.js`
- **Bảng câu** · Trả lời ngay  
  `renter_text.py:1240 · khoá «debrief_reply» · pages-r3-debrief.js`
- **Bảng câu** · Cảm ơn bạn, mình đã ghi lại buổi xem này.  
  `renter_text.py:1241 · khoá «debrief_thanks» · pages-r3-debrief.js`
- **Bảng câu** · Chưa có căn cần phản hồi  
  `renter_text.py:1241 · khoá «debrief_empty» · pages-r3-debrief.js`
- **Bảng câu** · Phản hồi buổi xem  
  `renter_text.py:1242 · khoá «debrief_door» · pages-r3-debrief.js`
- **Bảng câu** · Phiên đã hết hạn  
  `renter_text.py:1243 · khoá «debrief_session_expired_title» · pages-r3-debrief.js`
- **Bảng câu** · Đóng rồi mở lại từ bot để tiếp tục phản hồi.  
  `renter_text.py:1244 · khoá «debrief_session_expired_body» · pages-r3-debrief.js`
- **Bảng câu** · Không tải được buổi xem  
  `renter_text.py:1245 · khoá «debrief_load_error_title» · pages-r3-debrief.js`
- **Bảng câu** · Kiểm tra mạng rồi thử lại. Phản hồi đã gửi không bị mất.  
  `renter_text.py:1246 · khoá «debrief_load_error_body» · pages-r3-debrief.js`
- **Bảng câu** · Không lưu được phản hồi  
  `renter_text.py:1247 · khoá «debrief_save_error_title» · pages-r3-debrief.js`
- **Bảng câu** · Kiểm tra mạng rồi thử lại.  
  `renter_text.py:1248 · khoá «debrief_save_error_body» · pages-r3-debrief.js`
- **Bảng câu** · Sau buổi xem, các căn cần cho biết cảm nhận sẽ hiện ở đây.  
  `renter_text.py:1249 · khoá «debrief_empty_body» · pages-r3-debrief.js`
- **Bảng câu** · Đã phản hồi đủ — căn.  
  `renter_text.py:1250 · khoá «debrief_done_count» · pages-r3-debrief.js`
- **Bảng câu** · từ —/tháng  
  `renter_text.py:1566 · khoá «kho_from_price» · pages-r3-request.js`
- **Bảng câu** · — căn · giá thấp trước, giá thấp nhất mỗi căn  
  `renter_text.py:1566 · khoá «kho_sort» · pages-r3-request.js`
- **Bảng câu** · Xin xem — căn  
  `renter_text.py:1574 · khoá «kho_btn_ask» · pages-r3-request.js`
- **Bảng câu** · Căn khớp yêu cầu của bạn  
  `renter_text.py:1588 · khoá «kho_title» · pages-r3-request.js`
- **Bảng câu** · Căn hợp yêu cầu của bạn  
  `renter_text.py:1588 · khoá «kho_page_title» · pages-r3-request.js`
- **Bảng câu** · Tích căn muốn xem. Môi giới có căn đó sẽ nhận yêu cầu.  
  `renter_text.py:1589 · khoá «kho_hint» · pages-r3-request.js`
- **Bảng câu** · Tin chưa đầy đủ thông tin  
  `renter_text.py:1591 · khoá «kho_incomplete_heading» · pages-r3-request.js`
- **Bảng câu** · Sửa yêu cầu  
  `renter_text.py:1594 · khoá «kho_btn_edit» · pages-r3-request.js`
- **Bảng câu** · Quay lại tin nhắn  
  `renter_text.py:1594 · khoá «kho_btn_back» · pages-r3-request.js`
- **Bảng câu** · Kết nối đang chập chờn. Yêu cầu của bạn vẫn còn nguyên.  
  `renter_text.py:1595 · khoá «kho_error_body» · pages-r3-request.js`
- **Bảng câu** · Thử lại  
  `renter_text.py:1596 · khoá «kho_btn_retry» · pages-r3-request.js`
- **Bảng câu** · Mở lại  
  `renter_text.py:1597 · khoá «kho_btn_reopen» · pages-r3-request.js`
- **Bảng câu** · Xin xem 1 căn  
  `renter_text.py:1598 · khoá «kho_btn_ask_one» · pages-r3-request.js`
- **Bảng câu** · Chọn căn để xin xem  
  `renter_text.py:1598 · khoá «kho_btn_select» · pages-r3-request.js`
- **Bảng câu** · Phiên đã hết hạn.  
  `renter_text.py:1759 · khoá «hub_expired» · pages-r3-me.js`
- **Bảng câu** · Không tải được trang chính.  
  `renter_text.py:1759 · khoá «hub_error» · pages-r3-me.js`
- **Bảng câu** · Mở bot khách thuê  
  `renter_text.py:1760 · khoá «hub_open_bot» · bộ khoá gửi app`
- **Bảng câu** · Thử lại  
  `renter_text.py:1760 · khoá «hub_retry» · pages-r3-me.js`
- **Bảng câu** · Căn — bạn đã xem, giờ tới đâu rồi?  
  `renter_text.py:1933 · khoá «deal_check_ask» · pages-r3-debrief.js`
- **Bảng câu** · Cảm ơn bạn, mình đã ghi lại.  
  `renter_text.py:1935 · khoá «deal_check_thanks» · pages-r3-debrief.js`
- **Bảng câu** · Hãy mở lại trang này từ bot khách thuê.  
  `renter_text.py:1972 · khoá «renter_reopen_bot» · bộ khoá gửi app`
- **Bảng câu** · Phòng ngủ  
  `renter_text.py:1973 · khoá «offer_row_bedrooms» · bộ khoá gửi app`
- **Bảng câu** · Phòng tắm  
  `renter_text.py:1973 · khoá «offer_row_bathrooms» · bộ khoá gửi app`
- **Bảng câu** · — căn · đã gửi — khung rảnh  
  `renter_text.py:1997 · khoá «booked_waiting_line» · bộ khoá gửi app`
- **Bảng câu** · Gửi — khung rảnh  
  `renter_text.py:2003 · khoá «schedule_send_count» · bộ khoá gửi app`
- **Bảng câu** · Lịch đã đặt  
  `renter_text.py:2006 · khoá «booked_title» · bộ khoá gửi app`
- **Bảng câu** · Các giờ xem nhà đã được xác nhận.  
  `renter_text.py:2006 · khoá «booked_subtitle» · bộ khoá gửi app`
- **Bảng câu** · Đang chờ chốt giờ  
  `renter_text.py:2007 · khoá «booked_waiting_title» · bộ khoá gửi app`
- **Bảng câu** · Gọi  
  `renter_text.py:2008 · khoá «booked_call» · bộ khoá gửi app`
- **Bảng câu** · Mình không đi được  
  `renter_text.py:2008 · khoá «booked_cancel» · bộ khoá gửi app`
- **Bảng câu** · Chưa có lịch xem  
  `renter_text.py:2009 · khoá «booked_empty_title» · bộ khoá gửi app`
- **Bảng câu** · Chọn giờ rảnh để môi giới chốt một giờ.  
  `renter_text.py:2009 · khoá «booked_empty_body» · bộ khoá gửi app`
- **Bảng câu** · Chọn giờ rảnh  
  `renter_text.py:2010 · khoá «booked_go_schedule» · bộ khoá gửi app`
- **Bảng câu** · Phiên đã hết  
  `renter_text.py:2010 · khoá «booked_session_title» · bộ khoá gửi app`
- **Bảng câu** · Vui lòng mở lại mini app.  
  `renter_text.py:2011 · khoá «booked_session_body» · bộ khoá gửi app`
- **Bảng câu** · Xem cả 7  
  `renter_text.py:2011 · khoá «booked_pack_more» · bộ khoá gửi app`
- **Bảng câu** · Trước khi đi  
  `renter_text.py:2012 · khoá «booked_pack_checks» · bộ khoá gửi app`
- **Bảng câu** · Lịch đã đặt  
  `renter_text.py:2012 · khoá «schedule_booked_link» · bộ khoá gửi app`
- **Bảng câu** · — đang mở, — đã đóng  
  `renter_text.py:2108 · khoá «profile_requests_sub» · pages-r3-me.js`
- **Bảng câu** · — buổi xem, — phản hồi  
  `renter_text.py:2109 · khoá «profile_viewings_sub» · pages-r3-me.js`
- **Bảng câu** · bạn quyết định thời gian lưu  
  `renter_text.py:2110 · khoá «profile_keep_until_sub» · pages-r3-me.js`
- **Bảng câu** · Lưu tới —  
  `renter_text.py:2115 · khoá «keep_until» · bộ khoá gửi app`
- **Bảng câu** · Số của bạn  
  `renter_text.py:2116 · khoá «contacts_own_number» · bộ khoá gửi app`
- **Bảng câu** · — căn  
  `renter_text.py:2117 · khoá «contacts_homes_n» · bộ khoá gửi app`
- **Bảng câu** · bạn ưng — căn  
  `renter_text.py:2117 · khoá «contacts_liked» · bộ khoá gửi app`
- **Bảng câu** · Hồ sơ thuê  
  `renter_text.py:2124 · khoá «profile_title» · pages-r3-me.js`
- **Bảng câu** · Đang mở  
  `renter_text.py:2124 · khoá «profile_active» · pages-r3-me.js`
- **Bảng câu** · Nhu cầu và lịch sử thuê  
  `renter_text.py:2124 · khoá «profile_sub» · pages-r3-me.js`
- **Bảng câu** · Đã kết thúc  
  `renter_text.py:2125 · khoá «profile_ended» · pages-r3-me.js`
- **Bảng câu** · Có thú cưng  
  `renter_text.py:2125 · khoá «profile_pets» · pages-r3-me.js`
- **Bảng câu** · Phòng ngủ  
  `renter_text.py:2125 · khoá «profile_cell_bedrooms» · pages-r3-me.js`
- **Bảng câu** · Ngân sách  
  `renter_text.py:2126 · khoá «profile_cell_budget» · pages-r3-me.js`
- **Bảng câu** · Ngày dọn vào  
  `renter_text.py:2126 · khoá «profile_cell_move_in» · pages-r3-me.js`
- **Bảng câu** · Khu vực  
  `renter_text.py:2126 · khoá «profile_cell_areas» · pages-r3-me.js`
- **Bảng câu** · Đã giữ  
  `renter_text.py:2127 · khoá «profile_cell_kept» · pages-r3-me.js`
- **Bảng câu** · Ngôn ngữ  
  `renter_text.py:2127 · khoá «profile_cell_language» · pages-r3-me.js`
- **Bảng câu** · Yêu cầu  
  `renter_text.py:2128 · khoá «profile_requests» · pages-r3-me.js`
- **Bảng câu** · Hoạt động  
  `renter_text.py:2128 · khoá «profile_group» · pages-r3-me.js`
- **Bảng câu** · Lịch xem và phản hồi  
  `renter_text.py:2129 · khoá «profile_viewings» · pages-r3-me.js`
- **Bảng câu** · Ai từng có số của bạn  
  `renter_text.py:2130 · khoá «profile_contacts_sub» · pages-r3-me.js`
- **Bảng câu** · Giữ tới khi bạn xóa  
  `renter_text.py:2130 · khoá «profile_keep_until» · pages-r3-me.js`
- **Bảng câu** · Xóa sẽ đóng yêu cầu đang mở và xóa dữ liệu phía người thuê. Hồ sơ môi giới được ẩn danh.  
  `renter_text.py:2131 · khoá «profile_delete_note» · pages-r3-me.js`
- **Bảng câu** · Xóa hồ sơ thuê của bạn?  
  `renter_text.py:2132 · khoá «profile_delete_confirm» · pages-r3-me.js`
- **Bảng câu** · Xóa hồ sơ của tôi  
  `renter_text.py:2132 · khoá «profile_delete» · pages-r3-me.js`
- **Bảng câu** · Chưa có hồ sơ thuê  
  `renter_text.py:2133 · khoá «profile_empty_title» · pages-r3-me.js`
- **Bảng câu** · Đã xóa hồ sơ thuê  
  `renter_text.py:2133 · khoá «profile_deleted» · pages-r3-me.js`
- **Bảng câu** · Tạo yêu cầu thuê trong bot để bắt đầu.  
  `renter_text.py:2134 · khoá «profile_empty_body» · pages-r3-me.js`
- **Bảng câu** · Danh sách môi giới từng nhận số của bạn  
  `renter_text.py:2135 · khoá «contacts_head_sub» · bộ khoá gửi app`
- **Bảng câu** · Đang có số  
  `renter_text.py:2136 · khoá «contacts_held» · bộ khoá gửi app`
- **Bảng câu** · Số được gỡ khi yêu cầu kết thúc  
  `renter_text.py:2137 · khoá «contacts_names_note» · bộ khoá gửi app`
- **Bảng câu** · Xem lịch của tôi  
  `renter_text.py:2138 · khoá «contacts_booked_link» · bộ khoá gửi app`
- **Bảng câu** · Kiểm tra kết nối mạng rồi thử lại.  
  `renter_text.py:2219 · khoá «hub_error_body» · pages-r3-me.js`
- **Bảng câu** · Đóng trang này rồi mở lại từ bot khách thuê.  
  `renter_text.py:2220 · khoá «hub_expired_body» · pages-r3-me.js`
- **Bảng câu** · Khi nhu cầu kết thúc, căn bạn ưng sẽ được giữ ở đây.  
  `renter_text.py:2306 · khoá «keep_empty_body» · bộ khoá gửi app`
- **Bảng câu** · Kiểm tra kết nối mạng rồi tải lại danh sách căn đã giữ.  
  `renter_text.py:2307 · khoá «keep_error_body» · bộ khoá gửi app`
- **Bảng câu** · Chưa chốt giờ nào. Môi giới sẽ chọn một trong các giờ rảnh của bạn.  
  `renter_text.py:2327 · khoá «booked_subtitle_waiting» · bộ khoá gửi app`
- **Bảng câu** · Căn — trên —  
  `renter_text.py:2424 · khoá «debrief_count» · pages-r3-debrief.js`
- **Bảng câu** · Đã xem — · —  
  `renter_text.py:2424 · khoá «debrief_viewed_at» · pages-r3-debrief.js`
- **Bảng câu** · Một chạm là đủ. Bước sau có thể thêm chi tiết.  
  `renter_text.py:2429 · khoá «debrief_hint_one_tap» · pages-r3-debrief.js`
- **Bảng câu** · Tự đóng sau 2 phút nếu bạn không chạm. Ghi chú của bạn không gửi cho môi giới.  
  `renter_text.py:2431 · khoá «debrief_hint_autoclose» · pages-r3-debrief.js`
- **Bảng câu** · Không tìm thấy căn này  
  `renter_text.py:2600 · khoá «deal_check_empty_title» · pages-r3-debrief.js`
- **Bảng câu** · Căn này không còn trong yêu cầu. Hãy mở danh sách đề xuất để xem các căn hiện có.  
  `renter_text.py:2601 · khoá «deal_check_empty_body» · pages-r3-debrief.js`
- **Bảng câu** · — hỗ trợ buổi xem lúc — thế nào? Nếu bạn thuê căn qua môi giới này, số sao bạn chấm sẽ được gộp ẩn danh vào điểm công khai của họ.  
  `renter_text.py:2704 · khoá «review_ask» · pages-r3-debrief.js`
- **Bảng câu** · Cảm ơn bạn — TrueNest đã ghi nhận.  
  `renter_text.py:2706 · khoá «review_thanks» · pages-r3-debrief.js`
- **Bảng câu** · Cảm ơn! Có điểm nào đáng nói không? (không bắt buộc)  
  `renter_text.py:2712 · khoá «review_optional» · pages-r3-debrief.js`
- **Bảng câu** · Bỏ qua  
  `renter_text.py:2712 · khoá «review_skip» · pages-r3-debrief.js`
- **Bảng câu** · Gửi  
  `renter_text.py:2713 · khoá «review_send» · pages-r3-debrief.js`
- **Bảng câu** · Đúng giờ  
  `renter_text.py:2714 · khoá «review_tag_on_time» · pages-r3-debrief.js`
- **Bảng câu** · Căn đúng như mô tả  
  `renter_text.py:2714 · khoá «review_tag_as_described» · pages-r3-debrief.js`
- **Bảng câu** · Nhiệt tình, trả lời rõ  
  `renter_text.py:2715 · khoá «review_tag_helpful» · pages-r3-debrief.js`
- **Bảng câu** · Không ép  
  `renter_text.py:2715 · khoá «review_tag_no_pressure» · pages-r3-debrief.js`
- **Bảng câu** · Đến muộn / vội  
  `renter_text.py:2716 · khoá «review_tag_late» · pages-r3-debrief.js`
- **Bảng câu** · Căn khác mô tả  
  `renter_text.py:2716 · khoá «review_tag_not_as_described» · pages-r3-debrief.js`
- **Bảng câu** · Ép đặt cọc  
  `renter_text.py:2717 · khoá «review_tag_pushy_deposit» · pages-r3-debrief.js`
- **Bảng câu** · Đòi thêm phí  
  `renter_text.py:2717 · khoá «review_tag_extra_fees» · pages-r3-debrief.js`
- **Bảng câu** · Bạn thấy căn này thế nào?  
  `renter_text.py:2753 · khoá «debrief_ask_short» · pages-r3-debrief.js`
- **Bảng câu** · Còn trống  
  `renter_text.py:2754 · khoá «debrief_status_available» · pages-r3-debrief.js`
- **Bảng câu** · Đã thuê  
  `renter_text.py:2754 · khoá «debrief_status_rented» · pages-r3-debrief.js`
- **Bảng câu** · Xóa ghi chú  
  `renter_text.py:2777 · khoá «debrief_note_clear» · pages-r3-debrief.js`
- **Bảng câu** · Ghi chú hiện tại: —  
  `renter_text.py:2777 · khoá «debrief_note_current» · pages-r3-debrief.js`
- **Bảng câu** · Xóa ghi chú của căn này? Không khôi phục được.  
  `renter_text.py:2778 · khoá «debrief_note_clear_ask» · pages-r3-debrief.js`
- **Bảng câu** · Đã xóa ghi chú.  
  `renter_text.py:2780 · khoá «debrief_note_cleared» · pages-r3-debrief.js`
- **Bảng câu** · Giờ cách bây giờ chưa đủ 4 tiếng thì chưa chọn được.  
  `renter_text.py:2886 · khoá «schedule_locked_note» · bộ khoá gửi app`
- **Bảng câu** · môi giới đã nhận liên hệ  
  `renter_text.py:2943 · khoá «contacts_count_one» · bộ khoá gửi app`
- **Bảng câu** · môi giới đã nhận liên hệ  
  `renter_text.py:2943 · khoá «contacts_count_few» · bộ khoá gửi app`
- **Bảng câu** · Đã qua giờ xem  
  `renter_text.py:2944 · khoá «offer_viewing_past» · bộ khoá gửi app`
- **Bảng câu** · Ẩn tin này  
  `renter_text.py:3183 · khoá «debrief_stop» · pages-r3-debrief.js`
- **Bảng câu** · — ngày  
  `renter_text.py:3450 · khoá «s3_days_one» · bộ khoá gửi app`
- **Bảng câu** · — ngày  
  `renter_text.py:3450 · khoá «s3_days_many» · bộ khoá gửi app`
- **Bảng câu** · — giờ  
  `renter_text.py:3451 · khoá «s3_hours_one» · bộ khoá gửi app`
- **Bảng câu** · — giờ  
  `renter_text.py:3451 · khoá «s3_hours_many» · bộ khoá gửi app`
- **Bảng câu** · — căn  
  `renter_text.py:3456 · khoá «s3_homes_one» · bộ khoá gửi app`
- **Bảng câu** · — căn  
  `renter_text.py:3456 · khoá «s3_homes_many» · bộ khoá gửi app`
- **Bảng câu** · — môi giới  
  `renter_text.py:3457 · khoá «s3_agents_one» · bộ khoá gửi app`
- **Bảng câu** · — môi giới  
  `renter_text.py:3457 · khoá «s3_agents_many» · bộ khoá gửi app`
- **Bảng câu** · Gửi — giờ rảnh  
  `renter_text.py:3460 · khoá «s3_send_n» · bộ khoá gửi app`
- **Bảng câu** · Gửi — giờ rảnh  
  `renter_text.py:3461 · khoá «s3_send_one» · bộ khoá gửi app`
- **Bảng câu** · Gửi — giờ rảnh  
  `renter_text.py:3461 · khoá «s3_send_many» · bộ khoá gửi app`
- **Bảng câu** · Bạn rảnh lúc nào?  
  `renter_text.py:3473 · khoá «s3_heading» · bộ khoá gửi app`
- **Bảng câu** · Chọn mọi giờ bạn rảnh. Môi giới sẽ chốt một giờ.  
  `renter_text.py:3473 · khoá «s3_sub» · bộ khoá gửi app`
- **Bảng câu** · Chọn mọi giờ bạn rảnh. Mỗi môi giới sẽ chốt một giờ.  
  `renter_text.py:3474 · khoá «s3_sub_many» · bộ khoá gửi app`
- **Bảng câu** · Đang tải giờ xem của các căn…  
  `renter_text.py:3475 · khoá «s3_loading_sub» · bộ khoá gửi app`
- **Bảng câu** · giờ rảnh đã chọn  
  `renter_text.py:3475 · khoá «s3_sum_title» · bộ khoá gửi app`
- **Bảng câu** · giờ rảnh đã chọn  
  `renter_text.py:3476 · khoá «s3_sum_title_one» · bộ khoá gửi app`
- **Bảng câu** · giờ rảnh đã chọn  
  `renter_text.py:3476 · khoá «s3_sum_title_many» · bộ khoá gửi app`
- **Bảng câu** · giờ rảnh đã chọn · —  
  `renter_text.py:3477 · khoá «s3_sum_title_days» · bộ khoá gửi app`
- **Bảng câu** · Ngày xem · còn — ngày có giờ  
  `renter_text.py:3478 · khoá «s3_day_caption» · bộ khoá gửi app`
- **Bảng câu** · Ngày xem · còn — ngày có giờ  
  `renter_text.py:3479 · khoá «s3_day_caption_one» · bộ khoá gửi app`
- **Bảng câu** · Ngày xem · còn — ngày có giờ  
  `renter_text.py:3479 · khoá «s3_day_caption_many» · bộ khoá gửi app`
- **Bảng câu** · Cả buổi  
  `renter_text.py:3480 · khoá «s3_band_all» · bộ khoá gửi app`
- **Bảng câu** · Hết giờ  
  `renter_text.py:3480 · khoá «s3_band_none» · bộ khoá gửi app`
- **Bảng câu** · Căn sẽ xem  
  `renter_text.py:3481 · khoá «s3_homes_title» · bộ khoá gửi app`
- **Bảng câu** · Môi giới liên hệ bạn qua  
  `renter_text.py:3483 · khoá «s3_contact_title» · bộ khoá gửi app`
- **Bảng câu** · Điện thoại  
  `renter_text.py:3483 · khoá «s3_channel_phone» · bộ khoá gửi app`
- **Bảng câu** · Dùng số Telegram  
  `renter_text.py:3484 · khoá «s3_use_tg_phone» · bộ khoá gửi app`
- **Bảng câu** · Chọn ít nhất 1 giờ để gửi  
  `renter_text.py:3484 · khoá «s3_send_none» · bộ khoá gửi app`
- **Bảng câu** · Giờ đã chọn  
  `renter_text.py:3486 · khoá «s3_picked_title» · bộ khoá gửi app`
- **Bảng câu** · Xong  
  `renter_text.py:3487 · khoá «s3_done» · bộ khoá gửi app`
- **Bảng câu** · Chọn ngày xem  
  `renter_text.py:3488 · khoá «s3_sheet_title» · bộ khoá gửi app`
- **Bảng câu** · Chỉ mở những ngày còn giờ xem được.  
  `renter_text.py:3488 · khoá «s3_sheet_hint» · bộ khoá gửi app`
- **Bảng câu** · Còn giờ xem  
  `renter_text.py:3489 · khoá «s3_leg_open» · bộ khoá gửi app`
- **Bảng câu** · Có giờ đã chọn  
  `renter_text.py:3489 · khoá «s3_leg_mark» · bộ khoá gửi app`
- **Bảng câu** · Không còn giờ nào chọn được  
  `renter_text.py:3490 · khoá «s3_noslots_title» · bộ khoá gửi app`
- **Bảng câu** · Trong 7 ngày tới, giờ xem của — bạn chọn đã qua, đã có người đặt, hoặc cách bây giờ chưa đủ 4 tiếng. Bạn có thể chọn thêm căn khác.  
  `renter_text.py:3491 · khoá «s3_noslots_body» · bộ khoá gửi app`
- **Bảng câu** · Chưa có căn nào để đặt lịch  
  `renter_text.py:3492 · khoá «s3_nohome_title» · bộ khoá gửi app`
- **Bảng câu** · Bấm Lưu ở các căn bạn thích trong màn so sánh, rồi quay lại đây chọn giờ rảnh.  
  `renter_text.py:3493 · khoá «s3_nohome_body» · bộ khoá gửi app`
- **Bảng câu** · Không tải được lịch xem  
  `renter_text.py:3494 · khoá «s3_error_title» · bộ khoá gửi app`
- **Bảng câu** · Mạng đang chập chờn. Kiểm tra kết nối rồi thử lại.  
  `renter_text.py:3494 · khoá «s3_error_body» · bộ khoá gửi app`
- **Bảng câu** · Phiên đã hết hạn  
  `renter_text.py:3495 · khoá «s3_session_title» · bộ khoá gửi app`
- **Bảng câu** · Bạn đóng ứng dụng rồi mở lại từ bot TrueNest để tiếp tục đặt lịch xem.  
  `renter_text.py:3495 · khoá «s3_session_body» · bộ khoá gửi app`
- **Bảng câu** · Rất tiếc, một môi giới không nhận được lịch xem này. Các căn khác của bạn vẫn giữ nguyên.  
  `renter_text.py:3961 · khoá «notice_declined» · bộ khoá gửi app`
- **Bảng câu** · Bán kính chỉ từ 0,5 đến 10 km, mỗi bước 0,5 (ví dụ 1 hoặc 2,5). Bạn gõ lại giúp mình nhé.  
  `renter_text.py:4239 · khoá «near_radius_error» · pages-r3-request.js`
- **Bảng câu** · Khác  
  `renter_text.py:4241 · khoá «near_btn_other» · pages-r3-request.js`
- **Bảng câu** · Bạn chạm lên bản đồ để ghim điểm, hoặc tìm một địa điểm.  
  `renter_text.py:4286 · khoá «near_hint» · pages-r3-request.js`
- **Bảng câu** · Tìm địa điểm (đường, toà nhà, phường)  
  `renter_text.py:4302 · khoá «near_search_ph» · pages-r3-request.js`
- **Bảng câu** · Dùng vị trí hiện tại  
  `renter_text.py:4303 · khoá «near_use_location» · pages-r3-request.js`
- **Bảng câu** · Đang lấy vị trí...  
  `renter_text.py:4304 · khoá «near_locating» · pages-r3-request.js`
- **Bảng câu** · Chưa lấy được vị trí. Bạn chạm lên bản đồ để ghim điểm nhé.  
  `renter_text.py:4305 · khoá «near_loc_denied» · pages-r3-request.js`
- **Bảng câu** · Bán kính  
  `renter_text.py:4306 · khoá «near_radius_label» · pages-r3-request.js`
- **Bảng câu** · Tìm căn trong [[km]] quanh điểm đã ghim.  
  `renter_text.py:4307 · khoá «near_pinned» · pages-r3-request.js`
- **Bảng câu** · Xóa điểm  
  `renter_text.py:4308 · khoá «near_clear» · pages-r3-request.js`
- **Bảng câu** · km (0,5 đến 10)  
  `renter_text.py:4309 · khoá «near_other_ph» · pages-r3-request.js`
- **Bảng câu** · Chưa tải được bản đồ. Bạn tìm một địa điểm để ghim nhé.  
  `renter_text.py:4310 · khoá «near_map_missing» · pages-r3-request.js`
- **Bảng câu** · Không thấy địa điểm này.  
  `renter_text.py:4311 · khoá «near_search_none» · pages-r3-request.js`
- **Bảng câu** · Chưa ghim điểm nào. Ghim một điểm rồi chọn bán kính.  
  `renter_text.py:4313 · khoá «near_unpinned» · pages-r3-request.js`

### `webapp/api_renter.py` (1)

- **Máy chủ** · Lý do không hợp lệ.  
  `api_renter.py:95 · khoá «text»`

## Dùng chung · khung app, nút, ô nhập


### `webapp/static/v3/forms3.js` (12)

- **Màn** · Có thay đổi chưa lưu. Đóng app sẽ hỏi lại.  
  `forms3.js:10 · var DIRTY_LINE =`
- **Màn** · Không tìm thấy khách hoặc khách không thuộc tài khoản này.  
  `forms3.js:88 · ient_id = ''; pre.client_label = ''; notes.push(`
- **Màn** · Không tìm thấy căn hoặc căn không thuộc tài khoản này.  
  `forms3.js:95 · g_ids = []; pre.listing_labels = ''; notes.push(`
- **Màn** · đ/tháng  
  `forms3.js:143 · var MONEY_UNIT_TEXT = { budget_min:`
- **Màn** · đ/tháng  
  `forms3.js:143 · UNIT_TEXT = { budget_min: 'đ/tháng', budget_max:`
- **Màn** · Bắt buộc  
  `forms3.js:162 ·  = '*'; star.setAttribute('title', (UI.T ? UI.T(`
- **Màn** · Bắt buộc  
  `forms3.js:162 · setAttribute('title', (UI.T ? UI.T('Bắt buộc') :`
- **Màn** · Lưu ý  
  `forms3.js:260 ·  class="tn-banner__t"><b>' + UI.esc(UI.T ? UI.T(`
- **Màn** · Lưu ý  
  `forms3.js:260 · -banner__t"><b>' + UI.esc(UI.T ? UI.T('Lưu ý') :`
- **Màn** · Thời hạn thuê từ 1 đến 60 tháng  
  `forms3.js:268 · var LEASE_ERR =`
- **Màn** · {n} tháng  
  `forms3.js:284 ·  + n + '" aria-pressed="false">' + (UI.T ? UI.T(`
- **Màn** · tháng  
  `forms3.js:284 · e">' + (UI.T ? UI.T('{n} tháng', { n: n }) : n +`

### `webapp/static/v3/listpick.js` (15)

- **Màn** · aria-label="Bỏ  
  `listpick.js:26 · .replace(/aria-label="Chọn /,`
- **Màn** · Bỏ {label}  
  `listpick.js:29 · ield="' + esc(field) + '" aria-label="' + esc(T(`
- **Màn** · căn  
  `listpick.js:29 · el="' + esc(T('Bỏ {label}', { label: label || T(`
- **Màn** · Căn đã chọn  
  `listpick.js:30 · __l1"><span class="v3-lr__t">' + esc(label || T(`
- **Màn** · Chưa chọn căn nào  
  `listpick.js:36 ·  class="tn-hint">' + esc(o.field.emptyText || T(`
- **Màn** · Chọn căn xem  
  `listpick.js:53 · var title = T(o.title || (o.multi ?`
- **Màn** · Chọn căn  
  `listpick.js:53 · title = T(o.title || (o.multi ? 'Chọn căn xem' :`
- **Màn** · Đóng  
  `listpick.js:56 · ass="v3-sq" data-lp-close aria-label="' + esc(T(`
- **Màn** · Tìm căn  
  `listpick.js:57 · ) + '<input type="search" aria-label="' + esc(T(`
- **Màn** · Tìm theo tên, khu vực…  
  `listpick.js:57 · + esc(T('Tìm căn')) + '" placeholder="' + esc(T(`
- **Màn** · Không có căn nào khớp  
  `listpick.js:83 · ist.innerHTML = UI.emptyState('building', q ? T(`
- **Màn** · Chưa có căn nào  
  `listpick.js:83 · ('building', q ? T('Không có căn nào khớp') : T(`
- **Màn** · Thử đổi từ khoá.  
  `listpick.js:83 · có căn nào khớp') : T('Chưa có căn nào'), q ? T(`
- **Màn** · Thêm căn trước, rồi quay lại chọn.  
  `listpick.js:83 · hưa có căn nào'), q ? T('Thử đổi từ khoá.') : T(`
- **Màn** · danh sách căn  
  `listpick.js:101 · list.innerHTML = UI.errorState(e,`

### `webapp/static/v3/shell3.js` (46)

- **Màn** · Tổng quan  
  `shell3.js:12 · { to: '/admin', icon: 'grid', label:`
- **Màn** · Tổng quan  
  `shell3.js:12 · admin', icon: 'grid', label: 'Tổng quan', short:`
- **Màn** · Nhật ký vận hành  
  `shell3.js:13 · { to: '/admin/ops', icon: 'clock', label:`
- **Màn** · Nhật ký  
  `shell3.js:13 · icon: 'clock', label: 'Nhật ký vận hành', short:`
- **Màn** · Danh sách môi giới  
  `shell3.js:14 · { to: '/admin/brokers', icon: 'users', label:`
- **Màn** · DS môi giới  
  `shell3.js:14 · on: 'users', label: 'Danh sách môi giới', short:`
- **Màn** · Nhóm thử nghiệm  
  `shell3.js:15 · { to: '/admin/pilot', icon: 'check', label:`
- **Màn** · Thử nghiệm  
  `shell3.js:15 ·  icon: 'check', label: 'Nhóm thử nghiệm', short:`
- **Màn** · Yêu cầu hỗ trợ môi giới  
  `shell3.js:16 · { to: '/admin/support', icon: 'alert', label:`
- **Màn** · Hỗ trợ  
  `shell3.js:16 · alert', label: 'Yêu cầu hỗ trợ môi giới', short:`
- **Màn** · Dòng thời gian  
  `shell3.js:17 · { to: '/admin/timeline', icon: 'clock', label:`
- **Màn** · Thời gian  
  `shell3.js:17 · , icon: 'clock', label: 'Dòng thời gian', short:`
- **Màn** · Công tắc khẩn cấp  
  `shell3.js:18 · { to: '/admin/switch', icon: 'zap', label:`
- **Màn** · Khẩn cấp  
  `shell3.js:18 ·  icon: 'zap', label: 'Công tắc khẩn cấp', short:`
- **Màn** · Tiền & gói  
  `shell3.js:19 · { to: '/admin/money', icon: 'wallet', label:`
- **Màn** · Tiền & gói  
  `shell3.js:19 · ey', icon: 'wallet', label: 'Tiền & gói', short:`
- **Màn** · Thanh toán & khuyến mãi  
  `shell3.js:20 · { to: '/admin/pay', icon: 'card', label:`
- **Màn** · Thanh toán  
  `shell3.js:20 · 'card', label: 'Thanh toán & khuyến mãi', short:`
- **Màn** · Môi giới  
  `shell3.js:21 · { to: '/admin/broker', icon: 'users', label:`
- **Màn** · Cài MG  
  `shell3.js:21 · roker', icon: 'users', label: 'Môi giới', short:`
- **Màn** · Khách thuê  
  `shell3.js:22 · { to: '/admin/renter', icon: 'user', label:`
- **Màn** · Khách thuê  
  `shell3.js:22 · nter', icon: 'user', label: 'Khách thuê', short:`
- **Màn** · Ghép khách với môi giới  
  `shell3.js:23 · { to: '/admin/match', icon: 'swap', label:`
- **Màn** · Ghép khách  
  `shell3.js:23 · 'swap', label: 'Ghép khách với môi giới', short:`
- **Màn** · Giờ yên lặng  
  `shell3.js:24 · { to: '/admin/quiet', icon: 'moon', label:`
- **Màn** · Yên lặng  
  `shell3.js:24 · et', icon: 'moon', label: 'Giờ yên lặng', short:`
- **Màn** · Chấm cặp danh mục  
  `shell3.js:25 · to: '/admin/khoreview', icon: 'building', label:`
- **Màn** · Cầu Zalo và WhatsApp  
  `shell3.js:26 · { to: '/admin/bridge', icon: 'link', label:`
- **Màn** · Cầu  
  `shell3.js:26 · n: 'link', label: 'Cầu Zalo và WhatsApp', short:`
- **Màn** · Chống spam & giới hạn  
  `shell3.js:27 · { to: '/admin/spam', icon: 'shield', label:`
- **Màn** · Giới hạn  
  `shell3.js:27 · 'shield', label: 'Chống spam & giới hạn', short:`
- **Màn** · AI: ngân sách  
  `shell3.js:28 · { to: '/admin/aibudget', icon: 'cpuCoin', label:`
- **Màn** · AI ngân sách  
  `shell3.js:28 ·  icon: 'cpuCoin', label: 'AI: ngân sách', short:`
- **Màn** · AI: lượt dùng  
  `shell3.js:29 · { to: '/admin/aiuse', icon: 'cpuClock', label:`
- **Màn** · AI lượt  
  `shell3.js:29 · icon: 'cpuClock', label: 'AI: lượt dùng', short:`
- **Màn** · Nhật ký thay đổi  
  `shell3.js:30 · { to: '/admin/log', icon: 'book', label:`
- **Màn** · Thay đổi  
  `shell3.js:30 ·  icon: 'book', label: 'Nhật ký thay đổi', short:`
- **Màn** · Quản trị · Chỉ Khanh thấy  
  `shell3.js:45 · return '<div class="dk-brand">' + LOGO +`
- **Màn** · Về app  
  `shell3.js:47 · on" aria-hidden="true">' + icon('chevron', 18) +`
- **Màn** · Môi giới  
  `shell3.js:65 · var name = profile.name || profile.first_name ||`
- **Màn** · Trang chính  
  `shell3.js:67 · var homeLabel = UI.T ? UI.T(`
- **Màn** · Trang chính  
  `shell3.js:67 · var homeLabel = UI.T ? UI.T('Trang chính') :`
- **Màn** · Điều hướng chính  
  `shell3.js:70 · nav class="dk-nav" aria-label="' + (UI.T ? UI.T(`
- **Màn** · Điều hướng chính  
  `shell3.js:70 · ia-label="' + (UI.T ? UI.T('Điều hướng chính') :`
- **Màn** · Chọn một mục trong danh sách để xem chi tiết.  
  `shell3.js:96 · n('building', 28) + '</span><p>' + (UI.T ? UI.T(`
- **Màn** · Chọn một mục trong danh sách để xem chi tiết.  
  `shell3.js:96 · họn một mục trong danh sách để xem chi tiết.') :`

### `webapp/static/v3/theme.js` (15)

- **Màn** · Nút cam đất sét (mặc định)  
  `theme.js:9 · { code: 'cl', name: 'Kem cam', sub:`
- **Màn** · Kem mực  
  `theme.js:10 · { code: 'clm', name:`
- **Màn** · Nút đen, cam chỉ làm nhấn  
  `theme.js:10 · { code: 'clm', name: 'Kem mực', sub:`
- **Màn** · Nút ô-liu  
  `theme.js:11 · { code: 'clo', name: 'Olive', sub:`
- **Màn** · Xanh khói  
  `theme.js:12 · { code: 'clb', name:`
- **Màn** · Nút xanh khói  
  `theme.js:12 · { code: 'clb', name: 'Xanh khói', sub:`
- **Màn** · Dòng ảnh nhỏ  
  `theme.js:15 · { code: 'chat', name:`
- **Màn** · Ảnh vuông 48px, ba hàng chữ (hiện tại)  
  `theme.js:15 · { code: 'chat', name: 'Dòng ảnh nhỏ', sub:`
- **Màn** · Dày hơn  
  `theme.js:16 · { code: 'dense', name:`
- **Màn** · Gọn, thấy nhiều căn hơn  
  `theme.js:16 · { code: 'dense', name: 'Dày hơn', sub:`
- **Màn** · Lưới 2 cột  
  `theme.js:17 · { code: 'luoi', name:`
- **Màn** · Ảnh to, vài chữ  
  `theme.js:17 · { code: 'luoi', name: 'Lưới 2 cột', sub:`
- **Màn** · Thẻ ảnh lớn  
  `theme.js:18 · { code: 'anh', name:`
- **Màn** · Ảnh rộng, giá nổi bật  
  `theme.js:18 · { code: 'anh', name: 'Thẻ ảnh lớn', sub:`
- **Màn** · Tiếng Việt  
  `theme.js:22 · { code: 'vi', name:`

### `webapp/static/v3/ui3.js` (39)

- **Màn** · Thử lại  
  `ui3.js:47 · "button" class="tn-btn" data-retry>' + esc(UI.T(`
- **Màn** · Thứ 2  
  `ui3.js:54 · var DOW_VI = ['CN',`
- **Màn** · Thứ 3  
  `ui3.js:54 · var DOW_VI = ['CN', 'Thứ 2',`
- **Màn** · Thứ 4  
  `ui3.js:54 · var DOW_VI = ['CN', 'Thứ 2', 'Thứ 3',`
- **Màn** · Thứ 5  
  `ui3.js:54 · var DOW_VI = ['CN', 'Thứ 2', 'Thứ 3', 'Thứ 4',`
- **Màn** · Thứ 6  
  `ui3.js:54 · _VI = ['CN', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5',`
- **Màn** · Thứ 7  
  `ui3.js:54 · N', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6',`
- **Màn** · Chọn ngày  
  `ui3.js:84 · .setAttribute('aria-label', type === 'date' ? T(`
- **Màn** · Chọn giờ  
  `ui3.js:84 · ia-label', type === 'date' ? T('Chọn ngày') : T(`
- **Màn** · Không chọn được ngày đã qua.  
  `ui3.js:113 · return min === todayKey && max !== todayKey ? T(`
- **Màn** · Chọn trong khoảng cho phép.  
  `ui3.js:113 · odayKey ? T('Không chọn được ngày đã qua.') : T(`
- **Màn** · Không chọn được ngày đã qua.  
  `ui3.js:114 · if (min) return min === todayKey ? T(`
- **Màn** · Chỉ chọn từ {day} trở đi.  
  `ui3.js:114 · odayKey ? T('Không chọn được ngày đã qua.') : T(`
- **Màn** · Không chọn được ngày sau hôm nay.  
  `ui3.js:115 · if (max) return max === todayKey ? T(`
- **Màn** · Chỉ chọn đến {day}.  
  `ui3.js:115 · ey ? T('Không chọn được ngày sau hôm nay.') : T(`
- **Màn** · Đóng  
  `ui3.js:128 · ="v3-pk__x" data-pk-close aria-label="' + esc(T(`
- **Màn** · Tháng trước  
  `ui3.js:129 · __nav--prev" data-pk-prev aria-label="' + esc(T(`
- **Màn** · Tháng  
  `ui3.js:130 · ' + (EN ? MONTH_FULL_EN[vm.m - 1] + ' ' + vm.y :`
- **Màn** · Tháng sau  
  `ui3.js:131 · "v3-pk__nav" data-pk-next aria-label="' + esc(T(`
- **Màn** · Hôm nay  
  `ui3.js:134 ·  class="v3-pk__btn" data-pk-today-btn>' + esc(T(`
- **Màn** · Chọn {day}  
  `ui3.js:135 ·  + (sel ? '' : ' disabled') + '>' + esc(sel ? T(`
- **Màn** · Chọn ngày  
  `ui3.js:135 · l ? T('Chọn {day}', { day: dayLabel(sel) }) : T(`
- **Màn** · Chọn {day}  
  `ui3.js:140 · kBtn(); ok.disabled = false; ok.textContent = T(`
- **Màn** · Chọn giờ  
  `ui3.js:171 · ss="v3-pk__hd"><h2 class="v3-pk__ttl">' + esc(T(`
- **Màn** · giờ Việt Nam  
  `ui3.js:171 · iờ')) + '</h2><span class="v3-pk__tz">' + esc(T(`
- **Màn** · Giờ  
  `ui3.js:172 · v3-pk__lbl" aria-hidden="true"><span>' + esc(TK(`
- **Màn** · Phút  
  `ui3.js:172 · TK('Giờ', 'Giờ|col')) + '</span><span>' + esc(T(`
- **Màn** · Đóng  
  `ui3.js:174 · ton" class="v3-pk__btn" data-pk-close>' + esc(T(`
- **Màn** · Chọn {time}  
  `ui3.js:176 · function label() { okBtn().textContent = T(`
- **Màn** · Chọn ngày  
  `ui3.js:250 · getAttribute('data-ph') || (type === 'date' ? T(`
- **Màn** · Chọn giờ  
  `ui3.js:250 · a-ph') || (type === 'date' ? T('Chọn ngày') : T(`
- **Màn** · Khách  
  `ui3.js:259 · var inner = UI.avatar(o.name || UI.T(`
- **Màn** · Khách  
  `ui3.js:259 · "><span class="v3-cl__t">' + esc(o.name || UI.T(`
- **Màn** · Hiện cả căn cũ  
  `ui3.js:279 · '<span class="tn-row__lb">' + esc(UI.T(`
- **Màn** · {n} căn quá 60 ngày chưa xác nhận  
  `ui3.js:279 ·  + '<span class="tn-row__sub">' + esc(n ? UI.TN(`
- **Màn** · Căn quá 60 ngày chưa xác nhận  
  `ui3.js:279 · ('{n} căn quá 60 ngày chưa xác nhận', n) : UI.T(`
- **Màn** · Hiện cả căn cũ  
  `ui3.js:280 · "switch" role="switch" aria-label="' + esc(UI.T(`
- **Màn** · Nhấn giữ để sao chép  
  `ui3.js:331 ·  '</textarea><p class="tn-hint">' + UI.esc(UI.T(`
- **Màn** · Tiếng Việt  
  `ui3.js:338 · var SEND_LANGS = { vi:`

### `webapp/read_meter.py` (1)

- **Máy chủ** · Cảnh báo đọc nhiều: tài khoản …{tail} đọc {n} lượt trong 1 giờ (ngưỡng {m}); đã làm chậm.  
  `read_meter.py:107 · ALERT_TEXT`

### `webapp/server.py` (16)

- **Máy chủ** · Tài khoản đang bị khoá hoặc tạm khoá, chưa thao tác này được. Gõ /hotro trong chat bot để được hỗ trợ.  
  `server.py:255 · khoá «error_vi»`
- **Máy chủ** · Tài khoản chưa đăng ký. Mở bot TrueNest và bấm /start trước nhé.  
  `server.py:294 · khoá «error_vi»`
- **Máy chủ** · Bill đã gửi, đang chờ duyệt. Duyệt xong em nhắn trong bot.  
  `server.py:1145 · khoá «error_vi»`
- **Máy chủ** · Nội dung gửi lên phải là một đối tượng.  
  `server.py:1381 · payload['error_vi']`
- **Máy chủ** · Deal này đã xác nhận nộp phí rồi.  
  `server.py:1500 · khoá «error_vi»`
- **Máy chủ** · Giao dịch này không có phí giới thiệu phải trả.  
  `server.py:1503 · khoá «error_vi»`
- **Máy chủ** · Deal này đã xác nhận nộp phí rồi.  
  `server.py:1512 · khoá «error_vi»`
- **Máy chủ** · Giao dịch này không có phí giới thiệu phải trả.  
  `server.py:1515 · khoá «error_vi»`
- **Máy chủ** · Chưa cấu hình admin nhận bill.  
  `server.py:1536 · khoá «error_vi»`
- **Máy chủ** · Chưa gửi được bill cho admin. Thử lại sau ít phút.  
  `server.py:1539 · khoá «error_vi»`
- **Máy chủ** · Không có phí quá hạn nào cần thanh toán.  
  `server.py:1571 · khoá «error_vi»`
- **Máy chủ** · Đã gửi admin xem tay 3 lần trong 1 giờ. Thử lại sau ít phút.  
  `server.py:1581 · khoá «error_vi»`
- **Máy chủ** · Chưa cấu hình admin nhận bill.  
  `server.py:1603 · khoá «error_vi»`
- **Máy chủ** · Chưa gửi được bill cho admin. Thử lại sau ít phút.  
  `server.py:1606 · khoá «error_vi»`
- **Máy chủ** · Chưa cấu hình admin nhận bill.  
  `server.py:1674 · khoá «error_vi»`
- **Máy chủ** · Chưa gửi được bill cho admin. Thử lại sau ít phút.  
  `server.py:1676 · khoá «error_vi»`

## Quản trị · mini app


### `webapp/static/v3/pages-admin-brokers3.js` (100)

- **Màn** · Tất cả  
  `pages-admin-brokers3.js:12 · var FILTERS = [['all',`
- **Màn** · Đang hoạt động  
  `pages-admin-brokers3.js:12 ·  FILTERS = [['all', 'Tất cả', 'all'], ['active',`
- **Màn** · Cần chú ý  
  `pages-admin-brokers3.js:12 · ', 'Đang hoạt động', 'active_7d'], ['attention',`
- **Màn** · Dùng thử  
  `pages-admin-brokers3.js:13 · var TIER = { premium: 'Premium', trial:`
- **Màn** · Miễn phí  
  `pages-admin-brokers3.js:13 · = { premium: 'Premium', trial: 'Dùng thử', free:`
- **Màn** · Môi giới  
  `pages-admin-brokers3.js:15 · var HEAD = [`
- **Màn** · Gói  
  `pages-admin-brokers3.js:15 · var HEAD = ['Môi giới',`
- **Màn** · Hoạt động cuối  
  `pages-admin-brokers3.js:15 · var HEAD = ['Môi giới', 'Gói',`
- **Màn** · Đăng / tổng  
  `pages-admin-brokers3.js:15 · var HEAD = ['Môi giới', 'Gói', 'Hoạt động cuối',`
- **Màn** · Mới 7 ngày  
  `pages-admin-brokers3.js:15 · i giới', 'Gói', 'Hoạt động cuối', 'Đăng / tổng',`
- **Màn** · Gửi khách  
  `pages-admin-brokers3.js:15 · , 'Hoạt động cuối', 'Đăng / tổng', 'Mới 7 ngày',`
- **Màn** · Khách  
  `pages-admin-brokers3.js:15 · cuối', 'Đăng / tổng', 'Mới 7 ngày', 'Gửi khách',`
- **Màn** · Lịch đặt / xem  
  `pages-admin-brokers3.js:15 · ăng / tổng', 'Mới 7 ngày', 'Gửi khách', 'Khách',`
- **Màn** · Trễ · khách riêng  
  `pages-admin-brokers3.js:15 · 7 ngày', 'Gửi khách', 'Khách', 'Lịch đặt / xem',`
- **Màn** · Trễ · khách TrueNest  
  `pages-admin-brokers3.js:15 ·  'Khách', 'Lịch đặt / xem', 'Trễ · khách riêng',`
- **Màn** · Cảnh báo  
  `pages-admin-brokers3.js:15 ·  · khách riêng', 'Trễ · khách TrueNest', 'Deal',`
- **Màn** · Trang này chỉ dành cho quản trị  
  `pages-admin-brokers3.js:24 · if (e && e.status === 403) return UI.msg('lock',`
- **Màn** · Tài khoản này không có quyền xem màn này.  
  `pages-admin-brokers3.js:24 · I.msg('lock', 'Trang này chỉ dành cho quản trị',`
- **Màn** · danh sách  
  `pages-admin-brokers3.js:25 · n U3.loadError(typeof what === 'string' ? what :`
- **Màn** · phút trước  
  `pages-admin-brokers3.js:30 · (h < 1) return Math.max(1, Math.round(h * 60)) +`
- **Màn** · giờ trước  
  `pages-admin-brokers3.js:31 · if (h < 24) return Math.round(h) +`
- **Màn** · ngày trước  
  `pages-admin-brokers3.js:32 · return Math.floor(h / 24) +`
- **Màn** · Môi giới  
  `pages-admin-brokers3.js:60 · '<b class="adm-brokers__name">' + esc(b.name ||`
- **Màn** · đang đăng  
  `pages-admin-brokers3.js:65 · adm-brokers__open"><b>' + num(b.listings_open) +`
- **Màn** · % tổng  
  `pages-admin-brokers3.js:88 · ll > 0 ? Math.round(t.active_7d / t.all * 100) +`
- **Màn** · Tổng môi giới  
  `pages-admin-brokers3.js:89 · lass="adm-brokers__tiles" data-b-tiles>' + tile(`
- **Màn** · đã đăng ký  
  `pages-admin-brokers3.js:89 · -tiles>' + tile('Tổng môi giới', 'users', t.all,`
- **Màn** · Hoạt động 7 ngày  
  `pages-admin-brokers3.js:90 · tile(`
- **Màn** · sắp hết hạn  
  `pages-admin-brokers3.js:91 · um', 'crown', t.premium, (t.premium_soon || 0) +`
- **Màn** · dùng thử  
  `pages-admin-brokers3.js:91 · oon || 0) + ' sắp hết hạn · ' + (t.trial || 0) +`
- **Màn** · Cần chú ý  
  `pages-admin-brokers3.js:92 · tile(`
- **Màn** · có ít nhất 1 nhãn cảnh báo  
  `pages-admin-brokers3.js:92 · tile('Cần chú ý', 'alert', t.attention,`
- **Màn** · " placeholder="Tìm theo tên hoặc số điện thoại" autocomplete="off" aria-label="Tìm môi giới">  
  `pages-admin-brokers3.js:100 · type="search" data-brokers-q value="' + esc(q) +`
- **Màn** · Cột phải: số căn đang đăng. Nhãn «Cần chú ý»: nợ phí quá hạn, im quá số ngày đã đặt, có tin bị báo sai chưa xử lý, bỏ lỡ khách TrueNest, sót deal, lịch xem quá giờ chưa ghi kết quả, điểm khách chấm thấp, hoặc Premium sắp hết hạn.  
  `pages-admin-brokers3.js:103 · return`
- **Màn** · Nhãn «Ngoài nhóm» cho biết môi giới đã rời nhóm thử nghiệm.  
  `pages-admin-brokers3.js:104 · (ready && ready.outside_group ?`
- **Màn** · Môi giới  
  `pages-admin-brokers3.js:111 · App.route('/admin/brokers',`
- **Màn** · Môi giới  
  `pages-admin-brokers3.js:113 · ctx.el.innerHTML = shell(title(`
- **Màn** · Chưa có môi giới nào  
  `pages-admin-brokers3.js:125 · .totals || !d.totals.all) return UI.msg('users',`
- **Màn** · Khi có người mở bot và đăng ký, họ sẽ hiện ở đây cùng số căn và hoạt động.  
  `pages-admin-brokers3.js:125 · ) return UI.msg('users', 'Chưa có môi giới nào',`
- **Màn** · Không tìm thấy  
  `pages-admin-brokers3.js:127 · return UI.msg('search',`
- **Màn** · Không có môi giới nào khớp «  
  `pages-admin-brokers3.js:127 · return UI.msg('search', 'Không tìm thấy', st.q ?`
- **Màn** · ». Thử gõ một phần tên hoặc vài số cuối.  
  `pages-admin-brokers3.js:127 · q ? 'Không có môi giới nào khớp «' + esc(st.q) +`
- **Màn** · Không có môi giới nào khớp bộ lọc này.  
  `pages-admin-brokers3.js:127 · ) + '». Thử gõ một phần tên hoặc vài số cuối.' :`
- **Màn** · môi giới · hoạt động gần nhất trước  
  `pages-admin-brokers3.js:129 · <div class="adm-brokers__sec">' + num(d.total) +`
- **Màn** · môi giới đã đăng ký  
  `pages-admin-brokers3.js:135 · class="adm-brokers__sub">' + num(d.totals.all) +`
- **Màn** · danh sách  
  `pages-admin-brokers3.js:139 · what:`
- **Màn** · Xác nhận trễ  
  `pages-admin-brokers3.js:206 · hare_total && !late.renter_total)) return dtile(`
- **Màn** · chưa có buổi nào trong 30 ngày  
  `pages-admin-brokers3.js:206 · tal)) return dtile('Xác nhận trễ', 'clock', '—',`
- **Màn** · Xác nhận trễ  
  `pages-admin-brokers3.js:207 · return dtile(`
- **Màn** · khách riêng  
  `pages-admin-brokers3.js:207 · e_late) + ' <small>/ ' + num(late.share_total) +`
- **Màn** · khách TrueNest · 30 ngày  
  `pages-admin-brokers3.js:208 · .renter_late) + ' / ' + num(late.renter_total) +`
- **Màn** · đến  
  `pages-admin-brokers3.js:222 · === 'premium' ? 'Premium' + (b.tier_expires_at ?`
- **Màn** · Trong nhóm thử nghiệm  
  `pages-admin-brokers3.js:226 · ? 'open' : 'muted') + '">' + (b.group === 'in' ?`
- **Màn** · Ngoài nhóm thử nghiệm  
  `pages-admin-brokers3.js:226 ·  + (b.group === 'in' ? 'Trong nhóm thử nghiệm' :`
- **Màn** · Môi giới  
  `pages-admin-brokers3.js:228 · .name || 'MG', 56) + '<span><b>' + esc(b.name ||`
- **Màn** · ngày  
  `pages-admin-brokers3.js:229 · m gia ' + esc(dmy(b.joined_at)) + ' · ' + days +`
- **Màn** · Cần chú ý:  
  `pages-admin-brokers3.js:231 · rs__alert adm-brokers__o3">' + ic('alert', 20) +`
- **Màn** · Điện thoại  
  `pages-admin-brokers3.js:234 · iv class="adm-brokers__kv">' + ic('phone', 18) +`
- **Màn** · Kênh dùng  
  `pages-admin-brokers3.js:235 · ="adm-brokers__kv">' + ic('messageCircle', 18) +`
- **Màn** · Hoạt động cuối  
  `pages-admin-brokers3.js:236 · iv class="adm-brokers__kv">' + ic('clock', 18) +`
- **Màn** · Số liệu  
  `pages-admin-brokers3.js:238 · var tiles =`
- **Màn** · Căn đang đăng  
  `pages-admin-brokers3.js:239 · dtile(`
- **Màn** · trên tổng  
  `pages-admin-brokers3.js:239 · e('Căn đang đăng', 'home', num(b.listings_open),`
- **Màn** · căn  
  `pages-admin-brokers3.js:239 · gs_open), 'trên tổng ' + num(b.listings_total) +`
- **Màn** · Căn mới 7 ngày  
  `pages-admin-brokers3.js:240 · dtile(`
- **Màn** · căn trong 30 ngày  
  `pages-admin-brokers3.js:240 · um(b.listings_new_7d), num(b.listings_new_30d) +`
- **Màn** · Gửi khách  
  `pages-admin-brokers3.js:241 · dtile(`
- **Màn** · lần gửi trong 30 ngày  
  `pages-admin-brokers3.js:241 · dtile('Gửi khách', 'send', num(b.sends_30d),`
- **Màn** · Khách  
  `pages-admin-brokers3.js:242 · dtile(`
- **Màn** · đang theo dõi  
  `pages-admin-brokers3.js:242 · dtile('Khách', 'user', num(b.clients),`
- **Màn** · Lịch xem  
  `pages-admin-brokers3.js:243 · dtile(`
- **Màn** · đặt  
  `pages-admin-brokers3.js:243 · h xem', 'calendar', num(b.viewings_booked_30d) +`
- **Màn** · đã xem · 30 ngày  
  `pages-admin-brokers3.js:243 ·  <small>đặt</small>', num(b.viewings_done_30d) +`
- **Màn** · Deal đã chốt  
  `pages-admin-brokers3.js:245 · dtile(`
- **Màn** · từ khi tham gia  
  `pages-admin-brokers3.js:245 · dtile('Deal đã chốt', 'check', num(b.deals),`
- **Màn** · Nợ phí  
  `pages-admin-brokers3.js:246 · dtile(`
- **Màn** · chưa thanh toán  
  `pages-admin-brokers3.js:246 · ) + ' <small>tr</small>' : '0', debt.total_vnd ?`
- **Màn** · không nợ  
  `pages-admin-brokers3.js:246 · ll>' : '0', debt.total_vnd ? 'chưa thanh toán' :`
- **Màn** · Bị báo tin sai  
  `pages-admin-brokers3.js:247 · dtile(`
- **Màn** · chưa xử lý  
  `pages-admin-brokers3.js:247 · : 'alert', num(b.reports_open), b.reports_open ?`
- **Màn** · không có  
  `pages-admin-brokers3.js:247 · b.reports_open), b.reports_open ? 'chưa xử lý' :`
- **Màn** · Xem tiếp  
  `pages-admin-brokers3.js:249 · var navs =`
- **Màn** · Dòng thời gian  
  `pages-admin-brokers3.js:250 · /admin/timeline/broker/' + b.broker_id, 'clock',`
- **Màn** · Các cặp khách và môi giới này  
  `pages-admin-brokers3.js:250 · oker/' + b.broker_id, 'clock', 'Dòng thời gian',`
- **Màn** · Đánh giá  
  `pages-admin-brokers3.js:251 · broker_id, 'star' in UI.ICON ? 'star' : 'users',`
- **Màn** · lượt khách chấm  
  `pages-admin-brokers3.js:251 · r' : 'users', 'Đánh giá', rate.n ? num(rate.n) +`
- **Màn** · Chưa có lượt chấm nào  
  `pages-admin-brokers3.js:251 · iá', rate.n ? num(rate.n) + ' lượt khách chấm' :`
- **Màn** · Căn mới  
  `pages-admin-brokers3.js:256 · var CHARTS = [['new_listings',`
- **Màn** · Căn mới 30 ngày  
  `pages-admin-brokers3.js:256 · RTS = [['new_listings', 'Căn mới', '--acc-blue',`
- **Màn** · Gửi khách  
  `pages-admin-brokers3.js:256 · ới', '--acc-blue', 'Căn mới 30 ngày'], ['sends',`
- **Màn** · Gửi khách 30 ngày  
  `pages-admin-brokers3.js:256 · 0 ngày'], ['sends', 'Gửi khách', '--acc-orange',`
- **Màn** · Lịch xem đặt  
  `pages-admin-brokers3.js:256 · ange', 'Gửi khách 30 ngày'], ['viewings_booked',`
- **Màn** · Lịch xem 30 ngày  
  `pages-admin-brokers3.js:256 · viewings_booked', 'Lịch xem đặt', '--acc-green',`
- **Màn** · 30 ngày gần nhất (  
  `pages-admin-brokers3.js:259 · return`
- **Màn** · Cột đậm: 7 ngày gần nhất.  
  `pages-admin-brokers3.js:265 · }).join('') +`
- **Màn** · Môi giới  
  `pages-admin-brokers3.js:268 · n/brokers/:id', function (data) { return data ||`
- **Màn** · Môi giới  
  `pages-admin-brokers3.js:273 · ly">' + esc((data.broker && data.broker.name) ||`
- **Màn** · môi giới  
  `pages-admin-brokers3.js:275 · what:`
- **Màn** · môi giới  
  `pages-admin-brokers3.js:275 · IL, errorHtml: function (e) { return failHtml(e,`
- **Màn** · biểu đồ  
  `pages-admin-brokers3.js:279 · API.adminBrokerChart(id); }, chartsHtml, { what:`

### `webapp/static/v3/pages-admin-kho3.js` (321)

- **Màn** · Trang này chỉ dành cho quản trị  
  `pages-admin-kho3.js:32 · e && e.status === 403) return stateBlock('lock',`
- **Màn** · Tài khoản này không có quyền xem màn này.  
  `pages-admin-kho3.js:32 · Block('lock', 'Trang này chỉ dành cho quản trị',`
- **Màn** · ngày  
  `pages-admin-kho3.js:41 · return d >= 1 ? d +`
- **Màn** · giờ  
  `pages-admin-kho3.js:41 ·  + ' ngày' : Math.max(1, Math.floor(s / 3600)) +`
- **Màn** · Căn hộ  
  `pages-admin-kho3.js:48 · var TYPE_VI = { apartment:`
- **Màn** · Nhà  
  `pages-admin-kho3.js:48 ·  { apartment: 'Căn hộ', studio: 'Studio', house:`
- **Màn** · Biệt thự  
  `pages-admin-kho3.js:48 · 'Căn hộ', studio: 'Studio', house: 'Nhà', villa:`
- **Màn** · Phòng  
  `pages-admin-kho3.js:48 · 'Studio', house: 'Nhà', villa: 'Biệt thự', room:`
- **Màn** · Bắc  
  `pages-admin-kho3.js:51 · balcony_direction: { north:`
- **Màn** · Đông  
  `pages-admin-kho3.js:51 · y_direction: { north: 'Bắc', south: 'Nam', east:`
- **Màn** · Tây  
  `pages-admin-kho3.js:51 ·  north: 'Bắc', south: 'Nam', east: 'Đông', west:`
- **Màn** · Đông Bắc  
  `pages-admin-kho3.js:51 · th: 'Nam', east: 'Đông', west: 'Tây', northeast:`
- **Màn** · Đông Nam  
  `pages-admin-kho3.js:51 · , west: 'Tây', northeast: 'Đông Bắc', southeast:`
- **Màn** · Tây Nam  
  `pages-admin-kho3.js:51 · t: 'Đông Bắc', southeast: 'Đông Nam', southwest:`
- **Màn** · Tây Bắc  
  `pages-admin-kho3.js:51 · st: 'Đông Nam', southwest: 'Tây Nam', northwest:`
- **Màn** · Biển  
  `pages-admin-kho3.js:52 · view: { sea:`
- **Màn** · Sông  
  `pages-admin-kho3.js:52 · view: { sea: 'Biển', river:`
- **Màn** · Thành phố  
  `pages-admin-kho3.js:52 · view: { sea: 'Biển', river: 'Sông', city:`
- **Màn** · Núi  
  `pages-admin-kho3.js:52 · ển', river: 'Sông', city: 'Thành phố', mountain:`
- **Màn** · Cầu  
  `pages-admin-kho3.js:52 · ng', city: 'Thành phố', mountain: 'Núi', bridge:`
- **Màn** · Công viên/cây xanh  
  `pages-admin-kho3.js:52 · ố', mountain: 'Núi', bridge: 'Cầu', park_garden:`
- **Màn** · Hồ bơi  
  `pages-admin-kho3.js:52 ·  'Cầu', park_garden: 'Công viên/cây xanh', pool:`
- **Màn** · Hồ  
  `pages-admin-kho3.js:52 · den: 'Công viên/cây xanh', pool: 'Hồ bơi', lake:`
- **Màn** · Đường phố  
  `pages-admin-kho3.js:52 · n/cây xanh', pool: 'Hồ bơi', lake: 'Hồ', street:`
- **Màn** · Toàn cảnh  
  `pages-admin-kho3.js:52 · bơi', lake: 'Hồ', street: 'Đường phố', panorama:`
- **Màn** · Đầy đủ  
  `pages-admin-kho3.js:53 · furnishing: { full:`
- **Màn** · Cơ bản  
  `pages-admin-kho3.js:53 · furnishing: { full: 'Đầy đủ', basic:`
- **Màn** · Trống  
  `pages-admin-kho3.js:53 · shing: { full: 'Đầy đủ', basic: 'Cơ bản', empty:`
- **Màn** · Trống  
  `pages-admin-kho3.js:53 · 'Đầy đủ', basic: 'Cơ bản', empty: 'Trống', none:`
- **Màn** · Cho nuôi  
  `pages-admin-kho3.js:54 · pet_policy: { allowed:`
- **Màn** · Không cho nuôi  
  `pages-admin-kho3.js:54 · pet_policy: { allowed: 'Cho nuôi', not_allowed:`
- **Màn** · Chỉ thú nhỏ  
  `pages-admin-kho3.js:54 · uôi', not_allowed: 'Không cho nuôi', small_only:`
- **Màn** · Hỏi chủ nhà  
  `pages-admin-kho3.js:54 · Không cho nuôi', small_only: 'Chỉ thú nhỏ', ask:`
- **Màn** · Không cho nuôi  
  `pages-admin-kho3.js:54 · all_only: 'Chỉ thú nhỏ', ask: 'Hỏi chủ nhà', no:`
- **Màn** · Không cho nuôi  
  `pages-admin-kho3.js:54 ·  ask: 'Hỏi chủ nhà', no: 'Không cho nuôi', none:`
- **Màn** · Không cho nuôi  
  `pages-admin-kho3.js:54 · hông cho nuôi', none: 'Không cho nuôi', no_pets:`
- **Màn** · Cho nuôi  
  `pages-admin-kho3.js:54 · Không cho nuôi', no_pets: 'Không cho nuôi', yes:`
- **Màn** · Có  
  `pages-admin-kho3.js:55 · foreigner_ok: { yes:`
- **Màn** · Không  
  `pages-admin-kho3.js:55 · foreigner_ok: { yes: 'Có', no:`
- **Màn** · Cho xe điện  
  `pages-admin-kho3.js:56 · ev_policy: { allowed:`
- **Màn** · Không nhận xe điện  
  `pages-admin-kho3.js:56 · v_policy: { allowed: 'Cho xe điện', not_allowed:`
- **Màn** · Cho xe điện, không sạc  
  `pages-admin-kho3.js:56 ·  not_allowed: 'Không nhận xe điện', no_charging:`
- **Màn** · Dài hạn  
  `pages-admin-kho3.js:57 · lease_type: { long_term:`
- **Màn** · Ngắn hạn  
  `pages-admin-kho3.js:57 · lease_type: { long_term: 'Dài hạn', short_term:`
- **Màn** · Linh hoạt  
  `pages-admin-kho3.js:57 · rm: 'Dài hạn', short_term: 'Ngắn hạn', flexible:`
- **Màn** · Chung cư cao cấp  
  `pages-admin-kho3.js:58 · property_subtype: { lux_apt:`
- **Màn** · Căn hộ dịch vụ  
  `pages-admin-kho3.js:58 · ubtype: { lux_apt: 'Chung cư cao cấp', serviced:`
- **Màn** · Căn hộ mini  
  `pages-admin-kho3.js:58 ·  cao cấp', serviced: 'Căn hộ dịch vụ', mini_apt:`
- **Màn** · Nhà mặt tiền  
  `pages-admin-kho3.js:58 · se: 'Penthouse', duplex: 'Duplex', street_house:`
- **Màn** · Mặt tiền  
  `pages-admin-kho3.js:59 · alley_info: { frontage:`
- **Màn** · Hẻm ô tô  
  `pages-admin-kho3.js:59 · alley_info: { frontage: 'Mặt tiền', car_alley:`
- **Màn** · Hẻm xe máy  
  `pages-admin-kho3.js:59 · : 'Mặt tiền', car_alley: 'Hẻm ô tô', moto_alley:`
- **Màn** · Hồ bơi  
  `pages-admin-kho3.js:60 · amenities: { pool:`
- **Màn** · Chỗ đậu xe  
  `pages-admin-kho3.js:60 · menities: { pool: 'Hồ bơi', gym: 'Gym', parking:`
- **Màn** · Ban công  
  `pages-admin-kho3.js:60 · ơi', gym: 'Gym', parking: 'Chỗ đậu xe', balcony:`
- **Màn** · Bếp  
  `pages-admin-kho3.js:60 · security: 'An ninh 24/7', wifi: 'Wifi', kitchen:`
- **Màn** · Điều hoà  
  `pages-admin-kho3.js:60 · An ninh 24/7', wifi: 'Wifi', kitchen: 'Bếp', ac:`
- **Màn** · Dọn phòng  
  `pages-admin-kho3.js:61 · cleaning:`
- **Màn** · Thang máy  
  `pages-admin-kho3.js:61 · cleaning: 'Dọn phòng', elevator:`
- **Màn** · Máy giặt  
  `pages-admin-kho3.js:61 ·  phòng', elevator: 'Thang máy', washing_machine:`
- **Màn** · Dịch vụ giặt  
  `pages-admin-kho3.js:61 · ', washing_machine: 'Máy giặt', laundry_service:`
- **Màn** · Máy sấy  
  `pages-admin-kho3.js:61 · y giặt', laundry_service: 'Dịch vụ giặt', dryer:`
- **Màn** · Sân thượng  
  `pages-admin-kho3.js:61 · ịch vụ giặt', dryer: 'Máy sấy', rooftop_terrace:`
- **Màn** · Sân vườn  
  `pages-admin-kho3.js:62 · garden:`
- **Màn** · Bồn tắm  
  `pages-admin-kho3.js:62 · garden: 'Sân vườn', bathtub:`
- **Màn** · Xông hơi/spa  
  `pages-admin-kho3.js:62 · rden: 'Sân vườn', bathtub: 'Bồn tắm', spa_sauna:`
- **Màn** · Máy giặt  
  `pages-admin-kho3.js:63 · washer:`
- **Màn** · Dịch vụ giặt  
  `pages-admin-kho3.js:63 · washer: 'Máy giặt', laundry:`
- **Màn** · Chỗ sạc xe điện  
  `pages-admin-kho3.js:63 · Máy giặt', laundry: 'Dịch vụ giặt', ev_charging:`
- **Màn** · View biển  
  `pages-admin-kho3.js:63 ·  giặt', ev_charging: 'Chỗ sạc xe điện', seaview:`
- **Màn** · View thành phố  
  `pages-admin-kho3.js:63 · hỗ sạc xe điện', seaview: 'View biển', cityview:`
- **Màn** · Đầy đủ  
  `pages-admin-kho3.js:65 · var WORD_VI = { full:`
- **Màn** · Cơ bản  
  `pages-admin-kho3.js:65 · var WORD_VI = { full: 'Đầy đủ', basic:`
- **Màn** · Không có  
  `pages-admin-kho3.js:65 · RD_VI = { full: 'Đầy đủ', basic: 'Cơ bản', none:`
- **Màn** · Trống  
  `pages-admin-kho3.js:65 · y đủ', basic: 'Cơ bản', none: 'Không có', empty:`
- **Màn** · Có  
  `pages-admin-kho3.js:65 · 'Cơ bản', none: 'Không có', empty: 'Trống', yes:`
- **Màn** · Không  
  `pages-admin-kho3.js:65 · none: 'Không có', empty: 'Trống', yes: 'Có', no:`
- **Màn** · Giá & phí  
  `pages-admin-kho3.js:68 · var GROUP_VI = { price:`
- **Màn** · Căn  
  `pages-admin-kho3.js:68 · var GROUP_VI = { price: 'Giá & phí', unit:`
- **Màn** · Điều kiện  
  `pages-admin-kho3.js:68 · P_VI = { price: 'Giá & phí', unit: 'Căn', terms:`
- **Màn** · Nội dung  
  `pages-admin-kho3.js:68 ·  phí', unit: 'Căn', terms: 'Điều kiện', content:`
- **Màn** · Liên hệ  
  `pages-admin-kho3.js:68 · erms: 'Điều kiện', content: 'Nội dung', contact:`
- **Màn** · Vị trí  
  `pages-admin-kho3.js:69 · GROUP_VI[LOC] =`
- **Màn** · Quận  
  `pages-admin-kho3.js:71 · var FIELD_VI = { district:`
- **Màn** · Phường  
  `pages-admin-kho3.js:71 · var FIELD_VI = { district: 'Quận', ward:`
- **Màn** · Loại nhà  
  `pages-admin-kho3.js:71 · district: 'Quận', ward: 'Phường', property_type:`
- **Màn** · Phòng ngủ  
  `pages-admin-kho3.js:71 · : 'Phường', property_type: 'Loại nhà', bedrooms:`
- **Màn** · Diện tích  
  `pages-admin-kho3.js:71 · bedrooms: 'Phòng ngủ', bathrooms: 'WC', area_m2:`
- **Màn** · Tầng  
  `pages-admin-kho3.js:71 · rooms: 'WC', area_m2: 'Diện tích', floor_number:`
- **Màn** · Nội thất  
  `pages-admin-kho3.js:71 · : 'Diện tích', floor_number: 'Tầng', furnishing:`
- **Màn** · Ngày trống  
  `pages-admin-kho3.js:72 · available_from:`
- **Màn** · Thuê tối thiểu  
  `pages-admin-kho3.js:72 · available_from: 'Ngày trống', min_lease_months:`
- **Màn** · Cọc  
  `pages-admin-kho3.js:72 · _lease_months: 'Thuê tối thiểu', deposit_months:`
- **Màn** · Thú cưng  
  `pages-admin-kho3.js:72 · ê tối thiểu', deposit_months: 'Cọc', pet_policy:`
- **Màn** · Phí quản lý  
  `pages-admin-kho3.js:72 · : 'Cọc', pet_policy: 'Thú cưng', management_fee:`
- **Màn** · Điện  
  `pages-admin-kho3.js:72 · anagement_fee: 'Phí quản lý', electricity_price:`
- **Màn** · Nước  
  `pages-admin-kho3.js:73 · water_price:`
- **Màn** · Ban công  
  `pages-admin-kho3.js:73 · water_price: 'Nước', balcony_direction:`
- **Màn** · Tiện ích  
  `pages-admin-kho3.js:73 · Nước', balcony_direction: 'Ban công', amenities:`
- **Màn** · Điểm nổi bật  
  `pages-admin-kho3.js:73 · : 'Ban công', amenities: 'Tiện ích', highlights:`
- **Màn** · Mô tả  
  `pages-admin-kho3.js:73 · n ích', highlights: 'Điểm nổi bật', description:`
- **Màn** · Có  
  `pages-admin-kho3.js:84 · if (v === true) return`
- **Màn** · Không  
  `pages-admin-kho3.js:85 · if (v === false) return`
- **Màn** · tháng  
  `pages-admin-kho3.js:87 · onths' || key === 'min_lease_months') return v +`
- **Màn** · ảnh  
  `pages-admin-kho3.js:88 · if (key === 'photo_count') return v +`
- **Màn** · Biểu đồ cột  
  `pages-admin-kho3.js:112 · adm-bars" role="img" aria-label="' + esc(aria ||`
- **Màn** · ≤ 7 ngày  
  `pages-admin-kho3.js:117 · return bars(vals, [`
- **Màn** · Số tin theo tuổi tin  
  `pages-admin-kho3.js:117 ·  ['≤ 7 ngày', '8–14', '15–30', '> 30'], 3, null,`
- **Màn** · Ngưỡng cũ  
  `pages-admin-kho3.js:118 · hint(`
- **Màn** · ngày: tin quá ngưỡng thì bot hỏi lại môi giới.  
  `pages-admin-kho3.js:118 · hint('Ngưỡng cũ ' + (threshold || 14) +`
- **Màn** · Ảnh cả nhóm  
  `pages-admin-kho3.js:135 · UI.sheet(`
- **Màn** · ảnh  
  `pages-admin-kho3.js:142 ·  letters[li] + ' · ' + (l.photos || []).length +`
- **Màn** · Tin này chưa có ảnh công khai.  
  `pages-admin-kho3.js:143 · '<div class="v3-adm-agal">' + cells + '</div>' :`
- **Màn** · Quay lại lưới ảnh  
  `pages-admin-kho3.js:152`
- **Màn** · " aria-label="Xem ảnh cả nhóm (  
  `pages-admin-kho3.js:177 · pe="button" class="v3-adm-gph" data-gal="' + i +`
- **Màn** · ảnh)">  
  `pages-admin-kho3.js:177 ·  + i + '" aria-label="Xem ảnh cả nhóm (' + cnt +`
- **Màn** · ảnh  
  `pages-admin-kho3.js:177 · hóm (' + cnt + ' ảnh)">' + imgs + '<em>' + cnt +`
- **Màn** · Nhóm  
  `pages-admin-kho3.js:178 · var body =`
- **Màn** · ">chờ  
  `pages-admin-kho3.js:178 · ' + (waitLate(g.first_seen) ? ' is-late' : '') +`
- **Màn** · mới  
  `pages-admin-kho3.js:179 · + groupLine2(g) + '</span>' + (g.notified ? '' :`
- **Màn** · Chấm cặp danh mục  
  `pages-admin-kho3.js:185 · ctx.el.innerHTML = shell(`
- **Màn** · nhóm  
  `pages-admin-kho3.js:192 ·  '<div class="v3-adm-cnt"><b>' + groups.length +`
- **Màn** · cặp chờ chấm  
  `pages-admin-kho3.js:192 · cnt"><b>' + groups.length + ' nhóm · ' + pairs +`
- **Màn** · đã chấm  
  `pages-admin-kho3.js:192 · chấm</b>' + dataLink('/admin/khoreview/labeled',`
- **Màn** · Chạm cụm ảnh để xem ảnh cả nhóm. Chạm dòng để chấm cặp đầu của nhóm. Máy chỉ gộp khi chắc chắn; các cặp này máy không chắc nên nhờ bạn xem.  
  `pages-admin-kho3.js:194 · hint(`
- **Màn** · danh sách cặp  
  `pages-admin-kho3.js:195 · }, { what:`
- **Màn** · danh sách cặp  
  `pages-admin-kho3.js:195 · ặp', skeleton: skeleton(5), errorHtml: failHtml(`
- **Màn** · Không còn cặp nào chờ chấm  
  `pages-admin-kho3.js:196 · empty: stateBlock('check',`
- **Màn** · Bot sẽ nhắn khi đủ 5 nhóm.  
  `pages-admin-kho3.js:196 · tateBlock('check', 'Không còn cặp nào chờ chấm',`
- **Màn** · Xem các cặp đã chấm  
  `pages-admin-kho3.js:196 · cnt--c">' + dataLink('/admin/khoreview/labeled',`
- **Màn** · Chấm cặp danh mục  
  `pages-admin-kho3.js:205 · App.route('/admin/khoreview',`
- **Màn** · Cùng căn  
  `pages-admin-kho3.js:210 · var LBL_VI = { same:`
- **Màn** · Khác căn  
  `pages-admin-kho3.js:210 · var LBL_VI = { same: 'Cùng căn', different:`
- **Màn** · Đã chấm gần đây  
  `pages-admin-kho3.js:213 · ctx.el.innerHTML = shell(`
- **Màn** · Tất cả  
  `pages-admin-kho3.js:216 · segEl.innerHTML = segBar('data-lf', [['all',`
- **Màn** · Cùng căn  
  `pages-admin-kho3.js:216 · ['all', 'Tất cả ' + (counts.all || 0)], ['same',`
- **Màn** · Khác căn  
  `pages-admin-kho3.js:216 · 'Cùng căn ' + (counts.same || 0)], ['different',`
- **Màn** · trường đổi:  
  `pages-admin-kho3.js:223 · var chg = it.changed_after ?`
- **Màn** · đổi sau khi chấm  
  `pages-admin-kho3.js:226 · pill: it.changed_after ?`
- **Màn** · Đổi sau khi chấm: tin nguồn đã đổi một trường bạn từng chọn, nên cặp quay lại đây để xem lại. Chạm một dòng để chấm lại hoặc Gỡ gộp.  
  `pages-admin-kho3.js:227 · })) + hint(`
- **Màn** · danh sách đã chấm  
  `pages-admin-kho3.js:228 · }, { what:`
- **Màn** · danh sách đã chấm  
  `pages-admin-kho3.js:228 · ấm', skeleton: skeleton(4), errorHtml: failHtml(`
- **Màn** · Chưa có cặp nào được chấm  
  `pages-admin-kho3.js:229 · empty: stateBlock('doc',`
- **Màn** · Cặp bạn chấm Cùng căn hoặc Khác căn sẽ hiện ở đây.  
  `pages-admin-kho3.js:229 · : stateBlock('doc', 'Chưa có cặp nào được chấm',`
- **Màn** · Cặp đã chấm  
  `pages-admin-kho3.js:238 · UI.sheet(`
- **Màn** · Mở cặp để chấm lại  
  `pages-admin-kho3.js:239 · ass="v3-adm-hint"><span>' + esc(it.line || '') +`
- **Màn** · Gỡ gộp  
  `pages-admin-kho3.js:240 · (it.label === 'same' ?`
- **Màn** · Gỡ gộp? Hai tin tách lại thành hai căn trên danh mục và cặp quay về hàng chờ chấm.  
  `pages-admin-kho3.js:244 · PF.confirm(`
- **Màn** · Đã gỡ gộp  
  `pages-admin-kho3.js:246 ·  () { PF.haptic.success(); sh.close(); UI.toast(`
- **Màn** · Đã chấm gần đây  
  `pages-admin-kho3.js:254 · App.route('/admin/khoreview/labeled',`
- **Màn** · Tình hình danh mục  
  `pages-admin-kho3.js:260 · ctx.el.innerHTML = shell(`
- **Màn** · Quét lần cuối  
  `pages-admin-kho3.js:262 · var tick = s.last_tick_at ?`
- **Màn** · Chưa quét lần nào  
  `pages-admin-kho3.js:262 · at ? 'Quét lần cuối ' + UI.ago(s.last_tick_at) :`
- **Màn** · Tin trên danh mục  
  `pages-admin-kho3.js:263 · var out = '<div class="v3-tiles">' + tile(`
- **Màn** · bản sao đang hiện  
  `pages-admin-kho3.js:263 · e('Tin trên danh mục', nf.format(s.copies || 0),`
- **Màn** · Căn thật  
  `pages-admin-kho3.js:263 · mat(s.copies || 0), 'bản sao đang hiện') + tile(`
- **Màn** · Nhóm đã gộp  
  `pages-admin-kho3.js:264 · tile(`
- **Màn** · bản sao  
  `pages-admin-kho3.js:264 · _groups || 0), nf.format(s.merged_copies || 0) +`
- **Màn** · Tỷ lệ gộp  
  `pages-admin-kho3.js:264 · rmat(s.merged_copies || 0) + ' bản sao') + tile(`
- **Màn** · trên tổng bản sao  
  `pages-admin-kho3.js:264 ·  gộp', pct(s.merged_copies || 0, s.copies || 0),`
- **Màn** · Căn thật =  
  `pages-admin-kho3.js:265 · hint(`
- **Màn** · . Nhóm đã gộp là nhóm danh mục có từ 2 bản sao.  
  `pages-admin-kho3.js:265 · | 0) + ' + ' + nf.format(s.merged_groups || 0) +`
- **Màn** · Hàng chờ chấm  
  `pages-admin-kho3.js:266 · out += UI.sec(`
- **Màn** · Chấm cặp danh mục  
  `pages-admin-kho3.js:267 · w({ to: '/admin/khoreview', icon: 'grid', label:`
- **Màn** · cặp chờ chấm · cũ nhất  
  `pages-admin-kho3.js:267 · ', sub: s.open_pairs ? nf.format(s.open_pairs) +`
- **Màn** · ngày  
  `pages-admin-kho3.js:267 · ặp chờ chấm · cũ nhất ' + (s.oldest_days || 0) +`
- **Màn** · không còn cặp nào chờ  
  `pages-admin-kho3.js:267 · m · cũ nhất ' + (s.oldest_days || 0) + ' ngày' :`
- **Màn** · nhóm  
  `pages-admin-kho3.js:267 · p nào chờ', val: nf.format(s.open_groups || 0) +`
- **Màn** · Đã chấm gần đây  
  `pages-admin-kho3.js:268 · /admin/khoreview/labeled', icon: 'check', label:`
- **Màn** · Cùng căn  
  `pages-admin-kho3.js:268 · ', icon: 'check', label: 'Đã chấm gần đây', sub:`
- **Màn** · Khác căn  
  `pages-admin-kho3.js:268 · : 'Cùng căn ' + nf.format(s.labeled_same || 0) +`
- **Màn** · Tin mới vào danh mục (14 ngày)  
  `pages-admin-kho3.js:271 · out += UI.sec(`
- **Màn** · Số tin mới vào danh mục theo ngày  
  `pages-admin-kho3.js:271 · ars(s.new_14d, lbls, s.new_14d.length - 1, null,`
- **Màn** · Bot ops đã sẵn sàng  
  `pages-admin-kho3.js:273 · s_ready ? 'check' : 'bell', label: s.ops_ready ?`
- **Màn** · Chưa cấu hình bot ops  
  `pages-admin-kho3.js:273 · l', label: s.ops_ready ? 'Bot ops đã sẵn sàng' :`
- **Màn** · Báo cáo 08:00 giờ VN mỗi ngày  
  `pages-admin-kho3.js:273 · g' : 'Chưa cấu hình bot ops', sub: s.ops_ready ?`
- **Màn** · Thiếu OPS_BOT_TOKEN nên bot chưa nhắn bạn khi đủ 5 nhóm; vẫn chấm được ở mini app này.  
  `pages-admin-kho3.js:274 · if (!s.ops_ready) out += hint(`
- **Màn** · tình hình danh mục  
  `pages-admin-kho3.js:276 · }, { what:`
- **Màn** · tình hình danh mục  
  `pages-admin-kho3.js:276 · ục', skeleton: skeleton(4), errorHtml: failHtml(`
- **Màn** · Tình hình danh mục  
  `pages-admin-kho3.js:279 · App.route('/admin/khostock',`
- **Màn** · mới hỏi  
  `pages-admin-kho3.js:284 · var ASK_VI = { new:`
- **Màn** · đã nhắc  
  `pages-admin-kho3.js:284 · var ASK_VI = { new: 'mới hỏi', reminded:`
- **Màn** · đang ẩn  
  `pages-admin-kho3.js:284 · = { new: 'mới hỏi', reminded: 'đã nhắc', hidden:`
- **Màn** · Tin cũ đang hỏi lại  
  `pages-admin-kho3.js:286 · ctx.el.innerHTML = shell(`
- **Màn** · Chờ xác nhận  
  `pages-admin-kho3.js:290 · buckets || {}, d.threshold_days) + tiles3([tile(`
- **Màn** · chưa nhắc  
  `pages-admin-kho3.js:290 · [tile('Chờ xác nhận', nf.format(d.waiting || 0),`
- **Màn** · Sắp ẩn  
  `pages-admin-kho3.js:290 · , nf.format(d.waiting || 0), 'chưa nhắc'), tile(`
- **Màn** · đã nhắc, chờ 3 ngày  
  `pages-admin-kho3.js:290 · c'), tile('Sắp ẩn', nf.format(d.will_hide || 0),`
- **Màn** · Đang ẩn  
  `pages-admin-kho3.js:290 · c, chờ 3 ngày', d.will_hide ? 'hot' : ''), tile(`
- **Màn** · vì quá hạn  
  `pages-admin-kho3.js:290 ·  tile('Đang ẩn', nf.format(d.hidden_stale || 0),`
- **Màn** · Báo trái nhau (  
  `pages-admin-kho3.js:292 · out += UI.sec(`
- **Màn** · báo Đã thuê  
  `pages-admin-kho3.js:293 · var counts = (x.rented != null ? x.rented +`
- **Màn** · báo Còn trống  
  `pages-admin-kho3.js:293 · ) + (x.available != null ? ' · ' + x.available +`
- **Màn** · Một căn bị báo trái nhau  
  `pages-admin-kho3.js:294 · + '"', icon: 'alert', label: x.line || x.text ||`
- **Màn** · Căn đã ẩn khỏi danh mục  
  `pages-admin-kho3.js:294 · t || 'Một căn bị báo trái nhau', sub: (counts ||`
- **Màn** · hiện lại ›  
  `pages-admin-kho3.js:294 · sub: (counts || 'Căn đã ẩn khỏi danh mục'), val:`
- **Màn** · Hai môi giới báo ngược nhau trong 7 ngày nên căn bị ẩn khỏi danh mục tới khi bạn quyết.  
  `pages-admin-kho3.js:295 · })) + hint(`
- **Màn** · Đang hỏi lại môi giới (  
  `pages-admin-kho3.js:298 · out += UI.sec(`
- **Màn** · đang ẩn  
  `pages-admin-kho3.js:300 · var hide = r.state === 'hidden' ?`
- **Màn** · ẩn sau  
  `pages-admin-kho3.js:300 ·  'hidden' ? 'đang ẩn' : r.hide_in_days != null ?`
- **Màn** · ngày  
  `pages-admin-kho3.js:300 · e_in_days != null ? 'ẩn sau ' + r.hide_in_days +`
- **Màn** · ngày chưa xác nhận  
  `pages-admin-kho3.js:301 · d || '', sub: [r.age_days != null ? r.age_days +`
- **Màn** · Không có tin nào đang hỏi lại  
  `pages-admin-kho3.js:303 · })) : stateBlock('check',`
- **Màn** · Mọi tin trên danh mục đều còn mới.  
  `pages-admin-kho3.js:303 · eBlock('check', 'Không có tin nào đang hỏi lại',`
- **Màn** · Tin quá  
  `pages-admin-kho3.js:304 · return out + hint(`
- **Màn** · ngày chưa xác nhận thì bot hỏi môi giới; nhắc sau 2 ngày, ẩn sau 3 ngày nữa. Môi giới bấm Còn trống là tin hiện lại ngay.  
  `pages-admin-kho3.js:304 · t + hint('Tin quá ' + (d.threshold_days || 14) +`
- **Màn** · tin cũ  
  `pages-admin-kho3.js:305 · }, { what:`
- **Màn** · tin cũ  
  `pages-admin-kho3.js:305 · cũ', skeleton: skeleton(4), errorHtml: failHtml(`
- **Màn** · Hiện lại căn này trên danh mục? Bot sẽ không báo lại với cùng các câu trả lời đó.  
  `pages-admin-kho3.js:310 · PF.confirm(`
- **Màn** · Đã hiện lại căn trên danh mục  
  `pages-admin-kho3.js:312 · hen(function () { PF.haptic.success(); UI.toast(`
- **Màn** · Tin cũ đang hỏi lại  
  `pages-admin-kho3.js:317 · App.route('/admin/khoage',`
- **Màn** · Lượt khách theo ngày  
  `pages-admin-kho3.js:332 · return bars(vals, null, vals.length - 1, ax,`
- **Màn** · Số liệu danh mục  
  `pages-admin-kho3.js:336 · ctx.el.innerHTML = shell(`
- **Màn** · 7 ngày  
  `pages-admin-kho3.js:338 · g() { segEl.innerHTML = segBar('data-md', [['7',`
- **Màn** · 30 ngày  
  `pages-admin-kho3.js:338 · TML = segBar('data-md', [['7', '7 ngày'], ['30',`
- **Màn** · Phễu: từ xem danh mục tới chốt thuê  
  `pages-admin-kho3.js:343 · var out = UI.sec(`
- **Màn** · Mỗi bước đếm khách (hoặc yêu cầu) trong  
  `pages-admin-kho3.js:343 · danh mục tới chốt thuê') + funnelHtml(f) + hint(`
- **Màn** · ngày; số nhỏ là tỷ lệ so với bước trước.  
  `pages-admin-kho3.js:343 · hách (hoặc yêu cầu) trong ' + (m.days || days) +`
- **Màn** · Lượt khách theo ngày  
  `pages-admin-kho3.js:344 · if ((m.daily || []).length) out += UI.sec(`
- **Màn** · Căn được xem nhiều  
  `pages-admin-kho3.js:347 · out += UI.sec(`
- **Màn** · Nhiều người xem nhưng chưa ai liên hệ  
  `pages-admin-kho3.js:348 · abel: r.line || r.entry_id, sub: (r.no_contact ?`
- **Màn** · bấm liên hệ  
  `pages-admin-kho3.js:348 · g chưa ai liên hệ' : nf.format(r.contact || 0) +`
- **Màn** · xem → liên hệ  
  `pages-admin-kho3.js:348 · ) + ' · ' + pct(r.contact || 0, r.detail || 0) +`
- **Màn** · Theo quận  
  `pages-admin-kho3.js:351 · if ((m.by_district || []).length) out += UI.sec(`
- **Màn** · Số xem chi tiết → bấm liên hệ, tỷ lệ bên phải.  
  `pages-admin-kho3.js:351 · .sec('Theo quận') + hbars(m.by_district, 'name',`
- **Màn** · Theo mức giá  
  `pages-admin-kho3.js:352 · if ((m.by_price || []).length) out += UI.sec(`
- **Màn** · Cận dưới thuộc bậc trên: 10tr tính vào 10–15tr.  
  `pages-admin-kho3.js:352 · .sec('Theo mức giá') + hbars(m.by_price, 'band',`
- **Màn** · Theo nguồn vào  
  `pages-admin-kho3.js:354 · if (bs.length) out += UI.sec(`
- **Màn** · bấm liên hệ  
  `pages-admin-kho3.js:355 · vi || r.source, sub: nf.format(r.contact || 0) +`
- **Màn** · khách  
  `pages-admin-kho3.js:355 · isitors || 0), val: nf.format(r.visitors || 0) +`
- **Màn** · Không lưu IP thật, không cookie theo dõi. Khách nhận diện bằng mã băm đổi mỗi ngày.  
  `pages-admin-kho3.js:357 · return out + hint(`
- **Màn** · số liệu danh mục  
  `pages-admin-kho3.js:358 · }, { what:`
- **Màn** · số liệu danh mục  
  `pages-admin-kho3.js:358 · ục', skeleton: skeleton(4), errorHtml: failHtml(`
- **Màn** · Chưa có số liệu  
  `pages-admin-kho3.js:359 · empty: stateBlock('chart',`
- **Màn** · Khi khách bắt đầu xem trang danh mục, phễu và biểu đồ sẽ hiện ở đây.  
  `pages-admin-kho3.js:359 · empty: stateBlock('chart', 'Chưa có số liệu',`
- **Màn** · Số liệu danh mục  
  `pages-admin-kho3.js:366 · App.route('/admin/khometrics',`
- **Màn** · " aria-label="Xem ảnh  
  `pages-admin-kho3.js:389 · <button type="button" data-pg="' + s + ':' + i +`
- **Màn** · của  
  `pages-admin-kho3.js:389 · + ':' + i + '" aria-label="Xem ảnh ' + (i + 1) +`
- **Màn** · Ảnh chung  
  `pages-admin-kho3.js:390 · (i === 0 && common ?`
- **Màn** · Chưa có ảnh  
  `pages-admin-kho3.js:392 · an class="v3-adm-pc__none">' + ic('image', 26) +`
- **Màn** · ảnh  
  `pages-admin-kho3.js:396 · "v3-adm-pc__t">' + sideName(s) + ' · ' + total +`
- **Màn** · đăng  
  `pages-admin-kho3.js:399 · ss="v3-adm-pc__s">' + esc(h.broker_name || '') +`
- **Màn** · ngày chưa xác nhận  
  `pages-admin-kho3.js:400 · an class="v3-adm-pc__s is-late">' + h.age_days +`
- **Màn** · sẽ bổ sung từ  
  `pages-admin-kho3.js:404 · xtra = empty && row.choosable && eff === other ?`
- **Màn** · trống  
  `pages-admin-kho3.js:405 · && eff !== s ? ' is-off' : '') + '">' + (empty ?`
- **Màn** · " aria-label="Lấy từ  
  `pages-admin-kho3.js:412 · ) + '|' + s + '" aria-pressed="' + (eff === s) +`
- **Màn** · đăng  
  `pages-admin-kho3.js:421 · class="v3-adm-ch">' + esc(h.broker_name || '') +`
- **Màn** · ngày chưa xác nhận  
  `pages-admin-kho3.js:422 · s >= 14 ? ' is-late' : '') + '">' + h.age_days +`
- **Màn** · lệch  
  `pages-admin-kho3.js:431 · n>' + GROUP_VI[g] + ' <em>' + (d || e ? [d ? d +`
- **Màn** · thiếu  
  `pages-admin-kho3.js:431 · <em>' + (d || e ? [d ? d + ' lệch' : '', e ? e +`
- **Màn** · khớp hết  
  `pages-admin-kho3.js:431 · e + ' thiếu' : ''].filter(Boolean).join(' · ') :`
- **Màn** · Hai tin khớp hết các trường so sánh.  
  `pages-admin-kho3.js:433 · return out ||`
- **Màn** · Nhóm  
  `pages-admin-kho3.js:441 · return`
- **Màn** · cặp  
  `pages-admin-kho3.js:441 · s[idx]) + ' · ' + (gs[idx].pairs || []).length +`
- **Màn** · Nhóm trước  
  `pages-admin-kho3.js:441 · .length + ' cặp</span>' + nb(idx - 1, 'is-prev',`
- **Màn** · Nhóm sau  
  `pages-admin-kho3.js:441 ·  - 1, 'is-prev', 'Nhóm trước') + nb(idx + 1, '',`
- **Màn** · Cặp  
  `pages-admin-kho3.js:446 · s" data-qs>' + stripHtml(data.a.id, data.b.id) +`
- **Màn** · nhóm · Chạm ảnh để xem lớn  
  `pages-admin-kho3.js:446 · ' + data.pair.position + '/' + data.pair.total +`
- **Màn** · Máy nghi vì  
  `pages-admin-kho3.js:448 ·  ? '<div class="v3-adm-why">' + ic('help', 18) +`
- **Màn** · Tin hiện trên danh mục:  
  `pages-admin-kho3.js:449`
- **Màn** · ">Hiện  
  `pages-admin-kho3.js:450 · ton" class="v3-adm-pill" data-flip="' + flipTo +`
- **Màn** · So sánh từng trường · Xem ảnh cả nhóm (  
  `pages-admin-kho3.js:451`
- **Màn** · Chỉ hiện dòng lệch · <button type="button" class="switch" role="switch" data-dif aria-label="Chỉ hiện dòng lệch" aria-checked="  
  `pages-admin-kho3.js:452`
- **Màn** · Lệch (  
  `pages-admin-kho3.js:453`
- **Màn** · ) · Một bên trống (  
  `pages-admin-kho3.js:453 · span class="is-d">Lệch (' + (counts.diff || 0) +`
- **Màn** · Luôn theo tin hiện  
  `pages-admin-kho3.js:453 · mpty || 0) + ')</span><span>' + ic('lock', 13) +`
- **Màn** · Bạn đã chọn  
  `pages-admin-kho3.js:454 · (picked ?`
- **Màn** · trường khác tin hiện · Đặt lại theo tin hiện  
  `pages-admin-kho3.js:454 · s="v3-adm-sum"><span>Bạn đã chọn <b>' + picked +`
- **Màn** · Giá, ngày trống, SĐT và liên hệ luôn theo tin hiện trên danh mục, không lấy từ tin kia. Chọn Cùng căn để xem tóm tắt rồi xem trước tin gộp; chưa ghi hay đăng gì.  
  `pages-admin-kho3.js:456 · hint(`
- **Màn** · Chấm cặp danh mục  
  `pages-admin-kho3.js:472 · ctx.el.innerHTML = shell(`
- **Màn** · cặp tin  
  `pages-admin-kho3.js:475 · { what:`
- **Màn** · cặp tin  
  `pages-admin-kho3.js:476 · ta = null; App.refreshChrome(); return failHtml(`
- **Màn** · Đã bỏ qua cặp này  
  `pages-admin-kho3.js:484 · UI.toast(label === 'skip' ?`
- **Màn** · Đã ghi: hai tin khác căn  
  `pages-admin-kho3.js:484 · I.toast(label === 'skip' ? 'Đã bỏ qua cặp này' :`
- **Màn** · Bỏ qua  
  `pages-admin-kho3.js:513 · return { tertiary: { text:`
- **Màn** · Khác căn  
  `pages-admin-kho3.js:514 · secondary: { text:`
- **Màn** · Cùng căn  
  `pages-admin-kho3.js:515 · main: { text:`
- **Màn** · Chấm cặp danh mục  
  `pages-admin-kho3.js:518 · App.route('/admin/khoreview/:a/:b',`
- **Màn** · Tin gộp: các trường  
  `pages-admin-kho3.js:537 · ctx.el.innerHTML = shell(`
- **Màn** · bạn chọn từ  
  `pages-admin-kho3.js:546 · ', label: (x && x.label_vi) || lbl[k] || k, sub:`
- **Màn** · bổ sung từ  
  `pages-admin-kho3.js:550 · ', label: (x && x.label_vi) || lbl[k] || k, sub:`
- **Màn** · Chưa ghi, chưa đăng. · Danh mục vẫn hiện hai tin riêng. Tin gốc của hai môi giới không bị sửa.  
  `pages-admin-kho3.js:556 · = '<div class="v3-adm-note">' + ic('lock', 18) +`
- **Màn** · Tin gộp · bước 1/2  
  `pages-admin-kho3.js:557`
- **Màn** · ảnh  
  `pages-admin-kho3.js:560 · '<p>' + total +`
- **Màn** · , bỏ  
  `pages-admin-kho3.js:560 · '<p>' + total + ' ảnh' + (ph.dropped ?`
- **Màn** · ảnh trùng  
  `pages-admin-kho3.js:560 ·  + ' ảnh' + (ph.dropped ? ', bỏ ' + ph.dropped +`
- **Màn** · (tin hiện  
  `pages-admin-kho3.js:560 · ed ? ', bỏ ' + ph.dropped + ' ảnh trùng' : '') +`
- **Màn** · Bạn chọn khác tin hiện  
  `pages-admin-kho3.js:561 · if (chosen.length) html += mergeSec(`
- **Màn** · trường  
  `pages-admin-kho3.js:561 · ergeSec('Bạn chọn khác tin hiện', chosen.length,`
- **Màn** · Bổ sung từ  
  `pages-admin-kho3.js:562 · if (filled.length) html += mergeSec(`
- **Màn** · trường trống ở  
  `pages-admin-kho3.js:562 · ('Bổ sung từ ' + sideName(other), filled.length,`
- **Màn** · Không có trường nào đổi: danh mục dùng nguyên tin hiện (  
  `pages-admin-kho3.js:563 · (!chosen.length && !filled.length) html += hint(`
- **Màn** · Luôn theo tin hiện (  
  `pages-admin-kho3.js:564 · html += mergeSec(`
- **Màn** · trường  
  `pages-admin-kho3.js:564 · n (' + sideName(shownSide) + ')', locked.length,`
- **Màn** · Giá, SĐT, liên hệ môi giới và ngày trống chỉ lấy từ tin hiện trên danh mục. Lựa chọn từng trường được giữ cho tới khi tin nguồn đổi trường đó; khi tin nguồn đổi, trường về mặc định và cặp hiện ở Đã chấm gần đây với nhãn đổi sau khi chấm.  
  `pages-admin-kho3.js:565 · hint(`
- **Màn** · tóm tắt tin gộp  
  `pages-admin-kho3.js:567 · }, { what:`
- **Màn** · tóm tắt tin gộp  
  `pages-admin-kho3.js:567 · ộp', skeleton: skeleton(5), errorHtml: failHtml(`
- **Màn** · Sửa lựa chọn  
  `pages-admin-kho3.js:571 · return { secondary: { text:`
- **Màn** · Xem trước tin  
  `pages-admin-kho3.js:571 · ck: function () { App.back(); } }, main: { text:`
- **Màn** · Tin gộp: các trường  
  `pages-admin-kho3.js:574 · App.route('/admin/khoreview/:a/:b/merge',`
- **Màn** · Vị trí gần đúng  
  `pages-admin-kho3.js:588 ·  d.map = { level: 'ward', label: (e.map.label ||`
- **Màn** · mức phường  
  `pages-admin-kho3.js:588 · rd', label: (e.map.label || 'Vị trí gần đúng') +`
- **Màn** · Xem trước · bước 2/2 · Chưa đăng  
  `pages-admin-kho3.js:597 · return`
- **Màn** · bản sao gộp thành một tin trên danh mục  
  `pages-admin-kho3.js:598 · '<p class="v3-adm-cap">' + (e.copies || 2) +`
- **Màn** · Tin này chưa có ảnh công khai  
  `pages-admin-kho3.js:598 · thành một tin trên danh mục' + (ph.length ? '' :`
- **Màn** · Dựng đúng như trang danh mục khách thấy sau khi đăng (  
  `pages-admin-kho3.js:599 · hint(`
- **Màn** · ảnh). Chấm nhỏ chỉ admin thấy. Đăng lên danh mục ghi nhãn Cùng căn và gộp hai tin; gỡ lại được ở Đã chấm gần đây.  
  `pages-admin-kho3.js:599 · rang danh mục khách thấy sau khi đăng (' + nPh +`
- **Màn** · Đã đăng lên danh mục · Hai tin giờ hiện thành một căn trên trang danh mục cho thuê công khai.  
  `pages-admin-kho3.js:602 · rn '<div class="v3-adm-ok">' + ic('check', 44) +`
- **Màn** · Mã tin trên danh mục  
  `pages-admin-kho3.js:603 · lass="tn-rows">' + U3.row({ icon: 'home', label:`
- **Màn** · Còn  
  `pages-admin-kho3.js:604 · hint(left > 0 ?`
- **Màn** · cặp chờ chấm.  
  `pages-admin-kho3.js:604 · hint(left > 0 ? 'Còn ' + left +`
- **Màn** · Không còn cặp nào chờ chấm.  
  `pages-admin-kho3.js:604 · nt(left > 0 ? 'Còn ' + left + ' cặp chờ chấm.' :`
- **Màn** · Xem trước tin gộp  
  `pages-admin-kho3.js:608 · ctx.el.innerHTML = shell(`
- **Màn** · bản xem trước  
  `pages-admin-kho3.js:611 · { what:`
- **Màn** · bản xem trước  
  `pages-admin-kho3.js:611 · ớc', skeleton: skeleton(5), errorHtml: failHtml(`
- **Màn** · Đăng lên danh mục? Hai tin sẽ hiện thành một căn trên trang danh mục cho thuê công khai.  
  `pages-admin-kho3.js:613 · PF.confirm(`
- **Màn** · Cặp tiếp theo  
  `pages-admin-kho3.js:625 · if (posted) return { main: { text: left > 0 ?`
- **Màn** · Về danh sách  
  `pages-admin-kho3.js:625 · urn { main: { text: left > 0 ? 'Cặp tiếp theo' :`
- **Màn** · Sửa lựa chọn  
  `pages-admin-kho3.js:627 · return { secondary: { text:`
- **Màn** · Đăng lên danh mục  
  `pages-admin-kho3.js:627 · { App.back(); }, disabled: busy }, main: { text:`
- **Màn** · Xem trước tin gộp  
  `pages-admin-kho3.js:630 · App.route('/admin/khoreview/:a/:b/preview',`

### `webapp/static/v3/pages-admin-ops3.js` (143)

- **Màn** · Nghiêm trọng  
  `pages-admin-ops3.js:17 · var LEVEL = { crit:`
- **Màn** · Lỗi  
  `pages-admin-ops3.js:17 · var LEVEL = { crit: 'Nghiêm trọng', error:`
- **Màn** · Cảnh báo  
  `pages-admin-ops3.js:17 · EL = { crit: 'Nghiêm trọng', error: 'Lỗi', warn:`
- **Màn** · Thông tin  
  `pages-admin-ops3.js:17 · êm trọng', error: 'Lỗi', warn: 'Cảnh báo', info:`
- **Màn** · Cầu  
  `pages-admin-ops3.js:19 · CE = { bot: 'Bot', web: 'Web', ai: 'AI', bridge:`
- **Màn** · Hàng đợi gửi  
  `pages-admin-ops3.js:19 · t', web: 'Web', ai: 'AI', bridge: 'Cầu', outbox:`
- **Màn** · Thanh toán  
  `pages-admin-ops3.js:19 · ', bridge: 'Cầu', outbox: 'Hàng đợi gửi', money:`
- **Màn** · Hệ thống  
  `pages-admin-ops3.js:19 · ox: 'Hàng đợi gửi', money: 'Thanh toán', system:`
- **Màn** · Trang khách /s/  
  `pages-admin-ops3.js:19 · n', system: 'Hệ thống', kho: 'Kho', renter_page:`
- **Màn** · Mở  
  `pages-admin-ops3.js:21 · var STATE = { open: [`
- **Màn** · Đã xử lý  
  `pages-admin-ops3.js:21 · var STATE = { open: ['Mở', 'open'], done: [`
- **Màn** · Bỏ qua  
  `pages-admin-ops3.js:21 · ở', 'open'], done: ['Đã xử lý', 'done'], skip: [`
- **Màn** · 1 giờ  
  `pages-admin-ops3.js:22 · var SINCE = { '1h':`
- **Màn** · Hôm nay  
  `pages-admin-ops3.js:22 · var SINCE = { '1h': '1 giờ', today:`
- **Màn** · 7 ngày  
  `pages-admin-ops3.js:22 · SINCE = { '1h': '1 giờ', today: 'Hôm nay', '7d':`
- **Màn** · 30 ngày  
  `pages-admin-ops3.js:22 · 1 giờ', today: 'Hôm nay', '7d': '7 ngày', '30d':`
- **Màn** · Gửi được  
  `pages-admin-ops3.js:23 · var RESULT = { ok:`
- **Màn** · Gửi lỗi  
  `pages-admin-ops3.js:23 · var RESULT = { ok: 'Gửi được', fail:`
- **Màn** · Cần xử lý  
  `pages-admin-ops3.js:24 · var TOPIC = { can_xu_ly:`
- **Màn** · Hệ thống  
  `pages-admin-ops3.js:24 · var TOPIC = { can_xu_ly: 'Cần xử lý', he_thong:`
- **Màn** · Báo cáo  
  `pages-admin-ops3.js:24 · _ly: 'Cần xử lý', he_thong: 'Hệ thống', bao_cao:`
- **Màn** · Cầu  
  `pages-admin-ops3.js:24 · ệ thống', bao_cao: 'Báo cáo', cung: 'Cung', cau:`
- **Màn** · Đang mở  
  `pages-admin-ops3.js:25 · var TABS = [['open',`
- **Màn** · Tất cả  
  `pages-admin-ops3.js:25 · var TABS = [['open', 'Đang mở'], ['all',`
- **Màn** · Theo môi giới  
  `pages-admin-ops3.js:25 ·  [['open', 'Đang mở'], ['all', 'Tất cả'], ['mg',`
- **Màn** · Tin đã gửi cho Khanh  
  `pages-admin-ops3.js:25 · l', 'Tất cả'], ['mg', 'Theo môi giới'], ['sent',`
- **Màn** · Hệ thống  
  `pages-admin-ops3.js:26 · var SYS =`
- **Màn** · Chủ nhật  
  `pages-admin-ops3.js:28 · var WD = [`
- **Màn** · Thứ hai  
  `pages-admin-ops3.js:28 · var WD = ['Chủ nhật',`
- **Màn** · Thứ ba  
  `pages-admin-ops3.js:28 · var WD = ['Chủ nhật', 'Thứ hai',`
- **Màn** · Thứ tư  
  `pages-admin-ops3.js:28 · var WD = ['Chủ nhật', 'Thứ hai', 'Thứ ba',`
- **Màn** · Thứ năm  
  `pages-admin-ops3.js:28 · WD = ['Chủ nhật', 'Thứ hai', 'Thứ ba', 'Thứ tư',`
- **Màn** · Thứ sáu  
  `pages-admin-ops3.js:28 · nhật', 'Thứ hai', 'Thứ ba', 'Thứ tư', 'Thứ năm',`
- **Màn** · Thứ bảy  
  `pages-admin-ops3.js:28 ·  hai', 'Thứ ba', 'Thứ tư', 'Thứ năm', 'Thứ sáu',`
- **Màn** · Hôm nay  
  `pages-admin-ops3.js:38 · Name(ts) { var n = daysAgo(ts); return n === 0 ?`
- **Màn** · Hôm qua  
  `pages-admin-ops3.js:38 · sAgo(ts); return n === 0 ? 'Hôm nay' : n === 1 ?`
- **Màn** · hôm nay  
  `pages-admin-ops3.js:41 · { var n = daysAgo(ts); return n === 0 ? hm(ts) +`
- **Màn** · hôm qua  
  `pages-admin-ops3.js:41 · === 0 ? hm(ts) + ' hôm nay' : n === 1 ? hm(ts) +`
- **Màn** · Hôm qua  
  `pages-admin-ops3.js:42 · daysAgo(ts); return n === 0 ? hm(ts) : n === 1 ?`
- **Màn** · Môi giới  
  `pages-admin-ops3.js:49 ·  who(e) { return e.broker_id ? (e.broker_name ||`
- **Màn** · Phiên đã hết hạn  
  `pages-admin-ops3.js:53 · if (e && e.status === 401) return UI.msg('lock',`
- **Màn** · Đóng mini app rồi mở lại từ bot ops để đăng nhập lại.  
  `pages-admin-ops3.js:53 · = 401) return UI.msg('lock', 'Phiên đã hết hạn',`
- **Màn** · Trang này chỉ dành cho quản trị  
  `pages-admin-ops3.js:54 · if (e && e.status === 403) return UI.msg('lock',`
- **Màn** · Tài khoản này không có quyền xem màn này.  
  `pages-admin-ops3.js:54 · I.msg('lock', 'Trang này chỉ dành cho quản trị',`
- **Màn** · Không còn sự kiện này  
  `pages-admin-ops3.js:55 ·  (e && e.status === 404) return UI.msg('search',`
- **Màn** · Sự kiện này không còn trong nhật ký.  
  `pages-admin-ops3.js:55 · return UI.msg('search', 'Không còn sự kiện này',`
- **Màn** · Không tải được  
  `pages-admin-ops3.js:56 · return UI.msg('wifi',`
- **Màn** · Mất kết nối mạng. Kiểm tra mạng rồi thử lại.  
  `pages-admin-ops3.js:56 · return UI.msg('wifi', 'Không tải được',`
- **Màn** · Thử lại  
  `pages-admin-ops3.js:57 · d add--quiet" data-retry>' + ic('refresh', 16) +`
- **Màn** · Môi giới  
  `pages-admin-ops3.js:76 · .broker_id, name = sys ? SYS : (g.broker_name ||`
- **Màn** · Không gắn môi giới  
  `pages-admin-ops3.js:79 · s__mgb"><b>' + esc(name) + '</b><span>' + (sys ?`
- **Màn** · sự kiện  
  `pages-admin-ops3.js:79 · g gắn môi giới · ' : '') + nf.format(g.events) +`
- **Màn** · lỗi  
  `pages-admin-ops3.js:79 · .events) + ' sự kiện · ' + nf.format(g.errors) +`
- **Màn** · đang mở  
  `pages-admin-ops3.js:81 · g.open ? '' : ' z') + '">' + nf.format(g.open) +`
- **Màn** · Chủ đề  
  `pages-admin-ops3.js:89 · var where = m.topic ?`
- **Màn** · Không chủ đề · bot môi giới  
  `pages-admin-ops3.js:89 · ' + (TOPIC[m.topic] || m.topic) + ' · bot ops' :`
- **Màn** · Lỗi:  
  `pages-admin-ops3.js:93 · (m.delivered === 'fail' ?`
- **Màn** · Gửi được  
  `pages-admin-ops3.js:95 · ? 'ok' : 'bad') + '">' + (m.delivered === 'ok' ?`
- **Màn** · Gửi lỗi  
  `pages-admin-ops3.js:95 · ') + '">' + (m.delivered === 'ok' ? 'Gửi được' :`
- **Màn** · Mức độ:  
  `pages-admin-ops3.js:118 · if (f.level) out.push(['level',`
- **Màn** · Nguồn:  
  `pages-admin-ops3.js:119 · if (f.source) out.push(['source',`
- **Màn** · Môi giới: Chỉ hệ thống  
  `pages-admin-ops3.js:120 · roker) out.push(['broker', f.broker === 'none' ?`
- **Màn** · Môi giới:  
  `pages-admin-ops3.js:120 · f.broker === 'none' ? 'Môi giới: Chỉ hệ thống' :`
- **Màn** · Thời gian:  
  `pages-admin-ops3.js:121 · if (f.since) out.push(['since',`
- **Màn** · Kết quả:  
  `pages-admin-ops3.js:122 · (tab === 'sent' && f.result) out.push(['result',`
- **Màn** · Bộ lọc  
  `pages-admin-ops3.js:138 · UI.sheet(`
- **Màn** · Mọi môi giới  
  `pages-admin-ops3.js:142 · var mg = [chip(`
- **Màn** · Chỉ hệ thống  
  `pages-admin-ops3.js:142 · raft.broker, 'data-k="broker" data-v=""'), chip(`
- **Màn** · Chọn môi giới ▾  
  `pages-admin-ops3.js:144 · mg.push(chip(`
- **Màn** · Đang tải…  
  `pages-admin-ops3.js:146 · if (brokers === null) mg.push(`
- **Màn** · Môi giới  
  `pages-admin-ops3.js:148 · ing(draft.broker)) mg.push(chip(b.broker_name ||`
- **Màn** · Mức độ  
  `pages-admin-ops3.js:152 · grp(`
- **Màn** · Mọi mức  
  `pages-admin-ops3.js:152 · grp('Mức độ', [chip(`
- **Màn** · Nguồn  
  `pages-admin-ops3.js:153 · grp(`
- **Màn** · Mọi nguồn  
  `pages-admin-ops3.js:153 · grp('Nguồn', [chip(`
- **Màn** · Môi giới  
  `pages-admin-ops3.js:154 · grp(`
- **Màn** · Thời gian  
  `pages-admin-ops3.js:155 · grp(`
- **Màn** · Mọi lúc  
  `pages-admin-ops3.js:155 · grp('Thời gian', [chip(`
- **Màn** · Kết quả  
  `pages-admin-ops3.js:156 · (state.tab === 'sent' ? grp(`
- **Màn** · Tất cả  
  `pages-admin-ops3.js:156 · (state.tab === 'sent' ? grp('Kết quả', [chip(`
- **Màn** · Gửi được  
  `pages-admin-ops3.js:156 · raft.result, 'data-k="result" data-v=""'), chip(`
- **Màn** · Gửi lỗi  
  `pages-admin-ops3.js:156 ·  === 'ok', 'data-k="result" data-v="ok"'), chip(`
- **Màn** · Xóa bộ lọc · Áp dụng  
  `pages-admin-ops3.js:157`
- **Màn** · Nhật ký vận hành  
  `pages-admin-ops3.js:185 · App.route('/admin/ops',`
- **Màn** · Nhật ký vận hành  
  `pages-admin-ops3.js:187 · ctx.el.innerHTML = shell(`
- **Màn** · sự kiện đang mở  
  `pages-admin-ops3.js:197 · var label = { open:`
- **Màn** · sự kiện  
  `pages-admin-ops3.js:197 · var label = { open: ' sự kiện đang mở', all:`
- **Màn** · môi giới có sự kiện  
  `pages-admin-ops3.js:197 · { open: ' sự kiện đang mở', all: ' sự kiện', mg:`
- **Màn** · tin bot ops đã gửi  
  `pages-admin-ops3.js:197 · l: ' sự kiện', mg: ' môi giới có sự kiện', sent:`
- **Màn** · giờ Việt Nam  
  `pages-admin-ops3.js:199 · '<b>' + nf.format(total) + '</b>' + esc(label) +`
- **Màn** · " data-filter aria-label="Bộ lọc  
  `pages-admin-ops3.js:200 · n" class="adm-ops__fbtn' + (n ? ' is-on' : '') +`
- **Màn** · , đang bật  
  `pages-admin-ops3.js:200 ·  '') + '" data-filter aria-label="Bộ lọc' + (n ?`
- **Màn** · Lọc  
  `pages-admin-ops3.js:200 · + (n ? ', đang bật ' + n : '') + '">' + FUNNEL +`
- **Màn** · " aria-label="Bỏ lọc  
  `pages-admin-ops3.js:204 · utton" class="adm-ops__achip" data-x="' + x[0] +`
- **Màn** · Không có sự kiện khớp bộ lọc  
  `pages-admin-ops3.js:214 · ? UI.msg('search',`
- **Màn** · Bỏ bớt bộ lọc để xem thêm.  
  `pages-admin-ops3.js:214 · UI.msg('search', 'Không có sự kiện khớp bộ lọc',`
- **Màn** · Chưa có sự kiện nào  
  `pages-admin-ops3.js:215 · UI.msg('list' in UI.ICON ? 'list' : 'clipboard',`
- **Màn** · Mỗi lỗi hoặc cảnh báo của hệ thống sẽ được ghi ở đây.  
  `pages-admin-ops3.js:215 · N ? 'list' : 'clipboard', 'Chưa có sự kiện nào',`
- **Màn** · Chỉ hiện 200 mục mới nhất; dùng Lọc để xem cũ hơn.  
  `pages-admin-ops3.js:222 · return html + (d.more ?`
- **Màn** · nhật ký vận hành  
  `pages-admin-ops3.js:225 · { what:`
- **Màn** · Tín hiệu  
  `pages-admin-ops3.js:244 · var TECH = { signal:`
- **Màn** · Khoá  
  `pages-admin-ops3.js:244 · var TECH = { signal: 'Tín hiệu', key:`
- **Màn** · Đối tượng  
  `pages-admin-ops3.js:244 · ECH = { signal: 'Tín hiệu', key: 'Khoá', target:`
- **Màn** · Loại lỗi  
  `pages-admin-ops3.js:244 · n hiệu', key: 'Khoá', target: 'Đối tượng', kind:`
- **Màn** · Bước  
  `pages-admin-ops3.js:244 · á', target: 'Đối tượng', kind: 'Loại lỗi', step:`
- **Màn** · Chi tiết  
  `pages-admin-ops3.js:244 ·  tượng', kind: 'Loại lỗi', step: 'Bước', detail:`
- **Màn** · Nơi ghi  
  `pages-admin-ops3.js:244 ·  lỗi', step: 'Bước', detail: 'Chi tiết', source:`
- **Màn** · Mã HTTP  
  `pages-admin-ops3.js:245 · module: 'Module', status:`
- **Màn** · Mã tham chiếu  
  `pages-admin-ops3.js:245 · module: 'Module', status: 'Mã HTTP', ref:`
- **Màn** · Lỗi gửi  
  `pages-admin-ops3.js:245 · us: 'Mã HTTP', ref: 'Mã tham chiếu', send_error:`
- **Màn** · Ngày  
  `pages-admin-ops3.js:245 · ef: 'Mã tham chiếu', send_error: 'Lỗi gửi', day:`
- **Màn** · Số lần  
  `pages-admin-ops3.js:245 · m chiếu', send_error: 'Lỗi gửi', day: 'Ngày', n:`
- **Màn** · Tạo  
  `pages-admin-ops3.js:253 · t' || d.level === 'error' ? 'bad' : '', 'alert',`
- **Màn** · Hệ thống ghi nhận sự kiện  
  `pages-admin-ops3.js:253 · .level === 'error' ? 'bad' : '', 'alert', 'Tạo',`
- **Màn** · Báo  
  `pages-admin-ops3.js:254 · pHtml(s.delivered === 'ok' ? '' : 'bad', 'send',`
- **Màn** · Bot ops nhắn cho Khanh (chủ đề  
  `pages-admin-ops3.js:255 · (s.topic ?`
- **Màn** · Bot nhắn cho Khanh,  
  `pages-admin-ops3.js:255 · chủ đề ' + (TOPIC[s.topic] || s.topic) + '), ' :`
- **Màn** · gửi được  
  `pages-admin-ops3.js:255 · Bot nhắn cho Khanh, ') + (s.delivered === 'ok' ?`
- **Màn** · gửi lỗi  
  `pages-admin-ops3.js:255 · Khanh, ') + (s.delivered === 'ok' ? 'gửi được' :`
- **Màn** · Khanh bấm  
  `pages-admin-ops3.js:256 · ion') return stepHtml(s.ok ? '' : 'bad', 'user',`
- **Màn** · Khanh bấm «  
  `pages-admin-ops3.js:256 · stepHtml(s.ok ? '' : 'bad', 'user', 'Khanh bấm',`
- **Màn** · , không làm được (  
  `pages-admin-ops3.js:256 ·  «' + (s.label || s.action) + '»' + (s.ok ? '' :`
- **Màn** · Tự đóng: tín hiệu không còn  
  `pages-admin-ops3.js:258 · var sub = s.how === 'auto' ?`
- **Màn** · Khanh bấm «Bỏ qua»  
  `pages-admin-ops3.js:258 · g: tín hiệu không còn' : s.how === 'dismissed' ?`
- **Màn** · Đã xử lý bằng nút «  
  `pages-admin-ops3.js:258 · : s.how === 'dismissed' ? 'Khanh bấm «Bỏ qua»' :`
- **Màn** · Xử lý  
  `pages-admin-ops3.js:259 · return stepHtml('ok', 'check',`
- **Màn** · Tin đã gửi cho Khanh  
  `pages-admin-ops3.js:278 · pm +=`
- **Màn** · Chủ đề  
  `pages-admin-ops3.js:278 · đã gửi cho Khanh</span><small>' + esc((m.topic ?`
- **Màn** · Gửi lỗi:  
  `pages-admin-ops3.js:280 · (m.delivered === 'fail' ?`
- **Màn** · Đã che: token hiện ***, số điện thoại hiện 090***.  
  `pages-admin-ops3.js:281 · '<div class="adm-ops__mask">' + EYEOFF +`
- **Màn** · Chi tiết kỹ thuật  
  `pages-admin-ops3.js:284 · pt +=`
- **Màn** · Diễn biến  
  `pages-admin-ops3.js:288 · ps +=`
- **Màn** · Sự kiện liên quan · Cùng loại  
  `pages-admin-ops3.js:290 · pr +=`
- **Màn** · Không có  
  `pages-admin-ops3.js:291 · ion (e) { return relRow(e, false); }).join('') :`
- **Màn** · Cùng môi giới, ±10 phút  
  `pages-admin-ops3.js:293 · pr +=`
- **Màn** · Không có  
  `pages-admin-ops3.js:294 · tion (e) { return relRow(e, true); }).join('') :`
- **Màn** · Mở thêm  
  `pages-admin-ops3.js:300 · pl +=`
- **Màn** · Xem môi giới  
  `pages-admin-ops3.js:301 · ><span class="adm-ops__ic">' + ic('users', 18) +`
- **Màn** · hồ sơ, gói, lần cuối dùng bot  
  `pages-admin-ops3.js:301 · s__b"><b>Xem môi giới</b><span>' + esc(who(d)) +`
- **Màn** · Dòng thời gian · Từng bước giữa môi giới này và khách  
  `pages-admin-ops3.js:302 · ><span class="adm-ops__ic">' + ic('clock', 18) +`
- **Màn** · Chỉ đọc. Muốn xử lý, dùng nút trên tin của bot ops.  
  `pages-admin-ops3.js:308 · return h +`
- **Màn** · Chi tiết sự kiện  
  `pages-admin-ops3.js:313 · App.route('/admin/ops/:id',`
- **Màn** · sự kiện  
  `pages-admin-ops3.js:319 · }, { what:`

### `webapp/static/v3/pages-admin-pilot3.js` (95)

- **Màn** · Trang này chỉ dành cho quản trị  
  `pages-admin-pilot3.js:23 · if (e && e.status === 403) return UI.msg('lock',`
- **Màn** · Tài khoản này không có quyền xem màn này.  
  `pages-admin-pilot3.js:23 · I.msg('lock', 'Trang này chỉ dành cho quản trị',`
- **Màn** · Không có trong nhóm thử nghiệm  
  `pages-admin-pilot3.js:24 · f (e && e.status === 404) return UI.msg('users',`
- **Màn** · Môi giới này chưa được ghi nhận là thành viên nhóm thử nghiệm.  
  `pages-admin-pilot3.js:24 · I.msg('users', 'Không có trong nhóm thử nghiệm',`
- **Màn** · Đã làm  
  `pages-admin-pilot3.js:35 · var PILL = { done: ['open',`
- **Màn** · Chưa  
  `pages-admin-pilot3.js:35 · ar PILL = { done: ['open', 'Đã làm'], todo: ['',`
- **Màn** · Không đo được tự động  
  `pages-admin-pilot3.js:35 ·  làm'], todo: ['', 'Chưa'], unmeasured: ['soon',`
- **Màn** · Không đọc được  
  `pages-admin-pilot3.js:35 · on', 'Không đo được tự động'], error: ['urgent',`
- **Màn** · Chưa có dữ liệu  
  `pages-admin-pilot3.js:35 · rror: ['urgent', 'Không đọc được'], nodata: ['',`
- **Màn** · Trong nhóm  
  `pages-admin-pilot3.js:45 · if (g.state === 'off') return tile(`
- **Màn** · cổng nhóm đang tắt  
  `pages-admin-pilot3.js:45 · = 'off') return tile('Trong nhóm', 'users', '—',`
- **Màn** · Trong nhóm  
  `pages-admin-pilot3.js:46 · if (g.state === 'no_group') return tile(`
- **Màn** · chưa cấu hình mã nhóm  
  `pages-admin-pilot3.js:46 · _group') return tile('Trong nhóm', 'users', '—',`
- **Màn** · Trong nhóm  
  `pages-admin-pilot3.js:47 · if (g.member_count == null) return tile(`
- **Màn** · chưa đọc được từ Telegram  
  `pages-admin-pilot3.js:47 · == null) return tile('Trong nhóm', 'users', '—',`
- **Màn** · Trong nhóm  
  `pages-admin-pilot3.js:48 · return tile(`
- **Màn** · theo Telegram, gồm cả quản trị và bot  
  `pages-admin-pilot3.js:48 · tile('Trong nhóm', 'users', num(g.member_count),`
- **Màn** · Đã làm đủ  
  `pages-admin-pilot3.js:53 · if (b.all_done) return`
- **Màn** · Còn:  
  `pages-admin-pilot3.js:56 · return left.length ?`
- **Màn** · Đã làm đủ  
  `pages-admin-pilot3.js:56 · return left.length ? 'Còn: ' + left.join(', ') :`
- **Màn** · Mở Daisy  
  `pages-admin-pilot3.js:60 · var sub = b.opened_at ?`
- **Màn** · Chưa có dữ liệu bot  
  `pages-admin-pilot3.js:60 · = b.opened_at ? 'Mở Daisy ' + dmy(b.opened_at) :`
- **Màn** · Môi giới  
  `pages-admin-pilot3.js:63 · '<b class="adm-brokers__name">' + esc(b.name ||`
- **Màn** · việc  
  `pages-admin-pilot3.js:66 · ' : '') + '"><b>' + num(b.done) + '/' + num(n) +`
- **Màn** · Danh sách gồm thành viên nhóm đã nhắn Daisy ít nhất một lần; người chưa từng nhắn bot thì không có dữ liệu.  
  `pages-admin-pilot3.js:71 · return`
- **Màn** · Ngày hiện là lần đầu mở Daisy (Telegram không cho biết ngày vào nhóm).  
  `pages-admin-pilot3.js:72`
- **Màn** · Không đo được tự động, không tính vào  
  `pages-admin-pilot3.js:73 · (un.length ?`
- **Màn** · việc:  
  `pages-admin-pilot3.js:73 ·  tự động, không tính vào ' + num(d.measured_n) +`
- **Màn** · Cổng nhóm thử nghiệm đang tắt: bot không hỏi Telegram ai trong nhóm, nên danh sách chỉ gồm người đã được kiểm khi cổng còn bật.  
  `pages-admin-pilot3.js:78 · ?`
- **Màn** · Cổng nhóm đang bật nhưng chưa có mã nhóm: mọi môi giới đều bị chặn.  
  `pages-admin-pilot3.js:79 · :`
- **Màn** · Chưa đồng ý Điều khoản  
  `pages-admin-pilot3.js:84 · var terms = f.terms_pending == null ? tile(`
- **Màn** · Không áp dụng  
  `pages-admin-pilot3.js:84 · == null ? tile('Chưa đồng ý Điều khoản', 'lock',`
- **Màn** · cổng đồng ý đang tắt  
  `pages-admin-pilot3.js:84 · pan class="adm-pilot__na">Không áp dụng</span>',`
- **Màn** · Chưa đồng ý Điều khoản  
  `pages-admin-pilot3.js:85 · : tile(`
- **Màn** · thành viên đã mở Daisy  
  `pages-admin-pilot3.js:85 · ồng ý Điều khoản', 'lock', num(f.terms_pending),`
- **Màn** · Kẹt trước khi bắt đầu  
  `pages-admin-pilot3.js:86 · return`
- **Màn** · Kẹt ở cổng nhóm  
  `pages-admin-pilot3.js:87 · tile(`
- **Màn** · bị chặn vì chưa vào nhóm, hoặc đã rời nhóm  
  `pages-admin-pilot3.js:87 · ile('Kẹt ở cổng nhóm', 'alert', num(f.gate_out),`
- **Màn** · việc cần thử  
  `pages-admin-pilot3.js:91 · ad = '<p class="adm-brokers__sub">' + num(all) +`
- **Màn** · việc đo được tự động  
  `pages-admin-pilot3.js:91 · ub">' + num(all) + ' việc cần thử · ' + num(n) +`
- **Màn** · Đã mở Daisy  
  `pages-admin-pilot3.js:93 · tile(`
- **Màn** · thành viên đã nhắn bot  
  `pages-admin-pilot3.js:93 · ICON ? 'messageCircle' : 'users', num(t.opened),`
- **Màn** · Làm đủ  
  `pages-admin-pilot3.js:94 · tile(`
- **Màn** · việc  
  `pages-admin-pilot3.js:94 · tile('Làm đủ ' + n +`
- **Màn** · việc đo được  
  `pages-admin-pilot3.js:94 · ', 'check', num(t.all_done), 'trong ' + num(n) +`
- **Màn** · Chưa có thành viên nào mở Daisy  
  `pages-admin-pilot3.js:99 · return head + UI.msg('users',`
- **Màn** · Khi một thành viên nhóm thử nghiệm nhắn bot lần đầu, họ hiện ở đây cùng số việc đã làm.  
  `pages-admin-pilot3.js:99 · .msg('users', 'Chưa có thành viên nào mở Daisy',`
- **Màn** · thành viên · số việc đã làm trên  
  `pages-admin-pilot3.js:101 · ass="adm-brokers__sec">' + num(brokers.length) +`
- **Màn** · Nhóm thử nghiệm  
  `pages-admin-pilot3.js:108 · App.route('/admin/pilot',`
- **Màn** · Nhóm thử nghiệm  
  `pages-admin-pilot3.js:109 · ctx.el.innerHTML = shell(`
- **Màn** · tiến độ nhóm thử nghiệm  
  `pages-admin-pilot3.js:111 · { what:`
- **Màn** · tiến độ nhóm thử nghiệm  
  `pages-admin-pilot3.js:111 · ghiệm', skeleton: SKELETON, errorHtml: failHtml(`
- **Màn** · lần đầu  
  `pages-admin-pilot3.js:119 ·  (t.unit ? ' ' + t.unit : '') + (mark.first_at ?`
- **Màn** · Không có dấu vết trong dữ liệu bot  
  `pages-admin-pilot3.js:120 · f (mark.status === 'unmeasured') info = t.how ||`
- **Màn** · Môi giới  
  `pages-admin-pilot3.js:127 · .name || 'MG', 56) + '<span><b>' + esc(b.name ||`
- **Màn** · Mở Daisy  
  `pages-admin-pilot3.js:129 · '<span>' + esc(b.opened_at ?`
- **Màn** · Chưa có dữ liệu bot  
  `pages-admin-pilot3.js:129 · c(b.opened_at ? 'Mở Daisy ' + dmy(b.opened_at) :`
- **Màn** · Đã làm  
  `pages-admin-pilot3.js:131 · tile(`
- **Màn** · việc đo được tự động  
  `pages-admin-pilot3.js:131 · um(b.done) + ' <small>/ ' + num(n) + '</small>',`
- **Màn** · Không đo được  
  `pages-admin-pilot3.js:132 · tile(`
- **Màn** · việc phải hỏi trực tiếp  
  `pages-admin-pilot3.js:132 · được', 'alert', num(unmeasured(d.tasks).length),`
- **Màn** · Từng việc cần thử  
  `pages-admin-pilot3.js:133 · var list =`
- **Màn** · Thành viên này có trong nhóm nhưng bot chưa có hồ sơ của họ, nên chưa đo được việc nào.  
  `pages-admin-pilot3.js:135 · var note = b.opened_at ? '' :`
- **Màn** · AI đọc tin  
  `pages-admin-pilot3.js:146 · r SOURCE = { bot: 'Bot', webapp: 'Mini app', ai:`
- **Màn** · Hàng gửi tin  
  `pages-admin-pilot3.js:146 · ', webapp: 'Mini app', ai: 'AI đọc tin', outbox:`
- **Màn** · Gửi tin  
  `pages-admin-pilot3.js:147 · var REPLY = { send:`
- **Màn** · Sửa tin  
  `pages-admin-pilot3.js:147 · var REPLY = { send: 'Gửi tin', edit:`
- **Màn** · Gửi ảnh  
  `pages-admin-pilot3.js:147 ·  { send: 'Gửi tin', edit: 'Sửa tin', send_photo:`
- **Màn** · Gửi album  
  `pages-admin-pilot3.js:147 · t: 'Sửa tin', send_photo: 'Gửi ảnh', send_album:`
- **Màn** · Sửa chú thích  
  `pages-admin-pilot3.js:147 · Gửi ảnh', send_album: 'Gửi album', edit_caption:`
- **Màn** · Gửi tệp  
  `pages-admin-pilot3.js:148 · send_document:`
- **Màn** · Gửi video  
  `pages-admin-pilot3.js:148 · send_document: 'Gửi tệp', send_video:`
- **Màn** · Gửi vị trí  
  `pages-admin-pilot3.js:148 · ửi tệp', send_video: 'Gửi video', send_location:`
- **Màn** · Gửi liên hệ  
  `pages-admin-pilot3.js:148 · deo', send_location: 'Gửi vị trí', send_contact:`
- **Màn** · Lỗi gần đây  
  `pages-admin-pilot3.js:162 · return logSection(`
- **Màn** · Chưa ghi lỗi nào của môi giới này.  
  `pages-admin-pilot3.js:162 · return logSection('Lỗi gần đây', rows,`
- **Màn** · Không đọc được nhật ký lỗi.  
  `pages-admin-pilot3.js:162 · ây', rows, 'Chưa ghi lỗi nào của môi giới này.',`
- **Màn** · Không rõ bước  
  `pages-admin-pilot3.js:163 · <span class="adm-pilot__lt"><b>' + esc(e.step ||`
- **Màn** · lỗi  
  `pages-admin-pilot3.js:164 · .source] || e.source || '') + ' · ' + (e.kind ||`
- **Màn** · Bot đã trả lời  
  `pages-admin-pilot3.js:169 · return logSection(`
- **Màn** · Bot chưa gửi tin nào cho môi giới này.  
  `pages-admin-pilot3.js:169 · return logSection('Bot đã trả lời', rows,`
- **Màn** · Không đọc được nhật ký tin bot gửi.  
  `pages-admin-pilot3.js:169 ·  rows, 'Bot chưa gửi tin nào cho môi giới này.',`
- **Màn** · Gửi tin  
  `pages-admin-pilot3.js:171 · lass="adm-pilot__lt"><b>' + esc(REPLY[r.kind] ||`
- **Màn** · Môi giới báo lỗi  
  `pages-admin-pilot3.js:176 · return logSection(`
- **Màn** · Môi giới này chưa báo lỗi nào.  
  `pages-admin-pilot3.js:176 · eturn logSection('Môi giới báo lỗi', rows || [],`
- **Màn** · Không đọc được báo lỗi.  
  `pages-admin-pilot3.js:176 · ', rows || [], 'Môi giới này chưa báo lỗi nào.',`
- **Màn** · Phản hồi  
  `pages-admin-pilot3.js:184 · return logSection(`
- **Màn** · Chưa hỏi câu nào.  
  `pages-admin-pilot3.js:184 · return logSection('Phản hồi', rows || [],`
- **Màn** · Không đọc được phản hồi.  
  `pages-admin-pilot3.js:184 · ion('Phản hồi', rows || [], 'Chưa hỏi câu nào.',`
- **Màn** · Ngày  
  `pages-admin-pilot3.js:185 · ot__log">' + when(f.asked_at || f.answered_at) +`
- **Màn** · Chưa trả lời  
  `pages-admin-pilot3.js:186 · ="adm-pilot__said">' + esc(f.text || f.choice ||`
- **Màn** · Thành viên thử nghiệm  
  `pages-admin-pilot3.js:191 · min/pilot/:id', function (data) { return data ||`
- **Màn** · Thành viên thử nghiệm  
  `pages-admin-pilot3.js:196 · "sr-only">' + esc((d.broker && d.broker.name) ||`
- **Màn** · thành viên  
  `pages-admin-pilot3.js:197 · }, { what:`
- **Màn** · thành viên  
  `pages-admin-pilot3.js:197 · viên', skeleton: SK_DETAIL, errorHtml: failHtml(`

### `webapp/static/v3/pages-admin-timeline3.js` (48)

- **Màn** · Dòng thời gian  
  `pages-admin-timeline3.js:20 · function shell(inner) { return`
- **Màn** · Trang này chỉ dành cho quản trị  
  `pages-admin-timeline3.js:24 · if (e && e.status === 403) return UI.msg('lock',`
- **Màn** · Tài khoản này không có quyền xem màn này.  
  `pages-admin-timeline3.js:24 · I.msg('lock', 'Trang này chỉ dành cho quản trị',`
- **Màn** · dữ liệu cũ, mốc giờ chưa đủ  
  `pages-admin-timeline3.js:59 · (old ?`
- **Màn** · ">Tất cả  
  `pages-admin-timeline3.js:78 · ="tl-chip" data-lf="" aria-pressed="' + (!sel) +`
- **Màn** · ">Chưa có  
  `pages-admin-timeline3.js:82 · : '<span class="tl-v s' + (sm.act ? ' u' : '') +`
- **Màn** · Mở số  
  `pages-admin-timeline3.js:83 · <span class="tl-v s">' + esc(dm(sm.opened_at)) +`
- **Màn** · — · Mở số  
  `pages-admin-timeline3.js:83 · >Mở số · ' + esc(hm(sm.opened_at)) + '</span>' :`
- **Màn** · Khách  
  `pages-admin-timeline3.js:85 ·  class="tl-pair__b"><b>' + esc(sm.renter_name ||`
- **Màn** · Khách ↔ môi giới  
  `pages-admin-timeline3.js:85 · || 'Khách') + '<i>↔</i>' + esc(sm.broker_name) +`
- **Màn** · Căn đã chọn  
  `pages-admin-timeline3.js:86 · "tl-sum"><div><span class="tl-v">' + sm.chosen +`
- **Màn** · Buổi xem  
  `pages-admin-timeline3.js:86 · pan></div><div><span class="tl-v">' + sm.views +`
- **Màn** · Giao dịch  
  `pages-admin-timeline3.js:87 · '<div>' + open + '</div><div>' + deal +`
- **Màn** · Báo cọc, chưa ghi deal  
  `pages-admin-timeline3.js:98 · var SIG_PILL = { bad: [`
- **Màn** · từ lúc báo cọc  
  `pages-admin-timeline3.js:98 · LL = { bad: ['Báo cọc, chưa ghi deal', 'urgent',`
- **Màn** · Căn đổi, chưa có deal  
  `pages-admin-timeline3.js:98 ·  ghi deal', 'urgent', 'từ lúc báo cọc'], soon: [`
- **Màn** · từ buổi xem  
  `pages-admin-timeline3.js:98 · o cọc'], soon: ['Căn đổi, chưa có deal', 'soon',`
- **Màn** · Đã có deal  
  `pages-admin-timeline3.js:98 · ổi, chưa có deal', 'soon', 'từ buổi xem'], ok: [`
- **Màn** · ngày  
  `pages-admin-timeline3.js:101 · d' + (p.days >= 7 ? ' u' : '') + '">' + p.days +`
- **Màn** · mới nhất  
  `pages-admin-timeline3.js:101 · ' : '<span class="tl-d">' + esc(dm(p.last_at)) +`
- **Màn** · Khách  
  `pages-admin-timeline3.js:102 · iv class="tl-row__b"><b>' + esc(p.renter_name ||`
- **Màn** · Cặp khớp  
  `pages-admin-timeline3.js:108 · return '<div class="tl-sec"><span>' + (q ?`
- **Màn** · Cặp cần xem  
  `pages-admin-timeline3.js:108 · '<div class="tl-sec"><span>' + (q ? 'Cặp khớp' :`
- **Màn** · Tín hiệu từ bộ ops chống trốn phí. Sắp theo số ngày, lâu nhất trước.  
  `pages-admin-timeline3.js:109 ·  '' : '<div class="tl-note">' + ic('help', 14) +`
- **Màn** · Dòng thời gian · Xem từng bước của một cặp khách và môi giới. Chỉ đọc.  
  `pages-admin-timeline3.js:113 · ctx.el.innerHTML = shell(`
- **Màn** · Tìm khách hoặc môi giới  
  `pages-admin-timeline3.js:114 · q value="' + esc(q) + '" placeholder="' + esc(T(`
- **Màn** · " autocomplete="off" aria-label="Tìm cặp">  
  `pages-admin-timeline3.js:114 · eholder="' + esc(T('Tìm khách hoặc môi giới')) +`
- **Màn** · dòng thời gian  
  `pages-admin-timeline3.js:117 · what:`
- **Màn** · dòng thời gian  
  `pages-admin-timeline3.js:117 · i gian', skeleton: SK_LIST, errorHtml: failHtml(`
- **Màn** · Không có cặp nào khớp  
  `pages-admin-timeline3.js:118 · empty: UI.msg('doc', q ?`
- **Màn** · Chưa có cặp nào cần xem  
  `pages-admin-timeline3.js:118 · pty: UI.msg('doc', q ? 'Không có cặp nào khớp' :`
- **Màn** · Thử tên khách, tên môi giới hoặc mã yêu cầu khác.  
  `pages-admin-timeline3.js:118 · ó cặp nào khớp' : 'Chưa có cặp nào cần xem', q ?`
- **Màn** · Chưa có sự kiện nào. Màn này chỉ ghi các bước của khách đến từ bot khách. Lịch xem, hủy lịch và deal của khách riêng của môi giới (đặt từ trang chia sẻ) không hiện ở đây.  
  `pages-admin-timeline3.js:118 · tên khách, tên môi giới hoặc mã yêu cầu khác.' :`
- **Màn** · Dòng thời gian  
  `pages-admin-timeline3.js:127 · App.route('/admin/timeline',`
- **Màn** · Dòng thời gian  
  `pages-admin-timeline3.js:128 · App.route('/admin/timeline/broker/:bid',`
- **Màn** · Dòng thời gian  
  `pages-admin-timeline3.js:133 · App.route('/admin/timeline/:rid/:bid',`
- **Màn** · Mới nhất trên · Giờ Việt Nam (GMT+7)  
  `pages-admin-timeline3.js:140`
- **Màn** · dòng thời gian  
  `pages-admin-timeline3.js:146 · what:`
- **Màn** · dòng thời gian  
  `pages-admin-timeline3.js:146 · ta = null; App.refreshChrome(); return failHtml(`
- **Màn** · Cặp này chưa có sự kiện nào  
  `pages-admin-timeline3.js:147 · empty: UI.msg('doc',`
- **Màn** · Chưa ghi được bước nào giữa khách và môi giới này.  
  `pages-admin-timeline3.js:147 · ty: UI.msg('doc', 'Cặp này chưa có sự kiện nào',`
- **Màn** · Nhắc  
  `pages-admin-timeline3.js:157 · PF.confirm(`
- **Màn** · ghi giao dịch cho  
  `pages-admin-timeline3.js:157 · PF.confirm('Nhắc ' + sm.broker_name +`
- **Màn** · khách  
  `pages-admin-timeline3.js:157 · ame + ' ghi giao dịch cho ' + (sm.renter_name ||`
- **Màn** · ? Bot ops nhắn môi giới một lần. Mỗi cặp chỉ nhắc một lần mỗi ngày.  
  `pages-admin-timeline3.js:157 ·  giao dịch cho ' + (sm.renter_name || 'khách') +`
- **Màn** · Đã nhắc môi giới  
  `pages-admin-timeline3.js:161 · busy = false; PF.haptic.success(); UI.toast(`
- **Màn** · Hôm nay đã nhắc cặp này rồi  
  `pages-admin-timeline3.js:164 · UI.toast(e && e.status === 429 ?`
- **Màn** · Nhắc MG ghi giao dịch  
  `pages-admin-timeline3.js:170 · return { main: { text:`

### `webapp/static/v3/pages-admin3.js` (261)

- **Màn** · Khi có sự cố  
  `pages-admin3.js:15 · { sec:`
- **Màn** · Tiền  
  `pages-admin3.js:16 · { sec:`
- **Màn** · Môi giới và khách  
  `pages-admin3.js:17 · { sec:`
- **Màn** · Cầu Zalo/WA  
  `pages-admin3.js:19 · { sec:`
- **Màn** · Giới hạn  
  `pages-admin3.js:20 · { sec:`
- **Màn** · Hệ thống  
  `pages-admin3.js:22 · { sec:`
- **Màn** · Công tắc khẩn cấp  
  `pages-admin3.js:25 · switch: { label:`
- **Màn** · Bật tắt nhanh khi có sự cố  
  `pages-admin3.js:25 ·  { label: 'Công tắc khẩn cấp', icon: 'zap', sub:`
- **Màn** · Tiền & gói  
  `pages-admin3.js:26 · money: { label:`
- **Màn** · Giá Premium, dùng thử, phí khách TrueNest  
  `pages-admin3.js:26 · ney: { label: 'Tiền & gói', icon: 'wallet', sub:`
- **Màn** · Thanh toán & khuyến mãi  
  `pages-admin3.js:27 · pay: { label:`
- **Màn** · Tài khoản nhận phí, thưởng giới thiệu  
  `pages-admin3.js:27 · l: 'Thanh toán & khuyến mãi', icon: 'card', sub:`
- **Màn** · Môi giới  
  `pages-admin3.js:28 · broker: { label:`
- **Màn** · Gửi nhóm, tin đăng mỗi giờ  
  `pages-admin3.js:28 · broker: { label: 'Môi giới', icon: 'users', sub:`
- **Màn** · Khách thuê  
  `pages-admin3.js:29 · renter: { label:`
- **Màn** · Tin nhắn, hạn và số lần yêu cầu  
  `pages-admin3.js:29 · enter: { label: 'Khách thuê', icon: 'user', sub:`
- **Màn** · Ghép khách với môi giới  
  `pages-admin3.js:30 · match: { label:`
- **Màn** · Mời môi giới, ưu tiên, đánh giá  
  `pages-admin3.js:30 · l: 'Ghép khách với môi giới', icon: 'swap', sub:`
- **Màn** · Giờ yên lặng  
  `pages-admin3.js:31 · quiet: { label:`
- **Màn** · Giờ bot không nhắn  
  `pages-admin3.js:31 · iet: { label: 'Giờ yên lặng', icon: 'moon', sub:`
- **Màn** · Danh mục cho thuê công khai  
  `pages-admin3.js:32 · kho: { label:`
- **Màn** · Chấm cặp, tình hình, tin cũ, số liệu  
  `pages-admin3.js:32 ·  mục cho thuê công khai', icon: 'building', sub:`
- **Màn** · Căn còn trống  
  `pages-admin3.js:34 · avail: { label:`
- **Màn** · Lan trạng thái giữa các tin cùng căn của môi giới khác lên kho TrueNest (≥ ảnh chung, giá gần nhau). Không đổi tin riêng của môi giới.  
  `pages-admin3.js:34 · il: { label: 'Căn còn trống', icon: 'home', sub:`
- **Màn** · Cầu Zalo và WhatsApp  
  `pages-admin3.js:35 · bridge: { label:`
- **Màn** · Ghép tài khoản Zalo phụ  
  `pages-admin3.js:35 · abel: 'Cầu Zalo và WhatsApp', icon: 'link', sub:`
- **Màn** · Chống spam & giới hạn  
  `pages-admin3.js:36 · spam: { label:`
- **Màn** · Trần ảnh, nhắc việc, tin lạc đề  
  `pages-admin3.js:36 · l: 'Chống spam & giới hạn', icon: 'shield', sub:`
- **Màn** · AI: ngân sách  
  `pages-admin3.js:37 · aibudget: { label:`
- **Màn** · Tiền AI tối đa mỗi ngày  
  `pages-admin3.js:37 ·  { label: 'AI: ngân sách', icon: 'cpuCoin', sub:`
- **Màn** · AI: lượt dùng  
  `pages-admin3.js:38 · aiuse: { label:`
- **Màn** · Số lượt AI tối đa mỗi ngày  
  `pages-admin3.js:38 · { label: 'AI: lượt dùng', icon: 'cpuClock', sub:`
- **Màn** · Nhật ký thay đổi  
  `pages-admin3.js:39 · system: { label:`
- **Màn** · Ai đã đổi gì và lúc nào  
  `pages-admin3.js:39 ·  { label: 'Nhật ký thay đổi', icon: 'book', sub:`
- **Màn** · Bảng tính năng theo gói  
  `pages-admin3.js:40 · tiers: { label:`
- **Màn** · Mỗi tính năng cần gói Miễn phí hay Premium  
  `pages-admin3.js:40 · : 'Bảng tính năng theo gói', icon: 'crown', sub:`
- **Màn** · Bảng tính năng theo gói  
  `pages-admin3.js:44 · .row({ to: '/admin/tiers', icon: 'crown', label:`
- **Màn** · Mỗi tính năng cần Miễn phí hay Premium  
  `pages-admin3.js:44 ·  'crown', label: 'Bảng tính năng theo gói', sub:`
- **Màn** · Đánh giá môi giới  
  `pages-admin3.js:46 · ow({ to: '/admin/reviews', icon: 'users', label:`
- **Màn** · Khách chấm sau buổi xem, chỉ nội bộ  
  `pages-admin3.js:46 ·  icon: 'users', label: 'Đánh giá môi giới', sub:`
- **Màn** · Dòng thời gian  
  `pages-admin3.js:47 · w({ to: '/admin/timeline', icon: 'clock', label:`
- **Màn** · Từng bước giữa khách và môi giới, tìm dấu hiệu chốt ngoài  
  `pages-admin3.js:47 · e', icon: 'clock', label: 'Dòng thời gian', sub:`
- **Màn** · Cầu Zalo  
  `pages-admin3.js:48 · ({ to: '/admin/zalo', icon: 'smartphone', label:`
- **Màn** · Quét mã QR để ghép tài khoản Zalo phụ  
  `pages-admin3.js:48 · lo', icon: 'smartphone', label: 'Cầu Zalo', sub:`
- **Màn** · Nhật ký thay đổi  
  `pages-admin3.js:51 · U3.row({ to: '/admin/log', icon: 'clock', label:`
- **Màn** · Lần đổi cuối  
  `pages-admin3.js:51 ·  'clock', label: 'Nhật ký thay đổi', sub: last ?`
- **Màn** · Chưa có thay đổi nào  
  `pages-admin3.js:51 ·  đổi cuối ' + auditLine(last, flat(data)).when :`
- **Màn** · Áp dụng cho deal ghi từ bây giờ.  
  `pages-admin3.js:68 · TRUENEST_FEE_ENABLED:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ % cũ.  
  `pages-admin3.js:69 · TRUENEST_FEE_RATE:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ số cũ.  
  `pages-admin3.js:70 · TRUENEST_FEE_FLOOR_VND:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ số cũ.  
  `pages-admin3.js:71 · TRUENEST_FEE_CAP_VND:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu.  
  `pages-admin3.js:72 · TRUENEST_FEE_WINDOW_DAYS:`
- **Màn** · Áp dụng sau 7 ngày; mọi môi giới phải đồng ý lại Điều khoản. Deal đã ghi giữ cách tính cũ.  
  `pages-admin3.js:73 · TRUENEST_FEE_ON_RENT:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ số cũ.  
  `pages-admin3.js:74 · TRUENEST_FEE_SHORT_LEASE_MONTHS:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ số cũ.  
  `pages-admin3.js:75 · TRUENEST_FEE_ROUND_VND:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ số cũ.  
  `pages-admin3.js:76 · TRUENEST_FEE_MAX_SHARE:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu, chỉ áp cho lượt mua hoặc gia hạn mới; người đang có Premium giữ hạn đã trả.  
  `pages-admin3.js:77 · PREMIUM_PRICE_VND:`
- **Màn** · Số mới áp dụng sau 7 ngày kể từ lúc lưu.  
  `pages-admin3.js:78 · DEBT_GRACE_DAYS:`
- **Màn** · Môi giới thấy thông tin này khi chuyển phí.  
  `pages-admin3.js:79 · PAYMENT_BANK:`
- **Màn** · Môi giới thấy thông tin này khi chuyển phí.  
  `pages-admin3.js:80 · PAYMENT_MOMO:`
- **Màn** · Đã lưu. Bot dùng giá trị mới trong vài giây.  
  `pages-admin3.js:82 · var SAVED =`
- **Màn** · Miễn phí  
  `pages-admin3.js:83 · var TIERS = { free:`
- **Màn** · Đúng giờ  
  `pages-admin3.js:84 · var REVIEW_TAG = { on_time:`
- **Màn** · Căn đúng như mô tả  
  `pages-admin3.js:84 · EVIEW_TAG = { on_time: 'Đúng giờ', as_described:`
- **Màn** · Nhiệt tình, trả lời rõ  
  `pages-admin3.js:84 · ờ', as_described: 'Căn đúng như mô tả', helpful:`
- **Màn** · Không ép  
  `pages-admin3.js:84 ·  helpful: 'Nhiệt tình, trả lời rõ', no_pressure:`
- **Màn** · Đến muộn / vội  
  `pages-admin3.js:85 · late:`
- **Màn** · Căn khác mô tả  
  `pages-admin3.js:85 · late: 'Đến muộn / vội', not_as_described:`
- **Màn** · Ép đặt cọc  
  `pages-admin3.js:85 · t_as_described: 'Căn khác mô tả', pushy_deposit:`
- **Màn** · Đòi thêm phí  
  `pages-admin3.js:85 · mô tả', pushy_deposit: 'Ép đặt cọc', extra_fees:`
- **Màn** · 30 ngày  
  `pages-admin3.js:86 · var REVIEW_DAYS = [['30',`
- **Màn** · 90 ngày  
  `pages-admin3.js:86 · var REVIEW_DAYS = [['30', '30 ngày'], ['90',`
- **Màn** · Tất cả  
  `pages-admin3.js:86 · = [['30', '30 ngày'], ['90', '90 ngày'], ['all',`
- **Màn** · Trang này chỉ dành cho quản trị  
  `pages-admin3.js:102 · e && e.status === 403) return stateBlock('lock',`
- **Màn** · Tài khoản này không có quyền xem màn này.  
  `pages-admin3.js:102 · Block('lock', 'Trang này chỉ dành cho quản trị',`
- **Màn** · ngày  
  `pages-admin3.js:110 · return d >= 1 ? d +`
- **Màn** · giờ  
  `pages-admin3.js:110 ·  + ' ngày' : Math.max(1, Math.floor(s / 3600)) +`
- **Màn** · Biểu đồ cột  
  `pages-admin3.js:127 · adm-bars" role="img" aria-label="' + esc(aria ||`
- **Màn** · Đang bật  
  `pages-admin3.js:133 · if (it.type === 'bool') return v ?`
- **Màn** · Đang tắt  
  `pages-admin3.js:133 · if (it.type === 'bool') return v ? 'Đang bật' :`
- **Màn** · Chưa đặt  
  `pages-admin3.js:134 · if (it.type === 'text') return v === '' ?`
- **Màn** · đã đổi  
  `pages-admin3.js:148 ·  v = fmtVal(it, it.value), tag = isChanged(it) ?`
- **Màn** · mặc định  
  `pages-admin3.js:155 · (it, a.old_value), newT = a.new_value === null ?`
- **Màn** · Chưa có cài đặt nào được đăng ký  
  `pages-admin3.js:159 · ETTINGS = function () { return stateBlock('doc',`
- **Màn** · Máy chủ chưa đăng ký khoá cấu hình nào.  
  `pages-admin3.js:159 · Block('doc', 'Chưa có cài đặt nào được đăng ký',`
- **Màn** · Phễu từ xem danh mục tới chốt thuê  
  `pages-admin3.js:167 · s && r.metrics.ok ? r.metrics.v : null, metSub =`
- **Màn** · ngày:  
  `pages-admin3.js:168 · l && met.funnel.length >= 7) metSub = met.days +`
- **Màn** · khách xem  
  `pages-admin3.js:168 · s + ' ngày: ' + nf.format(met.funnel[0].count) +`
- **Màn** · chốt thuê  
  `pages-admin3.js:168 · khách xem · ' + nf.format(met.funnel[6].count) +`
- **Màn** · Hàng chờ cặp tin trùng  
  `pages-admin3.js:170 · var subReview = !rv ?`
- **Màn** · cặp chờ chấm · cũ nhất  
  `pages-admin3.js:170 ·  tin trùng' : groups.length ? nf.format(pairs) +`
- **Màn** · Không còn cặp nào chờ chấm  
  `pages-admin3.js:170 ·  ' cặp chờ chấm · cũ nhất ' + waitText(oldest) :`
- **Màn** · Chấm cặp danh mục  
  `pages-admin3.js:172 · w({ to: '/admin/khoreview', icon: 'grid', label:`
- **Màn** · nhóm  
  `pages-admin3.js:172 ·  subReview, val: groups.length ? groups.length +`
- **Màn** · Tình hình danh mục  
  `pages-admin3.js:173 · ow({ to: '/admin/khostock', icon: 'home', label:`
- **Màn** · tin nằm trong nhóm đã gộp  
  `pages-admin3.js:173 · c', sub: st ? nf.format(st.merged_copies || 0) +`
- **Màn** · Số tin, nhóm gộp, tuổi tin  
  `pages-admin3.js:173 · ed_copies || 0) + ' tin nằm trong nhóm đã gộp' :`
- **Màn** · Tin cũ đang hỏi lại  
  `pages-admin3.js:174 · row({ to: '/admin/khoage', icon: 'clock', label:`
- **Màn** · Quá  
  `pages-admin3.js:174 · 'clock', label: 'Tin cũ đang hỏi lại', sub: ag ?`
- **Màn** · ngày chưa xác nhận  
  `pages-admin3.js:174 · , sub: ag ? 'Quá ' + (ag.threshold_days || 14) +`
- **Màn** · Tin quá ngưỡng, hỏi lại môi giới  
  `pages-admin3.js:174 · .threshold_days || 14) + ' ngày chưa xác nhận' :`
- **Màn** · Số liệu danh mục  
  `pages-admin3.js:175 · { to: '/admin/khometrics', icon: 'chart', label:`
- **Màn** · Còn  
  `pages-admin3.js:176 · ]) + (groups.length && groups.length < 5 ? hint(`
- **Màn** · nhóm nữa là bot nhắn bạn (đủ 5 nhóm, hoặc có ca chờ quá 3 ngày).  
  `pages-admin3.js:176 · length < 5 ? hint('Còn ' + (5 - groups.length) +`
- **Màn** · Đã đủ 5 nhóm chờ chấm: bot ops đã nhắn bạn.  
  `pages-admin3.js:177 · : groups.length ? hint(`
- **Màn** · Tuổi tin trên danh mục  
  `pages-admin3.js:181 · return UI.sec(`
- **Màn** · Xem tin cũ  
  `pages-admin3.js:181 ·  tin trên danh mục', U3.secLink('/admin/khoage',`
- **Màn** · ≤ 7 ngày  
  `pages-admin3.js:182 · bars(vals, [`
- **Màn** · Số tin theo tuổi tin  
  `pages-admin3.js:182 · (vals, ['≤ 7 ngày', '8–14', '15–30', '> 30'], 3,`
- **Màn** · Chờ MG xác nhận  
  `pages-admin3.js:183 · '<div class="v3-adm-tiles3">' + tile(`
- **Màn** · Sẽ ẩn trong 3 ngày  
  `pages-admin3.js:183 · MG xác nhận', nf.format(a.waiting || 0)) + tile(`
- **Màn** · Ẩn vì báo Đã thuê  
  `pages-admin3.js:183 · ide || 0), '', a.will_hide ? 'hot' : '') + tile(`
- **Màn** · Lỗi và cảnh báo của hệ thống  
  `pages-admin3.js:189 · var sub = !d ?`
- **Màn** · sự kiện đang mở  
  `pages-admin3.js:189 · i và cảnh báo của hệ thống' : n ? nf.format(n) +`
- **Màn** · mới nhất  
  `pages-admin3.js:189 · ' : n ? nf.format(n) + ' sự kiện đang mở' + (t ?`
- **Màn** · Không có sự kiện đang mở  
  `pages-admin3.js:189 · TCHours()) + ':' + p2(t.getUTCMinutes()) : '') :`
- **Màn** · Việc cần làm  
  `pages-admin3.js:190 · return UI.sec(`
- **Màn** · Nhật ký vận hành  
  `pages-admin3.js:190 · U3.row({ to: '/admin/ops', icon: 'clock', label:`
- **Màn** · Quản trị  
  `pages-admin3.js:192 · App.route('/admin',`
- **Màn** · Quản trị · Chỉ Khanh thấy trang này  
  `pages-admin3.js:193 · ctx.el.innerHTML =`
- **Màn** · Môi giới  
  `pages-admin3.js:202 · var brokerList = UI.sec(`
- **Màn** · Danh sách môi giới  
  `pages-admin3.js:202 · ow({ to: '/admin/brokers', icon: 'users', label:`
- **Màn** · Nhóm thử nghiệm  
  `pages-admin3.js:203 · .row({ to: '/admin/pilot', icon: 'check', label:`
- **Màn** · Ai đã làm việc nào trong các việc cần thử  
  `pages-admin3.js:203 · ', icon: 'check', label: 'Nhóm thử nghiệm', sub:`
- **Màn** · Yêu cầu hỗ trợ môi giới  
  `pages-admin3.js:204 · ow({ to: '/admin/support', icon: 'alert', label:`
- **Màn** · mới  
  `pages-admin3.js:204 · u cầu hỗ trợ môi giới', val: newBugs ? newBugs +`
- **Màn** · nhóm chờ chấm  
  `pages-admin3.js:209 · l: g.label, sub: g.sub, val: waiting ? waiting +`
- **Màn** · đã đổi  
  `pages-admin3.js:209 ·  waiting ? waiting + ' nhóm chờ chấm' : (n ? n +`
- **Màn** · Bot và mini app dùng giá trị mới trong vài giây, không cần khởi động lại. Token, khoá API và ID chat vẫn ở tệp .env.  
  `pages-admin3.js:211 · }).join('') + hint(`
- **Màn** · trang quản trị  
  `pages-admin3.js:213 · }, { what:`
- **Màn** · trang quản trị  
  `pages-admin3.js:213 · rị', skeleton: skeleton(5), errorHtml: failHtml(`
- **Màn** · Nhật ký thay đổi  
  `pages-admin3.js:220 · App.route('/admin/log',`
- **Màn** · Nhật ký thay đổi  
  `pages-admin3.js:221 · ctx.el.innerHTML = shell(`
- **Màn** · lệnh bot  
  `pages-admin3.js:227 · b: l.change, val: l.when + (l.source === 'bot' ?`
- **Màn** · nhật ký  
  `pages-admin3.js:229 · }, { what:`
- **Màn** · nhật ký  
  `pages-admin3.js:229 · ký', skeleton: skeleton(4), errorHtml: failHtml(`
- **Màn** · Chưa có thay đổi nào  
  `pages-admin3.js:230 · empty: stateBlock('clock',`
- **Màn** · Mỗi lần đổi cấu hình sẽ được ghi ở đây.  
  `pages-admin3.js:230 · pty: stateBlock('clock', 'Chưa có thay đổi nào',`
- **Màn** · Chưa tốt:  
  `pages-admin3.js:243 · if (b.bad_tags && b.bad_tags.length) lines.push(`
- **Màn** · Tốt:  
  `pages-admin3.js:244 ·  (b.good_tags && b.good_tags.length) lines.push(`
- **Màn** · MG hủy/dời:  
  `pages-admin3.js:245 · if (b.moved) lines.push(`
- **Màn** · Bỏ qua:  
  `pages-admin3.js:246 · if (b.skipped) lines.push(`
- **Màn** · Môi giới  
  `pages-admin3.js:247 · r_id), avatar: b.name || 'MG', label: (b.name ||`
- **Màn** · tài khoản thử  
  `pages-admin3.js:247 · abel: (b.name || 'Môi giới') + (b.test_account ?`
- **Màn** · Chưa có chip  
  `pages-admin3.js:248 · sub: lines.join(' · ') ||`
- **Màn** · Đánh giá môi giới  
  `pages-admin3.js:250 · App.route('/admin/reviews',`
- **Màn** · Đánh giá môi giới  
  `pages-admin3.js:252 · ctx.el.innerHTML = shell(`
- **Màn** · Từ 3 đánh giá  
  `pages-admin3.js:260 · return (enough.length ? UI.sec(`
- **Màn** · Chưa đủ dữ liệu  
  `pages-admin3.js:261 · (few.length ? UI.sec(`
- **Màn** · Chỉ để Khanh xem. Chưa ảnh hưởng xếp hạng hay ghép căn.  
  `pages-admin3.js:262 · hint(`
- **Màn** · đánh giá  
  `pages-admin3.js:263 · }, { what:`
- **Màn** · đánh giá  
  `pages-admin3.js:263 · iá', skeleton: skeleton(4), errorHtml: failHtml(`
- **Màn** · Chưa có đánh giá nào  
  `pages-admin3.js:264 · empty: stateBlock('doc',`
- **Màn** · Khách chấm sau buổi xem sẽ hiện ở đây. Môi giới không thấy.  
  `pages-admin3.js:264 · empty: stateBlock('doc', 'Chưa có đánh giá nào',`
- **Màn** · Đánh giá môi giới  
  `pages-admin3.js:272 · views/:broker', function (data) { return data ||`
- **Màn** · Đánh giá môi giới  
  `pages-admin3.js:273 · ctx.el.innerHTML = shell(`
- **Màn** · Môi giới  
  `pages-admin3.js:277 · head = '<h2 class="sr-only">' + esc(data.name ||`
- **Màn** · Điểm TB  
  `pages-admin3.js:277 · i giới') + '</h2><div class="v3-tiles">' + tile(`
- **Màn** · 90 ngày  
  `pages-admin3.js:277 · 3-tiles">' + tile('Điểm TB', starText(data.avg),`
- **Màn** · Đánh giá  
  `pages-admin3.js:277 · Điểm TB', starText(data.avg), '90 ngày') + tile(`
- **Màn** · có chấm sao  
  `pages-admin3.js:277 · gày') + tile('Đánh giá', nf.format(data.n || 0),`
- **Màn** · Dòng thời gian  
  `pages-admin3.js:278 · ponent(ctx.params.broker), icon: 'clock', label:`
- **Màn** · Từng bước giữa môi giới này và khách  
  `pages-admin3.js:278 · r), icon: 'clock', label: 'Dòng thời gian', sub:`
- **Màn** · Chưa có đánh giá nào  
  `pages-admin3.js:279 · ist.length) return head + tl + stateBlock('doc',`
- **Màn** · Chưa có khách nào chấm môi giới này trong 90 ngày qua.  
  `pages-admin3.js:279 · + tl + stateBlock('doc', 'Chưa có đánh giá nào',`
- **Màn** · Khách đã chấm  
  `pages-admin3.js:280 · return head + tl + UI.sec(`
- **Màn** · đã xem  
  `pages-admin3.js:282 · var homes = r.homes_seen ?`
- **Màn** · căn  
  `pages-admin3.js:282 · omes = r.homes_seen ? 'đã xem ' + r.homes_seen +`
- **Màn** · Không chọn chip  
  `pages-admin3.js:283 · return U3.row({ plain: true, label: tags ||`
- **Màn** · Bỏ qua  
  `pages-admin3.js:283 · ter(Boolean).join(' · '), val: r.stars == null ?`
- **Màn** · đánh giá  
  `pages-admin3.js:285 · }, { what:`
- **Màn** · đánh giá  
  `pages-admin3.js:285 · iá', skeleton: skeleton(4), errorHtml: failHtml(`
- **Màn** · Cầu Zalo  
  `pages-admin3.js:294 · App.route('/admin/zalo',`
- **Màn** · Cầu Zalo  
  `pages-admin3.js:295 · ctx.el.innerHTML = shell(`
- **Màn** · Đã kết nối  
  `pages-admin3.js:310 · tus === 'paired') return stateBlock('userCheck',`
- **Màn** · Cầu Zalo đang nhận tin từ tài khoản Zalo phụ.  
  `pages-admin3.js:310 · d') return stateBlock('userCheck', 'Đã kết nối',`
- **Màn** · Cầu Zalo chưa chạy  
  `pages-admin3.js:311 · s === 'offline') return stateBlock('smartphone',`
- **Màn** · Không nối được tới dịch vụ cầu Zalo. Kiểm tra dịch vụ trên máy chủ rồi thử lại.  
  `pages-admin3.js:311 · n stateBlock('smartphone', 'Cầu Zalo chưa chạy',`
- **Màn** · Thử lại  
  `pages-admin3.js:311 · tra dịch vụ trên máy chủ rồi thử lại.', zaloAct(`
- **Màn** · Đang tạo mã…  
  `pages-admin3.js:313 · if (!d.qr_png_b64) return stateBlock('scanText',`
- **Màn** · Mã QR sẽ hiện ở đây trong vài giây.  
  `pages-admin3.js:313 · 4) return stateBlock('scanText', 'Đang tạo mã…',`
- **Màn** · <img alt="Mã QR ghép Zalo" width="240" height="240" style="max-width:100%;padding:12px;border-radius:12px;background:var(--b-on-primary);box-sizing:content-box" src="data:image/png;base64,  
  `pages-admin3.js:315`
- **Màn** · Hết hạn sau  
  `pages-admin3.js:316`
- **Màn** · giây  
  `pages-admin3.js:316 · Hết hạn sau ' + nf.format(d.expires_in_s || 0) +`
- **Màn** · Mở Zalo trên điện thoại tài khoản phụ › Quét mã.  
  `pages-admin3.js:317 · hint(`
- **Màn** · Chưa ghép được  
  `pages-admin3.js:319 · n stateBlock('smartphone', status === 'failed' ?`
- **Màn** · Chưa kết nối  
  `pages-admin3.js:319 · phone', status === 'failed' ? 'Chưa ghép được' :`
- **Màn** · Mã hết lượt hoặc đăng nhập lỗi. Bấm Tạo mã QR để thử lại.  
  `pages-admin3.js:319 · ép được' : 'Chưa kết nối', status === 'failed' ?`
- **Màn** · Bấm Tạo mã QR rồi quét bằng Zalo trên điện thoại tài khoản phụ.  
  `pages-admin3.js:319 · hoặc đăng nhập lỗi. Bấm Tạo mã QR để thử lại.' :`
- **Màn** · Tạo mã QR  
  `pages-admin3.js:319 · g Zalo trên điện thoại tài khoản phụ.', zaloAct(`
- **Màn** · cầu Zalo  
  `pages-admin3.js:322 · what:`
- **Màn** · cầu Zalo  
  `pages-admin3.js:322 · lo', skeleton: skeleton(2), errorHtml: failHtml(`
- **Màn** · Chưa tạo được mã QR.  
  `pages-admin3.js:328 · ; }, function (e) { PF.haptic.error(); UI.toast(`
- **Màn** · Tạo mã QR  
  `pages-admin3.js:339 · ' || status === 'failed') return { main: { text:`
- **Màn** · Thử lại  
  `pages-admin3.js:340 · if (status === 'offline') return { main: { text:`
- **Màn** · Thay đổi từ  
  `pages-admin3.js:357 · return`
- **Màn** · . Chưa áp dụng: Điều khoản, landing, bot và cách tính phí vẫn theo số cũ tới ngày đó.  
  `pages-admin3.js:357 · ctive_text + ': ' + terms.pending.changes_text +`
- **Màn** · Giữ  
  `pages-admin3.js:361 · if (next === it.value) return`
- **Màn** · ? Thay đổi đang chờ cho mục này sẽ bị hủy.  
  `pages-admin3.js:361 · Giữ ' + it.label_vi + ' ở ' + fmtVal(it, next) +`
- **Màn** · Đổi  
  `pages-admin3.js:362 · return`
- **Màn** · từ  
  `pages-admin3.js:362 · return 'Đổi ' + it.label_vi +`
- **Màn** · thành  
  `pages-admin3.js:362 ·  + it.label_vi + ' từ ' + fmtVal(it, it.value) +`
- **Màn** · ? Số mới áp dụng từ  
  `pages-admin3.js:362 · l(it, it.value) + ' thành ' + fmtVal(it, next) +`
- **Màn** · ngày) và môi giới được báo để đồng ý lại.  
  `pages-admin3.js:363 · t_effective_text + ' (sau ' + terms.delay_days +`
- **Màn** · ">Bật  
  `pages-admin3.js:372 · o" data-bool="true" aria-checked="' + (!!pick) +`
- **Màn** · ">Tắt  
  `pages-admin3.js:373 · o" data-bool="false" aria-checked="' + (!pick) +`
- **Màn** · Giá trị · <input type="  
  `pages-admin3.js:376 · h +=`
- **Màn** · Từ  
  `pages-admin3.js:383 · range =`
- **Màn** · đến  
  `pages-admin3.js:383 · range = 'Từ ' + nf.format(it.min * sc) +`
- **Màn** · Mặc định  
  `pages-admin3.js:385 · h += '<p class="v3-adm-meta">' + esc(range +`
- **Màn** · hiện đang là giá trị đã đổi  
  `pages-admin3.js:385 · ặc định ' + fmtVal(it, it.default) + (canReset ?`
- **Màn** · Về mặc định  
  `pages-admin3.js:387 · '<div class="v3-adm-rowbtn">' + (canReset ?`
- **Màn** · Lưu  
  `pages-admin3.js:388`
- **Màn** · Nhập giờ dạng HH:MM.  
  `pages-admin3.js:395 ·  ? { ok: true, value: raw } : { ok: false, text:`
- **Màn** · Nhập một số.  
  `pages-admin3.js:398 · rim() || !isFinite(n)) return { ok: false, text:`
- **Màn** · Nhập số nguyên.  
  `pages-admin3.js:399 · & n !== Math.floor(n)) return { ok: false, text:`
- **Màn** · Giá trị phải từ  
  `pages-admin3.js:402 · return { ok: false, text:`
- **Màn** · đến  
  `pages-admin3.js:402 · : 'Giá trị phải từ ' + nf.format(it.min * sc2) +`
- **Màn** · Bật thu phí khách TrueNest? Giao dịch ghi từ bây giờ bị tính  
  `pages-admin3.js:407 · it.key === 'TRUENEST_FEE_ENABLED') return next ?`
- **Màn** · hoa hồng, và môi giới nhận tin báo ngay.  
  `pages-admin3.js:407 · ENEST_FEE_RATE, items.TRUENEST_FEE_RATE.value) +`
- **Màn** · Tắt thu phí khách TrueNest? Giao dịch mới không tính phí; nợ cũ tạm không nhắc, không chặn.  
  `pages-admin3.js:407 ·  + ' hoa hồng, và môi giới nhận tin báo ngay.' :`
- **Màn** · Bật chế độ dùng thử? Mọi môi giới dùng như Premium.  
  `pages-admin3.js:408 · if (it.key === 'PILOT_MODE') return next ?`
- **Màn** · Kết thúc giai đoạn thử nghiệm? Các giao dịch đã ghi vẫn được miễn phí giới thiệu.  
  `pages-admin3.js:408 · ế độ dùng thử? Mọi môi giới dùng như Premium.' :`
- **Màn** · Bật chế độ an toàn? Bot và mini app sẽ ẩn giá và chuyển khoản của gói Premium.  
  `pages-admin3.js:410 · f (it.key === 'PAYMENT_SAFE_MODE') return next ?`
- **Màn** · Tắt chế độ an toàn? Bot và mini app hiện lại giá và chuyển khoản như cũ.  
  `pages-admin3.js:410 · pp sẽ ẩn giá và chuyển khoản của gói Premium.' :`
- **Màn** · Bật căn tài trợ? Môi giới sẽ nạp được credit quảng cáo.  
  `pages-admin3.js:411 · if (it.key === 'SPONSOR_ENABLED') return next ?`
- **Màn** · Tắt căn tài trợ? Màn nạp credit sẽ ẩn; số dư của môi giới giữ nguyên.  
  `pages-admin3.js:411 · i trợ? Môi giới sẽ nạp được credit quảng cáo.' :`
- **Màn** · Đổi  
  `pages-admin3.js:412 · return termsAsk(it, next, terms) ||`
- **Màn** · từ  
  `pages-admin3.js:412 · msAsk(it, next, terms) || 'Đổi ' + it.label_vi +`
- **Màn** · thành  
  `pages-admin3.js:412 ·  + it.label_vi + ' từ ' + fmtVal(it, it.value) +`
- **Màn** · Có hiệu lực ngay.  
  `pages-admin3.js:412 · fmtVal(it, next) + '? ' + (APPLY_NOTE[it.key] ||`
- **Màn** · Đã lưu. Số mới áp dụng từ  
  `pages-admin3.js:416 ·  (terms.money_keys || []).indexOf(it.key) >= 0 ?`
- **Màn** · Đưa  
  `pages-admin3.js:438 · g(it.key); }, termsAsk(it, it.default, terms) ||`
- **Màn** · về mặc định (  
  `pages-admin3.js:438 · it, it.default, terms) || 'Đưa ' + it.label_vi +`
- **Màn** · Có hiệu lực ngay.  
  `pages-admin3.js:438 · it, it.default) + ')? ' + (APPLY_NOTE[it.key] ||`
- **Màn** · Gói test  
  `pages-admin3.js:447 · UI.sheet(`
- **Màn** · Chọn gói để thử trên tài khoản của  
  `pages-admin3.js:448 · body.innerHTML =`
- **Màn** · . Chỉ đổi gói của riêng tài khoản này.  
  `pages-admin3.js:448 · ể thử trên tài khoản của ' + esc(UI.address()) +`
- **Màn** · Miễn phí · Premium  
  `pages-admin3.js:449`
- **Màn** · Đã chuyển sang gói Miễn phí (test).  
  `pages-admin3.js:455 · UI.toast(res.tier === 'free' ?`
- **Màn** · Đã chuyển sang gói  
  `pages-admin3.js:455 · 'free' ? 'Đã chuyển sang gói Miễn phí (test).' :`
- **Màn** · (test) đến  
  `pages-admin3.js:455 · yển sang gói ' + (TIERS[res.tier] || res.tier) +`
- **Màn** · Cấu hình  
  `pages-admin3.js:463 · ctx.el.innerHTML = shell(`
- **Màn** · Không có nhóm này  
  `pages-admin3.js:480 · if (!g) return stateBlock('doc',`
- **Màn** · Quay lại và chọn một nhóm cấu hình.  
  `pages-admin3.js:480 · g) return stateBlock('doc', 'Không có nhóm này',`
- **Màn** · Phí lẽ ra phải trả (dùng thử)  
  `pages-admin3.js:489 · && sh) list.push(U3.row({ icon: 'wallet', label:`
- **Màn** · giao dịch khách TrueNest  
  `pages-admin3.js:489 · phải trả (dùng thử)', sub: sh.deals ? sh.deals +`
- **Màn** · Chưa có giao dịch nào  
  `pages-admin3.js:489 · deals ? sh.deals + ' giao dịch khách TrueNest' :`
- **Màn** · Gói test  
  `pages-admin3.js:490 · btn: 'data-test-tier', icon: 'userCheck', label:`
- **Màn** · Thanh toán  
  `pages-admin3.js:494 · ? UI.sec(`
- **Màn** · Căn tài trợ  
  `pages-admin3.js:494 · án') + U3.rows(list) + (sponsor.length ? UI.sec(`
- **Màn** · Việc của danh mục  
  `pages-admin3.js:496 ·  warn + '</div>' : '') + groups + (kex ? UI.sec(`
- **Màn** · Chạm một dòng để sửa. Đổi cấu hình có hiệu lực ngay và được ghi vào Nhật ký thay đổi.  
  `pages-admin3.js:496 · ck(kex.age.v) : '') : '') + (mine.length ? hint(`
- **Màn** · cấu hình  
  `pages-admin3.js:497 · }, { what:`
- **Màn** · cấu hình  
  `pages-admin3.js:497 · nh', skeleton: skeleton(5), errorHtml: failHtml(`
- **Màn** · Chấm cặp danh mục  
  `pages-admin3.js:507 · var KHO_TITLE = { khoreview:`
- **Màn** · Tình hình danh mục  
  `pages-admin3.js:507 · LE = { khoreview: 'Chấm cặp danh mục', khostock:`
- **Màn** · Tin cũ đang hỏi lại  
  `pages-admin3.js:507 · nh mục', khostock: 'Tình hình danh mục', khoage:`
- **Màn** · Số liệu danh mục  
  `pages-admin3.js:507 · mục', khoage: 'Tin cũ đang hỏi lại', khometrics:`
- **Màn** · Cấu hình  
  `pages-admin3.js:507 · , khometrics: 'Số liệu danh mục' }, groupTitle =`
- **Màn** · Cấu hình  
  `pages-admin3.js:511 · rams.group] && GROUP[ctx.params.group].label) ||`

### `webapp/static/v3/pages-pilotbug3.js` (20)

- **Màn** · Không tải được  
  `pages-pilotbug3.js:10 · function failure(e, what) { return U3.failure(e,`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại.  
  `pages-pilotbug3.js:10 · { return U3.failure(e, 'Không tải được ' + what,`
- **Màn** · ngày  
  `pages-pilotbug3.js:23 ·  ? p2(d.getHours()) + ':' + p2(d.getMinutes()) +`
- **Màn** · Đợt dùng thử đã kết thúc  
  `pages-pilotbug3.js:29 · if (!d.on) return UI.msg('check', T(`
- **Màn** · Cảm ơn bạn đã thử TrueNest. Mọi tính năng vẫn dùng bình thường.  
  `pages-pilotbug3.js:29 · I.msg('check', T('Đợt dùng thử đã kết thúc'), T(`
- **Màn** · Về trang chính  
  `pages-pilotbug3.js:30 · ef="' + U3.href('/') + '" data-go="/">' + esc(T(`
- **Màn** · Đã làm  
  `pages-pilotbug3.js:39 · PilotRows3.tile(T(`
- **Màn** · máy tự tích, cập nhật {when}  
  `pages-pilotbug3.js:39 · .length) + ' <small>/ ' + total + '</small>', T(`
- **Màn** · Còn lại  
  `pages-pilotbug3.js:40 · PilotRows3.tile(T(`
- **Màn** · việc chưa thử  
  `pages-pilotbug3.js:40 · mber(d.done) || done.length))), todo.length ? T(`
- **Màn** · Cảm ơn bạn!  
  `pages-pilotbug3.js:40 · length))), todo.length ? T('việc chưa thử') : T(`
- **Màn** · Chưa làm · {n}  
  `pages-pilotbug3.js:41 · ngth ? '<div class="adm-brokers__sec">' + esc(T(`
- **Màn** · Đã làm · {n}  
  `pages-pilotbug3.js:42 · ngth ? '<div class="adm-brokers__sec">' + esc(T(`
- **Màn** · Bạn không cần đánh dấu: làm xong là máy tự tích. Đã làm mà chưa được tích?  
  `pages-pilotbug3.js:43 · '<p class="pb-foot">' + esc(T(`
- **Màn** · Hỗ trợ ›  
  `pages-pilotbug3.js:43 · ) + '" data-go="/support/new?cat=app">' + esc(T(`
- **Màn** · Việc cần thử  
  `pages-pilotbug3.js:45 · App.route('/trial', T(`
- **Màn** · Việc cần thử  
  `pages-pilotbug3.js:46 · .innerHTML = shell('<h1 class="v3-h1">' + esc(T(`
- **Màn** · việc cần thử  
  `pages-pilotbug3.js:48 · { what: T(`
- **Màn** · Không tải được việc cần thử  
  `pages-pilotbug3.js:48 · rrorHtml: function (e) { return U3.failure(e, T(`
- **Màn** · Kiểm tra kết nối mạng rồi thử lại.  
  `pages-pilotbug3.js:48 · .failure(e, T('Không tải được việc cần thử'), T(`

### `webapp/static/v3/pilot-rows3.js` (23)

- **Màn** · Đã làm  
  `pilot-rows3.js:15 · var PILL = { done: ['open',`
- **Màn** · Chưa  
  `pilot-rows3.js:15 · ar PILL = { done: ['open', 'Đã làm'], todo: ['',`
- **Màn** · Không đo được tự động  
  `pilot-rows3.js:15 ·  làm'], todo: ['', 'Chưa'], unmeasured: ['soon',`
- **Màn** · Không đọc được  
  `pilot-rows3.js:15 · on', 'Không đo được tự động'], error: ['urgent',`
- **Màn** · Chưa có dữ liệu  
  `pilot-rows3.js:15 · rror: ['urgent', 'Không đọc được'], nodata: ['',`
- **Màn** · căn  
  `pilot-rows3.js:25 · case`
- **Màn** · {n} căn  
  `pilot-rows3.js:25 · case 'căn': return TN(`
- **Màn** · khách  
  `pilot-rows3.js:26 · case`
- **Màn** · {n} khách  
  `pilot-rows3.js:26 · case 'khách': return TN(`
- **Màn** · lịch  
  `pilot-rows3.js:27 · case`
- **Màn** · {n} lịch  
  `pilot-rows3.js:27 · case 'lịch': return TN(`
- **Màn** · lần  
  `pilot-rows3.js:29 · case`
- **Màn** · {n} lần  
  `pilot-rows3.js:29 · case 'lần': return TN(`
- **Màn** · kênh  
  `pilot-rows3.js:31 · case`
- **Màn** · {n} kênh  
  `pilot-rows3.js:31 · case 'kênh': return TN(`
- **Màn** · câu  
  `pilot-rows3.js:32 · case`
- **Màn** · {n} câu  
  `pilot-rows3.js:32 · case 'câu': return TN(`
- **Màn** · mục  
  `pilot-rows3.js:34 · case`
- **Màn** · {n} mục  
  `pilot-rows3.js:34 · case 'mục': return TN(`
- **Màn** · {count} · lần đầu {date}  
  `pilot-rows3.js:45 · if (broker && EN) info = mark.first_at ? T(`
- **Màn** · lần đầu  
  `pilot-rows3.js:46 · .unit ? ' ' + task.unit : '') + (mark.first_at ?`
- **Màn** · Không có dấu vết trong dữ liệu bot  
  `pilot-rows3.js:47 · k.how, task.how_tpl) : task.how) || (broker ? T(`
- **Màn** · Không có dấu vết trong dữ liệu bot  
  `pilot-rows3.js:47 · oker ? T('Không có dấu vết trong dữ liệu bot') :`

### `webapp/api_admin.py` (6)

- **Máy chủ** · Trang này chỉ dành cho quản trị.  
  `api_admin.py:9 · khoá «error_vi»`
- **Máy chủ** · Cần đăng nhập bằng Telegram.  
  `api_admin.py:12 · khoá «error_vi»`
- **Máy chủ** · Không tìm thấy căn.  
  `api_admin.py:108 · khoá «error_vi»`
- **Máy chủ** · Hôm nay đã nhắc cặp này rồi.  
  `api_admin.py:156 · khoá «error_vi»`
- **Máy chủ** · Môi giới này không có trong nhóm thử nghiệm.  
  `api_admin.py:415 · khoá «error_vi»`
- **Máy chủ** · Sự kiện này không còn trong nhật ký.  
  `api_admin.py:454 · khoá «error_vi»`

### `webapp/api_pilot.py` (10)

- **Máy chủ** · Không thấy báo lỗi này.  
  `api_pilot.py:39 · khoá «error_vi»`
- **Máy chủ** · Cần đăng nhập bằng Telegram.  
  `api_pilot.py:44 · khoá «error_vi»`
- **Máy chủ** · Trang này chỉ dành cho quản trị.  
  `api_pilot.py:46 · khoá «error_vi»`
- **Máy chủ** · Cần đăng nhập bằng Telegram.  
  `api_pilot.py:55 · khoá «error_vi»`
- **Máy chủ** · Trang này chỉ dành cho quản trị.  
  `api_pilot.py:57 · khoá «error_vi»`
- **Máy chủ** · Không thấy báo lỗi này.  
  `api_pilot.py:62 · khoá «error_vi»`
- **Máy chủ** · Cần đăng nhập bằng Telegram.  
  `api_pilot.py:67 · khoá «error_vi»`
- **Máy chủ** · Trang này chỉ dành cho quản trị.  
  `api_pilot.py:69 · khoá «error_vi»`
- **Máy chủ** · Dữ liệu báo lỗi không hợp lệ.  
  `api_pilot.py:76 · khoá «error_vi»`
- **Máy chủ** · Không thấy báo lỗi này.  
  `api_pilot.py:77 · khoá «error_vi»`

## Trang công khai · trang giới thiệu căn /s/, trang cá nhân /m/, kho, Premium, Điều khoản


### `webapp/broker_page.py` (1)

- **Máy chủ** · căn nổi bật  
  `broker_page.py:210 · feat`

### `webapp/broker_page_copy.py` (122)

- **Máy chủ** · Ngôn ngữ  
  `broker_page_copy.py:10 · TABLE`
- **Máy chủ** · Môi giới · {city} · {n} căn  
  `broker_page_copy.py:11 · TABLE`
- **Máy chủ** · Đã xác minh  
  `broker_page_copy.py:12 · TABLE`
- **Máy chủ** · {n} căn đã cho thuê  
  `broker_page_copy.py:13 · TABLE`
- **Máy chủ** · Danh sách  
  `broker_page_copy.py:15 · TABLE`
- **Máy chủ** · Bản đồ  
  `broker_page_copy.py:16 · TABLE`
- **Máy chủ** · Tìm theo tên, khu vực…  
  `broker_page_copy.py:17 · TABLE`
- **Máy chủ** · Tất cả  
  `broker_page_copy.py:19 · TABLE`
- **Máy chủ** · Căn nổi bật  
  `broker_page_copy.py:20 · TABLE`
- **Máy chủ** · Còn trống  
  `broker_page_copy.py:21 · TABLE`
- **Máy chủ** · Sắp trống  
  `broker_page_copy.py:22 · TABLE`
- **Máy chủ** · Chưa ưng căn nào?  
  `broker_page_copy.py:25 · TABLE`
- **Máy chủ** · Xác nhận hôm nay  
  `broker_page_copy.py:27 · TABLE`
- **Máy chủ** · Xác nhận hôm qua  
  `broker_page_copy.py:28 · TABLE`
- **Máy chủ** · Xác nhận {n} ngày trước  
  `broker_page_copy.py:29 · TABLE`
- **Máy chủ** · Nhắn Ember  
  `broker_page_copy.py:30 · TABLE`
- **Máy chủ** · Xem thêm {n} căn  
  `broker_page_copy.py:32 · TABLE`
- **Máy chủ** · {broker} chưa có căn nào đang cho thuê. Nhắn môi giới để hỏi thêm.  
  `broker_page_copy.py:33 · TABLE`
- **Máy chủ** · Không có căn hợp. Thử bỏ bớt bộ lọc.  
  `broker_page_copy.py:35 · TABLE`
- **Máy chủ** · Chưa tải được trang. Kiểm tra mạng rồi thử lại.  
  `broker_page_copy.py:36 · TABLE`
- **Máy chủ** · Thử lại  
  `broker_page_copy.py:37 · TABLE`
- **Máy chủ** · Bộ lọc  
  `broker_page_copy.py:40 · TABLE`
- **Máy chủ** · Phòng ngủ  
  `broker_page_copy.py:42 · TABLE`
- **Máy chủ** · Mọi mức giá  
  `broker_page_copy.py:43 · TABLE`
- **Máy chủ** · Dưới 8 triệu  
  `broker_page_copy.py:44 · TABLE`
- **Máy chủ** · 8 - 15 triệu  
  `broker_page_copy.py:45 · TABLE`
- **Máy chủ** · 15 - 25 triệu  
  `broker_page_copy.py:46 · TABLE`
- **Máy chủ** · Trên 25 triệu  
  `broker_page_copy.py:47 · TABLE`
- **Máy chủ** · Xem kết quả  
  `broker_page_copy.py:49 · TABLE`
- **Máy chủ** · Chọn để so sánh  
  `broker_page_copy.py:52 · TABLE`
- **Máy chủ** · Lưu căn  
  `broker_page_copy.py:55 · TABLE`
- **Máy chủ** · Đã lưu  
  `broker_page_copy.py:56 · TABLE`
- **Máy chủ** · Căn đã lưu ({n})  
  `broker_page_copy.py:57 · TABLE`
- **Máy chủ** · Danh sách chỉ lưu trên máy này.  
  `broker_page_copy.py:58 · TABLE`
- **Máy chủ** · Mở trong Telegram  
  `broker_page_copy.py:59 · TABLE`
- **Máy chủ** · Căn đã lưu  
  `broker_page_copy.py:60 · TABLE`
- **Máy chủ** · {n} căn  
  `broker_page_copy.py:63 · TABLE`
- **Máy chủ** · 1 căn  
  `broker_page_copy.py:63 · TABLE`
- **Máy chủ** · {k} khu vực  
  `broker_page_copy.py:64 · TABLE`
- **Máy chủ** · 1 khu vực  
  `broker_page_copy.py:64 · TABLE`
- **Máy chủ** · Môi giới · {city}  
  `broker_page_copy.py:65 · TABLE`
- **Máy chủ** · Xem dạng lưới  
  `broker_page_copy.py:66 · TABLE`
- **Máy chủ** · Liên hệ  
  `broker_page_copy.py:69 · TABLE`
- **Máy chủ** · {avg} · {n} đánh giá  
  `broker_page_copy.py:71 · TABLE`
- **Máy chủ** · Đánh giá của khách đã thuê  
  `broker_page_copy.py:72 · TABLE`
- **Máy chủ** · {n} đánh giá  
  `broker_page_copy.py:73 · TABLE`
- **Máy chủ** · Cần cải thiện  
  `broker_page_copy.py:75 · TABLE`
- **Máy chủ** · {n} căn ở {k} khu  
  `broker_page_copy.py:77 · TABLE`
- **Máy chủ** · Vị trí gần đúng, dựa trên thông tin tin đăng.  
  `broker_page_copy.py:79 · TABLE`
- **Máy chủ** · Mỗi số là một căn, ghim ở giữa khu vực của căn, không phải vị trí chính xác. Chạm số để xem căn.  
  `broker_page_copy.py:80 · TABLE`
- **Máy chủ** · Đang tải bản đồ…  
  `broker_page_copy.py:82 · TABLE`
- **Máy chủ** · Chưa có căn nào đủ thông tin khu vực để ghim lên bản đồ.  
  `broker_page_copy.py:83 · TABLE`
- **Máy chủ** · Vị trí theo khu, không ghi số nhà  
  `broker_page_copy.py:85 · TABLE`
- **Máy chủ** · {n} căn  
  `broker_page_copy.py:86 · TABLE`
- **Máy chủ** · Chưa tải được bản đồ. Xem danh sách khu bên dưới.  
  `broker_page_copy.py:87 · TABLE`
- **Máy chủ** · {broker} · {n} căn cho thuê ở {city}  
  `broker_page_copy.py:89 · TABLE`
- **Máy chủ** · {type} ở {area} từ {price}/tháng. Xem ảnh, giá và đặt lịch xem.  
  `broker_page_copy.py:90 · TABLE`
- **Máy chủ** · căn cho thuê ở {city}  
  `broker_page_copy.py:94 · TABLE`
- **Máy chủ** · từ {price} / tháng  
  `broker_page_copy.py:95 · TABLE`
- **Máy chủ** · Trang này không còn  
  `broker_page_copy.py:97 · TABLE`
- **Máy chủ** · Link có thể đã đổi hoặc trang đang tạm ẩn. Hỏi lại môi giới đã gửi link cho bạn.  
  `broker_page_copy.py:98 · TABLE`
- **Máy chủ** · Tìm căn qua TrueNest  
  `broker_page_copy.py:100 · TABLE`
- **Máy chủ** · Trang Môi giới cá nhân của tôi  
  `broker_page_copy.py:102 · TABLE`
- **Máy chủ** · Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.  
  `broker_page_copy.py:103 · TABLE`
- **Máy chủ** · {n} căn đang hiện · {k} căn ẩn  
  `broker_page_copy.py:104 · TABLE`
- **Máy chủ** · Xem như khách  
  `broker_page_copy.py:105 · TABLE`
- **Máy chủ** · Chia sẻ link  
  `broker_page_copy.py:106 · TABLE`
- **Máy chủ** · Hồ sơ  
  `broker_page_copy.py:107 · TABLE`
- **Máy chủ** · Ảnh đại diện  
  `broker_page_copy.py:108 · TABLE`
- **Máy chủ** · Ảnh người hoặc chữ cái đầu  
  `broker_page_copy.py:109 · TABLE`
- **Máy chủ** · Chữ {x}  
  `broker_page_copy.py:110 · TABLE`
- **Máy chủ** · Ảnh bìa  
  `broker_page_copy.py:111 · TABLE`
- **Máy chủ** · Bỏ trống thì không có ảnh bìa  
  `broker_page_copy.py:112 · TABLE`
- **Máy chủ** · Chưa có  
  `broker_page_copy.py:113 · TABLE`
- **Máy chủ** · Giới thiệu  
  `broker_page_copy.py:114 · TABLE`
- **Máy chủ** · Tên trang  
  `broker_page_copy.py:115 · TABLE`
- **Máy chủ** · Xác minh số  
  `broker_page_copy.py:117 · TABLE`
- **Máy chủ** · Qua nút chia sẻ của Telegram  
  `broker_page_copy.py:118 · TABLE`
- **Máy chủ** · Hiển thị  
  `broker_page_copy.py:122 · TABLE`
- **Máy chủ** · Bộ màu  
  `broker_page_copy.py:123 · TABLE`
- **Máy chủ** · Kiểu danh sách căn  
  `broker_page_copy.py:124 · TABLE`
- **Máy chủ** · Ảnh lớn  
  `broker_page_copy.py:125 · TABLE`
- **Máy chủ** · Nhóm căn  
  `broker_page_copy.py:126 · TABLE`
- **Máy chủ** · {n} mục  
  `broker_page_copy.py:127 · TABLE`
- **Máy chủ** · Căn ẩn khỏi trang  
  `broker_page_copy.py:128 · TABLE`
- **Máy chủ** · {n} căn  
  `broker_page_copy.py:129 · TABLE`
- **Máy chủ** · Cho Google tìm thấy trang  
  `broker_page_copy.py:130 · TABLE`
- **Máy chủ** · Tắt thì chỉ người có link mới mở được  
  `broker_page_copy.py:131 · TABLE`
- **Máy chủ** · Khi dán link lên Zalo, Facebook  
  `broker_page_copy.py:132 · TABLE`
- **Máy chủ** · Ảnh xem trước  
  `broker_page_copy.py:133 · TABLE`
- **Máy chủ** · Ảnh căn nổi bật  
  `broker_page_copy.py:134 · TABLE`
- **Máy chủ** · Dòng mô tả  
  `broker_page_copy.py:135 · TABLE`
- **Máy chủ** · Dòng «Đã xác minh · N căn đã cho thuê» do TrueNest tính, không sửa tay. Chỉ đếm căn chốt qua TrueNest; chưa có căn nào thì ẩn số.  
  `broker_page_copy.py:136 · TABLE`
- **Máy chủ** · Đã chép link trang Môi giới cá nhân.  
  `broker_page_copy.py:138 · TABLE`
- **Máy chủ** · Chưa lưu được. Kiểm tra mạng rồi thử lại.  
  `broker_page_copy.py:139 · TABLE`
- **Máy chủ** · Tên này đã có người dùng. Thử {suggest}.  
  `broker_page_copy.py:140 · TABLE`
- **Máy chủ** · Tên chỉ gồm chữ thường không dấu, số và dấu gạch ngang, dài 3–30 ký tự.  
  `broker_page_copy.py:141 · TABLE`
- **Máy chủ** · {you} đổi tên được lần nữa sau {date}.  
  `broker_page_copy.py:142 · TABLE`
- **Máy chủ** · Số Telegram khác số trong hồ sơ. Sửa số trong Hồ sơ rồi xác minh lại.  
  `broker_page_copy.py:143 · TABLE`
- **Máy chủ** · Trang Môi giới cá nhân có ở gói Premium. Khách xem được mọi căn của {you} qua một link.  
  `broker_page_copy.py:144 · TABLE`
- **Máy chủ** · Xem gói Premium  
  `broker_page_copy.py:145 · TABLE`
- **Máy chủ** · Trang Môi giới cá nhân đang ẩn vì gói Premium đã hết. Tên {slug} vẫn giữ cho {you}.  
  `broker_page_copy.py:146 · TABLE`
- **Máy chủ** · Theo username Telegram của {you}  
  `broker_page_copy.py:148 · TABLE`
- **Máy chủ** · {You} chưa có username Telegram nên link dùng tên tạm. Đặt username trong Telegram (Cài đặt › Tên người dùng) rồi mở lại màn này, link sẽ đổi theo.  
  `broker_page_copy.py:149 · TABLE`
- **Máy chủ** · Để xác minh số, {you} bấm nút bên dưới. Telegram chỉ gửi số của chính {you}.  
  `broker_page_copy.py:158 · APPROVED_2`
- **Máy chủ** · Chia sẻ số của tôi  
  `broker_page_copy.py:160 · APPROVED_2`
- **Máy chủ** · Đã gửi tin vào bot. Bấm nút chia sẻ số ở đó.  
  `broker_page_copy.py:161 · APPROVED_2`
- **Máy chủ** · Đã xác minh số. Trang Môi giới cá nhân của {you} hiện dấu «Đã xác minh».  
  `broker_page_copy.py:163 · APPROVED_2`
- **Máy chủ** · Các căn còn lại  
  `broker_page_copy.py:165 · APPROVED_2`
- **Máy chủ** · Trang Môi giới cá nhân  
  `broker_page_copy.py:167 · APPROVED_2`
- **Máy chủ** · Thêm nhóm  
  `broker_page_copy.py:169 · APPROVED_2`
- **Máy chủ** · Tên nhóm  
  `broker_page_copy.py:170 · APPROVED_2`
- **Máy chủ** · Đổi tên nhóm  
  `broker_page_copy.py:171 · APPROVED_2`
- **Máy chủ** · Xóa nhóm  
  `broker_page_copy.py:172 · APPROVED_2`
- **Máy chủ** · Xóa nhóm «{title}»? Các căn vẫn ở trang, chỉ bỏ khỏi nhóm.  
  `broker_page_copy.py:173 · APPROVED_2`
- **Máy chủ** · Chưa có nhóm nào. Thêm nhóm để xếp căn theo ý {you}.  
  `broker_page_copy.py:174 · APPROVED_2`
- **Máy chủ** · Tên nhóm tối đa 40 ký tự.  
  `broker_page_copy.py:175 · APPROVED_2`
- **Máy chủ** · Chưa có căn nào bị ẩn.  
  `broker_page_copy.py:176 · APPROVED_2`
- **Máy chủ** · Hiện lại  
  `broker_page_copy.py:177 · APPROVED_2`
- **Máy chủ** · Căn ẩn không hiện trên trang Môi giới cá nhân. Vẫn thấy trong Quản lý căn.  
  `broker_page_copy.py:178 · APPROVED_2`
- **Máy chủ** · Chưa tải được ảnh. Thử ảnh khác hoặc thử lại.  
  `broker_page_copy.py:180 · APPROVED_2`
- **Máy chủ** · Bỏ ảnh  
  `broker_page_copy.py:181 · APPROVED_2`

### `webapp/kho_public.py` (7)

- **Máy chủ** · căn hộ  
  `kho_public.py:38 · SEARCH_TYPE_LABELS`
- **Máy chủ** · biệt thự  
  `kho_public.py:41 · SEARCH_TYPE_LABELS`
- **Máy chủ** · Trang này chưa mở. Mời bạn quay lại sau.  
  `kho_public.py:110 · khoá «vi»`
- **Máy chủ** · Thiếu hoặc sai nội dung gửi lên.  
  `kho_public.py:303 · khoá «error_vi»`
- **Máy chủ** · Danh mục này chỉ để xem. Không dùng chương trình tự động để sao chép nội dung, ảnh hoặc giá. TrueNest có quyền chặn và truy cứu.  
  `kho_public.py:363 · khoá «vi»`
- **Máy chủ** · căn cho thuê  
  `kho_public.py:371 · khoá «homes»`
- **Máy chủ** · từ {price} / tháng  
  `kho_public.py:371 · khoá «from»`

### `webapp/landing_public.py` (2)

- **Máy chủ** · TrueNest · Kết nối môi giới và người thuê  
  `landing_public.py:22 · _META`
- **Máy chủ** · Kết nối môi giới và người thuê. Tối ưu hóa hành trình tìm và cho thuê bất động sản.  
  `landing_public.py:23 · _META`

### `webapp/photo_namebar.py` (1)

- **Máy chủ** · Môi giới  
  `photo_namebar.py:30 · FALLBACK_NAME`

### `webapp/premium_page.py` (17)

- **Máy chủ** · Gói Premium TrueNest  
  `premium_page.py:22 · khoá «title»`
- **Máy chủ** · Thêm công cụ để môi giới ghép khách và đăng tin nhanh hơn.  
  `premium_page.py:23 · khoá «lead»`
- **Máy chủ** · Gói Premium có  
  `premium_page.py:25 · khoá «benefits_head»`
- **Máy chủ** · Cách thanh toán  
  `premium_page.py:26 · khoá «how_head»`
- **Máy chủ** · Chuyển khoản {price} tới tài khoản bên dưới.  
  `premium_page.py:27 · TEXTS`
- **Máy chủ** · Nội dung chuyển khoản: mã tài khoản TrueNest (xem trong bot TrueNest, mục Gói).  
  `premium_page.py:28 · TEXTS`
- **Máy chủ** · Chuyển xong, nhập mã tài khoản rồi bấm «Tôi đã chuyển khoản». TrueNest đối chiếu, kích hoạt gói và bot sẽ báo lại.  
  `premium_page.py:29 · TEXTS`
- **Máy chủ** · Tài khoản nhận  
  `premium_page.py:30 · khoá «bank_head»`
- **Máy chủ** · Thông tin chuyển khoản đang được cập nhật.  
  `premium_page.py:31 · khoá «no_bank»`
- **Máy chủ** · Mã tài khoản  
  `premium_page.py:32 · khoá «code_label»`
- **Máy chủ** · Ví dụ: 123456789  
  `premium_page.py:33 · khoá «code_placeholder»`
- **Máy chủ** · Tôi đã chuyển khoản  
  `premium_page.py:34 · khoá «submit»`
- **Máy chủ** · Đã ghi nhận. TrueNest sẽ kích hoạt gói sau khi đối chiếu chuyển khoản.  
  `premium_page.py:35 · khoá «ok»`
- **Máy chủ** · Mã tài khoản chỉ gồm chữ số.  
  `premium_page.py:36 · khoá «bad_code»`
- **Máy chủ** · Thử lại sau ít phút nhé.  
  `premium_page.py:37 · khoá «rate_limited»`
- **Máy chủ** · Chưa gửi được, thử lại nhé.  
  `premium_page.py:38 · khoá «network»`
- **Máy chủ** · Về trang giới thiệu TrueNest  
  `premium_page.py:39 · khoá «back»`

### `webapp/public_guard.py` (4)

- **Máy chủ** · ảnh khác nhau  
  `public_guard.py:274`
- **Máy chủ** · căn khác nhau  
  `public_guard.py:278`
- **Máy chủ** · căn khác nhau  
  `public_guard.py:282`
- **Máy chủ** · đoán sai  
  `public_guard.py:365`

### `webapp/public_rate.py` (3)

- **Máy chủ** · Cảnh báo cào: IP đuôi …{ip_tail(ip)} chạm giới hạn {kind} {n} lần trong 10 phút.  
  `public_rate.py:108`
- **Máy chủ** · Cảnh báo dò lệnh: tài khoản …{tail} gõ lệnh quản trị {n} lần trong 10 phút (không phải admin).  
  `public_rate.py:149 · khoá «admin»`
- **Máy chủ** · Cảnh báo dò mã: …{tail} đoán sai mã liên kết {n} lần trong 10 phút.  
  `public_rate.py:150 · khoá «code»`

### `webapp/share.py` (41)

- **Máy chủ** · đã qua  
  `share.py:72`
- **Máy chủ** · Căn hộ  
  `share.py:153 · khoá «apartment»`
- **Máy chủ** · Nhà phố  
  `share.py:153 · khoá «house»`
- **Máy chủ** · Phòng trọ  
  `share.py:154 · khoá «room»`
- **Máy chủ** · Mặt bằng  
  `share.py:154 · khoá «commercial»`
- **Máy chủ** · Đông Bắc  
  `share.py:157 · khoá «northeast»`
- **Máy chủ** · Đông Nam  
  `share.py:158 · khoá «southeast»`
- **Máy chủ** · Tây Nam  
  `share.py:158 · khoá «southwest»`
- **Máy chủ** · Tây Bắc  
  `share.py:159 · khoá «northwest»`
- **Máy chủ** · Gợi ý nhà cho thuê  
  `share.py:161 · _DEFAULT_TITLE`
- **Máy chủ** · giá nhà nước  
  `share.py:203`
- **Máy chủ** · Ngày hẹn đã qua rồi ạ. {pronoun[:1].upper() + pronoun[1:]} chọn ngày khác giúp em nhé.  
  `share.py:224`
- **Máy chủ** · Ngày hẹn quá xa rồi ạ. {pronoun[:1].upper() + pronoun[1:]} chọn ngày gần hơn giúp em nhé.  
  `share.py:226`
- **Máy chủ** · Tin này không còn khả dụng. {pronoun[:1].upper() + pronoun[1:]} liên hệ trực tiếp môi giới giúp em nhé.  
  `share.py:228`
- **Máy chủ** · Chưa đặt được lịch, {pronoun} liên hệ trực tiếp môi giới giúp em nhé.  
  `share.py:229`
- **Máy chủ** · Được nuôi  
  `share.py:252`
- **Máy chủ** · Không nuôi  
  `share.py:254`
- **Máy chủ** · Căn hộ  
  `share.py:287 · type_label`
- **Máy chủ** · Căn hộ  
  `share.py:316 · type_label`
- **Máy chủ** · còn {n} ngày  
  `share.py:588 · _LIST_TEXT`
- **Máy chủ** · ngày còn lại  
  `share.py:589 · _LIST_TEXT`
- **Máy chủ** · Thêm căn khác  
  `share.py:590 · _LIST_TEXT`
- **Máy chủ** · Liên hệ  
  `share.py:591 · _LIST_TEXT`
- **Máy chủ** · Nhắn {ch}  
  `share.py:593 · _LIST_TEXT`
- **Máy chủ** · Căn cho {client_name}  
  `share.py:2783`
- **Máy chủ** · @font-face{font-family:'Be Vietnam Pro';font-style:normal;font-weight:400;font-display:swap;src:url(/static/v2/fonts/be-vietnam-pro-400-vietnamese.woff2) format('woff2')} ⏎ [data-renter] .hd-b{padding:var(--s-4) var(--gutter) 0} ⏎ [data-renter] .hd-b h1{font:var(--t-h1);margin:12px 0 0} ⏎ [data-renter] .hd-b__sub{font:var(--t-quiet);color:var(--c-muted);margin-top:2px} ⏎ [data-renter] .hd-b__row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding-top:var(--s-2)} ⏎ [data-renter] .langsw .ic{width:16px;height:16px;margin-right:2px} ⏎ [data-renter] .langsw .lang{height:26px;min-width:30px;padding:0 7px;border-radius:var(--r-pill);font:var(--t-mono-sm);text-decoration:none} ⏎ [data-renter] .langsw .lang[aria-current]{text-decoration:none} ⏎ [data-renter] a.hero{display:block} ⏎ [data-renter] .hero img{display:block;width:100%;height:100%;object-fit:cover} ⏎ [data-renter] .feat-b .pstrip{margin:0 8px;border-radius:14px;background:transparent} ⏎ [data-renter] .price,[data-renter] .noprice{color:var(--c-text)} ⏎ [data-renter] .price__per{color:var(--c-muted)} ⏎ [data-renter] .spec .ic,[data-renter] .offer-spec svg{color:var(--c-muted)} ⏎ [data-renter] .chip--blue{background:var(--c-surface);color:var(--c-text);border-color:var(--c-border)} ⏎ [data-renter] .chip--blue .ic{color:var(--c-muted)} ⏎ [data-renter] .langsw{flex-wrap:nowrap} ⏎ [data-renter] .langsw .lang{flex:none;font-weight:600} ⏎ [data-renter] .spec-grid--3{grid-template-columns:repeat(3,1fr)} ⏎ [data-renter] .feat-b__t{font:var(--t-card);margin-bottom:10px} ⏎ [data-renter] .feat-b__n{font:var(--t-meta);color:var(--c-muted);margin:-6px 0 10px} ⏎ [data-renter] .sec{padding:var(--s-4) var(--gutter) 0} ⏎ [data-renter] .sec .sec__h{margin-bottom:0} ⏎ [data-renter] .cmp thead th small{display:block;margin-top:2px;font:var(--t-quiet);color:var(--c-muted)} ⏎ [data-renter] .backbar a{display:inline-flex;align-items:center;min-height:var(--tap);color:var(--c-accent-text);font:var(--t-meta);text-decoration:none} ⏎ [data-renter] .bk-card{display:flex;flex-direction:column;gap:10px;margin-top:var(--s-3)} ⏎ {bkgroup_css('[data-renter] ')} ⏎ [data-renter] .bk-card .meta{margin:0;overflow-wrap:anywhere} ⏎ [data-renter] .zqr{position:fixed;inset:0;z-index:var(--z-sticky);display:flex;align-items:center;justify-content:center;padding:var(--gutter);background:var(--c-overlay)} ⏎ [data-renter] .zqr[hidden]{display:none} ⏎ [data-renter] .zqr__box{display:flex;flex-direction:column;align-items:center;gap:10px;width:100%;max-width:320px;padding:16px;border-radius:var(--r-sheet);background:var(--c-surface);border:1px solid var(--c-border);color:var(--c-text);text-align:center} ⏎ [data-renter] .zqr__img{display:block;width:100%;max-width:240px;height:auto;aspect-ratio:1/1;object-fit:contain;padding:8px;border-radius:12px;background:white} ⏎ [data-renter] .zqr__t{margin:0;font:var(--t-card)} ⏎ [data-renter] button.chip{font-family:inherit;cursor:pointer} ⏎ [data-renter] .bk-card{margin-bottom:var(--s-3)} ⏎ /* SCARD2 12/12: booking card look options (BK_LOOK); colours only via tokens: the status pair soon (chờ) / open (đã xác nhận) */ ⏎ [data-renter] .bk-card__hd{display:flex;align-items:center;gap:10px} ⏎ [data-renter] .bk-card__ic{flex:none;display:grid;place-items:center} ⏎ [data-renter] .bk-card__ic svg{width:22px;height:22px} ⏎ [data-renter] [data-bk-look] .bk-card[data-bk-card="pending"]{--bk-c:var(--b-soon);--bk-soft:var(--st-soon-soft);--bk-bd:var(--st-soon-bd)} ⏎ [data-renter] [data-bk-look] .bk-card[data-bk-card="confirmed"]{--bk-c:var(--b-open);--bk-soft:var(--st-open-soft);--bk-bd:var(--st-open-bd)} ⏎ [data-renter] [data-bk-look="1"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="1"] .bk-card[data-bk-card="confirmed"]{background:var(--bk-soft);border:1.5px solid var(--bk-bd)} ⏎ [data-renter] [data-bk-look="1"] .bk-card__ic{color:var(--bk-c)} ⏎ [data-renter] [data-bk-look="1"] .bk-card__t{font:600 16px/22px var(--f-body)} ⏎ [data-renter] [data-bk-look="2"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="2"] .bk-card[data-bk-card="confirmed"]{background:var(--bk-c);color:var(--b-surface)} ⏎ [data-renter] [data-bk-look="2"] .bk-card__ic{width:40px;height:40px;border-radius:50%;background:var(--b-surface);color:var(--bk-c)} ⏎ [data-renter] [data-bk-look="2"] .bk-card__t{font:600 16px/22px var(--f-body);color:var(--b-surface)} ⏎ [data-renter] [data-bk-look="2"] .bk-card .btn--sub{border-color:var(--b-surface)} ⏎ [data-renter] [data-bk-look="4"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="4"] .bk-card[data-bk-card="confirmed"]{background:var(--b-primary);color:var(--b-on-primary)} ⏎ [data-renter] [data-bk-look="4"] .bk-card__ic{width:40px;height:40px;border-radius:50%;background:var(--b-surface);color:var(--b-primary)} ⏎ [data-renter] [data-bk-look="4"] .bk-card__t{font:600 16px/22px var(--f-body);color:var(--b-on-primary)} ⏎ [data-renter] [data-bk-look="4"] .bk-card .btn--sub{border-color:var(--b-surface)} ⏎ [data-renter] [data-bk-look="4"] .bk-card__when{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin:-4px 0 2px;padding-left:50px;color:var(--b-on-primary);font-variant-numeric:tabular-nums} ⏎ [data-renter] [data-bk-look="4"] .bk-card__hm{font:600 34px/38px var(--f-body)} ⏎ [data-renter] [data-bk-look="4"] .bk-card__day{font:600 18px/24px var(--f-body)} ⏎ [data-renter] [data-bk-look="4"] .bk-card__when .bk-n{font-family:var(--f-num);font-weight:700} ⏎ [data-renter] [data-bk-look="4"] .bk-card__hm .bk-n{letter-spacing:-.5px} ⏎ [data-renter] [data-bk-look="3"] .bk-card[data-bk-card="pending"],[data-renter] [data-bk-look="3"] .bk-card[data-bk-card="confirmed"]{background:var(--bk-soft);border:1.5px solid var(--bk-bd);margin:0 0 var(--s-3)} ⏎ [data-renter] [data-bk-look="3"] .bk-card__ic{width:40px;height:40px;border-radius:50%;background:var(--bk-c);color:var(--b-surface)} ⏎ [data-renter] [data-bk-look="3"] .bk-card__t{font:600 16px/22px var(--f-body)} ⏎ [data-renter] .spec-grid .spec{min-width:0} ⏎ [data-renter] .spec-grid .spec__v{max-width:100%;overflow-wrap:anywhere} ⏎ [data-renter] .spec-grid .spec__l{max-width:100%;overflow-wrap:anywhere} ⏎ /* SHAREENTRY 09/12: the «Continue on Telegram» card (ui mock A, share-tg-entry-09-12); colours only via tokens */ ⏎ [data-renter] .tgs{margin:20px var(--gutter) 12px;padding:16px;border:1px solid var(--c-border);border-radius:16px;background:var(--c-surface)} ⏎ [data-renter] .tgs h2{margin:0 0 6px;font:var(--t-h2);color:var(--c-text)} ⏎ [data-renter] .tgs p{margin:0 0 14px;font:var(--t-meta);color:var(--c-muted)} ⏎ [data-renter] .tgs-ag{display:flex;align-items:center;gap:12px;padding:10px 12px;margin:0 0 12px;border:1px solid var(--c-border);border-radius:14px;background:var(--c-bg);text-decoration:none;color:var(--c-text)} ⏎ [data-renter] .tgs-ag i{flex:0 0 40px;height:40px;border-radius:50%;background:var(--c-border);display:flex;align-items:center;justify-content:center;font:600 16px var(--f-body);font-style:normal} ⏎ [data-renter] .tgs-ag span{flex:1;min-width:0} ⏎ [data-renter] .tgs-ag b{display:block;font:var(--t-card);overflow-wrap:anywhere} ⏎ [data-renter] .tgs-ag small{display:block;font:var(--t-meta);color:var(--c-muted)} ⏎ [data-renter] .tgs-ag s{text-decoration:none;color:var(--c-muted);font-size:22px} ⏎ [data-renter] .tgs-b{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:48px;padding:10px 14px;border-radius:var(--r-pill);border:0;font:var(--t-card);margin-bottom:10px;text-decoration:none;box-sizing:border-box;text-align:center} ⏎ [data-renter] .tgs-b1{background:var(--c-primary);color:var(--c-on-primary)} ⏎ [data-renter] .tgs .tgs-note{margin:2px 0 0;font:var(--t-quiet);color:var(--c-muted);text-align:center} ⏎ [data-renter] .tgs[data-in-tg] .tgs-note,[data-renter] .tgs[data-in-tg] .tgs-arrow{display:none} ⏎ /* BOOKALL + SMAP 08/12: viewing list, grid, map (ui/mock-bookall-2026-12-08, ui/mock-smap-2026-12-08); colours only via tokens */ ⏎ [data-renter] .bk2-dis{opacity:.5;cursor:not-allowed} ⏎ [data-renter] .bk2-sentbox{text-align:center;padding:8px 0} ⏎ [data-renter] .bk2-sentbox .sent__ic{margin:0 auto 10px} ⏎ [data-renter] .bk2-sentmb{margin:12px 0 0;align-self:stretch;text-align:left} ⏎ [data-renter] .bk2-sentacts{align-self:stretch;display:flex;flex-direction:column;gap:10px;margin-top:12px} ⏎ [data-renter] .bk2-sentacts .btn{margin:0;width:100%;box-sizing:border-box} ⏎ [data-renter] .bk2-sentmb{border-radius:14px} ⏎ [data-renter] .bk2-pick{margin-top:12px} ⏎ [data-renter] .bk2-pick__chip{margin-bottom:4px} ⏎ [data-renter] #v-bk[data-sent] [data-bk-hide-sent],[data-renter] #v-bk[data-sent] .sec__h{display:none} ⏎ [data-renter] .bk2-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:12px var(--gutter) 0} ⏎ [data-renter] .bk2-bar .cnt{font:var(--t-meta);color:var(--c-muted)} ⏎ [data-renter] .bk2-bar .seg{display:flex;gap:6px} ⏎ [data-renter] .bk2-bar .chip{display:inline-flex;align-items:center;gap:5px;min-height:32px;padding:0 12px} ⏎ [data-renter] .bk2-bar .chip svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round} ⏎ [data-renter] .lrow__img{position:relative} ⏎ [data-renter] .rt-app[data-bk-t]{padding-bottom:calc(88px + var(--safe-bottom))} ⏎ [data-renter] .rt-app[data-m-bar]{padding-bottom:calc(128px + var(--safe-bottom))} ⏎ {bookall_bar_css('[data-renter] ')}[data-renter] .bk2-off img{filter:grayscale(1);opacity:.55} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows{display:grid!important;grid-template-columns:1fr 1fr!important;gap:10px!important;margin:10px 0 0!important;padding:0 var(--gutter)!important;box-sizing:border-box} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow{flex-direction:column;margin:0!important;width:auto!important;min-width:0;align-self:start;padding:0;gap:0;position:relative;overflow:hidden} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .lrow__img{display:block;width:100%!important;height:auto!important;max-width:none!important;aspect-ratio:1/1} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .lrow__img img{width:100%;height:100%;object-fit:cover;border-radius:0} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .price small{display:block} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .price{font-size:18px} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .price--m{font-size:inherit} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__bd{padding:10px} ⏎ [data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__l,[data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__d,[data-renter] #v-list[data-view="grid"] > .s2-rows .s2-lrow__bd>.chip--open{display:none} ⏎ [data-renter] #v-list[data-view="map"] > .s2-rows,[data-renter] #v-list[data-view="map"] > .cmpbtn{display:none!important} ⏎ [data-renter] #v-list:not([data-view="map"]) [data-map-panel]{display:none} ⏎ [data-renter] .sm-wrap{margin:10px var(--gutter) 0} ⏎ [data-renter] .sm-frame{position:relative;width:100%;aspect-ratio:4/3;border-radius:14px;overflow:hidden;border:1px solid var(--c-border);background:var(--c-surface-quiet)} ⏎ [data-renter] .sm-img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover} ⏎ [data-renter] .sm-chip{position:absolute;left:8px;top:8px;background:var(--c-surface);color:var(--c-text);font:600 12px/16px var(--f-body);padding:3px 8px;border-radius:var(--r-pill);border:1px solid var(--c-border)} ⏎ [data-renter] .sm-pin{position:absolute;transform:translate(calc(-50% + var(--dx,0px)),calc(-50% + var(--dy,0px)));width:28px;height:28px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);display:grid;place-items:center;font:700 14px/1 var(--f-num);border:2px solid var(--c-surface);text-decoration:none} ⏎ [data-renter] .sm-pin.saved::after{content:"\2665";position:absolute;right:-8px;top:-10px;width:16px;height:16px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);border:1.5px solid var(--c-surface);font:700 10px/13px var(--f-num);text-align:center} ⏎ [data-renter] .sm-pin.off{background:var(--c-muted);color:var(--c-surface)} ⏎ [data-renter] .sm-note{font:var(--t-meta);color:var(--c-muted);margin:8px var(--gutter) 0} ⏎ [data-renter] .sm-cards{margin:8px var(--gutter) 0;display:flex;flex-direction:column;gap:6px} ⏎ [data-renter] .sm-card{display:flex;align-items:center;gap:10px;padding:8px;border:1px solid var(--c-border);border-radius:12px;background:var(--c-surface);color:inherit;text-decoration:none} ⏎ [data-renter] .sm-card .no{flex:0 0 26px;height:26px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);display:grid;place-items:center;font:700 13px/1 var(--f-num)} ⏎ [data-renter] .sm-card.off .no{background:var(--c-muted)} ⏎ [data-renter] .sm-card img,[data-renter] .sm-card__ph{width:44px;height:44px;border-radius:9px;object-fit:cover;flex:0 0 44px} ⏎ [data-renter] .sm-card .t{flex:1;min-width:0;font:var(--t-card)} ⏎ [data-renter] .sm-card .t b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis} ⏎ [data-renter] .sm-card .t small{display:block;font:var(--t-meta);color:var(--c-muted)} ⏎ [data-renter] .sm-card .t .chip{display:inline-block;margin-top:3px;font-size:12px;white-space:nowrap} ⏎ [data-renter] .sm-card.off{opacity:.62} ⏎ [data-renter] .sm-card.off .t b{text-decoration:line-through;font-weight:600} ⏎ [data-renter] .sm-miss{font:var(--t-meta);color:var(--c-muted);margin:8px var(--gutter) 0} ⏎ /* SASKQ 09/12: «Ask more about this home» (ui/mock-saskq-2026-12-08); colours only via tokens, taps >= 44 px */ ⏎ [data-renter] .sq-t{font:var(--t-h2);margin:0 0 4px} ⏎ [data-renter] .sq-sub{font:var(--t-meta);color:var(--c-muted);margin:0 0 12px} ⏎ [data-renter] .sq-lt{font:var(--t-card);margin:14px 0 2px} ⏎ [data-renter] .sq-chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px} ⏎ [data-renter] .sq-chips .chip{min-height:44px;padding:0 14px;font-size:14px;white-space:normal;text-align:left;cursor:pointer;font-family:inherit} ⏎ [data-renter] .sq-chips .chip[aria-pressed="true"]{background:var(--c-primary);border-color:transparent;color:var(--c-on-primary)} ⏎ [data-renter] .sq-ans{border:1px solid var(--c-border);border-radius:12px;padding:10px 12px;margin:0 0 12px;background:var(--c-surface)} ⏎ [data-renter] .sq-ans .k{font:var(--t-meta);color:var(--c-muted);margin:0} ⏎ [data-renter] .sq-ans .v{font:var(--t-card);margin:2px 0 0} ⏎ [data-renter] .sq-ans .btn{margin-top:10px;min-height:44px} ⏎ [data-renter] .sq-cnt{font:var(--t-meta);color:var(--c-muted);text-align:right;margin:4px 0 0} ⏎ [data-renter] .sq-ok{border-radius:12px;padding:10px 12px;margin:0 0 12px;background:var(--st-open-soft);color:var(--c-text);font:var(--t-meta)} ⏎ [data-renter] .sq-lock{font:var(--t-meta);color:var(--c-muted);margin:0 0 8px} ⏎ [data-renter] .sq-q{border-top:1px solid var(--c-border);padding:10px 0} ⏎ [data-renter] .sq-q:first-of-type{border-top:0} ⏎ [data-renter] .sq-q .row{display:flex;gap:8px;justify-content:space-between;align-items:flex-start} ⏎ [data-renter] .sq-q .q{font:var(--t-card);margin:0;overflow-wrap:anywhere} ⏎ [data-renter] .sq-q .a{margin:8px 0 0;padding:8px 10px;border-radius:10px;background:var(--c-surface);border:1px solid var(--c-border)} ⏎ [data-renter] .sq-q .a .k{font:var(--t-meta);color:var(--c-muted);margin:0} ⏎ [data-renter] .sq-q .a .v{font:var(--t-body);margin:2px 0 0;overflow-wrap:anywhere} ⏎ [data-renter] .sq-q .w,[data-renter] .sq-q .when{font:var(--t-meta);color:var(--c-muted);margin:2px 0 0} ⏎ [data-renter] .sq-q .w{margin-top:6px} ⏎ [data-renter] .sq-gap{margin-top:12px} ⏎ [data-renter] [data-sq-send]{min-height:44px} ⏎ [data-renter] [data-sq-send][disabled]{opacity:.5}  
  `share.py:3109 · PAGE_CSS`
- **Máy chủ** · Trang này đã hết hạn.  
  `share.py:3525 · khoá «error_vi»`
- **Máy chủ** · Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút.  
  `share.py:3534 · khoá «error_vi»`
- **Máy chủ** · Vui lòng nhập họ tên.  
  `share.py:3540 · khoá «error_vi»`
- **Máy chủ** · Vui lòng nhập số điện thoại đúng.  
  `share.py:3543 · khoá «error_vi»`
- **Máy chủ** · Vui lòng chọn cách liên lạc.  
  `share.py:3552 · khoá «error_vi»`
- **Máy chủ** · Tin này không còn khả dụng. {p[:1].upper() + p[1:]} liên hệ trực tiếp môi giới giúp em nhé.  
  `share.py:3585 · khoá «error_vi»`
- **Máy chủ** · Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút.  
  `share.py:3588 · khoá «error_vi»`
- **Máy chủ** · một căn  
  `share.py:3641 · home`
- **Máy chủ** · môi giới  
  `share.py:3650 · broker_name`
- **Máy chủ** · 📱 Mở buổi xem trong app  
  `share.py:3652 · khoá «text»`
- **Máy chủ** · ⚠️ Khách đã đặt lịch xem %s lúc %s nhưng môi giới %s chưa nhận được tin báo. Nhắn môi giới giúp.  
  `share.py:3655`
- **Máy chủ** · Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút.  
  `share.py:3676 · khoá «error_vi»`
- **Máy chủ** · Trang này đã hết hạn.  
  `share.py:3679 · khoá «error_vi»`
- **Máy chủ** · Tin không hợp lệ.  
  `share.py:3684 · khoá «error_vi»`
- **Máy chủ** · Lý do không hợp lệ.  
  `share.py:3689 · khoá «error_vi»`

### `webapp/share_text.py` (281)

- **Máy chủ** · Tiếng Việt  
  `share_text.py:11 · khoá «vi»`
- **Máy chủ** · Kết nối môi giới và người thuê tại Đà Nẵng  
  `share_text.py:18 · khoá «top»`
- **Máy chủ** · Gợi ý nhà cho thuê  
  `share_text.py:18 · khoá «default_title»`
- **Máy chủ** · So sánh nhanh  
  `share_text.py:19 · khoá «compare»`
- **Máy chủ** · Vuốt ngang để xem hết các căn  
  `share_text.py:19 · khoá «compare_hint»`
- **Máy chủ** · Danh sách  
  `share_text.py:20 · khoá «list»`
- **Máy chủ** · Chạm một căn để xem chi tiết  
  `share_text.py:20 · khoá «tap_detail»`
- **Máy chủ** · So sánh {n} căn  
  `share_text.py:21 · khoá «compare_n»`
- **Máy chủ** · {n} căn chọn riêng cho {_CLIENT_WORD}  
  `share_text.py:21 · khoá «selected»`
- **Máy chủ** · Liên hệ để biết giá  
  `share_text.py:22 · khoá «contact_price»`
- **Máy chủ** · Còn trống  
  `share_text.py:23 · khoá «available»`
- **Máy chủ** · Chưa xác nhận  
  `share_text.py:23 · khoá «uncertain»`
- **Máy chủ** · Mô tả  
  `share_text.py:23 · khoá «description»`
- **Máy chủ** · Xem thêm  
  `share_text.py:24 · khoá «more»`
- **Máy chủ** · Thu gọn  
  `share_text.py:24 · khoá «less»`
- **Máy chủ** · Đặt lịch xem  
  `share_text.py:24 · khoá «book»`
- **Máy chủ** · Báo tin sai  
  `share_text.py:24 · khoá «report»`
- **Máy chủ** · Họ tên của {_CLIENT_WORD} *  
  `share_text.py:25 · khoá «name»`
- **Máy chủ** · Số điện thoại *  
  `share_text.py:25 · khoá «phone»`
- **Máy chủ** · Ngày muốn xem  
  `share_text.py:25 · khoá «date»`
- **Máy chủ** · Số điện thoại được ghi nhận và chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc hiển thị ngay nếu {_CLIENT_WORD} đã là khách của môi giới đó).  
  `share_text.py:26 · khoá «phone_note»`
- **Máy chủ** · Ghi chú thêm (khung giờ, yêu cầu...)  
  `share_text.py:27 · khoá «note»`
- **Máy chủ** · Gửi yêu cầu →  
  `share_text.py:27 · khoá «send»`
- **Máy chủ** · Tin này có vấn đề gì?  
  `share_text.py:28 · khoá «report_title»`
- **Máy chủ** · Đã cho thuê rồi  
  `share_text.py:28 · khoá «rented»`
- **Máy chủ** · Giá không đúng  
  `share_text.py:28 · khoá «price_wrong»`
- **Máy chủ** · Ảnh không đúng thực tế  
  `share_text.py:29 · khoá «photo_wrong»`
- **Máy chủ** · Địa chỉ sai  
  `share_text.py:29 · khoá «address_wrong»`
- **Máy chủ** · Tiện ích không đúng thực tế  
  `share_text.py:30 · khoá «amenity_wrong»`
- **Máy chủ** · Gửi báo cáo  
  `share_text.py:30 · khoá «send_report»`
- **Máy chủ** · ✅ Đã gửi! Môi giới sẽ xác nhận giờ xem.  
  `share_text.py:31 · khoá «sent»`
- **Máy chủ** · Đang gửi...  
  `share_text.py:31 · khoá «sending»`
- **Máy chủ** · Số điện thoại chưa đúng.  
  `share_text.py:32 · khoá «bad_phone»`
- **Máy chủ** · ⚠️ Lỗi mạng, thử lại sau.  
  `share_text.py:32 · khoá «network»`
- **Máy chủ** · ⚠️ Gửi thất bại, thử lại sau.  
  `share_text.py:33 · khoá «send_failed»`
- **Máy chủ** · ✅ Cảm ơn! Chúng tôi sẽ kiểm tra lại tin này.  
  `share_text.py:33 · khoá «report_thanks»`
- **Máy chủ** · ⚠️ Gửi thất bại.  
  `share_text.py:34 · khoá «report_failed»`
- **Máy chủ** · Vui lòng chọn lý do.  
  `share_text.py:34 · khoá «choose_reason»`
- **Máy chủ** · Kết nối môi giới và người thuê tại Đà Nẵng  
  `share_text.py:35 · khoá «foot»`
- **Máy chủ** · Môi giới phụ trách  
  `share_text.py:35 · khoá «broker»`
- **Máy chủ** · Môi giới của {_CLIENT_WORD}  
  `share_text.py:36 · khoá «broker_you»`
- **Máy chủ** · Liên hệ qua TrueNest  
  `share_text.py:37 · khoá «contact»`
- **Máy chủ** · Gọi ngay  
  `share_text.py:37 · khoá «call»`
- **Máy chủ** · ‹ Danh sách  
  `share_text.py:37 · khoá «back»`
- **Máy chủ** · Căn {n}  
  `share_text.py:38 · khoá «listing»`
- **Máy chủ** · Khu vực  
  `share_text.py:38 · khoá «area»`
- **Máy chủ** · Toà nhà  
  `share_text.py:38 · khoá «building»`
- **Máy chủ** · Loại hình  
  `share_text.py:38 · khoá «type»`
- **Máy chủ** · Nội thất  
  `share_text.py:39 · khoá «dist_furnishing»`
- **Máy chủ** · Mã căn  
  `share_text.py:39 · khoá «dist_id»`
- **Máy chủ** · Hướng ban công  
  `share_text.py:40 · khoá «direction»`
- **Máy chủ** · Điều kiện thuê  
  `share_text.py:40 · khoá «conditions»`
- **Máy chủ** · Vị trí  
  `share_text.py:41 · khoá «location»`
- **Máy chủ** · Ngày vào ở  
  `share_text.py:41 · khoá «move_in»`
- **Máy chủ** · Tiền cọc  
  `share_text.py:41 · khoá «deposit»`
- **Máy chủ** · Thuê tối thiểu  
  `share_text.py:41 · khoá «min_lease»`
- **Máy chủ** · Thú cưng  
  `share_text.py:42 · khoá «pets»`
- **Máy chủ** · Chi phí hằng tháng  
  `share_text.py:42 · khoá «monthly»`
- **Máy chủ** · Phí quản lý  
  `share_text.py:43 · khoá «management»`
- **Máy chủ** · Phòng ngủ  
  `share_text.py:43 · khoá «bedrooms»`
- **Máy chủ** · Phòng tắm  
  `share_text.py:43 · khoá «bathrooms»`
- **Máy chủ** · Diện tích  
  `share_text.py:43 · khoá «size»`
- **Máy chủ** · Số tầng  
  `share_text.py:44 · khoá «floors»`
- **Máy chủ** · Nội thất  
  `share_text.py:44 · khoá «furnishing»`
- **Máy chủ** · Tiện ích  
  `share_text.py:44 · khoá «amenities»`
- **Máy chủ** · Điểm nổi bật  
  `share_text.py:45 · khoá «highlights»`
- **Máy chủ** · Căn hộ  
  `share_text.py:45 · khoá «property»`
- **Máy chủ** · Ảnh {i} của {title}  
  `share_text.py:45 · khoá «image»`
- **Máy chủ** · Yêu cầu đã được gửi.  
  `share_text.py:46 · khoá «booking_ok»`
- **Máy chủ** · Vui lòng kiểm tra lại thông tin.  
  `share_text.py:46 · khoá «booking_bad»`
- **Máy chủ** · Thao tác quá nhanh, vui lòng thử lại sau ít phút.  
  `share_text.py:47 · khoá «err_rate»`
- **Máy chủ** · Trang này đã hết hạn.  
  `share_text.py:47 · khoá «err_token»`
- **Máy chủ** · Ngày hẹn đã qua rồi ạ. Chọn ngày khác giúp em nhé.  
  `share_text.py:48 · khoá «err_past»`
- **Máy chủ** · Chưa đặt được lịch, vui lòng liên hệ trực tiếp môi giới giúp em nhé.  
  `share_text.py:49 · khoá «err_booking»`
- **Máy chủ** · Lý do không hợp lệ.  
  `share_text.py:50 · khoá «err_report»`
- **Máy chủ** · Tin không hợp lệ.  
  `share_text.py:50 · khoá «err_listing»`
- **Máy chủ** · Vui lòng nhập họ tên và số điện thoại đúng.  
  `share_text.py:51 · khoá «err_input»`
- **Máy chủ** · Số điện thoại chưa đúng.  
  `share_text.py:52 · khoá «js_bad_phone»`
- **Máy chủ** · Đang gửi...  
  `share_text.py:52 · khoá «js_sending»`
- **Máy chủ** · ✅ Đã gửi! Môi giới sẽ xác nhận giờ xem.  
  `share_text.py:53 · khoá «js_sent»`
- **Máy chủ** · ⚠️ Lỗi mạng, thử lại sau.  
  `share_text.py:53 · khoá «js_network»`
- **Máy chủ** · ⚠️ Gửi thất bại, thử lại sau.  
  `share_text.py:54 · khoá «js_failed»`
- **Máy chủ** · Vui lòng chọn lý do.  
  `share_text.py:54 · khoá «js_choose»`
- **Máy chủ** · ✅ Cảm ơn! Chúng tôi sẽ kiểm tra lại tin này.  
  `share_text.py:55 · khoá «js_thanks»`
- **Máy chủ** · ⚠️ Gửi thất bại.  
  `share_text.py:55 · khoá «js_report_failed»`
- **Máy chủ** · Giá thấp nhất và diện tích lớn nhất trong các căn còn trống  
  `share_text.py:114 · khoá «vi»`
- **Máy chủ** · Mở Google Maps  
  `share_text.py:128 · khoá «vi»`
- **Máy chủ** · Căn cho  
  `share_text.py:143 · _EXTRA`
- **Máy chủ** · phòng ngủ  
  `share_text.py:144 · _EXTRA`
- **Máy chủ** · Chưa đủ dữ liệu thị trường để so sánh  
  `share_text.py:146 · _EXTRA`
- **Máy chủ** · Đầy đủ  
  `share_text.py:147 · _EXTRA`
- **Máy chủ** · Cho nuôi  
  `share_text.py:148 · _EXTRA`
- **Máy chủ** · Đà Nẵng  
  `share_text.py:148 · _EXTRA`
- **Máy chủ** · Giá thuê  
  `share_text.py:149 · _EXTRA`
- **Máy chủ** · Căn hộ cho thuê  
  `share_text.py:149 · _EXTRA`
- **Máy chủ** · Gửi thất bại, thử lại sau.  
  `share_text.py:150 · _EXTRA`
- **Máy chủ** · Gửi thất bại.  
  `share_text.py:151 · _EXTRA`
- **Máy chủ** · Giá nhà nước  
  `share_text.py:195 · khoá «state_electricity»`
- **Máy chủ** · Rất tốt  
  `share_text.py:196 · khoá «market_very_good»`
- **Máy chủ** · Hợp lý  
  `share_text.py:196 · khoá «market_fair»`
- **Máy chủ** · Rất cao  
  `share_text.py:197 · khoá «market_very_high»`
- **Máy chủ** · thấp hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà  
  `share_text.py:198 · khoá «market_lower»`
- **Máy chủ** · cao hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà  
  `share_text.py:199 · khoá «market_higher»`
- **Máy chủ** · ngang trung vị căn cùng quận, số PN, loại nhà  
  `share_text.py:200 · khoá «market_equal»`
- **Máy chủ** · Giá {label}  
  `share_text.py:201 · khoá «market_price»`
- **Máy chủ** · Trung vị của {n} căn cùng quận, số PN, loại nhà · TrueNest phân tích  
  `share_text.py:202 · khoá «market_based_on»`
- **Máy chủ** · Chưa đủ dữ liệu thị trường  
  `share_text.py:203 · khoá «market_insufficient»`
- **Máy chủ** · Ngôn ngữ  
  `share_text.py:203 · khoá «language_aria»`
- **Máy chủ** · ⚠️ Chưa xác nhận còn trống.  
  `share_text.py:204 · khoá «uncertain_warning»`
- **Máy chủ** · Xác nhận hôm nay  
  `share_text.py:205 · khoá «fresh_today»`
- **Máy chủ** · Xác nhận hôm qua  
  `share_text.py:205 · khoá «fresh_yday»`
- **Máy chủ** · Xác nhận {n} ngày trước  
  `share_text.py:206 · khoá «fresh_days»`
- **Máy chủ** · Xác nhận lần cuối {n} ngày trước  
  `share_text.py:206 · khoá «fresh_last»`
- **Máy chủ** · ⚠️ Xác nhận lần cuối {n} ngày trước. Hỏi môi giới trước khi đi xem.  
  `share_text.py:207 · khoá «fresh_stale»`
- **Máy chủ** · Căn cho {name}  
  `share_text.py:208 · khoá «homes_for»`
- **Máy chủ** · Môi giới TrueNest  
  `share_text.py:208 · khoá «broker_default»`
- **Máy chủ** · Căn đã gửi trước đó  
  `share_text.py:281 · khoá «vi»`
- **Máy chủ** · Đã cho thuê  
  `share_text.py:295 · _SHARE_STATUS`
- **Máy chủ** · Môi giới có thể giới thiệu căn khác phù hợp cho {_CLIENT_WORD}.  
  `share_text.py:295 · _SHARE_STATUS`
- **Máy chủ** · Trống ngay  
  `share_text.py:307 · _AVAILABILITY_TEXT`
- **Máy chủ** · Từ {date}  
  `share_text.py:307 · _AVAILABILITY_TEXT`
- **Máy chủ** · Không còn trống  
  `share_text.py:307 · _AVAILABILITY_TEXT`
- **Máy chủ** · Chưa rõ ngày trống  
  `share_text.py:307 · _AVAILABILITY_TEXT`
- **Máy chủ** · Vui lòng nhập họ tên.  
  `share_text.py:320 · _VALIDATION_TEXT`
- **Máy chủ** · Vui lòng nhập số điện thoại đúng.  
  `share_text.py:320 · _VALIDATION_TEXT`
- **Máy chủ** · Ngày hẹn không hợp lệ. Chọn ngày khác giúp em nhé.  
  `share_text.py:320 · _VALIDATION_TEXT`
- **Máy chủ** · Số nước ngoài vui lòng thêm mã nước, ví dụ +82 10… hoặc +1 415…  
  `share_text.py:334 · khoá «vi»`
- **Máy chủ** · Chọn giờ xem  
  `share_text.py:346 · _R_TEXT`
- **Máy chủ** · Giờ Việt Nam  
  `share_text.py:347 · _R_TEXT`
- **Máy chủ** · từ {hour}  
  `share_text.py:351 · _R_TEXT`
- **Máy chủ** · Môi giới sẽ chốt giờ cụ thể trong buổi bạn chọn.  
  `share_text.py:352 · _R_TEXT`
- **Máy chủ** · Thông tin của bạn  
  `share_text.py:357 · _R_TEXT`
- **Máy chủ** · Đã gửi yêu cầu  
  `share_text.py:358 · _R_TEXT`
- **Máy chủ** · Môi giới sẽ liên hệ để chốt giờ cụ thể. Chưa có lịch nào được giữ cho tới lúc đó.  
  `share_text.py:359 · _R_TEXT`
- **Máy chủ** · Chưa gửi được  
  `share_text.py:364 · _R_TEXT`
- **Máy chủ** · Kiểm tra kết nối rồi thử lại. Thông tin của bạn vẫn còn.  
  `share_text.py:365 · _R_TEXT`
- **Máy chủ** · Thử lại  
  `share_text.py:370 · _R_TEXT`
- **Máy chủ** · chọn những căn này cho bạn  
  `share_text.py:371 · _R_TEXT`
- **Máy chủ** · Báo cho chúng tôi, sẽ kiểm tra lại  
  `share_text.py:373 · _R_TEXT`
- **Máy chủ** · Chọn một lý do  
  `share_text.py:375 · _R_TEXT`
- **Máy chủ** · Liên kết không còn hiệu lực  
  `share_text.py:376 · _R_TEXT`
- **Máy chủ** · Hãy liên hệ môi giới để nhận link mới.  
  `share_text.py:378 · _R_TEXT`
- **Máy chủ** · Không tìm thấy trang này  
  `share_text.py:381 · _R_TEXT`
- **Máy chủ** · Liên kết có thể đã hết hạn hoặc không đúng. Hãy liên hệ môi giới để nhận link mới.  
  `share_text.py:383 · _R_TEXT`
- **Máy chủ** · Các tin trong trang này đã gỡ  
  `share_text.py:388 · _R_TEXT`
- **Máy chủ** · Môi giới đã cập nhật danh sách. Hãy liên hệ trực tiếp để nhận gợi ý mới.  
  `share_text.py:390 · _R_TEXT`
- **Máy chủ** · Căn này đã được thuê  
  `share_text.py:395 · _R_TEXT`
- **Máy chủ** · Buổi hẹn không hợp lệ. Vui lòng chọn lại.  
  `share_text.py:397 · _R_TEXT`
- **Máy chủ** · Chỉ đặt được trong 7 ngày tới.  
  `share_text.py:400 · _R_TEXT`
- **Máy chủ** · Buổi này quá gần, cần đặt trước ít nhất 4 giờ. Vui lòng chọn buổi khác.  
  `share_text.py:403 · _R_TEXT`
- **Máy chủ** · Vui lòng chọn ngày và buổi xem.  
  `share_text.py:408 · _R_TEXT`
- **Máy chủ** · Bạn đã có lịch xem căn này. Muốn đổi ngày thì hủy lịch cũ trước.  
  `share_text.py:411 · _R_TEXT`
- **Máy chủ** · Yêu cầu đang chờ môi giới xác nhận.  
  `share_text.py:416 · _R_TEXT`
- **Máy chủ** · Lịch xem đã xác nhận: {at}.  
  `share_text.py:419 · _R_TEXT`
- **Máy chủ** · Môi giới không nhận được lịch này.  
  `share_text.py:421 · _R_TEXT`
- **Máy chủ** · Lịch xem đã bị hủy.  
  `share_text.py:424 · _R_TEXT`
- **Máy chủ** · Yêu cầu đặt lịch đã hết hạn.  
  `share_text.py:426 · _R_TEXT`
- **Máy chủ** · Chưa thấy liên hệ? Gọi môi giới  
  `share_text.py:428 · _R_TEXT`
- **Máy chủ** · Không tìm thấy lịch đặt này.  
  `share_text.py:431 · _R_TEXT`
- **Máy chủ** · Hủy lịch  
  `share_text.py:433 · _R_TEXT`
- **Máy chủ** · Hủy lịch này? Môi giới sẽ không còn thấy số của bạn.  
  `share_text.py:434 · _R_TEXT`
- **Máy chủ** · Lịch đã tới giờ, vui lòng liên hệ môi giới.  
  `share_text.py:439 · _R_TEXT`
- **Máy chủ** · Giữ lịch  
  `share_text.py:443 · _R_TEXT`
- **Máy chủ** · Chưa kiểm tra được lịch xem. Kiểm tra kết nối rồi thử lại.  
  `share_text.py:444 · _R_TEXT`
- **Máy chủ** · Đang kiểm tra lịch xem…  
  `share_text.py:449 · _R_TEXT`
- **Máy chủ** · Quét mã để nhắn Zalo  
  `share_text.py:452 · _R_TEXT`
- **Máy chủ** · Mở Zalo  
  `share_text.py:454 · _R_TEXT`
- **Máy chủ** · Liên lạc qua  
  `share_text.py:456 · _R_TEXT`
- **Máy chủ** · Chọn cách liên lạc hợp lệ.  
  `share_text.py:461 · _R_TEXT`
- **Máy chủ** · Chọn cách môi giới liên lạc với bạn.  
  `share_text.py:464 · _R_TEXT`
- **Máy chủ** · Danh sách xem  
  `share_text.py:477 · _BK_TEXT`
- **Máy chủ** · {n} căn  
  `share_text.py:478 · _BK_TEXT`
- **Máy chủ** · {n} căn  
  `share_text.py:479 · _BK_TEXT`
- **Máy chủ** · Thêm vào danh sách  
  `share_text.py:480 · _BK_TEXT`
- **Máy chủ** · Đã thêm ✓  
  `share_text.py:481 · _BK_TEXT`
- **Máy chủ** · Đặt lịch xem  
  `share_text.py:482 · _BK_TEXT`
- **Máy chủ** · ＋ Thêm vào danh sách xem  
  `share_text.py:483 · _BK_TEXT`
- **Máy chủ** · ✓ Đã trong danh sách xem · Bỏ  
  `share_text.py:485 · _BK_TEXT`
- **Máy chủ** · ✓ Trong danh sách xem  
  `share_text.py:487 · _BK_TEXT`
- **Máy chủ** · Căn này đã cho thuê nên không thêm vào danh sách xem được.  
  `share_text.py:489 · _BK_TEXT`
- **Máy chủ** · Môi giới có thể giới thiệu căn khác phù hợp cho bạn.  
  `share_text.py:494 · _BK_TEXT`
- **Máy chủ** · Một buổi xem được tối đa 5 căn.  
  `share_text.py:497 · _BK_TEXT`
- **Máy chủ** · Xác nhận đặt lịch xem  
  `share_text.py:499 · _BK_TEXT`
- **Máy chủ** · Một ngày và một buổi cho cả các căn dưới đây  
  `share_text.py:501 · _BK_TEXT`
- **Máy chủ** · Các căn sẽ xem ({n}/5)  
  `share_text.py:504 · _BK_TEXT`
- **Máy chủ** · Bỏ tích căn nào bạn không muốn xem trong buổi này.  
  `share_text.py:506 · _BK_TEXT`
- **Máy chủ** · Đã cho thuê, không đặt được  
  `share_text.py:509 · _BK_TEXT`
- **Máy chủ** · Ngày và buổi xem  
  `share_text.py:511 · _BK_TEXT`
- **Máy chủ** · Gửi yêu cầu cho {n} căn →  
  `share_text.py:512 · _BK_TEXT`
- **Máy chủ** · Số điện thoại chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc ngay nếu bạn đã là khách của môi giới đó).  
  `share_text.py:514 · _BK_TEXT`
- **Máy chủ** · Chọn ít nhất một căn để gửi.  
  `share_text.py:519 · _BK_TEXT`
- **Máy chủ** · Đã gửi yêu cầu cho {n} căn  
  `share_text.py:521 · _BK_TEXT`
- **Máy chủ** · Môi giới sẽ liên hệ chốt giờ cụ thể cho cả {n} căn. Chưa có lịch nào được giữ cho tới lúc đó.  
  `share_text.py:523 · _BK_TEXT`
- **Máy chủ** · Bạn có thể quay lại trang này bất cứ lúc nào để xem môi giới đã xác nhận lịch chưa.  
  `share_text.py:528 · _BK_TEXT`
- **Máy chủ** · Về danh sách  
  `share_text.py:533 · _BK_TEXT`
- **Máy chủ** · Yêu cầu xem {n} căn  
  `share_text.py:534 · _BK_TEXT`
- **Máy chủ** · Đang chờ môi giới xác nhận  
  `share_text.py:536 · _BK_TEXT`
- **Máy chủ** · Môi giới sẽ chốt giờ cụ thể cho cả {n} căn. Bạn có thể quay lại trang này bất cứ lúc nào để xem lịch.  
  `share_text.py:538 · _BK_TEXT`
- **Máy chủ** · Hủy yêu cầu  
  `share_text.py:543 · _BK_TEXT`
- **Máy chủ** · Đã hẹn xem {n} căn  
  `share_text.py:544 · _BK_TEXT`
- **Máy chủ** · Môi giới {name} đã xác nhận  
  `share_text.py:546 · _BK_TEXT`
- **Máy chủ** · Hủy lịch xem  
  `share_text.py:548 · _BK_TEXT`
- **Máy chủ** · Chờ xác nhận  
  `share_text.py:549 · _BK_TEXT`
- **Máy chủ** · Xem được  
  `share_text.py:550 · _BK_TEXT`
- **Máy chủ** · Không xem được  
  `share_text.py:551 · _BK_TEXT`
- **Máy chủ** · Đã hẹn xem · {y} trong {n} căn xem được  
  `share_text.py:552 · _BK_TEXT`
- **Máy chủ** · Căn không xem được: chủ nhà chưa cho xem. Môi giới có thể gợi ý căn khác phù hợp.  
  `share_text.py:555 · _BK_TEXT`
- **Máy chủ** · Đã hẹn xem · giờ hẹn giữ nguyên  
  `share_text.py:560 · _BK_TEXT`
- **Máy chủ** · Căn mới thêm đang chờ môi giới xác nhận với chủ nhà. Giờ hẹn các căn đã xem được không đổi.  
  `share_text.py:562 · _BK_TEXT`
- **Máy chủ** · Môi giới chưa xác nhận  
  `share_text.py:567 · _BK_TEXT`
- **Máy chủ** · Chờ trên 2 giờ  
  `share_text.py:569 · _BK_TEXT`
- **Máy chủ** · Môi giới chưa xác nhận lịch xem {n} căn của bạn. Hãy liên hệ trực tiếp để chốt giờ:  
  `share_text.py:571 · _BK_TEXT`
- **Máy chủ** · Yêu cầu của bạn vẫn còn hiệu lực. Nếu môi giới xác nhận, lịch sẽ hiện ở đầu trang này.  
  `share_text.py:576 · _BK_TEXT`
- **Máy chủ** · Hôm nay  
  `share_text.py:581 · _BK_TEXT`
- **Máy chủ** · Ngày mai  
  `share_text.py:582 · _BK_TEXT`
- **Máy chủ** · Ngày kia  
  `share_text.py:583 · _BK_TEXT`
- **Máy chủ** · gửi lúc {at}  
  `share_text.py:584 · _BK_TEXT`
- **Máy chủ** · Danh sách  
  `share_text.py:585 · _BK_TEXT`
- **Máy chủ** · ‹ Chi tiết căn  
  `share_text.py:587 · _BK_TEXT`
- **Máy chủ** · Bản đồ  
  `share_text.py:589 · _BK_TEXT`
- **Máy chủ** · {n} căn  
  `share_text.py:590 · _BK_TEXT`
- **Máy chủ** · Vị trí gần đúng  
  `share_text.py:591 · _BK_TEXT`
- **Máy chủ** · Ghim là vị trí gần đúng, không phải địa chỉ chính xác. Chạm một căn để xem chi tiết.  
  `share_text.py:592 · _BK_TEXT`
- **Máy chủ** · {n} căn chưa có vị trí trên bản đồ  
  `share_text.py:597 · _BK_TEXT`
- **Máy chủ** · 1 căn chưa có vị trí trên bản đồ  
  `share_text.py:599 · _BK_TEXT`
- **Máy chủ** · Căn bạn đã lưu  
  `share_text.py:609 · _MASK_TEXT`
- **Máy chủ** · {n} căn từ trang của {broker}  
  `share_text.py:610 · _MASK_TEXT`
- **Máy chủ** · môi giới của các căn này  
  `share_text.py:612 · _MASK_TEXT`
- **Máy chủ** · Hỏi thêm về căn  
  `share_text.py:624 · _SQ_TEXT`
- **Máy chủ** · Chọn câu hỏi hoặc tự gõ. Câu nào tin đăng đã có, bạn thấy câu trả lời ngay.  
  `share_text.py:625 · _SQ_TEXT`
- **Máy chủ** · Cọc mấy tháng?  
  `share_text.py:630 · _SQ_TEXT`
- **Máy chủ** · Thuê tối thiểu bao lâu?  
  `share_text.py:631 · _SQ_TEXT`
- **Máy chủ** · Điện, nước tính thế nào?  
  `share_text.py:633 · _SQ_TEXT`
- **Máy chủ** · Giá đã gồm phí quản lý chưa?  
  `share_text.py:635 · _SQ_TEXT`
- **Máy chủ** · Nuôi thú cưng được không?  
  `share_text.py:637 · _SQ_TEXT`
- **Máy chủ** · Khi nào vào ở được?  
  `share_text.py:639 · _SQ_TEXT`
- **Máy chủ** · Gõ câu hỏi của bạn (tối đa 300 ký tự)  
  `share_text.py:640 · _SQ_TEXT`
- **Máy chủ** · Gửi câu hỏi  
  `share_text.py:642 · _SQ_TEXT`
- **Máy chủ** · Câu hỏi của bạn  
  `share_text.py:643 · _SQ_TEXT`
- **Máy chủ** · Theo tin đăng:  
  `share_text.py:644 · _SQ_TEXT`
- **Máy chủ** · Vẫn hỏi môi giới  
  `share_text.py:645 · _SQ_TEXT`
- **Máy chủ** · Cọc {v}  
  `share_text.py:647 · _SQ_TEXT`
- **Máy chủ** · Đang chờ trả lời  
  `share_text.py:648 · _SQ_TEXT`
- **Máy chủ** · Đã trả lời  
  `share_text.py:649 · _SQ_TEXT`
- **Máy chủ** · Hôm nay  
  `share_text.py:650 · _SQ_TEXT`
- **Máy chủ** · Hôm qua  
  `share_text.py:651 · _SQ_TEXT`
- **Máy chủ** · Bạn đang có 3 câu chờ trả lời. Chờ môi giới trả lời rồi hỏi tiếp nhé.  
  `share_text.py:652 · _SQ_TEXT`
- **Máy chủ** · Tôi đồng ý để TrueNest lưu họ tên, số điện thoại và ghi chú này để môi giới hẹn giờ xem căn, theo Chính sách quyền riêng tư.  
  `share_text.py:663 · _CONSENT_TEXT`
- **Máy chủ** · Vui lòng tích ô đồng ý để gửi yêu cầu.  
  `share_text.py:663 · _CONSENT_TEXT`
- **Máy chủ** · Chính sách quyền riêng tư  
  `share_text.py:663 · _CONSENT_TEXT`
- **Máy chủ** · Hôm nay  
  `share_text.py:699 · _CALENDAR_TEXT`
- **Máy chủ** · Ngày khác  
  `share_text.py:699 · _CALENDAR_TEXT`
- **Máy chủ** · Chọn ngày  
  `share_text.py:699 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng trước  
  `share_text.py:699 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng sau  
  `share_text.py:699 · _CALENDAR_TEXT`
- **Máy chủ** · Hôm nay  
  `share_text.py:699 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 1  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 2  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 3  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 4  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 5  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 6  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 7  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 8  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 9  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 10  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 11  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tháng 12  
  `share_text.py:700 · _CALENDAR_TEXT`
- **Máy chủ** · Tiếp tục trên Telegram  
  `share_text.py:721 · khoá «tgs_title»`
- **Máy chủ** · Lưu căn bạn thích, nhận căn mới hợp nhu cầu và nhắn lại môi giới ngay trong Telegram.  
  `share_text.py:722 · khoá «tgs_sub»`
- **Máy chủ** · Xem danh mục cho thuê của môi giới này  
  `share_text.py:723 · khoá «tgs_agent»`
- **Máy chủ** · {n} căn đang có  
  `share_text.py:723 · khoá «tgs_agent_n»`
- **Máy chủ** · Tạo yêu cầu thuê nhà  
  `share_text.py:724 · khoá «tgs_btn_new»`
- **Máy chủ** · Cần có Telegram. Chưa cài? Tải Telegram rồi quay lại bấm nút này.  
  `share_text.py:725 · khoá «tgs_note»`
- **Máy chủ** · Thứ 2  
  `share_text.py:752 · WEEKDAY_SHORT`
- **Máy chủ** · Thứ 3  
  `share_text.py:752 · WEEKDAY_SHORT`
- **Máy chủ** · Thứ 4  
  `share_text.py:752 · WEEKDAY_SHORT`
- **Máy chủ** · Thứ 5  
  `share_text.py:752 · WEEKDAY_SHORT`
- **Máy chủ** · Thứ 6  
  `share_text.py:752 · WEEKDAY_SHORT`
- **Máy chủ** · Thứ 7  
  `share_text.py:752 · WEEKDAY_SHORT`
- **Máy chủ** · đánh giá  
  `share_text.py:869 · noun`

### `webapp/share_track.py` (9)

- **Máy chủ** · Nhận tin báo qua Telegram  
  `share_track.py:20 · khoá «a_t»`
- **Máy chủ** · Môi giới xác nhận, đổi giờ hay hủy lịch, bạn sẽ nhận tin ngay trong Telegram. Không cần nhập thêm gì.  
  `share_track.py:21 · khoá «a_p»`
- **Máy chủ** · Nhận báo qua Telegram  
  `share_track.py:22 · khoá «a_b»`
- **Máy chủ** · Không dùng Telegram? Quay lại trang này bất cứ lúc nào để xem trạng thái.  
  `share_track.py:23 · khoá «a_n»`
- **Máy chủ** · Trang theo dõi lịch của bạn  
  `share_track.py:24 · khoá «b_t»`
- **Máy chủ** · Đang chờ  
  `share_track.py:25 · khoá «b_chip»`
- **Máy chủ** · Lưu đường link này. Mở lại bất cứ lúc nào để xem môi giới đã xác nhận, đổi giờ hay hủy.  
  `share_track.py:26 · khoá «b_p»`
- **Máy chủ** · Sao chép link  
  `share_track.py:27 · khoá «b_copy»`
- **Máy chủ** · Link này riêng cho bạn, đừng chia sẻ cho người khác.  
  `share_track.py:28 · khoá «b_n»`
