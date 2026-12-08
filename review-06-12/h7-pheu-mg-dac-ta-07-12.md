# H7 — Môi giới xem phễu của chính mình (đặc tả + số đo, 07/12/2026)

Việc Khanh giao (nguyên văn): «cho môi giới thấy phễu của chính mình (lượt mở trang, lượt bấm gọi,
căn được xem nhiều mà không ai đặt lịch), đặt trong bản tin sáng hoặc Dashboard».
Cổng đề xuất từ phiên rà hệ sinh thái: ≥ 30% môi giới xem ≥ 2 lần/tuần.

Trạng thái: **NHÁP, chờ Khanh duyệt** mẫu + câu chữ + 4 câu hỏi ở mục 7. Chưa có dòng code nào.

---

## 1. Số đo hiện trạng (đọc code worktree tại 88b8809c + DB staging chỉ đọc, 08/12 01:32 UTC)

### 1.1 Dữ liệu đang ghi

| Thứ cần cho phễu | Đang ghi ở đâu | Có giờ? | Theo căn? | Lọc bot xem trước link? | Trừ lượt của chính MG? |
|---|---|---|---|---|---|
| Lượt mở link /s/ gửi khách | một bộ đếm cộng dồn trên mỗi link (`share_pages.view_count`) | **không** — chỉ một con số tổng từ lúc tạo link | theo link (link có thể chứa nhiều căn) | **không** | **không** |
| Lượt mở trang căn trên trang kho riêng /m/ của MG | đếm theo ngày × căn (`broker_page_views`) | theo ngày | có | **có** (lọc chữ "bot/crawl/preview/whatsapp…" trong User-Agent) | không |
| Lượt bấm Gọi / Zalo / WhatsApp / Telegram trên /s/ (và /m/, vì /m/ dùng lại đường /s/) | `share_contact_clicks`, một dòng mỗi lần bấm | có | **không** — chỉ theo link | không | không |
| Khách đặt lịch xem từ /s/ hoặc /m/ | `share_bookings` | có | có (cột căn) | — | — |
| Lịch xem MG tự ghi | `viewings` | có | có | — | — |
| Kho công khai /kho (xem chi tiết, bấm liên hệ) | `kho_events`, khách ẩn danh băm theo ngày | theo ngày | theo thẻ kho, chưa nối về MG | có | — |

### 1.2 Ba lỗ hổng đã xác minh trong code

1. **Lượt mở /s/ không đo được theo khoảng thời gian.** Bộ đếm chỉ cộng dồn, không có giờ → không
   ra được "7 ngày qua" hay "hôm qua". Muốn có phải ghi thêm. *(đã xác minh: hàm hiển thị trang /s/
   cộng 1 vào bộ đếm mỗi lần trả trang, không ghi giờ)*
2. **Lượt mở /s/ đang lẫn lượt của chính môi giới và của máy xem trước link.**
   - Nút "Mở" trong màn Link đã gửi của mini app mở thẳng /s/ → cộng 1 lượt. *(đã xác minh trong code)*
   - Khi MG dán link vào Telegram/Zalo/Facebook, máy của các app đó tải trang để vẽ thẻ xem trước →
     hàm hiển thị /s/ không nhận User-Agent nên không lọc được (trang /m/ thì có lọc). *(đã xác minh
     trong code; số lượt bị lẫn thật: chưa ai kiểm)*
3. **Lượt bấm liên hệ đã ghi nhưng không ai đọc.** Có sẵn hàm đếm theo kênh, nhưng không màn nào,
   tin nào, API nào gọi nó. *(đã xác minh: tìm toàn repo, hàm đếm chỉ có định nghĩa, không có nơi gọi)*

Thêm: lượt bấm không gắn căn; link nhiều căn thì không biết khách bấm Gọi khi đang xem căn nào.

### 1.3 Dữ liệu staging (sau đợt dọn DB 06/12)

2 môi giới (đều là tài khoản thử), 3 link /s/ (đều 1 căn), tổng 11 lượt mở (0 / 3 / 8),
1 lượt bấm (Telegram, 07/12), 0 lượt mở /m/, 0 lịch đặt từ /s/, 0 lịch xem, 95 dòng kho công khai
(2 khách, chỉ "xem kho"/"xem danh sách").
→ **Không có dữ liệu thật nào để chọn ngưỡng.** 11 lượt mở rất có thể phần lớn là chính hai tài khoản
thử mở (thiếu bằng chứng — bảng không ghi ai mở). Ngưỡng ở mục 3 là đề xuất, phải đo lại sau 1–2 tuần pilot.

### 1.4 Bản tin sáng và Dashboard hiện có

- **Bản tin sáng có sẵn**: bot gửi trong khung 8:00–11:00 giờ VN, cho mọi MG hoạt động trong 30 ngày,
  **không phân gói** (Free và Premium đều nhận). Gồm: 📌 Hôm nay (lịch xem, bài hết hạn, tin cần làm mới),
  khách cần theo dõi, việc để lại từ hôm qua, khối số khách cần căn 24 giờ; tối đa ~5 nút + nút Dashboard.
  MG tắt được qua cài đặt "Bản tin".
- **Dashboard v3** (chỉ Premium từ 06/12, Free thấy khối mời nâng cấp): thanh Hôm nay / 7 ngày / 30 ngày,
  4 ô số (Căn đang đăng, Khách cần căn, Lịch xem, Hoa hồng), vành trạng thái căn, Hôm nay, biểu đồ hoa hồng.
- Đường chạm: trang chính → Dashboard = 1 chạm; → dòng căn trong khối mới = 2 chạm (đạt luật ≤ 2).
- **Chưa ghi lượt MG mở Dashboard hay bấm nút trong bản tin** → cổng "≥30% MG xem ≥2 lần/tuần" hiện
  không đo được. Phải ghi thêm (mục 4.4).

---

## 2. Định nghĩa từng con số

Cửa sổ: theo thanh khoảng thời gian sẵn có của Dashboard (Hôm nay / 7 ngày / 30 ngày, ngày giờ VN);
bản tin sáng dùng **hôm qua** (00:00–24:00 VN). So sánh với khoảng trước giống các ô hiện có.

| Số | Định nghĩa | Nguồn |
|---|---|---|
| **Lượt mở link** | số lần trang /s/ và trang căn /m/ của MG được mở, sau lọc (mục 2.1) | bảng mới (mục 4.1) + `broker_page_views` |
| **Bấm liên hệ** | số lần bấm Gọi / Zalo / WhatsApp / Telegram trên /s/ và /m/; hiện tổng + tách theo kênh khi chạm | `share_contact_clicks` |
| **Đặt lịch xem** | số yêu cầu đặt lịch khách gửi từ /s/ và /m/ trong khoảng | `share_bookings` |
| **Căn xem nhiều, chưa ai đặt lịch** | căn đang đăng, trong 7 ngày qua có **≥ 5 lượt mở** (sau lọc) và **0** yêu cầu đặt lịch từ /s/ /m/ và **0** lịch xem MG tự ghi cho căn đó | ghép 3 nguồn trên |

### 2.1 Lọc

- Bỏ lượt từ máy xem trước link (cùng bộ lọc User-Agent mà /m/ đang dùng).
- Bỏ lượt mở từ mini app của chính MG (nút Mở trong mini app gắn dấu "chủ link", trang không đếm).
- Gộp lượt lặp: cùng một người (băm IP + trình duyệt bằng muối đổi mỗi ngày, giống kho công khai,
  không lưu IP) mở cùng link trong 30 phút = 1 lượt.
- **Còn sót (nói rõ với Khanh):** MG tự bấm link của mình trong khung chat Telegram/Zalo vẫn bị đếm —
  không phân biệt được nếu không bắt khách đăng nhập. Đã xác minh: không có cách nào trong code hiện tại.

### 2.2 Gắn căn

- Link 1 căn: lượt mở và lượt bấm tính cho căn đó.
- Link nhiều căn: lượt mở tính cho **link**, chỉ tính cho căn khi khách mở chi tiết căn đó trong trang;
  lượt bấm liên hệ ghi thêm căn đang mở (nếu có). Từ trước lúc code: chỉ tổng, không tách căn.

### 2.3 Gợi ý hành động kèm căn "xem nhiều, chưa ai đặt lịch" (chọn 1, theo thứ tự)

1. Giá cao hơn giá thị trường cùng khu cùng loại ≥ 10% (khi có đủ ≥ 5 căn so sánh) → «Giá cao hơn thị trường ~X%» → nút **Sửa giá**.
2. Căn dưới 5 ảnh → «Mới có N ảnh» → nút **Thêm ảnh**.
3. Còn lại → «Khách mở nhưng chưa hẹn» → nút **Gửi cho khách hợp** (mở màn Căn hợp với khách).

Chỉ gợi ý, không tự đổi gì. Không bao giờ nói ai đã xem.

---

## 3. Ngưỡng đề xuất (chưa có dữ liệu để chọn — đo lại sau pilot)

- "Xem nhiều": ≥ 5 lượt mở / 7 ngày. Lý do: dưới 5 thì 1–2 lượt MG tự mở trong chat đã chiếm phần lớn.
- Bản tin sáng chỉ thêm khối phễu khi hôm qua có ≥ 1 lượt mở sau lọc; không có thì không thêm dòng
  (không gửi tin chỉ để báo số 0).
- Tối đa 3 căn trong Dashboard, 1 căn trong bản tin.

---

## 4. Phần phải code (sau khi Khanh duyệt)

1. **Bảng lượt mở mới** (ngày VN, link, căn, nguồn /s/ hay /m/, số lượt) — chỉ số đếm, không lưu IP,
   không lưu trình duyệt. Hàm hiển thị /s/ nhận thêm User-Agent và dấu "chủ link". Giữ nguyên bộ đếm cũ.
2. `share_contact_clicks` thêm cột căn (được trống). Trang /s/ gửi kèm căn đang mở khi bấm.
3. API: thêm khối `funnel` vào dữ liệu Dashboard sẵn có (không thêm lời gọi mạng mới); khối bản tin
   sáng dựng từ cùng một hàm đếm để bot và mini app luôn cùng số.
4. Ghi lượt MG mở Dashboard + bấm nút phễu trong bản tin (ngày, MG, nơi) để đo cổng.
5. Mini app: khối mới "Khách xem căn" trong Dashboard, dưới 4 ô số; bốn trạng thái (đang tải / rỗng /
   lỗi mạng / hết phiên) đi theo màn Dashboard; khối rỗng có câu riêng.
6. Câu chữ vi + en (app MG đã có tiếng Anh). Tin bot đi qua bộ xưng hô MG (chưa chọn → «bạn»).

Cổng nộp: test chấp nhận do agent khác viết trước; tầng nhanh + tầng 2; ảnh 390 sáng/tối bốn trạng thái;
không mã hex ngoài tokens.css; đếm chạm ≤ 2.

---

## 5. Câu chữ nháp (chờ duyệt nguyên văn)

### 5.1 Dashboard — khối mới

| Chỗ | Tiếng Việt | English |
|---|---|---|
| Tiêu đề khối | Khách xem căn của {bạn} | How clients see your listings |
| Ô 1 | Lượt mở link | Link opens |
| Ô 2 | Bấm liên hệ | Contact taps |
| Ô 3 | Đặt lịch xem | Viewing requests |
| Dòng phụ ô 2 | {n} gọi · {n} Zalo | {n} call · {n} Zalo |
| Tiêu đề danh sách | Xem nhiều, chưa ai đặt lịch | Viewed a lot, no booking yet |
| Dòng căn, hàng 2 | {n} lượt mở · 0 lịch hẹn · 7 ngày | {n} opens · 0 bookings · 7 days |
| Gợi ý giá | Giá cao hơn thị trường ~{x}% | Priced ~{x}% above market |
| Gợi ý ảnh | Mới có {n} ảnh | Only {n} photos |
| Gợi ý gửi | Khách mở nhưng chưa hẹn | Opened, not booked yet |
| Chú thích cuối khối | Chỉ đếm số lượt, không biết ai xem. Không tính lượt {bạn} mở từ mini app. | Counts only — we never know who viewed. Your own opens from the mini app are not counted. |
| Khối rỗng | Chưa có khách mở link nào trong khoảng này. Gửi căn cho khách để bắt đầu thấy số. | No client opened your links in this period. Send a listing to start seeing numbers. |
| Nút khối rỗng | Gửi căn cho khách | Send a listing |

### 5.2 Bản tin sáng — khối mới (đặt sau 📌 Hôm nay)

```
👀 Khách xem căn hôm qua
• {n} lượt mở link · {n} lượt bấm liên hệ · {n} lịch hẹn
• Xem nhiều, chưa ai đặt lịch: {tên căn} ({n} lượt mở / 7 ngày) — {gợi ý}
```
Nút: «Xem phễu» (mở Dashboard) — chỉ khi có dòng 2 thì thêm nút theo gợi ý («Sửa giá» / «Thêm ảnh» / «Gửi cho khách hợp»).
Bản tin chỉ tiếng Việt như hiện nay (tin bot sang tiếng Anh là việc sau, quyết 03/12).

---

## 6. Pháp lý (câu hỏi mở — chưa ai trả lời)

- Chỉ số đếm, không danh tính khách, không IP, không trình duyệt lưu lại; băm gộp lượt lặp dùng muối
  đổi mỗi ngày rồi bỏ.
- **Câu hỏi mở cho luật sư (Luật 91/2025 về bảo vệ dữ liệu cá nhân):** cho MG xem số lượt bấm Gọi trên
  một link gửi cho **một khách cụ thể** (link có gắn khách) — số đếm không tên, nhưng MG biết link đó
  gửi cho ai, nên "1 lượt bấm" gần như chỉ ra hành vi của một người. Có cần khách đồng ý riêng không?
  Cách giảm rủi ro đề xuất tới khi có câu trả lời: Dashboard và bản tin chỉ hiện **tổng theo MG và theo
  căn**, không hiện theo từng link / từng khách.

---

## 7. Câu hỏi cho Khanh

1. Khối phễu trong bản tin sáng gửi cho Free + Premium, hay chỉ Premium (Dashboard đã là Premium)?
2. Ngưỡng "xem nhiều": 5 lượt mở / 7 ngày được không?
3. Giữ quy tắc "chỉ tổng theo MG và theo căn, không theo từng khách" tới khi luật sư trả lời?
4. Có đo cổng "≥30% MG xem ≥2 lần/tuần" theo lượt mở Dashboard + bấm nút trong bản tin không?

---

## 8. Quyết định của Khanh (07/12, qua điều phối, nguyên văn lựa chọn)

1. Bản tin: «Free + Premium».
2. Ngưỡng: «≥5 lượt mở/7 ngày».
3. Pháp lý: «Chỉ hiện nếu khách đó là khách của môi giới thôi».
4. «Duyệt, giao code». Đo cổng bằng lượt mở Dashboard + lượt bấm nút trong bản tin. Dòng căn phải bấm được.

### 8.1 Chi tiết theo khách (từ ý 3)

- Một lượt mở / bấm được gắn **tên khách** khi và chỉ khi: link /s/ có gắn khách (`share_pages.client_id`),
  khách đó nằm trong danh sách khách của **chính** MG tạo link (`clients.broker_id` = MG của link),
  và khách **không** do TrueNest chuyển tới (`clients.source` khác `renter_bot`).
- Mọi lượt khác (trang /m/, link không gắn khách, khách TrueNest chuyển tới, kho, liên MG) chỉ cộng vào tổng.
- Dashboard thêm nhóm «Khách của bạn đã mở link» dưới danh sách căn: tối đa 3 dòng khách theo lần mở
  gần nhất trong khoảng đang chọn; dòng = avatar chữ cái + tên + «Mở n lần · bấm liên hệ m lần» + cột phải
  thời gian lần mở cuối; chạm dòng mở chi tiết khách (trang chính → Dashboard → dòng = 2 chạm).
- Dòng căn «xem nhiều, chưa ai đặt lịch» chạm mở chi tiết căn (2 chạm).
- Bản tin sáng giữ chỉ tổng (không nêu tên khách trong tin đẩy) tới khi Khanh nói khác.

### 8.2 Câu mới / câu đổi chữ — NHÁP, chờ duyệt nguyên văn trước khi gộp

| Chỗ | Tiếng Việt | English |
|---|---|---|
| Tiêu đề nhóm khách | Khách của {bạn} đã mở link | Your clients who opened links |
| Dòng khách, hàng 2 | Mở {n} lần · bấm liên hệ {m} lần | Opened {n}× · {m} contact taps |
| Chú thích cuối khối (THAY câu cũ) | Tên chỉ hiện với khách {bạn} tự thêm và gửi link. Lượt khác chỉ đếm số, không biết ai xem. Không tính lượt {bạn} mở từ mini app. | Names show only for clients you added and sent a link to. Other opens are counts only. Your own opens from the mini app are not counted. |

Code dùng các câu này qua một chỗ duy nhất để đổi chữ không đụng logic.
