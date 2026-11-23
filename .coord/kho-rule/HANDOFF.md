# Bàn giao phiên luật kho (22/11/2026, giờ VN, cập nhật sau câu 74)

Phiên `local_7c4f102b-c7da-4766-abed-43d61d65122d`. Không phải phiên điều phối: không merge, push, start-all, deploy,
dọn worktree, sửa VPS/DB staging. Báo về điều phối `local_e74ff7b2-a5b8-410f-913c-e38016553be2` bằng tiếng Việt.

- Đề bài gốc: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\truenest-coordinator-session-712c85\.coord\kho-rule-handback-22-11\BRIEF.md`
- Quyết định: memory `project-kholabel-scope-decision-22-11.md` (74 câu). Bản rà: `...\truenest-coordinator-session-712c85\.coord\kho-visibility-audit-22-11.md`.
- Cây `nifty-davinci-80c25c`, nhánh `feat/kho-rule-22-11` từ `6af238e0`. Không ghi vào cây khác.

## Trạng thái
- Lượt test 3A: **620 = 449 đỏ + 171 xanh** trên bản chép sạch, đã commit `5aee5fe0`.
- Lượt 3B (câu 54): **746 = 572 đỏ + 174 xanh**, phiên tự chạy lại trên bản sạch, đã commit; số đo ở spec mục 12, kết quả soát 214 ca ở `ROUND3B-CASES.md`.
- Câu 55–67: khoá giá lúc khách xin (64), chữ mới (65), kho tự gộp tin cùng môi giới từ 2 ảnh (66–67). Câu 4, 59, 60 hết dùng. Đầu vào 3C: `ROUND3C-OPEN.md` (`ROUND3C-TODO.md` hết dùng).
- Lượt 3C đã commit `3d65c4a8`: **1.003 = 823 đỏ + 180 xanh**, phiên tự chạy lại trên bản sạch. Chưa kiểm trên code thật.
- Lượt 3D (68, 71–74, gỡ hết tin): **1.604 = 1.162 đỏ + 442 xanh**, phiên tự chạy lại trên bản sạch. 14 ca CHỜ câu 11 ô. Phá có chủ đích: số của agent, chưa chạy lại. 70 là lượt riêng: đặc tả + test đỏ + danh sách tệp, chưa code.
- Câu q, r đã vào spec mục 6 + 54 test lịch xem tin đã gỡ: **1.658 = 1.212 đỏ + 446 xanh**.
- Câu 74 đã vào đặc tả và test. 11 ô còn lại chờ Khanh, chưa giao Codex.
- main nay là `0827e8ef` (OPSACT 2c): worktree Codex đưa vào trước khi code. Mốc chờ của `feat_match.py` đã gỡ.
- 75 (cổng trên thẻ gộp) và 76 (MG bị cấm không tính bảng giá khu) đã vào spec 2.0, 2.C, 2.I, 2.O; hết mốc chờ 11 ô.
- Đã gộp main c76ec97b vào nhánh (`3d743d09`, chưa push). Chạy lại: 746 = 572 đỏ + 174 xanh, 0 ca đổi màu.
- `display_price2.py` của điều phối: không chép, không lấy làm đáp án, không chép số đo cũ.
- Điều phối đã trả lời: cầu nối qua môi giới bị khoá theo 2.0; thứ tự/lọc theo giá to là SUY RA, Khanh chưa được hỏi;
  bảng giá khu theo 2.I; trường `price_changed`; giữ bộ đệm 60 giây; báo job dừng để ngoài lô.

## Còn chờ điều phối
Không còn câu kỹ thuật: g, h, i, k, l, m, n, o, p, q, r đã trả lời và vào spec. Không giao Codex các ca CHỜ câu 11 ô.

## Trước push (điều phối chốt 22/11)
- Không viết lại lịch sử, không push. Lúc xin merge nộp một bản squash từ main, kèm kết quả quét chuỗi giống số điện thoại trên toàn diff.
- Chuỗi thứ ba ở `test_kr_efh_card.py`: lượt 3D thay bằng số giả; 5 tệp khác trên main không sửa lượt này.

## Chờ Khanh
- Dòng chữ A2b (nháp trong TEXTS-DRAFT, điều phối trình cùng mẫu).
- Mẫu /pick v2 (`ui/mock-kho-pick-2026-11-22/v2/`, sửa theo 64–65, chưa commit, chưa duyệt), mẫu giá của điều phối, chữ mới.
- Tin môi giới bị khoá trong bảng giá khu (tạm giữ: vẫn tính). Mốc báo thuê (đang theo 45).

## Codex lượt 1 cũ: KHÔNG ĐẠT, 7 tệp db để nguyên chưa commit (nền f35c2a38, sửa dở 16:48–17:00 VN 22/11)
Thuộc lượt cũ, viết trước câu 51–73, KHÔNG dùng lại, KHÔNG xoá hay reset: Codex lượt mới làm ở worktree mới từ HEAD đã commit.
- `excluded_ids` gọi `_now(now)`, trái spec 4.4: sửa code, không sửa harness.
- `public_updated_at` nhảy khi chỉ điền photo_urls: sửa code, không thêm cột vào TIME_COLUMNS.
- `db/kho_price.py` và phần held: bỏ theo 53.
- 103 ca cũ ngoài thư mục xanh thành đỏ mới chỉ nhóm theo dòng lỗi: soát từng ca ở lượt fixture.

## Điều phối dặn khi nhận 2c6618cc (không phải OK merge)
- Spec 4.5 có thêm dòng "listing_id của /pick luôn là bản lúc khách xin": CHƯA commit, đưa vào commit kế tiếp trước khi mở worktree cho Codex (worktree mới chỉ thấy bản đã commit).
- Trước merge: kiểm bằng máy chỉ route confirm bật `own_deleted_listing_ok`, ngoài POST /api/share đang có sẵn.

## Kế tiếp
1. Lượt 70 (đặc tả + test đỏ), mở ở phiên hoặc agent mới, ngữ cảnh ngắn. Không mở lại agent 3D.
2. Khi Khanh trả lời câu 11 ô: mở phiên mới cho Codex, worktree mới, đề bài theo spec mục 6 (danh sách tệp đã được về kỹ thuật).
3. Lượt fixture, đột biến, đo lại trên cặp RID bằng hàm thật (phải ra 36 đúng/3 sai sau 74, 2–6 bản đều gộp, đếm cặp 1 ảnh và thẻ còn lẫn phòng), cổng cuối, báo nhánh + hash + số test + chưa kiểm + dòng token.

## Lưu ý
- Phần lớn test luật dùng ảnh hash, chưa theo BRIEF (ảnh RID thật). 3B bắt ca đầu-cuối dùng RID thật.
- Quét 50 tệp của lượt 3D: chuỗi dạng số điện thoại đều kiểu 0900000000. Vẫn quét toàn diff lúc squash.
- 22/11: công cụ Bash của phiên hỏng (unexpected EOF cả với pwd), dùng PowerShell.
- Không commit: `debug.log` (không rõ nguồn, chưa xoá), thư mục mẫu chưa duyệt, 7 tệp db nháp.

## Lỗi sẵn có trên main c76ec97b, ngoài phạm vi nhánh, đã báo điều phối 22/11, chưa ai sửa
- /pick: thanh đầu bị xoá, tiêu đề và phụ đề nằm dưới dải che vùng an toàn (đo Chromium 390px, lề giả lập).
- /pick: ô giờ không có kiểu vì CSS chỉ ăn trong `[data-schedule-page]`, giờ đang chọn không tô màu.
