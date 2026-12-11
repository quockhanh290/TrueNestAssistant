# Nhãn «xác nhận còn trống N ngày trước» — Khanh DUYỆT 11/12/2026: phương án A, câu 5 thứ tiếng nguyên văn bảng dưới, làm /s/ + /m/ (/kho để sau)

Ảnh mẫu cùng thư mục (390px; các nhãn được chèn vào trang /s/ thật chạy trên dữ liệu demo):
00 hiện tại · 01 phương án A: một dòng riêng dưới thông số (chip «Còn trống» giữ nguyên) · 02 phương án B: gộp tuổi vào chip
· 03 chi tiết căn mới xác nhận · 04 chi tiết căn quá 15 ngày (thay câu «⚠️ Chưa xác nhận còn trống.» hiện có).

Mốc tuổi lấy đúng con số mà chip «Chưa xác nhận» đang dùng (`availability.own_state`: tuổi theo `fresh_ts`;
quá `AVAIL_UNCERTAIN_DAYS` = 15 thì chip «Chưa xác nhận»; quá `AVAIL_HIDE_DAYS` = 21 thì ẩn khỏi /s/). Như vậy dòng chữ và chip luôn khớp nhau.

| mã | khi nào | vi | en | ko | zh | ru |
|---|---|---|---|---|---|---|
| fresh_today | n = 0 | Xác nhận hôm nay | Confirmed today | 오늘 확인됨 | 今天已确认 | Подтверждено сегодня |
| fresh_yday | n = 1 | Xác nhận hôm qua | Confirmed yesterday | 어제 확인됨 | 昨天已确认 | Подтверждено вчера |
| fresh_days | 2 ≤ n ≤ 15 | Xác nhận {n} ngày trước | Confirmed {n} days ago | {n}일 전 확인됨 | {n}天前已确认 | Подтверждено {n} дн. назад |
| fresh_last | 16–21, dòng danh sách (cạnh chip «Chưa xác nhận») | Xác nhận lần cuối {n} ngày trước | Last confirmed {n} days ago | 마지막 확인 {n}일 전 | 最后确认于{n}天前 | Последнее подтверждение {n} дн. назад |
| fresh_stale | 16–21, khung cảnh báo ở chi tiết căn (thay `uncertain_warning`) | ⚠️ Xác nhận lần cuối {n} ngày trước. Hỏi môi giới trước khi đi xem. | ⚠️ Last confirmed {n} days ago. Check with the agent before visiting. | ⚠️ 마지막 확인 {n}일 전. 방문 전에 중개인에게 확인하세요. | ⚠️ 最后确认于{n}天前。看房前请先向经纪人确认。 | ⚠️ Последнее подтверждение {n} дн. назад. Уточните у агента перед просмотром. |
| (chỉ phương án B) fresh_chip | chip | Còn trống · {n} ngày trước / · hôm nay / · hôm qua | Available · {n} days ago / · today / · yesterday | (dịch khi chọn B) | | |

Không đổi: chip «Còn trống» / «Chưa xác nhận» / «Từ 20/12»; căn đã thuê không hiện dòng tuổi.
Bản ko/zh/ru do Claude soạn, chưa người bản ngữ đọc.

## /kho (Khanh duyệt 11/12/2026, popup)

- **Tuổi tính theo căn:** lần xác nhận mới nhất của căn, của bất kỳ môi giới nào rao căn đó, gồm cả tuổi nhóm
  (`kho_group_fresh`). Đây đúng là con số /kho đã dùng để ẩn căn (`kho_age.kho_ages`, ẩn khi ≥ 14 + 5 = 19 ngày),
  nên dòng chữ không mâu thuẫn với việc căn còn hiện. Vì /kho ẩn ở 19 ngày, trạng thái «lần cuối» chỉ thấy ở 16–18 ngày.
- **Dòng mới thay ngày «dd/m» cũ** ở dòng căn (trang chính «Căn mới nhất», danh sách thẻ). Chi tiết căn: dòng xanh
  dưới nhãn loại/nội thất khi ≤ 15 ngày; quá 15 ngày là khung cảnh báo `fresh_stale`.
- Câu chữ: y nguyên 5 mã ở bảng trên (`fresh.*` trong `webapp/static/kho/kho-i18n.js`); test so từng chữ với `share_text`.
- Chỉ khi AVAIL_ENABLED; tắt thì /kho giữ ngày cũ.
- Mẫu: `ui/fresh-label-kho-2026-12-11/` (00 hiện tại, 01–03 mẫu); ảnh code thật `ui/fresh-label-kho-2026-12-11/code/`.

## Câu ngắn (Khanh duyệt 11/12/2026, popup, thay 3 dòng đầu bảng)

Khanh: «Sao lại bị xuống dòng vậy, chỉ cần ghi xác nhận hôm nay hoặc xác nhận n ngày trước, bỏ chữ còn trống đi».
Bỏ «còn trống» ở `fresh_today` / `fresh_yday` / `fresh_days`, cả 5 thứ tiếng (bảng trên đã sửa), áp cho /s/, /m/ và /kho.
`fresh_last` và `fresh_stale` giữ nguyên. Ảnh mẫu cũ trong `ui/fresh-label-2026-12-11/` còn câu dài.
