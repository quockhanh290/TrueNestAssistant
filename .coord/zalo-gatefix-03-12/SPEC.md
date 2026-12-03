# ZALO-GATEFIX — 4 lỗi cầu Zalo (Khanh giao 03/12)

Sự cố staging 03/12 19:29–19:30 VN, uid 8214732977: tin đăng 568 ký tự + album 6 ảnh qua Zalo
→ 6 câu «Anh trả lời tin nhắn trên giúp em trước nhé? 😊», bài + ảnh bị bỏ, không nháp.

## Gốc (đã đọc code, main a4eead1b)
- `intake/feat_intake.py:7751-7754` (`on_photo`): cờ bộ nhớ `onboarding` / `editing_contact` → trả câu
  «tin nhắn trên» rồi `return`, đứng TRƯỚC gom album (`media_group_id`) → mỗi ảnh một câu.
- Cầu đưa bài vào bot bằng `intake/feat_bridge.py:127-173` (`_post_original`): bài ≤1024 ký tự đi làm
  chú thích ảnh 1, mỗi ảnh một update cùng `media_group_id` → đi thẳng vào `on_photo`, không qua `on_text`.
- Cờ bật ở: `bot.py:484-487` (/start thiếu SĐT), `:924` (/phone), `:943` (nút sửa liên hệ),
  `:736/786/820/833/851` (bước xưng hô/tên), `intake/feat_intake.py:5193` (K5 trước khi lưu).
- Đường chữ: `bot.py:1095-1100` có lối thoát «đây là bài» cho `onboarding` bước phone nhưng XOÁ bước
  đó, không hỏi lại; `bot.py:1109-1112` `editing_contact` không có lối thoát — đo được: bài 568 ký tự
  khi đang /phone bị lấy SĐT 0905123456 trong bài làm SĐT môi giới, bài mất.
- Cùng lỗi «một câu mỗi ảnh» ở chặn khoá/tạm khoá: `feat_intake.py:7744-7748`.
- Tin ngắn không lô: `zalo_bridge/batch.js:383-389` → `ignore_chat`, `core.js:217` im lặng.
  Luật cũ BRIDGEOFFTOPIC 28/11 cố ý im («ok bạn», «Dạ em cảm ơn», «👍», «12345», chữ thuê ngắn —
  `zalo_bridge/test_offtopic.js:78-84`); (d) đảo luật này. WhatsApp có luật song song
  `whatsapp_bridge/batch.py:489-493`, `bridge.py:652`.

## Cổng chấp nhận (đỏ trên a4eead1b)
`tests/test_zalo_gatefix_03_12.py` (10 test python + 1 vỏ chạy node), `zalo_bridge/test_gatefix_03_12.js`.
- G1 cờ chờ không chặn bài: album Zalo khi onboarding/editing_contact → đúng 1 nháp 6 ảnh, 0 câu
  «tin nhắn trên»; Telegram trực tiếp cũng vậy; bài chữ khi /phone không bị lấy làm SĐT.
- G2 album bị chặn hợp lệ (khoá / tạm khoá) → 1 câu mỗi album.
- G3 sau thẻ tin, hỏi lại NGUYÊN câu hỏi đang chờ (câu SĐT onboarding, câu /phone); cờ vẫn giữ.
- G4 «ok» không lô qua Zalo → đúng 1 câu cố định, lần 2 trong 10 phút im, quá 10 phút trả lại.

## Câu nháp chờ Khanh duyệt
(c) dẫn câu hỏi lại, sau thẻ tin:
- vi: «Em giữ bài này ở nháp rồi ạ. Còn câu em hỏi lúc nãy, {pn} trả lời giúp em nhé:» + xuống dòng + nguyên câu hỏi
- en: «Your post is saved as a draft. One earlier question is still open, please answer it:» + question
(d) tin ngắn không xếp loại được qua cầu:
- vi: «Dạ em chưa rõ {pn} cần em làm gì ạ 🙂 Muốn thêm căn, {pn} chuyển tiếp tin đăng (chữ + ảnh) vào đây giúp em nhé.»
- en: «I'm not sure what you need yet 🙂 To add a listing, forward the post (text + photos) here.»
(b) dùng lại nguyên câu khoá/tạm khoá có sẵn (`db/spam.py:46-55`), chỉ gửi 1 lần mỗi album.
(a) câu hỏi dùng lại có sẵn: `feat_intake.onboarding_phone_question` (5173), câu /phone `bot.py:927-930`,
câu nút sửa `bot.py:935-942`.

## Kế hoạch sửa
1. `feat_intake.py`: ngay đầu `on_photo` (trước 7744) khoá `(uid, media_group_id)` — ảnh 2..n của album
   đã bị trả lời thì im; áp cho nhánh khoá/tạm khoá và mọi `return` chặn đầu.
2. `feat_intake.py:7751-7754`: bỏ chặn; ghi `ctx.user_data["pending_reask"]` (câu hỏi đang chờ) để hỏi sau.
3. Nơi bật cờ (`bot.py:484-487, 924-930, 943`, `feat_intake.py:5193`): lưu nguyên văn câu hỏi vào
   `ctx.user_data["pending_question"]` (cùng chỗ với cờ).
4. `feat_intake._send_summary_card` (dòng 89) hoặc sau khi thẻ hiện: nếu có `pending_reask` thì gửi câu (c) +
   câu hỏi một lần rồi xoá dấu; qua cầu đi theo kênh của thẻ (relay).
5. `bot.py:1095-1100`: giữ bước phone (không pop), đánh dấu hỏi lại; `bot.py:1109-1112`: thêm lối thoát
   `_looks_like_post_not_phone` (mọi trường liên hệ trừ tên ngắn) → xử lý bài, hỏi lại sau.
6. `zalo_bridge/batch.js:388` trả `["short_chat", ev]` thay `ignore_chat`; `core.js` xử lý như `offtopic`
   (208-215) với mốc riêng `S.shortAt`, câu (d) (xưng hô: cầu Zalo chưa biết {pn} — thêm `dbCall("pronoun")`
   hoặc giữ «anh/chị» như mọi câu cầu Zalo, chờ Khanh). Sửa `test_offtopic.js:78-84`; WA làm song song.
