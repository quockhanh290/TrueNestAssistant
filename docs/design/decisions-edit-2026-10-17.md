# Quyết định về nhập và sửa thông tin (17/10/2026)

Chủ dự án chốt qua các câu hỏi ngày 17/10/2026. Trạng thái: đặc tả đã duyệt, **chưa code**.

Nguồn chi tiết:
- docs/design/api-writes-2026-10-17.md (mục 8: form căn, khách, lịch xem, hoa hồng)
- docs/design/deal-edit-2026-10-17.md (mục 13: sửa/xoá deal)
- docs/design/reminders-2026-10-17.md (mục 10: nhắc việc)

## 1. Mỗi loại dữ liệu: được làm gì, bị chặn khi nào

| Dữ liệu | Thêm mới | Sửa | Xoá | Bị chặn khi |
|---|---|---|---|---|
| **Căn** | Trên mini app hoặc bot. Ảnh gửi qua bot. Căn chưa có ảnh nằm ở trạng thái "chờ bổ sung". | Được sửa. Mô tả lưu vào ô riêng, không ghi đè tin gốc (cả bot lẫn web). | Như hiện nay | Giá ngoài khoảng hợp lý. Quá 10 tin trong 1 giờ thì từ chối và tính một lần cảnh báo spam (một album là một lần), kèm dòng báo mức cảnh báo; bot và mini app cùng câu. |
| **Khách** | Trên mini app hoặc bot | Được sửa, ghi chú lưu thật | Như hiện nay | Ngân sách ngoài 1–200 triệu, hoặc mức thấp lớn hơn mức cao |
| **Lịch xem** | Bắt buộc chọn khách, căn chọn hay không cũng được | Như hiện nay | Huỷ được | Giờ xem đã qua quá 5 phút, hoặc xa hơn 1 năm |
| **Deal** (khách thuê căn) | Hoa hồng phải lớn hơn 0, trong khoảng 100 nghìn – 5 tỷ. Luôn bắt đầu ở "chờ nhận". Khách tự chuyển sang "đã thuê". | Chỉ sửa được **số tiền, ngày chốt, ghi chú** | **Xoá hẳn**, có nhật ký giữ lại bản cũ | Đã trả phí sàn, hoặc đã gửi bill mà admin chưa duyệt |

## 2. Luật dùng chung cho cả bot và mini app

| Luật | Nội dung |
|---|---|
| Khoảng tiền | Áp chung cho bot và web. Đếm số dữ liệu cũ vi phạm trên bản sao DB trước khi bật. |
| Số tiền nhỏ | Gõ số nhỏ hơn 1.000 thì hỏi lại "ý anh là X triệu?" |
| Bấm gửi hai lần | Máy chủ nhớ mã của mỗi lần gửi, nên bấm hai lần chỉ ghi một bản |
| Gửi kèm trường lạ | Báo lỗi kèm tên trường, không âm thầm bỏ qua |
| Gói Pro | Giống bot: chỉ kiểm khi xem danh sách |

## 3. Deal ghi sai thì làm gì

| Tình huống | Cách xử lý |
|---|---|
| Ghi nhầm số tiền, deal chưa trả phí | Sửa trực tiếp. Bot cho xem số cũ → số mới, phí cũ → phí mới rồi mới lưu. |
| Ghi nhầm khách hoặc nhầm căn | Không cho sửa khách/căn. Xoá deal sai rồi ghi lại deal đúng. Việc giới thiệu nhiều căn cho nhiều khách không bị ảnh hưởng: chặn trùng chỉ áp cho đúng cặp khách + căn trong 30 ngày. |
| Xoá deal cuối cùng của một khách đang "đã thuê" | Bot hỏi khách giờ ở trạng thái nào: Đang đàm phán / Đã cọc / Giữ nguyên |
| Đã gửi bill, admin chưa duyệt | Khoá, không sửa không xoá cho tới khi admin xử lý |
| Deal đã trả phí mà sai | Từ chối sửa, môi giới nhắn admin |
| Mỗi lần sửa số tiền hoặc xoá deal | Admin nhận một tin báo. Xem lại toàn bộ bằng lệnh /deallog. |
| Nhật ký | Chỉ ghi khi sửa hoặc xoá, không ghi lúc tạo deal |
| Xoá trên mini app | Dùng lệnh "huỷ deal" (POST), không thêm kiểu lệnh mới vào máy chủ |

## 4. Sau một buổi xem nhà

| Nút trên tin hỏi | Lưu thành |
|---|---|
| Đã xem | Đã xem |
| Không đến | Đã huỷ, kèm ghi chú "khách không đến" |
| Huỷ | Đã huỷ |

## 5. Mini app: các quyết định liên quan

| Việc | Quyết định |
|---|---|
| Đếm số căn ở trang chính và danh sách | Không tính căn đã xoá |
| Mở màn "Đề xuất căn" | Chỉ xem, không thay đổi dữ liệu. Nhả chỗ đã giữ thành một nút riêng, có hỏi lại. |
| "Căn hợp với khách" và "Bài đăng" cần 3 chạm | Chấp nhận, ghi là ngoại lệ trong bản đồ trang |

## 6. Thứ tự sẽ code

1. Phần đọc dữ liệu của mini app qua kiểm rồi commit.
2. Phần ghi cho 4 form: căn, khách, lịch xem, hoa hồng. Chia hai lượt.
3. Sửa và xoá deal, cũng hai lượt: lượt bot, rồi lượt máy chủ và dữ liệu.
