# SEC3b — tin lạc đề ở bot môi giới, trần ảnh mỗi ngày, album khôi phục tính vào trần AI

Đặc tả + test chấp nhận: Opus, 11/11/2026 (vòng 0). Phạm vi do chủ dự án quyết 10/11/2026 (phiên bảo mật bot).
Nhánh `sec3b` cắt từ main `2021524`. **Phụ thuộc:** SEC3a (nhánh `sec3`, chưa merge) thêm `ai_budget.py`.
SEC3b **rebase lên sec3 trước khi code**; test mục 3 import `ai_budget` bình thường và đỏ "ai_budget chưa có" cho tới
khi rebase. Không phụ thuộc SEC2 (`offtopic.classify` của SEC2 là bộ lọc cho bot khách, không dùng ở đây — xem 1.2).

Mọi số và câu chữ (đã duyệt 11/11, xem mục 5) nằm ở mục 5. Test giữ các số đó ở MỘT chỗ: `sec3b_harness.py`
(`OFFTOPIC_REPEAT`, `OFFTOPIC_WINDOW_MIN`, `PHOTO_DAILY_CAP`, các câu `REDIRECT_*`, `PHOTO_CAP_*`). Duyệt xong khác
đề xuất thì đổi ở đó và ở sản phẩm (bảng cài đặt / từ điển câu), không đổi chỗ nào khác.

## 0. Đo trước (đọc code + chạy thử qua pytest với DB tạm, 11/11)

### 0.1 Tin lạc đề ở bot môi giới hôm nay
| Điểm | Tệp:dòng | Hành vi | Nhãn |
|---|---|---|---|
| Cổng cấm/tắt tiếng | `bot.py:775-779` → `db/listing_rules.py:618-622` | MG bị cấm hoặc đang tắt tiếng: mọi chữ bị chặn | ĐÃ XÁC MINH |
| Chữ gõ dài ≥120 ký tự (hoặc ≥40 có giá) không phải tin nhà | `bot.py:930` `route_intake` → `db/paste_drafts.py:580` "refuse" → `bot.py:976-979` `send_intake_refusal(strike=True)` (`feat_intake.py:1118-1135`) | câu từ chối + đếm `spam_content` | ĐÃ XÁC MINH |
| Chữ gõ ngắn lúc rảnh | `bot.py:1173` `intake_verdict` → `bot.py:1185-1208` | câu "Tin này em thấy {lý do}, nên chưa thể nhận 😅 / {Anh} gửi bài cho thuê giúp em nhé!" + `maybe_strike_for_repeated_event(uid,"spam_content")` | ĐÃ XÁC MINH (chạy) |
| Phân loại | `parser.py:2305` `intake_verdict` — thuần luật (regex), **không gọi AI**. Lý do trả về: "quá ngắn", "chưa đủ dấu hiệu bất động sản", "chứa từ spam: …", "là bài đăng bán", "là nội dung xe máy", "là nội dung thanh lý", "trống" | ĐÃ XÁC MINH |
| Có gọi AI không | Không: nhánh lạc đề dừng trước `listing_ai`; chỉ "tin cho thuê" mới tới AI | ĐÃ XÁC MINH đường code |
| Luật phạt | `db/spam.py:155-166`: ghi sự kiện, đếm sự kiện cùng loại trong 60 phút, **≥3 → 1 vi phạm, và MỖI tin sau đó trong cửa sổ cũng thêm 1 vi phạm**; `record_spam_violation` (`:74-128`) ghi thêm một sự kiện cùng loại (`:127`) nên đếm nhảy 2 mỗi lần phạt. Thang: 1 cảnh cáo, 2 tắt 1 giờ, 3 tắt 24 giờ, 4+ **cấm vĩnh viễn**; xoá sau 30 ngày không vi phạm | ĐÃ XÁC MINH (chạy) |

Chạy thử (MG mới, DB tạm, liên tiếp): "thời tiết hôm nay thế nào" → câu từ chối, đếm 1; "ok" → câu từ chối "quá ngắn",
đếm 2; một yêu cầu viết bài văn 140 ký tự → **cảnh cáo 1/3**, đếm 4; một bài bán xe máy → **tắt tiếng 1 giờ**.
Tức là: **4 tin không phải tin nhà trong 1 giờ, kể cả "ok", là bị tắt tiếng 1 giờ**; 10 tin rải trong ~26 giờ là bị cấm
vĩnh viễn. "hello", "cảm ơn em", "căn nào còn trống" cũng là `not_rental` → cũng bị đếm. Đó là chỗ SEC3b sửa.

### 0.2 Ảnh hôm nay
| Điểm | Tệp:dòng | Hành vi | Nhãn |
|---|---|---|---|
| Trần mỗi tin | `photo_rules.py:8` `MAX_PHOTOS = 20`; kiểm ở `feat_intake.py:233,756,1414,2064,3727,4380` | ≤20 ảnh/tin | ĐÃ XÁC MINH |
| Trần tin/giờ | `db/listing_rules.py:618-630`, cài đặt Free 10 / Premium 30 | chỉ chặn tin MỚI; ⇒ trần ảnh gián tiếp 200 (Free) / 600 (Premium) ảnh mỗi giờ qua tin mới | ĐÃ XÁC MINH (số từ code) |
| Thêm ảnh vào tin cũ, xoá ảnh rồi thêm lại | `feat_intake.py:756` (Thêm ảnh), `DELETE /api/listing/{id}/photo/{entry}` | không có trần theo người: xoá–thêm lại không giới hạn | THIẾU BẰNG CHỨNG (đường mở theo code, chưa chạy) |
| Ảnh bot lúc tới | `feat_intake.py:4529` `on_photo` | ảnh chỉ vào bộ đệm (`_buffers`/album), **không tải lúc tới** (chạy thử: `fetch_photo_sync`/`upload_photo` 0 lần); tải + băm khi xử lý tin (`feat_intake.py:2904` kiểm trùng, `photo_store.py:160` lưu) | ĐÃ XÁC MINH (chạy) |
| Mini app | `webapp/server.py:669-704` `POST /api/photos` | jpeg/png/webp ≤10 MB (`photos.py:45`), ảnh cạnh ≤2048 px **lưu nguyên** (`photos.py:358-359`), không gắn tin, **không trần số ảnh/người**; SEC1 đã chặn người chưa đăng ký/bị cấm (`server.py:139-158`) | ĐÃ XÁC MINH |
| AI cho ảnh | grep `image`/`base64`/`media_type` trong `listing_ai, desc_ai, demand_ai, reply_ai, translate, renter_bot`: 0 | ảnh **không** tới AI | ĐÃ XÁC MINH |

Chi phí mỗi ảnh (đo 11/11 trên máy này, 30 ảnh thật trong `TrueNestAssistant/photos`, chỉ đọc):
- Đĩa: 2 803 ảnh, trung bình **106 KB**, trung vị 82 KB, lớn nhất 877 KB; ảnh thu nhỏ trung bình 31 KB ⇒ ~**138 KB/ảnh**
  qua bot. Qua mini app: tới **10 MB/ảnh** (PNG ≤2048 px không nén lại).
- CPU: băm dhash+phash **56 ms**, ảnh thu nhỏ **32 ms**, ⇒ ~90 ms/ảnh; nhóm 8 luồng ảnh (`photos.py` `PHOTO_WORKERS`).
- Mạng: getFile + tải Telegram (bot), lên R2 khi bật.
- Ước lượng (từ số trên, chưa chạy tải thật): bot Free tối đa 4 800 ảnh/ngày ≈ 660 MB + ~7 phút CPU; Premium 14 400 ≈
  2 GB. Mini app không trần: một tài khoản tải 10 MB liên tục ở 10 MB/s ≈ 860 GB/ngày > 541 GB đĩa trống (đo `df` 11/11).

### 0.3 Album khôi phục khi khởi động
`feat_intake.py:6443-6465` `restore_pending_albums` chạy lúc khởi động (`bot.py:1968`), ngoài mọi update ⇒ không có người
gọi AI (`ai_budget.current_actor()` = None); lượt đọc AI của album này hiện tính vào "không người gọi" thay vì trần của
môi giới (cổng SEC3a phát hiện).

## 1. Tin lạc đề ở bot môi giới

### 1.1 Định nghĩa (một hàm, `broker_offtopic.is_offtopic(text, *, forwarded=False, has_photos=False) -> bool`)
Mô-đun mới thuần (không DB, không Telegram) `broker_offtopic.py`. Trả True khi **đủ cả**:
1. chữ do MG gõ (không forward) và không kèm ảnh;
2. `parser.intake_verdict(text)` = `("not_rental", lý do)` với lý do thuộc `GENERIC_REASONS = ("quá ngắn",
   "chưa đủ dấu hiệu bất động sản")`;
3. không phải câu tìm kiếm (`listing_rules.search_step_applies(text, kind)` False).
Còn lại False. Nghĩa là: tin có từ spam (vay tiền, coin…), bài bán, xe máy, thanh lý, nhu cầu thuê, tin forward, chú thích
ảnh **giữ nguyên đường cũ** (câu từ chối có lý do + luật 3/giờ `spam_content`). Không dùng AI.

### 1.2 Vì sao không dùng `offtopic.classify` của SEC2
SEC2 chỉ bắt vài chủ đề (thời tiết, code, bài tập, chính trị, AI, chuyện cười, chèn lệnh); "ok", "giá vàng hôm nay",
"hôm nay ăn gì" trả None. Ở bot MG mọi chữ rảnh-không-phải-tin-nhà đều đang bị phạt, nên định nghĩa phải phủ đúng tập
đang bị phạt (lý do chung của `intake_verdict`). Không phụ thuộc nhánh sec2.

### 1.3 Hành vi ở các cửa chữ gõ lúc rảnh (`bot.py:976-979` nhánh "refuse" và `bot.py:1185-1208`)
Khi `is_offtopic` True:
- Trả **đúng một tin**: câu chuyển hướng cố định theo ngôn ngữ (mục 1.4) + nút `☰ Menu` (`menu_button_keyboard()`),
  trả lời vào tin của MG. Không có "{lý do}", không xưng anh/chị/bạn.
- **Không gọi AI** (0 request ra mạng), không tạo nháp/tin.
- Ghi sự kiện loại `"offtopic"` (bảng `spam_events`), **không** ghi `spam_content`.
- Phạt: gọi hàm mới `db.spam.offtopic_strike(broker_id) -> action | None` (mục 1.5). Có action ⇒ tin trả là tin phạt
  (`spam_violation_message(action, "offtopic", text, uid)`), không phải câu chuyển hướng; không có ⇒ câu chuyển hướng.
- Cửa sổ ảnh sau từ chối (`refusal_opens_photo_window`) giữ như cũ.

### 1.4 Câu chuyển hướng, 5 ngôn ngữ (ĐÃ DUYỆT 11/11, Q2) — `broker_offtopic.REDIRECT[lang]`, `redirect_text(lang)`
- Ngôn ngữ: `renter_rules.language_from_code(user.language_code)`; None/không hỗ trợ ⇒ `"vi"` (bot MG mặc định tiếng
  Việt). `redirect_text` với mã lạ ⇒ bản vi.
- en, vi: nguyên văn ở mục 5 (Q2). ru, zh, ko: dịch từ bản en, viết vào cùng từ điển; test chỉ kiểm có chữ đúng hệ
  (Kirin / Hán / Hangul) và khác bản en.
- Bản vi không chứa từ anh / chị / bạn (luật xưng hô `tests/acceptance/pronoun`, bot MG chỉ dùng từ MG chọn; câu này
  không xưng hô nên không cần `broker_pronoun`).

### 1.5 Ngưỡng "lặp" (ĐÃ DUYỆT 11/11, Q1) — `db.spam.offtopic_strike`
- Cài đặt mới `OFFTOPIC_STRIKE_REPEAT` trong `db/settings.py` nhóm "broker" (int, mặc định = Q1, khoảng 2–50), cửa sổ
  60 phút (`SPAM_EVENT_WINDOW`).
- Đếm sự kiện `"offtopic"` trong 60 phút trượt **kể từ lần phạt lạc đề gần nhất** (lần phạt "đặt lại" bộ đếm).
  Đếm đạt N ⇒ `record_spam_violation(broker_id, "offtopic")` (thang cũ: cảnh cáo → tắt 1 giờ → 24 giờ → cấm).
  Sự kiện do `record_spam_violation` tự ghi KHÔNG được làm lệch đếm (tin thứ N+1 không bị phạt ngay).
- Ví dụ N=5: tin 1–4 câu chuyển hướng; tin 5 cảnh cáo; tin 6–9 câu chuyển hướng; tin 10 (vẫn trong 60 phút) tắt 1 giờ.
  4 tin, nghỉ 61 phút, 1 tin ⇒ không phạt.
- `_VIOLATION_REASONS["offtopic"]` = lý do ở Q3. Tin phạt vẫn tiếng Việt như mọi tin phạt hiện nay, xưng theo
  `broker_pronoun` (test xưng hô cũ áp dụng).
- Luật `spam_content` 3/giờ cho các lý do khác giữ nguyên; hai bộ đếm tách nhau.

### 1.6 Ca biên
- MG đang trong luồng (đang trả lời câu hỏi, sửa, guided, bộ đệm ảnh đang chờ chữ): chữ là câu trả lời, không qua 1.3.
- Chữ forward: đường forward riêng (`bot.py:811`), không đổi.
- Tài khoản bị tắt tiếng/cấm: cổng `bot.py:775` chặn trước, không đổi.
- "căn nào còn trống", "hello", "cảm ơn em": lạc đề ⇒ câu chuyển hướng (chỉ tới Menu), phạt chỉ khi lặp ≥N/giờ.
- Tin dài ≥120 ký tự không có dấu hiệu nhà (ví dụ nhờ viết bài văn, chèn lệnh) ⇒ lạc đề (không còn cảnh cáo ngay).

## 2. Trần ảnh mỗi môi giới mỗi ngày

### 2.1 Mô-đun `photo_budget.py` (một bộ đếm cho bot + mini app)
- Cài đặt mới `PHOTO_DAILY_CAP` (`db/settings.py`, nhóm "broker", int, mặc định = Q4, khoảng 20–5000).
- Ngày theo giờ Việt Nam (00:00 VN đặt lại), đồng hồ `photo_budget._now()` (test thay được).
- `take(broker_id, source) -> bool`: nguyên tử (một giao dịch SQLite), còn chỗ ⇒ cộng 1, True; hết ⇒ không cộng, False.
  `source` ∈ {"bot", "web"} chỉ để ghi. `used_today(broker_id) -> int`.
- Miễn trừ: `db.gate.is_unlimited(id)` và `config.ADMIN_TELEGRAM_ID` ⇒ luôn True (vẫn đếm hay không: tuỳ, test không kiểm).
- Không ghi vi phạm spam vì trần ảnh.

### 2.2 Bot (`feat_intake.on_photo`)
- Sau cổng cấm (`:4537-4541`) và cổng onboarding, TRƯỚC khi ảnh vào bộ đệm/album/ghi sự kiện: `photo_budget.take(uid,"bot")`.
- False ⇒ bỏ ảnh (không vào `_buffers`, `_media_groups`, không tải, không băm, chú thích đi kèm cũng bỏ); tin báo
  `PHOTO_CAP_NOTICE` (Q5) theo ngôn ngữ như 1.4, **một lần mỗi môi giới mỗi ngày VN** (ảnh bị bỏ sau đó im lặng).
- Album: mỗi ảnh trong album tính 1; album vượt trần giữa chừng ⇒ ảnh trong trần giữ, ảnh ngoài trần bỏ, 1 tin báo.
- Album khôi phục (`restore_pending_albums`, `restoring=True`) KHÔNG đếm lại (đã đếm lúc tới).

### 2.3 Mini app (`POST /api/photos`)
- Sau `broker_write_refusal`, TRƯỚC `rfile.read`: `take(broker_id,"web")` False ⇒ 429
  `{"error": "photo_daily_cap", "error_vi": <câu vi của Q5>}`; `photos.store_photo_bytes` không được gọi.
- Ảnh hỏng/sai định dạng bị từ chối sau khi đã `take`: cho phép (đơn giản, chống thử liên tục).

## 3. Album khôi phục tính vào trần AI cá nhân (`feat_intake.restore_pending_albums`)
- Mỗi nhóm album chạy trong `with ai_budget.acting_as(uid, "broker"):` (uid = `group["broker_id"]`), bao cả mọi
  `_handle_album_photo` của nhóm; tác vụ asyncio tạo bên trong (hẹn xử lý album) thừa hưởng người gọi đó.
- Nhóm sau không thấy người gọi của nhóm trước, kể cả khi nhóm trước ném lỗi; xong hàm, người gọi bên ngoài giữ nguyên.

## 4. Tệp được sửa (gợi ý cho người code)
Mới: `broker_offtopic.py`, `photo_budget.py`. Sửa: `bot.py` (2 cửa ở 1.3), `feat_intake.py` (`send_intake_refusal`
hoặc cửa gọi, `on_photo`, `restore_pending_albums`), `db/spam.py`, `db/settings.py`, `webapp/server.py` (`_upload_photo`).
Chạy lại mọi test nhắc các tệp này (R26), đặc biệt `tests/acceptance/pronoun/test_pron_spam.py` (dùng bài bán xe máy:
vẫn đường cũ) và mọi test gửi chữ lạc đề rồi chờ câu "Tin này em thấy…" hoặc đếm `spam_content` cho chữ gõ không có
lý do riêng. Đã grep (11/11) các tệp chạm vùng này: `bf2/test_bf2.py:121`, `fwdfix/test_fwdfix_r5.py:84,241`,
`intake2/test_intake2.py:596,607` (bài bán: giữ đường cũ), `intake2/test_intake2_r3.py:914` (kèm ảnh: giữ),
`intake2/test_intake_matrix.py:823-872`, `intakerace/test_intakerace.py:41`, `latephoto/test_latephoto.py:6`,
`err1_clean/e1c_pron_harness.py:134`, `albumrestart/test_albumrestart.py`. Test cũ nào trái đặc tả này thì báo điều
phối kèm dòng, không tự sửa test chấp nhận.

Trạng thái vòng 0 (11/11, nhánh sec3b chưa rebase): 47 test, 45 đỏ đúng lý do (thiếu `broker_offtopic`, `photo_budget`,
`ai_budget`, cài đặt mới, `db.spam.offtopic_strike`; bot còn trả câu "Tin này em thấy…"), 2 xanh là hai test giữ đường
cũ (từ spam 3/giờ, bài bán có lý do).

## 5. Đã duyệt 11/11 (chủ dự án chốt qua popup; Q2, Q3, Q5 duyệt nguyên văn)
- **Q1 Ngưỡng lặp:** DUYỆT **5 tin lạc đề trong 60 phút ⇒ 1 vi phạm**, phạt xong đếm lại từ 0. Lý do: MG thật hay
  gõ 1–3 câu xã giao/hỏi trong giờ (hôm nay 3 câu đã bị cảnh cáo); 5 là cố ý. (Phương án khác: 10/60 phút.)
- **Q2 Câu chuyển hướng:**
  - en: "I only handle rental listings 🏠 Send me a listing (text or photos), or tap ☰ Menu below to see what I can do."
  - vi: "Em chỉ nhận tin cho thuê nhà 🏠 Gửi bài cho thuê (chữ hoặc ảnh) cho em, hoặc bấm ☰ Menu bên dưới để xem các việc em làm được nhé."
  - ngôn ngữ theo cài đặt Telegram của MG, không có thì tiếng Việt.
- **Q3 Lý do ghi trong tin phạt lạc đề:** "gửi liên tục tin không liên quan tới cho thuê nhà".
- **Q4 Trần ảnh:** DUYỆT **500 ảnh/môi giới/ngày VN** (đề xuất cũ 300 bị thay), bot + mini app chung (= 25 tin đủ 20 ảnh; ≈ 69 MB/ngày qua bot,
  ≤ 5 GB/ngày qua mini app ở 10 MB/ảnh). Hai tài khoản thử + admin miễn.
- **Q5 Tin báo hết trần ảnh** (một lần/ngày; `{cap}` = số trần):
  - en: "Today's photo limit ({cap} photos) is reached. Photos sent from now on are not saved; please send them again tomorrow."
  - vi: "Hôm nay đã đủ {cap} ảnh, ảnh gửi thêm em chưa lưu được. Mai gửi lại giúp em nhé."
- **Q6** DUYỆT: **chưa** có trần dung lượng/ngày cho mini app, trần số ảnh đủ chặn đầy đĩa.
