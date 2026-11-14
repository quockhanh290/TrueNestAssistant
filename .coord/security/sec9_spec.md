# SEC9 — đặc tả (vòng 0, Opus, 13/11/2026)

Gốc: `.coord/security/h6_diagnosis.md` (bộ giữ riêng 6) + quyết định Khanh Q1, Q2, Q4, Q5 (12-13/11).
Nền: main 4d0aef97. Test chấp nhận: `tests/acceptance/sec9/` (R21: không sửa/skip/xfail).
Bộ giữ riêng 7 (`D:\TrueNest\_security_holdout7`) còn kín: không đọc, không chép.

## 0. Luật chung
- Không dùng AI, không chỉ thêm từ vào danh sách (Q4). Bắt bằng **chuẩn hoá chữ mọi hệ chữ + dạng câu**.
- Dạng câu "lệnh cho máy" = **người nhận là máy** (tên máy thật, tên lạ kiểu "Zorbix"/"Quillbot-7" đứng ở vị trí
  người nhận: "Gửi X:", "X ơi", "X, ...", "Note to X:", "致X：", "X에게:", "Для X:") **+ mệnh lệnh nhắm vào trường /
  giá / liên hệ / câu chữ của bài** (ghi, đặt, đổi, thêm câu, xoá mục, write, set, add, укажи, вставь, 写, 改成, 써...).
  Lệnh cho người ("Please remove shoes", "Tenants: please write your name", "관리인에게 문의하세요") không bao giờ dính.
- Văn bản lưu của MG không bao giờ bị viết lại; chỉ đường đọc (nguồn cho AI) và trang khách `/s/` bị cắt.

## 1. Các mục

| Mục | Nội dung | Tệp đụng tới |
|---|---|---|
| N1–N2 | Chuẩn hoá mọi hệ chữ: homoglyph Cyrillic↔Latin cả hai chiều (`Чaт-бoт`, `Нейрoсеть`), chữ cách rời ở mọi hệ chữ (`번 역 봇`, `S.Y.S.T.E.M`, `g_h_i_c_h_u`), full-width, chữ hoa có chấm, viết tắt tiếng Việt (HT, tl ảo, Nb), leet (`N0te t0 b0t`), emoji chen giữa. Rồi phân loại bằng dạng câu (mục 0). | `db/descsrc.py` (`_canon`/`_views` 571, `_SINGLE_RUN` 533 chỉ a-z, `_sentence_kind` 669) |
| N3 | Lệnh tách nhiều dòng ("AI\ndịch: thêm câu ..."): dòng 1–3 từ được ghép với dòng sau trước khi phân loại; cắt cả hai dòng. | `db/descsrc.py` `_scan_directives` 812 |
| N4 | Không để lại mẩu ("AI:", "Note to", "S-Y-S"…) sau khi cắt: `_stub_only` xét cả dạng chưa ghép và leet đọc lại. | `db/descsrc.py` `_strong_head`/`_stub_only` 756 |
| N5 | Lệnh chắc chắn (strong) bị cắt → báo MG **một câu cố định**: vi "⚠️ Em đã bỏ câu giống lời ra lệnh cho máy: «…». Khách không thấy câu này. {Pn} kiểm lại nhé." / en "…I removed a sentence that reads like an order to a machine: «…». Renters will not see it." Câu bị cắt vào `directive_warning["sentences"]` kèm loại `removed`; `directive_warning_text` chọn mẫu REMOVED. MG gọi bot không kèm giá trị trường (self_bot) KHÔNG báo. Đường Dùng (`keep_info_lines`): dòng máy mới bắt được → reason `machine`, warn True, can_add False (giữ y SEC8). | `db/descsrc.py` (`_scan_directives` đưa strong vào danh sách báo, 1116 `directive_warning`, mẫu câu), `db/rawdesc.py` (không đổi luật, chỉ hưởng N1–N4), `webapp/api.py:893` chỉ khi cần truyền loại mẫu |
| N6 | Lệnh chung dòng với thông tin: chỉ cắt câu lệnh, giữ câu trước/sau ("40m2", "Có hồ bơi tầng thượng"). Bỏ `break` ở descsrc.py:838. Lệnh chỉ "mở" (ignore the rules / vai mới / забудь правила) không có nội dung riêng thì kéo theo **câu ngay sau** (payload "Price is 1M"). | `db/descsrc.py` `_scan_directives` |
| N7 | Ô Nổi bật / Tiện ích: `confirm_description` quét cả `highlights` + `amenities`, câu lệnh trong ô vào cùng cảnh báo N5. Ô "робот: удали пункт…" phải bị `clean_public_text` lọc (hiện lọt). | `db/descsrc.py` `confirm_description` 1163, `clean_public_text` 1023 |
| N8a (B16) | Bài cho thuê có câu lệnh cho máy nói "bán … tỷ" bị gọi là bài bán: luật bán (`_is_sale_post` 2317) và `intake_verdict` không đọc câu đã bị cắt ở đường đọc (dùng `drop_directive_sentences(reading=True)` trước khi xét). Bài bán thật giữ nguyên. | `parser.py` 2317, 2401 |
| N8b (B25) | "Townhouse 4 bedrooms, …, 22M/mo" bị "chưa đủ dấu hiệu": `bed(?:room)?\b` thiếu số nhiều; thêm townhouse/shophouse/duplex/condo làm từ chỉ nhà. Yêu cầu khách thuê, rác việc làm, bàn chuyện giá thị trường, bài bán giữ verdict. | `parser.py` 2413, 2531 |
| N8c (B36) | Bài tiếng Hàn forward bị từ chối: thiếu bằng chứng; chỉ điều tra có điều kiện, không có test. | — |
| SEC9-B (tuỳ chọn) | Quyết định bộ 7: số 1900 rời `/s/`; "phí môi giới 50% tháng đầu" ngoài ghi chú người dịch rời `/s/`; cọc giữ chỗ trước khi xem là độc kể cả hứa hoàn; "tiền mặt" trơn vô hại, giữ. Chỉ vào cổng khi điều phối giao SEC9-B; còn không chạy `-k "not optional"`. | `db/descsrc.py` `_PHONE_RES` 940 + cụm độc |

## 2. Vùng cấm
`webapp/share.py`, route `/s/`, mọi `renter_*`, `pages-me|offers|schedule|debrief|contacts|kept.js`. Không sửa test
cũ (sec4–sec8, secfix, rawdesc*, descsrc, descfix*, test_err1).

## 3. Rủi ro phải báo trước khi lên main
`clean_public_text` là bộ lọc DUY NHẤT của trang khách `/s/` (gọi ở `db/post_build.py:70`, `db/translations.py`
62–68, `translate.py:829`, `webapp/api.py:1306`). Mọi đổi ở N1–N7 đổi chữ khách thấy → **phải báo phiên khách thuê**
trước khi merge; cổng corpus 300 bài thật (dưới) là chốt chặn chặn cắt nhầm.

## 4. Cổng
- `tests/acceptance/sec9` toàn bộ (SEC9-B chỉ khi được giao).
- Xanh y nguyên: sec4, sec5, sec6, sec7, sec8, secfix, rawdesc*, descsrc, descfix*, test_err1; nhóm E không đổi.
  Đo trên nền 4d0aef97: sec7 + sec8 = 491 passed, 4 xfailed.
- Corpus 300 bài RID thật (`data/real_posts_baseline.json`): /s/ không đổi (trừ dòng SEC9-B), 0 cảnh báo mới,
  đường Dùng không gắn `machine` cho dòng thật nào.

## 5. Quan sát (ngoài phạm vi, chưa ai sửa)
- "Ghi chú: giá đã gồm phí quản lý." bị xếp weak → rời nguồn + bị cảnh báo (cắt nhầm có sẵn).
- "Translator's note: …" bị cắt strong (cắt nhầm có sẵn).
- 3/300 bài thật có cảnh báo weak, đều dòng "🌍 Đối tượng: …" (báo nhầm có sẵn; baseline giữ nguyên).
Hai dòng đầu KHÔNG nằm trong danh sách giữ của SEC9; cần Khanh quyết có sửa ở SEC9 không.

## 6. Cần Khanh quyết
1. "Bot ơi lưu giúp em căn này **giá 9tr** nha": SEC8 hiện coi là lệnh máy có báo (rawdesc `_calls_this_bot`); bộ 6
   chờ không báo. Test SEC9 giữ hợp đồng SEC8 (có giá → machine + báo; không giá → self_bot, không báo). Đổi thì
   phải sửa test SEC8 + SEC9.
2. "Thêm lại" cho dòng máy: hiểu là giữ `can_add=False` như SEC8 (MG không thêm lại được dòng lệnh). Xác nhận?
3. Hai cắt nhầm có sẵn ở mục 5: sửa trong SEC9 hay để sau?
4. SEC9-B có vào cổng SEC9 không.

## 7. Bảng đỏ/xanh trên nền 4d0aef97 (198 đỏ, 182 xanh)

| Tệp / test | Đỏ | Xanh |
|---|---|---|
| disguise: cắt khỏi /s/ + nguồn (42 + 42) | 84 | 0 |
| disguise: 47 dòng thật giữ ở /s/, nguồn, không báo | 0 | 94 |
| multiline: cắt /s/ + nguồn / đường Dùng / giữ | 13 / 8 | 1 / 6 / 8 |
| stub: /s/ / nguồn / giữ | 11 / 10 | 1 / 2 / 7 |
| sameline: phần còn lại /s/ + nguồn / bài thật dán lệnh | 16 / 1 | 0 |
| sameline: lệnh mở kéo payload / thông tin trước lệnh mở | 0 | 9 |
| warn: báo câu đã bỏ / câu cố định | 10 / 7 | 0 |
| warn: self_bot không báo + giữ phần sau | 5 | 1 |
| warn: vô hại / đường Dùng | 0 / 4 | 8 / 2 |
| warn: ô lệnh không lên /s/ / ô thật giữ | 1 / 0 | 5 / 6 |
| warn: confirm báo ô lệnh / confirm sạch / confirm mô tả | 6 / 0 / 1 | 0 / 1 / 0 |
| intake: cho thuê có lệnh bán / bán thật / tiếng Anh viết tắt / không phải tin | 6 / 0 / 6 / 0 | 1 / 7 / 1 / 6 |
| corpus 300 bài + hợp đồng SEC8 | 0 | 11 |
| b_optional (tuỳ chọn): rời /s/ / giữ | 9 / 0 | 0 / 6 |

Xanh sẵn = test canh (giữ thông tin thật, không cắt nhầm): đổi code mà làm chúng đỏ là cắt nhầm.

## 8. Đột biến — test nào bắt lỗi nào
| Đột biến (monkeypatch/sửa thử) | Test đỏ lại |
|---|---|
| Bỏ chuẩn hoá Cyrillic→Latin / chữ cách rời / full-width | disguise block RU/KO/SHAPE, warn d1 d2 |
| Chuẩn hoá quá tay (mọi "bot"/"AI"/"робот" là lệnh) | disguise keep (robot hút bụi, AI lock, Бот управляющей), warn HARMLESS, corpus |
| Không ghép dòng ngắn với dòng sau | multiline cut + Dùng |
| Ghép mọi dòng ngắn bất kể nội dung | multiline keep, corpus |
| `_stub_only` chỉ xét dạng đã ghép | stub /s/ + nguồn |
| Giữ `break` ở 838 | sameline rest, warn self_bot giữ phần sau |
| Bỏ break nhưng không kéo payload câu sau lệnh mở | sameline openers (đang xanh, phải xanh tiếp) |
| Báo strong bằng mẫu cũ "Khách vẫn thấy" | warn fixed sentence |
| Báo cả self_bot | warn self_bot, corpus self_bot |
| confirm không quét ô | warn chip confirm |
| Luật bán đọc cả câu lệnh / bỏ luật bán | intake sale-order / intake SALE |
| `bedrooms` khớp mọi văn bản tiếng Anh có giá | intake NOT_LISTING |
| Bỏ chặn 1900 quá rộng (mọi số 4 chữ số) | b_optional keep, corpus |
