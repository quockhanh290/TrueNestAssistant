# Câu lệnh mở phiên mới — bàn giao 06/12/2026 tối

Mỗi khối là một phiên. Dán nguyên khối vào phiên mới (mở trong D:\TrueNest\TrueNestAssistant, phiên tự tạo worktree).
Đọc trước cho mọi phiên: `review-06-12/handoff-dieu-phoi-06-12.md` trên main.

---

## 1. Điều phối (phiên chính)

```
Bạn là phiên điều phối TrueNest, tiếp quản từ phiên 06/12. Tiếng Việt, quyết định hỏi Khanh bằng popup.
Đọc theo thứ tự: memory project-handoff-06-12 + project-tier-split-06-12; review-06-12/handoff-dieu-phoi-06-12.md,
review-06-12/handoff-landing4-06-12.md, review-06-12/handoff-opslog-06-12.md (nhánh claude/opslog-0612-0320df),
review-06-12/handoff-tiersplit-06-12.md (nhánh claude/tiersplit-0612), review-06-12/ke-hoach-moi-moi-gioi-2026-12-06.md.
Mục tiêu: sẵn sàng mời đợt 1 (5 môi giới) trên staging.
Việc theo thứ tự:
1. Gộp nhánh đổi gói (tiersplit) và Nhật ký vận hành (opslog) khi chúng xanh: cây gộp C:\tmp\, tầng 2
   `python -m pytest tests --ignore=tests/acceptance -n 4 -q --timeout=120 -p no:cacheprovider` chạy nền;
   lỗi cũ đã biết: test_display_xoa_spelling, test_wavps_23_11 README, test_lanefair (lật), test_send_clients_cancelled (lật).
   Đẩy main → pull + .\run-bots.ps1 ở D:\TrueNest\TrueNestAssistant → .\deploy\vps\deploy-staging.ps1 <hash> chạy nền.
2. Giao phiên landing việc E (bảng gói A) ngay sau khi đổi gói lên staging.
3. Cổng mời G1–G18 (kế hoạch mục 1): hỏi Khanh các mục của Khanh bằng popup; chụp lại mã nhóm/link mời TRƯỚC
   pilot_reset_staging.sh --yes, nhập lại SAU + trần AI 5/10 USD + /pilotmode on + nối lại Zalo/WA Kevin.
4. Gộp nhánh claude/pilot-invite-plan-834586 (chỉ tài liệu + script) vào main.
Luật: không tự viết code (giao agent, luôn ghi model); commit tệp tường minh, không git add .; pytest luôn --timeout=120,
không chạy pytest trong D:\TrueNest\TrueNestAssistant; việc dài chạy nền; không deploy prod, không ghi DB staging trừ
bước dọn đã duyệt, không nhắn môi giới thật; câu chữ mới tới môi giới/khách phải Khanh duyệt nguyên văn; mọi đề bài
agent ghi «Không dừng tiến trình nào không do chính bạn khởi động»; đọc góp ý artifact bằng read_all_comments
(cả luồng chưa gửi cho Claude). Báo cáo ba nhãn: đã xác minh / thiếu bằng chứng / chưa kiểm.
```

---

## 2. Landing: việc còn treo

```
Tiếp việc landing truenest.vn từ phiên LANDING4 06/12. Đọc review-06-12/handoff-landing4-06-12.md trên main
(cách deploy, lệnh test, chỗ ảnh, cách chụp màn thật). Làm theo thứ tự, mỗi việc một commit, chụp 390px sáng/tối
Việt + Anh để Khanh duyệt:
A7. Trang khách thuê bước 3 — Khanh DUYỆT nguyên văn 06/12: «Với quy trình này, thông tin liên lạc của bạn chỉ được
   chia sẻ với môi giới của căn bạn đã chọn, sau khi họ xác nhận giờ xem với bạn.» Bản Anh dịch khớp, chụp để duyệt.
B. Màn mẫu trang môi giới cá nhân: sửa 6 lỗi theo /m/ thật (chạm dòng 8,5tr mở căn 45tr; thiếu «Căn nổi bật» nên
   19 ≠ 22; cùng căn hai địa chỉ; bản Anh dùng ảnh tiếng Việt; khung chat trống khi phát lại; nút liên hệ khác /m/).
C. Thẻ «Kết nối mạng lưới môi giới»: làm cả 3 — ảnh màn đăng yêu cầu (chụp thật), bản Anh 3 ảnh «Đề xuất nhận
   được», nút «Mini app» mở thẳng màn đó. Chụp để Khanh duyệt độ dài thẻ trước khi lên.
E. Bảng gói cách A + khối nổi bật (artifact https://claude.ai/artifact/S9YYWECMJHgMFxEBaaVnev, #mg-plans) — CHỈ
   lên truenest.vn sau khi nhánh đổi gói lên staging (điều phối báo). Câu chữ: xem mục E trong bàn giao landing.
Câu mới ngoài danh sách thì liệt kê chờ duyệt. Báo về điều phối ba nhãn.
```

---

## 3. Nhật ký vận hành (OPSLOG): phần còn lại

```
Tiếp OPSLOG từ nhánh claude/opslog-0612-0320df. Đọc review-06-12/handoff-opslog-06-12.md trong nhánh đó.
Quyết định Khanh: giữ 90 ngày cảnh báo/lỗi, 30 ngày thông tin; ghi lỗi trang /s/ không kèm danh tính; Telegram
vẫn gửi song song; tin bot ops có nút «Xem chi tiết» mở trang quản trị.
Giao diện theo mẫu đã duyệt: nhánh claude/opslog-mock-0612 commit 9afbc71f (ui/mock-opslog-2026-12-06/; bộ lọc
gom một nút «Lọc · N», sheet 4 nhóm; tab «Tin đã gửi cho Khanh» thêm nhóm «Kết quả»).
Đủ 4 trạng thái (tải, rỗng, lỗi mạng, 401), test của lượt + tầng nhanh, commit tệp tường minh; câu chữ ngoài mẫu
liệt kê chờ duyệt. Không gộp main — báo điều phối.
```

---

## 4. Đổi gói (tiersplit): phần còn lại

```
Tiếp nhánh claude/tiersplit-0612. Đọc review-06-12/handoff-tiersplit-06-12.md trong nhánh đó.
Quyết định Khanh 06/12: Dashboard thống kê (biểu đồ, xu hướng) → Premium, ghi deal/hoa hồng VẪN Miễn phí;
liên môi giới gói Miễn phí: ĐĂNG yêu cầu 3 lần trọn đời, NHẬN yêu cầu không giới hạn; Premium không giới hạn.
Câu bot/mini app báo lượt cho Free phải liệt kê chờ duyệt, không tự viết. Test: Free nhận lần 4/10 được, Free
đăng lần 4 bị chặn, Free mở Dashboard thống kê thấy chỗ nâng cấp, ghi deal vẫn được. Tầng nhanh + tầng 2 (sửa
db/gate.py, webapp/api.py) chạy nền. Commit tệp tường minh, không gộp main — báo điều phối.
```

---

## 5. Tạm ngừng khách TrueNest khi môi giới nợ phí (việc mới, đã duyệt)

```
Việc code mới, Khanh duyệt 06/12. Môi giới (mọi gói) đang nợ phí giới thiệu quá hạn: vẫn quản lý tin, khách hiện
có bình thường; TẠM NGỪNG nhận khách mới từ hệ thống TrueNest (đường phân khách db/lead_priority.py và nơi gửi lead)
tới khi thanh toán xong. Câu bot nguyên văn (đã duyệt): «Bạn đang có khoản phí giới thiệu khách chưa thanh toán.
TrueNest tạm ngừng chuyển khách mới cho bạn tới khi thanh toán xong. Tin đăng và khách hiện có vẫn dùng bình
thường.» kèm nút «Đã thanh toán» (dùng luồng gửi bill sẵn có, DEBTGATE). Đọc trước: db/listing_rules.py ~1080
(miễn chặn cho Premium), memory project-debtgate-01-12, project-tier-split-06-12. Trong chế độ thử phí đang miễn —
không chặn ai khi phí miễn. Test: nợ → không nhận lead mới, trả xong → nhận lại; câu gửi đúng 1 lần.
Làm trong worktree riêng, commit tệp tường minh, không gộp main; Điều khoản cần câu tương ứng — liệt kê chờ duyệt.
```
