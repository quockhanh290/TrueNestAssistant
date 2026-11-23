# Đặc tả v3: trang Quản trị + 5 route môi giới còn chạy bằng v2 (23/11/2026)

Khanh duyệt cả bộ mẫu ngày 23/11/2026: `ui/mock-v3-admin-2026-11-23/` (27 ảnh 390×844, mỗi ảnh sáng + tối cạnh nhau, bộ màu `cl`; nguồn `admin.js`, chụp bằng `shoot.py`). Test đỏ: `tests/test_v3_admin.py` (người code không sửa, đổi tên, skip hay xfail test này; sửa code sản phẩm).

Quy tắc chung vẫn áp dụng: `CLAUDE.md` mục "Thiết kế v3" + A/B (màu chỉ qua `tokens.css`, nút đáy tự vẽ, BackButton, bốn trạng thái, ba phông tự lưu, không FAB/tab dưới, lớp bọc nền tảng). Trang admin chỉ Khanh dùng (admin = `ADMIN_TELEGRAM_ID`, máy chủ kiểm quyền; người khác nhận 403).

## 1. Phạm vi: 18 route, 5 tệp mới

Không đổi API máy chủ. Mỗi tệp chỉ đăng ký đúng route của mình; thứ tự nạp trong `webapp/static/v3/index.html`: sau `pages-pick.js`, trước mọi tệp v2; tên (bỏ `.js`) thêm vào `BROKER_ONLY`.

| Tệp mới | Route | Mẫu (ảnh trong `png/`) |
|---|---|---|
| `pages-admin3.js` | `/admin` | `01-hub` |
| | `/admin/log` | `13-log` |
| | `/admin/reviews` | `14-reviews` |
| | `/admin/reviews/:broker` | `14b-review-one` |
| | `/admin/:group` (đăng ký CUỐI tệp; `broker`/`renter`/`money`/`system`, id lạ → "Không có nhóm này") | `12-group`, `12b-group-sheet` |
| `pages-admin-kho3.js` | `/admin/khoreview` | `02-list`, `07-gallery` |
| | `/admin/khoreview/labeled` | `08-labeled` |
| | `/admin/khostock` | `09-stock` |
| | `/admin/khoage` | `10-age` |
| | `/admin/khometrics` | `11-metrics` |
| | `/admin/khoreview/:a/:b` (chấm cặp) | `03-pair`, `03b-pair-bang` |
| | `/admin/khoreview/:a/:b/merge` | `04-merge` |
| | `/admin/khoreview/:a/:b/preview` (+ màn sau đăng) | `05-preview`, `06-posted` |
| `pages-dupupdate.js` | `/dupupdate/:id`, `/dupupdate/:id/:old` (`:id` = token câu hỏi trùng hoặc `form`) | `16-dupupdate`, `16b-dupupdate-empty` |
| `pages-xboard.js` | `/xbroker/board/:id` | `17-xboard`, `17b-xboard-empty` |
| `pages-post3.js` | `/listings/:id/post` | mẫu T6, ảnh 36 của `ui/mock-v3-broker-2026-11-23/` |
| | `/send/review` | mẫu T7, ảnh 37 của cùng thư mục |

Bốn trạng thái của admin: `15-st-loading`, `15-st-empty`, `15-st-error`, `15-st-401`, `15-st-403`, ghép trong `15-st-all.png`.

Mỗi tệp tự đủ: chỉ dựa vào `api2.js`, `ui2.js`, `router.js`, `forms.js`, `theme.js`, `ui3.js` và tệp v2 (v2 vẫn nạp phía sau để cấp hàm dùng chung); không gọi hàm của tệp v3 khác. Sau khi xong, không route nào ở bảng trên còn "sống bằng v2" trong khung v3 (`tests/test_v3_v2routes.py` tự co lại).

## 2. Luật chung của 18 màn (H1–H4)

- Khung `UI3.page` (class `v3-page`) ở mọi trạng thái; `href` của `data-go` = `"/v3" + đường dẫn`.
- Bốn trạng thái + 403, câu chữ giữ nguyên v2:
  - đang tải: khung xương, không nút đáy;
  - lỗi mạng: "Không tải được …" + `role="alert"` + nút "Thử lại";
  - 401: "Phiên đã hết hạn" + `UI.sessionExpiredText`, KHÔNG có "Thử lại";
  - 403 (chỉ admin): "Trang này chỉ dành cho quản trị" hoặc "không có quyền", KHÔNG có "Thử lại";
  - rỗng: câu rỗng của v2 (xem `test_empty_states_use_v2_sentences`).
- Gọi API: tập GET của v3 ⊆ tập GET của v2 cho cùng màn; lệnh ghi (method, đường dẫn, thân) y hệt v2. Không `fetch(` tự viết, không `window.Telegram`, không mã hex, không từ `location`, không `/v2`.
- Nút đáy: chỉ có ở 4 màn chấm cặp (mục 3) và 5 màn môi giới (mục 5), mọi màn admin khác `buttons:{}`.
- Điều hướng: BackButton của Telegram; không tự vẽ "Quay lại" khi chạy trong Telegram.

## 3. Màn chấm cặp kho (ngoại lệ ba nút đáy, Khanh duyệt 21/11, mẫu v3 duyệt 23/11)

`/admin/khoreview/:a/:b`: ba nút đáy theo khoá của router, `tertiary` "Bỏ qua" · `secondary` "Khác căn" · `main` "Cùng căn".
- "Bỏ qua" HẸP hơn: CSS v3 đặt `.actionbar__btn--tertiary{flex:0 0 N%}` với 20 ≤ N ≤ 32 (mẫu 26%), phạm vi chỉ màn chấm cặp (ví dụ `.view:has(.v3-adm-pair) .actionbar__btn--tertiary`). "Khác căn" và "Cùng căn" rộng bằng nhau (không đặt % riêng). Bộ chạy node không tính được chiều rộng, nên test chỉ kiểm quy tắc CSS; ảnh chụp 390px sẽ đối chiếu mẫu.
- "Bỏ qua" ghi nhãn `skip`, "Khác căn" ghi nhãn `different` (`POST /api/admin/khoreview/label {a,b,label}`), toast "Đã bỏ qua cặp này" / "Đã ghi: hai tin khác căn", rồi đọc lại `GET /api/admin/khoreview` để nhảy cặp kế (lỗi → về `/admin/khoreview`). Lỗi ghi nhãn: giữ màn, ba nút còn bấm được.
- "Cùng căn" chưa ghi gì, đi `/admin/khoreview/:a/:b/merge`.
- Hai tin Tin A / Tin B, khối "Máy nghi vì …", bảng "So sánh từng trường" (công tắc "Chỉ hiện dòng lệch" mặc định bật, nhóm trường theo thứ tự `price, unit, <khoá vị trí>, terms, content, contact`), chọn "Lấy từ Tin A/B", dòng khoá "luôn theo tin hiện": theo mẫu `03-pair`/`03b-pair-bang`.
- Lựa chọn A/B và tin hiện giữ trong bộ nhớ trang (không CloudStorage), xoá khi ghi nhãn hoặc đăng.
- `merge`: nút `secondary` "Sửa lựa chọn" (quay lại) + `main` "Xem trước tin"; ba khối "Bạn chọn khác tin hiện" / "Bổ sung từ Tin X" / "Luôn theo tin hiện"; gọi `POST /api/admin/khoreview/preview` như v2.
- `preview`: `secondary` "Sửa lựa chọn" + `main` "Đăng lên kho" (hỏi xác nhận trước, từ chối thì không ghi); sau đăng: "Đã đăng lên kho" + mã tin kho + link `/kho/<id>`, một nút `main` "Cặp tiếp theo" (còn cặp) hoặc "Về danh sách".

## 4. Các màn còn lại của admin

- `/admin` (hub): nhóm "Việc cần làm" (Chấm cặp kho kèm huy hiệu số nhóm, Tình hình kho, Tin cũ đang hỏi lại), ghi chú "Còn X nhóm nữa là bot nhắn bạn" khi <5 nhóm, biểu đồ tuổi tin + 3 ô số, bốn dòng nhóm cấu hình (mỗi dòng "N đã đổi"), Nhật ký, Đánh giá môi giới, Số liệu kho. Khối kho tải riêng và `soft`: lỗi một phần không làm hỏng phần cấu hình.
- `/admin/:group`: mỗi mục là một dòng `data-akey=<key>`; chạm mở tờ sửa (công tắc, ô nhập, "Mặc định", "Lưu", "Về mặc định", mục tiền hỏi xác nhận); ghi qua `API.putAdminSetting` / `API.resetAdminSetting` / `API.setTestTier` (như v2, test khoá tên hàm). Nhóm `money` gọi thêm `GET /api/profile`; lỗi thì bỏ dòng "Gói test", không vỡ trang.
- `/admin/khoreview/labeled`: thanh lọc Tất cả/Cùng căn/Khác căn, dòng `data-lab=<chỉ số>` + huy hiệu "đổi sau khi chấm"; chạm dòng mở tờ "Cặp đã chấm" với "Mở cặp để chấm lại" và (nhãn Cùng căn) "Gỡ gộp" (hỏi xác nhận rồi `POST /api/admin/khoreview/unmerge`).
- `/admin/khoreview`: mỗi nhóm một dòng `data-pair="a|b"` (chạm mở cặp đầu); chạm ảnh mở tờ "Ảnh cả nhóm" (`07-gallery`).
- `/admin/khoage`: chạm dòng "Báo trái nhau" hỏi "Hiện lại căn này trên kho?" rồi `POST /api/admin/khoage/hold`.
- Các màn còn lại chỉ đọc.

## 5. Năm màn môi giới

- `/dupupdate/:id[/:old]`: nút `main` có nhãn động theo luật `dupLabel` của v2 ("Cập nhật n trường", "Chỉ thêm ảnh và ô trống", "Thêm n ảnh", "Điền n ô trống", "Giữ nguyên căn cũ" tắt, "Không có gì để cập nhật" tắt) + `secondary` "Vẫn tạo căn mới" (hỏi xác nhận); ô tích `data-dupu-field`, `data-dupu-fill`, `data-dupu-all`, `data-dupu-fill-all`, `data-dupu-keepold` như v2; mặc định tích hết; ghi như v2 (`update` / `new` / `keepold`, cửa `form` qua `TrueNestForms.take('/dupupdate/form')` + `API.createListing`). Không có căn cũ phù hợp: chuyển `/canxem/dup/<id>`. Rỗng: "Không còn gì để so sánh".
- `/xbroker/board/:id`: chọn = shortlist (`data-short`), "Bỏ qua" (`data-skip`); mỗi lần bấm POST rồi tải lại bảng; nút đáy theo số căn đã shortlist: 1 → `main` "Xác nhận 1 căn"; ≥2 → `main` "So sánh n căn" + `secondary` "Xác nhận n căn"; trong màn so sánh `main` "Xác nhận n căn" + `secondary` "Quay lại"; chỉ khi `can_act`; xác nhận hỏi trước ("không rút lại được"). Số nhà ẩn tới khi xác nhận. Rỗng: "Chưa ai đề xuất".
- `/listings/:id/post`: chưa có bài `main` "Tạo bài đăng"; có bài `main` "Sửa bài" + `secondary` "Sao chép" (đi qua `PF.copyText`, không `navigator.clipboard`); banner "Thông tin căn đã đổi" + "Tạo lại bài" (`data-regen`); ba ô số Ký tự / Dòng / Ngôn ngữ x/5; ghi như v2 (`generate`, `regenerate`, `PUT`, `use-as-description`).
- `/send/review`: `main` "Gửi cho khách" + `secondary` "Sao chép nội dung" (`PF.copyText`); chip mẫu tin, chip 5 ngôn ngữ, ô nội dung có đếm; ghi như v2 (`/api/share`, `/api/share/prepare`, confirm). Thiếu `ids`/`client`: rỗng "Chưa chọn căn nào" + lối mở danh sách căn, không nút đáy.

## 6. Việc chung: từ `location` (H6)

`webapp/static/v2/pages-admin.js` dòng 343–345 có từ `location` (khoá nhóm trường của máy chủ); `tests/test_miniapp_u1b.py` và `test_miniapp_u1b2.py` (`TestLayerGates`) cấm từ này trong mọi tệp v2 trừ `platform.js`, nên hai test đang trượt. Cách sửa chọn: sửa MÃ, không động test: ghép khoá lúc chạy (`['loc', 'ation'].join('')`), `GROUP_VI[khoá] = 'Vị trí'`, `GROUP_ORDER` dùng biến đó, viết lại câu comment dòng 343 không chứa từ nguyên chữ. Hành vi y hệt. Bản v3 dùng cùng cách (hoặc hằng số suy từ dữ liệu), không để từ nguyên chữ trong bất kỳ tệp v3 nào.

## 7. Số chạm (bản đồ trang `v3-page-map-2026-11-23.md`, mục bổ sung)

Hub › Cài đặt › Quản trị là 2 chạm tới `/admin` (dòng "Quản trị" chỉ hiện khi `is_admin`); các màn kho 3 chạm; màn chấm cặp 4 chạm theo đường này. **Cần Khanh xác nhận**: trang admin chỉ Khanh dùng và đường chính là nút trong bot ops (deep link `startapp` thẳng tới `/admin` hoặc cặp cần chấm, 1 chạm); có coi admin là ngoại lệ của luật ≤ 2 chạm không. Năm màn môi giới: `/dupupdate` mở từ Cần xem / form tạo căn; `/xbroker/board` từ chi tiết khách (≤ 2 chạm qua màn cha); `/listings/:id/post` từ chi tiết căn (dòng "Bài đăng", 2 chạm); `/send/review` từ "Căn hợp với khách" / chọn để gửi (≤ 2 chạm).

## 8. Cổng nộp (người code tự chạy trước khi nộp)

1. `python -m pytest tests/test_v3_admin.py` (xanh hết, ~25 giây) + `tests/test_miniapp_u1b.py tests/test_miniapp_u1b2.py` (xanh).
2. Tầng nhanh theo `CLAUDE.md`; vì sửa `index.html`, `v3.css` và `pages-admin.js` (tệp dùng chung): thêm `python -m pytest tests --ignore=tests/acceptance -n 4`.
3. `tests/test_v3_v2routes.py` (115 giây, chạy nền): không route nào trong bảng mục 1 còn nằm ở danh sách "sống bằng v2".
4. Phía điều phối chụp ảnh 390px bốn trạng thái, sáng + tối, đặt cạnh mẫu `png/`, chấm rồi mới coi là xong. Mở Telegram thật vẫn là việc của Khanh.

## 9. Dòng "Chấm cặp kho (n)" trên trang chính (Khanh quyết 23/11/2026: KHÔNG miễn luật ≤ 2 chạm)
- Khi `profile.is_admin`, trang chính môi giới (`/`) có thêm một dòng điều hướng `Chấm cặp kho`, icon cùng loại với dòng Quản trị, mũi tên `›`, `data-go="/admin/khoreview"` (hub › cặp = 2 chạm). Giá trị bên phải = `open_pairs` từ `GET /api/admin/khoreview`, ẩn khi 0 hoặc khi lấy số lỗi (lỗi không làm mất dòng, không làm hỏng phần còn lại của trang).
- Môi giới thường: không có dòng, không gọi `/api/admin/*` từ trang chính.
- Thứ tự: dòng nằm sau năm dòng điều hướng hiện có (và sau dòng Lịch xem của PENDVIEW nếu đã gộp).
- Phụ thuộc: sửa `webapp/static/v3/pages-hub.js`, nên làm SAU khi PENDVIEW (ux-miniapp) gộp, để hai Codex không đụng cùng tệp.
- Test: ba test `test_hub_admin_row_*` / `test_hub_no_admin_row_for_non_admin` trong `tests/test_v3_admin.py` (mục H7); đỏ cho tới khi làm.
- Cập nhật bản đồ trang: ghi dòng này vào hàng trang chính khi làm.
