Chưa thể làm xanh tuyệt đối cả hai acceptance do một mâu thuẫn trong `test_b12map.py`. Phần sản phẩm hoàn tất; HUBMAP xanh 15/15 và toàn bộ redesign xanh 120/120. Không commit.

### Thay đổi sản phẩm

- [pages-hub.js](D:/TrueNest/TrueNestHM/webapp/static/v2/pages-hub.js:7)
  - Nhãn nhỏ xám: ngày gọn, số khách, “Quản lý”.
  - Dòng Hub đồng nhất 52px; giới hạn 3+3+5.
  - Lọc khách đã xuất hiện trong “Khách cần căn” khỏi “Hôm nay”.
  - “Xem tất cả” chỉ hiện khi còn mục bị ẩn.
  - Thêm icon Cài đặt riêng theo mẫu.

- [app2.css](D:/TrueNest/TrueNestHM/webapp/static/v2/app2.css:734)
  - Nhịp tiêu đề/nhóm thống nhất, icon 24px nguyên pixel, avatar 40px, chevron cùng độ dày.
  - Luật Hub được giới hạn dưới `.tn-page--hub`; guard `.tn-lr` xanh.
  - Thẻ bản đồ 2:1, ring/chip/credit overlay và dark mode chỉ `brightness()`.

- [map_render.py](D:/TrueNest/TrueNestHM/map_render.py:67)
  - Ảnh 1280×640, tile ở `ZOOM[level] + 1`.
  - Tải đúng số tile phủ ảnh, tối đa 24; trường hợp test dùng 18 tile.
  - Giữ cache 7 ngày và `TILE_DELAY_S`.
  - Không còn đốt ring hoặc attribution vào PNG.

- [map_geo.py](D:/TrueNest/TrueNestHM/map_geo.py:138)
  - Khóa nguồn có tiền tố `v2:`, buộc bản đồ renderer cũ được vẽ lại và đổi tên file.

- [pages-listings.js](D:/TrueNest/TrueNestHM/webapp/static/v2/pages-listings.js:454)
  - Bỏ toàn bộ inline style của thẻ bản đồ.
  - Chip đường, ring, credit trên ảnh; dòng Google Maps có icon, chevron và cao 48px.

- [share.py](D:/TrueNest/TrueNestHM/webapp/share.py:604)
  - `/s/` có ring overlay, credit đúng một lần và ảnh 2:1.
  - Dark mode chỉ giảm sáng.

- [ui2.js](D:/TrueNest/TrueNestHM/webapp/static/v2/ui2.js:133)
  - Thêm `settingsHub` opt-in; không đổi output icon dùng chung.

`map_service.py` không cần sửa: payload hiện có `level` và `radius_m` đã đủ cho các overlay, đồng thời giữ nguyên hợp đồng payload cũ.

### Test cũ buộc phải đổi

- [test_redesign_b4.py](D:/TrueNest/TrueNestHM/tests/acceptance/redesign/test_redesign_b4.py:40): cập nhật guard Hub client 64px → 52px theo quyết định HUBMAP; guard `.tn-who` vẫn 64px.
- [test_redesign_r1.py](D:/TrueNest/TrueNestHM/tests/acceptance/redesign/test_redesign_r1.py:281): bỏ yêu cầu link Dashboard khi mọi follow-up đã được lọc khỏi Hôm nay vì trùng nhóm khách.
- [test_miniapp_hub_nav.py](D:/TrueNest/TrueNestHM/tests/test_miniapp_hub_nav.py:31): cập nhật kiểm tra cap sau `visibleToday()` và link có điều kiện.

Không sửa `test_redesign_hubmap.py` hoặc `test_b12map.py`. Hai tệp này đã ở trạng thái untracked/modified ngay từ đầu lượt.

### Kết quả test

- `test_redesign_hubmap.py`: **15 đạt, 0 trượt**
- Toàn bộ `tests/acceptance/redesign/`: **120 đạt, 0 trượt**
- `test_redesign_b4.py`: **5 đạt**
- `test_redesign_r1.py`: **28 đạt**
- `test_redesign_r1_guards.py`: **4 đạt**
- `test_miniapp_hub_nav.py`: **4 đạt**
- `test_b12map.py`: **61 đạt, 2 trượt**

Hai lỗi B12 còn lại:

- `test_c1...`: test bắt `≤9` tile; ảnh 1280×640 thật cần 18 tile.
- `test_c8...`: test bắt `≤9×3`; ba ảnh cần 54 tile.

Trong cùng tệp, `test_b2` mới đã được sửa thành `≤24`, đúng brief. Không thể vừa phủ ảnh 1280×640 bằng tile OSM 256px, vừa giữ giới hạn 9 mà không kéo giãn ảnh—trái yêu cầu “rendered sharp”. Do R21 và yêu cầu không sửa `test_b12map.py`, hai assert cũ phải được chủ test cập nhật từ `9` thành `24`.

R26, chạy từng file với DB mới:

```text
b12map: 61 đạt, 2 trượt
dataloss/test_dl_gate_r1: 36 đạt
matchfix test_mf2_gate_r1: 7 đạt, 1 trượt
matchfix test_mf2_gate_r3: 4 đạt
matchfix test_mf2_missing_info: 5 đạt
multicity golden_common: 0 test
multicity test_multicity1: 113 đạt, 2 trượt
planrules: 118 đạt
pron_miniapp: 6 đạt
pron_web_inventory: 9 đạt
redesign_hubmap: 15 đạt
redesign_r1: 28 đạt
redesign_r1_guards: 4 đạt
redesign_r2a: 14 đạt
redesign_r2b2: 17 đạt
uis_harness: 0 test
viewdone_lists: 11 đạt
viewdone_harness: 0 test
err1_site_driver: 0 test
test_bot_menu: 9 đạt
test_dashboard_tier_blocks: 4 đạt
test_miniapp_cleanup: 13 đạt
test_miniapp_hub_nav: 4 đạt
test_miniapp_u1b2: 15 đạt
test_miniapp_u1c: 5 đạt
test_miniapp_u1d: 10 đạt
test_money_premium: 28 đạt + 101 subtest
test_morning_brief: 13 đạt
test_pet_legacy_missing: 7 đạt
test_remind1_core: 16 đạt
test_small_miniapp: 6 đạt
test_uipolish7: 25 đạt
test_web_wiring_19_10: 7 đạt
```

Lệnh R26 hợp nhất: **610 đạt, 5 trượt, 101 subtest đạt**. Ba lỗi ngoài B12 đã được tái hiện trên archive sạch `413c71d`: một lỗi VM thiếu `setTimeout`, hai lỗi hash-order multicity; không phải hồi quy của lane.

### Còn lệch so với mẫu

- Ring dùng tỷ lệ theo level, hiệu chuẩn tại vĩ độ Đà Nẵng 16.055°. Sai số trong phạm vi thành phố rất nhỏ và acceptance kích thước đạt.
- Đã kiểm bằng Chromium thật ở 390×844; chưa thử lại trên thiết bị iPhone vật lý.
- Không có hex mới trong các tệp UI và không commit.

Output pregate đầy đủ:

```text
PASS C1 changed files: debug.log, map_geo.py, map_render.py, tests/acceptance/b12map/test_b12map.py, tests/acceptance/redesign/test_redesign_b4.py, tests/acceptance/redesign/test_redesign_hubmap.py, tests/acceptance/redesign/test_redesign_r1.py, tests/test_miniapp_hub_nav.py, webapp/share.py, webapp/static/v2/app2.css, webapp/static/v2/pages-hub.js, webapp/static/v2/pages-listings.js, webapp/static/v2/ui2.js [0.11s]
FAIL C2: tests/acceptance/b12map/test_b12map.py: {'passed': 61, 'failed': 2, 'xfailed': 0, 'skipped': 0, 'error': 0} (exit 1); tests/acceptance/multicity1/test_multicity1.py: {'passed': 113, 'failed': 2, 'xfailed': 0, 'skipped': 0, 'error': 0} (exit 1) (also red at base) [490.78s]
PASS C3 clean Git clone (['tests/acceptance/b12map/test_b12map.py', 'tests/acceptance/redesign/test_redesign_b4.py', 'tests/acceptance/redesign/test_redesign_hubmap.py', 'tests/acceptance/redesign/test_redesign_r1.py', 'tests/test_miniapp_hub_nav.py']) [134.95s]
PASS C4 runxfail [47.19s]
PASS C5 manual merge [0.06s]
FAIL C6: D:\TrueNest\TrueNestHM\tests\acceptance\redesign\test_redesign_hubmap.py:383: assert name bound only to literals; WARN C6: D:\TrueNest\TrueNestHM\tests\acceptance\b12map\test_b12map.py:347: assert inside possibly empty loop without guard for net.calls; D:\TrueNest\TrueNestHM\tests\acceptance\b12map\test_b12map.py:739: assert inside possibly empty loop without guard for sorted(ROOT.glob('*.py')); D:\TrueNest\TrueNestHM\tests\acceptance\b12map\test_b12map.py:748: assert inside possibly empty loop without guard for bot_src.splitlines(); D:\TrueNest\TrueNestHM\tests\acceptance\b12map\test_b12map.py:752: assert inside possibly empty loop without guard for sorted(own); D:\TrueNest\TrueNestHM\tests\acceptance\redesign\test_redesign_hubmap.py:173: assert inside possibly empty loop without guard for lead; D:\TrueNest\TrueNestHM\tests\acceptance\redesign\test_redesign_hubmap.py:217: assert inside possibly empty loop without guard for data['heads']; D:\TrueNest\TrueNestHM\tests\acceptance\redesign\test_redesign_r1.py:104: assert inside possibly empty loop without guard for ids [0.23s]
SKIP C7 claims: no --claims [0.00s]
FAIL C8 separation exit=1: FAIL webapp/static/v2/pages-hub.js:28 S4: let the server choose the list size or mark the slice display-only [2.97s]
PASS C9 pronoun scanner diff [0.72s]
```

Sau pregate, đã thêm chú thích `display-only`, chạy lại `python scripts/dev/sep_check.py --base 413c71d`: **đạt**. `debug.log` do test sinh ra cũng đã xóa.