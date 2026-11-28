# Bảng trạng thái dở theo môi giới còn lại sau CHANNELQ (27/11/2026)

Chỉ đọc code, không chạy. Nhãn: [XM] = đã xác minh bằng code; [TB] = thiếu bằng chứng.
Đã tách (không liệt kê lại): `confirming`, `confirming_queue` (`core/confirm_channel.py`); `clear_pending_steps` đã bỏ qua `_buffers[uid]` của kênh khác (`core/utils.py:641-649`) [XM].
Cầu Zalo/WA bắt đầu bước bằng 2 đường: `handle_bridge_forward` (`intake/feat_bridge.py:160`) bơm Update giả có nhãn forward vào hàng đợi chung, và `handle_bridge_answer` (`:350`) bơm tin chữ/callback `bridge:<kênh>:` của chính môi giới. Cả hai chạy qua handler Telegram thường nên mọi `ctx.user_data[...]` hoạt động y như Telegram [XM].

## A. Khoá user_data (PENDING_STEP_KEYS + khác)

| Trạng thái | Ghi / đọc | Bắt đầu từ Zalo/WA? | Đề xuất | Rủi ro nếu giữ chung |
|---|---|---|---|---|
| `awaiting` (hỏi trường thiếu; có `listing_id`) | ghi `intake/feat_intake.py:3676,5537,5518`; đọc `:1476,5846,6325`, `bot.on_text` | CÓ [XM]: bài Zalo thành thẻ, bấm lưu thì hỏi trường thiếu/tuỳ chọn; trả lời qua `handle_bridge_answer` | TÁCH (khoá `awaiting:<kênh>`, kênh suy từ `source_channel` của `listing_id` qua `confirm_channel.channel_of_listing`). Có thể giữ 1 slot rồi kiểm kênh khi đọc, nhưng tách sạch hơn. | 1 slot/môi giới: câu hỏi Zalo bị ghi đè bởi câu hỏi Telegram (mất bước), hoặc chữ gõ bên Telegram thành câu trả lời của bài Zalo (và ngược lại). `awaiting.field=="photos"` còn nuốt ảnh của kênh kia (`:6146,6325`) [XM]. Nằm trong KEPT_KEYS và DRAFT_STEP_KEYS. |
| `optional_followup` | ghi `:3675` (đi cùng `awaiting`); đọc gần `:7026` | CÓ (cùng đường `awaiting`) [XM] | TÁCH cùng `awaiting` (hoặc gộp vào trong `awaiting`) | Lệch pha với `awaiting` nếu chỉ tách một trong hai. |
| `editing` (sửa 1 trường căn) | ghi `listings/feat_listings.py:1093`; KEPT_KEYS | CÓ THỂ: callback `editval:` chạy được qua cầu (`settle_question`, `feat_bridge.py:~230`) [XM], nhưng chưa lần hết đường `edit*` bắt đầu bước từ cầu [TB] | TÁCH nếu bắt đầu được từ cầu; có `listing_id` nên suy kênh được | Giống `awaiting`: chữ ở kênh A thành giá trị sửa của căn kênh B. |
| `dup_check` (hỏi trùng căn, bản RAM) | ghi `:4284,4465`; KEPT_KEYS, DRAFT_STEP_KEYS | CÓ [XM]: tin Zalo lưu thẻ rồi hỏi trùng | TÁCH hoặc bỏ dần: câu hỏi thật là hàng `listing_duplicate_holds` có token (`:4270-4283`) [XM] | Slot đơn bị ghi đè khi hai kênh cùng hỏi trùng; `/huy` xoá `dup_check` mọi kênh (`core/utils.py:603-625`) [XM]. |
| `dup_questions` (dict theo `message_id`) | ghi `:4316`, đọc `:4118,4405,4462`; KEPT_KEYS | CÓ | GIỮ CHUNG: đã khoá theo tin nhắn, không xung đột slot [XM] | Thấp. |
| `dup_confirmed` | ghi `:4761` | CÓ gián tiếp [TB] | GIỮ CHUNG (cờ ngắn, xoá khi `/huy`) | Cờ toàn cục có thể "đã xác nhận" nhầm bài kênh kia [TB]. |
| `imgdup_check` | ghi `:4895,4985`; KEPT_KEYS | CÓ [XM] | GIỮ CHUNG: code ghi chú chỉ là tương thích ngược, nguồn thật là hold DB (`:4893`) [XM] | Thấp. |
| `stray_photo` / `stray_photos` (ảnh lạc, dict theo `listing_id`) | ghi `:808,855,898`; KEPT_KEYS | CÓ [XM] | GIỮ CHUNG: đã dict theo `listing_id`; `stray_photo` đơn chỉ là bản "mới nhất" cũ (`:790-800`) [XM] | `stray_photo` đơn bị ghi đè khi 2 kênh; dict thì an toàn. |
| `forward_join` (ghép ảnh forward với chữ) | ghi `:1298` (`_forward_state` có `source`), đọc `:2950` | CÓ [XM] | GIỮ CHUNG slot nhưng kiểm kênh khi đọc: state đã chứa `source` (`:1292`), chỉ cần so `of_source(state["source"])==current()`; sửa nhỏ | Ảnh forward Telegram ghép nhầm với chữ forward Zalo hoặc ngược lại. KEPT_KEYS. |
| `bridge_same_lot` | ghi `intake/feat_bridge.py:197`, hết hạn 60 giây | CHỈ từ cầu [XM] | GIỮ CHUNG: chỉ cầu viết, kèm `src_ref`, TTL 60 giây | Rất thấp; không lưu kênh, hai cầu cùng lúc trong 60 giây là hiếm [TB]. |
| `onboarding`, `onboarding2`, `onboarding_resume`, `editing_contact` | ghi `:3724`, `bot.py:952-972` | KHÔNG [TB]: hỏi SĐT môi giới mới, thao tác ở Telegram; `onboarding_resume` mang `listing_id` bài dở có thể đến từ Zalo | GIỮ CHUNG (hồ sơ cá nhân) | Bài Zalo chờ sau onboarding vẫn tiếp tục [TB]. |
| `editing_post` | ghi `listings/feat_write.py:691,726`; đọc `bot.py:1003` | KHÔNG: mở từ nút/mini app [TB] | GIỮ CHUNG | Thấp. |
| `web_photo_target` | ghi `:2730` (deep-link mini app); đọc `:1498,2529`, `bot.py:942` | KHÔNG [XM] | GIỮ CHUNG | Ảnh bridge trong 600 giây bị nhận làm ảnh căn web: `accept_context` `:1498` không phân kênh [XM]. Nên cho bỏ qua khi ảnh có nhãn bridge. |
| `adding_photos` | ghi `listings/feat_listings.py:793` | KHÔNG (nút danh sách căn) [XM] | GIỮ CHUNG | Như trên, nuốt ảnh bridge khi đang chờ [TB]. |
| `renter_posts`, `renter_fixes` | ghi `:1367,1375,1402` (dict token, 8/5 mục) | CÓ [XM] | GIỮ CHUNG: đã khoá theo token trong nút | Không đè nhau. |
| Nhóm bước nhập chữ/nút khác: `guided`, `adding_client`, `adding_note`, `editing_client`, `adding_deal`, `editing_deal`, `refresh_discount`, `adding_template`, `relaying`, `client_extra_req`, `viewing_feedback`, `send2client`, `photo_delete`, `scheduling`, `deal_new`, `receipt_pending`, `bill_picks`, `enrich`, `enrich_ctx` | `broker_clients/*`, `account/feat_payment.py:150`, `listings/*` | KHÔNG: mở từ nút/menu Telegram hoặc mini app [XM điểm ghi; chưa kiểm nút nào được mirror sang Zalo] | GIỮ CHUNG | Rủi ro chính: môi giới đang ở các bước này mà có câu hỏi Zalo, chữ trả lời bị bước này nuốt vì `bot.on_text` định tuyến theo thứ tự khoá (mục D). |
| `_paste_keep_notice` | ghi `core/utils.py:664,675` | Gián tiếp (do `/huy`) [XM] | GIỮ CHUNG (thông báo 1 lần) | Thấp. |

## B. Dict module (RAM, mất khi khởi động lại)

| Trạng thái | Ghi / đọc | Từ Zalo/WA? | Đề xuất | Rủi ro |
|---|---|---|---|---|
| `_buffers[uid]` (gom chữ+ảnh ra thẻ) | `core/utils.py:425`; ghi `intake/feat_intake.py:2474,2802,5243,5999,6387`; nhãn `forward_source` gắn lúc tạo | CÓ [XM]: mọi tin cầu đi qua đây | TÁCH (khoá `(uid, kênh)`). LỚN NHẤT còn lại | 1 slot/uid. `:2931-2943`: chữ vào buffer album-có-ảnh-chưa-có-chữ KHÔNG kiểm kênh; `forward_source` chỉ đặt nếu còn rỗng, nên chữ Telegram gõ trong 5 giây sau album Zalo bị trộn vào bài Zalo (nhãn kênh sai); buffer mới ghi đè buffer cũ (`:2474,2577...`) có thể mất bài [XM]. `/huy` đã tách. |
| `_media_groups` (khoá `uid:mgid`) | `core/utils.py:562`; `album_collecting(uid)` `:569` quét theo uid | CÓ (cầu tự sinh `media_group_id`, `feat_bridge.py:152`) [XM] | GIỮ CHUNG: nhóm tách theo `media_group_id`; chỉ `album_collecting` (theo uid) gộp kênh [XM] | `album_collecting` báo đang gom album dù album ở kênh kia; tác động trễ/đổi nhánh [TB]. |
| `_addphoto_pending[uid]` | `core/utils.py:588` | KHÔNG (chỉ qua `adding_photos`) | GIỮ CHUNG | Thấp. |
| `_intake_refused_at[uid]` (cửa sổ ảnh sau tin bị từ chối) | `core/utils.py:566`, ghi `:1361` | CÓ | GIỮ CHUNG hoặc khoá `(uid, kênh)` | Bài bị từ chối ở Zalo mở cửa sổ ảnh cho ảnh Telegram [TB: chưa đo]. |
| `_album_video_captions` | `intake/feat_intake.py:6110` | CÓ | GIỮ CHUNG (khoá theo album) | Thấp. |

## C. Bảng DB

| Trạng thái | Cột kênh? | Từ Zalo/WA? | Đề xuất | Rủi ro |
|---|---|---|---|---|
| `paste_drafts` (chữ/ảnh giữ lại, ảnh lạc) | CÓ `forward_source` (`db/core.py:137`) [XM] | CÓ | GIỮ CHUNG (đã gắn kênh; nơi đọc dùng `forward_source`/`channel_of_source`, ví dụ `feat_intake.py:2134,2900`) | Chỗ hỏi "ghép ảnh vào bài nào" không lọc kênh vẫn đề xuất bài kênh kia [TB: chưa quét hết `photo_choice_targets`]. |
| `paste_photo_holds` | CÓ `forward_source` (`db/paste_drafts.py:123-137,414`) [XM] | CÓ | GIỮ CHUNG | Như trên. |
| `listing_duplicate_holds` | KHÔNG cột kênh (`db/core.py:160`); có `draft_id`/`chat_id`, kênh suy qua listing [XM] | CÓ | GIỮ CHUNG (bền, nhiều dòng/môi giới) | Thấp. |
| `summary_card_listing_links` | KHÔNG; khoá theo `message_id` nên mỗi thẻ độc lập (`db/core.py:186`) [XM] | CÓ | GIỮ CHUNG | Thấp; `message_id` bridge là số ảo `_update_ids` nhưng chỉ dùng để trả lời [TB]. |
| `bridge_sessions` | CÓ, khoá có `channel` (`db/bridge.py:93-131`) [XM] | Chỉ cầu | Đã tách | — |
| `bridge_relay_out`, `bridge_source`, `bridge_review_notice`, `bridge_text_wait` | relay_out/source có kênh; review_notice/text_wait theo `draft_id` [XM] | Chỉ cầu | GIỮ CHUNG | Thấp. |
| `review_queue` (`intake/review_queue.py:124`) | suy kênh từ `channel_of_source`; `tg_listings.source_channel` (`db/core.py:19`) [XM] | CÓ | GIỮ CHUNG | Thấp. |
| `bot_user_state` (lưu KEPT_KEYS) | JSON/người | — | Nếu tách `awaiting:<kênh>` phải thêm vào `KEPT_KEYS` (khoá confirm đã tự thêm qua `_CONFIRM_KEYS`; khoá mới phải làm tay) | Quên thì mất bước khi khởi động lại. |

## D. Rủi ro chéo kênh còn lại (ưu tiên)

1. `_buffers[uid]` một slot, chữ nối buffer album không kiểm kênh (`feat_intake.py:2931-2943`): mất bài hoặc nhãn kênh sai. [XM]
2. `awaiting` (+`optional_followup`) một slot: chữ ở kênh nào cũng thành câu trả lời; ảnh bị nuốt (`:6325`). [XM]
3. `forward_join` slot đơn, có sẵn `source` để kiểm kênh khi đọc (sửa nhỏ). [XM]
4. `dup_check` bản RAM slot đơn (thật nằm ở `listing_duplicate_holds`). [XM]
5. `web_photo_target` / `adding_photos` nuốt ảnh bridge trong cửa sổ chờ. [TB]
6. `bot.on_text` định tuyến theo thứ tự khoá (`bot.py:942-1030`): bước nhập chữ khác nuốt chữ trả lời từ Zalo. Hướng: câu trả lời cầu ưu tiên hơn các bước nhập chữ; cần đọc kỹ `on_text` trước khi sửa. [TB]

## Kết luận tách luồng

TÁCH: `_buffers`, `awaiting` (+`optional_followup`), `editing` (nếu bắt đầu được từ cầu), `dup_check` (bản RAM); `forward_join` kiểm kênh khi đọc là đủ.
GIỮ CHUNG (đã tự độc lập hoặc chỉ Telegram/mini app): `dup_questions`, `stray_photos`, `imgdup_check`, `renter_*`, `bridge_same_lot`, mọi bước nút/menu (clients, deals, scheduling, onboarding, adding_photos, web_photo_target) và các bảng DB.

## Phần 2 đã làm (27/11, điều phối OK)

Cơ chế: kênh GỐC của tin (Telegram / tin qua cầu Zalo, WA / bài chuyển tiếp mang nhãn
"Zalo", "WhatsApp") quyết định ô trạng thái. `core/confirm_channel.py`:
- `ChannelUserData`: các khoá `awaiting`, `optional_followup`, `editing`, `dup_check`,
  `forward_join`, `adding_photos`, `web_photo_target` có một ô cho mỗi kênh. Telegram giữ tên
  cũ; Zalo/WA dùng `<khoá>:<kênh>`.
- `ChannelBuffers`: bộ gom 5 giây theo (môi giới, kênh); Telegram giữ khoá `uid`.

| Mục | Trước | Sau | Test |
|---|---|---|---|
| `_buffers` | chữ Telegram nối vào lô Zalo | mỗi kênh một lô, /huy chỉ dừng lô kênh gõ | TestBasketPerChannel |
| `awaiting` | chữ kênh nào cũng thành câu trả lời | chỉ chữ cùng kênh | TestAwaitingPerChannel |
| `editing` | chữ Zalo sửa giá căn đang sửa trên Telegram | chỉ Telegram | TestEditingPerChannel |
| `dup_check` | một ô | ô theo kênh; trả lời từ kênh khác dọn đúng ô | TestDupCheckPerChannel |
| `forward_join` | bài Telegram ghi đè cặp chữ-ảnh Zalo | mỗi kênh một cặp | TestForwardJoinPerChannel |
| `adding_photos` [TB→XM] | ảnh Zalo gắn vào căn Telegram (đo: `['t1','zloose']`) | tách | TestPhotoStepsPerChannel |
| `web_photo_target` [TB→XM] | ảnh đơn: không nuốt; album Zalo: nuốt (`['t1','za1','za2']`) | tách | TestPhotoStepsPerChannel |
| /huy qua cầu | chữ thường, không phải lệnh | gắn thực thể lệnh, chạy cmd_cancel ở đúng kênh | TestBridgeHuyCommand |
| Cầu chép tin | mọi tin của bot sang phiên Zalo đang mở | việc của kênh nào chỉ sang phiên kênh đó; job không gắn kênh giữ cách cũ | TestRelayOnlyToTheWorksChannel + test_bridgefix2 test_3 |

Không có lối "trả lời (reply) vào câu hỏi Zalo trên Telegram": bảng relay của cầu gắn cả tin
của luồng Telegram vào Zalo khi phiên mở (lùi `active_channel`), nên không làm bằng chứng kênh được.

## Phần 2b — A (reply/nút), /huy (c), quyết định Y (27/11)

| Mục | Trước | Sau | Test |
|---|---|---|---|
| Reply trên Telegram vào bản sao câu hỏi Zalo/WA | coi như tin Telegram | trả lời bài kênh đó, hàng chép đóng (`close_replied_copy`) | channelq2 TestTelegramReplyToBridgeCopy |
| Gõ thẳng (không reply) | — | tin Telegram mới, câu Zalo vẫn mở | như trên |
| Nút trên bản sao câu Zalo/WA | origin telegram | origin kênh đó (`channel_for_message`) | m5 5b, bridgefix b, channelq2 |
| /huy gõ trên Zalo/WA, ngoài phiên | bị bỏ (ignore_chat) hoặc nối vào lô | tới bot, không mở phiên; lô gom huỷ im lặng như BO; câu "đã huỷ" sẵn có về đúng kênh 1 lần, không hiện Telegram | channelq3_huy (Python + WA), zalo_bridge/test_channelq.js |
| Câu của việc Telegram khi phiên Zalo mở (Y) | chép sang Zalo | không chép | bridgeack Q1 (mới: test_q1_telegram_post_is_not_mirrored_to_zalo) |

Test đổi theo Y (Khanh 27/11 tách 3 luồng + chọn A; điều phối chọn Y 27/11): bridgeack_fix_25_11 Q1/Q2, bridgefix_r3_25_11 — Q2/r3 đi qua cầu thật (update gắn kênh, bước chờ ở ô Zalo), Q1 dùng nhãn forward "Zalo" + khoá hàng chờ theo kênh.
Câu gợi ý "bấm Trả lời vào tin này" bên Telegram: KHÔNG có câu sẵn; không thêm câu mới.
Còn lại: câu hỏi "huỷ cả tin đang giữ?" (offer_cancel_all_held, có nút) vẫn ở Telegram; thứ tự `on_text` (bước chữ khác của Telegram) chưa đo.

## Phần 3 — thử WA staging 27/11 07:05–07:10, C1, câu hỏi lại theo nhãn, KeyError BRIDGELOAD

| Mục | Trước | Sau | Test |
|---|---|---|---|
| (a) Mã liên kết / HUY LINK / LUU / BO khi phiên WA mở | gửi sang bot như câu trả lời | cầu xử lý trước nhánh phiên (Zalo vốn xét mã trước; nay cả từ khoá) | channelq5 wa_*, channelq3 HUY LINK, test_channelq.js |
| (b) Phiên mở, tin cuối "Đã lưu ✅", không câu hỏi/thẻ mở | chữ gõ thành câu trả lời, bài mới mất | `nothing_waiting`: cầu gom như bài mới (WA + Zalo) | channelq5 after_saved_*, test_channelq.js nothing_waiting |
| (c) C1 — câu bot khi làm việc của Zalo/WA | chỉ loại `relay_as` + cần phiên | mọi câu về kênh của việc (`relay_channel_hint`), không cần phiên; Telegram/job trần không chép; vế "…, hoặc bấm ☰ Trang chính…" bị cắt thay vì bỏ cả câu | channelq5 TestEveryMessageOfBridgeWorkGoesBack |
| Câu hỏi lại nội thất | chữ gõ cứng lệch nút | lấy nhãn từ `_missing_choices` (cùng nguồn nút); gõ đúng nhãn nút = chọn nút | channelq3 TestReaskTextMatchesButtons |
| KeyError 'confirming' `_process_buffer` | bài thứ hai bị bỏ | thẻ đóng giữa chừng → bài ra thẻ đường thường | channelq4_race (telegram + zalo) |

Câu chờ ảnh của bài chữ từ Zalo/WA — điều phối chọn A 27/11: Zalo/WA nhận đúng một câu là câu giữ bài (đủ 10 phút + 5 ngày + Hủy), bỏ câu "Đã nhận tin, … gửi ảnh trong 10 phút nhé." của khung 25/11 (giữ mark_text_wait_sent); Telegram như cũ. Test đổi: bridgefix_25_11 (K1 morning, K1 đếm, E5), bridgefix2_27_11 test_4. Câu "Em nhận bài (chuyển tiếp từ …) … đang đọc" bị bộ lọc "chuyển tiếp từ" bỏ, không trùng câu báo nhận của cầu.
Nút "Đã xử lý bên <kênh>" (bdone:) trên Telegram: câu trả lời ở lại Telegram (bridgefix2_m5 5c).

## Phần 4 — thử WA thật staging 27/11 09:54–09:56 + BRIDGELOAD tron 10 (main f47cb707)

| Mục | Trước | Sau | Test |
|---|---|---|---|
| Câu "5 bài chờ ảnh… bỏ bài cũ nhất?" trên WA/Zalo | không có lựa chọn (cầu chỉ chép nút cfm:save:/editval:) | thêm đúng các nút thoát của bài đang giữ: paste:capyes/capno/cancel/cancelyes/cancelno (BRIDGE_KEPT_PREFIXES); paste: khác (pick, fix, notthis, pg, merge, conflict, cancelall/kind) vẫn không lên cầu (F1 25/11) | channelq6, bridgefix_25_11 F1 |
| Số trơn khi câu mới nhất không chứa số đó | — | KHÔNG đổi: BRIDGEOPEN 26/11 luật 3 (test chấp nhận Khanh duyệt) ghim "liệt kê như cũ"; muốn "chỉ nhắc câu mới nhất" thì cần Khanh duyệt đổi luật 3 | test_bridgeopen_26_11, test_bridgereply_24_11 |
| "Đã huỷ liên kết" (WA, Zalo, TG), "bị xoá" (pairing.js) | chính tả cũ | "hủy" / "xóa"; test_display_xoa_spelling quét thêm whatsapp_bridge, zalo_bridge | test_display_xoa_spelling |
| Nút có mã căn của kênh khác bấm trên bản sao câu Zalo/WA | tính theo kênh bản sao → câu hỏi giá nháp TG sang Zalo/WA, giá Zalo ghi vào nháp TG | theo kênh của căn trong nút | channelq7 *_tapped_on_a_*_copy |

Lỗi 2 ngoài đời ("2" nhắc 2 câu cũ) do lỗi 1: câu mới không có lựa chọn nên không phải câu mở; khi có lựa chọn, "2" trả lời nó (luật 3 sẵn).
BRIDGELOAD: bộ đo bấm nút TG trên tin bot gửi cuối (LAST_MSG), thường là bản sao câu cầu; Telegram thật chỉ có nút trên chính thẻ của nó. Code nay chịu được cả hai.
