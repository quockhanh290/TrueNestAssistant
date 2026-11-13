# G10 — luật chung cho lượt dọn bài kiểm cũ

Đọc trước: D:\TrueNest\codex_rules.md (R1–R26). Nguồn danh sách: `_g10_scan.md` (bảng mục 2).
Bảng tổng mục 1 của `_g10_scan.md` KHÔNG khớp bảng chi tiết (119 vs 116 dòng, nhãn lệch) —
chỉ dùng bảng chi tiết mục 2.

## Phạm vi
- Chỉ các dòng nhãn `NỚI ĐƯỢC` hoặc `PHÂN VÂN` thuộc DANH SÁCH TỆP của lượt mình. Dòng `CHỦ ĐÍCH`
  để nguyên. Không đụng tệp ngoài danh sách, không đụng `tests/acceptance/**`.
- KHÔNG sửa code sản phẩm. Diff cuối chỉ được chứa các tệp test trong danh sách + tệp báo cáo.

## Xét lại từng dòng trước khi sửa (scan có báo nhầm)
1. So bằng nhau với một giá trị CHÍNH bài kiểm tự cấp (giá trị trả về của mock/stub, fixture,
   chuỗi vừa truyền vào) là kiểm "truyền đúng qua" → GIỮ, ghi "giữ: giá trị tự cấp".
   Ví dụ `test_aitrans1.py` so `"English description"` mà mock trả đúng chuỗi đó → giữ.
2. Ghim số lượng/thứ tự là LUẬT nếu khớp một trong: ≤ 3 tin tự gửi/ngày (sáng/trưa/tối),
   ≤ 6 nút/tin, đúng một tin "Đã lưu" sau dán bài, nhắc lịch xem luôn gửi, câu hỏi sau xem không
   tính trần, thứ tự 5 dòng menu (Hôm nay + Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt).
   → GIỮ, thêm comment một dòng nêu luật.
3. `PHÂN VÂN`: tìm nguồn trong `docs/design/`, `docs/reviews/`, docstring, tên test. Có nguồn →
   giữ + comment dẫn nguồn. Không có → nới.
4. Ngày cứng mà hàm thật đã nhận now/today/reference giả → không phải lỗi, giữ.

## Cách nới (G10: kiểm ý, không kiểm nguyên câu)
- A: kiểm các mẩu mang nghĩa (tên căn, giá, SĐT, xưng hô đúng, ngôn ngữ đúng, callback/nút có
  mặt, không có chỗ trống `{...}`), không so nguyên câu, không regex cả câu.
- B: tiêm đồng hồ giả (monkeypatch/tham số now) hoặc tính kỳ vọng từ cùng now đó. Không để kết quả
  phụ thuộc ngày máy chạy hay múi giờ máy (máy ở Calgary, nghiệp vụ theo giờ VN).
- C: kiểm loại tin/người nhận/nội dung tin cần có, không kiểm tổng số hay chỉ số `[n]`.

## Chứng minh bài kiểm vẫn bắt lỗi (bắt buộc)
- Đếm số bài trước và sau: `python -m pytest <các tệp> --collect-only -q` → số phải BẰNG nhau.
  Không xoá, không skip, không xfail bài nào.
- Mỗi tệp đã sửa: ít nhất 1 đột biến tạm thời vào code sản phẩm đúng hành vi bài đó kiểm (đổi
  xưng hô, bỏ một mẩu trong tin, lệch ngày, gửi thêm/bớt loại tin...), chạy tệp đó, ghi bài nào
  đỏ. Rồi HOÀN NGUYÊN; cuối cùng `git diff --stat` không được có tệp sản phẩm.
- Chạy toàn bộ các tệp trong danh sách: phải xanh. Chạy thêm mọi tệp test có import/nhắc tới
  hàm mà bài đã sửa dùng (R26).

## Đầu ra
- Ghi `_g10_fix_<lượt>.md` ở gốc cây: bảng `tệp | dòng | nhãn scan | hành động (nới/giữ) | lý do`,
  số bài trước/sau, bảng đột biến `tệp | đột biến | bài đỏ`, lệnh pytest và kết quả.
- Không commit. Không chạy bộ đầy đủ. Không đụng broker_bot.db, cổng 8765.
- Báo cáo cuối ≤ 25 dòng tiếng Việt.
