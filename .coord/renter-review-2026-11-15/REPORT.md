# Rà soát mini app phía khách thuê — 15/11/2026

Phạm vi: các màn `/v2/me` (trang chính khách), Đề xuất, So sánh, Đặt lịch xem, Lịch đã đặt, Lịch sử, Riêng tư, Đã giữ, Ai có số của bạn, Phản hồi sau xem, và trang công khai `/s/<token>`.
Việc chỉ đọc và đo: không sửa code. Ảnh chụp nằm ở `shots/` cạnh tệp này; số đo thô ở `measure.json`; lệnh đo ở `tools/`.

## 0. Tóm tắt cho Khanh (đọc phần này là đủ)

**Vì sao chậm.** Lần mở đầu tiên, mini app tải về khoảng **1,1 MB** (gần 900 KB mã chương trình + 190 KB phông), không nén chút nào, và tải **cả mã của màn môi giới** (quản lý căn, admin, form...) dù khách chỉ cần khoảng 40%. Trên mạng 4G chậm (giả lập 1,6 Mbps) mất khoảng **5,4 giây chỉ để tải xong mã**, rồi mới bắt đầu hỏi máy chủ dữ liệu. Khách thấy nội dung sau **5,8 – 6,2 giây** ở mọi màn. Từ lần mở thứ hai (đã có bộ nhớ đệm) chỉ còn **0,7 – 1,1 giây**. Nghĩa là cái "chậm" Khanh thấy chủ yếu là **lần mở đầu và mỗi khi Telegram dọn bộ nhớ đệm**.

**Vì sao giật.** Đo được: bố cục không nhảy (chỉ số nhảy bố cục = 0 ở mọi màn). Cảm giác giật đến từ: (a) màn trống "Đang tải TrueNest…" gần 6 giây rồi nội dung hiện ra một cục; (b) mỗi lần bấm Quay lại về trang chính, trang tự gọi máy chủ lại và vẽ lại toàn bộ (đọc code, chưa đo trên máy thật); (c) trang chính tốn ~0,54 giây phía máy chủ mỗi lần.

**Vì sao xấu — phát hiện quan trọng nhất.** Giả thuyết của Khanh ("lỗi do header Telegram che") **được xác nhận bằng mô phỏng**: trên mini app v2, nội dung màn khách **không chừa chỗ cho vùng trên của Telegram**. Có một tấm che cố định ở đỉnh màn hình (có từ trước), nhưng trang không đẩy nội dung xuống dưới nó. Mô phỏng với vùng an toàn trên 103 px (số giả định, chưa đo trên máy thật): trang chính **mất tên khách + dòng yêu cầu và bị cắt đầu thẻ đề xuất**; màn Đề xuất **mất cả hàng ô thống kê và bộ lọc Khu vực/Giá**. Trang công khai `/s/` thì làm đúng (đẩy xuống). Ảnh: `shots/13-inset-hub.jpg`, `13-inset-offers.jpg`, `13-inset-share.jpg` (đối chứng).

**Sửa gì trước (xếp theo tác động):**
1. Chừa vùng an toàn phía trên cho mọi màn khách (sửa CSS, rất nhỏ) — sửa lỗi "bị che".
2. Bật nén gzip cho máy chủ web + chỉ nạp mã cần cho khách — 6 giây còn khoảng 2–2,5 giây (ước lượng bằng phép tính, xem mục 4).
3. Bỏ lời gọi "chữ giao diện" chạy trước từng màn, và cho khách khỏi phải đợi mã xong mới hỏi dữ liệu.
4. Màn lỗi mạng đang trống trơn hoặc chỉ còn ký hiệu ⚠ ↗ ↻, màn Lịch sử trống ở cả ba trạng thái — cần chữ dự phòng có sẵn trong code.
5. Rút ngắn máy chủ: trang chính 540 ms (đo, tính lại cả trang đề xuất hai lần, mở ~66 kết nối DB).
6. Chỉnh giao diện về mẫu B (mục 3).

## 1. Cách đo (để kiểm lại được)

- Máy chủ chạy cục bộ trên cổng 8765 từ cây `renter-review-440aa8`, bản **sao** của DB (không đụng DB thật), token bot **giả do tôi tự đặt**; không bật `WEBAPP_DEV`, không chạm VPS. Đăng nhập khách thuê bằng initData tự ký bằng token giả đó (route khách không dùng chế độ demo).
- Đo bằng Playwright + Chromium, khổ 390×844, hệ số 2, chạy `python tools/measure.py <thư mục ra>`. Mỗi màn: không giới hạn mạng (2 lần), **4G chậm** = 1,6 Mbps tải, 150 ms trễ (3 lần, lấy trung vị), 4G + CPU chậm 4 lần (3 lần), và lần mở thứ hai khi đã có bộ nhớ đệm.
- "Thấy nội dung" = lần đầu chữ trong vùng app đủ ≥ 60 ký tự và không đổi thêm trong ~0,4 giây. Với màn trống (Lịch sử) thì dùng LCP.
- **Lưu ý trung thực về công cụ:** lần chạy thử đầu dùng địa chỉ `localhost` cho kết quả sai (Windows thử IPv6 trước, thêm ~2 giây mỗi lời gọi); đã đổi sang `127.0.0.1` rồi mới đo lại. Một lần chụp trạng thái lỗi cũng sai vì lỗi trong script của tôi (hàm bắt request nhận hai tham số); đã sửa và chụp lại. Số trong báo cáo này là của lần chạy sau khi sửa.
- Ước tính máy chủ: `cProfile` gọi trực tiếp hàm trang chính 5 lần (`python tools/prof.py`).
- Phép tự kiểm: 1.107 KB / 200 KB/s ≈ 5,5 giây ≈ thời điểm tải xong mã đo được (5,4 giây) → thời gian cold đúng là **băng thông** chứ không phải lỗi đo.

## 2. Bảng số đo theo từng màn

Mạng 4G chậm, tải lần đầu (trung vị 3 lần). "Nội dung" tính từ lúc bắt đầu mở. Cột "request" gồm cả mã, phông và API.

| Màn | Số request | KB truyền | Thấy nội dung (4G) | + CPU chậm ×4 | Không giới hạn mạng | Mở lần 2 (4G) | Số lời gọi API | Nhảy bố cục |
|---|---|---|---|---|---|---|---|---|
| Trang chính `/v2/me` | 48 | 1.107 | **6,2 s** | 6,5 s | 0,83 s | 1,13 s | 2 | 0 |
| Đề xuất (+ So sánh) | 45 | 1.056 | **5,9 s** | 6,1 s | 0,40 s | 0,71 s | 2 | 0 |
| Chi tiết căn | 49 | 1.133 | **5,8 s** | 6,1 s | 0,42 s | 0,71 s | 2 | 0 |
| Đặt lịch xem | 48 | 1.117 | **6,0 s** | 6,6 s | 0,49 s | 0,85 s | 2 | 0 |
| Lịch đã đặt | 45 | 1.082 | **5,9 s** | 6,1 s | 0,54 s | 0,72 s | 2 | 0 |
| Lịch sử | 40 | 1.010 | LCP 5,6 s | 5,7 s | LCP 0,23 s | LCP 0,48 s | 1 | 0 |
| Riêng tư | 46 | 1.090 | **6,2 s** | 6,5 s | 0,86 s | 1,05 s | 2 | 0 |
| Đã giữ | 43 | 1.046 | **5,9 s** | 6,1 s | 0,27 s | 0,83 s | 2 | 0 |
| Ai có số của bạn | 46 | 1.094 | **5,9 s** | 6,1 s | 0,28 s | 0,82 s | 2 | 0 |
| Phản hồi sau xem | 44 | 1.046 | **6,0 s** | 6,2 s | 0,27 s | 0,93 s | **3** | 0 |
| Trang công khai `/s/` | 10 | 179 | LCP **2,3 s** | 2,3 s | LCP 0,72 s | LCP 0,65 s | 0 (HTML dựng sẵn) | 0 |

Ghi chú đọc bảng:
- **Không màn nào nhanh hơn 5,5 giây** vì cùng một "gói mã" 1 MB được tải cho mọi màn khách. Số liệu từng màn khác nhau chỉ vài trăm mili-giây (phần máy chủ + 1–2 lời gọi nối nhau).
- **Request chậm nhất** ở mọi màn là các tệp mã của môi giới mà khách không dùng: `pages-admin.js`, `pages-canxem.js`, `pages-kho.js` (~5,1–6,0 s trên 4G do xếp hàng tranh băng thông).
- **Nén:** `KB truyền` (1.107) ≈ `KB giải nén` (1.093) → **không có tệp nào được nén**. Lệnh: kiểm `Content-Encoding` ở `measure.json`/`headers`; mã máy chủ `webapp/server.py` không có gzip (tìm "gzip" trong `webapp/*.py` = 0 kết quả).
- **Bộ nhớ đệm:** tệp mã có `?v=` được đặt "cache 1 năm" (đúng), phông cache 1 năm (đúng); nên lần thứ hai chỉ còn 35–50 KB. HTML trả `no-cache` (đúng ý).
- **Phông:** có `font-display: swap` nhưng **không nạp sẵn** (không `<link rel=preload>` cho phông). Chữ hiện bằng phông hệ thống trước rồi đổi; nhưng chỉ số nhảy bố cục vẫn 0 → **không gây nhảy chữ đo được**. Mức độ: nhẹ.
- **Lời gọi nối nhau (đo từ mốc thời gian API trong `measure.json`):** mọi màn khách gọi "chữ giao diện" (`/texts/…`) **rồi mới** gọi dữ liệu, mỗi lời gọi chờ lời gọi trước. Trên 4G: texts ~180–230 ms rồi dữ liệu ~250–550 ms. Màn Phản hồi sau xem nối **3** lời gọi (request → texts → debrief, tổng ~570 ms). Trong khi chính phản hồi dữ liệu **đã chứa** trường `texts` (đọc trực tiếp từ API: `me`, `offers`, `schedule`, `booked`, `history`, `kept`, `contacts`, `debrief` đều có khoá `texts`). → lời gọi riêng là thừa với hầu hết màn (đọc code: `pages-me.js:129`, `pages-offers.js:379`, `pages-schedule.js:78`, `pages-booked.js:127`, ...).
- **Tất cả lời gọi API chỉ bắt đầu SAU khi 24 tệp mã tải xong** (ví dụ trang chính: mã xong ~5,4 s, texts 5,38–5,6 s, `/me` 5,6–6,1 s). Nguyên nhân: `index.html` nạp tuần tự theo chuỗi (`loadSources`) rồi mới `TrueNestApp.start`.

### Thời gian phía máy chủ (gọi trực tiếp 127.0.0.1, 3 lần mỗi lời gọi)

| Lời gọi | Thời gian | Kích thước trả về |
|---|---|---|
| `/api/renter/texts/hub-vi` | 3 ms | 5 KB |
| `/api/renter/me` (trang chính) | **~540 ms** | 6,5 KB |
| `/api/renter/profile` | **~500 ms** | 6,7 KB |
| `/s/<token>` (trang công khai) | 180–420 ms | 36 KB (không nén, HTTP/1.0) |
| `/api/renter/offers/…` | ~200 ms | 7 KB |
| `/api/renter/schedule/…` | 150–200 ms | 14 KB |
| `/api/renter/booked/…` | 150–210 ms | 9,5 KB |
| `history`, `kept`, `contacts`, `debrief` | 17–38 ms | 5–8 KB |

Chẩn đoán trang chính (đo bằng `cProfile`, 5 lần gọi, 504 ms/lần): mỗi lần gọi chạy **~152 câu SQL, mở/đóng ~66 kết nối DB, chạy lại lệnh cập nhật cấu trúc bảng ~10 lần (`executescript`, ~49 ms)**, và tính **trang đề xuất đầy đủ hai lần** (`offers_page` và `offer_stats` đều qua `_broker…`), cộng thêm dựng trang liên hệ, trang đã giữ, lịch sử chỉ để vẽ vài dòng ở trang chính (`renter_hub.py:228-230`). Con số tuyệt đối là trên máy Windows với DB 4 MB; trên VPS có thể khác — **tỉ lệ** (nhiều kết nối + tính lặp) là bằng chứng.

## 3. Giao diện: lệch mẫu B ngày 8/11

Ảnh: `shots/NN-tên-light.jpg`, `-dark.jpg`, `-light-full.jpg` (cả trang); mẫu đối chiếu ở `UI/mock-renter-2026-11-08/shots/*-B-*.png`. **Dữ liệu thử** là căn có ảnh giả, một yêu cầu, nên một số khác biệt (ảnh, 5 căn) là do dữ liệu, không phải do code — tôi đã tách ra bên dưới.

**Lỗi chắc chắn (không do dữ liệu):**
1. **Vùng an toàn trên (header Telegram che):** mô tả ở mục 0. Cơ chế: `.tn-safe-top-cover` (tấm che cố định cao bằng vùng an toàn, tạo ở `pages-forms.js:20`) có mặt ở mọi trang, nhưng `.me-page` (`me.css:1`) chỉ có `padding: var(--s-3)` phía trên, không cộng `var(--safe-top)`. Màn môi giới dùng `.tn-page-header` có sẵn chiều cao vùng an toàn nên không bị.
2. **Trang chính** (`01-hub` vs `s6-hub-B`): mẫu có ảnh lớn đầy bề ngang, nhãn "Mới", 3 ảnh nhỏ chồng, dải giá xanh đặc "12M - 20M VND / tháng · 5 căn ›"; thật là thẻ nhỏ với ảnh vuông bên trái. Mẫu có nhóm **"Hôm nay"** (3 dòng có huy hiệu giờ/Mới) — thật không có vì dữ liệu thử không có việc hôm nay (không phải lỗi). Mẫu có chọn yêu cầu dạng chip — thật chỉ hiện khi có ≥ 2 yêu cầu.
3. **Đề xuất** (`02-offers` vs `s7-offers-B`): mẫu có tiêu đề "Căn gợi ý cho bạn · môi giới chọn · 5/5", chip lọc có icon (Sea view, Pets ok, Dưới 15M), dải giá **xanh đặc** có giờ "Trống ngay", chip tiện ích, nút **Bỏ qua (viền) | Đã shortlist (xanh lá)**, thanh đáy **hai nút (So sánh | Đặt lịch)**. Thật: hàng ô thống kê "Môi giới 1 / Căn 1 / Đã chọn 1", bộ lọc "Khu vực / Giá tối đa mỗi tháng" **trông như chữ trơn, không giống nút/chip**, dải giá xanh **nhạt**, nút "Đã shortlist" đặc xanh dương nhưng "Bỏ qua" không viền (khó nhận ra là nút), không có chip tiện ích (dữ liệu thử), thanh đáy chỉ một nút.
4. **Đặt lịch xem** (`05-schedule` vs `s9-schedule-B`): mẫu là **lưới ngày × buổi** (Sáng/Chiều/Tối) với số "1/3", thân thiện, kèm dải "9 giờ đã chọn". Thật là **danh sách dài theo ngày**, mỗi ngày một hàng + mở rộng ra lưới giờ; **hai căn + môi giới chiếm gần 1/3 màn đầu tiên** trước khi tới câu hỏi chính "Bạn rảnh lúc nào?" (luật CLAUDE.md: câu hỏi chính phải trả lời được ở khung nhìn đầu). Ghi chú "Khi môi giới chốt giờ…" **đè lên dòng ngày cuối** ở đáy.
5. **Trang công khai `/s/`** (`12-share` vs `s1-list-B`): mẫu gọn: chọn ngôn ngữ bằng 5 chip tròn nhỏ, tiêu đề "5 căn cho bạn", chip "còn 14 ngày", thẻ môi giới, ảnh + giá + lưới thông số + danh sách "Căn khác" bên dưới. Thật: ngôn ngữ là **5 chip chữ lớn chiếm cả một hàng**, tiêu đề chỉ là "TrueNest / Trusted Da Nang rentals". Ảnh đầu **tải bản gốc, không phải ảnh thu nhỏ** (`<img src=…jpg>` không `.thumb.jpg`; các ảnh còn lại lazy + thumb). 10 thẻ `<img>` đều không có `width/height` (chỉ số nhảy vẫn 0 vì CSS đã đặt khung).
6. **Tối/sáng:** cả hai đều dùng bộ màu cố định, không mã hex lệch (xem mục 4). Chế độ tối đọc rõ, không lỗi tương phản thấy được ở các ảnh `*-dark.jpg`.
7. **So sánh** (`04-compare-light.jpg`): xem ảnh; cùng nhóm lệch với Đề xuất.

## 4. Luật CLAUDE.md — kiểm từng màn

| Kiểm tra | Kết quả | Cách kiểm |
|---|---|---|
| Mã màu hex ngoài `tokens.css` | **Sạch** ở 11 tệp trang khách + 6 tệp CSS khách; `share.py` và HTML `/s/` cũng 0 | `grep -cE "#[0-9a-fA-F]{3,8}\b"` trên các tệp |
| `window.Telegram` / `location` / `fetch(` ngoài lớp bọc | **Sạch** ở các tệp trang khách. Ngoại lệ: trang công khai `share.py` có **2 chỗ `fetch(`** (đặt lịch `/book`, báo sai `/report`) trong JS trang tự dựng (dòng 894, 897). `/s/` là trang riêng nên đây là lệch nhẹ so với luật 8, cần Khanh duyệt hoặc ghi ngoại lệ | `grep -nE` trên các tệp |
| Bốn trạng thái (tải / rỗng / lỗi mạng / hết phiên 401) | **Không đủ.** Xem bảng dưới (kiểm bằng cách chặn request thật trong trình duyệt) | `tools/shots.py` (`STATES_ONLY=1`), ảnh `shots/NN-…-neterr/dataerr/401.jpg`, kết quả chữ trong `shots/states-info.json` |
| Nút đáy | Có ở Đề xuất ("Đặt lịch xem N căn", một nút) và Đặt lịch xem ("Gửi N khung rảnh", mờ khi 0). Trang chính không có (đúng luật). Mẫu B dùng hai nút ở Đề xuất; thật chỉ một | quan sát ảnh |
| Số chạm từ trang chính (≤ 2) | Đạt theo cấu trúc: Đề xuất 1, So sánh 2, Chi tiết căn 2, Lịch xem 1, Riêng tư→Liên hệ/Đã giữ/Hồ sơ 2, Phản hồi/Lịch đã đặt qua dòng "Hôm nay" 1. **Chưa nhấn thử bằng tay**, suy từ code và bản đồ trang | đọc `pages-me.js`, `router.js` |
| Chạy trong Telegram thật | **Chưa làm** (không có trong phạm vi tôi). Mọi số ở đây là trình duyệt mô phỏng | — |

**Bảng trạng thái lỗi** (chặn request trong Chromium; "mất mạng" = chặn cả lời gọi chữ + dữ liệu, "lỗi dữ liệu" = chữ có, dữ liệu hỏng, "401" = dữ liệu trả 401):

| Màn | Mất mạng | Lỗi dữ liệu | Hết phiên 401 |
|---|---|---|---|
| Trang chính | **trống hoàn toàn** | có chữ + Thử lại | đúng, có nút Mở bot |
| Đề xuất, Chi tiết căn | **chỉ ba ký hiệu ⚠ ↗ ↻, không chữ** | có chữ + Thử lại | có |
| Đặt lịch, Lịch đã đặt | **trống** | có | có (câu chữ khác nhau mỗi màn) |
| **Lịch sử** | **trống** | **trống** | **trống** |
| Riêng tư, Đã giữ, Liên hệ, Phản hồi | **trống** | có | có |

→ **Mất mạng hoàn toàn khiến mọi màn khách không còn chữ nào** vì chữ giao diện cũng đến từ máy chủ qua một lời gọi riêng; **màn Lịch sử trống ở cả lỗi dữ liệu và 401** (mã lấy chữ lỗi từ phản hồi chưa về). Ngoài ra câu "hết phiên" có 5 cách viết khác nhau ("Phiên đã hết hạn", "Phiên đã hết", ...). Trạng thái **rỗng** chỉ kiểm bằng đọc code + trang chính/Lịch đã đặt/Đã giữ/Phản hồi/Lịch sử có chữ rỗng khi dữ liệu thử rỗng (xem `shots/…-light.jpg`): Lịch đã đặt "Chưa có lịch xem", Đã giữ "Không có căn nào được giữ", Phản hồi "Chưa có căn cần phản hồi", Lịch sử "Chưa có buổi xem nào hoàn tất" — có.

## 5. Danh sách việc cần sửa (xếp theo ảnh hưởng tới người dùng)

Nhãn: **[Đo]** = có số đo/ảnh; **[Mô phỏng]** = tái hiện được nhưng giá trị thật chưa đo trên máy; **[Suy đoán]** = chưa đo.

**1. Vùng an toàn phía trên — header Telegram che nội dung** [Mô phỏng]
- Tệp: `webapp/static/v2/me.css`, `renter.css`, `offers.css`, `schedule.css`, `debrief.css`, `kho.css` (gốc trang của từng màn: `.me-page`, `.offers-page`, ...).
- Công sức: nhỏ (nửa ngày): thêm `padding-top: calc(var(--safe-top) + var(--s-3))` cho gốc trang khách; kiểm cả trạng thái loading/lỗi.
- Kiểm xong: chụp lại với `--tg-safe-area-inset-top: 47px; --tg-content-safe-area-inset-top: 56px` (script `tools/inset.py`): dòng đầu của mỗi màn nằm dưới đáy tấm che; **sau đó mở trên iPhone và Android thật** (giá trị thật của vùng an toàn là mục C trong CLAUDE.md, chưa đo).

**2. Nén gzip + chỉ nạp mã cần cho khách** [Đo cho phần "hiện trạng"; con số sau sửa là ước lượng]
- Tệp: `webapp/server.py` (hàm `_static`, `_send`, HTML), `webapp/static/v2/index.html` (danh sách 24 script).
- Nén: 899 KB mã → ~240 KB (đo bằng gzip mức 6 trên chính các tệp). Chỉ nạp phần khách dùng (`platform, api2, ui2, router, pages-static, pages-hub, pages-me/offers/schedule/booked/kept/contacts/debrief/request/kho/profile/dealcheck` + 7 CSS): 404 KB → **~109 KB nén**. Cộng phông ~190 KB: khoảng 300 KB thay 1.107 KB → **4G chậm ≈ 1,5 giây tải** (ước lượng bằng phép chia băng thông, đã khớp cold hiện tại 5,5 s ↔ 5,4 s đo được; **chưa đo sau sửa**). Cả hai cách cộng lại ~2–2,5 s tới nội dung (gồm 2 lời gọi API ~0,5 s).
- **Chưa kiểm được trên VPS:** `deploy/vps/Caddyfile.example` có `encode zstd gzip` nhưng ghi "CHƯA CÀI"; chưa biết staging có đi qua Caddy/Cloudflare nén sẵn hay không. Phiên VPS nên chạy `curl -sI -H "Accept-Encoding: gzip" <URL tệp js>` để xem `Content-Encoding` — nếu đã nén, mức tiết kiệm ở bản thử lớn hơn con số cục bộ cho thấy là "thực tế".
- Công sức: nén gzip phía server ~0,5 ngày; tách gói khách thuê ~1–2 ngày (cần kiểm không màn nào gọi nhầm hàm của môi giới; cổng: tải một màn khách, không còn request `pages-listings/lists/more/tools/forms/admin/canxem`).
- Kiểm xong: chạy lại `tools/measure.py` → `kb_truyen` hub < 350 KB, `thay_noi_dung_ms` 4G < 3000 ms.

**3. Bỏ lời gọi "chữ giao diện" đứng trước + hỏi dữ liệu ngay khi mở** [Đo]
- Tệp: `pages-me.js:129,198`, `pages-offers.js:379,477`, `pages-schedule.js:78,101`, `pages-booked.js:127`, `pages-kept.js:54`, `pages-contacts.js:74`, `pages-profile.js:81`, `pages-debrief.js:295-300` (nối 3 lời gọi), `pages-kho.js:167`, `pages-request.js:135`; `index.html` (cho phép bắt đầu hỏi API sớm, song song với tải mã).
- Hiệu quả đo: mỗi màn thừa 1 vòng ~180–230 ms (4G), Phản hồi sau xem thừa 2 vòng (~570 ms tổng).
- Công sức: 1 ngày. Kiểm xong: số lời gọi API/màn = 1; chuỗi `texts` không còn xuất hiện trước dữ liệu trong `measure.json`.

**4. Chữ dự phòng cho màn lỗi + sửa màn Lịch sử trống** [Đo]
- Tệp: `pages-me.js:202-218` (Lịch sử), các `paintState` của từng màn; thêm bảng chữ vi/en tối thiểu trong code (lỗi mạng, hết phiên, thử lại) dùng chung, thay 5 cách viết "hết phiên".
- Công sức: 1 ngày. Kiểm xong: chạy lại `STATES_ONLY=1 tools/shots.py` → cả ba trạng thái ở mọi màn có chữ + nút (xem `states-info.json` không còn chuỗi rỗng hoặc ký hiệu trơn).

**5. Máy chủ trang chính và Hồ sơ ~500 ms** [Đo bằng cProfile]
- Tệp: `renter/renter_hub.py:156-235`, `renter/renter_offers.py` (`offers_page`, `offer_stats`, `_broker…`), `db/renter.py:29` (`migrate` chạy mỗi lần), `db/core.py:606` (`connect`).
- Hướng: chỉ lấy số liệu/thẻ đề xuất cần cho trang chính thay vì dựng cả trang đề xuất hai lần; không chạy lại lệnh tạo/cập nhật cấu trúc bảng mỗi lời gọi; dùng chung một kết nối. Mục tiêu: trang chính < 150 ms.
- Công sức: 1–2 ngày và có rủi ro (đụng luật nghiệp vụ) → **bắt buộc giữ test hiện có; so kết quả JSON cũ/mới cho cùng DB**.
- Kiểm xong: `python tools/prof.py` ms/lần < 150; JSON trả về y hệt bản cũ.

**6. Đưa giao diện về mẫu B** [Đo/ảnh]
- Trước hết hai màn lệch nặng nhất: Đặt lịch xem (lưới ngày × buổi + thu gọn phần danh sách căn; câu hỏi chính nằm khung đầu) và Đề xuất (chip lọc đúng nút, dải giá xanh đặc, nút Bỏ qua/Shortlist theo mẫu, thanh đáy hai nút, tiêu đề). Sau đó trang chính (thẻ ảnh lớn, nhóm Hôm nay), `/s/` (chip ngôn ngữ gọn, tiêu đề "N căn cho bạn", ảnh đầu dùng bản thu nhỏ).
- Tệp: `renter.css`, `offers.css`, `schedule.css`, `me.css`, `pages-offers.js`, `pages-schedule.js`, `pages-me.js`; `webapp/share.py` (ảnh đầu).
- Công sức: 3–5 ngày. Kiểm xong: chụp ảnh 390px sáng/tối mỗi màn đặt cạnh `UI/mock-renter-2026-11-08/shots/*-B-*.png`; cổng thành phần `UI/mock-renter-2026-11-08/tools/check.py`.
- Ghi chú: không dựng lại bằng dữ liệu thử có ảnh giả; dùng dữ liệu RID thật khi chụp (luật 11/11).

**7. Việc nhỏ, ít tác động** [Suy đoán trừ khi nói khác]
- Ảnh đầu của `/s/` là bản gốc (đo: HTML thật); nên thu nhỏ — chưa đo ảnh nặng bao nhiêu trên R2.
- Ảnh khách hiện từ `pub-….r2.dev` (tên miền thử nghiệm công khai của Cloudflare R2, không qua CDN có cache và có giới hạn lưu lượng) — [Suy đoán] nên qua tên miền riêng khi lên thật.
- Trang chính tự gọi lại máy chủ và vẽ lại toàn bộ mỗi khi bấm Quay lại (`pages-me.js onShow → load(true)`) — [Suy đoán]: là một nguồn giật; chưa đo trên máy thật.
- Phông chưa `preload`; nhẹ vì chỉ số nhảy = 0.
- Máy chủ web là `ThreadingHTTPServer` giao thức HTTP/1.0 (mỗi request một kết nối); sau Caddy/Cloudflare ít ảnh hưởng — chưa đo.

## 6. Giới hạn của báo cáo này

- Tất cả số tốc độ đo **cục bộ trên Windows**, mạng giả lập; **chưa đo trên VPS, chưa đo trong Telegram thật**. Mạng 4G dùng mức "chậm" kiểu Lighthouse (1,6 Mbps/150 ms) — mạng thật của khách tốt hơn thì thời gian cold ngắn hơn theo tỉ lệ (10 Mbps → khoảng 1,5 giây cho 1,1 MB chưa nén, theo phép tính, chưa đo).
- Dữ liệu là một khách thử với 1 yêu cầu (bản sao DB); một số màn (Hôm nay, chọn yêu cầu, tài trợ, 5 căn) không xuất hiện. Số đo API trên nhiều đề xuất hơn có thể cao hơn.
- Vùng an toàn trên giả định 47 + 56 px; giá trị thật phụ thuộc thiết bị.
- Chưa kiểm trạng thái "rỗng" bằng cách ép dữ liệu rỗng cho mọi màn (chỉ đọc code + ảnh có sẵn).
- Mỗi số tốc độ là trung vị 3 lần (2 lần cho "không giới hạn"); chưa chạy đủ nhiều để có khoảng tin cậy.
