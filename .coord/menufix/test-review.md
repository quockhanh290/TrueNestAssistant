# MENUFIX test review (G12, Sonnet, 10/11/2026)

Mau thuan giua hai test chap nhan, khong sua test:

- tests/acceptance/menufix/test_mf4_ui.py:112-117 `test_mf4b_welcome_skeleton_has_no_avatar_rows`
  assert `'class="tn-rows"' not in loading` (va `tn-row--av`).
- tests/acceptance/menufix/test_mf4_ui.py:100-109 `test_mf4b_welcome_skeleton_is_shaped_like_the_hub`
  yeu cau chuoi class hang cua welcome == chuoi class cua khung xuong trang chinh, ma chuoi do doc truc tiep
  tu snapshot dau cua trang chinh (`_row_sig` = moi `class="tn-row..."`, gom ca `tn-rows`).

Khung xuong trang chinh (pages-hub.js UI.skRows(3,'tile') + UI.skRows(5,'tile')) tao `<div class="tn-rows">`
(ui2.js skRows). Do (hub.html do duoc: 2 lan `class="tn-rows"`). Nen welcome giong hub thi bat buoc chua
`class="tn-rows"`, va test "no_avatar_rows" luon do. Hai test khong the cung xanh.

Chi `tn-row--av` la y dinh dung (ko co hang avatar); dong `'class="tn-rows"' not in loading` la tan du cua
phuong an A (the the) - Q1=B da doi sang khung hub. De xuat: bo ve `class="tn-rows"` o dong 116, giu
`tn-row--av`.

Tinh trang code: 31/32 xanh, chi test tren do. Code da xong, chua commit.
