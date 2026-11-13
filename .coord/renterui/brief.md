# RENTERUI — mẫu toàn bộ luồng phía khách thuê (chủ dự án quyết 08/11/2026)

## Quyết định (popup 08/11)
- Phạm vi: TOÀN BỘ luồng khách — trang công khai /s/<token> và các màn khách trong mini app — chung một diện mạo.
- Sản phẩm: MẪU DUYỆT TRƯỚC (HTML tĩnh trong UI/mock-renter-2026-11-08/), chưa code app. Duyệt xong mới viết đặc tả + test + giao code.
- Diện mạo: RIÊNG, PHONG PHÚ (CLAUDE.md: "/s/ có diện mạo riêng ở vòng khác") — giống trang xem nhà: ảnh lớn, giá nổi bật; vẫn ba phông tự lưu (Be Vietnam Pro / Space Grotesk / JetBrains Mono), màu chỉ qua token (bộ trạng thái + bộ 6 màu nhấn + palette sáng/tối). Dựng **2 hướng** cho mỗi màn chính để Khanh chọn.
- Làm ở phiên mới riêng; báo phiên khách thuê (truenestassistant-ed) trước, mẫu không đụng tệp code.

## Danh sách màn (phiên mới kiểm lại với code thật + memory trước khi dựng; thiếu/thừa thì ghi)
Trang công khai /s/ (mở từ link, không cần Telegram) — webapp/share.py:
1. Danh sách căn môi giới gửi (1..n căn), đổi ngôn ngữ (5 thứ tiếng).
2. Chi tiết căn: ảnh, giá, thông số, tiện ích, mô tả, bản đồ (GMAP: ảnh Google Static + vòng; xem .coord/gmap/spec.md), liên hệ.
3. Đặt lịch xem (POST /s/<token>/book) + màn đã gửi yêu cầu.
4. Báo tin sai (POST /s/<token>/report).
5. Trạng thái: căn đã thuê / link hết hạn / không tìm thấy / lỗi mạng.
Mini app phía khách (/v2/me …, phiên ed giữ code):
6. Hub khách /v2/me (5 dòng + Hôm nay) — memory project-2c-renter-hub-decisions-06-11, mẫu cũ UI/mock-2c-renter-2026-11-06/.
7. Đề xuất (tối đa 5 căn, hàng nút Shortlist / Bỏ qua — ngoại lệ CLAUDE.md 06/11), lọc.
8. So sánh — project-compare-decisions-31-10, mẫu cũ UI/mock-compare-2026-10-29/ (A–D).
9. Đặt lịch xem nhiều căn đã shortlist, giờ rảnh; môi giới chốt giờ — project-cb3-decisions-01-11.
10. Lịch đã đặt / gói trước buổi xem — project-s8-pack-decisions-04-11.
11. Hỏi sau buổi xem (1 chạm + tuỳ chọn) — project-s9-debrief-decisions-04-11, project-s9b-4-4c-decisions-07-11.
12. Nhật ký liên hệ (tên CTNAME 07/11) — project-contactlog-decisions-03-11.
13. Riêng tư / đã giữ (/kept) — project-2c-renter-hub-decisions-06-11.
14. Hồ sơ thuê phía khách (4C, Đ11 trong project-s9b-4-4c-decisions-07-11): chỉ đọc, giữ lâu, khách xoá được — phiên mẫu NÀY làm luôn (thoả thuận với phiên ed 08/11), ed không dựng riêng.
Mỗi màn: đủ 4 trạng thái (tải, rỗng, lỗi mạng, hết phiên 401 — /s/ thay 401 bằng link hết hạn), sáng + tối, khổ 390px, dữ liệu thật (đọc DB chế độ chỉ đọc hoặc ảnh căn thật trong photos/), câu chữ en trước kèm vi (project-english-first-decision-04-11).

## Luật bắt buộc khi dựng
- docs/research/tma-design-2026-10-17.md mục 0–3; CLAUDE.md repo mục A (màu qua token, không hex ngoài tokens.css của mẫu; nút đáy tự vẽ tối đa 2; không tab dưới/FAB; ≤2 chạm).
- Câu hỏi chính mỗi màn trả lời được ở khung nhìn đầu tiên, không cuộn (chụp 390px khung đầu).
- Cổng độ đầy đủ: feedback-ui-richness-gate (màn đơn điệu bị chê) — đếm thành phần bắt buộc mỗi màn.
- Không nạp CDN/Google Fonts; ảnh Google Static chỉ dùng trong mẫu như ảnh tĩnh minh hoạ (không đưa khoá vào HTML công khai).

## Sản phẩm nộp
- UI/mock-renter-2026-11-08/: index.html liệt kê mọi màn, 2 hướng mỗi màn chính, shots/ ảnh 390px sáng+tối, README.md (danh sách màn, nguồn quyết định từng màn, chỗ còn hỏi).
- Khanh duyệt bằng popup từng nhóm màn.

## Bổ sung từ phiên khách thuê (08/11, chưa có hoặc chưa rõ trong memory)
- Tên trang nhật ký liên hệ đã chốt ở cả 5 ngôn ngữ, dùng chung cho nút bot, dòng hub và tiêu đề: en "Who has your number", vi "Ai có số của bạn", ru "У кого есть ваш номер", zh "谁有您的号码", ko "누가 내 번호를 갖고 있나요" (main 0cc4962, renter_text.py).
- Hub /v2/me khi rỗng: khối trống nằm ngay dưới đầu trang, không căn giữa 55vh, không có dòng phụ lặp tiêu đề (MEFIX 9b7e4eb). vi hub_pick_title "Chọn yêu cầu".
- Hỏi sau xem (S9ONE, đã thử máy thật run12, ĐẠT): mỗi căn 1 chạm (Ưng/Không ưng...) → bước tuỳ chọn có tag + [Gõ thêm ghi chú] + [Căn tiếp ›]; căn cuối có [Xong] thay [Căn tiếp ›]; không chạm 120 s thì tự đóng và gửi tóm tắt cho môi giới. Ghi chú tự do không gửi môi giới.
- Mới (DEAL30, đang chờ ghép): khi môi giới báo đã chốt, khách nhận câu hỏi trung tính "deal_check" (không nêu lời môi giới), 1 chạm; một căn đã chốt thì hỏi khách có đóng nhu cầu không (Đ7/Đ8 trong project-s9b-4-4c-decisions-07-11). Chưa có màn mini app, chỉ tin bot.
- Sắp làm (4C, cần mẫu): hồ sơ thuê phía khách, chỉ đọc, giữ lâu, khách xoá được (Đ11); 390px đủ 4 trạng thái.
