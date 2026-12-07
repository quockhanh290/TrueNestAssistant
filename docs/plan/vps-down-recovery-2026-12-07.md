# Nếu VPS chết: hệ thống có bị gián đoạn không, phục hồi thế nào — 07/12/2026

Đo lúc ~14:20 giờ VN 07/12, chỉ đọc. Nhãn: **[đã xác minh]** đo/đọc · **[ước lượng]** chưa đo · **[chưa kiểm]**.

**Khanh chọn 07/12 (popup): phương án A — phục hồi nguội có kiểm chứng.** B/C chưa làm.

## 0. Trả lời thẳng

Với **một VPS**, "VPS chết mà không gián đoạn" là **không thể**: bot Telegram, mini app và DB đều chỉ chạy ở một máy.
Câu hỏi đúng là hai con số: **mất bao lâu thì chạy lại** (thời gian phục hồi) và **mất tối đa bao nhiêu dữ liệu** (điểm phục hồi).

| | Hiện tại (sau khi bật R2 hôm nay) | Nếu làm phương án A dưới đây |
|---|---|---|
| Mất dữ liệu tối đa | tới **~24 giờ** (sao lưu R2 mỗi đêm ~03:30) [đã xác minh lịch] | **≤ 1 giờ** (hoặc vài giây nếu sao lưu liên tục) |
| Thời gian chạy lại | **không biết** — chưa có hướng dẫn dựng lại, chưa diễn tập; nhiều khoá bí mật chỉ nằm trên VPS [đã xác minh] | **1–3 giờ** [ước lượng, phải diễn tập để có số thật] |

## 1. VPS đang giữ gì, mất VPS thì lấy lại từ đâu

| Thứ | Ở đâu ngoài VPS | Mất VPS thì | Nhãn |
|---|---|---|---|
| Mã nguồn | GitHub `main` | `git clone` | đã xác minh |
| Unit systemd, script cài | trong repo `deploy/vps/` (`install.sh`) | cài lại | đã xác minh |
| DB staging + ảnh | R2 `truenest-backup`, mã hoá, mỗi đêm | `restore_r2.sh` (ảnh giải tay) | đã xác minh 07/12 |
| Khoá giải mã sao lưu `backup.key` | trình quản lý mật khẩu của Khanh | dán lại | đã xác minh (Khanh báo đã cất) |
| Ảnh căn đã lên R2 `truenest-images` (3,76 nghìn tệp) | Cloudflare | không mất | đã xác minh (đếm trên trang R2) |
| **`/etc/truenest/*.env`** (token 2 bot staging, token bot ops, khoá AI, Maps, 4 khoá WhatsApp, token R2 kho ảnh, `registry.toml`) | **không có bản nào ngoài VPS**. Windows chỉ có token 2 bot prod + khoá AI + `.env` cũ (08/11) | phải đi lấy lại từng khoá ở BotFather, Anthropic, Google, Meta, Cloudflare — chậm nhất, dễ sót | đã xác minh |
| Token đường hầm Cloudflare (staging, sau này prod) | lấy lại được trong Zero Trust | tạo/sao lại token, chạy cloudflared ở máy mới — **tên miền tự trỏ sang máy mới, không phải đổi DNS** | đã xác minh cấu hình; chuyển máy: chưa kiểm |
| Phiên cầu Zalo / WhatsApp (`bridge/`) | không sao lưu, theo thiết kế | quét QR Zalo lại; WA dùng token Meta | đã xác minh |
| Python 3.12, venv, mô hình embed (85 MB) | dựng lại từ repo + hub | ~30–60 phút tải/cài | ước lượng |
| Radar (chung máy) | sao lưu của Radar chỉ ghi vào `/root/backup-staging` **trên chính VPS** | mất cùng VPS | đã xác minh (đọc unit `radar-backup`); việc của phiên Radar |

Điểm mạnh sẵn có: bot dùng long-polling (không cần IP cố định) và tên miền đi qua đường hầm Cloudflare có tên,
nên máy mới chỉ cần có token là nhận việc — không chờ DNS.

## 2. Ba mức

**A. Phục hồi nguội có kiểm chứng (khuyên làm ngay, gần như không tốn tiền)**
1. Sao lưu bí mật: mã hoá `/etc/truenest/` (trừ `backup.key`) bằng chính `backup.key`, đẩy lên R2 cùng lượt sao lưu đêm.
2. Sao lưu DB **mỗi giờ** thay vì mỗi đêm. DB mã hoá hiện ~87 KB/bản; 24 bản/ngày ≈ 2 MB/ngày, ~720 lượt ghi R2/tháng — trong hạn mức miễn phí [ước lượng từ kích thước đo].
3. Viết `deploy/vps/RESTORE.md` + script `rebuild_host.sh`: máy Ubuntu trống → cài → lấy bí mật + DB + ảnh từ R2 → bật dịch vụ.
4. **Diễn tập một lần** trên VPS thuê theo giờ (vài nghìn đồng), đo thời gian thật, rồi xoá máy thử. Bot thử chạy token staging trong lúc staging thật tạm dừng (2 bản cùng token không chạy song song được).
- Cổng kiểm: diễn tập ra số phút thật; `restore_r2` đạt trên máy mới; mini app staging trả 200 qua tên miền cũ.

**B. Máy dự phòng ấm (khi bắt đầu thu tiền / > 50 MG)**
VPS nhỏ thứ hai đã cài sẵn, tắt bot; khi máy chính chết: khôi phục bản R2 mới nhất + bật dịch vụ + chạy cloudflared. Thời gian chạy lại ~15–30 phút [ước lượng]. Tốn thêm tiền VPS hằng tháng. Máy Windows **không** nên làm dự phòng: hay ngủ/khởi động lại (đã đo 05/12).

**C. Gần như không gián đoạn**
Sao chép DB liên tục (kiểu Litestream lên R2, mất ≤ vài giây) + tự chuyển máy. Phức tạp, chưa đáng ở 15 MG.

## 3. Việc chưa ai kiểm
- Cloudflare có cho hai máy cùng chạy một đường hầm có tên không (nếu có thì B chuyển máy gần như tức thì).
- Nhà cung cấp VPS (CloudFly) có bản chụp ổ đĩa trả phí không — một lựa chọn rẻ cho phần "dựng lại máy".
