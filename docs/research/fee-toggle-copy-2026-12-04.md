# FEETOGGLE — câu chữ chờ Khanh duyệt (04/12/2026)

Trạng thái: **ĐÃ DUYỆT 04/12/2026** — Khanh chọn «Duyệt hết» C1–C5, vi + en, đúng nguyên văn (popup qua phiên
điều phối). C1 do phiên pháp lý dán vào tệp điều khoản; C2–C5 dán vào code ở nhánh FEETOGGLE. `{pn}` = anh/chị theo cài đặt môi giới; `{rate}` lấy từ
`TRUENEST_FEE_RATE` (hiện 30%); `{window}` từ `TRUENEST_FEE_WINDOW_DAYS` (hiện 90); `{date}` = ngày công tắc
được bật, giờ Việt Nam, dạng dd/mm/yyyy.

## C1 (Q3) — điều khoản công khai, thay câu «Giai đoạn thử nghiệm: TrueNest chưa thu khoản phí này.»

Câu cũ nằm ở `docs/legal/current/tos.vi.md:44` / `tos.en.md:44` trên nhánh pháp lý. Tôi không sửa tệp đó;
phiên pháp lý dán câu sau khi Khanh duyệt.

- vi: **Thời điểm thu phí:** TrueNest chỉ thu phí này cho giao dịch ghi nhận sau khi TrueNest bắt đầu thu
  phí. Khi bắt đầu thu, TrueNest báo cho môi giới qua bot Telegram. Khi TrueNest tạm ngừng thu, khoản phí đã
  phát sinh vẫn giữ nguyên nhưng không bị nhắc và không dẫn tới hạn chế nào cho tới khi TrueNest thu lại. Mục
  Điều khoản phí trong mini app luôn ghi TrueNest đang thu phí hay chưa.
- en: **When the fee applies:** TrueNest charges this fee only on deals recorded after TrueNest starts
  charging it. When charging starts, TrueNest tells agents through the Telegram bot. While TrueNest pauses
  charging, fees already owed stay owed, but there are no reminders and no restrictions until charging
  resumes. The Fee terms section of the mini app always shows whether TrueNest is charging the fee.

## C2 (H2) — dòng trạng thái trên trang Điều khoản phí của mini app (`/v3/terms`)

- Tắt, vi: Hiện tại TrueNest chưa thu phí giới thiệu khách.
- Tắt, en: TrueNest does not charge the client introduction fee at the moment.
- Bật, vi: Hiện tại TrueNest đang thu phí giới thiệu khách, áp dụng cho giao dịch ghi nhận từ {date}.
- Bật, en: TrueNest currently charges the client introduction fee on deals recorded from {date}.

## C3 (Q4) — tin bot gửi môi giới khi công tắc chuyển sang Bật

Gửi qua Telegram (tin hệ thống chỉ Telegram), tôn trọng giờ yên lặng, một lần cho mỗi lần bật, tới mọi môi
giới đã đồng ý điều khoản. Bot hiện chỉ nói tiếng Việt; bản en để dành khi dịch tin bot.

- vi: Từ hôm nay ({date}), TrueNest bắt đầu thu phí giới thiệu khách: {rate} hoa hồng cho giao dịch với
  khách do TrueNest giới thiệu trong vòng {window} ngày. Phí chỉ tính cho giao dịch {pn} ghi từ bây giờ.
- en: From today ({date}), TrueNest charges the client introduction fee: {rate} of commission on deals with
  clients TrueNest introduced within {window} days. The fee only applies to deals you record from now on.
- Nút, vi: Xem điều khoản phí · en: View fee terms (mở `/v3/terms`)

Khi chuyển sang Tắt: **không** gửi tin (Khanh chỉ chọn báo khi bật). Nếu muốn báo cả khi tắt, Khanh nói thêm.

## C4 (Q2) — màn Quản trị, nhóm Tiền (chỉ admin đọc)

- «Thu phí khách TrueNest», dòng giải thích, vi: Bật: giao dịch ghi từ lúc bật với khách TrueNest giới thiệu
  bị tính phí, và mọi môi giới đã đồng ý điều khoản nhận tin báo qua bot. Tắt: giao dịch mới không tính phí;
  nợ cũ giữ nguyên nhưng không nhắc, không chặn; thẻ gói ẩn câu phí.
- «Chế độ dùng thử», dòng giải thích, vi: Bật: mọi môi giới dùng như Premium, giao dịch không tính phí, chỉ
  ghi «phí lẽ ra phải trả» cho admin xem. Đang bật thì không thu phí dù công tắc Thu phí đang bật.
- Câu hỏi lại khi bật Thu phí, vi: Bật thu phí khách TrueNest? Giao dịch ghi từ bây giờ bị tính {rate} hoa
  hồng, và môi giới nhận tin báo ngay.
- Câu hỏi lại khi tắt Thu phí, vi: Tắt thu phí khách TrueNest? Giao dịch mới không tính phí; nợ cũ tạm không
  nhắc, không chặn.

(Màn Quản trị chưa có bản en; C4 chỉ tiếng Việt.)

## C5 (Q5) — thẻ gói khi tắt

Không có câu mới: ẩn câu «Phí khách TrueNest ({rate} hoa hồng) áp dụng cho mọi gói.»; giữ câu «Gói Premium không
bao gồm việc giới thiệu khách từ hệ thống TrueNest.»

## Ghi chú: ô tích đồng ý T-CHK1 (không sửa)

«Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách 30% hoa hồng.» (đặc tả CONSENTGATE, nhánh pháp lý).
- Khi công tắc tắt: **không mâu thuẫn** nếu điều khoản có câu C1 — người dùng đồng ý một khoản phí trong điều
  khoản, còn C1 nói rõ khi nào mới thu. Có thể gây hiểu nhầm «bị thu ngay» cho người chỉ đọc ô tích.
- Rủi ro thật: số **30% viết cứng** trong câu. Nếu admin đổi `TRUENEST_FEE_RATE` khỏi 0,30, ô tích sẽ sai với
  điều khoản và với thực tế. Đề xuất cho phiên pháp lý: lấy số từ cài đặt, hoặc khoá mức phí khi chưa đổi
  phiên bản điều khoản.
