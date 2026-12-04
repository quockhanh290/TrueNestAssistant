# Câu chữ: hỏi lại câu đang chờ, «Để sau», Cần xem — ĐÃ DUYỆT 04/12

Đi kèm `docs/spec/pending-question-skip-2026-12-04.md`. **Khanh đã duyệt nguyên văn ngày 04/12** cả 17 câu C1, C3,
C3a–C3d, C4–C11, C13–C15 (vi + en; tên tiếng Anh của Cần xem = «To review»). Code dùng đúng chữ dưới đây, không tự
sửa câu nào; cần câu mới thì dừng và báo câu nháp. Câu «Em tạm gác bước nhập giá…» (mục 7): **bỏ** (Khanh 04/12). Xưng hô: `{you}` = đại từ môi giới đã chọn (anh / chị / tên gọi; trong code là `get_pronoun(uid)`,
qua cầu là `broker_pronoun`), `{You}` = cùng đại từ viết hoa chữ đầu. Không viết cứng «bạn». Tiếng Anh dùng
«you», không cần biến.

Biến khác: `{post}` = tên căn + giá như câu trùng (`listing_display_name` + giá), cắt 40 ký tự, không có tên thì
40 ký tự đầu của chữ bài + «…»; `{question}` = nguyên văn câu hỏi đang chờ; `{fields}` = tên trường còn thiếu,
tối đa 2 tên rồi «…»; `{n}` = số; `{HH:MM}` = giờ Việt Nam.

Tên mục «Cần xem» trong tiếng Anh: **«To review»** (Khanh duyệt 04/12).

## 1. Câu hỏi lại, một câu đang chờ (gắn căn)

Gửi ngay sau thẻ tin mới, trả lời vào thẻ của bài cũ.

| # | vi | en |
|---|---|---|
| C1 | Còn câu em hỏi về bài «{post}» lúc nãy, {you} trả lời giúp em nhé:<br>{question} | One earlier question about «{post}» is still open:<br>{question} |

## 2. Câu hỏi lại, câu không gắn căn (SĐT, xưng hô, sửa liên hệ)

| # | vi | en |
|---|---|---|
| C2 | **Dùng lại** câu dẫn GATEFIX (`feat_intake._pending_reask_text`, chưa thấy ghi đã duyệt): Em giữ bài này ở nháp rồi ạ. Còn câu em hỏi lúc nãy, {you} trả lời giúp em nhé:<br>{question} | Your post is saved as a draft. One earlier question is still open, please answer it:<br>{question} |

## 3. Câu hỏi lại gộp, từ 2 câu trở lên

| # | vi | en |
|---|---|---|
| C3 | Còn {n} câu em hỏi trước đó chưa trả lời ạ:<br>• «{post}»: {short_question}<br>(tối đa 3 dòng)<br>{You} bấm vào bài để trả lời, hoặc để sau, em để ở Cần xem. | {n} earlier questions are still open:<br>• «{post}»: {short_question}<br>Tap a post to answer, or leave them for later in To review. |
| C3a | `{short_question}` cho câu trường thiếu: còn hỏi {fields} | still asking {fields} |
| C3b | cho câu trùng: có phải cùng căn không | same home or not |
| C3c | cho câu ghép ảnh: {n} ảnh chờ chọn bài | {n} photos waiting for a post |
| C3d | cho câu số căn: số căn / tầng | unit / floor number |

## 4. Nút và lựa chọn số

| # | Chỗ dùng | vi | en |
|---|---|---|---|
| C4 | Nút Telegram dưới C1, C2 | ⏭ Để sau | ⏭ Later |
| C5 | Nút Telegram dưới C3 | ⏭ Để sau tất cả | ⏭ All later |
| C6 | Dòng số qua cầu (số cuối cùng, nối tiếp số của thẻ mới) | {n}. Để sau (em để ở Cần xem) | {n}. Later (kept in To review) |
| C7 | Nút mở Cần xem dưới C8 | 📋 Mở Cần xem | 📋 Open To review |
| — | Nút sau khi bấm (BTNLOCK) | **Dùng lại** mẫu BTNLOCK: ✓ Để sau · ↩ Chọn lại · «Đã chọn rồi» | ✓ Later · ↩ Change · «Already chosen» |

Qua cầu, mọi câu «bấm» trong C3 tự đổi thành «gõ số» như hiện nay (`intake/bridge_relay.py:350-355`), không cần
câu riêng.

## 5. Xác nhận sau khi để sau

| # | Khi nào | vi | en |
|---|---|---|---|
| C8 | Bấm / gõ «Để sau» | Dạ, em để câu này ở Cần xem rồi ạ. Lúc nào rảnh {you} mở Cần xem trả lời sau nhé. | OK, this question is now in To review. Answer it there whenever you're free. |
| C9 | «Để sau tất cả» | Dạ, em để {n} câu này ở Cần xem rồi ạ. Lúc nào rảnh {you} mở Cần xem trả lời sau nhé. | OK, these {n} questions are now in To review. Answer them there whenever you're free. |
| C10 | Bài thứ hai tới khi chưa trả lời: **một dòng cuối thẻ** của bài thứ hai, không gửi tin riêng | 📋 Câu em hỏi về bài «{post}» em để ở Cần xem rồi ạ. | 📋 The question about «{post}» is now in To review. |
| C11 | 30 phút không trả lời: **dòng thêm vào câu hỏi cũ** khi gỡ nút, không gửi tin mới (cùng kiểu `DUP_EXPIRED_NOTE`) | Em để câu này ở Cần xem ạ. | Moved to To review. |
| C12 | «Để sau» câu SĐT onboarding | **Dùng lại** `bot.py:831`: Dạ ok {you}, để sau cũng được ạ 😊 | OK, that can wait 😊 |

## 6. Dòng trên trang Cần xem

| # | Chỗ | vi | en |
|---|---|---|---|
| C13 | Nhãn cột phải của mục đã để sau | Để sau lúc {HH:MM} | Later · {HH:MM} |
| C14 | Dòng phụ mục «Căn nháp» khi còn câu trường thiếu | còn hỏi: {fields} | still asking: {fields} |
| C15 | Dòng phụ mục «Tin trùng» khi còn câu số căn | còn hỏi số căn / tầng | still asking unit / floor |

## 7. Câu cũ bị thay hoặc giữ

- «Em tạm gác bước nhập giá nhé, {you} vừa dán bài mới nên em nhận như tin mới ạ.» (`feat_intake.py:8466-8468`):
  **bỏ** (Khanh duyệt 04/12), vì câu hỏi giá giờ được hỏi lại bằng C1 sau thẻ, nói hai lần là thừa.
- Câu hỏi số căn (`feat_intake.py:6222-6224`), câu SĐT onboarding (`onboarding_phone_question`), câu /phone
  (`bot.py:934-939`), câu hỏi trường thiếu (`_question_text`): **dùng lại nguyên văn** làm `{question}`.
- «Câu này đang chờ {you} trả lời — trả lời vào đây giúp em nhé.» (`bridge_save.py:100-101`): giữ nguyên.

## 8. Bản tiếng Anh của 3 câu sẵn có (Khanh duyệt nguyên văn 04/12, sau lượt 3 cầu)

| Chỗ dùng | vi (giữ nguyên) | en |
|---|---|---|
| Dòng đầu khối số qua cầu, khi câu hỏi lại tiếng Anh (`bridge_relay.NUMBER_HEADS`) | Gõ số để chọn: | Type a number to choose: |
| Bấm nút của câu hỏi đã trả lời (`pending_ask.COPY["ANSWERED"]`) | Câu hỏi này đã được trả lời rồi ạ ✓ | This question has already been answered ✓ |
| Bấm «↩ Chọn lại» sau 10 phút, khoá nút `pask:` của câu tiếng Anh (`bot._BrokerLockTexts.too_late`) | Đã quá 10 phút, không thể chọn lại. | More than 10 minutes have passed, so you can't choose again. |

## Đếm

17 câu mới đã duyệt 04/12 (C1, C3, C3a–C3d, C4–C11, C13–C15), mỗi câu có vi + en; 4 chỗ dùng lại câu sẵn có
(C2, C12, BTNLOCK, `{question}`); 1 câu bỏ.
