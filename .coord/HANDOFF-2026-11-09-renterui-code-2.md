# Bàn giao RENTERUI-CODE — 09/11 17:25 Calgary

Phiên điều phối luồng mini app khách thuê. Main = cabe312 (đã start-all 17:54; gồm DESCFIX/DESCFIX2 của phiên môi giới). Đọc kèm memory
project-renterui-code-08-11.md và project-slang2-decisions-09-11.md.

## Đã lên main hôm nay
- SLANG 808f005: /s/ hiển thị thẳng theo ngôn ngữ trang. Cổng Opus ĐẠT, đột biến 17/17.
- RENTERUI4 b5ad23a: Đặt lịch mẫu B + màn Lịch đã đặt /v2/booked (startapp bk_). Cổng Opus bắt lỗi
  [data-renter] button (renter.css) đè schedule.css → 10 test (38d64ad) → Codex sửa schedule.css.
  renterui4 47, cb3 544, s8 14, salefix 99, contactlog 69, renterui2 95 đạt. Bước 4b chưa làm (chờ s9b).
- full_compare sửa lần 2 cabe312: tên lớp có dấu chấm bị tách sai → rerun giờ đủ; compare_privacy bỏ qua mã ảnh ký số;
  TestShareReportPenalty đọc DB của fixture. 20/20 lần không đỏ.

## Đang chạy (Codex, log ở scratchpad\logs\<tên>.log của phiên b4585852)
| Việc | Cây | Prompt | Sau khi xong |
|---|---|---|---|
| Lượt 5 kiểm cuối | TrueNestRUI5 (9628bbb + 18 tệp chưa commit) | codex_rui5d | đo, commit liệt kê tệp, rebase main mới nhất, full compare, đột biến, chụp, cổng Opus |
| Lượt 3 code tiếp | TrueNestRUI3 (6b43bd5 + 3 tệp dở) | codex_rui3b | như trên |
| Chẩn đoán D2.1c | TrueNestMEAS (detached, bỏ đi được) | codex_meas4 | xem dưới |

## SLANG2 (giá kiểu bản địa, địa danh bỏ dấu, số nhiều en/ru)
- Cây TrueNestSLANG2 nhánh slang2 (b5ad23a). Opus vòng 0 viết _spec_slang2.md + tests/acceptance/slang2
  (30 bài, 23 đỏ đúng lý do) + MUTATIONS.md; đang thêm test Q3/Q4 và DISTRICTS bỏ dấu trong
  tests/acceptance/slang/slang_harness.py. Đã commit bb85473 + sửa regex 8d000a3. Code Codex (share.py, share_text.py) chưa commit, slang2 33/33 --runxfail;
  Codex đang chạy kiểm còn lại (codex_slang2b).
- Tiếp: commit test + đặc tả, giao Codex code (chỉ webapp/share.py, webapp/share_text.py; dùng lại
  db.post_lang.fold_place_name và post_template._ru_count_form).

## D2.1c (đặc tả SLANG) — ĐÃ ĐO 09/11 17:45, main b5ad23a, claude-haiku-5-5 thật
| Ca | gửi trả về | bản dịch lưu xong | lần gọi AI |
|---|---|---|---|
| 1 căn en | 0,094 s | 1,22 s | 1 |
| 1 căn ko | 0,040 s | 1,21 s | 1 |
| 5 căn en | 0,212 s | 1,53 s | 5 |
| 5 căn ru | 0,212 s | 1,44 s | 5 |
Mỗi lần chạy 1 lượt (không lặp); 13 lần gọi gồm 1 lần thử. Chạy: pytest meas/test_d21c_diag.py -s trong TrueNestMEAS
(phải chạy từ phiên Claude: sandbox Codex chặn mạng, WinError 10013). Bẫy đã gặp: slang_harness xoá khoá + thay
_anthropic; khoá cần ANTHROPIC_WORKSPACE_ID.

## Lưu ý công cụ
- Bash của phiên Claude ghi tệp vào D:\TrueNest\TrueNestSLANG2 bị bỏ qua không báo lỗi (PowerShell ghi được).

## Danh sách sau (không chặn)
- Lượt 4: phụ đề Lịch đã đặt khi chỉ có danh sách chờ; khe dưới ghi chú Đặt lịch; A20 đột biến 700px.
  Chờ lượt 3+5 lên main (đụng renter_text.py).
- /s/: phông mono nút đổi ngôn ngữ, khối giá lồng thẻ (lượt bố cục /s/); ru "21 объявлений"; ko "/개월".
- translate.py log mất mã HTTP khi 400.
- Lượt 6 + bước 4b chờ s9b lên main.

## Việc của Khanh
Thử Telegram thật sáng/tối: /v2/me, Đề xuất, chi tiết căn, Đặt lịch, Lịch đã đặt, /s/ đổi ngôn ngữ.

## Lưu ý
- TrueNestMAINREF và TrueNestTOOLS đã bị dọn; mốc main tạm: D:\TrueNest\_fullref_bf72f5b...
  KHÔNG chạy gì trong TrueNestProd.
- Đồng hồ: ước tính hạn mức Claude "11:43" sai; luôn kiểm giờ bằng lệnh.

## Cập nhật 21:33 Calgary
- SLANG2 LÊN MAIN 74d2002 (trên 7328549 AREAFIX), start-all 21:32. Cổng Opus vòng 1 CHƯA ĐẠT (giá en/ko/zh có dấu cách) → test 0c83ba8 + code (Sonnet) → cổng vòng sửa ĐẠT; đột biến 10/10 + 5/5; so cả bộ 0 lỗi mới.
  Để sau: "₫" ở chi tiết en/ko/zh giờ to bằng cỡ số (Khanh xem ảnh quyết).
- Lượt 3 renterui3 732033a (rebase cabe312, guard merge-base, 2 test vá A9/A17, đột biến 31/31): đang full compare gate_rui3/full; sau: rebase main, chụp, cổng Opus.
- Lượt 5 renterui5 eb415ee (rebase cabe312, xfail gỡ, BASE=merge-base, renterui2 guard theo đặc tả 7): 6 bộ liên quan 0 lỗi mới; Codex đột biến gate_rui5 (codex_rui5mut). Hồ sơ ru/zh/ko chỉ dịch tiêu đề → nêu ở cổng.
- TrueNestFIXT (nhánh fixtools): translate.py log mã HTTP làm dở (Codex hết hạn mức 19:59), full_compare INCOMPLETE chưa làm.
- 550 thư mục playwright rác trong Temp làm treo pytest thu thập ở cây SLANG2.

## Cập nhật 22:26 Calgary
- LƯỢT 3 LÊN MAIN 7e42500 (trên 9eeda8c), start-all 22:26. Cổng Opus ĐẠT; so cả bộ 0 lỗi mới; đột biến 31/31.
  Để sau: ô Rẻ nhất thêm tên MG (sửa spec 3.4); nút chọn 32px; trang Offers chung: dòng lọc trống, chữ màn lỗi lệch nút Thử lại, màn tải sơ sài.
- Lượt 5: cổng sớm CHƯA ĐẠT 11 chặn (scratchpad gate_rui5\GATE1.md); popup: ô Đã giữ = số căn đã giữ. ru/zh/ko dịch thật a3f3d2c. Opus đang viết test vòng sửa → Codex sửa → chụp → cổng → full compare.
- SFIX (/s/ dọn, cây TrueNestSFIX nhánh sfix): Opus vòng 0 đang viết. Popup: "12.5M" to, "₫ / month" nhỏ.

## Cập nhật 22:32 Calgary
- Công cụ LÊN MAIN a349130 (translate.py log mã HTTP + loại lỗi; full_compare báo INCOMPLETE khi worker chết). 23/23 đạt, start-all xong.
- Lượt 5: Opus đã viết test vòng sửa (tests/acceptance/renterui5/test_renterui5_fix.py, chưa commit), đang chạy kiểm. SFIX vòng 0 đang chạy kiểm.

## Cập nhật 00:10 Calgary 10/11
- Guard lượt 3 chỉ chạy trên nhánh renterui3: 4f9aa3f trên main.
- SFIX d2d1a47 (cây TrueNestSFIX): cổng Opus ĐẠT (scratchpad gate_sfix/GATE.md), đột biến 10/10, ảnh Q1–Q7 đạt. Đang so cả bộ với base 4f9aa3f (gate_sfix/full). Sau: rebase main, ff, start-all.
  Để sau: tên căn tối đa 2 dòng (line-clamp); lề giá lệch 9px; chip Điểm nổi bật chưa dịch ru/ko.
- Lượt 5: test vòng sửa 525162c (41 bài), Codex đang sửa (codex_rui5fix). Sau: đột biến X1–X18, chụp, cổng, so cả bộ. Nhánh cũ hơn 4f9aa3f nên guard lượt 3 có thể đỏ → rebase.
- Lệnh Codex cho thư mục ngoài D:\TrueNest: codex exec --skip-git-repo-check --sandbox workspace-write -C <đường tuyệt đối>.

## Cập nhật 03:33 Calgary 10/11
- SFIX LÊN MAIN 484e320, start-all xong. Cổng Opus ĐẠT, đột biến 10/10, so cả bộ 2 lỗi mới = chập chờn (test_sales_flow_fixes 9/9 đạt chạy riêng).
- Lượt 5: cổng 2 CHƯA ĐẠT 3 chặn (gate_rui5/GATE2.md) → test 12e1c5d (5 bài RUI5FIX2) → Codex sửa (codex_rui5fix2). So cả bộ lượt 5 đang chạy trên cây (base 4f9aa3f dùng lại).


## Cập nhật 08:05 Calgary 10/11
- Lượt 5: cổng 3 ĐẠT; so cả bộ bắt lỗi VIEWDONE (nhãn buổi xem mất ở Ai có số) → đặc tả C1 5c1b956 (nhãn VIEWDONE ưu tiên) → sửa 1c8b9af, đã rebase main; đang chạy 6 bộ trước khi lên main.
- Sonnet đang làm: POL1 (cây TrueNestPOL1: lượt 4/3/Offers/lượt 5 việc nhỏ), POL2 (cây TrueNestPOL2: /s/ tên 2 dòng, lề giá, chip Điểm nổi bật), S9b (cây TrueNestS9B, Khanh giao phiên này nhận 10/11).

## Cập nhật 08:15 Calgary 10/11
- LƯỢT 5 LÊN MAIN a5dfedd, start-all xong. Cổng Opus 3 ĐẠT; đột biến 39/39 + 6/6; so cả bộ bắt VIEWDONE → sửa; 6 bộ sau rebase 379 đạt 0 đỏ.
- POL2 38d3f53 (cây TrueNestPOL2): chờ R26 Codex rồi rebase + lên main. Chip Điểm nổi bật: dịch sẵn qua listing_translations khi gửi; dữ liệu thử không có bản dịch nên hiện vi.

## Cập nhật 09:45 Calgary 10/11
- Guard lượt 5 chỉ chạy trên nhánh renterui5: c05da59. POL2 fc2d86f. POL1 LÊN MAIN 3cdf7d6 (222 đạt, start-all xong); chưa qua cổng Opus (sửa test A20 renterui4 + F8 renterui5) → gộp vào cổng lượt 6.
- Đang chạy: S9b (Sonnet, cây TrueNestS9B), lượt 6 + 4b (cây TrueNestRUI6, chờ S9b lên main rồi rebase, gỡ xfail RUI6-WAIT-S9B).
