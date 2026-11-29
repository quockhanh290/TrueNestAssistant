# Thăm dò tin nhóm Zalo (ZALOGROUP probe)

Mục đích: đo xem cầu Zalo có thấy tin nhóm không, có `uidFrom` không, và `uidFrom` có trùng người đã nhắn riêng cầu không. Chỉ ghi cấu trúc vào log; không nhập căn, không gửi gì vào nhóm.

Log chỉ có: id nhóm, có/độ dài `uidFrom`, băm 16 ký tự của `uidFrom` (để đối chiếu, không đảo ngược ra id), loại tin, TÊN các khoá của dữ liệu, độ dài chữ, số ảnh, `isSelf`, giờ. Không có nội dung, tên, số điện thoại, link ảnh.

## 1. Bật (chỉ ghi lệnh, chưa chạy)

Dùng drop-in của systemd, không sửa `/etc/truenest/*.env`:

```bash
sudo systemctl edit truenest-zalo@staging
# dán vào:
#   [Service]
#   Environment=ZALO_GROUP_PROBE=1
sudo systemctl restart truenest-zalo@staging
```

Cần bản có `zalo_bridge/groupprobe.js` đã deploy lên staging.

## 2. Khanh làm

Thêm số Zalo thử (tài khoản phụ của cầu) vào MỘT nhóm môi giới thật hoặc nhóm thử có vài người, rồi để vài người đăng tin như bình thường. Để chạy ít nhất một buổi. Cầu không nhắn gì, không thả cảm xúc, không đánh dấu đã đọc.

## 3. Đọc kết quả

```bash
sudo journalctl -u truenest-zalo@staging --since "2 hours ago" -o cat > /tmp/zalo_probe.log
python scripts/ops/zalo_group_probe_summary.py --log /tmp/zalo_probe.log --db /var/lib/truenest/staging/<tên DB>
rm /tmp/zalo_probe.log
```

Script mở DB chỉ đọc (bảng `zalo_links`), in số đếm: tin nhóm, tỷ lệ tin có `uidFrom`, số người gửi khác nhau, bao nhiêu người trùng tài khoản Zalo đã liên kết; id nhóm chỉ 4 ký tự cuối. Muốn xem tên khoá dữ liệu thì mở dòng log thô (chỉ có tên khoá).

## 4. Tắt

```bash
sudo rm /etc/systemd/system/truenest-zalo@staging.service.d/override.conf   # hoặc: sudo systemctl edit ... rồi xoá dòng Environment
sudo systemctl daemon-reload
sudo systemctl restart truenest-zalo@staging
```

Rồi rời nhóm bằng tài khoản phụ nếu không dùng nữa. Mặc định (không đặt biến) tin nhóm bị bỏ như cũ.
