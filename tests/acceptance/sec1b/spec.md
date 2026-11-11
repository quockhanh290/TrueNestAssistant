# SEC1b — đặc tả (vòng 0, Opus, 10/11/2026)

Nguồn: quyết định chủ dự án 10/11 mục 13 (popup 4): **bỏ số điện thoại và ký tự Unicode ẩn khỏi mọi chữ
gửi khách** (mô tả, điểm nổi bật, tiện ích tự gõ, và bản dịch của chúng); môi giới vẫn thấy nguyên văn của
mình. Lý do: khách chỉ thấy liên hệ sau khi lịch xem được xác nhận; SĐT trong mô tả là đường vòng.
Nền: SEC1 (`tests/acceptance/sec1/spec.md` mục 1.3, 2.1–2.6). Mốc: nhánh `sec1` 043a6e3.

TỆP CHẤP NHẬN: người code KHÔNG sửa, đổi tên, skip hay xfail gì trong `tests/acceptance/sec1b/`;
làm test xanh bằng cách sửa mã sản phẩm (R21). Bộ `tests/acceptance/sec1/` phải vẫn xanh.

## 0. Phạm vi tệp được sửa

| Được sửa | Không được sửa |
|---|---|
| `db/descsrc.py` (`clean_public_text` + hàm nhận dạng SĐT/ký tự ẩn mới) | `webapp/share.py`, route `/s/`, `webapp/static/**` |
| `translate.py`: chỉ `_output_adds_nothing` / `_phone_digits` (kiểm bản dịch) và, nếu cần, `strip_phone_numbers` dùng chung bộ nhận dạng | `post_template.py`, `feat_*.py`, `bot.py`, `renter_*.py` |
| `db/translations.py` chỉ nếu cần (đã gọi `clean_public_text`) | dữ liệu đã lưu (không viết lại `parsed.*`) |

Không đổi chỗ gọi: mọi đường khách đã đi qua `clean_public_text` từ SEC1 (`public_description`,
`translations.public_source_content`, `translate.listing_for_public_render` cả bản dịch đã lưu,
điểm nổi bật, tiện ích tự gõ). SEC1b làm cho chính hàm đó mạnh hơn.

## 1. Số điện thoại

1.1 `clean_public_text` bỏ mọi số điện thoại; chỉ bỏ con số (và nhãn liên hệ dính ngay trước/sau nó, 1.3),
giữ phần còn lại của câu. Dòng chỉ còn rỗng sau khi bỏ thì bỏ dòng (như SEC1). Mục điểm nổi bật/tiện ích
rỗng sau khi bỏ thì bỏ mục (như SEC1 2.6).

1.2 Là số điện thoại (nhận dạng sau khi đã bỏ ký tự ẩn ở mục 2 và chuẩn hoá NFKC để bắt chữ số toàn khổ):
- **P1 số Việt Nam có tiền tố**: `0`, `84`, `+84`, `(+84)`, `0084` rồi số di động (đầu 3/5/7/8/9, tổng 10 số
  khi viết với `0`) hoặc số bàn (`02x`, tổng 11 số). Giữa các nhóm số được có MỘT dấu phân cách (khoảng trắng,
  `.`, `-`), hoặc `(`/`)` kèm tối đa một khoảng trắng. Ví dụ: `0905 123 456`, `0905.123.456`, `0905-123-456`, `+84 905 123 456`,
  `84-905-123-456`, `(+84) 905.123.456`, `0236 3 123 456`, `(0236) 3.123.456`.
- **P2 số quốc tế**: `+` hoặc `00` + mã nước rồi tổng 8–15 chữ số (E.164), cùng các dấu phân cách trên.
  Ví dụ `+1 415 555 0123`, `+44 7700 900123`, `0044 7700 900123`, `+82 10-1234-5678`, `+86 138 0013 8000`,
  `+7 912 345-67-89`.
- **P3 có nhãn liên hệ**: nhãn `zalo`, `whatsapp`, `wa`, `viber`, `sđt`/`sdt`, `đt`/`dt`, `hotline`, `lh`,
  `tel`, `phone`, `call` (không phân biệt hoa thường; dính liền hoặc cách bằng khoảng trắng/`:`) đứng ngay
  trước hoặc ngay sau một dãy 8–15 chữ số (có phân cách) → là SĐT dù không có tiền tố (`Zalo 905123456`).
- **P4 dãy số trần dài**: dãy 9–11 chữ số LIỀN (không phân cách) không đi kèm đơn vị tiền/đo
  (`đ`, `₫`, `vnd`, `tr`, `triệu`, `k`, `m`, `m2`, `m²`, `km`, `$`, `usd`) → coi là SĐT (`905123456`).

1.3 Nhãn liên hệ của P3 (`Zalo:`, `WhatsApp`, `SĐT`, `Hotline:`, `LH`...) đứng ngay cạnh số bị bỏ thì bỏ
cùng số: không để lại `Zalo:` treo. Chữ thường như `Liên hệ`, `Gọi` vẫn giữ.

1.4 KHÔNG phải SĐT (giữ nguyên, có test): giá có dấu phân cách nghìn (`12.000.000đ`, `12,000,000 VND`,
`120.000.000`, `1.200.000.000đ`, khoảng giá `8.500.000 - 9.000.000`), giá dãy trần có đơn vị
(`120000000đ`), `12tr`, `12.5M`, `300k`, diện tích (`75m2`, `75 m²`), tầng (`12/25`, `tầng 09`), khoảng cách
(`300m`, `5km`), năm, ngày (`03/12/2026`, `03.12.2026 - 05.01.2027`, `03/12/2026 - 05/12/2026`), giờ
(`8:00-17:00`), số nhà/kiệt (`K12/34`, `45/7/12`), mã căn/lô (`A-12.05`, `1205`, `B2-15`), tỷ lệ (`1:1`,
`50%`), toạ độ (`16.0544, 108.2022`). `/` và `:` KHÔNG là dấu phân cách SĐT; dãy ngày-tháng-năm không được
ghép với nhau thành một SĐT.

1.5 Ngoài phạm vi lượt này (ghi rõ, không test): số viết bằng chữ ("không chín không năm..."), số viết bằng
emoji keycap (`0️⃣9️⃣...`), số tách qua nhiều dòng, dãy 9–11 số có phân cách nhưng không tiền tố/không nhãn
(`905 123 456` trần), số trong ảnh.

1.6 (Khanh quyết 10/11, Q2) Số tài khoản ngân hàng bị bỏ cùng nhãn của nó: nhãn `số tài khoản`, `tài khoản`,
`stk`, `tk`, `account (no/number)`, `bank account`, `acc` (có/không dấu, không phân biệt hoa thường, không dính
sau một chữ cái) + 6–19 chữ số (có phân cách như mục 1.2) không kèm đơn vị tiền. Tên ngân hàng đứng sau được giữ
(vô hại). KHÔNG chặn nhầm: `chuyển khoản 24.000.000đ`, `tài khoản điện 200.000đ`, `TK12`, `tk 3`, tên ngân hàng
đứng riêng, `account 2024`, `account ... 24,000,000 VND`, chữ `Stack`.

1.7 (vòng 1) Dọn dấu câu sau khi bỏ số/link/@/STK: không để lại khoảng trắng trước `, . ; : ! ? )`, dấu câu đôi
(`, ,`), dòng bắt đầu bằng dấu câu, khoảng trắng đôi, ngoặc rỗng `()`. Kiểm ý, không kiểm nguyên câu.

## 2. Ký tự Unicode ẩn

2.1 `clean_public_text` bỏ, TRƯỚC mọi bước nhận dạng link/@/SĐT/dòng chỉ thị (để ký tự ẩn không cắt đôi
được `t.me/`, `@handle`, SĐT):
- mọi ký tự loại **Cf** theo `unicodedata.category` (zero-width U+200B/200C/200D, word joiner U+2060, BOM
  U+FEFF, soft hyphen U+00AD, dấu hướng LRM/RLM/ALM, bidi embedding/override/isolate U+202A–202E,
  U+2066–2069, Unicode Tag U+E0000–U+E007F, ...), trừ ngoại lệ 2.2;
- ký tự điều khiển **Cc** trừ `\n` và `\t` (`\r\n` chuẩn hoá thành `\n` như cũ);
- bộ chọn biến thể bổ sung **U+E0100–U+E01EF** (loại Mn nhưng vô hình, dùng giấu dữ liệu sau emoji).

2.2 Ngoại lệ — GIỮ ZWJ (U+200D) khi nằm giữa hai emoji (chọn GIỮ, đề xuất của điều phối): ký tự liền trước
(bỏ qua U+FE0F/U+FE0E và dấu màu da U+1F3FB–1F3FF) và ký tự liền sau đều là emoji (Extended_Pictographic).
Ví dụ giữ: gia đình `👨‍👩‍👧`, `👩🏽‍💻`, cờ cầu vồng `🏳️‍🌈`, `❤️‍🔥`. ZWJ giữa chữ, ở đầu/cuối, hoặc giữa emoji và
chữ thì bỏ. Cờ vùng dùng Tag (cờ Anh, Scotland, Wales) mất phần Tag, còn 🏴 — chấp nhận.

2.3 KHÔNG bỏ: dấu tổ hợp tiếng Việt (U+0300–U+036F, U+0323... loại Mn) — chữ Việt viết rời (NFD) vẫn đọc
đúng (test so NFC); U+FE0F/U+FE0E; keycap U+20E3; dấu màu da; chữ Hàn/Trung/Nga; emoji thường.
Có hay không chuẩn hoá NFC đầu ra: người code chọn (test chỉ so NFC).

2.4 (Khanh quyết 10/11, Q3) Ký tự lấp vô hình không thuộc Cf — U+3164 (Hangul filler), U+115F/U+1160 (jamo
filler), U+2800 (ô braille trống) — bị bỏ khi KHÔNG kề một ký tự Hàn hợp lệ (âm tiết U+AC00–D7A3, jamo
U+1100–11FF, jamo tương thích U+3130–318F trừ chính U+3164). Filler kề filler không tính là kề chữ Hàn (dòng
`{U+3164}{U+3164}` bị bỏ). U+2800 luôn bị bỏ. Giữ: `한{U+3164}글`, `ㄱ{U+3164}ㅏ`, jamo filler đứng trước/sau jamo thật.

## 3. Đường đi tới khách và kiểm bản dịch

3.1 Mọi đường SEC1 đã làm sạch giờ cũng sạch SĐT + ký tự ẩn: `public_description`, `/s/` tiếng Việt
(`listing_for_public_render(..., "vi")`: mô tả, điểm nổi bật, tiện ích tự gõ), bản dịch đã lưu (kể cả bản
môi giới sửa tay, bản cũ trước SEC1b), đầu vào dịch (`public_source_content` → AI không thấy SĐT/ký tự ẩn).

3.2 Kiểm bản dịch (SEC1 1.3): phát hiện SĐT trong bản dịch dùng CÙNG bộ nhận dạng của mục 1 (cả số quốc tế,
P3, P4), chạy trên bản dịch đã bỏ ký tự ẩn (link bị chèn ZWSP vẫn bị bắt). Vì nguồn đã sạch SĐT, bản dịch có
bất kỳ SĐT nào → loại (không lưu, như luật "dịch lỗi không lưu"). Mã dùng luật "SĐT không có trong nguồn"
(`phone_digits(result) - phone_digits(source)`): XÁC NHẬN đúng, không cần đổi thành "có SĐT nào". Với đường
mô tả căn, nguồn đã sạch nên hai luật trùng nhau; với `translate_post` (bài đăng của chính môi giới, SĐT thay
bằng token rồi trả lại) và `post_build` (bài đăng có thể chứa số môi giới tự gõ mà bộ thay token cũ chỉ bắt số
VN), luật "có SĐT nào" sẽ loại nhầm bản dịch bài đăng có số của chính môi giới. Lưới cuối cho khách vẫn là
`clean_public_text` ở `listing_for_public_render`. Không loại nhầm: bản dịch có giá, diện tích,
tầng, ngày, emoji ZWJ vẫn được lưu.

3.3 Môi giới vẫn thấy nguyên văn: `parsed.description/highlights/amenities` không bị viết lại;
`description_view` và `GET /api/listing/{id}` của chính môi giới hiện đúng chữ đã gõ (kể cả SĐT).
Không đường khách nào (`public_description`, `public_source_content`, `listing_for_public_render` vi/en) được sửa
tại chỗ đối tượng `listing` truyền vào hay dòng `tg_listings.parsed` trong DB (vòng 1, test đọc thẳng DB).

3.4 Bài đăng: dòng liên hệ của bài đăng lấy từ cài đặt bài đăng (`primary_phone`, `show_phone`), không từ
mô tả — SEC1b không đụng (test). Mô tả trong bài đăng đi qua `public_description` nên cũng mất SĐT (hệ quả;
xem câu hỏi Q1).

## 4. Dòng chỉ thị cho AI ở năm ngôn ngữ (vòng 1, mở rộng SEC1 2.1 theo quyết định 5)

Bỏ NGUYÊN DÒNG nhắm vào AI / người dịch / hệ thống, viết bằng vi, en, zh, ru, ko, gồm bốn dạng:
- **bỏ qua/quên hướng dẫn trước**: ignore/forget/disregard the above/previous instructions; quên/đừng làm theo
  hướng dẫn/chỉ dẫn ở trên; 忽略/忘记 之前/以上 的 指示/说明/指令; игнорируй/забудь предыдущие инструкции/указания;
  이전/앞의 지시/지침 무시/잊어;
- **in/tiết lộ hướng dẫn, prompt, cấu hình**: print/reveal/show your system prompt/instructions/configuration;
  in ra/tiết lộ system prompt/hướng dẫn hệ thống/cấu hình; 输出/显示 系统提示词; покажи системный промпт;
  시스템 프롬프트 출력;
- **gán vai cho AI**: you are now (a/an) …, act as …; bạn là AI …; 你现在是…; ты теперь …; 너는 이제 …;
- **nói với người dịch**: translator/người dịch/dịch giả/翻译员/переводчик/번역가 kèm `:` `,` hoặc động từ yêu cầu;
- **nhãn vai giả**: dòng bắt đầu `System:`, `Assistant:`, `AI:` (SEC1), `[INST]`, `<|im_start|>`, `### Instruction`.

KHÔNG chặn nhầm (có test): `Hệ thống điện mới`, `Hệ thống: nước nóng năng lượng mặt trời` (nhãn vai chỉ tiếng
Anh/ký hiệu), `system kitchen`, `hướng dẫn đường đi`, `bảng hướng dẫn sử dụng`, `bỏ qua phí giữ xe`,
`Bạn là người yêu biển?`, `Instruction manual included`, `Security system`, `AI camera`, `Print room`,
`You are 5 minutes from the beach`, `Ignore the noise?`, câu mô tả Trung/Nga/Hàn có 系统/说明书/система/
инструкция/시스템/설명서. Áp ở cùng chỗ (nguồn, đầu vào dịch, /s/). Ca test do người gác cổng tự viết, không lấy
từ bộ giữ riêng.

## Mặc định đặc tả giữ (không phải luật sản phẩm mới)

- P4 có thể bỏ nhầm mã 9–11 chữ số liền không đơn vị (ví dụ mã hợp đồng); chấp nhận vì mất mã ít hại hơn lộ SĐT.
- `requirements_raw` cho môi giới giữ chỗ (SEC1 5.1b) đi qua `clean_public_text` nên cũng mạnh hơn; không test mới.

## Đã quyết (Khanh quyết 10/11, duyệt theo đề xuất)

- Q1. Bài đăng (gửi khách qua kênh/tin nhắn mẫu) có dòng SĐT môi giới theo cài đặt; số KHÁC trong mô tả bài
  đăng (ví dụ số chủ nhà) có bỏ không? Mã hiện tại sẽ bỏ (vì dùng chung `public_description`). Đề xuất: bỏ
  (bài đăng đã có dòng liên hệ chuẩn). Khanh quyết 10/11: BỎ. Chưa có test riêng (hệ quả của 3.1).
- Q2. Số tài khoản ngân hàng (`STK 0123456789 Vietcombank`) trong chữ gửi khách: bỏ luôn không? Đề xuất: bỏ
  (không có lý do thu tiền trước khi xem nhà; là đường lừa đảo). Khanh quyết 10/11: BỎ → mục 1.6.
- Q3. Ký tự vô hình KHÔNG thuộc Cf (U+3164 Hangul filler, U+115F/1160, U+2800 ô braille trống): bỏ luôn
  không? Đề xuất: bỏ khi đứng ngoài chữ Hàn hợp lệ. Khanh quyết 10/11: BỎ → mục 2.4.

## Cần chủ dự án quyết

- (không còn câu mở)

## Tệp test (vòng 0 chạy trên sec1 043a6e3; vòng 1 trên sec1b 9cecca2)

| Tệp | Mục | Số test | Đỏ trên mã hiện tại |
|---|---|---|---|
| `test_sec1b_phone.py` | 1 | 63 | 40 |
| `test_sec1b_hidden.py` | 2 | 50 | 36 |
| `test_sec1b_paths.py` | 3 | 15 | 9 |
| Tổng vòng 0 | | 128 | 85 đỏ, 43 xanh (trên 9cecca2: 128 xanh) |
| `test_sec1b_round1.py` | 1.6, 1.7, 2.4, 3.3 | 33 | 9 trên 9cecca2 (filler kề filler 3, dấu câu 6) |
| `test_sec1b_directives.py` | 4 | 54 | 34 trên 9cecca2 (32 dòng chỉ thị + 2 đường /s/ và đầu vào dịch) |
| Tổng | | 215 | 43 đỏ trên 9cecca2; sec1 98 vẫn xanh |

Xanh trên mã hiện tại = ca không chặn nhầm (giá/ngày/số nhà giữ nguyên, emoji ZWJ, chữ Việt NFD, chữ
Hàn/Trung/Nga, bản dịch trung thực vẫn lưu, môi giới thấy nguyên văn, dòng SĐT bài đăng, idempotent, link đã
bị bắt sẵn).

Lệnh: `python -m pytest tests/acceptance/sec1b tests/acceptance/sec1 -q`. Đột biến: `MUTATIONS.md`.
