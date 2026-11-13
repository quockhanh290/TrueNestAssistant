# Bàn giao luồng môi giới — 08/11 (phiên d4 tiếp)

Prod = main **b34f516** (CXTHUMB), đã start-all: 3 tiến trình, /api/health ok, /v2/ 200.
Phiên trước: 91ef1b2 MISSFIX (đã deploy, báo -d6; phiên -ed không còn).

## Đã xong phiên này
- MISSFIX 91ef1b2: 34/34 xanh, đột biến 4/5 (lọt: danh sách gọi missing_required không cờ thú cưng cũ — code đúng ở webapp/api.py:125, thiếu test).
- CXTHUMB b34f516 (Opus 23 test, Sonnet code): 100/100 xanh (cxthumb+canxem+photoinv), đột biến 4/5 (lọt: bỏ hạn 3 ngày tin trùng trong photo_store.held_photo_file — thiếu test dup mở >3 ngày; rủi ro thấp, chỉ ảnh của chính chủ). Ảnh .coord/cxthumb/shots/. Chưa thử Telegram thật.
- Đột biến dùng: scratchpad (không lưu repo); cách chạy: PYTHONPATH="D:/TrueNest/TrueNestAssistant/scripts/dev;." GATE_MUTATION=<tên> GATE_MUTATION_FILE=<tệp có MUTATIONS> pytest -p gate_mut_plugin.

## Hàng chờ (thứ tự đề xuất)
1. **UIROW — lỗi thấy được trên iPhone, làm trước.** Đo: .coord/rowheight/measure.md.
   - LỖI: tiêu đề giữa thanh Telegram bị `div.tn-safe-top-cover` (position fixed, z-index dương, nền c-bg; app2.css:11-14, tạo ở pages-forms.js:19-22) đè trên CẢ 28 màn có header khi có inset Telegram. Khanh thấy ở /admin. Đo bằng giả lập inset 59+48, chưa thử máy thật.
   - Trang chính thêm tiêu đề **"TrueNest"** (Khanh chọn; bỏ ngoại lệ router.js:55,62 có từ 19/10).
   - Dòng menu/cài đặt (.tn-row và biến thể, .tn-cr ở hub, .adm-row) **tối thiểu 52 cho mọi dòng** 1 hay 2 hàng chữ, chữ dài thì tự cao thêm; bỏ ép height 52 riêng của hub (app2.css:736-737). Không áp cho dòng căn 120 / Cần xem 84 (kiểu danh sách chat).
   - Tiêu đề nhóm thống nhất **to đậm trắng 16/600 như các màn khác** (đổi hub app2.css:734).
   - Cần: Opus test chấp nhận ngắn (đo chiều cao bằng trình duyệt có inset, header nhìn thấy = elementFromPoint ở giữa tiêu đề là chính nó) → Sonnet code → ảnh 430/390 sáng/tối → Khanh thử iPhone.
2. **CXDRAFT** (Khanh 08/11): căn nháp trong Cần xem GIỐNG một căn đã đăng (cùng giá + số PN + khu, hoặc cùng chữ tin) → hiện như tin trùng: "Cập nhật căn cũ" / "Giữ làm căn mới" kèm thẻ căn cũ; không giống thì giữ "Mở form xác nhận" / "Xoá nháp". Dùng lại luật so trùng của DUPUPDATE (db/listing_dupupdate.py), không viết luật thứ hai. Đo thật: tài khoản 8214732977 có 4 nháp từ 03/11 (trước DUPUPDATE), 1 giống tg:b87c80d65484 (homestay 3PN 35tr), 1 là "Test". Cần Opus test trước.
3. **RAWDESC3** (cây D:\TrueNest\TrueNestRD3, nhánh rawdesc3, CHƯA commit): .coord/rawdesc3/spec.md + tests/acceptance/rawdesc3/ (32 test, 31 đỏ đúng lý do; bản tham chiếu Opus 32/32, 7/7 đột biến). Khanh chốt Q1–Q3 (spec mục 8): **mô tả CÓ nêu lại tiện ích đã có trong ô Tiện ích; câu dạng nhãn "Tiện ích: … Trong căn: … Ngoài ra: …"; thêm nghĩa mềm ≤2/60 tin (sai nghĩa cứng = 0)**. Bước tiếp: ghi Q1–Q3 vào spec, Opus đổi tests/acceptance/rawdesc/rawdesc_harness.py sang dạng `features` (≈25 test cũ sẽ đỏ, 6 đánh dấu "thay bởi rawdesc3") → Sonnet code (desc_ai.py, data/desc_ai_prompt.txt, db/rawdesc.py, db/core.py) → cổng holdout-3 mù (bộ 60 tin mới; DB thử chỉ còn 126 tin chưa dùng, 39 có tiện ích nổi bật; trượt nữa thì holdout-4 cần nguồn tin mới). DESC_AI vẫn TẮT.
   - Lịch sử: holdout-1 (prompt gốc) bịa 4/3/3, giữ ~94%; holdout-2 (nhánh rawdesc2 f12ccd6, BỎ) bịa 5/2/3, rỗng 11–14/60, giữ tiện ích ~52–62% — đo: 7/19 AI rỗng, 3 lọc bỏ hết, 6 lọc bỏ bớt (từ đánh giá VI so với tin gốc EN). Kết quả .coord/rawdesc/holdout-{1,2}/. Chi phí ~$0.13–0.15/1000 căn theo hằng Haiku trong code (chưa đối chiếu hoá đơn).
4. Test bổ sung nhỏ: MISSFIX (danh sách = chi tiết với căn thú cưng kiểu cũ); CXTHUMB (dup mở > 3 ngày bị từ chối).

## Ghi nhận
- Đỏ có sẵn trên main NGOÀI danh sách 12: tests/acceptance/uifix/test_uifix.py (6), guessask_r2 (2) — Sonnet CXTHUMB thấy đỏ cả trên main, chưa ai tìm nguyên nhân.
- Cây làm việc có thể dọn: TrueNestMISS, TrueNestCXT (đã merge), TrueNestRD2 (bỏ). TrueNestRD3 còn dùng.
- Thử iPhone còn chờ Khanh: KBBAR, TAGPAD, Cần xem (nay có ảnh thu nhỏ).
- Phiên RENTERUI (-31) đang làm share.py / route /s/ / pages-me|offers|... — tránh các tệp đó.
