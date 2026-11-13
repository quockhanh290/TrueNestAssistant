# Thử máy thật 2C, run8 (06/11), main b05f431, tunnel safely-can-britain-sir.trycloudflare.com
Công cụ: tg.py, web2.py (bản chép web8.py thêm bước đọc DB chỉ đọc + đổi đường dẫn SWAP trên tunnel, không đụng 8080). Không ghi DB, không bấm nút liên hệ/đặt lịch.

## Phần 1
1. /my: ĐẠT. Hai tin nhu cầu mở, mỗi tin có nút "Trang chính | web /v2/me":
   - #2971 (rr:ed4703d9d47d, Studio Hải Châu 8tr): [Đóng nhu cầu] [Sửa nhu cầu] / [So sánh đề xuất] / [Trang chính]
   - #2972 (rr:9860e276b299, 2PN Sơn Trà 15tr): [Đóng nhu cầu] / [So sánh đề xuất] / [Ai đã nhận liên hệ] / [Phản hồi buổi xem] / [Trang chính]
   (Lần gửi đầu bị Git Bash đổi "/my" thành "C:/Program Files/Git/my", bot nhận như văn bản và hỏi "Bạn muốn tạo nhu cầu thuê bằng cách nào?"; không tạo gì thêm.)
2. /v2/me: ĐẠT, khớp luật. Mở được qua tunnel, không lỗi console. Lấy yêu cầu mới nhất (ed4703): "Hải Châu · studio · ≤ 8 triệu". Hôm nay: KHÔNG có dòng (đúng: không buổi xem/phản hồi/giữ nào đến hạn). 4 dòng, không có Kho (đúng: kho không có căn khớp):
   Đề xuất "Căn môi giới gửi cho bạn" 0 | Lịch xem "Giờ hẹn và lịch đã chốt" 0 | Yêu cầu của bạn "Đang tìm" | Riêng tư & hồ sơ "Liên hệ, căn đã giữ và lịch sử". Ảnh me.png.
   Chưa thấy được Hôm nay có dòng nào và dòng Kho có số: không thử được (cần dữ liệu thật phù hợp; không ghi DB).
3. Đề xuất:
   - Từ /me: ĐẠT, trạng thái rỗng "Chưa có đề xuất nào. Mở lại màn này sau nhé."
   - Lọc: ĐẠT trên trang đề xuất của rr:9860 (mở bằng nút "So sánh đề xuất" #2972, vì /me chỉ tới yêu cầu mới nhất không có đề xuất): bảng lọc hiện "Lọc đề xuất / Khu vực Sơn Trà · 1 / Giá tối đa mỗi tháng / Xoá lọc / Xem 1 căn"; bấm áp dụng đóng bảng, vẫn 1 căn.
   - Bỏ qua + Hoàn tác: KHÔNG THỬ ĐƯỢC. Căn duy nhất đã có lịch chốt "Đã chốt lúc 09:00 07/11", bấm Bỏ qua trả 409 (đúng đặc tả: căn có lịch chốt bị chặn). renter_offer_skips luôn 0 dòng trước/sau; không có nút Hoàn tác vì chưa bỏ qua được. Cần một căn đề xuất chưa đặt lịch mới thử được.
   - ĐIỂM LỆCH (nhỏ): lúc 409, trang không hiện chữ báo nào thay đổi (text trước/sau giống hệt); người dùng bấm Bỏ qua mà không thấy gì. Nên có thông báo "căn đã có lịch, không bỏ qua được". Chưa chắc có toast mờ nhanh hơn 1,5 giây, chưa chụp riêng.
4. Kho: ĐẠT. Không có dòng Kho ở /me nên mở bằng đổi đường dẫn /v2/kho/rr:... trên tunnel với initData thật.
   - rr:9860: "1 căn · giá thấp trước, giá thấp nhất mỗi căn / Căn hộ 2PN Sơn Trà / 2PN · 70 m² · Sơn Trà / từ 12 triệu/tháng / Chưa đủ dữ liệu giá khu này." Có dòng giá khu vực (hiện "chưa đủ dữ liệu", đúng khi chưa có bảng giá). Không còn 401: không lỗi mạng/console nào.
   - rr:ed4703: "Chưa có căn nào khớp ..." + [Sửa yêu cầu] [Quay lại tin nhắn]. Không lỗi.
   Chưa xem được dòng giá khu vực có số thật: không thử được (dữ liệu chưa có).
5. Riêng tư & hồ sơ: ĐẠT. "Ai giữ số của bạn: Chưa ai nhận số 0 / Căn đã giữ 0 › / Lịch sử căn đã xem 0 ›", câu "Môi giới chỉ giữ số của bạn khi còn lịch xem đã chốt..." Lịch sử: "Chưa có buổi xem nào đã xong" (trạng thái rỗng, không thử được trang có dữ liệu vì chưa có buổi xem đã xong). Ảnh priv.png, hist.png.

## Phần 2: dịch ngược (en chuẩn), 60 khoá x 5 ngôn ngữ
Kiểm máy: đủ 60 khoá ở cả 5 ngôn ngữ, placeholder {n}/{time} khớp en ở mọi khoá.
Lỗi chung từ bản en (sửa gốc rồi dịch lại):
- E1. en "Home" (nút), "Loading your home…", "Couldn't load your home.", "Homes: {n}" dùng "home" cho cả trang chính lẫn căn nhà: mơ hồ. Đề xuất "Main page" / "Loading your page…".
- E2. en hub_row_offers_sub "Homes agents sent you" vs shortlist/saved: hai khái niệm (shortlist trong Đề xuất, saved ở Riêng tư) cần hai từ khác nhau ở mọi ngôn ngữ.
vi: ổn. Chỉ lệch nhẹ: privacy_kept_sub "Căn bạn thích, giữ lại xem sau" (en "Homes you want to keep"); history_empty "Chưa có buổi xem nào đã xong" hơi máy móc, gợi ý "Chưa có buổi xem nào hoàn tất"; privacy_contacts "Ai giữ số của bạn" hẹp hơn en "contact" (số điện thoại) - chấp nhận nếu chủ ý.
ru:
- hub_empty_body "Создайте запрос в боте для арендаторов." mất vế "to start receiving homes". Sửa: "...чтобы начать получать варианты."
- hub_row_schedule "Просмотры" = "Viewings" (mất "schedule"); gợi ý "Расписание просмотров".
- hub_row_offers_sub "Жильё от риелторов" mất "sent you"; hub_today_kho "Есть ещё варианты" mất "matching" (gợi ý "Есть ещё подходящие варианты").
- offer_undo "Отменить" dễ hiểu là "Cancel"; offer_unskip "Вернуть" = "Return" mơ hồ. Gợi ý undo "Вернуть как было"/"Отмена действия".
- offer_filter_apply "Показать объектов: {n}", offer_skipped_count "Пропущено объектов: {n}", hub_count_homes: nghe máy móc nhưng đúng ngữ pháp.
zh:
- hub_empty_body "请在租客机器人中创建需求。" mất "để bắt đầu nhận căn" (thêm "以开始接收房源").
- offer_shortlist "收藏" trùng privacy_kept "已收藏房源": nhập nhằng shortlist vs kept (E2).
- hub_row_privacy "隐私与档案": 档案 = hồ sơ lưu trữ, "profile" tự nhiên hơn là "资料".
- hub_row_offers/hub_today_offers "推荐" = "Recommendations", lệch nhẹ với "Offers"; history_empty "暂无已完成看房" cụt.
ko:
- hub_title "임대 홈" = "Rental home": nghe như căn nhà cho thuê (E1); btn_hub/hub_loading "홈" cũng mơ hồ. 임대 thiên về phía chủ cho thuê; gợi ý "내 월세 찾기" hoặc "임차 홈"/"내 집 찾기".
- hub_empty_body "임차인 봇에서 요청을 만들어 주세요." mất "để bắt đầu nhận căn".
- offer_shortlist "저장" trùng privacy_kept "저장한 매물" (E2).
- hub_row_offers "추천" = "Recommendations" lệch nhẹ.
Mọi câu còn lại: đúng nghĩa, đúng số/biến.
