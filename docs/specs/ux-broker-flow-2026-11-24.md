# UX luồng bot môi giới (24/11/2026)

Nguồn: bản rà `.coord/btnlock/flow-review.md` (commit e22394c0). Phiên này làm mục 1, 3, 5, 6, 7, 13
(điều phối đổi phạm vi 24/11: mục 4, 8, 12, 14, 16-22 sang phiên ux-broker-rest); BTNLOCK giữ mục 2, 9, 10, 11, 15 và
phần khoá nút. Bot môi giới chỉ tiếng Việt, xưng hô theo `get_pronoun`.
Test chấp nhận: `tests/acceptance/uxflow/` (luật R21: Codex không sửa, không đổi tên, không skip).

## Lượt A: điểm nặng (mục 1, 3, 6, 7; mục 5 chờ BTNLOCK P9 gộp main vì cùng hàm `send2client:chose`)

### A1. Đổi khu vực trên thẻ tóm tắt không còn là ngõ cụt (mục 1)
Hiện trạng (intake/feat_intake.py `change_area_cb`, nhánh `awaiting_area` trong xử lý chữ): tin thẻ bị sửa thành câu
hỏi 0 nút; gõ gì không phải tên quận cũng lặp "Em chưa nhận ra…", kể cả "đúng rồi"; chỉ `/huy` thoát.
Luật mới:
- Câu hỏi giữ chữ cũ ("{Pn} muốn đổi sang quận/khu vực nào ạ? (VD: …)") và có nút: mỗi quận trong
  `cities.button_districts(<thành phố của căn>)` (Đà Nẵng: Hải Châu, Sơn Trà, Ngũ Hành Sơn, Thanh Khê, Cẩm Lệ) +
  "↩ Giữ nguyên". Tổng ≤ 6 nút, ≤ 3 nút một hàng (`tgkit/keyboard_policy.py`). Thành phố có hơn 5 quận nút thì
  cắt còn 5 quận đầu.
- Bấm một quận = như gõ tên quận đó: ghi `location` như nhánh gõ chữ hiện có, rồi hiện lại thẻ tóm tắt đầy đủ nút
  (sửa chính tin câu hỏi thành thẻ, ghi nhận liên kết thẻ như `reply_summary`).
- Bấm "↩ Giữ nguyên": bỏ trạng thái `awaiting_area`, không ghi gì, hiện lại thẻ tóm tắt đầy đủ nút.
- Đang chờ khu vực mà gõ một câu xác nhận (`_CONFIRM_WORDS`, ví dụ "đúng rồi"): coi như Giữ nguyên rồi xử lý câu
  xác nhận như bình thường (lưu tin).
- Gõ chữ không nhận ra quận: câu "Em chưa nhận ra…" giữ nguyên chữ nhưng kèm lại đúng bộ nút ở trên.
- Callback mới giữ dạng `cfm:<động từ>:<mã căn>` để `stale_summary_card_guard` vẫn chặn thẻ của căn đã xử lý
  (thêm tiền tố mới vào `SUMMARY_CARD_PREFIXES` và `bot._INTAKE_CALLBACK_PREFIXES`). Nút quận mang số thứ tự trong
  danh sách quận, không mang tên quận (giới hạn 64 byte).

### A2. Nút "Bỏ qua" ở tin "Đã lưu ✅" (mục 3)
Hiện trạng (listings/feat_listings.py `edit_cancel_cb`, nút tạo ở feat_intake.py "Bỏ qua" = `editcancel:<id>:0:s:a`):
bấm lần một xoá trạng thái rồi im lặng; bấm lần hai thay tin lưu bằng chi tiết căn.
Luật mới:
- Nút "Bỏ qua" của tin lưu có callback riêng (không dùng chung `editcancel:`), để luồng sửa căn không đổi.
- Bấm: xoá `optional_followup` + `awaiting` của căn đó như cũ, rồi sửa chính tin thành
  "Đã lưu ✅ (<tên căn>)\n\nEm bỏ qua phần điện nước nhé." (tên căn = dòng đầu `listing_line`, như tin lưu), giữ
  nút "➕ Nhập tiếp" / "✅ Xong", bỏ nút "Bỏ qua".
- Bấm lại khi không còn gì để bỏ qua: chỉ `q.answer("Em đã bỏ qua phần này rồi ạ.")`, không sửa tin, không gửi tin.

### A3. Sửa deal (mục 6)
Hiện trạng (broker_clients/feat_deals.py): chỉ một khoá `editing_deal`; nút "✅ Lưu" là `deal:save` cho mọi bản xem
trước, nên Lưu ở bản xem trước CŨ lưu giá trị của bản MỚI. Lưu xong chỉ còn "Đã sửa ✓" + nút Hoa hồng.
Luật mới:
- Mỗi bản xem trước có mã riêng trong callback của "✅ Lưu" và "❌ Hủy" (ví dụ `deal:save:<n>`, `deal:nosave:<n>`,
  n tăng dần trong phiên). Chỉ bản xem trước MỚI NHẤT còn hiệu lực.
- Bấm Lưu ở bản cũ (hoặc callback cũ `deal:save` không mã): không ghi gì, sửa tin đó thành
  "Bản xem trước này đã cũ, {pn} bấm Lưu ở bản mới nhất nhé." và bỏ nút; không đụng trạng thái của bản mới.
- Bấm Hủy ở bản cũ: không xoá trạng thái của bản mới; sửa tin cũ thành "Đã hủy thay đổi." như hiện nay.
- Lưu xong: sửa tin thành "Đã sửa ✓" + một dòng trống + nội dung thẻ deal (như `deal_edit_card`: khách — căn,
  Hoa hồng, Phí sàn nếu có, Ngày chốt, Ghi chú) và bàn phím của thẻ deal (sửa hoa hồng / ngày / ghi chú, Xóa,
  Quay lại). Dùng chung hàm dựng thẻ với `deal_edit_card`, không chép.
- Phần bấm 2 lần của `deal:delok` / `deal:st` là của BTNLOCK (P7, P8): không đụng.

### A4. Kết quả khớp quá 3 căn (mục 7)
Hiện trạng (broker_clients/feat_clients.py `_match_hits_content`): mỗi căn một hàng "n. Gửi cho khách"; quá 6 nút thì
`cap_rows` cắt còn 3 căn + nút mở app, căn 4-5 chỉ gửi được qua app.
Luật mới:
- Một trang 3 căn. Chữ: "Em tìm được <b>N</b> tin phù hợp với <b>{tên}</b> (1-3):" rồi chỉ các dòng căn của trang
  (đánh số theo cả danh sách: trang 2 bắt đầu "4."). Cuối: "{Pn} bấm số để gửi cho khách nhé 👇".
- Nút: một hàng "Gửi 1" "Gửi 2" "Gửi 3" (mỗi nút `client:send:<khách>:<căn>` như cũ); còn căn sau thì
  "➡️ Thêm K tin" (K = số căn còn lại sau trang); trang 2 trở đi có "⬅️ Tin 1-3" (hoặc trang trước tương ứng);
  rồi các hàng tin ẩn (nháp/căn cũ) như cũ, "👀 Xem khách", "☰ Trang chính". Quá 6 nút thì bỏ theo thứ tự:
  "☰ Trang chính", rồi các nút tin ẩn (dòng chữ tin ẩn vẫn giữ). Nút Gửi và nút chuyển trang không bao giờ bị cắt.
- Chuyển trang sửa chính tin, giữ chế độ "Hiện cả căn cũ" nếu đang bật. N ≤ 3: không có nút chuyển trang.
- Lời mời cập nhật hàng (`enrich:start` / `enrich:later`) vẫn theo luật cũ, chỉ ở trang 1.

### A5. "Khách chọn căn" chỉ ghi khi có giờ hoặc khi MG bảo lưu (mục 5; làm trên main 01afd585 có BTNLOCK P9)
Hiện trạng (broker_clients/feat_sendclient.py `s2c_chose`): bấm căn là ghi ngay trạng thái khách "Chờ chốt xem"
(`raise_client_status(..., "pending_viewing")`), `record_client_choice`, `link_listing`; nút "❌ Hủy" chỉ mở thẻ khách,
không hoàn lại.
Luật mới:
- Bấm căn: không ghi gì vào DB. Vẫn kiểm khách đã hủy (đọc, không ghi) và trả câu "Khách này đã hủy." như cũ.
  Giữ luật P9: đánh dấu câu hỏi đã trả lời (`followup_answered`), đặt `awaiting_dt`.
  Chữ: "{Tên khách} chọn căn {dòng đầu listing_line} đúng không ạ? {Pn} gõ giờ đi xem (vd: mai 9h)."
  (tên khách và tên căn qua `client_html`). Nút: [🕓 Chưa có giờ, lưu căn đã chọn] [❌ Hủy].
- Gõ giờ hợp lệ: ghi lựa chọn (`record_client_choice`, `link_listing`) rồi đặt lịch như hiện nay (trạng thái
  "scheduled"). Giờ sai / đã qua: hỏi lại như cũ, chưa ghi gì.
- "Chưa có giờ, lưu căn đã chọn": ghi `raise_client_status(..., "pending_viewing")`, `record_client_choice`,
  `link_listing`, `touch_contact`; xoá `awaiting_dt`; sửa tin thành
  "Đã ghi: {Tên khách} chọn căn {tên căn} ✓ Khi có giờ xem {pn} bấm Đặt lịch nhé." + [📅 Đặt lịch xem]
  (callback đặt lịch từ khách đang có, `vw:c:<khách>`) + [👀 Xem khách].
- "❌ Hủy": không ghi gì, xoá phiên `send2client`, sửa tin thành "Đã hủy, chưa ghi gì ạ." + nút mở thẻ khách.
- Bấm lần hai lên tin cũ: theo P9 (đã xử lý rồi), không ghi lần hai. Callback mới ≤ 64 byte.

### A6. Mọi chỗ hiện danh sách căn khớp đều chia trang như A4 (mục 7, phần còn lại; điều phối 24/11)
Hiện trạng: A4 chỉ áp cho `client:match` từ thẻ khách. Ba chỗ khác gọi `_run_match_and_show` / `_show_match_results`
không có `match_page_size` nên vẫn cắt 5 căn còn 3 nút + nút app: "➡️ Bỏ qua, tìm luôn" sau lưu khách mới
(`clients:extrareq:skip:`), gõ yêu cầu thêm cho khách vừa lưu (`client_extra_req`), "Để sau" ở lời mời cập nhật hàng
(`enrich:later`).
Luật mới: cả ba chỗ (và mọi chỗ sau này) hiện đúng kiểu A4: trang 3 căn, "(1-3)", nút Gửi, "➡️ Thêm K tin",
"⬅️ Tin 1-3", cùng thứ tự bỏ nút. Ưu tiên một chốt chung: phân trang là mặc định của `_run_match_and_show`, không
truyền lại ở từng nơi gọi. Chuyển trang phải ra tiếp đúng danh sách đó (cùng từ khoá yêu cầu thêm nếu có).

## Lượt B: mục 13 (Khanh quyết 24/11: một tin mỗi căn)

### B1. Tin hỏi sau buổi xem với khách TrueNest: một tin mỗi căn, bỏ câu "Buổi xem có diễn ra không?"
Hiện trạng (reminders/feat_remind_viewings.py `run` nhánh `truenest`, `_tn_happened_text/_markup`, `_send_nudge`;
broker_clients/feat_viewings.py `vw_outcome_happened`): tin đầu hỏi "Buổi xem có diễn ra không ạ?" [✅ Có, đã xem]
[🚫 Khách không đến] [❌ Hủy lịch]; bấm Có mới gửi N tin hỏi từng căn (`home_question`). 1 căn = 2 tin + 2 chạm.
Luật mới:
- Lần hỏi đầu (2 giờ sau giờ xem) và lần nhắc khi chưa có câu trả lời nào: gửi thẳng một tin cho mỗi căn chưa có kết
  quả (tối đa 5 căn như nhắc hiện nay). Chữ mỗi tin: "💬 {hôm nay/hôm qua…} {pn} dẫn {khách} (khách từ TrueNest) đi
  xem căn {tên căn}. Khách thế nào ạ?"; lịch nhiều căn thêm " (căn i/N)" sau tên căn. Lần nhắc giữ dòng
  "Nhắc nhẹ: …" ở đầu tin căn đầu như nay.
- Nút mỗi tin (≤ 6 nút, ≤ 3 một hàng, nhãn vừa `ROW_LABEL_LIMIT`):
  hàng 1 [🔑 Chốt] [⏳ Sắp chốt] [🤔 Cân nhắc] (`dol:closed|closing|considering:<lịch>:<i>`),
  hàng 2 [👋 Loại] (`dol:dropped:<lịch>:<i>`) [🚫 Khách không đến] (`vw:noshow:<lịch>` như cũ),
  hàng 3 nút tắt nhắc như cũ. Bỏ "❌ Hủy lịch" khỏi tin này (điều phối duyệt 24/11, khớp luật M4: từ giờ xem trở đi
  không hủy được).
- Bấm một kết quả: như `vw_outcome_home` hiện nay (ghi kết quả căn, tự đặt "buổi xem có diễn ra", Chốt thì mời
  Ghi deal). Một lần hỏi tính một lượt trong trần 5 tin/môi giới và một `mark_first_ask`, không phải N.
- "Khách không đến" khó đảo (tắt nhắc, ghi buổi xem không diễn ra), nên giữ bước hỏi lại Có/Không đang có
  (`vw:noshow:<lịch>` → [🚫 Ghi khách không đến] `vw:noshow:y:` / [↩️ Quay lại] `vw:noshow:n:`); không dùng kiểu
  Chọn lại 10 phút. Xác nhận trên lịch TrueNest: ghi như cũ (`close_viewing(..., "no_show")`) VÀ ghi "buổi xem không
  diễn ra" (`record_happened(..., False, first_only=True)`), nên không còn nhắc. Ghi cho cả buổi xem: mọi tin căn khác
  của buổi đó (đã gửi ở lần hỏi đầu hoặc lần nhắc) được sửa thành "✓ Khách không đến" và gỡ nút. Muốn vậy, khi gửi
  tin căn phải lưu (chat, message_id) của từng tin theo lịch; sửa tin cũ lỗi (tin đã xoá, quá hạn sửa) thì bỏ qua.
- Đã có căn được ghi kết quả (buổi xem đã diễn ra) thì không ghi gì, sửa tin thành
  "Buổi này đã có căn ghi kết quả nên không ghi khách không đến được ạ." (điều phối duyệt câu 24/11).
- "↩️ Quay lại" ở màn xác nhận của lịch TrueNest trả về câu hỏi căn đầu chưa có kết quả (không phải tin R2 của lịch
  riêng).
- Bấm kết quả căn sau khi đã ghi khách không đến: không ghi gì, sửa tin thành
  "Buổi xem này đã ghi khách không đến rồi ạ."
- Tin cũ đã gửi trước bản này có nút `dov:y:` vẫn chạy như hiện nay (giữ `vw_outcome_happened`).
- Lịch riêng của môi giới (không phải TrueNest) không đổi.
- Hai khẳng định của test DEAL30 bám câu hỏi cũ (`test_deal30_outcome.py` dòng 25-28 và 40: tin nhắc phải có `dov:`)
  đã đổi theo quyết định Q2 24/11 (điều phối OK). Test P9 của BTNLOCK (`test_btnlock_round1.py`
  `test_p9_answer_then_other_listing_keeps_the_first_choice`) bỏ khẳng định "bấm căn là ghi lựa chọn ngay" vì A5,
  giữ luật P9 "lần trả lời thứ hai không thành lựa chọn".
