# Gửi nhiều căn cho khách từ mini app (lượt MULTI) — 23/10/2026

Bản cho chủ dự án và người duyệt. Đề bài cho Codex: `_spec_multi.md` (tiếng Anh).
Test chấp nhận: `tests/acceptance/multi/`. Mẫu đã duyệt: `ui/mock-multi-2026-10-19.html`
(worktree chính).

**Thứ tự:** MULTI code **sau** SENDLINK. SENDLINK làm hàm soạn tin chung bot/web, link `/s/`,
luật "không có địa chỉ công khai", thay trang chết. MULTI dùng lại các phần đó; ba mẫu lời nhắn
cũng đi qua **một hàm điền chung** cho bot và web.

## 1. Ba lối, một màn xem lại

**Lối A — từ căn** (5 chạm, gửi 1 căn; mỗi căn thêm +1 chạm tick):

1. Trang chính → **Quản lý căn**
2. Nút **Chia sẻ** trên thẻ căn → vào chế độ chọn, căn đó đã tick
   (hoặc nút **Chọn để gửi** trong nội dung → vào chế độ chọn, chưa tick gì)
3. Nút đáy **Tiếp (n)** → màn chọn khách
4. Chạm một khách → màn xem lại
5. Nút đáy **Gửi cho khách** → mở hộp chia sẻ của Telegram với đúng tin máy chủ soạn

**Lối B — từ khách** (6 chạm, gửi 3 căn hợp nhất):

1. Trang chính → **Quản lý khách**
2. Dòng khách → hồ sơ khách
3. Nút đáy **Gửi căn** (thay "Căn hợp với khách") → màn chọn căn chung: nhóm "Hợp với khách"
   đứng trước, rồi "Tất cả căn còn trống"
4. **Chọn 3 căn hợp nhất** (gói có tự ghép) → tick sẵn 3 căn
5. Nút đáy **Xem lại (n)** → màn xem lại
6. Nút đáy **Gửi cho khách**

**Lối C — gửi 1 căn không chọn khách** (chủ dự án quyết 23/10): 3 chạm tính từ Quản lý căn,
4 chạm tính từ trang chính.

1. (Trang chính → Quản lý căn)
2. **Chia sẻ** trên thẻ → 3. **Tiếp (1)** → 4. dòng **Gửi không chọn khách** → gửi luôn, không qua
   màn xem lại, tin chào không tên, không ghi lịch sử cho khách nào.

*Chủ dự án xác nhận 23/10:* 3 chạm tính từ Quản lý căn, gửi thẳng, không qua màn xem lại,
dùng Mẫu chào, tiếng Việt. (Hôm nay lối này 2 chạm từ Quản lý căn.)

Telegram còn thêm 2 chạm của chính nó (chọn cuộc trò chuyện, bấm Gửi).

## 2. Luật từng màn

**Chế độ chọn trên Quản lý căn**
- Dòng "Đã chọn n/N"; N lấy từ máy chủ (một nguồn với bot: tối đa 4).
- Chọn căn thứ N+1: không nhận, hiện thông báo nhỏ, rung báo lỗi. Chạm căn đã chọn để bỏ.
- Căn không gửi được (đã thuê, nháp, thiếu ảnh, đã xoá) không chọn được.
- BackButton của Telegram = thoát chế độ chọn, vẫn ở Quản lý căn.

**Màn chọn khách**
- Danh sách khách của chính môi giới, khách liên hệ gần nhất lên đầu, khách đã huỷ xuống cuối,
  mờ, kèm câu lý do giống bot, không chọn được.
- Thêm dòng **Gửi không chọn khách** (lối C).

**Một danh sách căn cho cả bot và web** (chủ dự án quyết 23/10): một hàm chung chọn căn đưa ra:
căn hợp với khách đứng trước, rồi các căn gửi được còn lại; không cắt "8 căn đầu" hay "10 căn đầu"
như bot hôm nay. Bot hiện 2 căn mỗi trang + nút "Xem thêm", không quá 6 nút một tin.

**Màn xem lại**
- Các căn theo **đúng thứ tự đã tick** (giống bot), mỗi căn có nút bỏ; còn 1 căn thì khoá.
- 5 ngôn ngữ như bot; **3 mẫu lời nhắn** (mục 4); ô lời nhắn **sửa được**, tối đa 1.000 ký tự,
  có đếm ký tự; **Sao chép nội dung** (cho Zalo); nút đáy **Gửi cho khách**.
- Ô lời nhắn giữ chỗ link dạng `{link}` (và `{compare_link}` khi từ 2 căn); máy chủ điền link thật
  lúc sao chép/gửi. Xoá mất `{link}` thì máy chủ thêm dòng link ở cuối (mặc định điều phối).
  Chỗ trống lạ (ví dụ `{client_phone}`) bị từ chối, như luật mẫu tin nhắn 18/10.
- Đổi mẫu hoặc ngôn ngữ khi đã sửa chữ → hỏi lại trước khi bỏ phần đã sửa.
- Tin không sửa thì **đúng tin bot soạn** cho cùng khách, căn, thứ tự, ngôn ngữ, mẫu. Test đối
  chiếu bot = web chạy 3 mẫu × 5 ngôn ngữ.
- Một lần xem lại = **một trang /s/**, tạo ở lần Sao chép hoặc Gửi đầu tiên (xem trước không tạo
  trang). Sao chép rồi đổi ngôn ngữ rồi gửi vẫn chỉ một trang, trang lưu ngôn ngữ cuối.
- Trang chết giữa chừng: tạo trang mới, hiện **một dòng** thông báo giống hệt câu của bot.
- Căn bị xoá hoặc đã thuê sau khi tick: từ chối bằng câu của bot "Khách hoặc tin không còn
  nữa.", bỏ căn đó khỏi màn xem lại, gửi lại phần còn lại được. Không tạo trang, không ghi lịch sử.
- Gói Free: chặn ngay lúc vào bằng câu của bot "Gửi tin cho khách cần gói Pro." kèm nút xem các gói.
- Không có địa chỉ công khai: vẫn gửi được, hiện dòng nhắc giống bot, không đưa link /s/.
- Bấm Gửi hai lần liền: một trang, một hộp chia sẻ.
- Màn kết quả: "Đã gửi n căn cho <tên>". Lỗi ghi lịch sử sau khi tin đã đi → nút "Ghi lại vào
  lịch sử", không phải "Thử gửi lại".

**Bot:** tin đã soạn thêm nút **📝 Đổi mẫu** → 3 nút mẫu + quay lại; chọn mẫu soạn lại tin với
cùng trang. Mỗi lần gửi mới bắt đầu ở Mẫu chào.

**Trang chi tiết căn:** nút đáy "Gửi cho khách" mở màn chọn khách với căn đó (mặc định điều phối).

**Bốn trạng thái** (màn chọn căn, màn chọn khách, màn xem lại): đang tải, rỗng ("Chưa có căn
nào còn trống để gửi" + Thêm căn), lỗi mạng (có nút thử lại), hết phiên 401 (không có nút thử lại).
Lỗi lúc bấm Gửi: giữ nguyên màn xem lại để gửi lại.

## 3. Bản đồ trang — phần thêm

| Màn | Đường dẫn | Vào từ | Chạm từ trang chính |
|---|---|---|---|
| Chế độ chọn | `/v2/listings` (trạng thái của trang) | Chia sẻ trên thẻ / Chọn để gửi | 2 |
| Chọn khách | `/v2/send/clients` | Tiếp (n) / Gửi cho khách ở chi tiết căn | 3 |
| Chọn căn cho khách | `/v2/clients/:id/matches` (đổi nội dung) | Gửi căn ở hồ sơ khách | 3 |
| Xem lại và gửi | `/v2/send/review` | chọn khách / Xem lại (n) | 4 (A) · 5 (B) |

Đếm chạm tới khi mở hộp chia sẻ Telegram: **lối A 5 · lối B 6 · lối C 4** (3 tính từ Quản lý căn).

**Ngoại lệ luật 2 chạm — chủ dự án chấp nhận 23/10/2026:** lối A 5 chạm và lối B 6 chạm được
chấp nhận vì là luồng chọn nhiều (mỗi căn một chạm tick). Mọi hành động thường dùng khác vẫn ≤ 2
chạm và không dài hơn trước.

Hai màn mới không mở thẳng bằng `startapp` (cần trạng thái đã chọn); mở thẳng thì quay về
Quản lý căn. Codex cập nhật bản đồ trang chung trong `docs/design/` khi code.

## 4. Ba mẫu lời nhắn — chủ dự án duyệt 23/10

Chỗ trong ngoặc nhọn do hàm điền chung điền: tên khách, xưng hô theo lựa chọn của môi giới
(qua hàm xưng hô chung, viết hoa khi đứng đầu câu), danh sách căn (đánh số theo thứ tự tick),
link trang /s/, link so sánh (chỉ khi từ 2 căn). Không có số điện thoại nào. Bản tiếng
Anh/Hàn/Trung/Nga Codex dịch từ bản tiếng Việt đã duyệt.

**Sửa lỗi xưng hô trong MULTI (chủ dự án quyết 23/10):** đã đo trên bot hôm nay, môi giới chọn
"chị" vẫn nhận câu kết "Anh/chị ưng căn nào…" (viết cứng). Câu kết của Mẫu chào và mọi chỗ xưng
hô trong cả 3 mẫu đi qua hàm xưng hô chung. Test: môi giới chọn "chị" thì không có "Anh/chị" hay
"anh" ở mẫu nào, cả bot lẫn web. Câu chào khi gửi không chọn khách ("Chào anh/chị!") giữ như
SENDLINK.

**Mẫu chào** (mặc định — tin bot hôm nay + dòng link của SENDLINK, câu kết theo xưng hô):
```
Chào {tên khách}! Em có {số căn} căn hợp với nhu cầu của {xưng hô} đây ạ:

1. 🏠 2PN Toà A, Sơn Trà, 9tr/tháng
   📐 60m², nội thất đầy đủ

2. 🏠 ...

🔗 Xem ảnh và chi tiết: {link}
📊 So sánh {số căn} căn: {link so sánh}

{Xưng hô} ưng căn nào để em sắp xếp đi xem ạ? 😊
```

**Mẫu ngắn** (mỗi căn một dòng = dòng đầu của căn trong Mẫu chào, bỏ biểu tượng 🏠; không có
dòng so sánh) — *chủ dự án duyệt 23/10*:
```
Chào {tên khách}, em gửi {xưng hô} {số căn} căn nhé:
1. 2PN Toà A, Sơn Trà, 9tr/tháng
2. ...
🔗 Ảnh và chi tiết: {link}
{Xưng hô} xem rồi nhắn em nha!
```

**Mẫu nhắc xem nhà** (sau khi đã trao đổi, mời hẹn lịch; danh sách căn giống Mẫu chào) —
*chủ dự án duyệt 23/10*:
```
Chào {tên khách}! Em gửi lại {xưng hô} {số căn} căn mình đã trao đổi:

1. 🏠 2PN Toà A, Sơn Trà, 9tr/tháng
   📐 60m², nội thất đầy đủ

2. 🏠 ...

🔗 Xem ảnh và chi tiết: {link}
📊 So sánh {số căn} căn: {link so sánh}

{Xưng hô} muốn đi xem căn nào, hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅
```

Test ghim cấu trúc (đúng 3 mẫu, bot = web, sửa được, trần 1.000 ký tự) và, từ khi duyệt, ghim
nguyên văn các dòng cố định tiếng Việt (câu chào, dòng link, câu kết) với cả "anh" lẫn "chị".
Dòng mô tả từng căn lấy theo Mẫu chào của cùng lần chạy, không ghim chữ.

## 5. Đã dò khi viết test (23/10, base e41b781)

Số đo chạy test ghi trong báo cáo vòng 0 cho điều phối. Khung thử đã được dò trên app hiện tại:
- bấm Chia sẻ trên thẻ hôm nay mở hộp chia sẻ ngay, chữ là tiêu đề căn ("2PN MTTOA0"), không
  phải tin soạn cho khách;
- nút đáy hồ sơ khách hôm nay là "Căn hợp với khách";
- bot (gói Pro) hôm nay chỉ đưa căn khớp: thử 3 căn khớp + 2 căn khác khu, bot chỉ hiện 3 căn khớp
  (2 căn/trang + "Xem thêm", 5 nút một tin).

## 6. Mặc định điều phối (chủ dự án có thể đổi)

Xem trước không tạo trang · tham số url của hộp chia sẻ để trống · khách gần nhất lên đầu, khách
huỷ xuống cuối · nút Gửi cho khách ở chi tiết căn mở màn chọn khách · bỏ nhãn "Hợp x/y" · bot chưa
có lối từ căn và nút Chọn 3 · gói Free chặn ngay lúc vào · dùng hộp chia sẻ t.me thay
shareMessage · màn kết quả chỉ một dòng, lỗi ghi lịch sử hiện "Ghi lại vào lịch sử" · BackButton
qua một móc nhỏ trong router · xoá `{link}` thì máy chủ thêm dòng link ở cuối · lựa chọn mẫu trên
bot chỉ giữ trong một lần gửi.
