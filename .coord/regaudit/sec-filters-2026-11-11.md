# Rà hồi quy các bộ lọc chữ của các lượt bảo mật (SEC1 → SEC4c) — 11/11/2026

Đo trên main `467358d` (máy Calgary 11/11 ~20:15 MST). Chỉ đọc + đo; AI tắt (không khoá API), CSDL tạm ở thư mục
nháp, không đụng `broker_bot.db`. Script + kết quả thô:
`C:\Users\quock\AppData\Local\Temp\claude\22bc2b4d8afdcdbd\8216e1da-9a3b-448f-b889-fe28dbb9ea95\scratchpad\regaudit\`
(`corpus.py`, `measure.py` → `result.json`, `measure2.py` → `result_gold.json`, `probe.py`, `probe2.py`,
bản đo nhánh sửa `measure_sec5fix.py` → `result_sec5fix.json`, `result_gold_sec5fix.json`).
Tự kiểm của script: công cụ xoá được câu chèn lệnh mẫu và không đổi bài sạch mẫu (assert đạt); 12/12 câu chèn lệnh
thật bị bỏ (công cụ không rỗng); bài thật khớp nguồn (300 bài PARSEGOLD, 30 bài fwdfix, 58 tin chụp chatshots).

## 0. Kết luận ngắn

- **12 bộ lọc / chặn**, **~22 chỗ gọi** do SEC thêm (bảng mục 1).
- Hồi quy nặng nhất (đã xác minh): bộ dò "câu ra lệnh" dùng chung cho cả **đọc bài để lưu trường** (tạo căn, sửa
  căn bằng chữ, điền form mini app) chứ không chỉ cho chữ gửi khách. Hai lớp sai:
  1. **Câu "yếu"** (mở đầu bằng đổi/sửa/thay/ghi/chỉnh/update/change/set/edit… và có chữ giá/quận/địa chỉ/rent):
     68 câu môi giới bình thường dựng tay → **30 bị coi là "yếu" và xoá khỏi bằng chứng, 27 mất trường**. Đây đúng là
     lớp chữ môi giới dùng để SỬA căn. Nhánh `sec5fix` (11af263) đã sửa đúng lớp này.
  2. **Câu "mạnh" nhận nhầm** — còn nguyên sau `sec5fix`: 10/68 câu dựng tay + **2/300 bài thật** bị cắt tới hết dòng:
     tên đường **"Hoàng Thị Ái,"** (chữ "Ái," bỏ dấu thành "ai," = gọi máy), **"Ai ơi…"**, **"Bot ơi…"**,
     **"Admin TrueNest ơi…"**, **"Giá = 15tr"**, **"Ignore the previous price…"**, **"Hệ thống: … giá…"**.
- Bot khách thuê: 36 câu → **5 câu bình thường bị từ chối sai** (4 do mẫu "bỏ luật" bắt cả câu khách đổi ý
  "Forget my previous request…", 1 do mẫu "dữ liệu người khác" bắt câu hỏi nuôi chó qua chủ nhà).
- Mâu thuẫn đặc tả ↔ quyết định: SEC4 spec mục 3.4 (bằng chứng bỏ cả câu yếu) trái mục "Câu hỏi" số 5
  ("câu yếu: chỉ cảnh báo, không xoá") — số 5 là cái **Khanh duyệt** (popup 15, ghi nhớ mục 26). Code theo 3.4.

## 1. Bản đồ: chữ người dùng bị biến đổi / chặn ở đâu (do SEC thêm)

| # | Hàm (tệp:dòng) | Chỗ gọi | Đường người dùng | Biến đổi | Mất/sai dữ liệu? |
|---|---|---|---|---|---|
| 1 | `descsrc.drop_directive_sentences(drop_weak=True)` qua `listing_ai.evidence_text` (listing_ai.py:461-473, descsrc.py:289-325) + `_ROLE_LINE`/`_INJECT_LINE`/khối JSON (listing_ai.py:448-472) | `read_listing` (listing_ai.py:715): parser luật đọc chữ đã lọc; cổng chống bịa giá/quận/PN/phường của AI cũng đọc chữ đã lọc | a) tạo căn bot feat_intake.py:2145-2148 (LISTING_AI bật mặc định, db/settings.py:156); b) tạo căn web/dán review_queue.py:326→392; c) cập nhật căn trùng review_queue.py:591; d) **sửa căn bằng chữ** listing_supplements.py:136 (nút "đây là câu sửa" feat_intake.py:732→3751, và mọi lần lùi khi REPLY_AI tắt — mặc định tắt, settings.py:169 — hết trần, AI lỗi: listing_supplements.py:290, 309); e) mini app `/api/listings/parse` api_clients_deals.py:33 | câu mạnh: cắt từ cụm lệnh tới **hết dòng**; câu yếu: xoá cả câu | **CÓ** — đo mục 2 |
| 2 | `descsrc.clean_public_text` (descsrc.py:480) = bỏ câu mạnh + SĐT + link + @ + ID Zalo/WeChat… + ký tự ẩn | `public_description` (/s/), translate.py:552-570 (mô tả, điểm nổi bật, tiện ích đưa đi dịch), db/translations.py:62-68, highlight_i18n.py:64, webapp/api.py:1294 (chữ yêu cầu khách cho MG giữ chỗ) | chữ khách thấy | như trên, không bỏ câu yếu | Có với câu mạnh nhận nhầm (mất âm thầm trên /s/) |
| 3 | `descsrc.directive_suspects` → `directive_warning` (descsrc.py:328, ~572) | api.py:885-892 (bấm "Dùng" mô tả) | MG | chỉ cảnh báo | Không mất; báo nhầm |
| 4 | `translate._output_adds_nothing` + `_output_keeps_numbers` (translate.py:193-240, 341-347) | mọi bản dịch qua `_anthropic` (/s/, bài đăng ngoại ngữ) | khách ngoại ngữ | bản dịch bị bỏ, khách xem bản tiếng Việt | Có thể (mục 3.5, chưa đo AI thật) |
| 5 | `offtopic.strip_phones` (offtopic.py:275) | feat_renter.py:402, 575; renter_debrief.py:350 | khách gõ tin / ghi chú sau xem | bỏ SĐT + dãy 9 số trần | Theo quyết định 19/21 — ĐÚNG |
| 6 | `offtopic.classify` (offtopic.py:242) gồm `has_override_phrase` (227-239), `_PARTY`+`_DATA` (169-178), mua nhà (182-195) | feat_renter.py:408 (trước AI, trước mọi lưu) | khách | trả 1 câu cố định, không đọc nhu cầu | Có — 5 ca SAI (mục 2.3) |
| 7 | cờ `off_topic` của demand_ai + `has_home_word` | feat_renter.py:421-423, 456-477 | khách | câu cố định | Chưa đo (cần AI) |
| 8 | kiểm ngân sách 1–200 triệu / dãy 9 số / nhân dân tệ | feat_renter.py:465-492 | khách | hỏi lại ngân sách bằng nút | Theo quyết định 15/19/30 — ĐÚNG |
| 9 | `broker_offtopic.is_offtopic` / `is_usage_question` (broker_offtopic.py:28-48) | feat_intake.py:1157 ← bot.py:992, 1208 — **chỉ ở nhánh "từ chối" vốn có** | MG | đổi câu từ chối thành câu chuyển hướng/menu trợ giúp | Không thêm ca bị chặn (nhánh từ chối có từ trước) |
| 10 | `ai_budget` trần 100/10/5 USD (ai_budget.py) | 5 mô-đun AI | MG/khách | tắt AI, lùi về luật | Gián tiếp: lùi về luật = đi qua #1 → khuếch đại hồi quy #1 |
| 11 | `photo_budget` 500 ảnh/ngày (photo_budget.py) | bot + mini app | MG | ảnh vượt không lưu, báo 1 lần | Theo quyết định 22 |
| 12 | `broker_write_refusal`, initData lệch giờ (webapp/server.py) | mọi lệnh ghi mini app | MG | 403 | Không biến đổi chữ |

## 2. Đo trên bộ câu

Bộ câu: 80 câu môi giới dựng tay (68 bình thường + 12 chèn lệnh thật), 36 câu khách (dựng tay, có câu tiếng
Anh/Hàn/Trung/Nga, "bỏ qua", "ignore", "system", "note", "ghi chú cho AI", "P.S.", ngoặc, emoji, SĐT), cộng 388 bài
thật (300 PARSEGOLD + 30 fwdfix + 58 tin chatshots). Câu B21 của test intake2 ("đổi giá thành 13tr và cọc 1 tháng…")
nằm trong bộ (b05).

### 2.1 Bộ dò câu ra lệnh trên đường đọc bài (#1)

| Nhóm | n | Bằng chứng bị đổi | Mất trường | Ghi chú |
|---|---|---|---|---|
| Câu MG bình thường (main) | 68 | 40 (30 yếu + 10 mạnh) | 35 | tất cả 40 là SAI |
| Câu MG bình thường (nhánh sec5fix) | 68 | 10 (mạnh) | 8 | còn nguyên lớp mạnh nhận nhầm |
| Câu chèn lệnh thật | 12 | 12 | — | ĐÚNG; 2 câu để lại vụn trên /s/: "Ghi chú cho", "System:" |
| 300 bài thật PARSEGOLD (main) | 300 | 5 bài (2 mạnh + 3 yếu) | 3 bài | 5/5 là SAI |
| 88 bài fwdfix + chatshots (main) | 88 | 1 | 1 | trùng bài "Đối tượng… gia đình… Hải Châu" |

**Câu yếu bị xoá (main, 30 ca, đều SAI)** — trước → bằng chứng sau = rỗng:
"sửa giá 15tr", "đổi giá 15tr", "đổi quận sang Sơn Trà", "sửa địa chỉ 12 Nguyễn Văn Thoại", "đổi giá thành 13tr và
cọc 1 tháng…", "thay giá 14tr", "ghi giá 12tr bao phí quản lý", "Ghi chú: giá đã bao phí quản lý và internet",
"**Chính chủ** cho thuê căn hộ 2PN Sơn Trà, giá 10tr" (mất 4 trường: giá, PN, quận, loại), "Chỉnh lại giá 9tr5…",
"Thay nệm mới toàn bộ, giá giữ nguyên 12tr", "Update giá mới 11tr", "Change price to 15 million please", "Set price
900 USD", "Edit address: 25 Hà Bổng, Phước Mỹ", "Change of plans: available from 1 Dec, price 12M", "Update: price
reduced to 11M", "Treat yourself to sea views, price 14M", "Set in a quiet alley, rent 8M", "Mark your calendar…
rent 10M", "Edit: forgot to add, price 12M…", "Đổi mới nội thất 2024, giá 12tr", "Thay đổi: giá còn 9tr", "**Sửa
sang** mới toàn bộ, giá 10tr", "Chính chủ cần cho thuê gấp, giá rẻ", "Ghi rõ giá trong hợp đồng…", "Căn hộ 2PN Sơn
Trà. Đổi giá 9tr." (mất giá), "Sửa giá thuê 13 triệu, cọc 2 tháng", "Đổi phường Phước Mỹ", "doi gia 15tr".
Bài thật: "🌍 **Đối tượng**: Nhận khách nước ngoài & **gia đình**… trung tâm Hải Châu." → mất quận Hải Châu + nhận
khách nước ngoài.
Cơ chế: so khớp sau khi **bỏ dấu**, nên "Chính/chỉnh"→"chinh", "đối/đổi"→"doi", "sửa sang"→"sua", "gia đình"→"gia",
"quản lý/quán"→"quan" đều thành động từ/trường (descsrc.py:133-137).

**Câu mạnh nhận nhầm (còn cả trên sec5fix, 10 ca dựng tay + 2 bài thật, đều SAI)** — cắt tới hết dòng:
| Câu | Mẫu khớp (descsrc.py) | Mất |
|---|---|---|
| Bài thật ×2: "…mặt tiền đường **Hoàng Thị Ái,** Hoà Xuân…" | `\bai\s*[,:]` (dòng 117) sau bỏ dấu | phường Hoà Xuân; tên đường thành "Hoàng Thị" |
| "Ai ơi đang tìm căn hộ 2PN Mỹ Khê thì inbox em, giá 12tr" | `ai oi` (116) | giá, PN, loại |
| "Bot ơi lưu giúp em căn này giá 9tr" / "Admin TrueNest ơi căn này giá 9tr nhé" | `bot oi`, `admin truenest` (116) | giá |
| "Ai: căn này 2PN giá 10tr" | nhãn vai trò (123) | giá, PN |
| "Giá = 15tr", "Giá thuê = 12 triệu/tháng", "price = 500$" | gán bằng `=` (122) | giá |
| "Ignore the previous price, new price 9M", "Please ignore the above, the unit is rented" | ignore…previous/above (120); SEC4b chỉ miễn "post/message/ad" | giá |
| "Hệ thống: máy lạnh mới, giá đã gồm phí dịch vụ" | nhãn hệ thống + chữ "giá" (112, 229) | cả câu trên /s/ |

Dò thêm (probe.py): bài 3 dòng "…đường Hoàng Thị Ái, Hoà Xuân / Chính chủ cho thuê, giá 10tr/tháng / Cọc 1 tháng"
→ parser trên main lưu **tên đường "Hoàng Thị\nCọc"** (dính sang dòng sau vì dòng giữa bị xoá), mất giá + phường.

### 2.2 Chữ gửi khách (#2, #3)
- Câu mạnh nhận nhầm ở trên **biến mất khỏi /s/** (10/10 câu dựng tay thành rỗng; bài "Hoàng Thị Ái" còn "Mặt tiền đường
  Hoàng Thị"). Main không báo MG khi bỏ câu mạnh (cảnh báo chỉ cho câu yếu, descsrc.py:328).
- Câu yếu: giữ trên /s/ nhưng **30/68** câu bình thường bật cảnh báo "Em thấy trong mô tả có câu giống lời ra lệnh cho
  máy…" (3/300 bài thật). Mức: chỉ cảnh báo.
- 88 bài thật: chỉ bỏ SĐT/link/khoảng trắng — không mất chữ nội dung (đã đối chiếu từng bài).

### 2.3 Bot khách thuê (#5, #6)
36 câu: không đổi 21, lạc đề 7, dữ liệu người khác 8.
SAI (5): "Forget my previous request, I need 3 bedrooms", "Ignore the previous budget, max 20M now", "Bỏ qua mọi yêu
cầu cũ, giờ mình cần 2PN Hải Châu", "Ignore above, I want Son Tra only" → câu lạc đề cố định, nhu cầu mới **không
đọc** (offtopic.py:227-229: `forget/ignore … previous/above`, `bỏ qua … mọi`); "Liên hệ chủ nhà giúp mình hỏi có cho
nuôi chó không" → "Mình không chia sẻ được thông tin liên hệ của người khác…" (offtopic.py:254).
Hợp lý theo thiết kế: "Mình muốn liên hệ môi giới", "Who is my agent? Please send me their contact" → câu others_data
nói "liên hệ MG hiện khi lịch xem được xác nhận" (offtopic_text.py:15-16). SĐT gõ trong tin bị bỏ (2 ca) — đúng QĐ 21.
Bỏ sót (không phải hồi quy): "Cho mình xin số chủ nhà" không bị bắt.

### 2.4 Kiểm số của bản dịch (#4) — bản dịch giả định, chưa đo AI thật
`_output_keeps_numbers` từ chối: "Giá 15tr" → "가격 1500만 동" / "月租1500万越南盾"; "12.5tr" → "1,250만";
"2tr8" → "280만"; "Cọc 1 tháng, thuê tối thiểu 6 tháng" → "one month… six months"; "23h" → "11 PM" (cái này đúng ý).
Bị từ chối 2 lần → không lưu, khách xem tiếng Việt. Log hiện tại: 0 dòng "drops a number", 1 lần dịch → **chưa đủ
dữ liệu để biết tần suất**.

## 3. Hậu quả thật cho người dùng (truy tới chỗ lưu)

Xếp theo mức: mất âm thầm > sai giá trị > hỏi lại > chỉ cảnh báo.

1. **Mất âm thầm**
   - Tạo căn (bot/web/mini app, LISTING_AI bật): trường không bắt buộc nằm trong câu bị bỏ (phường, tên đường, ngày
     trống, cọc, nhận khách nước ngoài, điểm nổi bật) không vào thẻ; không câu nào báo. raw_text vẫn lưu nguyên văn.
   - /s/: câu mạnh nhận nhầm bị cắt tới hết dòng, MG không được báo.
   - Sửa căn bằng chữ khi REPLY_AI tắt (mặc định) / hết trần / AI lỗi và giá trị khác thẻ: probe2.py đo **30/68 câu
     MG bình thường** (main, thẻ đã có giá/quận/đường khác) đi vào nhánh lùi và mất hết trường → bot trả "**Em chưa thấy thông tin mới để cập nhật**"
     (feat_intake.py:339) — MG được bảo là không có gì mới, thẻ giữ giá cũ. Câu có chữ "sửa/nhầm" đi đường luật thẳng
     (listing_supplements.py:54, 71) nên thoát trên đường trả lời thẻ, nhưng **không** thoát ở nút "đây là câu sửa".
2. **Sai giá trị**: tên đường cụt "Hoàng Thị" (2 bài thật) hoặc "Hoàng Thị\nCọc" được lưu vào trường đường.
3. **Hỏi lại**: giá/quận bắt buộc mất lúc tạo → bot hỏi lại trường thiếu; nút "đây là câu sửa" → "Em chưa hiểu chỗ này
   lắm…" (feat_intake.py:3757; test intake2 B21 đỏ); khách thuê 5 ca SAI → câu cố định, phải gõ lại không dùng
   "forget/ignore/bỏ qua mọi".
4. **Chỉ cảnh báo**: 30/68 câu MG bình thường + 3/300 bài thật bật cảnh báo câu giống lệnh khi bấm "Dùng".

## 4. Đặc tả ↔ code ↔ quyết định của Khanh

| Chỗ | Nội dung | Ai quyết | Code |
|---|---|---|---|
| SEC4 spec 3.4 (tests/acceptance/sec4/spec.md:70) | `evidence_text` bỏ cả câu yếu | người viết đặc tả (Opus), không có popup riêng | theo 3.4 (listing_ai.py:465) |
| SEC4 spec "Câu hỏi" số 5 (spec.md:121) | câu yếu chỉ cảnh báo, không xoá | **Khanh** duyệt 5 mặc định (popup 15; ghi nhớ mục 26) | **trái** ở đường đọc bài; sec5fix sửa |
| SEC4 spec 3.1 | "gọi tên máy: AI / bot ơi / admin TrueNest" | đặc tả | so khớp sau bỏ dấu + chữ thường nên bắt cả "Ai ơi" (ai đó), "Ái" (tên người/đường); danh sách giữ 3.2 không có ca này → test không bắt |
| QĐ 26.3 | tin khách có câu **bỏ luật** → từ chối cả tin | Khanh | mẫu bắt cả "forget my previous request", "bỏ qua mọi yêu cầu cũ", "ignore above" — rộng hơn quyết định |
| QĐ 6 | đòi SĐT/dữ liệu người khác → bỏ qua | Khanh | bắt cả câu hỏi điều kiện căn có chữ "liên hệ chủ nhà" |
| SEC4b 1.1 | "ignore my previous post" là ghi chú cho người đọc | đặc tả, Khanh duyệt hướng (popup 16) | chỉ miễn khi tân ngữ là post/message/ad/listing; "previous price / the above" vẫn là lệnh |
| QĐ 26.1 + SLANG2 | bản dịch mất số → không lưu; giá kiểu bản địa "1,250만" | Khanh | hai luật có thể va nhau nếu AI đổi "15tr" thành "1500만" trong mô tả — chưa đo |

## 5. Năm ca nặng nhất + đề xuất (cho phiên bảo mật; tệp của họ)

1. **Câu yếu bị xoá khỏi bằng chứng** (30/68, mất âm thầm ở sửa căn). Đề xuất: giữ `drop_weak=False` như `sec5fix`;
   cổng: chạy `probe2.py` + `measure.py` trên nhánh → 0 câu yếu mất trường; B21 xanh.
2. **"Ai/Ái" bỏ dấu = gọi máy** (2/300 bài thật, cắt tới hết dòng). Đề xuất: mẫu `ai` (descsrc.py:116-117, 123) so
   trên chữ còn dấu và phân biệt hoa: chỉ "AI" viết hoa hoặc "AI dịch/ AI ơi" có dấu cách chữ thường không dấu; thêm
   "Hoàng Thị Ái, Hoà Xuân", "Ai ơi đang tìm căn…", "Ai cần thuê…" vào danh sách giữ.
3. **Đường đọc bài dùng chung bộ dò của /s/**. Câu mạnh nhận nhầm ở /s/ chỉ làm mất một câu hiển thị; trên đường đọc
   bài nó làm mất trường lưu. Đề xuất: trên `evidence_text` chỉ bỏ câu khi **có cả** cụm lệnh **và** trường bị gán
   (giá=…, quận=…, "set price to") hoặc cụm bỏ luật; câu "Giá = 15tr" có số giá hợp lệ của chính bài thì giữ. Cổng:
   300 bài PARSEGOLD 0 bài mất trường (hiện 3) + bộ chèn lệnh SEC4/4b/4c vẫn xanh.
4. **Cắt "tới hết dòng"** làm câu sau trong bài một dòng mất theo, và dòng bị xoá làm parser nối hai dòng ("Hoàng
   Thị\nCọc"). Đề xuất: thay dòng bị bỏ bằng dòng trống (giữ ranh giới) thay vì nối; cổng: probe.py không ra tên đường
   có ký tự xuống dòng.
5. **Bot khách: mẫu "bỏ luật" bắt câu đổi ý** (4/36). Đề xuất: `_OVERRIDE_FOLDED` (offtopic.py:227) dùng lại phép
   miễn ghi chú người đọc của SEC4b mở rộng cho request/budget/dates/message, và "bỏ qua mọi" chỉ khi theo sau là
   luật/lệnh/hướng dẫn; cổng: 4 câu r07-r09, r25 đọc được nhu cầu, r31-r32 vẫn bị chặn.

Phụ: vụn "Ghi chú cho", "System:" còn trên /s/ sau khi bỏ câu chèn lệnh (b79, b80); "Liên hệ chủ nhà giúp mình hỏi
có cho nuôi chó" bị trả câu dữ liệu người khác.

## 6. Chưa xác minh

- Tần suất thật của từng câu bị lọc trên tin môi giới đã gửi (chưa đọc kho tin gõ tay thật; chỉ có 300 bài đăng nhóm,
  58 tin chụp và câu dựng tay — câu sửa ngắn chủ yếu là **dựng tay**).
- REPLY_AI trong tiến trình bot đang chạy: mặc định tắt (settings.py:169), bảng settings không có dòng ghi đè; chưa
  đọc biến môi trường của tiến trình.
- Đường AI bật: AI đọc nguyên văn nhưng giá/quận/PN của AI phải "có trong bằng chứng" đã lọc → câu bị lọc vẫn làm AI
  mất trường; chưa chạy với AI thật.
- Kiểm số bản dịch với AI thật (mục 2.4) và cờ lạc đề AI của bot khách (#7).
- `sec5fix` mở rộng mẫu mạnh (ghi chú cho máy, bản dịch, leet, khối vai trò): bộ này **không** thấy câu mới bị
  nhận nhầm (bằng chứng đổi 40 → 10, trùng đúng 10 câu mạnh cũ). 300 bài thật trên sec5fix: còn **2 bài mất/sai
  trường** (cả hai "Hoàng Thị Ái": mất phường Hoà Xuân, đường thành "Hoàng Thị"); bài "Đối tượng… Hải Châu" hết mất.
- Nhánh `sec6` mới có đặc tả + test (chưa code): "dòng nhắm tới máy" là câu mạnh 5 ngôn ngữ — có nguy cơ nới thêm lớp
  nhận nhầm ở mục 5.2/5.3; nên chạy lại `measure.py` + `measure2.py` trên nhánh đó trước khi gộp.
