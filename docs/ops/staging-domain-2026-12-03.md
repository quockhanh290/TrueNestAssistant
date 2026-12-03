# Tên miền cố định cho bản thử: staging.truenest.vn (03/12/2026)

Mục đích: mini app staging và webhook WhatsApp staging dùng một địa chỉ không bao giờ đổi, thay hai đường hầm tạm
`*.trycloudflare.com` (đổi địa chỉ mỗi lần chạy lại, làm chết nút Menu và mọi link `/s/` đã gửi khách).
Cách làm Khanh duyệt 03/12: **đường hầm Cloudflare có tên, kiểu token**. Không mở cổng trên VPS, không lộ IP.

Không đụng hai bản ghi `truenest.vn` và `www` của trang landing: Cloudflare chỉ tạo thêm bản ghi `staging`.

## Phần Khanh làm (khoảng 10 phút)

Làm sau khi điều phối báo đã deploy commit STAGING-DOMAIN lên staging.

### Bước 1. Tạo đường hầm trong Cloudflare
1. Vào dash.cloudflare.com, chọn **Zero Trust** ở thanh bên trái.
2. Vào **Networks › Tunnels** (tên cũ: Access › Tunnels). Bấm **Create a tunnel**.
3. Chọn kiểu **Cloudflared**, đặt tên `truenest-staging`, bấm **Save tunnel**.
4. Trang tiếp theo hiện lệnh cài, dạng `cloudflared service install eyJ...`. Bấm nút chép lệnh, **chưa dán vào đâu cả**.
   KHÔNG chạy lệnh đó (VPS đã có cloudflared). Chỉ cần giữ chuỗi trong clipboard cho bước 3.
   Bấm **Next**.

### Bước 2. Thêm hai địa chỉ công khai, ĐÚNG THỨ TỰ
Ở trang **Route traffic / Public Hostnames** (có giao diện ghi là *Published application routes*):

Dòng 1 (cầu WhatsApp, phải thêm TRƯỚC):
- Subdomain: `staging` · Domain: `truenest.vn` · Path: `wa-webhook.*`
- Service Type: `HTTP` · URL: `127.0.0.1:18090`
- Bấm **Save**.

Dòng 2 (mini app), bấm **Add a public hostname**:
- Subdomain: `staging` · Domain: `truenest.vn` · Path: để trống
- Service Type: `HTTP` · URL: `127.0.0.1:18081`
- Bấm **Save**.

Danh sách cuối cùng phải có dòng `wa-webhook.*` nằm trên dòng không có path. Nếu ngược thì kéo đổi thứ tự hoặc xoá
dòng mini app rồi thêm lại.

### Bước 3. Ghi token lên VPS (một lệnh trên Windows)
Mở PowerShell ở `D:\TrueNest\TrueNestAssistant` (đã `git pull`), chạy:

```powershell
.\deploy\vps\set-tunnel-token.ps1
```

Khi hỏi, dán chuỗi đã chép ở bước 1 (cả dòng lệnh cũng được, script tự tách token). Chữ không hiện khi dán là đúng.
Kết quả đúng là các dòng:
- `duong_ham=active health_ten_mien=200`
- `wa_webhook_qua_ten_mien=403` (403 là đúng: đã tới cầu WhatsApp, chỉ thiếu mã xác minh)
- `Xong: duong ham co ten dang chay`

Nếu `health_ten_mien` = 530 hoặc 1033: chờ 1 phút rồi chạy lại. Nếu = 404: kiểm lại bước 2.
Lúc này mini app VẪN dùng địa chỉ cũ; chưa ai thấy khác gì.

### Bước 4. Đổi webhook trong Meta
1. developers.facebook.com › app WhatsApp › **WhatsApp › Configuration** › mục **Webhook** › **Edit**.
2. Callback URL: `https://staging.truenest.vn/wa-webhook`
3. Verify token: giữ nguyên (không cần biết giá trị; nếu ô trống thì lấy bằng lệnh in ở cuối `set-wa-keys.ps1`).
4. Bấm **Verify and save**. Phải thấy dấu tích xanh, trường `messages` vẫn được đăng ký.

### Bước 5. Báo điều phối
Gửi đúng câu: "đã xong 4 bước tên miền staging". Điều phối chạy bước chuyển bên dưới.

## Phần điều phối làm sau bước 5 (chạy trong Git Bash, không phải PowerShell: PowerShell không có `<`)

```bash
ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --check' < deploy/vps/staging_domain_cutover.sh
```

Phải thấy `KET QUA: san sang --apply`. Dòng `Main Mini App dat trong BotFather` của 2 bot: nếu có chữ `CO` thì nhờ
Khanh vào BotFather › bot › Bot Settings › Configure Mini App sửa URL thành `https://staging.truenest.vn/v3/`
(bot khách: `/v3/me`). Rồi:

```bash
ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --apply' < deploy/vps/staging_domain_cutover.sh
```

Script: tắt watcher đường hầm tạm, sao lưu env, ghi `WEBAPP_URL=https://staging.truenest.vn`, khởi động lại web + 2 bot
(bot tự đặt lại nút Menu), kiểm `/api/health` và nút Menu 2 bot trỏ tên miền mới, rồi tắt 2 đường hầm tạm.
Bước nào hỏng thì tự lùi về đường hầm tạm. Lùi bằng tay:

```bash
ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 'bash -s -- --rollback' < deploy/vps/staging_domain_cutover.sh
```

(sau khi lùi, webhook Meta phải đổi lại sang địa chỉ đường hầm tạm WhatsApp, xem `deploy/vps/README.md`).

## Sau khi chuyển: kiểm tay
- Đóng hẳn Telegram rồi mở lại @truenest_assistant_stagingbot, bấm Menu: mini app mở, thanh địa chỉ (nếu xem được) là `staging.truenest.vn`.
- Gửi một căn cho khách thử: link `/s/` bắt đầu bằng `https://staging.truenest.vn/s/`.
- Nhắn WhatsApp vào số cầu: bot trả lời như cũ.
- Link `/s/` đã gửi khách TRƯỚC lúc chuyển (tên trycloudflare) không cứu được; gửi lại nếu cần.

## Cái tên miền KHÔNG sửa
Độ chậm: đường hầm có tên vẫn đi qua Cloudflare ở Hồng Kông/Singapore như đường hầm tạm (đo 03/12: 0,18–0,22 giây
mỗi lượt qua hầm, gọi thẳng trong máy 0,0025 giây). p95 4,55 giây chủ yếu do app, không do đường hầm.
