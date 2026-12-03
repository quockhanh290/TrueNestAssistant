# Mini app môi giới v3 tiếng Anh — cơ chế và kế hoạch (BROKER-EN, 03/12/2026)

Nhánh `claude/broker-app-v3-english-1088f0`. Làm riêng, không chặn việc mời môi giới (Khanh 03/12).

## Quyết định của Khanh (03/12)
1. Mặc định tiếng Việt. Môi giới tự đổi sang English ở Cài đặt (nhóm "Ngôn ngữ · Language"). Lựa chọn lưu ở khoá `tn3.lang`, đồng bộ CloudStorage như bộ màu. Không tự theo `language_code` của Telegram.
2. Lượt 1 chỉ làm các màn landing đang chụp, cộng Cài đặt và phần khung dùng chung. Màn quản trị không dịch.
3. Tin bot Telegram gửi môi giới: để lượt khác.
4. Câu chữ duyệt bằng bảng vi→en trước (`docs/design/broker-en-table-2026-12-03.md`, sinh bằng `python tools/broker_en_table.py`), rồi tới ảnh 390px en sáng/tối, gửi từng ảnh riêng.
5. Chữ khoá bằng chính câu tiếng Việt gốc, không đặt mã.

## Cơ chế
- **Bảng nguồn duy nhất:** `webapp/broker_text.py`, biến `EN = {câu Việt: câu Anh}`. Chỗ trống viết dạng `{ten}`, câu Anh phải giữ đúng các chỗ trống đó (có test kiểm).
- **Bản sinh cho app:** `python tools/gen_broker_i18n.py` sinh `webapp/static/v3/i18n-en.js` (`window.TrueNestI18nEN`). Không sửa tay; có test kiểm hai bản khớp nhau. Tệp này nạp ngay trước `ui2.js` và nằm trong `BROKER_ONLY`, nên màn khách thuê không nạp → luôn tiếng Việt như cũ.
- **Hàm dịch:** `UI.T(câuViệt, {chỗ: giá trị})` trong `v2/ui2.js`.
  - Ngôn ngữ chốt lúc nạp trang: `tn3.lang === 'en'` và bảng đã nạp thì là `en`, còn lại `vi`.
  - Câu không có trong bảng thì giữ nguyên tiếng Việt.
  - `addressText` dịch câu trước, và ở tiếng Anh thì `__ADDRESS__` đổi thành "you".
  - `error_vi` máy chủ gửi về cũng tra cùng bảng (`errorText`), nên câu lỗi của máy chủ chỉ cần thêm vào `EN`, không phải sửa máy chủ.
- **Đổi ngôn ngữ:** `TrueNestTheme.choose('lang', code)` ghi `tn3.lang` rồi gọi `TrueNestPlatform.reloadPage()`. Khi CloudStorage kéo về một giá trị khác lúc mở app, `theme.js` cũng tải lại trang. Chỉ tải lại khi bảng đã nạp, nên không có vòng tải lại vô hạn.
- **Bọc chữ trong trang:**
  - Mỗi tệp trang khai báo `T = UI.T`.
  - Chuỗi chữ thuần: `'Lưu'` → `T('Lưu')`.
  - Chuỗi nằm trong HTML: tách ra, `'<b>Lưu</b>'` → `'<b>' + esc(T('Lưu')) + '</b>'`.
  - Chuỗi ghép: `'Chào ' + esc(n)` → `esc(T('Chào {name}', { name: n }))`.
  - **Không bọc** chuỗi đem đi so sánh với dữ liệu (`=== 'Còn trống'`), khoá object, hay regex.
  - Tên/mô tả cần đọc từ mã nguồn (như tên bộ màu trong `theme.js`) thì giữ chuỗi Việt nguyên chữ, dịch lúc vẽ.
- **Định dạng ngày/giá** (`fmtDay`, `fmtPrice` "12,5tr", thứ trong tuần...): làm khi màn trong phạm vi cần. Trong `ui2.js` đã có sẵn `enDay`/`enStamp` của bên khách để dùng lại.

## Cổng kiểm — `tests/test_broker_en_03_12.py`
- Dựng màn thật trong node bằng bộ dựng của `test_v3_n1.py`, với `tn3.lang=en`, chạy đủ 4 chế độ: `delay` (đang tải), `network` (lỗi mạng), `401` (hết phiên), `data`. Khẳng định chữ hiện ra (chữ trong thẻ + aria-label/placeholder/title/alt) không còn ký tự tiếng Việt. Dữ liệu giả viết không dấu.
- Phá thử: monkeypatch bỏ một câu khỏi `EN` → màn phải lộ chữ Việt.
- Kèm: mặc định không chọn thì vẫn tiếng Việt; không có bảng (màn khách) thì vẫn tiếng Việt; bấm `data-lang="en"` thì ghi `tn3.lang`.
- Thêm màn mới vào phạm vi: thêm route vào `SCREENS` (và `ASCII_REPLIES` cho dữ liệu), cho test đỏ, rồi bọc chữ và thêm câu vào `EN` tới khi xanh.

## Trạng thái các nhóm
| Nhóm | Màn | Tệp | Chuỗi (mức sàn) | Trạng thái |
|---|---|---|---|---|
| 1 | Khung chung + Cài đặt | ui2, ui3, theme, pages-settings (`/settings`) | 51 câu | xong code + test, chờ Khanh duyệt bảng |
| 2 | Dashboard + trang chính | pages-hub (`/dashboard`, `/`) | ~66 | chưa |
| 3 | Quản lý căn, chi tiết căn, xác nhận còn trống, tin trùng | pages-listings, pages-dupupdate | ~254 | chưa |
| 4 | Quản lý khách, chi tiết khách, gửi căn (chọn khách → xem lại → đã gửi) | pages-clients, pages-matches, pages-post3 | ~161 | chưa |
| 5 | Buổi xem, Ghi deal | pages-viewings, pages-viewing-outcome, pages-forms-more (`/deals/new`) | ~168 | chưa |
| 6 | Liên môi giới | pages-xboard, pages-xbroker | ~151 | chưa |
| — | Dùng chung còn lại (form, ngày, giá) | ui2, forms.js, forms3, ui3 | ~330 | làm dần theo màn khi test báo |

Đếm bằng script trên chuỗi có dấu nên là mức sàn: một chuỗi có thể chứa nhiều câu, và chữ không dấu không được đếm. Chưa đo nhãn do db/core dựng rồi gửi về app (trạng thái, tiêu đề Hôm nay...): test sẽ lộ ra khi dựng màn với dữ liệu thật.

## Bước sau khi xong lượt 1 (chỉ làm khi Khanh giao)
Chụp lại ảnh en cho landing (`ui/mock-landing-2026-11-29/v8/real_*.py` + `build_all.py`), bỏ dòng "English is coming soon", đăng lại đúng link artifact `https://claude.ai/artifact/PEAPcouJAbfEUazAoeEzt5`.
