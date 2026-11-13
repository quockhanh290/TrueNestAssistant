# Soát 2C 07/11 (main 99da65c). Chỉ đọc, không sửa code.

## Việc 1. Dịch ngược TEXTFIX2 (22 giá trị)
Khớp en, không sai biến: kho_sort en; hub_loading/hub_error en+ko; privacy_kept_sub vi ("Homes you want to keep");
history_empty vi/zh; ru hub_row_schedule ("Viewing schedule"), offers_sub ("Homes realtors sent you"), today_kho ("More suitable options"),
hub_empty_body ru/zh/ko (đều có "to start receiving homes"), unskip ("Show again"), undo ("Cancel skip"); zh hub_row_privacy "隐私与资料".
Còn lệch nhẹ (không sai nghĩa nặng):
- ko hub_title "내 집 찾기" = "Find my home" (en "Your rental"): nghiêng sang việc tìm, không phải trang thuê.
- zh hub_title "租房主页", hub_loading/hub_error zh "主页", ru "главную": vẫn là "home/main page", trong khi en đã bỏ chữ "home". Chấp nhận được (hub = trang chính), nhưng không đồng bộ với en.
- ru offer_undo "Отменить пропуск" dài hơn en "Undo": đúng nghĩa, chỉ dài trên thanh hẹp.
Shortlist vs căn đã giữ: zh "加入候选/已加入候选" vs privacy_kept "已收藏房源"; ko "후보에 추가/후보에 추가됨" vs "저장한 매물". ĐÃ KHÁC NHAU, đạt.

## Việc 2. Bỏ qua bị chặn 409 -> KHÔNG BÁO
- webapp/static/v2/pages-offers.js dòng 203-208 skipHome: nhánh lỗi chỉ `if (error.status === 401) state('session', false)`. 409/home_booked không có toast, chữ, hay vẽ lại; không có khoá chữ nào cho home_booked trong renter_text/JS.
- Máy chủ: renter_offers.py:642 trả {"error":"home_booked"} 409. Spec mục 4 (spec.md:221-222) chỉ nói 409 và "không ghi gì", KHÔNG nói chữ báo -> không lệch đặc tả, nhưng thiếu phản hồi (lỗ hổng đặc tả). Đối chiếu: confirmContact (dòng 247-258) có báo lỗi 409.
- Đã đo bằng trình duyệt thật: 409 xảy ra, không phần tử toast/alert nào hiện (ảnh offers-skip409-light.png).
Đề xuất: thêm khoá chữ 5 ngôn ngữ ("Căn này đã chốt lịch xem, không thể bỏ qua") + hiện qua showAlert/toast.

## Việc 3. Ảnh 390px (dữ liệu giả, DB tạm .coord/clientbot/2c/shots/shots_test.db; script shots_2c.py)
Thư mục: D:\TrueNest\TrueNestAssistant\.coord\clientbot\2c\shots\  (me-*, privacy-*, offers-*, mỗi cái -light/-dark, -first/-full; me-loading|empty|error|expired-light|dark-first; offers-skip409-light).
Đo: scrollWidth = 390 ở /me, /me/privacy, /me/offers (không tràn ngang); /me không có nút đáy (.actionbar__btn--main vắng); /me vừa 844px (sh=844).
Câu hỏi chính (Hôm nay + 5 dòng) thấy ngay khung đầu, sáng và tối. Icon nét đơn sắc, xám, đúng. Màu: nền/chữ/nút xanh palette; không thấy màu lạ.
LỖI THẬT (đọc code pages-me.js:11-36): bốn trạng thái lỗi/hết phiên/rỗng KHÔNG hiện câu chữ. stateBlock(kind, text, ...) bị gọi với (thông điệp, '', retry, openBot) nên kind=thông điệp, text=''. Ảnh: error chỉ có nút "Thử lại"; expired chỉ có nút "Mở bot khách thuê"; empty có nút "Open renter bot" lơ lửng, không có "Chưa có yêu cầu / tạo yêu cầu ở bot để bắt đầu nhận căn". (Test c2 vẫn qua vì chỉ kiểm có nút.)
Lệch mẫu UI/mock-2c-renter-2026-11-06 (ảnh có thể so cạnh nhau):
- /me: mẫu có "Hôm nay" 3 dòng với giờ/icon màu + huy hiệu "2 mới"; thật chỉ 1 dòng Hôm nay, đếm số trơn (5, 1), không huy hiệu. Mẫu dùng tiêu đề "Yêu cầu của tôi/Kho", thật "Yêu cầu của bạn/Kho TrueNest" (đổi chữ; dữ liệu giả khác nên 1 dòng là chấp nhận được). Có thêm dòng tóm tắt yêu cầu phía trên.
- /me/privacy: mẫu có thẻ đầu 3 môi giới + khối "Quyền riêng tư" avatar chữ cái; thật bỏ thẻ avatar, dòng "Ai giữ số của bạn" không avatar, và câu ghi chú xuất hiện HAI LẦN (thẻ đầu và chân trang) -> trùng.
- Đề xuất: mẫu có 2 chip lọc "Khu vực/Giá", nút Shortlist đặc xanh khi đã chọn, dòng "4 căn · Khớp nhất trước", ảnh căn, trạng thái "Trống ngay". Thật: một nút "Lọc", nhãn "Đã shortlist" chỉ chữ xanh trên nền nhạt, chưa có ảnh (dữ liệu giả không ảnh, ô xám), có tab "Theo môi giới / So sánh" ngay đầu; không thấy dòng "Khớp nhất trước" lẫn "Trống ngay". Dòng "Chưa đủ dữ liệu g..." bị cắt.
- Dark: tương phản ổn, không lỗi màu thấy được ở ảnh khung đầu.
