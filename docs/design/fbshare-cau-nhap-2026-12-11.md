# FBSHARE 11/12: Chia sẻ bài đăng kèm ảnh — câu chữ nháp + bảng đo

Khanh giao 11/12 («Giao 1 phiên làm thử đi», rồi «Làm cho cả các kênh khác luôn nhé»).
Đi sau công tắc Quản trị **«Chia sẻ bài đăng kèm ảnh»** (`POSTSHARE_BROKERS`), **mặc định trống = tắt**:
gộp main/staging không đổi gì với môi giới. Bật thử: ghi mã Telegram của tài khoản thử (nhiều mã cách nhau dấu phẩy);
`all` = mọi môi giới.

## 1. Hành vi khi công tắc bật cho môi giới đó

Nút **Chia sẻ** ở màn Bài đăng (`/listings/:id/post`):

| Kênh đang chọn | Máy có bảng chia sẻ kèm tệp | Máy không có |
|---|---|---|
| Facebook | Chép chữ bài + mở bảng chia sẻ của máy với tối đa 10 ảnh có tên (ảnh bìa trước), **không** gửi chữ kèm (Facebook bỏ chữ điền sẵn) → môi giới chọn Facebook, Dán chữ | Như cũ: chép chữ + câu nhắc dán; ảnh tải bằng «Tải cả N ảnh» ở trên |
| Zalo | Chép chữ + bảng chia sẻ với ảnh **và** chữ (app nào nhận chữ thì tự điền) | Như cũ |
| Nhóm Telegram (Telegram 8.0+) | Máy chủ lưu sẵn một tin: ảnh bìa có tên + chữ bài làm chú thích; Telegram mở hộp chọn chat (cả nhóm, kênh). Bài dài hơn 1024 ký tự: tin chỉ có chữ | Telegram cũ: như cũ (`t.me/share/url`, chỉ chữ) |

Khanh 11/12 «không làm chậm app»: mở màn không tải ảnh nào. Ảnh chỉ tải khi chạm Chia sẻ, và chỉ trên máy có bảng chia sẻ kèm tệp.
Trong lúc tải, nút Chia sẻ đổi thành «Đang tải ảnh 3/10…» (không im lặng). Tải xong thì mở bảng ngay; máy nào đòi bảng mở trong đúng lần chạm (iOS) thì hiện «Ảnh đã sẵn sàng, bấm Chia sẻ lần nữa», lần chạm sau mở ngay.

## 2. Câu chữ mới — chờ Khanh duyệt nguyên văn

| # | Chỗ hiện | Tiếng Việt | English |
|---|---|---|---|
| F1 | Báo sau khi chia sẻ xong | Đã chép sẵn chữ bài, dán vào nếu app chưa tự điền | Post text copied, paste it if the app did not fill it in |
| F2 | Báo khi bài Telegram quá dài | Bài dài quá chú thích ảnh của Telegram, tin gửi chỉ có chữ | The post is longer than a Telegram photo caption, so it goes as text only |
| F3 | Chú thích cuối màn (chỉ khi công tắc bật) | Ảnh đầu tiên làm ảnh bìa. Chia sẻ gửi kèm ảnh có tên; máy không hỗ trợ thì chép chữ, tải ảnh ở trên rồi đăng kèm. Bấm Sửa bài để chỉnh lời. | The first photo is the cover. Share sends the named photos too; if your phone cannot, the text is copied: download the photos above and add them. Tap Edit post to change the wording. |
| F4 | Tên công tắc Quản trị | Chia sẻ bài đăng kèm ảnh | (chỉ Quản trị, tiếng Việt) |
| F5 | Giải thích công tắc | Trống = tắt; all = mọi môi giới; hoặc mã Telegram cách nhau bằng dấu phẩy. | (chỉ Quản trị) |
| F6 | Chữ trên nút Chia sẻ trong lúc tải (đếm lên theo từng ảnh, có vòng quay) | Đang tải ảnh {got}/{n}… | Loading photos {got}/{n}… |
| F9 | Dòng ghi chú khi chọn kênh Facebook (máy có bảng chia sẻ) — **Khanh duyệt nguyên văn 11/12** | Ảnh tự tải lên, bài viết đã sao chép, chỉ cần dán vào ô viết bài. | Photos upload by themselves and the post text is copied: just paste it into the post box. |
| F8 | Báo khi đã chia sẻ mà không chép được chữ | Chưa chép được chữ bài: bấm Sao chép bài đăng rồi dán vào | Could not copy the post text: tap Copy post, then paste it |
| F7 | Báo khi máy đòi chạm lại | Ảnh đã sẵn sàng, bấm Chia sẻ lần nữa | Photos are ready, tap Share again |

Câu dùng lại đã có: «Đang chuẩn bị tin để gửi…» (thêm bản Anh «Preparing the message…»), «Đã gửi», «Chưa gửi», «Đã sao chép»,
«Đã sao chép, mở {channel} rồi dán bài».

## 3. Bảng đo — ba nhãn

Nhãn: **ĐXM** = đã xác minh (chạy/đọc được ở đây) · **TBC** = thiếu bằng chứng (theo hiểu biết/tài liệu, chưa thử máy) ·
**CK** = chưa ai kiểm.

### 3a. Bảng chia sẻ kèm tệp có mở không (mini app trong Telegram và ngoài)

| Nơi | Bảng chia sẻ kèm tệp | Nhãn | Ghi chú |
|---|---|---|---|
| Telegram iOS (WKWebView) | **Có** — Khanh thử iPhone 11/12 ~11:00 Calgary trên staging 6d0c93ab: «thử trên iphone ổn rồi đó» (kênh Facebook) | **ĐXM** | Chi tiết từng bước (1 lần bấm, Dán) Khanh báo gộp là ổn |
| Telegram Android (Android System WebView) | Nhiều khả năng **không** (WebView của Android không cài Web Share) → lùi về chép chữ + «Tải cả N ảnh» | TBC | Cần Khanh thử |
| Telegram Desktop / macOS / Web | Nhiều khả năng không | TBC | Lùi như trên |
| Safari iOS / Chrome Android ngoài Telegram | Có (Web Share cấp 2) | TBC | Mini app ngoài Telegram ít dùng |

### 3b. App đích nhận ảnh không, chữ đi kèm hay phải Dán

| App đích | Nhận ảnh | Chữ | Nhãn |
|---|---|---|---|
| Facebook (bài/nhóm) | Có, nhiều ảnh (iPhone, Khanh thử 11/12) | Không tự điền, phải Dán (Khanh thử: bản cũ chữ trống, bản 6d0c93ab ổn) | ĐXM trên iPhone |
| Zalo | Có | CK | CK |
| WhatsApp | Có | Có thể đi kèm làm chú thích | TBC |
| Instagram | Bảng chia sẻ thường chỉ nhận 1 ảnh vào Feed/Story | Phải Dán | TBC |
| Messenger | Có | CK | CK |
| Nhóm Telegram qua `shareMessage` | **1 ảnh** mỗi tin (kết quả inline chỉ có một ảnh, không có album) + chú thích ≤ 1024 ký tự | Có, đi kèm | TBC (tài liệu Bot API, chưa thử máy) |
| Nhóm Telegram qua bảng chia sẻ kèm tệp | Nhiều ảnh | Telegram iOS thường giữ chữ làm chú thích | TBC |

### 3c. Đã xác minh ở đây

- Công tắc tắt mặc định; `GET /api/post/<id>` trả `share_files` đúng theo công tắc (test).
- `POST /api/listing/<id>/post-share-prepared`: tắt → 403, không gọi Telegram; bật → `savePreparedInlineMessage` loại ảnh với URL ảnh có tên đã ký (https, máy chủ công khai) + chú thích là chữ bài; bài > 1024 (đếm UTF-16) → loại chữ; căn của môi giới khác → 404; chưa có bài ngôn ngữ đó → 400; Telegram lỗi → 502 (test, Telegram giả lập).
- `navigator.share` / `window.Telegram` chỉ nằm trong lớp bọc nền tảng; màn không gọi `fetch` (test).
- **Số đếm tải ảnh không lệch:** ảnh cho bảng chia sẻ và ảnh bìa Telegram đi đường `/api/sharephoto/` (cùng chữ ký
  với ảnh có tên của NAMEBAR, không ghi vào số lượt tải); chỉ lượt môi giới tự chạm tải mới được đếm (test).
- **Chưa** đo độ dài bài thật (DB căn chỉ trên VPS): chưa biết bao nhiêu % bài vượt 1024 ký tự → Telegram gửi chỉ chữ.

## 4. Thử trên máy thật (Khanh làm — phiên Claude không đăng gì công khai)

1. Quản trị → «Chia sẻ bài đăng kèm ảnh» → ghi mã Telegram của Khanh.
2. @truenest_assistant_stagingbot → Quản lý căn → một căn có ảnh → Bài đăng.
3. Chọn từng kênh, bấm Chia sẻ, ghi vào bảng: bảng chia sẻ có mở không · app đích nhận mấy ảnh · chữ có tự điền không.
   Facebook/Zalo: chỉ tới màn soạn bài rồi **huỷ**, hoặc đăng chế độ «Chỉ mình tôi».
4. Nhóm Telegram: gửi vào một nhóm thử → xem ảnh có dải tên + chú thích.

## 5. Đề xuất bật

Chưa bật cho mọi người tới khi có bảng 3a trên iOS và Android. Nếu Android không mở được bảng chia sẻ (khả năng cao),
đường Telegram vẫn có lợi ngay (ảnh + chữ một chạm), còn Facebook/Zalo trên Android giữ cách cũ (chép chữ + tải ảnh).

## 6. Đo tốc độ (Khanh 11/12 «không làm chậm app») — đã xác minh, máy Windows đang tải nặng

Máy chủ thật trong máy, DB tạm, 1 căn 6 ảnh, Chromium 390px. API đo 30 lần, mở màn đo 25 lần, tính tới lúc chữ bài hiện. Đơn vị ms.

| Lượt | GET bài p50 / p95 | GET căn p50 / p95 | Mở màn Bài đăng p50 / p95 | Lượt tải ảnh khi mở 25 lần |
|---|---|---|---|---|
| main d0091d15, lần 1 | 16,0 / 19,0 | 77,7 / 85,1 | 1346 / 1488 | 0 |
| main d0091d15, lần 2 | 13,2 / 20,3 | 50,9 / 71,9 | 1267 / 1465 | 0 |
| Nhánh, công tắc tắt | 12,3 / 17,6 | 65,3 / 91,7 | 1123 / 1426 | 0 |
| Nhánh, công tắc bật, lần 1 | 21,1 / 40,3 | 74,6 / 192,6 | 1074 / 1370 | 0 |
| Nhánh, công tắc bật, lần 2 | 18,3 / 20,8 | 64,9 / 79,5 | 1139 / 1302 | 0 |

Lần 1 của «bật» có GET căn p95 192 ms, nhưng code GET căn không đổi; đo lại thì còn 79,5 ms, nên đó là nhiễu do máy tải nặng.
Không chỉ số nào vượt ngưỡng «p95 tăng hơn 15% và hơn 50 ms». Mở màn không tải ảnh nào; ảnh chỉ tải khi chạm Chia sẻ.
Script đo: `scripts/fbshare_perf.py <repo> <nhãn> [on]`.

### Ảnh chia sẻ nhẹ hơn (Khanh 11/12 «Làm vậy đi»)

Ảnh cho bảng chia sẻ và Telegram: rộng 1280 px (dải tên co theo cùng tỉ lệ), JPEG chất lượng 80. Ảnh «Tải ảnh» vẫn 1600 px như cũ.
Đo cùng máy, 6 ảnh, 5 vòng: mỗi ảnh 350 KB (tối đa 453) → **168 KB (tối đa 222)**; máy chủ vẽ 6 ảnh song song 330 → 574 ms
(máy đang tải nặng, chênh có thể có nhiễu). Ước (chưa đo trên điện thoại): 10 ảnh 3,5 MB → 1,7 MB, 4G tốt ~0,8–1 giây, 4G yếu ~3 giây.

### Tải ngầm khi mở màn (Khanh 11/12 «tải ảnh lúc bấm vào bài đăng», thay «chỉ tải khi chạm»)

Bài hiện xong thì tải ngầm ảnh chia sẻ, chỉ khi công tắc bật và máy có bảng chia sẻ kèm tệp (máy không có thì không tải gì).
Chạm Chia sẻ lúc ảnh đã sẵn: chép chữ + mở bảng ngay trong lần chạm, iPhone chỉ cần bấm 1 lần. Chạm lúc còn đang tải: nút đếm
«Đang tải ảnh x/N…», tải xong mở bảng (máy từ chối thì nhắc chạm lần nữa). Kiểm trên màn thật Chromium có giả lập bảng chia sẻ:
6 ảnh tải ngầm trước khi chạm, chạm 1 lần bảng nhận 6 ảnh, bộ nhớ tạm có chữ bài, 0 lỗi trang.

| Lượt (công tắc bật, có giả lập bảng chia sẻ) | GET bài p50 / p95 | GET căn p50 / p95 | Mở màn p50 / p95 | Ảnh tải khi mở 26 lần |
|---|---|---|---|---|
| Tải ngầm | 17,4 / 20,4 | 73,1 / 79,2 | 1210 / 1561 | 156 (6 mỗi lần) |

So với main (p95 mở màn 1465–1488): p95 +73–96 ms (+5–6 %), dưới ngưỡng 15 %; p50 nhanh hơn. Mỗi lần mở màn tốn ~1 MB dữ liệu
(6 ảnh × ~170 KB) khi công tắc bật.

### Nút WhatsApp (Khanh 11/12 «Thêm nút whatsapp đi»)

Kênh thứ tư «WhatsApp»: máy có bảng chia sẻ thì ảnh + chữ bài đi qua bảng (như Zalo); máy không có thì chép chữ và mở
`wa.me/?text=` (WhatsApp mở sẵn chữ, không kèm ảnh). Không có câu chữ mới. Chưa kiểm trên máy thật.

### Zalo mở thẳng app (Khanh hỏi 11/12) — thiếu bằng chứng
Không tìm thấy đường nào từ trang web mở thẳng Zalo kèm ảnh: `openShareSheet` (tối đa 10 ảnh) chỉ có trong Zalo Mini App;
nút chia sẻ web của Zalo chỉ chia sẻ link. Cách nhanh nhất: ghim Zalo vào Yêu thích của bảng chia sẻ iPhone.
