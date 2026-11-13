# Bàn giao luồng môi giới — 10/11/2026 (chiều, giờ Calgary)

Mốc: main = Prod = 1b63b5d, health ok.

## Lên Prod 10/11
| Lượt | sha | Nội dung |
|---|---|---|
| HIFLOOR | 240852d | Chặn "tầng cao" khi "High floor N" N≤3 |
| REDFIX2 | 00fcb5e | Bài dán lúc chờ giá xét bằng post_is_full_post |
| RIDSEED | 080f61c, 35c8855 | 300 tin RID có ảnh vào kho Kevin (gỡ: rid_import_broker.py --delete-manifest .coord/ridseed/m300.json --yes) |
| BANDHOUR | f9641ae | Lịch chờ = giờ hợp lệ đầu của buổi; MG chọn giờ (bot vw:cfh, API {"time"}); mọi giờ chưa qua chốt được |
| OLDDEFAULT | 95b4864 | Căn >60 ngày ẩn mặc định mọi chỗ chọn; "N căn hợp" đếm danh sách mặc định; all_stale |
| WAITFIX | be3008c | Lưu trạng thái đang sửa qua khởi động lại; câu báo "vừa dán bài mới" |
| REDFIX3 | 507b5f7 | price_step_new_post: rác dài lúc chờ giá giữ đường hỏi lại (S22) |
| E2EF13 | 1b63b5d | e2e F1–F6 luồng trọn (160 kịch bản) |

## Đo trên mốc 1b63b5d
- Bộ đầy đủ -n 8: 13126 passed, 6 failed (đều xanh khi chạy riêng: 3 uirow ERR_NO_BUFFER_SPACE, 2 anthropic_workspace, 1 photo_thumbs — rò trạng thái khi chung worker, chưa rõ cơ chế), 45 phút.
- e2e --all: 160/160 ĐẠT.
- Ảnh 4 trạng thái 390px sáng/tối: 104 ảnh .coord/audit5/shots/ (script C:\tmp\audit5\shoot.py). Không lỗi giao diện; mới xem tận mắt ~15 ảnh. "Tin cũ 0" ở Dashboard là do dữ liệu thử dùng trạng thái "active" (DB thật không có).

## Còn lại
1. Khanh thử máy thật: .coord/testplan/device-checklist-2026-11-10.md (bàn phím, vuốt cạnh, tel:, ô đường "MT An Hải Bắc", Ghi chú 16px, chọn giờ BANDHOUR).
2. Khanh: bật DESC_AI; gửi tin mời ≤5 MG.
3. Nhỏ: 6 lỗi lint e2e cũ (e/r/v); FakeBot thiếu edit_message_text (log nền); flake anthropic_workspace/photo_thumbs khi chung worker.
4. Phiên khách: .coord/notes-for-renter-2026-11-09.md (đã thêm mục BANDHOUR).
