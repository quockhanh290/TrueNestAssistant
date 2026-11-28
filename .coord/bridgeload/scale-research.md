# Cầu Zalo/WA chịu tải tới đâu và mở rộng thế nào (27/11)

Đo trên nhánh `claude/bridgeload-552ba5` (đã có bản sửa AI, bộ giới hạn ưu tiên, gộp dòng tiêu đề và 3 làn), máy Windows, Telegram giả trả lời sau 150 ms, AI giả 1–2 s. Số thô ở `C:\tmp\bridgeload\out_*.json`.

**Kết luận ngắn:**
- Ở tron 100, cổng 15 s **không thể đạt bằng làn song song**, vì phép tính dưới đây cho thấy cần khoảng 46 lời gọi/giây mà Telegram chỉ cho 30.
- Nhưng tron 100 nặng hơn đỉnh thật đo được khoảng 1.900 lần. Ở tải thật, giới hạn chạm trước là **1 tin/giây trong một chat**, khi một môi giới chuyển nhiều bài cùng lúc. Bộ giới hạn hiện chưa chặn mức này.

## 1. Một bài cầu tốn gì

**Số lời gọi Telegram mỗi bước** (đo ở motkenh 10, đủ 30/30 bước, đếm lời gọi vào chat của môi giới trong lúc bước đó chạy):

| Bước | Album | Tin | Sửa tin | Phản hồi nút | Phụ (tim / "đang gõ") | Tổng |
|---|---|---|---|---|---|---|
| Bài Zalo → thẻ | 1 | 2,25 | 0 | 0 | 3 + 1 | 7,25 |
| Bài WA → thẻ | 1 | 2,5 | 0 | 0 | 3 + 1 | 7,5 |
| Bài Telegram → thẻ | 0 | 2,5 | 0 | 0 | 3 + 1 | 6,5 |
| Bấm Lưu (cầu) | 0 | 1 | 2 | 0* | 0 | 3 |
| Trả giá | 0 | 2 | 0 | 0 | 1 | 3 |

\* Trên Telegram có thêm 1 lời gọi phản hồi nút. Qua cầu thì bấm Lưu là tin chữ, không có lời gọi này.

- Đi đủ luồng (bài → Lưu → giá), một bài cầu tốn **13,3 lời gọi**, bài Telegram 11,1 (đo ở motkenh 10/50/100, lệch ±0,2).
- Hướng (b) đã bớt 1 lời gọi mỗi bài cầu: trước khi thẻ hiện còn 7,25 thay vì 8,25.
- Lời gọi phụ (tim, "đang gõ") bị bộ giới hạn **bỏ hẳn** khi hàng gần đầy, nên lúc tải cao không tốn hạn mức. Lời gọi **bắt buộc** trước khi thẻ hiện: bài cầu 3,25–3,5, bài Telegram 2,5.

**Thời gian một bài cầu ở tải nhẹ** (motkenh 10, thẻ hiện p50 5,8–6,1 s):
- Bài Telegram cùng điều kiện mất 4,0–4,8 s. Phần này gồm chờ gom album, AI 1–2 s và gửi thẻ; tôi chưa tách riêng từng phần.
- Cầu cộng thêm khoảng 1,5–2 s:
  - chờ outbox nhận p50 0,3–0,5 s;
  - đăng lại 0,15–0,3 s;
  - dòng relay ra kênh p50 0,7 s (cầu quét mỗi 1 s).
- Bộ giới hạn gần như không giữ gì (p95 0 s). Commit DB tổng chỉ 0,5 s cả lượt.

**Thời gian một bài cầu ở tron 100** (trần 3):

| Chỗ chờ | Số đo |
|---|---|
| Chờ outbox nhận, p95 | 26,5 s |
| Câu trả lời chờ trong bộ giới hạn, p95 | 0,34–0,42 s |
| Bài đăng lại chờ trong bộ giới hạn, p95 | 1,8–2,1 s |
| Chờ Telegram trả lời, p95 | 1,1 s |
| Vòng lặp đứng | khoảng 2 s mỗi lượt |
| AI | 1–2 s mỗi bài |
| Commit DB tổng cả lượt | 1,4 s |

Outbox chờ lâu không phải vì thiếu làn. Ở 16 làn, outbox vẫn chỉ nhận khoảng 4 dòng/giây, và bot chạy ≥ 28 lời gọi/giây suốt 43–47 giây liền.

**Mức trần lý thuyết ở tron 100:**
- Tron 100 nghĩa là 100 người, mỗi người 3 bài trong vòng 31 s.
- Lời gọi bắt buộc cho cả 9 bước của mọi người: 100 × (3,25 + 3,5 + 2,5 cho thẻ, 5 + 5 + 4 cho Lưu và giá) ≈ **2.325 lời gọi**. Ở 30 lời gọi/giây, cần **77 s** chỉ để gửi.
- Muốn mọi bước xong trong 15 s, tất cả phải xong trước khoảng giây 46–50, tức cần **46–50 lời gọi/giây**, vượt 30. Vậy **cổng 15 s không đạt được bằng bất kỳ số làn nào.**
- Số đo khớp với phép tính: bài cuối tới ở giây 31, việc xong ở giây 71–77, nên bài cuối chờ ~40 s. Đo được T_done p95 35–36 s.
- Có giây đếm được 52–56 lời gọi. Lý do là bộ giới hạn cho bật một đợt 30 lời gọi rồi nạp lại, nên khi đếm theo giây tròn có thể vượt 30. Trung bình vẫn là 30.

**Thử nhiều trần làn ở tron 100** (2 lần mỗi trần):

| Trần | T_done p95 | Câu trả lời chờ trong bộ giới hạn p95 | Vòng lặp đứng | Ăn nhầm |
|---|---|---|---|---|
| 2 | 38,9 / 39,7 s | 0 s | 3,0–3,8 s | 4 / 5 |
| **3** | **35,4 / 36,3 s** | **0,42 / 0,34 s** | **2–2,5 s** | 5 / 5 |
| 4 | 37,8 / 36,4 s | 0,64 s | 4,8–6,8 s | 12 / 2 |
| 8 | 36,3 / 38,9 s | 1,0 / 1,6 s | 10–12,5 s | 10 / 7 |
| 16 | 48,1 / 42,5 s | 2,2 s | 9–10 s | 12 / 12 |

Chọn trần 3. Số "ăn nhầm" chủ yếu do lỗi định tuyến kênh (CHANNELQ), phải đo lại sau khi CHANNELQ gộp.

## 2. Giới hạn thật của Telegram (tài liệu chính thức)

Nguồn: [Bot FAQ](https://core.telegram.org/bots/faq), mục "My bot is hitting limits", và [Bot API](https://core.telegram.org/bots/api).

| Giới hạn | Áp lên | Cầu của mình có đụng không |
|---|---|---|
| ~1 tin/giây trong **một chat** (vượt ngắn được, rồi gặp 429) | Từng chat | **Có.** Bài đăng lại đi về chat riêng của chính môi giới với bot (`chat_id = broker_id`), không đi nhóm chung. Một bài cầu dồn ~7 lời gọi Telegram vào chat đó trong ~6 s (~1,2/giây). Trong đó chỉ 3–4 là tin nhắn; số còn lại là thả cảm xúc và trạng thái "đang gõ", không qua bộ giới hạn từng chat (sửa 28/11). Môi giới chuyển 5 bài một lúc thì ~36 lời gọi trong vài giây. Bộ giới hạn hiện chỉ giới hạn tổng 30/s và nhóm 20/phút, **không giới hạn từng chat riêng**. |
| ~30 tin/giây cho cả bot | Toàn bot | Chỉ đụng khi rất nhiều người đăng cùng lúc, như tron 100. |
| 20 tin/phút **mỗi nhóm** | Nhóm | **Không.** Cầu không gửi vào nhóm. Chỉ đụng nếu sau này đăng vào nhóm chung. |

- Album tính 1 tin hay N tin: **tài liệu không nói.**
- Sửa tin, phản hồi nút, thả cảm xúc có bị tính vào giới hạn không: **tài liệu không nói.**
- 429 kèm `retry_after`: số giây phải chờ trước khi gửi lại.

## 3. Các hướng mở rộng

| Hướng | Tiết kiệm (tính từ số đo) | Rủi ro | Công |
|---|---|---|---|
| **Bớt lời gọi mỗi bài** | Hướng (b) đã làm: −1 mỗi bài cầu, 8,25 → 7,25 trước thẻ. Còn có thể: (1) gộp 2 lời gọi sửa tin khi bấm Lưu thành 1 (`editMessageText` kèm nút), −1 mỗi lần Lưu, tức 5 → 4 trong phần Lưu + giá; (2) ~2,25 tin trước thẻ, **chưa đọc đó là những tin gì**; nếu gộp được 1 thì −1. Làm cả hai: bắt buộc mỗi người ở tron từ 23,25 xuống ~20,25, tức −13%. | Thấp | Nhỏ |
| **Gộp/hoãn tin không gấp** | Tim và "đang gõ" (4 mỗi bài) đã tự bỏ khi đầy. Bài đăng lại đã đi sau câu trả lời (hướng c). Còn lại là tin đẩy khác (khớp khách, nhắc lịch) dùng chung 30/s; **chưa đo** lượng đó. | Thấp | Nhỏ |
| **Ưu tiên theo người + 1 tin/giây mỗi chat** | Không tăng thông lượng tổng. Nhưng chặn được 429 do giới hạn từng chat, và một người chuyển 20 bài không chiếm hết hàng. Outbox đã chia làn theo người (trần 3). Bộ giới hạn Telegram vẫn là một hàng chung. | Người chuyển dồn sẽ chờ lâu hơn, đó là chủ ý | Vừa |
| **Bot API server tự chạy** | Tài liệu chỉ nới cỡ tệp và webhook, **không nhắc gì tới tin/giây**. Không có bằng chứng là giúp được. | Thêm một dịch vụ phải vận hành | Lớn |
| **Nhiều bot chia tải** | Mỗi bot có 30/s riêng: 2 bot ⇒ 60/s, đủ cho tron 100 (cần 46–50). Nhưng mỗi môi giới phải gắn cố định một bot, đổi tên bot đổi trải nghiệm. | Rối trải nghiệm, phải đồng bộ dữ liệu | Lớn |
| **allow_paid_broadcast** | Tới 1.000 tin/giây, 0,1 Star mỗi tin vượt mức. Điều kiện: số dư ≥ 100.000 Star và ≥ 100.000 người dùng hoạt động mỗi tháng. **TrueNest không đủ điều kiện.** | — | — |

## 4. Tải thực tế (từ dữ liệu có sẵn)

**Nguồn:** `nhatot-evidence.db` (Nhà Tốt Đà Nẵng, 04–10/2026), mở chỉ đọc. Có 2.028 bài có giờ đăng gốc, của 675 tài khoản. Đã tách riêng một tài khoản đăng 36 bài.

**Cả chợ:**
- Trung vị 31 bài/ngày, cao nhất 73 bài/ngày.
- Giờ cao nhất 19 bài/giờ, 10 phút cao nhất 6 bài.
- Giờ cao điểm là 9–10 giờ sáng và 14–16 giờ chiều (giờ Việt Nam).

**Mỗi tài khoản:**

| Khung | Trung vị | p99 | Cao nhất |
|---|---|---|---|
| Giờ | 1 bài | 3 bài | 9 bài |
| 10 phút | 1 bài | 2 bài | 4 bài |
| Phút | 1 bài | 1 bài | 4 bài |

**Giả định (chưa có dữ liệu Zalo/WA thật):** môi giới chuyển qua cầu nhiều gấp 10 lần mức Nhà Tốt, vì đăng lại nhiều nhóm. Lời gọi mỗi bài lấy 23 (đủ luồng, kể cả lời gọi phụ).

| Mức | Bài/giờ lúc cao điểm (giả định ×10) | Lời gọi/giây trung bình | Đụng giới hạn nào |
|---|---|---|---|
| 2–3 môi giới | ~0,8 (nhưng một người có thể dồn 4 bài/phút) | ~0,005 | Chỉ 1 tin/giây mỗi chat, khi một người chuyển dồn ≥ 2 bài cùng lúc (cao nhất đo được 4 bài/phút) |
| 50 | ~14 | ~0,1 | Như trên |
| 200 | ~56 | ~0,4 | Như trên |
| 1.000 | ~280 | ~1,8 | Như trên. 30/s chỉ đụng khi ≥ ~65 người đăng cùng một nửa phút (tính từ tron: 30/s ÷ ~23 lời gọi/người/30 s), mà dữ liệu chưa thấy đợt nào như vậy |

**Suy ra:**
- **Trước đợt thử:** chưa cần thêm hướng nào. Nếu có thì làm "1 tin/giây mỗi chat" để không gặp 429 khi môi giới chuyển dồn.
- **Tới 1.000 môi giới:** thêm "bớt lời gọi mỗi bài" là đủ, theo giả định.
- **Nhiều bot** chỉ cần khi số đo thật cho thấy ≥ 65 người đăng trong cùng nửa phút.

## Cổng mới đề xuất, kèm cách kiểm

Thay cổng "tron 100 T_done p95 ≤ 15 s" (về toán học không đạt được) bằng:
1. **Tải thật × 100, motkenh 100** (100 bài trong 30 s, ≈ 200 bài/phút): T_done p95 ≤ 8 s. Hiện đo 7,4 / 7,6 s.
   Lệnh: `python scripts/dev/bridge_load.py --all --levels 10,50,100 --mode motkenh --label <nhanh>`
2. **Tron 100 là bài thử sức chịu**, không phải cổng tốc độ:
   - câu trả lời/thẻ chờ trong bộ giới hạn p95 ≤ 2 s;
   - vòng lặp đứng ≤ 3 s;
   - locked 0, sai thứ tự 0, outbox không còn dòng chưa gửi;
   - T_done p95 ≤ trần lý thuyết + 20%, tức ≤ 45 s. Hiện đo 35–36 s.
3. **Một người chuyển dồn 10 bài** (bài thử mới, cần giả Telegram trả 429 khi một chat vượt 1/giây): 0 lỗi 429, đủ 10 thẻ, đúng thứ tự. Chỉ đạt được sau khi làm "1 tin/giây mỗi chat".
4. **"Ăn nhầm" = 0 và sai kênh = 0 ở tron 10**, đo lại sau khi CHANNELQ gộp.

## Đo lại cổng 4 sau CHANNELQ (main f47cb707, nhánh 03d46ae0, tron 10, 2 lần)

**Kết quả: CHƯA ĐẠT.** Ăn nhầm 3 · 5, sai kênh 6 · 12, mất bước 6 · 12 trên 90.

| | Trước CHANNELQ (a95366f0) | Sau CHANNELQ |
|---|---|---|
| Bước chạy tới / 90 | 40 · ~40 | 90 · 89 |
| Mất bước | 10 · 9 | 6 · 12 |
| Thẻ/câu sai kênh | 40 · 37 | 6 · 12 |
| Ăn nhầm | 0 · 0 | 3 · 5 |
| T_done p95 | 7,0 · 6,6 s | 6,4 · 6,3 s |
| locked · sai thứ tự | 0 · 0 | 0 · 0 |

Ở bản trước, số ăn nhầm bằng 0 chỉ vì phần lớn bước không chạy tới được (40/90), nên không so trực tiếp được.

CPU 10 s trước mỗi lượt: 18% và 30,5%. Log bot không có dòng lỗi nào.

**Lỗi còn lại có một mẫu duy nhất, cả 2 lần đều vậy.** Đây là số đo trong DB, không phải do công cụ suy ra:
1. Câu hỏi của bài **Telegram** (bài "3PN · Cẩm Lệ", `source_channel` = tg), ví dụ "Giá thuê bao nhiêu một tháng ạ?" hay câu hỏi thú cưng, bị chép sang Zalo hoặc WhatsApp. Sai kênh theo đường: tg→zalo 6, rồi tg→zalo 8 + tg→WA 4. Chưa thấy chiều ngược lại.
2. Môi giới trả giá ở kênh Zalo/WA ("10 triệu") thì giá được ghi vào **nháp Telegram**. Ăn nhầm theo đường: zalo→tg 3, rồi zalo→tg 4 + WA→tg 1.
3. Vì vậy câu hỏi giá của bài Telegram không tới đúng Telegram. Mất bước rơi vào bước trả giá: B2b 3 · 4, B4b 3 · 6.

Chưa truy code chọn kênh cho câu hỏi của nháp Telegram. Việc đó thuộc phạm vi CHANNELQ.

Lệnh chạy lại: `python scripts/dev/bridge_load.py --all --levels 10 --mode tron --label <nhanh>`. Số thô ở `C:\tmp\bridgeload\out_tron_channelq_10_{1,2}.json`.

## CHATPACE và đo theo cổng mới (27/11, commit e2e46629)

**Đã làm.** Bot gửi vào một chat riêng tối đa khoảng 1 tin mỗi giây. Cho phép dồn ngắn 3 tin, và tin vào cùng một chat đi đúng thứ tự đã gửi.
- Chỉ tính các lời gọi tạo tin mới. Sửa tin, trả lời nút, thả tim, "đang gõ" và tin trong nhóm không bị giới hạn này.
- Test `tests/test_chatpace_27_11.py` dùng một Telegram giả: cho dồn 5 tin, sau đó nạp lại 1 tin/giây, vượt thì trả 429.
- Trước khi sửa, test này đỏ: có 429, và có lỗi "Rate limit hit after maximum of 2 retries", tức là tin bị mất. Sau khi sửa, test xanh.
- Tầng nhanh cộng các test giới hạn: 1235 đạt, 0 trượt.

**Giả định chưa kiểm.** Tài liệu Telegram chỉ nói khoảng 1 tin/giây và cho dồn ngắn. Hai điều sau chưa có nguồn:
- Telegram cho dồn bao nhiêu tin. Bộ đo giả định 5.
- Một album tính là 1 tin hay N tin. Bộ đo tính là 1.

Hai điều này phải kiểm trên Telegram thật.

**Đo theo cổng.** Cấu hình: làn 3, AI giả 1–2 s, API giả 0,15 s. CPU trong 10 s trước mỗi lượt đo là 18–36%, tức máy hơi bận.

| Cổng | Mức | Đo được (2 lần) | Kết quả |
|---|---|---|---|
| motkenh 100, T_done p95 | ≤ 8 s | 43,7 · 11,2 s | TRƯỢT |
| tron 100, T_done p95 (thử sức) | ≤ 45 s | 42,8 · 42,5 s | đạt |
| tron 100, môi giới trả lời chờ ở bộ giới hạn, p95 | ≤ 2 s | 0,25 · 0,42 s | đạt |
| Dồn 10 tin (10 môi giới), số lần 429 | 0 | Telegram 0 · 0, Zalo 0 · 0 | đạt |
| Đúng kênh, tron 10 trên nhánh CHANNELQ c9f8e4f1 | sai kênh 0, ăn nhầm 0 | sai kênh 0 · 0, ăn nhầm 0 · 0, mất bước 0 · 0 trên 90 | đạt |

Ghi chú cho từng dòng:
- **motkenh 100, lần 1:** có 16 lần `locked` và mất 18 bước.
- **motkenh 100 KHÔNG phải do CHATPACE.** Trong cả hai lần, bộ giới hạn theo chat không phải hoãn tin nào (`chat_paced` = 0), và thời gian chờ ở bộ giới hạn có p95 = 0.
- **motkenh 100, đối chứng tắt CHATPACE** (`--no-chatpace`): 11,2 · 11,3 s, không có lần `locked` nào.
- **motkenh 100, chậm ở đâu:** các bước cầu Zalo/WA có p95 10–13 s, còn Telegram 5 s.
- **motkenh 100, so với hôm trước:** lần đo cùng làn 3 sáng nay ra 6,2–7,6 s. Từ đó đã có hai thay đổi: gộp main (V3BRIDGE, PILOTPREP) và máy bận hơn. Chưa tách được là do cái nào: **chưa giải thích**.
- **tron 100** đo trên nhánh này, chưa có bản sửa CHANNELQ, nên vẫn có sai kênh 22 · 25 (tg→WA, tg→Zalo). Bước trả giá Telegram mất 14 · 16. Đây là lỗi CHANNELQ đã sửa ở c9f8e4f1.

**Dồn 10 tin: được và mất.** Mỗi môi giới chuyển 10 bài khác nhau trong khoảng 1 giây. Bot hiện thẻ đầu tiên, các bài sau trả "đã lưu nháp, xác nhận tin trước xong em hiện tiếp".

| | Tắt CHATPACE | Bật CHATPACE |
|---|---|---|
| Qua Telegram: số lần 429 | 159 (thử 3 môi giới) | 0 · 0 |
| Qua Telegram: tin lỗi | 76 | 0 |
| Qua Telegram: đủ 10 nháp | có | có |
| Qua Telegram: đủ 10 câu trả lời sau | — | 20–22 s |
| Qua Zalo: số lần 429 | 590 · 607 | 0 · 0 |
| Qua Zalo: tin lỗi | 203 · 213 | 0 |
| Qua Zalo: số nháp mỗi môi giới | **chỉ 7–10 nháp: mất bài** | đủ 10 |
| Qua Zalo: thẻ đầu tiên tới Zalo | 30 s | **62–65 s** |
| Qua Zalo: đủ câu trả lời | — | 50–86 s |

**Cái giá của CHATPACE với cầu (sửa 28/11).** Bản trước ghi "mỗi bài đăng lại khoảng 7 tin" là **sai**: 7 là số lời gọi Telegram, kể cả thả cảm xúc và "đang gõ". Đọc vết thì mỗi bài Zalo chỉ có 3–4 tin nhắn vào chat: album đăng lại (dòng nguồn nằm trong chú thích), câu "Đã nhận ảnh…", rồi thẻ hoặc câu "đã lưu nháp" kèm thẻ gửi lại, cộng thêm câu gợi ý ngẫu nhiên khoảng 30% số lần. Bộ giới hạn tính một album là một tin, không tính thành N tin.

**30 giây thiếu nằm ở đâu.** Thẻ đầu tới lúc 62–65 s không phải vì tin xếp hàng trong chat. Vết `per_broker` của don10 cho thấy làn cầu mở theo từng đợt 3 môi giới: thẻ đầu tới lúc 7 / 38 / 64 / 87 s. Nguyên nhân là trần 3 làn: mỗi làn giữ một môi giới tới hết 10 bài (~28 s, vì album phải chờ nhịp ~1 tin/giây của chat), nên môi giới thứ 4–10 chờ trọn đợt trước. Khi làn đã mở, thẻ tới sau ~6–7 s, xếp sau ~5 album và 3 câu báo cùng chat. Phần đó là phụ.

**Cách sửa đã chọn (28/11), rẻ nhất mà đạt cổng:**
1. LANEFAIR (`broker_clients/feat_match.py`): hết làn mà có môi giới khác đang chờ thì làn đang chạy làm xong một bài rồi nhường; môi giới chờ lâu nhất được mở trước. Trong một môi giới, bài vẫn nối tiếp và đúng thứ tự. Không cắt tin, không đổi bộ giới hạn. Thẻ đầu: 62–87 s → 11–12 s (cổng ≤ 15 s).
2. BRIDGEMERGE (`intake/feat_intake.py`): câu "đã lưu nháp…" nằm ở đầu thẻ gửi lại qua cầu, một tin thay hai. Bỏ câu gợi ý ngẫu nhiên cho bài cầu. Kết quả: tối đa 3 tin một bài.

Không chọn ưu tiên thẻ trong cùng chat, vì vết cho thấy thời gian chờ trong chat chỉ 6–7 s; phần lớn thời gian mất ở chỗ chờ làn.

Lệnh chạy lại:
- `bridge_load.py --all --mode don10 --don-ch zalo --levels 10 [--no-chatpace]`
- `--mode motkenh --levels 100`
- `--mode tron --levels 100`

Số thô nằm ở `C:\tmp\bridgeload\out_*_{chatpace,nochatpace,channelq4}_*.json`.
