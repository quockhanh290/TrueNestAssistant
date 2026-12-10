# Bản đồ ảnh landing → màn mini app → cách chụp lại bản English (10/12/2026)

Nguồn: `window.TN_IMG` (landing/src/js/home-1.js, 163 khoá = ~82 màn × sáng/tối `-toi`), `TN_DEMOS`/`TN_JOURNEY` (home-3/home-2), 6 ảnh hero trong `landing/src/pages/index.html` (3 sáng `li` + 3 tối `dk`). Script ở `ui/mock-landing-2026-11-29/v8/` (v8) hoặc `.../v4/` (v4). Mọi script chụp bằng Playwright trên DB demo `scripts/dev/seed_demo.py`, mini app cục bộ `/v3/...?demo=1&broker_id=N`, khung 390x820 (ra 600x1298). Nhãn: **[xm]** đã xác minh đọc script/mã; **[tb]** thiếu bằng chứng; **[ck]** chưa kiểm.

Có sẵn bản `-en` cho phía khách (kh-*, mk-*, sl-*): không thuộc phạm vi. Phạm vi cần chụp lại: các khoá môi giới dưới đây.

## Hero (index.html, `build_v8.py` dòng 568-570)
| Ảnh | Nguồn | Màn | Chụp lại en |
|---|---|---|---|
| f1 (img/37abc…=sáng, 659ced…=tối) | `ct-c.jpg` | chi tiết căn Coral Bay trong mini app (`shoot_ctc.py`, chạy `real_text_two_way.py --shoot`) [xm] | thêm `tn3.lang=en` (xem cách `real_m5x.py`) [tb: chưa thử] |
| f2 (1435…, d5c8…) | `app-b1e.jpg` | trang khách `/s/<token>?lang=vi` của căn (v4/shoot_app_b1.py dòng 118-121) [xm] | đổi `?lang=en` (trang /s/ đã hỗ trợ; `shoot_m3.py` đã dùng `lang='en'`) [xm] |
| f3 (1932…, 5189…) | `kh-de-xuat.jpg` | màn khách (renter) | đã có `kh-de-xuat-en` trong TN_IMG: chỉ đổi khoá [xm] |

## Bảng ảnh môi giới (mỗi dòng có thêm bản `-toi`)
| Khoá TN_IMG | Script sinh | Màn / route | Script đã có tham số lang? | Cách chụp en |
|---|---|---|---|---|
| app-b1a | v4/shoot_app_b1.py | `/v3/listings?ids=<lid>` danh sách căn vừa lưu [xm] | không | thêm init-script `localStorage tn3.lang=en` trước `goto`, tên ra `-en` [tb] |
| app-b1b | idem | `/v3/listings/<lid>` chi tiết căn [xm] | không | idem |
| app-b1d | idem | chi tiết căn sau khi bấm `[data-copy-link]` (toast chép link) [xm] | không | idem |
| app-b1e | idem | `/s/<token>?lang=vi` trang khách [xm] | có (chuỗi `?lang=`) | đổi `?lang=en` [xm] |
| app-b1t | idem (ảnh cao 600 px, Pillow) | chi tiết căn cả trang để cuộn [xm] | không | idem app-b1b |
| b4-detail, b4-sheet, b4-done | v8/real_b4.py | `/v3/listings/<LID>?...` (tin cũ: bấm `[data-act=status]`, rồi `[data-do=refresh]`) [xm] | không | thêm tn3.lang=en; cần seed đồng hồ 02/12 08:00 như script [tb] |
| ct-c | v8/shoot_ctc.py → v4/real_text_two_way.py | chi tiết căn Coral Bay (tin cũ trong mini app) [xm] | không | thêm tn3.lang=en [tb] |
| dash | v8/real_dash.py | `/v3/dashboard` (phương án A) [xm] | không | thêm tn3.lang=en; màn Dashboard là Premium, kiểm gói demo [ck] |
| fwd-coral, photo, scr-ph1, scr-ph2, inl-thumb0..2 | ảnh căn demo (living-*), thumb từ `real_inline.py` | ảnh bài / ảnh nhà / thumb kết quả inline Telegram: không có chữ giao diện [xm: inl-thumb là thumb Telegram] | không cần | giữ nguyên (không phải mock UI) |
| m2-clients, m2-review, m2-sent | v8/shoot_m2.py | `/v3/send/clients?ids=<lid>`, `/v3/send/review?ids=…&client=…`, màn «đã gửi» [xm] | không | thêm tn3.lang=en; tin xem trước đã là English [tb] |
| m3-share | v8/shoot_m3.py | `/s/<token>` (client page, tạo `create_share_page(..., lang='en')`) [xm] | CÓ, đã en | KHÔNG cần chụp lại (đã tiếng Anh) [xm] |
| m3d-pick, m3d-done | v8/real_m3d.py | `/v3/dupupdate/<TOKEN>` (Cập nhật/Chọn trường), toast, kết quả [xm] | không | thêm tn3.lang=en [tb] |
| m4s-list | v8/shoot_m4s_list.py | `/v3/viewings` [xm] | không | idem |
| m4s-detail | v8/shoot_m4s.py | `/v3/viewings/<VID>` [xm] | không | idem |
| m5s-form, m5s-detail, m5s-done | v8/shoot_m5s.py | `/v3/viewings/<VID>` → Ghi deal (form) → xong [xm] | không | idem; đồng hồ 12:00 02/12 |
| m5x-board, m5x-open, m5x-picked, m5x-post | v8/real_m5x.py | `/v3/xbroker/board/<rid>`, `/v3/xbroker/<rid>`, `/v3/clients/<id>` (đăng tìm liên MG) [xm] | **CÓ**: `M5_LANG=en` (ghi `-en` + `real-en.json`, `taps-en.json`) [xm] | chạy `M5_LANG=en python real_m5x.py` — nhưng `m5x-post` chụp màn gốc, kiểm [tb] |
| mg-clients, mg-clients-detail | v8/real_mgmt.py | `/v3/clients`, `/v3/clients/<id>` [xm] | không | thêm tn3.lang=en |
| mg-listings, mg-listings-detail | idem | `/v3/listings`, `/v3/listings/<id>` [xm] | không | idem |
| share-a, share-b | v4/gen_demos_two_way.py (shoot từ `shoot_all_scr.py`/`shoot_scr.py`) | trang khách /s/ hai kiểu mẫu tin [ck] | [ck] | đọc script trước |
| vw-pending, vw-client, vw-list, vw-outcome | v4/real_text_viewing.py + gen_demos_viewing.py | `/v3/viewings/...`, `/s/…` đặt lịch, `/v3/viewings/<id>/outcome` [ck: chưa mở script để xác nhận route] | [ck] | đọc script trước |
| xb-propose, xb-board, q-sheet | v4/real_text_xbroker.py (dòng 100-108) | `/v3/xbroker/<rid>` đề xuất, `/v3/xbroker/board/<rid>` bảng, `q-sheet` = ô chọn nhanh (q-chip bấm) [xm] | không | thêm tn3.lang=en; chạy `demo=1&broker_id=<A|O>` [tb] |
| scr-ph1, scr-ph2 | xem fwd-coral | xem trên | — | giữ |

## Ảnh JS vẽ (không phải ảnh chụp)
`TN_JOURNEY` (home-2/home-4): các màn v5 (`v5-match`, `v5-match-sel`, `v5-review`, `v5-picker`, `v5-s-*`) vẽ từ `data` (src/v5_real.json, sinh bởi `gen_v5.py`), không chụp. Chữ môi giới (match/review/picker) còn tiếng Việt trong `data`; phía khách `data.s` đã tiếng Anh. Chỉ cần đổi chữ trong v5_real.json (bảng dịch ở daisy-demo-en.md mục B). Màn mini app dựng sẵn bằng JS trong demo (`scr` lấy từ TN_IMG) dùng chính các ảnh phía trên.

## Cách sửa script gọn nhất [tb: chưa chạy thử]
Mẫu đã có trong `real_m5x.py` dòng 27-28, 98-99: `LANG = os.environ.get('M5_LANG','vi')`, `LSFX='-en'`, `cx.add_init_script("localStorage.setItem('tn3.lang','en')")` rồi ghi `name+LSFX`. Tỷ lệ việc: 1 mẫu + áp vào 8 script (b1, b4, dash, m2, m3d, m4s×2, m5s, mgmt, ctc, xbroker, viewing) = ~12 script.
Lưu ý quan trọng: dữ liệu DB demo (seed_demo) là tiếng Việt (tên căn, mô tả, khu vực, tên khách): app en chỉ dịch khung chữ, không dịch dữ liệu. Ảnh en sẽ còn «Sơn Trà», «Hải Châu»... và chữ tóm tắt khách kiểu «2PN» nếu UI không đổi (`reqEn` có đổi sang «2 beds»). Cần quyết: giữ địa danh Việt (như bot en đã bỏ dấu «Son Tra») hay dịch.
Màu: mỗi khoá có sáng + tối nên mỗi lượt chụp ra 2 ảnh.
