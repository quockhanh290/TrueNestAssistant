# TGTRIAL — thử luồng môi giới trên Telegram thật

Bộ script này dùng **một tài khoản Telegram thử riêng**, không dùng tài khoản chính. Nó chạy mục
1–7 trong danh sách ngày 04/11/2026 và ca `TEXTFIRST`; không chạy các mục mini app 8–10. Script
không sửa code bot, không đọc DB bot và không tự kết luận thay cho Claude: kết quả tự chấm
`ĐẠT/SAI/KHÔNG RÕ` chỉ là chỉ báo, còn Claude phải đọc toàn bộ bằng chứng JSONL.

## Chủ dự án chuẩn bị một lần

1. Đăng nhập [my.telegram.org](https://my.telegram.org) bằng **tài khoản thử**, vào **API development
   tools**, tạo app và lấy `api_id`, `api_hash`.
2. Tạo thư mục `D:\TrueNest\secrets` ở ngoài repo và tạo
   `D:\TrueNest\secrets\tg_trial.env`:

   ```dotenv
   TG_API_ID=123456
   TG_API_HASH=điền_api_hash_của_tài_khoản_thử
   TG_PHONE=+84xxxxxxxxx
   BOT_USERNAME=ten_bot_khong_can_dau_at
   ```

3. Từ `D:\TrueNest\TrueNestTGT`, tự chạy đăng nhập đúng một lần:

   ```powershell
   python scripts/dev/tgtrial/login.py
   ```

   Script hỏi OTP trong terminal và chỉ hỏi mật khẩu xác minh 2 lớp nếu tài khoản có bật. Phiên
   được lưu tại `D:\TrueNest\secrets\tg_trial.session`. Không gửi file env/session cho Claude,
   không chụp màn hình chứa OTP, và không đặt hai file này vào repo.

4. Có thể kiểm tra phiên trong shell không tương tác; lệnh này không hỏi OTP/mật khẩu:

   ```powershell
   python scripts/dev/tgtrial/login.py --check
   ```

Cả `login.py` và `run_trial.py` từ chối chạy nếu env hoặc session nằm trong một cây Git. Chúng
không in `api_hash`, OTP hay chuỗi phiên và không ghi các giá trị đó vào JSONL.

## Claude chạy lượt thử

Xem kế hoạch mà không gửi gì:

```powershell
python scripts/dev/tgtrial/run_trial.py --dry-run --all
```

Chạy toàn bộ theo thứ tự 1–7 rồi `TEXTFIRST`:

```powershell
python scripts/dev/tgtrial/run_trial.py --all
```

Chạy riêng một ca:

```powershell
python scripts/dev/tgtrial/run_trial.py --only 3
python scripts/dev/tgtrial/run_trial.py --only TEXTFIRST
```

Mỗi lượt thật tự tạo hoặc dùng lại một kênh riêng tư và một nhóm riêng tư cùng tên
`TrueNest trial source`, đăng bốn bài giả và album 8 JPEG 960×800, rồi thao tác với bot. Script
giữ ít nhất một giây giữa các thao tác, chờ đúng thời gian `FloodWait`, timeout 60 giây cho mỗi
bước, đợi 65 giây trước ảnh trễ ở ca 5 và dừng trước 200 tin/thao tác. Không dùng tài khoản đang có dữ liệu thật vì các ca cố ý tạo
căn, bài trùng và nhu cầu thuê.

Mặc định, bản ghi nằm trong `scripts/dev/tgtrial/logs/tgtrial-*.jsonl`. Mỗi dòng có thời điểm,
hình dạng tin gửi (loại, số ảnh, độ dài; không ghi nguyên bài dài), toàn văn phản hồi bot, nhãn
nút và độ trễ. Có thể chọn nơi khác bằng `--log <đường-dẫn>`. Sau lượt chạy, Claude đọc các dòng
`exchange`, `scenario_verdict` và đối chiếu log/DB vận hành nếu được cấp quyền.

## Dọn dữ liệu thử

```powershell
python scripts/dev/tgtrial/run_trial.py --cleanup
```

Bot hiện có `/huy` cho trạng thái nhập dở và nút `Huỷ bài này` cho bài chờ. Xoá căn đã lưu chỉ
có luồng trong chi tiết căn (`🗑 Xoá tin` rồi `✅ Xoá luôn`), không có lệnh xoá trực tiếp theo mã.
Vì vậy cleanup chỉ huỷ phần chờ an toàn và in mã/nhãn đã trích từ phản hồi `Đã lưu ✅ (...)` để
người điều phối dọn chính xác qua DB; không bấm xoá mù.

## Kiểm tra offline

```powershell
python -m py_compile scripts/dev/tgtrial/common.py scripts/dev/tgtrial/login.py scripts/dev/tgtrial/run_trial.py scripts/dev/tgtrial/test_images.py scripts/dev/tgtrial/test_expectations.py
python -m unittest discover -s scripts/dev/tgtrial -p "test_*.py" -v
```

Các test chỉ sinh ảnh trong thư mục tạm và kiểm phần chấm mong đợi, hoàn toàn không kết nối mạng.
Nếu thiếu `tg_trial.env`, `run_trial.py --dry-run --all` báo rõ tệp thiếu và thoát mã `2`.
