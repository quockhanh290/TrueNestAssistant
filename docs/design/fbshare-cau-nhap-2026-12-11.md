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

Ảnh tải sẵn ngay khi bài hiện (bảng chia sẻ phải mở trong đúng lần chạm, không chờ tải được).

## 2. Câu chữ mới — chờ Khanh duyệt nguyên văn

| # | Chỗ hiện | Tiếng Việt | English |
|---|---|---|---|
| F1 | Báo sau khi chia sẻ xong | Đã chép sẵn chữ bài, dán vào nếu app chưa tự điền | Post text copied, paste it if the app did not fill it in |
| F2 | Báo khi bài Telegram quá dài | Bài dài quá chú thích ảnh của Telegram, tin gửi chỉ có chữ | The post is longer than a Telegram photo caption, so it goes as text only |
| F3 | Chú thích cuối màn (chỉ khi công tắc bật) | Ảnh đầu tiên làm ảnh bìa. Chia sẻ gửi kèm ảnh có tên; máy không hỗ trợ thì chép chữ, tải ảnh ở trên rồi đăng kèm. Bấm Sửa bài để chỉnh lời. | The first photo is the cover. Share sends the named photos too; if your phone cannot, the text is copied: download the photos above and add them. Tap Edit post to change the wording. |
| F4 | Tên công tắc Quản trị | Chia sẻ bài đăng kèm ảnh | (chỉ Quản trị, tiếng Việt) |
| F5 | Giải thích công tắc | Trống = tắt; all = mọi môi giới; hoặc mã Telegram cách nhau bằng dấu phẩy. | (chỉ Quản trị) |

Câu dùng lại đã có: «Đang chuẩn bị tin để gửi…» (thêm bản Anh «Preparing the message…»), «Đã gửi», «Chưa gửi», «Đã sao chép»,
«Đã sao chép, mở {channel} rồi dán bài».

## 3. Bảng đo — ba nhãn

Nhãn: **ĐXM** = đã xác minh (chạy/đọc được ở đây) · **TBC** = thiếu bằng chứng (theo hiểu biết/tài liệu, chưa thử máy) ·
**CK** = chưa ai kiểm.

### 3a. Bảng chia sẻ kèm tệp có mở không (mini app trong Telegram và ngoài)

| Nơi | Bảng chia sẻ kèm tệp | Nhãn | Ghi chú |
|---|---|---|---|
| Telegram iOS (WKWebView) | Có thể có (iOS 15+ có Web Share cấp 2 trong WKWebView) | TBC | Cần Khanh thử |
| Telegram Android (Android System WebView) | Nhiều khả năng **không** (WebView của Android không cài Web Share) → lùi về chép chữ + «Tải cả N ảnh» | TBC | Cần Khanh thử |
| Telegram Desktop / macOS / Web | Nhiều khả năng không | TBC | Lùi như trên |
| Safari iOS / Chrome Android ngoài Telegram | Có (Web Share cấp 2) | TBC | Mini app ngoài Telegram ít dùng |

### 3b. App đích nhận ảnh không, chữ đi kèm hay phải Dán

| App đích | Nhận ảnh | Chữ | Nhãn |
|---|---|---|---|
| Facebook (bài/nhóm) | Có, nhiều ảnh | Không tự điền (chính sách Facebook), phải Dán | TBC |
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
- **Lệch số đếm:** ảnh tải sẵn để chia sẻ đi qua cùng URL ký của NAMEBAR nên mỗi lần mở màn Bài đăng (công tắc bật) đếm
  thêm N lượt «tải ảnh có tên»; Telegram tải ảnh bìa cũng đếm 1. Chỉ ảnh hưởng tài khoản đã bật công tắc. Trước khi bật cho
  mọi người: thêm cờ riêng để tách lượt chia sẻ khỏi lượt tải (không đổi `_named_photo` hiện có).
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
