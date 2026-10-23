# Tạo lại bài đăng và Dùng bài đăng làm mô tả — thiết kế vòng 0 (23/10/2026)

Hai lượt: **REGEN** (mẫu bài đăng cố định, cài đặt "Bài đăng hiện gì", nhãn "Thông tin căn đã
đổi", nút "Tạo lại bài") và **DESCFROMPOST** (nút "Dùng làm mô tả căn"). DESCFROMPOST làm sau
REGEN vì cần bộ ghép mẫu và bản ghi đầu vào mà REGEN lưu kèm mỗi bài.

Nguồn quyết định: chủ dự án 20/10 (bản xem trước đã duyệt), 22/10 (dịch hỏng thì thử lại, vẫn
hỏng thì để tiếng Việt, không ghi nhãn), 23/10 (sửa bài tiếng Việt rồi dịch lại thì dịch nguyên
bài đã sửa, giữ như hiện nay). Đề bài cho Codex: `_spec_regen.md`, `_spec_descfrompost.md`.

## 1. Hiện trạng đã đo trên mã gốc 45ad178

- Bài đăng hiện nay: mô tả đứng ngay dưới tiêu đề; giá in "15tr/tháng (cọc 1.0 tháng)"; bản
  tiếng Anh in "15tr VND/month" và giữ nguyên mô tả tiếng Việt; số điện thoại in liền
  "0905123456"; bỏ mất phường, tầng, view, hướng ban công, ngày vào ở, thuê tối thiểu, loại hợp
  đồng, phí quản lý, giá điện nước, điểm nổi bật, khách nước ngoài, xe điện.
- Bài đã lưu thì không bao giờ được tạo lại: nút "Tạo bài" trả lại bài cũ.
- Nút Cài đặt trong bot chỉ mở mini app; bot chưa có màn cài đặt nào.
- Bảng nhãn chưa có nhãn hướng ban công và nhãn nội thất (in ra mã "full", "east").
- Đường dịch lại (sửa bài tiếng Việt → các ngôn ngữ khác) dịch nguyên bài; dịch hỏng thì dựng
  lại từ dữ liệu căn bằng hàm tạo bài cũ. REGEN không sửa tệp dịch (lượt AI dịch đang giữ tệp
  đó); chỗ nối duy nhất là hàm dịch công khai và lời gọi dự phòng "tạo bài từ dữ liệu căn".

## 2. Hành vi sau khi làm

**Mẫu bài**: 11 dòng theo thứ tự cố định (tiêu đề, giá, địa chỉ, thông số, view, tiện ích, nổi
bật, mô tả, chi phí, điều kiện, liên hệ); dòng nào không có dữ liệu thì bỏ hẳn. Ví dụ đầy đủ:

```
🏠 Cho thuê căn hộ 2PN — Toà A, An Hải, Sơn Trà
💰 15.000.000đ/tháng · cọc 1 tháng · thuê tối thiểu 6 tháng
📍 Võ Nguyên Giáp, An Hải, Sơn Trà · tầng 12
🛏️ 2PN · 🛁 2WC · 📐 75m² · nội thất đầy đủ
🌅 biển, thành phố · ban công hướng đông
✨ Tiện ích: hồ bơi, gym, thang máy
⭐ Nổi bật: gần biển 200m

Căn góc, thoáng, nội thất mới.

💡 Chi phí: quản lý 500.000đ/tháng · điện 3.500đ/kWh · nước 100.000đ/người/tháng
📋 Điều kiện: vào ở từ 01/11/2026 · dài hạn · chỉ thú nhỏ · nhận khách nước ngoài · cho xe điện
📞 0905 123 456 (Zalo/Call)
```

Nhãn trong dòng tiếng Việt viết thường; nội thất ghi "nội thất đầy đủ / cơ bản / trống" (chủ dự án quyết 23/10). Số căn (A1502) không bao giờ hiện. Bản tiếng Anh cùng khung, tên đường/phường/quận giữ tiếng
Việt có dấu; chỉ mô tả và điểm nổi bật được dịch, dịch hỏng thì để tiếng Việt.

**Cài đặt "Bài đăng hiện gì"** (một cài đặt cho mỗi môi giới, bot và mini app đọc chung): mức địa
chỉ Chỉ quận / Quận + phường / Thêm tên đường / Đầy đủ (mặc định Đầy đủ) và bốn công tắc đều bật
sẵn: Cọc và thuê tối thiểu, Chi phí, Điều kiện thuê, Số điện thoại. Tắt số điện thoại thì dòng
cuối thành "💬 Inbox để biết thêm". Trang khách /s/ không đổi theo cài đặt này.

- Mini app: Cài đặt › Bài đăng hiện gì (2 chạm từ trang chính), mỗi chạm lưu ngay.
- Bot: nút "⚙️ Bài đăng hiện gì" trên màn bài đăng. Vì mỗi tin tối đa 6 nút, màn đầu có một nút
  mở danh sách mức địa chỉ cùng bốn công tắc; màn thứ hai là bốn mức địa chỉ. Nút ghi sẵn giá trị
  nó đặt, nên bấm lại nút cũ hai lần không lật ngược.

**Bài cũ so với căn**: mỗi bài lưu kèm "dấu vân tay" của đúng các ô mà mẫu đọc cộng cài đặt.
Khác đi thì bot và mini app hiện "Thông tin căn đã đổi" cùng nút "Tạo lại bài"; chữ cũ giữ
nguyên tới khi môi giới bấm. Sửa giá về như cũ thì nhãn tự mất. Sửa ghi chú riêng, số căn, ảnh
thì không hiện nhãn. Bài lưu trước REGEN chỉ hiện nhãn sau lần sửa đầu tiên vào một ô mẫu đọc.

**Tạo lại bài**: viết lại mọi ngôn ngữ đã có; ngôn ngữ trả phí (Hàn, Trung, Nga) với gói Free
thì bỏ qua, giữ chữ cũ và báo lý do. Nếu bài đã bị sửa tay (chữ đang lưu khác chữ mẫu đã dựng
cho nó) thì hỏi lại trước: bot có nút "Vẫn tạo lại" / "Hủy", mini app hiện hộp xác nhận; bài không
sửa tay thì tạo lại ngay, không hỏi (chủ dự án quyết 23/10).

**Dùng làm mô tả căn**: dựng lại mẫu với mô tả trống (hai bản: theo đầu vào lúc viết bài và theo
dữ liệu hiện tại), bỏ mọi dòng trùng; phần còn lại theo đúng thứ tự là mô tả mới. Hỏi trước khi
thay (bot: nút "Thay mô tả" / "Hủy"; mini app: hộp xác nhận). Không còn chữ tự do thì từ chối. Chỉ dùng được từ bài tiếng Việt; bài ngôn ngữ khác bị từ chối và bot không hiện nút (chủ dự án quyết 23/10).
Tạo lại bài sau đó không lặp dòng nào.

## 3. Cổng kiểm vòng 0 (đo lại 23/10 sau quyết định của chủ dự án)

REGEN tách hai lượt (mặc định của điều phối 23/10, chủ dự án có thể đổi): **REGEN-A** mẫu bài + cài đặt, **REGEN-B** nhãn "đã
đổi" + tạo lại (làm sau khi REGEN-A gộp). Mỗi lượt có giới hạn 4 vòng riêng.

| Lượt | Phần | Số test | Hôm nay với --runxfail |
|---|---|---|---|
| REGEN-A | mẫu bài | 19 | 19 đỏ, cả 19 là AssertionError |
| REGEN-A | cài đặt (bot + máy chủ) | 16 | 16 đỏ, AssertionError |
| REGEN-A | màn cài đặt mini app (node) | 2 | 2 đỏ, AssertionError |
| REGEN-B | nhãn đã đổi | 12 | 12 đỏ, AssertionError |
| REGEN-B | tạo lại | 13 | 13 đỏ, AssertionError |
| REGEN-B | màn bài đăng mini app (node) | 4 | 4 đỏ, AssertionError |
| DESCFROMPOST | hành vi + bot | 14 | 14 đỏ, AssertionError |
| DESCFROMPOST | mini app (node) | 2 | 2 đỏ, AssertionError |
| **Tổng** | | **82** | **82 đỏ; chạy thường 82 xfailed** |

REGEN-A 37 test, REGEN-B 29 test, DESCFROMPOST 16 test. Danh sách đột biến cố định: REGEN 56
(REGEN-A: M1–M25, M47–M52; REGEN-B: M26–M46, M53–M56), DESCFROMPOST 20 (M3 đã rút vì không test
nào làm đỏ được). Mỗi danh sách có mục "không được xảy ra".

## 4. Các câu hỏi và trạng thái

| # | Câu hỏi | Trạng thái |
|---|---|---|
| 1 | Chữ hoa/thường của nhãn trong dòng; nhãn nội thất | **Chủ dự án quyết 23/10**: viết thường; "nội thất đầy đủ / cơ bản / trống". Test ghim |
| 2 | Tiêu đề ở mức "Thêm tên đường" có tên đường không | Mặc định của điều phối, chủ dự án có thể đổi: không, tên đường chỉ ở dòng 📍 |
| 3 | Chỗ đặt cài đặt trong bot | **Chủ dự án quyết 23/10**: nút trên màn bài đăng, hai màn (giới hạn 6 nút): màn một bốn công tắc + một nút mở mức địa chỉ, màn hai bốn mức. Test ghim |
| 4 | Tạo lại bài khi bài đã sửa tay có hỏi lại không | **Chủ dự án quyết 23/10**: có, chỉ khi bài khác bản mẫu. Test ghim |
| 5 | Bấm Tạo lại bài khi không có gì đổi | Mặc định của điều phối, chủ dự án có thể đổi: làm lại bình thường, kết quả giống hệt, không báo lỗi |
| 6 | Sửa tay sau khi đã hiện nhãn "đã đổi" có xoá nhãn không | Mặc định của điều phối, chủ dự án có thể đổi: không; chỉ Tạo lại bài mới xoá |
| 7 | Ngôn ngữ dịch lại hoặc dựng dự phòng giữ dấu vân tay cũ | Mặc định của điều phối, chủ dự án có thể đổi: giữ cũ ở REGEN; ghi lại khi lượt AI dịch gộp |
| 8 | Dòng mẫu môi giới tự sửa trong bài lọt vào mô tả | Mặc định của điều phối, chủ dự án có thể đổi: câu hỏi xác nhận hiện đúng phần sẽ thành mô tả |
| 9 | "Dùng làm mô tả" từ bài tiếng Anh/Hàn | **Chủ dự án quyết 23/10**: chỉ bài tiếng Việt, ngôn ngữ khác trả 400. Test ghim |
| 10 | Bài lưu trước REGEN với "Dùng làm mô tả" | Mặc định của điều phối, chủ dự án có thể đổi: lọc thêm theo khung cũ; không được thì ẩn nút tới khi tạo lại |
| 11 | Hộp xác nhận mini app hiện trước đoạn chữ | Mặc định của điều phối, chủ dự án có thể đổi: có, cắt 200 ký tự |
| 12 | Đổi phường khi mức địa chỉ là "Chỉ quận" có tính là "đã đổi" | Mặc định của điều phối, chủ dự án có thể đổi: có (mọi ô mẫu đọc) |
| 13 | Tách REGEN làm hai lượt | Mặc định của điều phối, chủ dự án có thể đổi: tách như mục 3 |

Các mục "mặc định của điều phối" không bị test ghim, nên đổi sau không phải sửa test chấp nhận.
