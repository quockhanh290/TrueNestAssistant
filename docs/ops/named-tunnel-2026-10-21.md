# Đường hầm Cloudflare có tên cho mini app TrueNest

Ngày soạn: 21/10/2026. Mục đích: thay đường hầm tạm (trycloudflare, URL đổi mỗi lần chạy lại) bằng một đường hầm có tên, URL cố định dạng `https://app.<miền-của-bạn>`.

Nhãn: [đã đo] = đọc từ mã/máy này; [chưa kiểm] = soạn theo tài liệu Cloudflare, chưa chạy thử trên máy này.

## 0. Điều kiện

- Một tên miền đã thêm vào tài khoản Cloudflare (nameserver trỏ về Cloudflare, trạng thái Active). Chưa có thì chưa làm được các bước dưới.
- Máy Windows này bật 24/7: đường hầm chỉ sống khi máy và `cloudflared` chạy.
- Mọi lệnh chạy trong PowerShell. Không dán nội dung tệp `.json` thông tin đăng nhập hay token vào chat, git hay báo cáo.

## 1. Chọn tên miền con

Ví dụ `app.<miền>`. Chọn một lần rồi giữ: mọi link `/s/<token>` gửi khách từ nay đều mang tên này, đổi tên là link chết lần nữa.

## 2. Đăng nhập và tạo đường hầm [chưa kiểm]

```powershell
$cf = "C:\Program Files (x86)\cloudflared\cloudflared.exe"
& $cf tunnel login            # mở trình duyệt, chọn đúng tên miền; tạo tệp cert.pem trong %USERPROFILE%\.cloudflared
& $cf tunnel create truenest  # in ra UUID và tạo %USERPROFILE%\.cloudflared\<UUID>.json
& $cf tunnel route dns truenest app.<miền>
& $cf tunnel list
```

Ghi lại `<UUID>`. Tệp `<UUID>.json` và `cert.pem` là bí mật: không đưa vào repo.

## 3. Tệp cấu hình [chưa kiểm]

Sao `scripts\ops\cloudflared-config.example.yml` thành `%USERPROFILE%\.cloudflared\config.yml`, sửa `<UUID>`, đường dẫn `credentials-file` và `app.<miền>`. Ingress trỏ `http://127.0.0.1:8080` (webapp mặc định nghe 127.0.0.1:8080 [đã đo: webapp/server.py:69-70]), mục cuối bắt mọi thứ khác trả 404.

Kiểm cú pháp: `& $cf tunnel ingress validate` và `& $cf tunnel ingress rule https://app.<miền>/v2/` (phải khớp luật tới 8080).

## 4. Chạy như dịch vụ Windows để tự khởi động [chưa kiểm]

Mở PowerShell bằng quyền Administrator:

```powershell
& $cf --config "$env:USERPROFILE\.cloudflared\config.yml" service install
```

Lưu ý: dịch vụ Windows chạy bằng tài khoản SYSTEM nên có thể không đọc được `%USERPROFILE%\.cloudflared`. Nếu dịch vụ không lên, sao `config.yml` và `<UUID>.json` sang `C:\Windows\System32\config\systemprofile\.cloudflared\` (hoặc `C:\ProgramData\cloudflared\`) và sửa `credentials-file` cho khớp. Xem trạng thái: `Get-Service cloudflared`.

## 5. Chuyển TrueNest sang URL mới

1. Tạo/ghi tệp `webapp_url.txt` ở thư mục repo, một dòng, không dấu `/` cuối, ví dụ `https://app.<miền>`. [đã đo: start-all.ps1 dòng 15-20 đọc tệp này; tệp nằm trong .gitignore nên không bị pull ghi đè]. Hiện tệp chứa URL trycloudflare cũ.
2. Chạy `.\start-all.ps1` (tự tắt bản cũ, chỉ còn 1 bot + 1 webapp). Nút Menu của bot sinh từ `WEBAPP_URL` lúc khởi động, nên bắt buộc restart.
3. Cần repo không có tệp `.py` sửa dở (script từ chối chạy nếu có, trừ khi đặt `TRUENEST_FORCE=1`).

## 6. BotFather [chưa kiểm]

Trong @BotFather: `/mybots` > bot > Bot Settings > Menu Button > Configure menu button > nhập `https://app.<miền>/v2/`. Nếu bot có Main Mini App: Bot Settings > Configure Mini App (hoặc Main App) > đổi URL thành `https://app.<miền>/v2/`. Nếu có Mini App đặt tên (`/myapps`) có URL cũ thì sửa luôn. Mã không đặt menu button bằng API trong đường dẫn đã đọc (chưa grep `set_chat_menu_button`: [chưa kiểm]).

## 7. Tắt hai đường hầm tạm cũ

Chỉ làm SAU khi bước 8 qua. Nhận diện đúng theo dòng lệnh (chỉ tiến trình có `--url`, không đụng dịch vụ có tên):

```powershell
Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe' OR Name='cloudflared-windows-amd64.exe'" |
  Where-Object { $_.CommandLine -match 'tunnel\s+--url' } |
  Select-Object ProcessId, CommandLine        # xem trước
# Khi chắc chắn đúng 2 tiến trình quick tunnel:
# ... | ForEach-Object { Stop-Process -Id $_.ProcessId }
```

Dịch vụ có tên chạy `tunnel run`, không có `--url`, nên không bị khớp. Nên kiểm danh sách in ra trước khi dừng.

## 8. Cách kiểm

```powershell
.\scripts\ops\check_public_url.ps1
curl.exe -I https://app.<miền>/v2/
```

Mong đợi: mã 200 trên `/v2/`. Webapp không có `/healthz` [đã đo: không có trong webapp/server.py], dùng `/v2/`. Trên điện thoại: mở bot, bấm Menu, thấy app. Gửi thử một link chia sẻ mới từ app, mở trong trình duyệt.

## 9. Link `/s/<token>` cũ đã gửi khách

[đã đo] Link dựng từ `WEBAPP_URL` lúc gửi (feat_sendclient.py:537, webapp/api.py:701, 760). Link đã nằm trong tin nhắn của khách mang URL trycloudflare cũ. Khi đường hầm tạm tắt hoặc URL đổi, các link đó chết (không có chuyển hướng tự động, vì chính tên cũ không còn trỏ về máy này). Token vẫn nằm trong DB nên dữ liệu không mất.

Cách xử lý:
- Trước khi tắt quick tunnel, để nó chạy song song một thời gian (cả hai cùng trỏ 8080 nên link cũ vẫn mở được chừng nào tiến trình còn sống và URL không đổi). Webapp không kiểm Host [chưa kiểm kỹ] nên phục vụ cả hai.
- Với link khách còn cần: gửi lại bằng "chia sẻ" từ app (tạo token mới với URL mới), hoặc ghép tay `https://app.<miền>/s/<token>` từ token cũ (token trong DB, link cũ có token ở cuối). Có thể thao tác này vẫn hợp lệ vì đường dẫn `/s/<token>` không phụ thuộc tên miền [chưa kiểm bằng thử].
- Nếu DB có URL tuyệt đối lưu sẵn (ảnh, bài đăng chứa link tạm): [chưa kiểm]. Nên chạy truy vấn tìm chuỗi `trycloudflare` trong DB (chỉ đọc) trước khi tắt đường hầm cũ.

## 10. Quay lại nếu hỏng

Đặt lại `webapp_url.txt` thành URL quick tunnel còn sống, chạy `.\start-all.ps1`; đổi lại URL trong BotFather.
