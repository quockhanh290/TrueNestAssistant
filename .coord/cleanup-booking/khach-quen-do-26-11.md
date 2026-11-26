# Khách quen đặt lịch bằng số mới — đo 26/11

Việc Khanh giao 26/11 (việc 2 của lô dọn dẹp). Luật đã duyệt 24/11: khách được coi là khách quen của
môi giới khi (a) trang /s/ gắn sẵn khách của chính môi giới đó, hoặc (b) số khách gõ, sau khi chuẩn hoá,
khớp với một hồ sơ có số đã mở của chính môi giới đó. Khách quen thì môi giới thấy đủ số ngay. Khách lạ
thì số bị che tới khi môi giới bấm Xác nhận.

## Có hai đường đặt lịch, mỗi đường nhận ra khách theo cách riêng

**Trang /s/ (web công khai, không đăng nhập).** Đường này nhận ra khách theo thứ tự:
1. Trang gắn sẵn khách: dùng đúng khách đó và hiện số.
2. Số đã chuẩn hoá khớp một hồ sơ có số đã mở: dùng hồ sơ đó và hiện số.
3. Số khớp một hồ sơ đang mở (không tính hồ sơ đã thuê hoặc đã huỷ): dùng hồ sơ đó nhưng vẫn che số.
4. Không khớp gì: tạo hồ sơ mới và che số.

Trang /s/ là trang web thường, không có initData của Telegram, nên máy chủ không biết telegram id của
người đặt.

**Bot khách (đặt lịch qua lời mời).** Đường này dùng hồ sơ đã gắn vào lời mời. Nếu lời mời chưa gắn hồ
sơ thì so số. Cách so số ở đây khác trang /s/: chỉ so chuỗi sau khi bỏ dấu cách, không chuẩn hoá, nên
"+84 938…" không khớp "0938…". Nếu khách chọn liên hệ qua Telegram thì số để trống và không so gì cả, nên
mỗi lần khách tạo yêu cầu mới là một hồ sơ mới. Bảng yêu cầu của khách có lưu telegram id, nhưng bảng hồ
sơ khách thì không có cột này.

## Số đo

Đo bằng pytest trên DB tạm, gọi đúng hàm đặt lịch thật của trang /s/. Mỗi ca bắt đầu với 1 hồ sơ
"Chi Lan", số 0938471256, số đã mở.

| Ca | Nhận ra đúng khách | Hiện số | Số hồ sơ sau đặt |
|---|---|---|---|
| Link chung, cùng số | có | có | 1 |
| Link chung, cùng số dạng +84 | có | có | 1 |
| Link chung, **số mới**, cùng tên | **không** | không | **2** |
| Link gắn khách, số mới | có | có | 1 (số mới ghi vào ghi chú) |
| Link chung, số mới, tên khác | không | không | 2 |

DB thử ở máy Windows (chỉ đọc): có 1 cặp "cùng telegram id + cùng môi giới" mà đã thành 2 hồ sơ khác
nhau. Đây là đường bot khách. n = 1, mới là dữ liệu thử.

Kết luận: ca lọt là **link chung + số mới**. Trên trang /s/ hiện không có khoá nào khác để nhận ra khách,
vì trang không biết telegram id. Khớp theo tên thì không an toàn: người lạ trùng tên sẽ được xem số của
khách quen.

## Đề xuất

- **Đ1. Bot khách: dùng telegram id, không đổi luật hiện số.** Khi lời mời chưa gắn hồ sơ, tìm lời mời
  trước đó của cùng telegram id với cùng môi giới mà đã có hồ sơ, rồi dùng lại hồ sơ đó. Cùng lúc, đổi
  cách so số sang số đã chuẩn hoá (dùng hàm chuẩn hoá chung). Đường này vốn đã mở số khi môi giới xác
  nhận, nên đổi này chỉ bớt hồ sơ trùng, không mở số sớm hơn.
  Cổng kiểm: cùng một telegram id đặt 2 lần với cùng môi giới thì còn 1 hồ sơ; telegram id khác thì 2 hồ
  sơ; số "+84…" khớp hồ sơ "0…"; đột biến bỏ phép tra telegram id thì test đỏ.
- **Đ2. Trang /s/ mở trong Telegram thì gửi initData (đổi luật hiện số, cần Khanh quyết).** Khi /s/ được
  mở dưới dạng mini app của bot khách, trang gửi initData. Máy chủ kiểm chữ ký, lấy telegram id, rồi nối
  sang hồ sơ qua lời mời cũ. Đây là khoá khách quen thứ ba, khác (a) và (b). Mở trình duyệt thường thì
  vẫn như hiện nay.
- **Không đề xuất** khớp theo tên hay theo thiết bị/cookie. Người lạ trùng tên, hoặc dùng chung máy, sẽ
  được xem số.
