# Sẵn sàng đợt thử môi giới thật trên staging (đo 27/11/2026, 17:30 giờ VN)

Bot môi giới @truenest_assistant_stagingbot, bot khách @truenest_sale_stagingbot, VPS CloudFly, bản `15c1412f`.
Mọi số dưới đây đo bằng lệnh chỉ đọc qua ssh. Không ghi DB, không gọi set*, không đổi env/unit.

## 1. Dữ liệu thử trong DB staging

Có 4 tài khoản, **không có môi giới thật nào** và **chưa có deal nào**.

| Tài khoản | Căn (tg_listings) | Khách | Lịch xem | Nháp dán | Yêu cầu khách thuê | Ghi chú |
|---|---|---|---|---|---|---|
| 8214732977 (ADMIN, "Kevin Do") | 64 (18 đã gửi, 20 nháp, 24 đã xoá, 1 thiếu tin, 1 đã thuê) | 24 | 2 | 0 | 3 (đóng vai khách) | 24 trang chia sẻ, 5 bài liên môi giới |
| 9119079238 (Kevin, không giới hạn) | 14 (8 đã gửi, 5 nháp, 1 xoá) | 1 | 1 | 3 | 0 | đã nối Zalo + WhatsApp, 34 dòng nguồn cầu |
| 8848727396 ("Test Abc") | 2 nháp | 0 | 0 | 0 | 1 (đóng vai khách) | |
| -900000001 (chủ ảo R3) | 0 | 4 | 0 | 0 | 0 | 4 yêu cầu khớp |

Ngoài ra có 392 tệp ảnh, 167 vector ảnh, 80 căn trong kho công khai, 113 tin outbox.

**Đề xuất: làm mới hẳn DB staging.** Không nên xoá từng dòng.
- Căn và yêu cầu khách thuê của tài khoản thử sẽ hiện trong kho công khai và trong phần khớp liên môi giới. Như vậy môi giới thật sẽ nhận báo "có khách hợp" từ khách giả, và thấy căn giả trong kho.
- DB có 128 bảng. Xoá từng dòng dễ để lại dòng mồ côi (vector ảnh, bản dịch, kho). Chuyển nguyên DB sang chỗ khác rồi tạo DB rỗng thì sạch và lùi lại được.
- Giữ lại: `market_cells.db` (số liệu thị trường), thư mục `bridge/` (phiên đăng nhập Zalo/WA, cầu không phải quét lại QR), env, log.
- Phải làm lại sau khi dọn: Kevin gõ lại lệnh nối Zalo và WhatsApp; ba tài khoản thử đặt lại cài đặt cá nhân.

Script dựng sẵn, **chưa chạy**: `deploy/vps/pilot_reset_staging.sh`. Chạy không tham số chỉ in kế hoạch. Thêm `--yes` thì script làm 5 bước:
1. Chụp DB bằng API sao lưu của SQLite, rồi kiểm toàn vẹn.
2. Dừng 6 dịch vụ staging.
3. Chuyển DB và ảnh sang `backups/pre-pilot-<giờ>`, không xoá gì.
4. Chạy `db.migrate` để tạo DB mới.
5. Bật lại 6 dịch vụ, kiểm health, rồi in số dòng.

Lệnh lùi lại in ở cuối khi chạy.

## 2. Sao lưu R2

Hiện trạng: **chưa có bản sao lưu nào ra ngoài VPS.**
- `/etc/truenest/r2.env` và `/etc/truenest/backup.key` đều chưa có.
- `truenest-backup.timer` và `truenest-restore-test.timer` đang tắt.
- Các script `backup_r2.sh`, `restore_r2.sh`, `r2_tool.py` đã cài. Phép thử chữ ký S3 chạy đạt. Chạy thử khô cho staging thấy đủ DB 2,6 MB và 392 ảnh.
- Bot chỉ còn tự sao lưu ngay trên VPS: 7 bản trước mỗi lần migrate, ảnh mỗi đêm.

Có một lỗ hổng: hai unit sao lưu đang **cứng cho prod** (`backup_r2.sh prod`). Prod lại chưa chạy trên VPS. Bật timer lúc này sẽ sao lưu DB prod rỗng, còn DB của đợt thử thì không được sao lưu.

Cách sửa đã viết sẵn: hai tệp drop-in `deploy/vps/r2-staging-{backup,restore-test}.conf` chuyển hai unit sang staging. Tên unit giữ nguyên vì bot ops theo dõi đúng tên đó. **Khi cắt prod phải xoá hai drop-in này.**

Khanh chỉ cần chạy một lệnh: `.\deploy\vps\set-r2-keys.ps1`, xem mục C. Lệnh đó làm các việc sau:
- Hỏi 3 thứ: tên bucket, Access Key ID, Secret. Hai khoá nhập kín, không hiện chữ.
- Ghi `r2.env`, tạo `backup.key`, chép một bản `backup.key` về `Documents`.
- Cài drop-in, bật 2 timer, chạy ngay 1 lần sao lưu và 1 lần thử khôi phục, rồi in kết quả.

## 3. Hồ sơ hai bot staging (đọc bằng getMe, getMyCommands, getMyDescription, getMyShortDescription, getChatMenuButton)

| | Bot môi giới staging | Bot khách staging |
|---|---|---|
| Lệnh | 6 lệnh tiếng Việt: menu, clients, viewings, premium, thongbao, help | mặc định tiếng Anh; vi: "Tìm nhà thuê", "Trang chính" |
| Nút Menu | web_app → `<đường hầm>/v3/` | web_app → `<đường hầm>/v2/me` |
| Mô tả, mô tả ngắn | **trống ở mọi ngôn ngữ** | **trống ở mọi ngôn ngữ** |

Vì mô tả trống, môi giới mở bot lần đầu chỉ thấy một khung trống và nút Bắt đầu, không biết bot làm gì.
- Script soạn sẵn: `deploy/vps/set_bot_profile_staging.py`. Chạy không tham số chỉ đọc. Thêm `--apply` thì gọi setMyDescription và setMyShortDescription: bot môi giới một bản tiếng Việt mặc định, bot khách bản en mặc định và bản vi.
- Script không đụng tới lệnh và nút Menu, vì bot tự đặt lại hai thứ đó mỗi lần khởi động (`account/feat_menu.py` post_init, `renter/renter_menu.py`).
- Chưa so được với bot prod: lệnh đọc token prod bị chặn. Phần lệnh và Menu của prod do cùng một đoạn code đặt nên giống staging. Mô tả của prod thì chưa ai kiểm.

## 4. Đường hầm (chưa có tên miền)

| | Mini app (`truenest-tunnel-staging`) | Webhook WhatsApp (`truenest-tunnel-wa@staging`) |
|---|---|---|
| Loại unit | **tạm**: tạo bằng `systemd-run`, `Restart=no`, không enable | unit cố định, `Restart=on-failure`, đã enable |
| Đang chạy từ | 14/11 23:08, chưa khởi động lại lần nào | 24/11 11:49, chưa khởi động lại lần nào |
| Khi URL đổi | **không tự cập nhật**: `WEBAPP_URL` trong env giữ URL cũ | `tunnel_notify.py` ghi URL mới và báo bot ops; **Meta vẫn phải sửa tay** |
| Health hôm nay | `/api/health` qua đường hầm trả 200; bot ops báo p95 4,55 giây (web_slow) | đang chạy |

Rủi ro: VPS khởi động lại hoặc cloudflared chết thì cùng lúc hỏng ba thứ:
- Nút Menu.
- Mọi nút mở mini app.
- Mọi link `/s/` đã gửi cho khách, vì link mang tên miền cũ (`db/send_message.py:209`). Link đã gửi thì không cứu được.

Hiện **không có cảnh báo** cho chuyện này, vì kiểm sống chỉ gọi `127.0.0.1`.

Cách xử lý tạm, đã viết sẵn: `deploy/vps/staging_tunnel_fix.sh`.
- URL còn sống thì script không làm gì.
- URL chết thì script làm 4 bước: tạo lại đường hầm, ghi URL mới vào `WEBAPP_URL` (sao lưu env trước), restart web, bot và bot khách, rồi kiểm health qua URL mới.
- Khi bot ops báo đường hầm WA đổi địa chỉ, Khanh sửa Callback URL trong Meta như README đã ghi.

Cách sửa hẳn là tên miền + Caddy, theo quyết định làm sau cùng.

**Cập nhật 03/12/2026 (STAGING-DOMAIN):** Khanh duyệt tên miền cố định `staging.truenest.vn` qua **đường hầm Cloudflare có
tên** (không dùng Caddy), một đường hầm cho cả mini app và `/wa-webhook`. Sau khi chuyển: restart VPS hay cloudflared
không đổi địa chỉ, nút Menu và link `/s/` gửi từ lúc chuyển trở đi sống mãi; link `/s/` gửi trước lúc chuyển (tên
trycloudflare) vẫn chết. Hướng dẫn: `docs/ops/staging-domain-2026-12-03.md`; kỹ thuật: `deploy/vps/README.md`.

## 5. Rủi ro có thể chặn đợt thử

1. **Đường hầm** (mục 4). Rủi ro lớn nhất vì làm hỏng link đã gửi khách. Cách giảm: không restart VPS trong đợt thử, và chạy sẵn `staging_tunnel_fix.sh` khi có báo lỗi.
2. **Gói Free giới hạn 10 căn mỗi giờ** (`LISTING_RATE_FREE_PER_HOUR`, `db/listing_rules.py:845`). Môi giới mới thường chuyển tiếp một loạt bài cũ nên sẽ chạm trần ngay giờ đầu. Gói Premium hoặc chế độ dùng thử chung được 30 căn mỗi giờ.
   - Cách giảm: admin gõ `/pilotmode on` trên bot staging. Lệnh này ghi DB, nên cần Khanh OK.
   - Bật chế độ này thì mọi môi giới được tính năng Premium, và phí deal trong đợt thử được miễn và ghi lại.
3. **Trần AI cho môi giới mới**. Môi giới chưa có căn hoàn chỉnh nào dùng chung quỹ 1 USD/ngày, mỗi người 30 lượt/ngày (`ai/ai_budget.py:211-313`).
   - Chạm trần thì bot **lặng lẽ** chuyển sang bộ đọc luật, không báo môi giới. Chất lượng đọc bài giảm đúng vào lúc môi giới mới thử lần đầu.
   - Có căn hoàn chỉnh đầu tiên thì lên trần 100 lượt/ngày. Tổng toàn hệ thống 5 USD/ngày.
   - Chi phí AI staging 5 ngày gần nhất dưới 0,01 USD/ngày, nên tiền không phải vấn đề, chỉ là trần lượt.
   - Nâng trần được trong Quản trị › Cài đặt (`AI_NEW_BROKER_DAILY_CAP`).
4. **Cầu Zalo**: dùng giao thức không chính thức (zca-js), nick phụ có thể bị khoá.
   - Đã đăng nhập và đang chạy. Có một lần `bridge_conn` retrying lúc 15:27 rồi tự hồi phục.
   - Cầu vừa khởi động lại lúc 17:36, có thể do phiên khác đang deploy.
5. **WhatsApp số thử của Meta** chỉ nhắn được tới tối đa 5 số đã thêm vào ô "To". Môi giới mới muốn nối WhatsApp thì Khanh phải thêm số của họ ở Meta trước. Muốn bỏ giới hạn thì cần số thật đã xác minh.
6. **Báo lỗi**: bot ops chạy và gửi báo cáo 08:00 hằng ngày, timer kiểm sống mỗi 2 phút đang bật. Đường hầm chết thì không có báo (xem mục 4).
7. **Mini app chậm**: p95 4,55 giây hôm nay, do đường hầm nhanh đi qua HKG (đo 14/11: thêm 0,17–0,97 giây mỗi yêu cầu). Sẽ hết khi có tên miền. Nên nói trước với môi giới thử.
   - Sửa 03/12: câu "sẽ hết khi có tên miền" chưa đúng. Đường hầm có tên vẫn đi qua mép Cloudflare HKG/SIN (đo 03/12: 13/16 lần nối HKG, 3 SIN; `/api/health` qua hầm 0,18–0,22 giây, gọi thẳng 0,0025 giây). Tên miền sửa việc đổi URL, không làm nhanh hơn đáng kể; phần lớn p95 nằm ở app.
8. **Google Maps**: có khoá và chữ ký. Hạn mức và ngân sách chỉ xem được trong Google Cloud Console, **chưa ai kiểm**.
9. **Mô tả bot trống** (mục 3).
10. **Không có bản sao lưu ngoài VPS** (mục 2). Dữ liệu thật đầu tiên của môi giới sẽ chỉ nằm trên một máy.
11. Đĩa 22% (còn 60 GB), RAM còn 5,6 GB. Chưa thấy rủi ro.

## 6. Thứ tự đề xuất trước ngày mời
1. Khanh tạo khoá R2, rồi chạy `set-r2-keys.ps1`: có bản sao lưu đầu tiên của DB thử.
2. Khanh OK dọn dữ liệu, rồi chạy `pilot_reset_staging.sh --yes`.
3. Kevin nối lại Zalo và WA.
4. Chạy `set_bot_profile_staging.py --apply`.
5. Admin gõ `/pilotmode on`.
6. Thêm số WhatsApp của các môi giới thử ở Meta, nếu họ cần WA.
7. Điền số Zalo nhận tin và số WA vào `docs/pilot/huong-dan-moi-gioi.md` (2 chỗ `{…}`), rồi gửi tin mời kèm hướng dẫn.

## C. Việc Khanh làm: tạo khoá R2 trên Cloudflare (khoảng 5 phút)
Tên menu dưới đây chưa đối chiếu với giao diện Cloudflare hiện hành. Nếu khác tên, tìm mục có cùng ý nghĩa. Không dán khoá vào chat hay commit.
1. Vào dash.cloudflare.com → **R2 Object Storage** → **Create bucket**. Tên `truenest-backup`, vị trí Automatic → Create.
2. Trở lại trang R2 → **Manage API tokens** (hoặc "API" › "Manage R2 API Tokens") → **Create API token**.
   - Quyền: **Object Read & Write**.
   - Phạm vi: **Apply to specific buckets only** → chọn `truenest-backup`.
   - Thời hạn: Forever.
   - Bấm Create.
3. Trang kết quả hiện **Access Key ID** (32 ký tự) và **Secret Access Key** (64 ký tự) **một lần duy nhất**. Giữ trang mở.
4. Trên máy Windows, ở thư mục `D:\TrueNest\TrueNestAssistant`, chạy `.\deploy\vps\set-r2-keys.ps1`.
   - Gõ tên bucket.
   - Ô Account ID: bấm Enter để dùng số đã có.
   - Dán Access Key ID, rồi dán Secret. Hai khoá nhập kín, không hiện chữ.
5. Kết quả đạt khi thấy đủ 3 điều:
   - `r2.env: 4/4`.
   - `Result=success` cho cả hai dịch vụ.
   - Một dòng `last_ok sao luu` và một dòng `last_ok khoi phuc`.
6. Mở `Documents\truenest-backup-staging.key`, cất nội dung vào trình quản lý mật khẩu, rồi xoá tệp. Mất khoá này thì không giải mã được bản sao lưu nào.
7. Báo điều phối "đã bật R2 staging", dán các dòng kết quả. Trong các dòng đó không có khoá.
