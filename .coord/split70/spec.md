# SPLIT70 — bài gom nhiều loại căn, mỗi loại một giá (quyết định 70, Khanh 22/11)

Nhánh `claude/intake-70-draftcount-c49cf7`, gốc main 0827e8ef. Đặc tả: Opus 23/11.
Nhãn: **[Khanh]** = lời Khanh đã chốt; **[ĐP]** = mặc định kỹ thuật của phiên này, CHƯA hỏi Khanh;
**[CHƯA DUYỆT]** = chữ/màn phải hỏi Khanh trước khi code.

## 0. Luật Khanh (nguyên văn quyết định 70)
Một bài có "1PN 14 triệu và 2PN 16 triệu": thay câu cảnh báo + câu hỏi số phòng bằng MỘT câu
"Bài này có 1PN 14 triệu và 2PN 16 triệu. Anh/chị muốn đăng căn nào?", nút
"1PN · 14 triệu" / "2PN · 16 triệu" / "Cả hai, tách 2 tin". Cả hai = hai tin đúng phòng và giá, chung ảnh.
Bài bảng giá quảng cáo (danh mục) và bài một căn KHÔNG bị hỏi. Bot = mini app. Chữ cho bài từ 3 loại CHƯA duyệt.

## 1. Số đo nền (23/11, nguyên mẫu regex `scratchpad/proto70.py`, không nạp code app, không AI)
| Bộ | Tổng | Hỏi 2 loại | Từ 3 dòng | Danh mục (không hỏi) | Còn lại |
|---|---|---|---|---|---|
| Nhà Tốt `C:/tmp/geo/audit/posts.json` | 8.076 | 16 | 4 (+1 giỏ hàng) | 6 (+1 giỏ hàng) | 8.049 |
| RID 300 `tests/acceptance/secfix/data/parsegold_posts.json` | 300 | 0 | 0 | — | 300 |

- Soát tay 21 bài nguyên mẫu bắt: 20 bài đúng là mỗi loại một giá (16 bài 2 loại + 4 bài từ 3 dòng),
  1 bài "Giỏ hàng / Tổng hợp căn hộ" (5 căn, xếp danh mục). Trong 20 bài: 11 bài có cả 1PN và 2PN,
  khớp số 11 của điều phối; tổng 20 khác 19 của điều phối 22/11 (bộ 19 chưa tìm thấy tệp; đã hỏi).
- Danh mục: 4 bài "Danh sách các căn hộ có sẵn… (không có trong toà nhà này)", 1 bài "Một số nhà khác
  trong khu vực", 1 bài mọi loại đều là khoảng giá (Studio 15–18, 1PN 22–25…), 1 bài "Giỏ hàng".
- RID 300: không bài nào có ≥2 loại phòng kèm giá theo từng loại; mọi bài RID là đối chứng không hỏi.
  Ca đáng chú ý RID: "1BR Front View 20M / 1BR Back View 17.5M" (cùng loại, hai căn) — NGOÀI phạm vi 70
  (một loại phòng), giữ câu nhắc "nhiều căn" như hiện nay.

### Parser hay AI
- **Chọn parser thuần (luật chữ).** Nguyên mẫu bắt 20/20 bài đúng, 0/7 danh mục, 0/300 RID bị hỏi nhầm (đo trước đối chiếu; sau đối chiếu bộ 19 của phiên kho nguyên mẫu sót nt:1857, nt:6257 và hỏi nhầm 2/4 bài RID quảng cáo — đã thêm luật 2.6b).
- AI (`ai/listing_ai.py`) **chưa đo**: khuôn trả về của AI hiện chỉ có MỘT bộ trường (một số phòng, một giá),
  không có chỗ cho danh sách loại căn; muốn đo phải viết prompt mới = tốn API + phải làm bộ giữ riêng
  (luật 31/10). Không có ca nào parser trượt để biện minh chi phí đó. → thiếu bằng chứng, không phải "AI kém".

## 2. Luật nhận biết — một hàm dùng chung `intake/bundle70.py`
`unit_options(text) -> list[dict]`; rỗng = không hỏi. Mỗi phần tử:
`{"bedrooms": int (0 = studio), "label": "Studio"|"1PN"|..., "price_vnd": int, "price_max_vnd": int|None}`.

1. Tách bài thành dòng theo xuống dòng, `•▪|;`, và trước "và/and/&/," khi theo sau là loại phòng.
2. Một dòng là một lựa chọn khi có ĐÚNG MỘT loại phòng (studio / phòng thu / N pn / N phòng ngủ / N br /
   N bedroom) và một giá tháng (số + tr/triệu/m/million, hoặc kiểu `6tr5`, `4tr500k`), giá trong 1,5–150 triệu.
   Bỏ giá theo người/đêm/ngày/m2, giá cọc/điện/nước/phí (dùng lại các bộ lọc của `db/listing_rules._rent_hits`).
3. Gộp dòng trùng: cùng số phòng + cùng giá (bài song ngữ, tiêu đề lặp thân bài); một dòng có khoảng giá chứa
   giá của dòng cùng loại khác thì giữ dòng khoảng giá ("từ 6tr5" trong tiêu đề + "6,5–7 triệu" trong thân).
4. Cần ≥ 2 SỐ PHÒNG khác nhau. Hai căn cùng số phòng khác giá (1BR trước/sau) không thuộc 70.
5. Danh mục → rỗng: bài có "danh sách", "không có trong toà", "một số nhà/căn khác", "các căn/nhà khác",
   "giỏ hàng", "tổng hợp căn", "other apartments/units", hoặc MỌI dòng đều là khoảng giá.
6. Khoảng giá trong một dòng: `price_vnd` = đầu thấp, `price_max_vnd` = đầu cao **[ĐP]**
   (tin lưu giá đầu thấp, nút ghi cả khoảng "12–14 triệu"; hỏi Khanh khi duyệt mẫu).
6b. **Bổ sung sau đối chiếu bộ 19 của phiên kho (23/11)**:
   - Mảnh chỉ có loại phòng, không có giá (dòng "🛏️ P.202 – 2PN", hoặc "2PN – P401" trước dấu "|") ghép với mảnh
     liền sau nó nếu mảnh sau có giá mà không có loại phòng ("💰 10 triệu/tháng", "12 triệu/tháng"). Thiếu luật này
     thì bỏ sót nt:1857 (3 loại) và nt:6257 (1PN 9 / 2PN 12).
   - Giá đứng sau "<", "≤", "dưới", "under", "từ", "from", "khoảng", "~" là giá ước, tính như khoảng giá (không phải
     giá đúng của một căn). Bài mà mọi dòng là khoảng/giá ước → danh mục. "List of available ..." là dấu danh mục.
     Thiếu luật này thì hỏi nhầm 2/4 bài RID có dòng quảng cáo "Studio <10M | 1BR 8–20M | 2BR 10–20M"
     (rid:grp:28657616580558544, rid:grp:28621451820841687; nguồn `scripts/e2e/fixtures/rid_texts.json`).
7. **Nhãn phân biệt [Khanh 23/11: "Ghi chữ của bài"]**: hai lựa chọn trở lên cùng số phòng (khác giá) thì `label`
   lấy cụm chữ của dòng đó trong bài: phần dòng trước giá, bỏ ký hiệu/emoji/gạch đầu dòng, bỏ chữ "căn" ở đầu và
   "giá"/":"/"-" ở cuối, bỏ dấu ngoặc, gộp khoảng trắng, loại phòng viết chuẩn ("1pn" → "1PN"), tối đa 24 ký tự
   (cắt ở ranh giới từ). Hai nhãn vẫn trùng thì thêm " (1)", " (2)". Số phòng chỉ có một lựa chọn thì nhãn trơn.
   Dòng gộp theo luật 3 (cùng số phòng + cùng giá) giữ nhãn dòng xuất hiện trước.
   Kết quả đúng của 4 bài nhiều dòng (soát tay 23/11, ghi trong `posts.json` khoá `expect`):
   - nt:1664: `1PN` 4,5 · `2PN gần full` 5,2 · `2PN full` 5,5 · `3PN` 7–8 (cần đọc `4tr500k`)
   - nt:3662: `Studio` 7,5 · `1PN vách kính` 9,5–10 · `1PN lớn` 12 · `2PN` 14
   - nt:3952: `Studio` 7,5–8 · `1PN vách kính` 9 · `1PN lớn` 12 · `2PN` 14 (dòng tiếng Anh và "2PN lớn 14" gộp)
   - nt:7682: `Studio` 5 · `1PN` 7 · `1PN ban công` 7,5

## 3. Câu chữ và nút
- Đúng 2 lựa chọn **[Khanh]**: `"Bài này có {A} và {B}. {Pn} muốn đăng căn nào?"`
  với `{A}` = `"1PN 14 triệu"`, `{Pn}` = `get_pronoun(uid)` viết hoa chữ đầu ("Anh/chị", "Anh", "Chị", "Bạn").
  Nút: `"1PN · 14 triệu"`, `"2PN · 16 triệu"`, `"Cả hai, tách 2 tin"`. Thứ tự = thứ tự trong bài.
  Số: `14 triệu`, `6,5 triệu`, khoảng `12–14 triệu`; Studio ghi `Studio`.
- Từ 3 lựa chọn **[Khanh duyệt 23/11, theo mẫu ask-3]**:
  `"Bài này có {N} loại căn: {A}, {B}, {C}. {Pn} muốn đăng căn nào?"`, mỗi mục `"{label} {giá}"`
  (vd. "Bài này có 4 loại căn: Studio 7,5 triệu, 1PN vách kính 9,5–10 triệu, 1PN lớn 12 triệu, 2PN 14 triệu. Anh muốn đăng căn nào?").
  Nút bot: mỗi loại một nút `"{label} · {giá}"` + `"Tất cả, tách {N} tin"` + nút mở mini app
  `"Chọn vài loại trong mini app"` (web_app tới màn Cần xem của nháp này). Bot thêm một dòng dưới câu hỏi
  **[Khanh 23/11: "Giữ"]**: "Muốn đăng vài loại thì mở mini app để tick." — Khanh 23/11: "Chọn 2 trong 3 thì mở app" (luật 16/11:
  lựa chọn không vừa nút thì kèm mở app).
- Khi hỏi: KHÔNG kèm câu cảnh báo nhiều giá (`several_prices_notice`) và câu hỏi bảng giá
  (`price_table_question`) — đó là chỗ "thay" của quyết định 70.

## 4. Bot
1. Sau khi tạo nháp (`feat_intake` chỗ dựng `confirming_data`, ~dòng 2703), nếu `unit_options(raw)` có đúng 2
   lựa chọn và nháp chưa trả lời: gửi câu hỏi thay thẻ tóm tắt; `confirming_data["bundle70"] = True`.
   Nút `b70:<listing_id>:0`, `b70:<listing_id>:1`, `b70:<listing_id>:both`. Đường xếp hàng (đang có thẻ
   khác) giữ nguyên; tới lượt nháp này thì hiện câu hỏi thay thẻ.
2. Bấm một loại: `bundle70.apply(uid, listing_id, "0"|"1", source="bot")` ghi số phòng + giá vào nháp,
   đánh dấu đã trả lời, rồi hiện thẻ tóm tắt thường (nút Đúng rồi, lưu tin) — không kèm câu cảnh báo.
3. Bấm "Cả hai": `apply(..., "both")`: nháp A ← lựa chọn 0; tạo nháp B = bản sao A (mọi trường, raw_text,
   CÙNG danh sách ảnh: cùng file_id/hash, không tải lại) với lựa chọn 1; cả hai đánh dấu đã trả lời và ghi
   id của nhau. Hiện thẻ A; B vào `confirming_queue`, hiện sau khi A lưu/bỏ. Câu báo **[ĐP]**:
   "Em tách thành 2 tin: 1PN 14 triệu và 2PN 16 triệu. Xác nhận từng tin nhé."
4. B tạo trực tiếp, KHÔNG qua bước hỏi trùng với A (cùng một bài, môi giới vừa chọn tách).
5. Bấm lại nút cũ sau khi đã trả lời / nháp đã xoá / của môi giới khác: trả lời "Tin này không còn nữa." hoặc
   im lặng, không tạo tin thứ ba (idempotent: "both" bấm hai lần vẫn đúng 2 tin).
6. Đánh dấu đã trả lời lưu trong `parsed["bundle70"] = {"answer": "0"|"1"|"both", "sibling": id|None}`
   (cột `parsed` đã có, không thêm cột). Tin đã trả lời không bị hỏi lại ở bot lẫn mini app.
7. **Từ 3 lựa chọn** (Khanh 23/11): cùng đường với 2 lựa chọn. Callback `b70:<id>:<i>` (một loại) và
   `b70:<id>:all` (tất cả → N tin chung ảnh, tin 2..N vào `confirming_queue`). Không có nút chọn vài loại trong bot:
   nút web_app mở màn Cần xem của nháp. `apply` tổng quát: `choice` = `"<i>"` | `"both"` | `"all"` | list chỉ số
   (`["0","2"]`, dùng cho màn tick). `"both"` và `"all"` = mọi lựa chọn. Nháp gốc nhận lựa chọn đầu tiên được chọn,
   mỗi lựa chọn còn lại một nháp anh em. `parsed["bundle70"]` thêm `"siblings": [id, ...]` (giữ `"sibling"` = id
   anh em đầu tiên cho tương thích); `"answer"` lưu dạng chuẩn ("0", "both", "all", "0,2").

## 5. Mini app (bot = mini app, một hàm chung)
- Trang thêm căn của mini app v2 KHÔNG có ô dán bài (đo 23/11: chỉ màn thêm khách có ô dán; `POST
  /api/listings/parse` có trên máy chủ nhưng không trang nào gọi). Nơi mini app gặp bài gom là **màn Cần xem**:
  nháp từ bot chưa trả lời hiện ở đó.
- `intake/review_queue.py`: mục nháp có `unit_options` 2 lựa chọn và chưa trả lời → `group="bundle"`,
  `title` = câu hỏi, `options=[{"key":"0","label":"1PN · 14 triệu"},…,{"key":"both","label":"Cả hai, tách 2 tin"}]`.
- `webapp/api_canxem.py` `ACTIONS["draft"]` thêm `bundle0`, `bundle1`, `bundleboth` → gọi đúng
  `bundle70.apply(..., source="web")`. Route tự sinh từ `ACTIONS`, KHÔNG sửa `webapp/server.py`.
- `parse_text_api("listing")` trả thêm `unit_options` + `unit_question` (cho trang dán sau này), và khi có câu
  hỏi thì không đưa câu cảnh báo nhiều giá / bảng giá vào `notice_vi`.
- `webapp/static/v2/pages-canxem.js`: chi tiết mục `bundle` 2 lựa chọn = câu hỏi + ảnh + ba dòng chọn trong nội dung
  (không nút đáy) — mẫu `ui/mock-split70-2026-11-23/ask-2.html` **[Khanh duyệt 23/11]**. Chọn xong về Cần xem,
  "Cả hai" thì hai nháp hiện trong Cần xem.
- Từ 3 lựa chọn: dòng tick (checkbox) mỗi loại + "Chọn tất cả" ở đầu nhóm; nút đáy "Đăng N căn" chỉ hiện khi đã tick
  ≥ 1 (giống ngoại lệ màn chọn để gửi) — mẫu `ask-3-tick.html` (Khanh duyệt 23/11: chữ 3+ loại, chọn vài loại thì mở app để tick).
  Action web `bundlepick` với body `{"keys": ["0","2"]}` → `bundle70.apply(..., ["0","2"], source="web")`;
  `bundle0`/`bundle1`/`bundleboth` giữ cho 2 lựa chọn. `review_queue` cho mục `bundle` thêm `multi: true` khi ≥ 3.
- Mỗi lần dùng nút đáy phải theo luật CLAUDE.md (ghim theo `viewportStableHeight`, chừa safe-area, ẩn khi bàn phím mở);
  đủ bốn trạng thái đang tải / rỗng / lỗi mạng / 401 (dùng chung của Cần xem).

## 6. Chuyển tiếp lại cùng bài (REFWD) — CHƯA DUYỆT, không code lượt này
Hiện nay (đọc `db/same_home.py:136-138`): bài gửi lại trùng chữ → "đã đăng thành căn N1", Cập nhật/Bỏ.
Bài gom đã tách: hai tin cùng chữ, khác số phòng → bot chỉ nêu MỘT căn; bài gom mới chọn 1PN: gửi lại để đăng
2PN thì bị chặn bằng câu REFWD. Đề xuất hỏi Khanh: gửi lại bài gom thì hỏi lại câu 70, đánh dấu loại đã đăng
("1PN 14 triệu — đã đăng (căn N1)"), chỉ cho chọn loại chưa đăng hoặc Cập nhật.
Ghi chú g (số phòng ở bước so chữ) nằm trong `db/same_home.py` — tệp phiên kho đang giữ; lượt này không sửa,
cần điều phối phân tệp.

## 7. Tệp
Sửa: `intake/bundle70.py` (mới), `intake/feat_intake.py`, `intake/review_queue.py`, `webapp/api_canxem.py`,
`webapp/api_clients_deals.py` (parse_text_api), `webapp/static/v2/pages-canxem.js`, `bot.py` (đăng ký callback
`b70:` nếu callback đăng ký ở đó), tests. KHÔNG: `db/same_unit.py`, `db/same_home.py`, `db/kho*.py`,
`db/public_stock.py`, `db/unit_pick.py`, `db/kho_review.py`, `geo/market.py`, `webapp/server.py`, `renter/*`,
`account/*`, `tgkit/ops_report.py`, `deploy/vps/ops_bot/*`.

## 8. Cổng
Test chấp nhận `tests/acceptance/split70/` (`posts.json`: 17 bài 2 loại, 5 bài 3+ loại, 11 danh mục gồm 4 bài RID quảng cáo, 14 một căn; cộng RID 300).
Đạt khi: 17/17 bài 2 loại hỏi đúng câu + đúng nút; 5/5 bài từ 3 loại hỏi đúng câu 3+ + đúng nhãn + nút Tất cả + nút mở app;
"Tất cả" ra N tin; `bundlepick` ["0","2"] ra 2 tin đúng loại;
0/11 danh mục, 0/300 RID, 0/14 một căn bị hỏi; "Cả hai" ra 2 tin đúng phòng/giá, cùng ảnh, không hỏi trùng nhau;
bot và web gọi cùng `bundle70.apply` (test đối chiếu cùng đầu vào → cùng hàng DB).
