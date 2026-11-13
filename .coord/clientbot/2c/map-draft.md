# 2C — Bản đồ màn hình mini app phía khách thuê (bản nháp, chưa chốt) — 06/11/2026

Nguồn đề xuất: `.coord/clientbot/framework-v3-2026-10-31.md` dòng 384-458. Luật bắt buộc: `CLAUDE.md` A.3 (không tab dưới, hub → con → chi tiết, nút đáy tự vẽ, ≤ 2 chạm tính tới màn bắt đầu hành động) và B.16 (mỗi trang có URL `/v2/...` và mã `startapp` ngắn). Nhãn: [đã xác minh] = đã đọc code; [chưa kiểm] = suy luận.

## 1. Màn phía khách đã có (webapp/static/v2)

Mỗi trang nhận id yêu cầu dạng `rr:<12hex>`. Mở từ nút `web_app` trong tin bot (đường dẫn đầy đủ) hoặc `startapp` (router.js `fromStartParam`, dòng 385-411).

| Màn | URL | startapp | Câu hỏi chính | Mở từ đâu [đã xác minh] |
|---|---|---|---|---|
| Sửa yêu cầu | `/request/:id` | `r_` | Yêu cầu của tôi ghi gì, sửa được không? | Nút "Sửa yêu cầu" ở tin "yêu cầu của tôi" và tin "đã lưu" (feat_renter.py `_open_view`, `_saved_view`); ẩn khi trạng thái chosen/closed/expired |
| Đề xuất | `/offers/:id` | `o_` | Tôi đã nhận những căn nào, chọn căn nào? (tích, shortlist, xin thêm vòng) | Nút `btn_offers` trong tin "notice:proposals", "round_full", "nudge", "declined", "broker_silent", tin yêu cầu, tin debrief_done (feat_renter_outbox.py) |
| Chi tiết căn đề xuất | `/offers/:id/home/:key` | không có | Căn này cụ thể ra sao? | Chạm thẻ trong Đề xuất |
| Đặt lịch xem | `/schedule/:id` | `av_` | Tôi rảnh giờ nào; lịch đã đặt; huỷ | Tin "slots_gone", "prep" (gói trước buổi xem: 20:00 tối trước + 30 phút trước), nút đáy của Đề xuất/Kho |
| Chọn giờ (phía môi giới) | `/pick/:id` | `pk_` | Môi giới chốt giờ nào | Tin gửi môi giới (feat_renter_dispatch.py:54). Không phải màn khách |
| Ai giữ số | `/contacts/:id` | `ct_` | Ai đã nhận số của tôi, khi nào, cho căn nào | Nút `btn_contacts` ở tin yêu cầu, chỉ khi đã gửi lịch rảnh (feat_renter.py:132) |
| Hỏi sau khi xem (debrief) | `/debrief/:id` | `dbf` (mã chính xác chưa đọc) | Căn đã xem thấy thế nào (thẻ + ghi chú) | Nút ghi chú ở tin debrief_ask, và nút `debrief_door` ở tin yêu cầu |
| Kho | `/kho/:id` | `k_` | Có căn nào trong kho khớp mà tôi muốn xin xem? | Tin "chưa có đề xuất" lúc 2 giờ (`notice:no_offer`), chỉ khi kho có căn khớp |
| Giữ căn đã thích | `/kept/:id` | `kp_` | Sau khi yêu cầu đóng, căn nào tôi muốn giữ? | **Không tìm thấy nút web_app nào trỏ tới** — tin hỏi giữ (S12) dùng nút callback `rb:kp:…`. Chỉ có startapp [đã xác minh]; có thể là trang mồ côi hoặc mở bằng đường khác chưa tìm ra |
| Đề xuất liên môi giới | `/xbroker/:id` | `x` | Môi giới khác gửi đề xuất căn | Nút trong feat_renter_dispatch.py:64 (khác luồng khách thuê, chỉ ghi để khỏi lẫn) |

Lưu ý: không có trang chính phía khách. `/v2/` là hub của môi giới (Hôm nay, Dashboard, Quản lý căn/khách, Hồ sơ, Cài đặt). Không có API liệt kê "mọi yêu cầu của tôi": mọi API khách (`/api/renter/*`) đều theo một id yêu cầu cụ thể (api2.js 311-335). Khách có tối đa 1 nhu cầu mở (trừ tài khoản thử) nên "hub" có thể mở thẳng yêu cầu hiện hành, nhưng cần một API mới tìm yêu cầu hiện hành theo Telegram ID.

## 2. Đối chiếu với 5 màn của 2C

| 2C | Trạng thái | Đã có | Còn thiếu |
|---|---|---|---|
| 1. Tổng quan ("hôm nay cần làm gì") | Chưa có | Dữ liệu rải ở nhiều API riêng | Trang tổng hợp: trạng thái hành trình, số đề xuất chưa xem, buổi xem gần nhất, việc chờ khách (debrief, giữ căn). Cần API gộp + API tìm yêu cầu hiện hành |
| 2. Brief của tôi | Một phần | `/request/:id` sửa được (form, nút đáy, nới tiêu chí qua form) | Tạm dừng/Đóng brief, nới tiêu chí nhanh từ gợi ý S3b, wishlist, hiện trạng thái matching. Form tạo brief (S1) chưa ở đây |
| 3. Proposal | Có phần lớn | `/offers/:id` lưới + shortlist + xin thêm; chi tiết căn; `/kho/:id` kho | Lọc theo khu/giá, "Bỏ qua" trên thẻ, vị thế giá so trung vị và nhãn cụm trùng (cần kiểm xem server đã trả chưa — chưa kiểm). Nút "Đặt lịch" sau khi xem xong |
| 4. Lịch | Có phần lớn | `/schedule/:id` gồm đặt giờ rảnh + huỷ booking; gói S8 đi qua tin bot | Itinerary theo block môi giới sau khi release, đồng hồ vòng book còn lại, nút [Đã xem xong] nhảy về debrief. Mở pack S8 từ trong app |
| 5. Riêng tư & hồ sơ | Một phần | `/contacts/:id` (log "ai giữ số"); `/debrief/:id`, `/kept/:id` | Nút báo cáo lạm dụng (đã quyết "chưa" ở CONTACTLOG), deal đã chốt + hạn hợp đồng + gia hạn (S13), lịch sử căn đã xem kèm ghi chú, Hỗ trợ |
| Ma trận quyền Book | Chưa có | Quyền khách kiểm ở server theo Telegram ID | Màn Book dùng chung với môi giới (phía môi giới hiện là `/pick/:id`, một màn riêng chốt giờ) |

## 3. Đề xuất bản đồ trang kiểu hub

Không tab dưới. Mọi trang con mở bằng BackButton của Telegram, đúng A.3.

```
/v2/me  (Trang chính khách, startapp "m"; ID yêu cầu hiện hành do server tìm theo Telegram ID)
 ├─ Hôm nay (tối đa 3 dòng, thứ tự ưu tiên): buổi xem sắp tới → việc chờ khách (debrief / giữ căn / có đề xuất mới) → gợi ý kho
 ├─ Đề xuất của tôi  ›  /offers/:id         → chi tiết căn /offers/:id/home/:key ; nút đáy "Đặt lịch xem N căn" → /schedule/:id
 ├─ Lịch xem         ›  /schedule/:id        (đặt giờ rảnh, itinerary đã chốt, huỷ, mở gói trước buổi xem)
 ├─ Yêu cầu của tôi  ›  /request/:id        (xem + sửa; Tạm dừng/Đóng)
 ├─ Kho              ›  /kho/:id            (chỉ hiện khi kho có căn khớp)
 └─ Riêng tư & hồ sơ ›  /me/privacy         → Ai giữ số /contacts/:id ; căn đã xem + ghi chú /me/history ; căn đã giữ /kept/:id ; (sau) deal/gia hạn
Debrief /debrief/:id không là dòng hub: mở từ tin bot và từ dòng "Hôm nay" khi có việc chờ.
```

Mỗi trang con trả lời một câu hỏi: Đề xuất = "tôi nhận những căn nào"; Lịch = "tôi đi xem gì, khi nào"; Yêu cầu = "yêu cầu đang ghi gì"; Kho = "còn căn nào khớp trong kho"; Riêng tư = "ai giữ số của tôi". Năm dòng hub vừa một màn hình 390px.

Đếm chạm (tính tới màn bắt đầu hành động, theo CLAUDE.md A.3; "bot" = chạm nút trong tin = chạm 1):

| Hành động | Từ tin bot | Từ hub | Ghi chú |
|---|---|---|---|
| Xem đề xuất | 1 (nút trong tin) | 1 (Đề xuất của tôi) | đạt |
| Shortlist | 1 + tích căn | 1 + tích | tích là thao tác trong màn, không đếm |
| Đặt lịch xem | 2-3 (Đề xuất → nút đáy → Lịch) | 2 (Lịch xem) hoặc 2 từ Đề xuất | Hiện CB3 chấp nhận 3 chạm là ngoại lệ có chủ ý (docs/design/navigation, KHO); hub làm được 2 nếu vào thẳng Lịch |
| Huỷ lịch | 1 (nút trong tin gói S8 mở Lịch) | 1 (Lịch xem) | nút Huỷ + xác nhận là trong màn |
| Xem ai giữ số | 1 nếu có nút trong tin yêu cầu | 2 (Riêng tư → Ai giữ số) | đạt; nếu muốn 1 chạm thì đặt dòng thẳng ở hub |
| Sửa yêu cầu | 1 (nút Sửa yêu cầu) | 1 (Yêu cầu của tôi) | đạt (môi giới sửa khách là 3 chạm, đây là khách tự sửa nên ít hơn) |
| Mở kho | 1 (nút tin 2 giờ) | 1 (Kho) | đạt; hiện kho chỉ mở từ đúng tin đó |

Đếm chạm xin xem một căn từ kho đã ghi ở docs/design/navigation-2026-10-17.md mục KHO: 3 chạm có chủ ý.

## 4. Điểm cần chủ dự án quyết

1. **Tin bot mở trang con hay trang chính?**
   - A. Mở thẳng trang con như hiện nay (nút "Xem đề xuất" → `/offers`). B. Luôn mở trang chính. C. Trang con, nhưng BackButton luôn về trang chính khách (hiện các trang này mở thẳng nên không có Back).
   - Đề xuất C: giữ 1 chạm của tin, mà khách vẫn tới được các màn khác. Cần sửa router để trang khách có Back về `/me`.
2. **Có làm trang chính khách `/me` không, hay giữ các màn rời?**
   - A. Làm hub đủ Hôm nay + 5 dòng. B. Chỉ làm hub tối giản (5 dòng, không Hôm nay) trước. C. Không làm hub, chỉ bổ sung từng màn.
   - Đề xuất B rồi A: Hôm nay cần API gộp trạng thái (chưa có), hub 5 dòng chỉ cần API tìm yêu cầu hiện hành.
3. **Brief: form sửa hay chỉ xem?**
   - A. Giữ form sửa hiện có (đã có, có đủ trạng thái). B. Chỉ xem, sửa qua chat. C. Giữ form, thêm Tạm dừng/Đóng brief.
   - Đề xuất C nhưng Tạm dừng/Đóng ở lượt sau; lượt này chỉ đặt dòng hub trỏ vào form có sẵn (đã có luật sửa 3 lần, báo người liên quan).
4. **Màn Book dùng chung với môi giới có làm trong lượt này không?**
   - A. Làm chung ngay (một màn, hai vai, server quyết vai). B. Giữ hai màn riêng (`/schedule` khách, `/pick` môi giới) và dựng ma trận quyền bằng test, hợp nhất sau. C. Không hợp nhất.
   - Đề xuất B: hai màn đã chạy và có test; hợp nhất đụng cả luồng môi giới và quyền ẩn danh, rủi ro cao. Ghi quyết định Khanh 31/10 là "chung một module" vào lượt sau, kèm ma trận quyền kiểm ở server.
5. **Tab 5 phần deal/gia hạn có để sau không?**
   - A. Để sau (đúng đề xuất 2C: làm khi có deal đầu). B. Làm khung rỗng ngay. C. Bỏ.
   - Đề xuất A. Log "ai giữ số" đã có. Nút báo lạm dụng: đã quyết "chưa" ở CONTACTLOG, giữ nguyên.
6. **Trang `/kept` đang không có nút mở.** A. Thêm nút web_app vào tin hỏi giữ (S12) hoặc dòng "Hôm nay". B. Xoá trang vì chat đã đủ (2 nút callback). C. Chỉ đặt dưới Riêng tư. Đề xuất C: danh sách căn đã giữ xem lại được, không đổi tin S12.
7. **Tổng quan có thêm "hành trình" (đang khớp / đàm phán)?** Nội dung "đang đàm phán" chưa có trạng thái trong dữ liệu [chưa kiểm]. Đề xuất bỏ "đàm phán" khỏi lượt này, chỉ hiện trạng thái đã có (mới có đề xuất, sắp xem, chờ debrief).
8. **Proposal: lọc khu/giá và "Bỏ qua".** Đề xuất để sau: mỗi vòng tối đa 5 căn (luật 1 đề xuất ≤ 5 căn), lọc chưa đáng.

## Chưa xác minh
- Mã startapp của debrief (`dbf…`): chưa đọc dòng 402 của router.js.
- Server đã trả vị thế giá/nhãn cụm trùng ở `/api/renter/offers` hay chưa.
- Cách khách thường mở `/kept` trong thực tế (không thấy nút web_app).
