# Bàn giao luồng môi giới — 10/11/2026 (giờ Calgary, sáng sớm)

Mốc: main = Prod = 1d660ba, health ok. Bộ đầy đủ -n 10 đang chạy trên worktree cố định D:\TrueNest\TrueNestFULL (detached 1d660ba).
Log: C:\Users\quock\AppData\Local\Temp\claude\22bc2b4d8afdcdbd\c424bc6c-620e-4bd0-9974-22289e942278\scratchpad\full_1d660ba.txt (cuối tệp có dòng "EXIT n").

## Lên Prod 09–10/11 (theo thứ tự)
| Lượt | sha | Nội dung |
|---|---|---|
| EDITFIX | 5713dea | Sửa → Giá thuê "13tr" nhận đúng khi còn câu hỏi/thẻ tóm tắt |
| AREAFIX | 7328549 | Bà Nà Hills = điểm tham quan, "P. X" = phường X |
| E2EFIX | ed89939 | 18 kịch bản; R6 căn đã thuê vẫn hiện số |
| OLDTOGGLE | 9301b2a | Công tắc "Hiện cả căn cũ" ở 2 màn chọn gửi |
| FIXPACK3 | 91c52a7 | tiếng Nga 1/2–4/5+ объект; test addphoto chờ task |
| SENDSTATES | d2004e9 | /send/clients rỗng có nút Thêm khách; /send/review không có nút đáy khi tải/lỗi/401 |
| BOTSTALE | 4161eea | Bot có nút Ẩn/Hiện căn cũ khi chọn căn gửi |
| CLEANUP4 | 2e4ca6f | changed_by chỉ nhận nhãn trong CHANGE_SOURCES |
| SENDSTATES2 | 9eeda8c | Chế độ Chọn để gửi đủ 4 trạng thái |
| SETCOUNT | 401aa2f | Số đếm trong chế độ chọn theo danh sách gửi được |
| DESCFIX4 | 6815f46 | Mô tả AI giữ ý có trong tin; thêm 4 luật chặn. holdout-8 ĐẠT: giữ 92,8/92,8/93,0%, bịa 0, sai mềm 1/2/0, lặp 0, SĐT 0/180 |
| STREETCAT | 8d6fd19 | Quận lấy theo danh mục đường (Hóa Sơn 7 → Hải Châu); golden vá 88 ca Khanh duyệt |
| MATCHCODE | af1896b | Xếp hạng mềm theo tiện ích/view/kiểu thuê/người nước ngoài/xe điện/ngày dọn/thời hạn; small_only có ghi chú; đọc "under 15m", ISO move-in |
| PARSER5 | 1d660ba | Ô Toà nhà 1.365 → 651 tin, Số căn 613 → 44 (trên 9.764 tin); "gần X" không điền toà; ocean view / an trung / Cồn Dầu 18 không vào ô Toà nhà nhưng vẫn suy ra quận; golden đổi 0 |

## Quyết định của Khanh 09/11 (popup)
- DESC_AI: sửa thêm rồi chấm lại → ĐẠT. **Khanh tự bật cờ** ở Cài đặt quản trị.
- MATCHCODE: luật mềm, chấp nhận cả 8 mục; gộp 2 lỗi đọc yêu cầu khách.
- STREETCAT: nhận cả 88 ca; Hòa Phú 30 = Liên Chiểu.
- PARSER5: "gần X" không điền toà; Cồn Dầu 18 là đường.
- Giữ danh mục địa danh rút từ OSM (data/danang_locations.json). Bản đồ đã là Google.

## Còn lại
1. Đọc log bộ đầy đủ. Ca đỏ thì chạy riêng từng ca, ở cả FULL lẫn main. Đỏ chỉ khi chạy song song mà riêng thì xanh: ghi là flake do tải.
2. Dọn worktree: `wt_cleanup.py --apply --merged-ok`, chạy dry trước. Đã gộp: fixpack3, sendstates, sendstates2, setcount, botstale, cleanup4, descfix4, streetcat, matchcode, parser5. Xoá thêm TrueNestFULL.
3. Lệch nhỏ đã biết, chưa làm:
   - Hóa Sơn 2 có hai đoạn cách nhau ~5 km, dữ liệu chưa tách được.
   - .coord/parser5/golden_diff.md đã lỗi thời (golden đổi 0).
4. Chờ Khanh: bật DESC_AI; thử iPhone (ô đường trống "MT An Hải Bắc", "Ghi chú" 16px); gửi tin mời ≤5 MG. #44 xong: HIFLOOR 240852d lên Prod (main=Prod=240852d). Dọn thêm cây TrueNestHIFLOOR.
5. Phiên khách thuê: .coord/notes-for-renter-2026-11-09.md (tiếng Nga số nhiều ở renter_text; cột MATCHCODE cho dòng khách ảo; "under 15m"/ISO trong client_request).

## Luật đã trả giá
- Bỏ mục khỏi building_catalog.json làm mất quận (locations suy khu từ mục toà). Muốn chặn ô Toà nhà thì chặn ở find_home_building, không xoá khỏi danh mục.
- Lấy danh sách test bằng grep sẽ lẫn tệp không phải test (run_mutations.py, sf_harness.py) → pytest báo lỗi thu thập; đó không phải ca đỏ.
- /tmp của Git Bash dùng chung giữa các phiên. Tệp tạm để trong scratchpad.
