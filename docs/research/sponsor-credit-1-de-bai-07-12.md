# Đề bài phiên «Căn tài trợ đợt 1: credit quảng cáo phía MG» (Khanh duyệt 07/12, chưa mở được phiên)

Khanh 07/12 (popup): làm ngay phần MG; phiên riêng, Opus đặc tả + test chấp nhận, Codex code. Phiên nghiên cứu không mở
được phiên con (Khanh dùng Remote Control) → điều phối hoặc Khanh mở phiên mới với đề bài dưới.

Nguồn: nhánh `claude/sponsored-credit-research-195b01` (5b271c2b): `docs/research/sponsored-credit-2026-12-07.md`
(mục 0, 3.3, 4.2, 9, 10, 12, 14, 15; mục số lớn thắng) + mẫu duyệt `ui/mock-sponsor-2026-12-07/` (ảnh 05–15, 23).
Cắt nhánh từ origin/main mới nhất. OFFERBAL và `db/renter_consent.py` CHƯA trên main (e3955e4b).

Phạm vi đợt 1:
1. `db/sponsor_credit.py`: sổ cái chỉ thêm dòng (grant/topup/spend/adjust, trigger cấm UPDATE/DELETE) + `sponsor_holds`
   (held/spent/released); số dư = tổng − chỗ giữ; giữ/trừ/nhả nguyên tử, UNIQUE chống trừ đôi. Chưa nối luồng gửi.
2. Hàm điều kiện căn (bot = web) trả trường thiếu cho «⚠ Thiếu {trường}»: REQUIRED_LISTING_FIELDS + ảnh≥3 + diện tích +
   xác nhận ≤14 ngày + giá không nghi; KHÔNG bắt buộc chi phí tháng.
3. Quản trị › Tiền & gói: SPONSOR_ENABLED (mặc định tắt, câu SA1), SPONSOR_PRICE_VND=5000, SPONSOR_MIN_TOPUP_VND=50000;
   `db/gate.py sponsor_enabled()`.
4. Nạp credit: màn mini app ảnh 07/08/14a–d/15 (khung /v3/pay), bill KHÔNG qua AI → bot ops SC10 Duyệt/Từ chối → topup,
   tin SC11; ẩn khi PAYSAFE bật hoặc công tắc tắt; admin tặng (grant) / điều chỉnh (adjust).
5. Hồ sơ MG: nhóm «Quảng cáo căn», «Credit quảng cáo: N» (ảnh 06).
Không làm: ô tích khách, mục riêng trang khách, nút SC1, màn chọn căn, trừ khi mở (đợt 2).
Xong khi: test chấp nhận Opus (mục 7 + 10.4 phần đợt 1) xanh, tầng nhanh xanh, ảnh 390px khớp mẫu + 4 trạng thái, cổng
grep CLAUDE.md sạch, commit danh sách tệp tường minh; báo điều phối trước khi gộp main/staging.
