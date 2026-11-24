# DEPLOYFIX — cầu Zalo/WA không được deploy khởi động lại, unit mới không được cài, đường hầm WA chết vì quyền thư mục (24/11/2026)

## Đo trên VPS bản thử (24/11, 11:40–11:50 giờ VN, chỉ đọc trừ các lệnh điều phối đã duyệt)

1. **Deploy d3b2c284 không khởi động lại `truenest-zalo@staging`**: journal chỉ có lần Started 10:41 và lần điều phối restart tay 11:42, trong khi web@staging restart 11:39 do deploy.
   - Nguyên nhân gốc: `opsctl _registry` in `registry: bo qua muc khong hop le: '' 'truenest-zalo@staging.service'` (và tương tự cho wa). Hai khối `[[service]]` của zalo/wa trong `deploy/vps/registry.toml` **không có trường `name`**, mà `registry_tsv` trong `opsctl` bỏ mọi mục có tên không khớp `^[a-z0-9][a-z0-9-]{0,40}$`.
   - Vì thế `deploy.sh` (bước 4 đọc danh sách từ `opsctl _registry`) không thấy cầu; sudoers sinh bởi `install.sh` cũng không có dòng start/stop cho chúng (`grep -c zalo /etc/sudoers.d/truenest*` = 0).
2. **Unit mới không được cài**: release d3b2c2849ab9 có `truenest-wa@.service` và `truenest-tunnel-wa@.service`, nhưng `/etc/systemd/system` không có. `deploy-staging.ps1` chỉ cài lại `deploy.sh`, không chạy `install.sh`.
3. **Đường hầm WA chết**: `PermissionError: [Errno 13] Permission denied: '/var/lib/truenest/staging/bridge/wa'`.
   - `bridge/` thuộc root:root 755, user truenest không tạo được thư mục con; `install.sh` không tạo `bridge/`.
   - `tunnel_notify.handle_line` nhắn bot ops TRƯỚC khi ghi tệp, và lỗi ghi làm chết cả tiến trình → systemd Restart → địa chỉ mới → nhắn lại. Đo được 2 lần chạy, 2 địa chỉ trong journal.

## Sửa

- **D1 — registry có tên.** Thêm `name = "zalo-staging"` và `name = "wa-staging"` vào hai khối connector. Mọi khối `[[service]]` phải qua đúng bộ kiểm của `opsctl` (không dòng "bo qua"). Đường hầm WA KHÔNG vào registry: mỗi lần restart là một địa chỉ mới, deploy không được làm đổi địa chỉ.
- **D2 — install.sh tạo thư mục cầu.** Với mỗi env prod và staging:
  - `$TN_VAR/$e/bridge` thuộc truenest, quyền 0750;
  - `bridge/zalo` và `bridge/wa` thuộc truenest, quyền 0700.
  - Dùng `run install -d -o truenest -g truenest -m ...`, giống các thư mục khác.
- **D3 — tunnel_notify không chết vì lỗi ghi tệp.** Ghi tệp trạng thái lỗi (OSError) thì:
  - in một dòng cảnh báo ra stderr, không in token;
  - nhớ địa chỉ trong tiến trình;
  - không raise, đường hầm tiếp tục chạy.
  Cùng địa chỉ xuất hiện lại trong cùng tiến trình thì không nhắn lại. Luật cũ giữ nguyên: nhắn hỏng thì không ghi, lần sau thử lại.
- **D4 — deploy-staging cài unit/registry khi đổi.** Trước bước `deploy.sh <hash> staging`:
  - so sha256 của từng `deploy/vps/truenest*.service|timer|slice` và `registry.toml` ở commit đích với bản đang cài (`/etc/systemd/system/<tệp>`, `/etc/truenest/registry.toml`);
  - lệch, hoặc thiếu tệp, thì giải nén `deploy/vps` của commit đích ra một thư mục tạm trên VPS (`git archive`), chạy `bash <tạm>/install.sh --force-registry`, rồi xoá thư mục tạm;
  - in `da cai lai unit/registry` hoặc `unit/registry khop`.

  `deploy.sh` sau đó đọc registry mới, nên tự khởi động lại các cầu đang enable. Không enable/disable gì.

## Không làm
- Không thêm đường hầm vào registry.
- Không đổi `deploy.sh`.
- Không đụng radar-*.
- Không chạy gì trên VPS trong lượt code. Cài lên VPS do điều phối duyệt sau.
