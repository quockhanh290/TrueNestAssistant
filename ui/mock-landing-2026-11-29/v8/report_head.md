# TrueNest — Rà soát câu chữ tiếng Việt và đối chiếu giữa các trang (03/12/2026)

Phạm vi: Landing Daisy (môi giới), Landing Ember (người thuê), Câu hỏi thường gặp, Điều khoản sử dụng, bản tiếng Việt và tiếng Anh.
Mọi sửa đổi nằm trên nhánh `claude/priceless-wozniak-01c7a3`, **chưa gộp main, chưa deploy**. Câu mới phải được Khanh duyệt nguyên văn
trên trang `TrueNest-copy-review.html` trước khi gộp.

## 1. Tóm tắt

**Số mục:** {{COUNTS}}

**Trạng thái:** {{STATUS}}

**Bốn lỗi nghiêm trọng nhất đã sửa trên nhánh (trang đang nói sai so với cách hệ thống chạy):**

1. **Câu hỏi thường gặp hứa sai về phí.** Câu cũ nói «căn bạn tự chốt thì không tính phí». Thực tế: khách do TrueNest giới thiệu chốt căn nào cũng tính 30% hoa hồng, kể cả căn của chính môi giới đó (`db/deal_source.py:47-59`; điều 1 bản đã ký cũng ghi «cho bất kỳ căn nào»).
2. **Ba trang nói ba kiểu về lúc số điện thoại người thuê được chia sẻ.** Trang Ember viết «khi bạn đặt lịch». Câu hỏi thường gặp viết «số bạn điền gửi thẳng cho môi giới». Code thì số chỉ mở khi **môi giới xác nhận giờ xem**. Ngoại lệ duy nhất: đặt lịch trên trang giới thiệu căn mà người thuê đã là khách của môi giới đó (`renter/renter_schedule.py:1021-1024`, `db/share.py:408-430, 676-690`). Ba trang nay cùng một quy tắc.
3. **Quá hạn trả phí bị nói thiếu.** Trang chỉ nêu «ngừng nhận khách mới». Code còn áp thêm bốn hạn chế:
   - căn mới giữ ở dạng nháp;
   - căn tạm ẩn khỏi kho công khai;
   - chặn đăng lại và làm mới tin;
   - chặn đề xuất liên môi giới.

   Thêm vào đó, câu «Premium còn hạn được miễn» sai với thời gian dùng thử, vì code chỉ miễn Premium **trả phí**.
4. **Xoá dữ liệu người thuê:**
   - Câu hỏi thường gặp hứa xoá hết, nhưng không nói phần được ẩn danh và phần còn giữ (bản ghi các lần đã chia sẻ liên hệ, dùng làm căn cứ tính phí).
   - Điều khoản liệt kê các bên nhận dữ liệu nhưng **thiếu chính môi giới**.

Ngoài ra, landing quảng bá «Bài đăng 5 ngôn ngữ» và «Liên môi giới» như tính năng chung. Code chặn cả hai ở gói Miễn phí: tiếng Trung, Hàn, Nga và liên môi giới là Premium (`db/gate.py:40-52`). Nay trang đã ghi rõ.

**Không sửa:**
- chữ trong ảnh chụp app và tin nhắn bot dựng lại (giao diện thật);
- 7 điều phí phiên bản 2026-12-01 (văn bản môi giới đã đồng ý, bảng lưu chỉ thêm, không cho sửa);
- code sản phẩm.

**Cách làm:** một danh mục duy nhất (`copy_items.py`) sinh ra cả ba thứ — bản sửa nguồn (`apply_copy.py`), trang duyệt (`build_review.py`) và bảng dưới đây (`build_report.py`). Vì vậy ba thứ luôn khớp nhau. `apply_copy.py` chỉ thay khi câu cũ xuất hiện đúng số lần dự kiến; chạy lại lần hai không đổi gì (đã đo: 0 thay, 194 bỏ qua).
