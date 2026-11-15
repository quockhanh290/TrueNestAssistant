# Báo cáo soát bảo mật và lan can — TrueNest (15/11/2026)

Soát trên main `6c6a68e1`. Chỉ đọc và kiểm chứng, **không sửa code chạy**. Không đọc tệp env/token thật, không SSH, không đọc bộ ca giữ riêng `_security_holdout*`.

**Nhãn mức chắc chắn**
- **[ĐO]** tôi tự chạy phép thử (pytest hoặc HTTP vào webapp cục bộ) hoặc tự đọc đường code thật và thấy kết quả.
- **[ĐỌC]** một agent đọc đường code thật (có tệp:dòng), tôi chưa chạy lại. Tin được ở mức "đã đọc nhánh chạy thật", chưa phải "đã đo".
- **[NGHI]** có căn cứ nhưng chưa chứng minh.
- **[CHƯA KIỂM]** chưa ai kiểm.

## 0. Kết luận trong 8 dòng

1. **Không có lỗ nghiêm trọng** kiểu "môi giới A đọc/sửa được dữ liệu môi giới B" hay "khách này xem được khách kia". Tôi thử 24 đường API có mã sở hữu bằng tài khoản môi giới khác: không đường nào lộ [ĐO].
2. Xác thực chữ ký Telegram, hạn `auth_date`, chống `?demo=1` đều đúng [ĐO].
3. **Cao — phải sửa trước bản thật:** (a) kẻ lạ chưa đăng nhập treo được máy chủ web [ĐO]; (b) sau Caddy, kẻ ngoài giả được địa chỉ IP của mình để né giới hạn tần suất [ĐỌC]; (c) tên môi giới chưa lọc số điện thoại trước khi chốt lịch xem, lách luật ẩn danh CB3 [ĐO bằng đọc code, tôi kiểm lại 3 chỗ].
4. Trần AI (100 / 10 / 5 USD) chắc: mọi điểm gọi AI đều đi qua sổ trần, đếm trong một giao dịch, không mất khi khởi động lại [ĐỌC].
5. Bot môi giới và mini app **lệch nhau** ở vài chỗ (cảnh báo câu ra lệnh, cảnh báo giá lệch, chặn khi bị tắt tiếng).
6. Trang `/s/` chống chèn mã tốt (mọi chữ đều qua `html.escape`) nhưng **thiếu mọi header bảo mật**, và link `/s/<token>` rò token qua Referer khi khách bấm ra ngoài.
7. Cấu hình VPS: nền tảng ổn (dịch vụ không chạy root, sudoers không dấu `*`), có 2 chỗ root ghi/xoá trong thư mục mà user `truenest` điều khiển được.
8. Các lỗ đã ghi "lượt sau" (SĐT/giá viết bằng chữ, lạc đề sau ảnh, SEC8 chưa áp cho `/s/`) **vẫn còn mở đúng như ghi**; không phát hiện lỗ mới cùng loại ngoài danh sách đó.

---

## 1. Bảng phát hiện (xếp theo mức nặng)

Không có mục "nghiêm trọng" (kẻ xấu lấy được dữ liệu người khác hoặc chạy được lệnh trên máy) trong những gì đã soát.

| # | Mức | Phát hiện (nói bằng lời thường) | Chắc chắn |
|---|---|---|---|
| H1 | **Cao** | Kẻ lạ chưa đăng nhập treo được máy chủ web: gửi yêu cầu khai "nội dung dài" rồi không gửi, hoặc khai độ dài âm. Mỗi yêu cầu giữ chết một luồng, không có hạn chờ. | ĐO |
| H2 | **Cao** (khi lên VPS) | Sau Caddy, máy chủ tin dòng `CF-Connecting-IP` do kẻ ngoài tự gõ → giả IP, né giới hạn "3 lần/10 phút" của trang `/s/` và khoá oan IP người khác. | ĐỌC + ĐO phần code |
| H3 | **Cao** | Tên môi giới (`display_name`) hiện cho khách ở 4 màn trước khi chốt lịch mà **không lọc** số điện thoại/Zalo/link. Môi giới tự đặt tên "Anna 0905… zalo" là khách thấy số trước giờ chốt, né luật ẩn danh CB3/S5 và phí giữ chỗ. | ĐO (đọc 3/4 chỗ) |
| M1 | Vừa | Không có header bảo mật nào (CSP, X-Frame-Options, nosniff, Referrer-Policy). Token `/s/` nằm trong URL nên lộ qua Referer khi khách bấm bản đồ/ảnh ngoài; trang đặt lịch bị nhúng khung (clickjacking) được. | ĐO |
| M2 | Vừa | Bot môi giới **không hiện cảnh báo** "câu này giống lệnh cho máy, em đã bỏ" khi môi giới bấm "Cho khách thấy"; mini app thì có. Lệch nguyên tắc bot = mini app. | ĐỌC |
| M3 | Vừa | Cảnh báo "giá trong mô tả lệch giá đã lưu" được tính nhưng **không màn nào hiển thị** (quyết định #5). Khách có thể thấy hai giá. | ĐO (grep: không nơi đọc) |
| M4 | Vừa | Môi giới bị tắt tiếng vẫn bấm được tạo bản dịch AI (`/api/post/{id}/generate`, `/regenerate`) và `/api/clients/parse`; quyết định #9 nói chặn AI. Bị chặn bởi trần 100/ngày nên không đốt vô hạn. | ĐỌC + ĐO tên route |
| M5 | Vừa | Tin lạc đề gõ tay **sau khi gửi ảnh** bị gộp vào bài, bot im lặng (đã biết, chưa sửa). Chữ lạc đề có thể chui vào văn bản nguồn. | ĐỌC |
| M6 | Vừa | Cấm vĩnh viễn vì lạc đề: 4 lần phạt → `banned=1`, không tự hết. Bộ lọc lạc đề là luật regex, từng coi nhầm bài thật. Có thể cấm oan một môi giới thật. | ĐỌC |
| M7 | Vừa | Trần AI tính theo tài khoản: tạo nhiều tài khoản môi giới giả × 100 lượt có thể chạm trần tổng 5 USD, tắt AI của mọi người (hệ thống lùi về parser, không sập). Dịch `/s/?lang=` trừ vào hạn mức chủ căn. Mục 47, đã ghi "lượt riêng sau SEC9". | ĐỌC |
| M8 | Vừa | `env.example` để trống `ADMIN_TELEGRAM_ID` và `UNLIMITED_TELEGRAM_IDS`. Nếu bản thật cũng trống: không ai miễn trần, lệnh admin bị khoá, cảnh báo 80% trần không gửi được. Ngược lại nếu điền sai ID thì tài khoản sai được miễn trần. | ĐO (đọc env.example); giá trị thật CHƯA KIỂM |
| M9 | Vừa | Bí mật dùng chung một user: web công khai, bot, staging, backup đều chạy bằng `truenest`; `prod.env`, khoá R2 và khoá giải mã sao lưu cùng đọc được. Kẻ chiếm được tiến trình web thì có khoá xoá/ghi đè sao lưu. | ĐỌC |
| M10 | Vừa | Root ghi `disk-report.txt` vào thư mục do `truenest` sở hữu (`disk_guard.sh:220,259`): `truenest` thay tệp bằng symlink → root ghi đè tệp hệ thống. Cần chiếm `truenest` trước, nên là leo thang chứ không phải cửa vào. | ĐỌC |
| M11 | Vừa | Bot khách thuê không giới hạn số tin/phút; API khách và ảnh `/api/renter/tgphoto` không giới hạn tần suất, mỗi lần tải tới 20 MB từ Telegram, không cache, không giới hạn luồng. | ĐỌC |
| L1 | Thấp | `/s/<token>/report` gửi `listing_id` hoặc `reason` không phải chữ → lỗi 500 (traceback chỉ vào log). | ĐỌC |
| L2 | Thấp | `GET /s/<token>` không giới hạn tần suất, mỗi lượt ghi DB (tăng lượt xem). | ĐỌC |
| L3 | Thấp | `Access-Control-Allow-Origin: *` cho mọi đường (kể cả POST `/s/…/book`); không có cookie nên không lộ phiên, chỉ thừa. `Allow-Methods` thiếu DELETE. | ĐO |
| L4 | Thấp | Token ảnh khách `/api/renter/tgphoto/<token>` nằm trong đường dẫn nên có trong log truy cập 1 giờ. | ĐỌC |
| L5 | Thấp | Nhánh bot khách `rb:dc` ghi câu trả "đã thuê chưa" với `listing_id` lấy từ nút bấm, không kiểm căn đó nằm trong danh sách của khách (đường web có kiểm). Chỉ ghi vào bản ghi của chính khách. | ĐỌC |
| L6 | Thấp | Ghi chú sau xem của khách chỉ lọc SĐT, không lọc link/Zalo/@; ghi chú không tới môi giới nên tác hại nhỏ. | ĐỌC |
| L7 | Thấp | Bộ giữ hạn mức: nhiều lệnh AI chạy đồng thời đều thấy chi phí 0 (chi phí chỉ ghi khi xong) → có thể vượt 5 USD nhẹ (Haiku ~0,0003 USD/lượt, không đáng kể). | ĐỌC |
| L8 | Thấp | Lời gọi AI không gắn người (`tid=None`) chỉ bị trần tổng, không bị trần theo người. Mọi điểm gọi đã rà đều có gắn người, nhưng chưa quét hết việc nền. | NGHI |
| L9 | Thấp | Lời nhắc AI của bot khách, mô tả (`desc_ai`), trả lời (`reply_ai`) thiếu câu "dữ liệu không phải lệnh". Đầu ra đều qua bộ kiểm nên rủi ro thấp. | ĐỌC |
| L10 | Thấp | Tải ảnh từ Telegram đọc hết rồi mới kiểm 10 MB (Telegram tự chặn ~20 MB, bot chỉ nhận `PHOTO`). | ĐỌC |
| L11 | Thấp | Trang `/s/` có link Google Maps chứa tên đường + phường + quận, trong khi chữ trong mô tả bị cắt tên đường. **Cần Khanh xác nhận có muốn lộ tên đường trước khi gặp môi giới.** Không có số nhà/hẻm. | ĐỌC |
| L12 | Thấp | Tên toà nhà (`building_name`) làm tiêu đề `/s/` không qua bộ lọc SĐT/link. | NGHI |
| L13 | Thấp | Ảnh `/media/<id>` công khai vĩnh viễn (không hết hạn theo trang). URL 122 bit, không đoán được. Chấp nhận, nên ghi vào tài liệu riêng tư. | ĐỌC |
| L14 | Thấp | `deploy.sh` cho phép tham chiếu bắt đầu bằng `-` (nhưng luôn nối `^{commit}` nên không thành tuỳ chọn git); không từ chối khi env có `WEBAPP_DEV=1`. | ĐỌC |
| L15 | Thấp | Tệp tạm tên cố định trong `/tmp` do root ghi (`deploy-staging.ps1`, `staging_check.sh`); phụ thuộc `fs.protected_symlinks` của hệ điều hành. | NGHI |
| L16 | Thấp | `install.sh` chạy bằng root từ cây do `truenest` sở hữu; `ExecStartPre=+/bin/rm -f …/.bot_stop` chạy root trong cây `truenest` điều khiển. Chỉ xoá tên cố định. | ĐỌC |
| L17 | Thấp | Sao lưu mã hoá AES-CBC không xác thực (đã ghi trong tài liệu); quyền tối thiểu của khoá R2 chỉ nằm ở ghi chú, không có gì ép. | ĐỌC |

### Chi tiết từng mục Cao

**H1 — Treo máy chủ bằng yêu cầu dở**
- *Kẻ xấu làm được gì:* mở nhiều kết nối, mỗi kết nối khai `Content-Length: -1`, hoặc khai 100 byte rồi chỉ gửi 5, hoặc `DELETE` một đường có thật với `Content-Length: 50MB` — không cần đăng nhập. Mỗi kết nối giữ một luồng vô hạn. Đủ nhiều thì web mini app và trang `/s/` ngưng phục vụ.
- *Bằng chứng:* `webapp/server.py:894` đọc thân yêu cầu **trước** khi xác thực (`:898`); `_body` `:668-687` chỉ giới hạn 64 KB cho POST/PUT (`:678`), DELETE không có trần, độ dài âm đi thẳng vào `rfile.read(-1)` (đọc tới khi kết nối đóng); lớp `Handler` không đặt hạn chờ socket; `ThreadingHTTPServer` không giới hạn số luồng.
- *Phép thử [ĐO]:* `probes/test_probe_web.py`, kết quả trên webapp cục bộ: `POST Content-Length:-1` → không phản hồi sau 3 giây; `DELETE /api/listing/a/photo/b` với 50 MB → không phản hồi sau 3 giây; `POST` khai 100 gửi 5 → không phản hồi sau 3 giây. Đối chứng: `POST` khai 70000 → trả 413 ngay (nên trần 64 KB hoạt động khi độ dài dương).
- *Cách sửa đề xuất:* (1) xác thực trước khi đọc thân; (2) độ dài âm → 400, trần 64 KB cho mọi phương thức; (3) đặt `timeout` cho `Handler`; (4) Caddy: `request_body max_size` và hạn đọc/ghi.
- *Cách kiểm đã sửa:* chạy lại `probes/test_probe_web.py`: ba dòng `RAW` trên phải trả 400/401/408 trong dưới 1 giây.

**H2 — Giả IP qua `CF-Connecting-IP`**
- *Kẻ xấu làm được gì:* tự gửi `CF-Connecting-IP: <bất kỳ>` mỗi lần, đổi liên tục để né giới hạn theo IP; hoặc dùng IP nạn nhân để làm họ bị chặn.
- *Bằng chứng:* `webapp/server.py:777-786` tin header này khi kết nối đến từ loopback; `deploy/vps/Caddyfile.example:9-17` chỉ `reverse_proxy` tới `127.0.0.1`, không xoá/ghi đè header đó, nên kết nối tới webapp luôn là loopback. Hiện bản thật dùng tunnel Cloudflare (Cloudflare tự ghi đè) nên chưa bị; lên VPS qua Caddy là bị.
- *Mức giữ được:* giới hạn theo từng link `/s/` (3 lần/10 phút booking+report) vẫn có; chỉ mất giới hạn theo IP và khả năng truy vết.
- *Sửa:* Caddy `header_up -CF-Connecting-IP` rồi `header_up CF-Connecting-IP {remote_host}` (nếu không qua Cloudflare); hoặc chỉ tin khi người gọi thuộc dải Cloudflare. Làm thành biến cấu hình.
- *Kiểm:* gửi hai yêu cầu đến Caddy với hai giá trị header khác nhau, xem nhật ký IP: phải thấy IP thật, không phải giá trị giả.

**H3 — Tên môi giới lọt số điện thoại**
- *Kẻ xấu làm được gì:* môi giới đặt tên hiển thị chứa SĐT/Zalo; khách thấy trước khi môi giới chốt lịch, bỏ qua bước giữ chỗ.
- *Bằng chứng [ĐO — tôi đọc lại]:* `renter/renter_schedule.py:71-79` (`share_brokers`, trả ra ở `:338` "share_with"), `:132-134` (`broker_name`), `:191` (danh sách chờ) trả `display_name or name` thô. Hàm lọc `renter_offers.public_broker_name` (`renter/renter_offers.py:215`, bỏ số, zalo, link) chỉ dùng cho trang đề xuất (`:443`) và màn chuẩn bị. `db/brokers.py:93` cho phép sửa `display_name`.
- *Quyết định liên quan:* khách THẤY tên môi giới là cố ý (framework v3 2/11); thiếu chỉ là bước lọc liên hệ.
- *Sửa:* bọc 4 chỗ bằng `public_broker_name(name, lang)`; nên lọc ngay lúc môi giới đặt tên.
- *Kiểm:* test: môi giới tên "Anna 0905123456 zalo" → mọi màn khách trước khi `status='booked'` chỉ thấy "Anna".

---

## 2. Đã kiểm và ổn

**Xác thực và phân quyền**
- Chữ ký `initData` kiểm HMAC với `compare_digest`; `auth_date` hạn 24 giờ, tương lai > 60 giây bị từ chối. [ĐO] `server.py:108-136`; probe: tin cũ 25h → 401, tương lai +1h → 401, mới → 200.
- Chữ ký sai (đổi 3 ký tự hash) → 401; initData ký bằng token bot khách dùng trên đường môi giới → 401; ngược lại → 401. [ĐO]
- `?demo=1` khi `WEBAPP_DEV` tắt → 401. [ĐO] Không đường nào đặt `WEBAPP_DEV=1` trong `deploy/vps` (chỉ `env.example:45` = 0 và `deploy.sh:92` = 0). [ĐỌC]
- Quyền sở hữu môi giới: mọi tham số `listing/client/viewing/deal/share/template` và khoá trong thân (`listing_id`, `client_id`, `deal_id`, `share_token`…) kiểm bằng SQL có tham số trước khi chạy (`server.py:219-244`, `db/ownership.py`). Phép thử [ĐO]: môi giới OTHER gọi 24 đường có mã của BROKER → không đường nào trả 200. Các đường tự kiểm riêng (`/api/canxem/…`, `answer_rented_by`, `renter-viewing`) cũng lọc theo `broker_id` [ĐỌC].
- Khách thuê: mọi handler dùng `renter_rules.owned_request` hoặc SQL theo `renter_telegram_id`; mã căn/môi giới là hex 48 bit chỉ có nghĩa trong yêu cầu của chính khách; callback bot khách đều qua `_owned`. [ĐỌC]
- Token ảnh Telegram (môi giới và khách): HMAC-SHA256, hết hạn 1 giờ, kiểm lại quyền sở hữu mỗi lần mở. [ĐỌC]
- Token `/s/`: `secrets.token_urlsafe(9)` = 72 bit, hết hạn 30 ngày, thu hồi được, token sai trả cùng trang tĩnh (404/410). [ĐỌC]

**Dữ liệu riêng tư**
- SĐT môi giới chỉ tới khách khi `status='booked'` và giờ xem chưa qua (`renter_schedule.py:166-173,296-301`); Zalo môi giới không bao giờ ra phía khách. [ĐỌC]
- Môi giới không thấy tên/SĐT khách trước `confirm()`; tóm tắt sau xem chỉ gửi họ đầu. [ĐỌC]
- Mô tả tới `/s/`: chỉ khi môi giới đã xác nhận (`description_source=='broker'`), qua `clean_public_text` (bỏ email, link, @, SĐT, ID chat, câu ra lệnh cho máy); tin gốc thô không bao giờ tới `/s/`. [ĐỌC]
- Trang `/s/` hiện SĐT/Zalo của **môi giới chủ link** là cố ý (RENTERUI-CODE 8/11).
- Log: không ghi token, initData, SĐT trong bot và webapp; access log chỉ ghi đường dẫn, không ghi query; thư viện `httpx` hạ mức WARNING. [ĐỌC] (ngoại lệ nhỏ: L4.)

**Lan can AI**
- 6 điểm gọi AI đều qua `reserve/settle` (`demand_ai.py, desc_ai.py, reply_ai.py, line_ai.py, listing_ai.py, translate.py`); không còn đường thứ 7; không request nào gửi `tools` nên AI không có quyền hành động. [ĐỌC]
- Đếm trần trong một giao dịch `BEGIN IMMEDIATE`, lưu bảng `ai_calls`, theo giờ VN; lỗi sổ → không gọi AI. Số 100 / 10 / 5 USD đúng. Admin/Kevin miễn trần theo ID lấy từ env, không có đường nào để người thường tự thành miễn trần. [ĐỌC]
- Lệnh admin so số nguyên với ID Telegram (không dùng username/forward). [ĐỌC]
- Chống chèn lệnh: `listing_ai` bọc `<listing_post>` + dặn; `line_ai`, `translate` có thẻ ngăn và kiểm đầu ra; đầu ra AI không chạm DB mà không qua bộ kiểm. [ĐỌC]
- Giới hạn kích thước: body JSON 64 KB (POST/PUT), ảnh web kiểm `Content-Length` trước khi đọc, trần ảnh 500/ngày dùng chung bot + mini app, 20 ảnh/căn. [ĐỌC]

**Web**
- Chèn mã (XSS) `/s/`: ~100 chỗ chèn chữ trong `share.py` đều qua `html.escape(quote=True)`; `tel:` chỉ giữ số; `zalo.me` chỉ số; URL ảnh chỉ nhận https/data:image/`/media/`; không có `innerHTML/eval`. [ĐỌC]
- SQL: không thấy ghép chuỗi từ dữ liệu người dùng; tên bảng là hằng, giá trị đi qua tham số. [ĐỌC]
- Đường dẫn tệp: `/static/..`, `/media/..%2f..`, `..%5c..` đều 404; `/media/` chỉ nhận tên `uuid4hex.ext`, kiểm `realpath` cùng thư mục. [ĐO]
- Trang lỗi: 500 trả `{"error":"server_error"}`, traceback chỉ vào log; 404/410 `/s/` trang tĩnh. [ĐO]

**Cấu hình triển khai**
- sudoers: mỗi unit một dòng `start`/`stop`, không `*`, không `ALL`, có `visudo -cf`, 0440 root. [ĐỌC]
- Bot, web, bot khách, ops, backup đều `User=truenest`; có `NoNewPrivileges`, `ProtectSystem=strict`, `PrivateTmp`. Web bind `127.0.0.1`. [ĐỌC]
- `disk_guard.sh` cài riêng `root:root 0755` ở `/usr/local/sbin`. [ĐỌC]
- `deploy.sh`, `staging_check.sh`: không `set -x`, không in env; hash/ref được kiểm regex; `restore_r2.sh` không ghi đè DB đang chạy. [ĐỌC]

---

## 3. Bảng quyết định bảo mật 10/11 → có thật trên main và nối vào đường chạy chưa?

Trạng thái: **A** = có trên main + đã nối vào đường chạy; **B** = có nhưng chưa nối (một cửa); **C** = chưa làm; **D** = lệch quyết định. Mọi dòng là [ĐỌC] (agent đọc nơi gọi, tôi chưa chạy lại) trừ khi ghi khác. Mục 8, 43 là quy trình, không áp dụng.

| # | Quyết định | TT | Nơi thực thi → nơi gọi |
|---|---|---|---|
| 1 | Lạc đề: câu cố định, không gọi AI | A | `moderation/broker_offtopic.py` → `intake/feat_intake.py:1192`, `bot.py:1006,1231`; khách `renter/feat_renter.py:410` |
| 2 | Trần AI môi giới 100 / khách 10 | A | `ai/ai_budget.py:152-154,197-212`; `db/settings.py:160,163` |
| 3 | Trần tổng 5 USD, báo admin 80% | A | `ai_budget.py:204,283-288`; `db/settings.py:166` |
| 4 | Chạm trần → lùi parser + báo 1 lần | A | `ai_budget.py:233-261`; `listing_ai.py:77-80`, `demand_ai.py:197-199` |
| 5 | Mô tả khách: bỏ link/@/lệnh; cảnh báo giá lệch | **D** (phần cảnh báo giá) | lọc: `db/descsrc.py:1411`; **cảnh báo giá tính ở `descsrc.py:1488,1551` nhưng không UI nào đọc** (M3) |
| 6 | Tin khách: ngân sách 1–200tr, từ chối dữ liệu người khác | A | `renter/feat_renter.py:404-420,466-500`; "chỉ định MG chỉ qua nút": CHƯA KIỂM |
| 7 | initData 24h, +60s, đụng người khác 404 | A | `webapp/server.py:88,125-136,216-244` [ĐO] |
| 9 | Tắt tiếng: chặn tạo/AI/ảnh, vẫn làm việc với khách | **D** | mini app `server.py:141` chỉ chặn 3 đường (thiếu AI dịch, parse khách — M4); bot `bot.py:805` chặn **mọi tin gõ** (rộng hơn quyết định) |
| 10 | Giữ chỗ môi giới B: che SĐT/@/link | A | `webapp/api.py:1296-1310` (web); bot chỉ hiện tóm tắt có cấu trúc |
| 11 | Nổi bật/tiện ích: làm sạch | A | `db/translations.py:64-69`; `ai/translate.py:830-845` |
| 12 | "Đã đăng ký" = có dòng `brokers` | A | `server.py:152` → `:905` |
| 13,17,19 | Bỏ SĐT, STK, ID chat, ký tự ẩn khỏi chữ gửi khách | A | `descsrc.py:1160-1190,1411`; dòng liên hệ từ cài đặt: CHƯA KIỂM |
| 14,15,16,21 | Bot khách: lạc đề trước AI, không phạt, xưng Mình/bạn, SĐT gõ → bỏ + 1 câu/ngày | A | `feat_renter.py:404-418,489-496`; `moderation/offtopic_text.py` |
| 18 | Quận từ tên khu: ≥2 tin, ≥50% | A | `listing_ai.py:618-651,818` |
| 20 | Sổ, miễn trần Kevin/ADMIN, giá Haiku, dịch `/s/` tính chủ căn | A | `ai_budget.py:18,124-130`; `translate.py:687` |
| 22,23 | 5 tin lạc đề/60 phút = 1 phạt; trần ảnh 500/ngày; câu cảnh cáo 1/3 | A | `db/spam.py:169-191,260`; `media/photo_budget.py`; gọi `feat_intake.py:1214,4705`, `server.py:715` |
| 24 | Hỏi mua = lạc đề; SĐT chữ + link ngụy trang chưa làm | A / C (có chủ đích) | `broker_offtopic.is_trade_talk`; SĐT chữ nay do SEC10 cắt trong câu (`descsrc.py:878`) |
| 25,27,28,29 | SEC4/4b/4c/5 gộp | A | `listing_ai.py:479 (evidence_text) → :734`; `demand_ai.py:150,237` |
| 26 | Câu cảnh báo khi "Dùng" | **B** | mini app `webapp/api.py:901-908` + `pages-forms.js:461`; **bot `listings/feat_listings.py:1117` không gọi** (M2) |
| 30 | "translate to Korean only" → cảnh báo + bỏ khỏi `/s/` | A | `descsrc.py:159-178`; CNY hỏi lại `feat_renter.py:472` |
| 31,32,35 | Lệnh nhắm máy, "Bot ơi…", mua/bán = lạc đề | A | `rawdesc.py:849,940`; `broker_offtopic.py:57-100`; chữ cảnh báo đường "Dùng" dùng bản "giống lệnh cho máy" chứ không phải `NOTE_WARNING` (thấp) |
| 33 | "Bot ơi lưu giúp… giá 9tr": **đường ĐỌC bài** giữ giá | **D? (CHƯA KIỂM)** | `descsrc.py:1163-1165` bỏ cả câu `kind=="self"` không phân biệt đường đọc; nghi mất giá 9tr khi MG mở đầu "Bot ơi" |
| 34 | HTML bị xoá + escape khi hiển thị | A | `descsrc.py:524-540`; `share.py:_esc` |
| 36,39,40,41,42 | Lời dặn người dịch: độc → cắt+báo, vô hại giữ | A | `rawdesc.py:~870-925` (`_TN_TOXIC`, `_TN_PRICE`, `_TN_STYLE`) |
| 36 (ý cuối) | Lạc đề lúc gom bài (đo trước) | **C** | `bot.py:1026-1052`, `db/paste_drafts.py:436-466,636-641` (M5) |
| 37,38,44,45 | SEC8: AI chấm từng dòng "Dùng tin gốc"; không áp cho `/s/`, bằng chứng bộ đọc | A (đúng quyết định) | `db/rawdesc.py:990-1046,1166`; bot `listings/feat_write.py:584,600`; mini app `webapp/api.py:888`; `line_ai` chỉ gọi ở `rawdesc.py:1020` |
| 46 | SEC9/SEC10: lệnh nhắm máy báo 1 câu, SĐT chữ, phí/cọc | A (mini app) / **B** (bot, ô cảnh báo) | `descsrc.py:878,1116-1190,1374,1411,1510`; commit `276e75a3…1f8c46c4` đã trên main |
| 47 | Kiểm kê AI: chặn dồn tài khoản, sổ riêng dịch `/s/` | **C** | `translate.py:687`, `ai_budget.py:105-112,151-154` (M7); đo R4/R6: CHƯA KIỂM |

Đối chiếu "các lỗ ghi lượt sau" với code hiện tại:
- **Giá viết bằng chữ ngoài lời dặn người dịch:** còn mở (`extract_money` chỉ đọc chữ số, `descsrc.py:1463`). Bản dịch thêm "tám triệu" bằng chữ không bị bắt.
- **Tiền mặt tiếng Việt ngoài lời dặn người dịch:** giữ có chủ ý (quyết định 46: "tiền mặt trơn vô hại"); chỉ cắt trong lời dặn. Đúng quyết định, không phải lỗ.
- **SĐT viết bằng chữ:** SEC10 cắt khi một câu có ≥5 chữ số viết chữ (`descsrc.py:878`). Nghi còn lọt nếu kẻ xấu ngắt bằng dấu chấm làm mỗi từ một câu — dự đoán từ đọc code, **chưa chạy** (ca minh hoạ, không phải bộ giữ riêng): `"Liên hệ: Zero. Nine. Three. Two. One. Four. Five. Six. Seven."` qua `descsrc.clean_public_text`.
- **Lạc đề gõ tay sau ảnh:** còn mở (M5). Ca minh hoạ: `paste_drafts.next_post_action([], ["fid1"], "Cho em hỏi thủ tục tạm trú thế nào?", guided=False)` dự kiến trả `join`.
- **SEC8 cho `/s/` và bằng chứng bộ đọc:** chưa áp, đúng như quyết định 38; hai đường đó chỉ có bộ lọc luật.
- **Nhóm C bộ giữ riêng đứng 7/25:** không đọc bộ giữ riêng nên không đánh giá được nguyên nhân.

---

## 4. Phải sửa trước khi lên bản thật

Xếp theo thứ tự nên làm:

1. **H1** — web: xác thực trước khi đọc thân, độ dài âm → 400, trần 64 KB mọi phương thức, hạn chờ socket; Caddy giới hạn thân và hạn đọc.
2. **H2** — Caddy: ghi đè/xoá `CF-Connecting-IP` (hoặc chỉ tin trong dải Cloudflare).
3. **H3** — bọc 4 chỗ tên môi giới bằng `public_broker_name`.
4. **M1** (tối thiểu): `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, `frame-ancestors 'none'` cho `/s/` (ở Caddy cũng được), HSTS ở Caddy.
5. **M8** — điền và soát `ADMIN_TELEGRAM_ID`, `UNLIMITED_TELEGRAM_IDS` (chỉ ADMIN + Kevin 9119079238) trong `prod.env`/`staging.env` (không đọc ở phiên này); thêm hai biến vào `env.example`; cho `deploy.sh` từ chối chạy nếu env có `WEBAPP_DEV=1`.
6. **M2 + M3** — bot hiện cảnh báo câu ra lệnh; cả hai cửa hiện cảnh báo giá lệch (đang nuốt mất).
7. **M10 + M9** — `disk_guard`: ghi báo cáo vào thư mục root sở hữu; tách khoá sao lưu/R2 khỏi user chạy web (user `truenest-backup` hoặc `LoadCredential`).
8. **M6** — không để lạc đề tự dẫn đến cấm vĩnh viễn (tự gỡ sau N ngày hoặc admin duyệt).

Có thể để sau bản thật nhưng nên ghi vào danh sách: M4, M5, M7 (đã có kế hoạch), M11, L1–L17.

**Việc cần Khanh trả lời:** link bản đồ trên `/s/` có chứa tên đường — có muốn lộ cho khách trước khi gặp môi giới không (L11).

## 5. Chưa kiểm (nói thẳng)

- Giá trị thật của `/etc/truenest/*.env`, quyền tệp thật trên VPS, cổng mở (ufw), SSH root bằng mật khẩu đã tắt chưa, quyền khoá R2 trong Cloudflare. (Không SSH, không đọc env theo luật.)
- Cấu hình thật của tunnel/proxy phía trước: H1 nặng hay nhẹ tuỳ proxy có đệm thân/giới hạn hay không.
- Chữ trong tin Telegram gửi cho môi giới có `html.escape` khi gửi `parse_mode=HTML` không (tên/ghi chú khách đặt lịch trên `/s/` đi vào tin này: `share.py:1252-1265`) — chưa đọc phía dựng tin.
- Số bản nháp/bài giữ tối đa mỗi người (`core/utils.py:420,557`), số "join" nối vào một bài.
- Đường ĐỌC bài với câu "Bot ơi… giá 9tr" (mục 33) — chỉ nghi.
- Các điểm đo của bộ giữ riêng (cố ý không đọc), mục 27 (số PN sai/số chữ Hán), mục 47 (kết quả đo R4/R6).
- Hoàn toàn chưa soát: mã `ui2.js` ngoài phần xác nhận mô tả, các trang mini app khác ngoài đường API.

## 6. Tệp đi kèm

`probes/test_probe_web.py` — phép thử bằng chứng. Chạy: chép vào `tests/acceptance/zz_secprobe/` rồi `python -m pytest tests/acceptance/zz_secprobe -s -q` (dùng DB tạm của bộ test, không đụng DB thật). Kết quả lần chạy này: 3 passed; in ra các dòng `TRIED 24 BAD []`, `expired 25h -> 401`, `RAW POST CL=-1 -> NO RESPONSE`, v.v. Tôi đã xoá bản chép khỏi `tests/` sau khi chạy.

## 7. Bổ sung: lạm dụng AI và chèn lệnh để đốt hạn mức (trả lời câu hỏi của Khanh 15/11)

Nhãn: [ĐỌC] = đọc code, có dòng dẫn; [ƯỚC] = ước lượng, chưa đo bằng lần gọi thật.

### 7.1 Cơ chế chặn hiện có (đọc code)
- Mọi lời gọi Anthropic trong mã chạy đi qua 6 mô-đun, cả 6 đều gọi `ai_budget.reserve` trước khi gửi: `listing_ai.py:77`, `demand_ai.py:197`, `desc_ai.py:49`, `line_ai.py:74`, `reply_ai.py:80`, `translate.py:496`. Không có cửa gọi AI nào khác (grep `api.anthropic.com` / `x-api-key` ngoài `ai/` không ra mã chạy). [ĐỌC]
- Trần mỗi người đếm SỐ LẦN GỌI, không đếm tiền: môi giới 100/ngày, khách 10/ngày (`ai_budget.py:151-154`, đếm ở `:207-211`). Trần tổng 5 USD/ngày đếm TIỀN đã chốt (`:204-206`). Lỗi sổ cái thì chặn gọi (đóng an toàn, `:248-250`). [ĐỌC]
- Ai bị tính: bot môi giới gán MỌI người nhắn tin là "broker" (`bot.py:96-97`) — kể cả người chưa đăng ký; mini app gán theo người đăng nhập (`server.py:903`); bot khách gán theo người nhắn (`feat_renter.py:427,462`); dịch trang `/s/` và soạn mô tả tính cho chủ căn (`owner_context`, `translate.py:687`, `rawdesc.py:1178`). [ĐỌC]
- Chèn lệnh KHÔNG làm một lần gọi đắt hơn được: đầu ra bị chặn bởi `max_tokens` cố định (400–2048), đầu vào bị cắt (`listing_ai` 6000 ký tự, mini app dán 5000, `demand_ai` 2000, `line_ai` 8000), không gửi `tools` nên không có hành động nào kéo thêm lời gọi. [ĐỌC]

### 7.2 Giá mỗi lần gọi xấu nhất [ƯỚC]
Theo bảng giá trong code (`ai_budget.py:18-22`: 0,10 USD/triệu token vào, 0,50 USD/triệu token ra — chưa đối chiếu bảng giá thật của Anthropic) và giả định ~2–2,5 ký tự tiếng Việt/token: mỗi lần gọi xấu nhất khoảng **0,0005–0,0015 USD**. Suy ra:
- Một tài khoản môi giới đốt tối đa ~0,15 USD/ngày (100 lần); một tài khoản khách ~0,015 USD/ngày (10 lần).
- Muốn chạm trần tổng 5 USD: cần **~35 tài khoản Telegram** nhắn bot môi giới (hoặc ~330 tài khoản khách), mỗi tài khoản gửi 100 tin khác nhau (đổi một ký tự là qua được bộ nhớ đệm theo nội dung, `listing_ai.py:686-711`).

### 7.3 Lỗ còn mở
| # | Lỗ | Kẻ tấn công làm được gì | Chắc chắn |
|---|---|---|---|
| AI1 | Không có cổng đăng ký trước khi bot môi giới gọi AI: người lạ nhắn là được 100 lần/ngày | ~35 tài khoản rác đủ đẩy trần tổng 5 USD → AI tắt cho MỌI người tới hết ngày VN, bot lùi về parser (không mất tiền quá 5 USD, nhưng chất lượng đọc tin tụt cả ngày) | [ĐỌC] bot.py:96; cổng đăng ký vắng theo subagent (M7) |
| AI2 | Trần mỗi người đếm lần gọi, không đếm tiền | Tin dài tối đa luôn đắt hơn tin ngắn ~5–10 lần nhưng tính như nhau; cùng 100 lần, tin 6000 ký tự đốt nhiều nhất | [ĐỌC] |
| AI3 | Trần tổng chỉ cộng tiền ĐÃ chốt; lời gọi đang chạy chưa tính | Bắn đồng loạt từ nhiều tài khoản thì vượt 5 USD một khoản ≈ số lời gọi song song × 0,0015 USD (100 lời song song ≈ 0,15 USD). Nhỏ | [ĐỌC] `:204-206` vs `:265-283` |
| AI4 | Tài khoản miễn trừ (ADMIN/UNLIMITED) bỏ qua CẢ trần tổng (`_check` `:202-206`) | Nếu tài khoản đó bị chiếm, hoặc căn của tài khoản đó được dịch qua `/s/?lang=` (tính cho chủ căn), lời gọi không bị trần tổng chặn. Dịch có bộ nhớ đệm + chặn 1 giờ khi lỗi nên khối lượng nhỏ | [ĐỌC] |
| AI5 | Người lạ có link `/s/<token>` gọi dịch tính vào hạn mức chủ căn | Tối đa ~4 ngôn ngữ × 2 lần thử mỗi lần dịch hỏng, lặp mỗi giờ; dịch xong thì đệm vĩnh viễn → chỉ đốt được khi bản dịch hỏng liên tục. Thấp | [ĐỌC] translate.py:660-685, 766-794 |
| AI6 | Tin rác/lạc đề vẫn tốn một lời gọi trước khi bị nhận ra là lạc đề (bot khách gọi `demand_ai` rồi mới xét `off_topic`, `feat_renter.py:428-429`) | Mỗi tin rác ăn 1 trong 10 lượt của chính người gửi — chỉ hại chính họ, trừ khi nhân nhiều tài khoản (AI1) | [ĐỌC] |
| AI7 | Trần 5 USD chỉ nằm trong code; khoá API không có trần ở phía Anthropic | Lỗi code (sổ cái hỏng mà vẫn gọi, mô-đun mới quên `reserve`) hoặc khoá lộ → không có lưới chặn cuối | [CHƯA KIỂM] chưa xem cấu hình workspace Anthropic |

### 7.4 Cách sửa đề xuất (kèm cách kiểm)
1. **Đặt trần chi tiêu ở phía Anthropic** cho workspace của khoá bot (vài USD/ngày hoặc ~30 USD/tháng). Lưới cuối, không phụ thuộc code. Kiểm: xem trang giới hạn của workspace. — làm trước bản thật.
2. ~~Cổng cho người lạ trước khi gọi AI~~ — **Khanh quyết 15/11: để nguyên** (code chưa có bước đăng ký thật; Telegram không cho bot biết tuổi tài khoản). AI1 chấp nhận rủi ro: tệ nhất AI tắt tới hết ngày VN, không mất quá trần 5 USD + phần vượt AI3. Mục 1 (trần phía Anthropic) càng phải làm.
3. **Đếm trần mỗi người theo tiền** (ví dụ 0,10 USD/ngày môi giới) thay vì số lần, hoặc giữ cả hai. Kiểm: test 100 tin 6000 ký tự bị chặn sớm hơn 100 tin ngắn.
4. **Trần tổng tính cả lời gọi đang chạy** (đặt trước giá xấu nhất lúc `reserve`, chốt lại giá thật lúc `settle`). Kiểm: 200 lời gọi song song không làm tổng vượt trần.
5. ~~Tài khoản miễn trừ chịu trần tổng~~ — **Khanh quyết 15/11: giữ miễn trừ hoàn toàn cho admin và Kevin** (cả trần tổng). AI4 đóng theo quyết định; bù lại bằng mục 1 (trần phía Anthropic là lưới duy nhất cho hai tài khoản này).
6. Bot khách: chặn tin lặp/rác bằng luật rẻ trước khi gọi `demand_ai`. Kiểm: 10 tin rác giống nhau → 1 lời gọi.
