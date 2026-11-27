# Bật cầu WhatsApp: tạo app Meta và lấy 4 khoá (27/11/2026)

Mục đích: có một số WhatsApp doanh nghiệp (số thử Meta cấp miễn phí). Môi giới nhắn tin căn vào số đó,
và tin đi thẳng vào bot thử @truenest_assistant_stagingbot.

**Làm trên máy tính** từ bước 1 tới bước 6: trang quản trị của Meta trên điện thoại rất khó bấm.
Điện thoại chỉ cần để nhận mã xác nhận ở bước 2.

> Tên menu viết theo giao diện Meta cuối năm 2026. Nếu chữ trên màn hình khác một chút, tìm mục có cùng
> ý nghĩa. Có chỗ nào khác hẳn thì chụp màn hình gửi điều phối.

## Ba điều luôn giữ

- **Không dán khoá vào chat** (Telegram, Zalo, Claude). Khoá chỉ đi hai nơi: tệp trên VPS và ô trong trang Meta.
- Chỉ **Phone number ID** (bước 3) là không bí mật, gửi qua chat được.
- Meta chỉ hiện access token **một lần**. Chép xong thì dán ngay vào VPS (bước 7), đừng để trong sổ tay.

## Bảng khoá: lấy ở đâu, dán vào đâu

| Khoá | Lấy ở | Dán vào |
|---|---|---|
| `WA_PHONE_NUMBER_ID` | App → WhatsApp → API Setup (bước 3) | tệp VPS |
| `WA_ACCESS_TOKEN` | Business Settings → System users → Generate token (bước 4) | tệp VPS |
| `WA_APP_SECRET` | App → App settings → Basic → App secret (bước 5) | tệp VPS |
| `WA_VERIFY_TOKEN` | tự tạo trên VPS (bước 6) | tệp VPS **và** ô Verify token trên Meta (bước 8) |

Tệp VPS là `/etc/truenest/staging.env`.

## 9 bước

**1. Tạo app.** Vào developers.facebook.com → **My Apps** → **Create app**. Chọn mục đích
*Connect with customers through WhatsApp* (hoặc loại **Business** nếu Meta hỏi loại app). Đặt tên, ví dụ
`TrueNest Bridge Staging`. Ở ô Business portfolio, chọn Business Manager của TrueNest → **Create app**.
Nếu app chưa có WhatsApp: ở trang app bấm **Add product** → **WhatsApp** → **Set up**.

**2. Thêm số điện thoại thử vào ô "To".** Vào **WhatsApp → API Setup**. Ở dòng *From*, Meta cấp sẵn một
**số thử** (Test number); đó là số doanh nghiệp. Ở dòng *To*, bấm **Manage phone number list** →
**Add phone number** → nhập số WhatsApp đóng vai môi giới thử, kèm mã nước (+84…) → Meta gửi mã 5–6 số vào
WhatsApp của số đó → nhập mã → **Verify**.
- Số thử chỉ nhắn được với **tối đa 5 số** trong danh sách này. Không thêm số môi giới thật.
- Thêm số của Khanh trước. Số của Kevin thêm sau nếu cần.

**3. Lấy Phone number ID.** Vẫn ở **API Setup**, ngay dưới số thử có dòng **Phone number ID**: một dãy
khoảng 15 chữ số. Đây là mã của số, **không phải** số điện thoại. Chép lại; gửi qua chat được.

**4. Tạo token vĩnh viễn.** Mở business.facebook.com/settings → **Users → System users** → **Add**.
Tên `truenest-bridge`, vai trò **Admin** → **Create system user**. Với user vừa tạo:
- **Assign assets** → **Apps** → chọn app ở bước 1 → bật **Full control** → **Save**.
- **Assign assets** → **WhatsApp accounts** → chọn tài khoản WhatsApp của app (Meta tạo cùng số thử) →
  **Full control** → **Save**.
- **Generate new token** → chọn app ở bước 1 → Token expiration **Never** → tick
  `whatsapp_business_messaging` và `whatsapp_business_management` → **Generate token**.
- Bấm Copy. Làm luôn bước 7 cho dòng này. **Không** dùng "Temporary access token" ở trang API Setup:
  token đó hết hạn sau 24 giờ.

**5. Lấy App Secret.** Trang app → **App settings → Basic** → ô **App secret** → **Show** (Meta hỏi lại
mật khẩu Facebook) → Copy.

**6. Tạo verify token.** Đây là một chuỗi ngẫu nhiên do mình tự đặt. Tạo ở bước 7 bằng lệnh
`openssl rand -hex 24`, rồi chép chuỗi đó dùng hai nơi.

**7. Ghi 4 khoá vào VPS.** Cách nhanh: trong thư mục repo chạy `.\deploy\vps\set-wa-keys.ps1`. Lệnh hỏi ẩn
token và App Secret (dán vào, chữ không hiện), tự tạo verify token rồi chép nó vào clipboard, sao lưu tệp env,
ghi 4 dòng và in hai số đếm (phải ra 4 và 1). Cách tay bên dưới chỉ dùng khi lệnh lỗi. Trên máy Windows, mở PowerShell:

```powershell
ssh -i $HOME\.ssh\id_ed25519_vps root@103.82.26.218
```

Trong VPS:

```bash
openssl rand -hex 24            # chép chuỗi in ra: đó là WA_VERIFY_TOKEN, cũng dùng ở bước 8
nano /etc/truenest/staging.env
```

Trong nano, tìm các dòng `WA_...=` (nếu đã có sẵn mà trống thì điền vào đó, đừng thêm dòng trùng),
điền đủ 4 dòng:

```
WA_ACCESS_TOKEN=<token bước 4>
WA_PHONE_NUMBER_ID=<mã bước 3>
WA_VERIFY_TOKEN=<chuỗi openssl vừa tạo>
WA_APP_SECRET=<secret bước 5>
```

Lưu: Ctrl+O, Enter, Ctrl+X. Rồi kiểm (lệnh chỉ đếm, không in khoá):

```bash
chmod 640 /etc/truenest/staging.env && chown root:truenest /etc/truenest/staging.env
grep -cE '^WA_(ACCESS_TOKEN|PHONE_NUMBER_ID|VERIFY_TOKEN|APP_SECRET)=.+' /etc/truenest/staging.env   # phải ra 4
grep -cE '^WA_ACCESS_TOKEN=' /etc/truenest/staging.env                                               # phải ra 1
```

Xong thì báo điều phối **"đã ghi 4 khoá"** (chỉ câu đó, không kèm khoá). Điều phối sẽ bật cầu và đường hầm,
rồi gửi lại **địa chỉ webhook** dạng `https://….trycloudflare.com/wa-webhook`.

**8. Đặt webhook.** (Làm sau khi điều phối gửi địa chỉ.) Trang app → **WhatsApp → Configuration** → mục
**Webhook** → **Edit**:
- **Callback URL**: địa chỉ điều phối gửi (có đuôi `/wa-webhook`).
- **Verify token**: chuỗi openssl ở bước 7.
- **Verify and save**. Nếu báo lỗi: chụp màn hình gửi điều phối.
- Dưới mục **Webhook fields**, dòng `messages` → **Subscribe**.

Địa chỉ đường hầm đổi mỗi khi dịch vụ khởi động lại. Khi bot ops báo địa chỉ mới, vào lại bước 8 sửa
Callback URL rồi bấm Verify and save.

**9. Liên kết và thử.** Trên @truenest_assistant_stagingbot gõ `/linkwhatsapp` → bot trả mã `WA-XXXXXX`.
Trên điện thoại có số ở bước 2, mở WhatsApp, nhắn mã đó tới **số thử** (số ở dòng *From* bước 2).
Cầu báo liên kết xong. Sau đó forward một tin căn vào số thử: bot thử nhận tin, gửi thẻ tóm tắt và hỏi
trường còn thiếu ngay trong WhatsApp.

## Tắt khi có sự cố

Điều phối chạy `systemctl disable --now truenest-wa@staging truenest-tunnel-wa@staging`. Trên Meta có thể
bỏ Subscribe dòng `messages`. Không xoá app: tạo lại thì phải làm lại cả 9 bước.
