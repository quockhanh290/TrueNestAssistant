# Đề bài lượt 3: test theo quyết định 26–53 (22/11/2026)

**Lượt 3A: mọi phần đã chốt, TRỪ cách chọn giá chính (câu 52 đang dừng).** Điều phối cho làm tiếp: nhãn, bỏ luật giữ giá, tuổi, báo trái nhau.

## Ranh giới giá chính
- KHÔNG viết hay sửa kỳ vọng cho: giá nào là giá chính, thứ tự thẻ theo giá, giá khách xin xem, giá mời môi giới
  (14/18/22/26/27/31/40/41/44 chỉ phần giá nào được chọn).
- Test mới không được đúng hay sai tuỳ luật chọn: dùng căn một giá, hoặc so cả tập {price_vnd} + other_prices,
  hoặc lấy giá kỳ vọng từ chính thẻ máy chủ trả.
- Ca cũ phụ thuộc luật chọn: không sửa, ghi tên từng ca vào `.coord/kho-rule/PRICE-HOLD.md`. Codex lượt này không bị chấm bằng các ca đó.

Người làm: Opus, tối đa 100 lượt công cụ, đọc theo đoạn. Báo cáo tối đa 40 dòng tiếng Việt kèm số lượt.
Chỉ ghi `.coord/kho-rule/**` và `tests/acceptance/kho_rule/**` trong cây nifty-davinci-80c25c. Không sửa code sản phẩm,
không lệnh git ghi, không gửi tin, không tải tệp, không đọc bí mật, không chạy app ngoài pytest. Test dùng ảnh và tin RID thật.
Bị chặn thì dừng và báo, không đi vòng. Không mở agent con. Giới hạn khác như `ROUND2-TESTS-BRIEF.md`.

## Nguồn, theo thứ tự thắng
1. Memory `project-kholabel-scope-decision-22-11.md`, đọc nguyên văn 26–53.
2. `spec.md` mục 2, 3, 4, 5, 9, 10.
3. Bản rà `D:\TrueNest\TrueNestAssistant\.claude\worktrees\truenest-coordinator-session-712c85\.coord\kho-visibility-audit-22-11.md` mục 1 và 3.
Khanh yêu cầu đơn giản: không thêm luật vá. Thấy mâu thuẫn thì ghi vào báo cáo, không tự chọn.

## Việc
1. Bỏ test, harness, chữ, đột biến của 12 câu hết hiệu lực (3, 5, 11, 15, 16, 24, 28, 29, 32, 37, 42, 43).
   Quét cả thư mục, không chỉ test_kr_d_* và test_kr_i_market. Ghi danh sách từng ca bỏ và câu tương ứng.
2. Test đỏ cho câu còn hiệu lực trong 26–53 và mỗi dòng mục 3 của bản rà, trong ranh giới trên. Dòng ghi "Chưa tự kiểm" thì đọc code xác nhận trước; không có thật thì báo, đừng viết test. Biên 2.D: 3,3 / 3,4 / 30 / 30,1 / đúng 3 lần / 4 căn.
3. Test phải qua đường thật (route, bot), đối chiếu bot = web. Chữ chỉ ghim câu đã duyệt.
4. Hai lỗi đo được ở bản nháp Codex phải có ca bắt:
   - đường đọc kho chạy được dưới đồng hồ `db.*._now` không tham số (spec 4.4);
   - máy chỉ điền `web_url` cho ảnh thì ngày công khai không đổi, bot = web.
5. KHÔNG ghim: mốc lúc bấm Đã thuê (vẫn theo 45), chỗ đặt và bản dịch nhãn, /pick, A5, chữ cho người rao thấp hơn,
   nút gỡ tin, cầu nối qua môi giới bị khoá.
6. Sửa spec mục 6, 7, 8, 11, 12, 13, MUTATIONS.md, TEXTS-DRAFT.md. Chia lượt Codex ít nhất có thể, kèm danh sách tệp mỗi lượt.
7. Chạy test theo tệp, chạy nền và chờ thông báo, không vòng sleep. Cả thư mục chỉ một lần ở cuối, đối chiếu nền 633 = 481 đỏ + 152 xanh.
8. Chạy trên HEAD sạch (bỏ 7 tệp nháp bằng bản chép `git archive`, không đụng tệp trong cây): báo đỏ/xanh/lỗi,
   và từng ca cũ đổi màu.
