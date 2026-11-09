# SLANG — trang /s/ hiện đúng một ngôn ngữ (đặc tả vòng 0, Opus, 08/11/2026)

Test chấp nhận: `tests/acceptance/slang/` (luật R21: Codex không sửa, không đổi tên, không bỏ xfail
bằng tay — làm cho test xanh bằng code sản phẩm; xfail strict tự lật thành lỗi khi đã xanh, lúc đó
cổng gỡ dấu xfail). Danh sách đột biến: `tests/acceptance/slang/MUTATIONS.md`.

## 0. Vấn đề và số đo (main a7eb968)

Trang chia sẻ căn cho khách `/s/<token>` ở en/ko/zh/ru còn lẫn tiếng Việt và tiếng Anh. Đo bằng cách
dựng 6 trạng thái × 5 ngôn ngữ, tách chữ khách đọc được: **297 chuỗi lọt**.

| Nhóm | Là gì | Ví dụ thật |
|---|---|---|
| A | chữ viết cứng trong share.py / market.py / listing_labels / db.matching (≈ 50 mỗi ngôn ngữ) | alt "Ảnh 1 của …", "Đông Nam", "Hồ bơi", "Cơ bản", "Không nuôi", "Nhà phố", "Phòng trọ", "Giá nhà nước", "3.500 đ/kWh", "Giá hợp lý — thấp hơn 5% so với trung bình khu vực", "Dựa trên 10 tin…", aria-label "Language", "Compare 4 homes" trên trang ko, "为anh/chị精选…" |
| B | 16 khoá `share_text` của ko/zh/ru chép nguyên bản en | "Home 1/4", "12,5 million", "2 BR", "Fully furnished", "Pets allowed", "2 month", "Sơn Trà, Da Nang", "Homes for Lan" |
| C | thay chuỗi nửa vời | "⚠️ 확인되지 않음 còn trống." (chỉ "Chưa xác nhận" được thay) |
| D | chữ môi giới nhập: mô tả + điểm nổi bật | "Căn hộ sáng, gần biển. (자동 번역을 사용할 수 없습니다.)", "Gần biển" |

Cơ chế gốc: `webapp/share.py` dựng cả trang bằng tiếng Việt rồi `_translate_fixed` thay từng chuỗi
theo bảng `share_text.TEXT` (share.py ~61-87, gọi ở `_page`). Chữ nào không nằm trong bảng, hoặc nằm
trong bảng nhưng bị ghép với chữ khác (ví dụ "Chưa xác nhận" + " còn trống."), thì lọt.

## 1. Luật (chủ dự án quyết 08/11/2026)

### D1 — dựng thẳng theo ngôn ngữ trang
1. Mọi chữ khách đọc được trên /s/ (chữ hiển thị, `alt`, `aria-label`, `placeholder`, `title`,
   `data-m-*`, tiêu đề trang, `message` trong JSON trả về sau POST đặt lịch / báo tin) được chọn theo
   `lang` ngay lúc ghép HTML. **Bỏ bước thay chuỗi sau** (`_translate_fixed` không còn là đường dịch).
2. Giá trị mã (tiện ích, hướng nhìn, thú cưng, loại nhà, hướng ban công, đơn vị điện…) lấy nhãn theo
   `lang` từ `listing_codes.CODE_TABLE` (qua `listing_labels` có tham số `lang`; bảng đã có ko/zh/ru).
   Nội thất dạng ngắn (`FURNISHING_SHORT_VI`) giữ nguyên cho vi; ngôn ngữ khác lấy nhãn theo `lang`.
3. Dịch đủ 16 khoá ko/zh/ru đang chép en: `listing_prefix, listing_for, bedroom_unit, bedroom_short,
   month_word, million, photo_word, compare_data, from_word, furnished_full, pets_allowed, city, rent,
   home_rental, send_failed_plain, report_failed_plain`.
4. Thêm khoá (5 ngôn ngữ) cho: hướng ban công (nếu không dùng CODE_TABLE), loại nhà (nhà phố, phòng
   trọ, villa, studio, căn hộ — nếu không dùng CODE_TABLE), "Giá nhà nước", ký hiệu tiền theo ngôn ngữ
   (vi giữ "đ"; ngôn ngữ khác không được dùng "đ" — "₫" hoặc "VND" đều được), nhãn giá thị trường
   (Rất tốt/Tốt/Hợp lý/Cao/Rất cao) + câu so với trung bình + câu "dựa trên N tin cùng khu vực",
   "Chưa đủ dữ liệu thị trường", aria-label của thanh ngôn ngữ, câu cảnh báo "chưa xác nhận còn trống"
   cả câu (không ghép), nút "So sánh N căn" (khoá `compare_n` đã có), alt ảnh (khoá `image` đã có),
   "Căn n/N".
5. Đại từ khách: tiếng Việt "anh/chị/bạn" chỉ dùng cho trang vi. zh/ru không chèn đại từ tiếng Việt
   (bỏ `{client_pronoun}` khỏi mẫu zh/ru hoặc thay bằng từ của ngôn ngữ đó).
6. Tên riêng là hợp lệ, không dịch: tên môi giới, tên toà nhà, tên khu/phường (Sơn Trà, Hải Châu,
   Ngũ Hành Sơn, Mân Thái…), tên khách, TrueNest, Zalo, tên ngôn ngữ trên thanh chọn (Tiếng Việt,
   English, 한국어, 中文, Русский). Số, m², kWh, m³ hợp lệ.
7. **Bản vi giữ nguyên chữ như main.** Ngoại lệ duy nhất cho phép: aria-label "Language" của trang
   vi (test không ghim; nếu đổi thành "Ngôn ngữ" phải ghi lý do trong commit).

### D2 — mô tả + điểm nổi bật + tiện ích tự gõ: GỬI NGAY, DỊCH NỀN bắt đầu lúc gửi (chủ dự án quyết 08/11, vòng 0b)
1. Điểm cắm: `db/send_rules.prepare_send` (bot `feat_sendclient.py` và mini app `webapp/api.py`
   cùng gọi hàm này → bot = web). Khi `lang` hiệu lực ≠ vi, hàm **không chờ AI**: xếp lịch dịch nền
   ngay lúc gửi (không đợi khách mở) cho từng căn còn thiếu bản dịch (hoặc bản dịch cũ theo hash
   nguồn), rồi trả về. Test: AI giả chậm 2 giây mỗi lượt → gửi vẫn trả về < 1 giây; chạy hết các
   luồng nền mà lần gửi khởi động thì bản dịch đã lưu trước lần mở đầu tiên. Khách mở trước khi dịch
   xong thấy bản Việt + ghi chú như hiện tại; mở lại sau khi xong thấy bản dịch. Cũng áp dụng khi
   dùng lại trang cũ với ngôn ngữ mới (`existing_token` + `set_share_page_lang`). Luồng nền dùng
   `threading` (như `schedule_listing_translation`) để test chờ được bằng join.
1b. **Tiện ích môi giới tự gõ** (ngoài danh mục `listing_codes`, ví dụ "Sân vườn riêng"): dịch CÙNG
   điểm nổi bật trong cùng một lượt gọi AI, lưu lại; trang hiện bản đã lưu. Sau khi dịch xong trang
   không còn chữ Việt ngoài tên riêng (test quét lọt không miễn chữ môi giới).
1c. **Số đo ở cổng (không phải test):** thời gian từ lúc gửi tới khi bản dịch đã lưu trong DB, AI
   thật, link 1 căn và 5 căn; ghi vào báo cáo cổng.
2. Dùng lại hàm có sẵn trên main (descsrc đã lên main, a7eb968), không viết đường dịch mới:
   - mô tả: `translate.translate_listing(listing_id, lang)` — nguồn luôn là
     `db/translations.public_source_text` = `db/descsrc.public_description` (chỉ mô tả môi giới đã
     xác nhận; chưa xác nhận → rỗng → không dịch, không hiện; luật DESCSRC 08/11).
   - điểm nổi bật: descsrc không đụng, **SLANG tự lo**: dịch bằng cùng hàm AI bên dưới
     (`translate._anthropic` qua `_call_provider`), lưu theo (căn, ngôn ngữ, hash nguồn). Nơi lưu do
     người làm chọn (bảng `listing_translations` với khoá phân biệt, hoặc bảng mới trong `db/`);
     dịch lại khi điểm nổi bật đổi.
   - được gom mô tả + điểm nổi bật vào một lượt gọi AI, miễn văn bản gửi đi là chữ thường (không
     mã hoá \\uXXXX) và mỗi đoạn nguồn chỉ được gửi **một lần** cho mỗi căn × ngôn ngữ.
3. Trang /s/ (`translate.listing_for_public_render`) hiện bản đã lưu cho cả mô tả và điểm nổi bật.
   Việc xếp lịch dịch nền lúc khách mở trang (đường cũ) vẫn giữ làm lưới an toàn.
4. Dịch lỗi (AI trả None / lỗi mạng): **không lưu gì**; trang hiện bản gốc kèm ghi chú
   `FALLBACK_LABELS[lang]` như hiện tại (quyết định 30/10 "dịch lỗi không lưu"); điểm nổi bật hiện
   bản gốc. Lần tạo link sau (hết thời gian nghỉ 1 giờ trong bộ nhớ) dịch lại.
5. lang = vi: không gọi AI.
6. Điểm cắm cụ thể đã chốt theo main a7eb968 (descsrc đã lên main): test giả lập ở mức
   `translate._anthropic`; không ghim tên hàm nội bộ mới nào.

### Ghi chú
- Đã quyết 08/11 (vòng 0b): gửi không chờ AI (thay bản 0 "dịch xong trước khi trả về"); tiện ích tự
  gõ dịch cùng điểm nổi bật.
- Trường `error_vi` trong JSON POST là trường tương thích tiếng Việt, khách không thấy (trang dùng
  `message`); test ghim rằng script trang ngoại ngữ không đọc `error_vi`.

## 2. Tệp được chạm (dự kiến)

| Tệp | Việc |
|---|---|
| `webapp/share.py` | dựng theo `lang`; bỏ `_translate_fixed` khỏi đường dựng; truyền `lang` cho listing_labels, nhãn loại nhà/hướng/tiền/giá thị trường/cảnh báo/alt/aria/"So sánh N căn"/"Căn n/N" |
| `webapp/share_text.py` | dịch 16 khoá B; thêm khoá mục D1.4; đại từ zh/ru |
| `market.py` | nhãn và câu so giá nhận `lang` (hoặc trả mã để share.py tra khoá); bản vi giữ nguyên chữ |
| `listing_labels.py` | nhận `lang` (đã có ở hầu hết hàm; nội thất ngắn theo `lang` cho ngôn ngữ khác vi) |
| `db/matching.py` | chỉ câu cảnh báo "chưa xác nhận còn trống" (hoặc để share.py dùng khoá riêng) |
| `db/send_rules.py` | gọi dịch đồng bộ trong `prepare_send` khi lang ≠ vi (D2.1) |
| `translate.py`, `db/translations.py` | chỉ phần điểm nổi bật + trả bản đã lưu cho trang; không đổi luật mô tả của DESCSRC |

Không chạm: `db/descsrc.py`, bố cục/markup /s/ (lượt khác đang đổi: trang phẳng, 4 ô thông số),
CSS, bot message templates.

## 3. Ca biên
- Trạng thái: danh sách nhiều căn (có căn chưa xác nhận còn trống, căn có ngày trống, studio), một căn
  (form đặt lịch + báo tin), căn đã thuê (thẻ trạng thái), link hết hạn / bị huỷ (410), link không có
  (404), mọi căn đã gỡ (410), bảng so sánh, giá thị trường đủ và không đủ dữ liệu, nhà phố / phòng trọ
  / villa, điện "giá nhà nước", trang tạo kèm khách (tiêu đề "Căn cho {tên}" + đại từ).
- POST: thành công, trùng, thiếu tên, SĐT sai, buổi sai, ngoài 7 ngày, quá gần, ngày đã qua, ngày
  không tồn tại, căn đã gỡ, token sai, báo tin đúng / lý do trống / căn lạ — `message` theo ngôn ngữ.
- `?lang=` trên URL đè ngôn ngữ đã lưu của link (giữ như main).
- Mô tả chưa xác nhận: không gửi AI, không hiện.
- Gửi lại link cũ ở ngôn ngữ mới: dịch cho ngôn ngữ mới.
- Lần gửi thứ hai cùng ngôn ngữ (kể cả sau khi khởi động lại tiến trình): không gọi AI.

## 4. Test và cách đo (tests/acceptance/slang/)
- "Lọt" = chuỗi khách đọc có chữ cái tiếng Việt, hoặc (ko/zh/ru) có từ Latin ≥ 3 chữ cái / "BR",
  sau khi bỏ tên riêng mục D1.6. Không ghim câu chữ bản dịch (G10); 16 khoá B chỉ kiểm "khác bản en".
- Chống đi tắt: trang ngoại ngữ phải có ≥ 90% số chuỗi của trang vi cùng trạng thái, và dòng giá thị
  trường còn giữ "5%", "11%", "10" (không được xoá chữ cho hết lọt).
- Đối chứng vi: danh sách chữ vi đo trên main (hướng, tiện ích, nhãn giá, câu so giá, "đ/kWh",
  "triệu", "Căn 1/4", "So sánh 4 căn", cảnh báo…) phải còn nguyên.
- AI giả: thay `translate._anthropic`, đếm số lượt gọi chứa từng đoạn nguồn; không mạng.
- Đỏ hiện tại: 34 test xfail strict "SLANG" (AssertionError); xanh sẵn 40 test canh giữ.
