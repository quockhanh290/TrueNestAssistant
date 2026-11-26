# V3LEFT L1c — đề bài Codex (26/11/2026)

cwd: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0` (nhánh `claude/v3-leftovers-51d7c0`). Đọc `D:\TrueNest\codex_rules.md`.
Báo cáo tiếng Việt ≤ 40 dòng. KHÔNG commit. KHÔNG sửa `tests/acceptance/v3left/test_v3left.py`, `tests/acceptance/v3rest/test_v3rest_fix.py` (R21).

Khanh duyệt 26/11, nguyên văn: "Làm như list căn ấy, specs dòng 2, địa chỉ dòng 3 là dc mà?"
Dòng căn ở màn Căn hợp với khách (`matchRow`, webapp/static/v3/pages-matches.js ~61-90) phải theo bố cục dòng Quản lý căn v3
(`rowInner`/`specLine` ở webapp/static/v3/pages-listings.js ~133-173, CSS `.v3-lr__*` ở v3.css ~236-270):

Khi có `property_type` (nhánh `if (type)`):
- Hàng 1 `.v3-ml__l1`: giữ như hiện tại — "loại + số PN" (vd "Căn hộ 2PN").
- Hàng 2 `.v3-ml__l2`: thông số như `specLine` của Quản lý căn nhưng BỎ ô số PN (đã ở hàng 1): `UI.ICON.bath(13)` + "{bathrooms}WC" (ẩn khi rỗng),
  `I.area(13)` + "{area_m2} m²" (ẩn khi rỗng). Không còn ô đường ở hàng 2 (bỏ `[data-street]`, `.v3-ml__st`, `.v3-ml__stt`).
- Hàng 3 `.v3-ml__l3`: địa chỉ `<span class="v3-where" data-where>` = "đường, khu" như Quản lý căn (`[street, UI.areaLabel(l)].filter(Boolean).join(', ')`,
  dùng cleanLabel nếu có helper chung, không thì giữ `l.street`), chữ nằm trực tiếp trong span này (span là block/inline-block, không flex),
  co lại có dấu "…" (`min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; flex:1 1 auto`).
  Nhãn cảnh báo / "đã gửi" / nhãn căn cũ (hiện đang chiếm hàng 3) đứng sau địa chỉ ở bên phải, `flex:none`, như `.v3-st3` của Quản lý căn
  (không bị đẩy ra ngoài khung; địa chỉ là phần co lại). Không có địa chỉ thì hàng 3 như cũ.
- Cột phải giữ giá + nhãn Hợp như cũ.
- Nhánh dữ liệu cũ (không `property_type`) giữ nguyên.
- Tái dùng class/CSS sẵn có nếu được (vd `.v3-where`, `.v3-sp`); không thêm mã hex; xoá CSS không còn dùng.

Test: `python -m pytest tests/acceptance/v3left/test_v3left.py tests/acceptance/v3rest/test_v3rest_fix.py -q -p no:cacheprovider` phải 24/24 xanh
(hiện L1 đỏ đúng lý do). Thêm: `python -m pytest tests/test_v3_n3.py -q -p no:cacheprovider`. Cổng: `grep -nE "#[0-9a-fA-F]{3,6}" webapp/static/v3/pages-matches.js` rỗng.
Dán lệnh + dòng kết quả.
