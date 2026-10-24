# Đặc tả MATCHFIX B phần 2 và R2WEB (23/10/2026, sửa theo quyết định của chủ dự án ngày 23/10)

Viết ở vòng 0 (luật G1), trước khi Codex viết mã. Worktree TrueNestCodex45, test viết trên gốc 45ad178.
Đề bài cho Codex bằng tiếng Anh nằm ở hai tệp riêng ở gốc worktree (`_spec_matchfix_b2.md`,
`_spec_r2web.md`), cùng số mục với tài liệu này. Test chấp nhận: `tests/acceptance/matchfix_b2/`
(56 test) và `tests/acceptance/r2web/` (8 test), mỗi thư mục có `MUTATIONS.md`.

Nhãn dùng trong tài liệu: **đã đo** (chạy đường thật, có số) · **thiếu bằng chứng** · **chưa ai kiểm**.

## 0. Quyết định 23/10

| Câu | Nội dung | Ai quyết |
|---|---|---|
| Q1 + Q2 | Căn lưu trước khi có luật 12 trường mà còn thiếu trường **vẫn được ghép**, không chặn. Môi giới được báo ở hai chỗ: chi tiết căn có nhãn ghi tên các trường thiếu; Hôm nay có một dòng "N căn thiếu thông tin", bấm vào mở đúng căn ở đúng trường thiếu. Căn mới vẫn phải đủ 12 trường mới lưu được (đã có trên main). Luật cũ 3.4 "thiếu trường thì không ghép" **bỏ**. | chủ dự án |
| Q5 | Khách studio mà chọn 2PN trở lên: **giữ cả hai**, ghép được cả căn studio lẫn căn đúng số phòng. | chủ dự án |
| Q6 | "tầm 5tr" / "khoảng 5tr" = tối đa 5tr cộng 10%, tức ghép tới 5,5tr, và nói căn vượt ngân sách bao nhiêu. "đến / max / budget đến 5tr" vẫn là trần cứng 5tr. | chủ dự án |
| Q7 | Đã cọc và Đã kí HĐ đều tính là đã đóng: không ghép, không báo căn mới. | chủ dự án |
| Q3 | Câu ghi chú thú cưng: "Chủ nhà không nhận thú cưng — hỏi chủ nhà thương lượng". | **mặc định của điều phối, chủ dự án có thể đổi** |
| Q4 | Khách chưa có tiêu chí: câu nhắc thêm khu, ngân sách hoặc số phòng; một nút "Sửa nhu cầu" mở màn sửa khách. | **mặc định của điều phối, chủ dự án có thể đổi** |
| Q8 | R2WEB coi là phần 1 của XB1; test xfail cũ của XB1 nào xanh thì bỏ dấu xfail, không sửa nội dung. | **mặc định của điều phối, chủ dự án có thể đổi** |
| Q9 | Form khách trên web nhập dải phòng và danh sách khu: tách thành lượt riêng. | **mặc định của điều phối, chủ dự án có thể đổi** |
| Q10 | Câu hỏi cũ (cho sửa căn mẫu trong 7 tệp test cũ, 45 test) **không còn cần**: không chặn ghép nữa nên các căn mẫu cũ vẫn được ghép. Thay vào đó có một việc nhỏ hơn, xem dưới. | **mặc định của điều phối, chủ dự án có thể đổi** |

Chi tiết tự chọn thêm khi làm Q1 + Q2 (đều là **mặc định của điều phối, chủ dự án có thể đổi**):
- Dòng Hôm nay chỉ đếm căn đang đăng (còn trống, chưa chắc), không đếm bản nháp, không đếm căn của môi giới khác.
- Bấm dòng đó mở căn thiếu cũ nhất, ở trường thiếu đầu tiên theo thứ tự của danh sách 12 trường.
- Dòng đứng sau dòng "Tin cần làm mới", trước dòng khách cần theo dõi, và giữ một chỗ như dòng làm mới; Hôm nay vẫn tối đa 3 dòng.
- Trên bot, menu thêm một nút mở đúng trường thiếu; cả tin vẫn tối đa 6 nút.
- Việc thay cho Q10: giả lập nhãn và dòng Hôm nay trên 21 tệp test liên quan Hôm nay, menu, chi tiết căn
  (308 test) thì 2 test cũ đỏ vì căn mẫu thiếu trường (**đã đo**). Cho Codex chỉ thêm trường vào căn mẫu
  của 2 test đó, không đụng phép kiểm. Các tệp test khác: **chưa ai kiểm**.

## 1. Phần nào đã gộp, phần nào chưa

| Phần | Trạng thái | Nguồn |
|---|---|---|
| Lưu và ghép dải phòng, danh sách khu, khu loại trừ | đã gộp | 9547929 (R2) |
| Khách đã thuê/đã huỷ bị loại hai chiều trong hàm ghép chung; mã `pet_not_allowed`; luật studio trong lúc ghép | đã gộp | de86d61 (MATCHFIX A) |
| "0-5tr" = không có sàn | đã gộp | 18d5e26 (SMALLFIX1) |
| Bộ đọc tiêu chí chung cho ghép liên môi giới | đã gộp | 50cc575 (XB0) |
| 12 trường bắt buộc của căn, chặn lưu căn mới thiếu trường, tên tiếng Việt của từng trường | đã gộp trên main | e41b781 (REQSPECS) |
| MATCHFIX B phần 1 (lý do "chưa có tiêu chí" trong hàm) | **chưa gộp**, nằm ở worktree 26, chưa commit, gốc cũ db785d5 | |
| Hiện lý do và ghi chú thú cưng trên bot/web, hỏi thêm tiêu chí, chặn đăng nhóm, Đã cọc/Đã kí là đã đóng, nhãn và dòng Hôm nay cho căn thiếu, studio giữ cả hai, chữ ngân sách | **chưa làm** → lượt MATCHFIX B2 | |
| Màn đề xuất trên web dùng đủ tiêu chí | **chưa làm** → lượt R2WEB | |

## 2. Số đo trên gốc 45ad178 (đã đo, DB tạm, đi qua bot và web thật)

- **Khách đã đóng:** hàm chung có câu "Khách đã đóng, mở lại để ghép", nhưng bot hiện
  "Em chưa tìm thấy tin nào … Thử nới nhu cầu ra nhé?", còn web trả 200 mà không có lý do.
- **Khách Đã cọc, Đã kí HĐ:** vẫn được ghép ở mọi chiều (hàm chung chỉ coi Đã thuê và Đã huỷ là đóng);
  tạo yêu cầu liên môi giới cho khách này thì môi giới có căn hợp vẫn nhận tin báo (1/1).
- **Khách không có tiêu chí** (không khu, không ngân sách, không số phòng): hàm chung vẫn
  ghép 1/1 căn; bot và web đều liệt kê căn đó; danh sách "khách hợp với căn" cũng có khách này;
  khi môi giới có đủ 10 tin, bấm đăng nhóm thì nhóm nhận một bài "💰 chưa rõ nhu cầu".
- **Thú cưng:** hàm chung có gắn ghi chú cho căn cấm thú cưng, nhưng dòng bot của căn cho phép
  và căn cấm giống hệt nhau, còn mục web không có trường ghi chú.
- **Căn thiếu trường:** chi tiết căn trên bot chỉ có gợi ý "Để tin nổi bật hơn…" theo điểm đầy đủ cũ,
  không bao giờ nhắc số phòng tắm, tiền cọc, thời hạn thuê, ngày trống; dữ liệu chi tiết căn trên web
  không có danh sách trường thiếu; Hôm nay không có dòng nào cho căn thiếu.
- **Studio** (4 căn: studio, 1PN, 2PN, 3PN): web tạo "studio + 3PN", web sửa khách studio sang 2PN,
  bot sửa khách studio sang "2PN", bot "studio cũng được" trên khách 2PN, bot dán "studio hoặc 2PN":
  cả năm cách đều chỉ ghép căn studio. Hai cách cuối còn mất luôn lựa chọn 2PN.
- **Chữ ngân sách:** bot và web cho cùng một kết quả, tức là **cùng sai**. "dưới 5tr" và "0-5tr" đọc
  đúng; "đến 5tr", "tối đa 5tr", "tầm 5tr", "khoảng 5tr", "đến 5 triệu", "max 5tr", "từ 4 đến 5tr",
  "budget đến 5tr/tháng" đều mất ngân sách mà không báo gì. Nguyên nhân: bộ đọc giá trong parser.py
  chỉ biết ba mẫu "dưới X", "trên/từ X", "X-Y". Trần ngân sách trong hàm ghép là trần cứng, không có
  biên 10%.
- **Ảnh hưởng lên dữ liệu:** trên bản chép dữ liệu thử RentInDanang (dữ liệu cào, không phải kho
  thật), 0 trên 3.727 căn dùng được có đủ 11 trường không phải ảnh. Nếu không có quyết định Q1 thì gần
  như cả kho sẽ biến khỏi danh sách ghép; với Q1, các căn này vẫn được ghép và sẽ hiện trong dòng
  "N căn thiếu thông tin". Kho thật **chưa ai kiểm** (không được đụng broker_bot.db).
- **Màn đề xuất web:** web dựng khách chỉ từ 5 trường đơn (ngân sách, số phòng, quận, loại nhà),
  nên khu loại trừ, dải phòng, danh sách khu đều bị bỏ. Trong 8 test R2WEB, mọi phép kiểm phía bot
  đều đã đúng trên gốc; dòng đỏ luôn là phía web.

## 3. MATCHFIX B2 — hành vi phải có

3.1 **Khách đã đóng** = Đã thuê, Đã huỷ, Đã cọc, Đã kí HĐ (Q7). Một bộ trạng thái chung trong `db/`,
dùng cho mọi chiều ghép: căn cho khách, khách cho căn, liên môi giới. Màn "căn hợp với khách" trên
bot và web hiện đúng câu lý do của hàm chung (có chữ "đã đóng"), không còn câu "nới nhu cầu", không có
nút gửi. Trang mini app in câu lý do máy chủ gửi thay cho câu chung "Thử nới ngân sách". Khách đã đóng
không làm phát tin báo cho môi giới khác. Luật "khách cần theo dõi" của Hôm nay không đổi ở lượt này.

3.2 **Khách chưa có tiêu chí**: không ghép theo chiều nào. Câu lý do nhắc đủ ba thứ: khu, ngân sách,
số phòng. Bot có một nút "Sửa nhu cầu" mở màn sửa khách. Web trả câu lý do, trang in ra. Bấm đăng
nhóm thì bị chặn **trước** khi đăng, trước khi tạo yêu cầu, trước khi nhắn ai.

3.3 **Ghi chú thú cưng**: khách có thú cưng, căn cấm thú cưng → căn vẫn ở lại, xếp thấp hơn, kèm
câu "Chủ nhà không nhận thú cưng — hỏi chủ nhà thương lượng" (Q3, mặc định của điều phối). Cùng một
câu ở: danh sách căn của bot, màn khách hợp với căn của bot, mục web, danh sách khách của căn trên web,
thẻ căn trên trang. Không có câu này khi khách không nuôi hoặc căn cho phép.

3.4 **Căn thiếu trường vẫn được ghép, môi giới được báo** (Q1 + Q2, thay luật cũ):
- Một hàm chung đặt cạnh danh sách 12 trường cho biết căn thiếu những trường nào, theo đúng thứ tự
  danh sách, kèm tên tiếng Việt lấy từ REQSPECS. Hàm này **không bao giờ** dùng để loại căn khỏi
  danh sách ghép.
- Chi tiết căn trên bot: một dòng có chữ "thiếu thông tin" và tên mọi trường thiếu, ví dụ
  "Thiếu thông tin: Số phòng tắm, Tiền cọc", kèm một nút mở sửa trường thiếu đầu tiên. Căn đủ thì
  không có dòng này.
- Chi tiết căn trên web: dữ liệu trả về có danh sách trường thiếu (mã trường + tên), giống hệt bot;
  trang chi tiết hiện cùng nhãn (cổng kiểm bằng ảnh chụp, chưa có test chấp nhận dựng trang này).
- Hôm nay (hàm chung, nên bot, mini app và bản tin sáng đều có): một dòng "N căn thiếu thông tin",
  bấm vào mở trang sửa của căn thiếu cũ nhất ở đúng trường thiếu. Bot thêm một nút cùng đích.
- Căn mới: giữ nguyên cổng lưu của REQSPECS.

3.5 **Studio** (Q5): khách studio mà có lựa chọn 2PN trở lên giữ cả hai, ghép cả căn studio lẫn căn
đúng số phòng. Web tạo "studio + 3PN" được lưu (không từ chối). Sửa khách studio sang 2PN trên web
hoặc bot giữ studio và thêm 2PN. "studio cũng được" trên khách 2PN và "studio hoặc 2PN" giữ cả hai.
Khách chỉ studio vẫn chỉ ghép căn studio. Một luật chung cho bot và web.

3.6 **Chữ ngân sách** (21/10 và Q6):
- "đến / tối đa / max / budget đến X" có đơn vị tiền = trần cứng X.
- "tầm X" và "khoảng X" = lưu trần X kèm cờ "ước chừng"; khi ghép cho phép tới X cộng 10%; căn nào
  trên X có một câu ghi vượt bao nhiêu (5tr với căn 5,4tr: vượt 400k).
- "từ A đến B tr" = A đến B; "5.5tr" = 5.500.000.
- Số không kèm đơn vị tiền sau các chữ này không phải tiền (tầng, người, trẻ, xe, phút, mét, ngày tháng).
- Một bộ đọc dùng chung cho: dán khách trên bot, sửa ngân sách lúc xác nhận, sửa nhu cầu khách cũ,
  đọc thử trên web, tạo khách trên web. Sửa lại bằng chữ trần cứng thì bỏ cờ ước chừng.

## 4. R2WEB — hành vi phải có

4.1 Màn đề xuất trên web lấy tiêu chí và danh sách căn từ đúng bộ đọc chung mà bot dùng, nên tập căn
web = tập căn bot (dải phòng có studio, danh sách khu, khu loại trừ theo quận hoặc phường, phường).

4.2 Bấm gửi đề xuất: máy chủ tính lại bằng bộ đọc chung; căn ngoài tiêu chí bị bỏ; không còn căn nào
thì trả 422 và không ghi gì.

4.3 Dữ liệu trả về và trang `/xbroker/:id` có đủ các lựa chọn phòng, khu, khu loại trừ.
**Trùng với XB1:** đặc tả liên môi giới 21/10 mục 1 đã gọi tên việc này, và có 8 test xfail chặt
viết cho XB1. Test nào chuyển xanh thì bỏ dấu xfail, không sửa nội dung, và ghi tên trong báo cáo
(Q8, mặc định của điều phối).

4.4 Q5 và Q7 tới màn đề xuất qua bộ đọc chung, do MATCHFIX B2 làm; R2WEB không có test riêng cho hai
việc này.

## 5. Tầng logic (R24, G8)

Luật nằm ở `db/` (ghép, bộ trạng thái đã đóng, câu thú cưng, luật studio, biên 10% và câu vượt ngân
sách, hàm trường thiếu, dòng Hôm nay) và parser.py (chữ ngân sách, cờ ước chừng). Bot, web và trang
chỉ gọi hàm chung và in kết quả.

## 6. Tệp mỗi lượt sẽ sửa (để điều phối xếp lịch)

| Tệp | MATCHFIX B2 | R2WEB | Lượt khác đang giữ |
|---|---|---|---|
| db/matching.py | có | có thể | |
| db/listing_rules.py | có (chỉ thêm hàm trường thiếu) | | REQSPECS đã gộp |
| db/today.py | có (dòng Hôm nay) | | |
| db/client_rules.py | có | | |
| db/clients.py | có thể (đường ghi studio) | | |
| db/match.py | | có thể | |
| parser.py | có (chữ ngân sách) | | |
| feat_clients.py | có | | |
| feat_match.py | có (chặn đăng nhóm, không báo khách đã đóng) | | |
| feat_listings.py | có (nhãn chi tiết căn) | | |
| feat_menu.py | có (nút Hôm nay) | | |
| webapp/api.py | có (danh sách căn hợp, khách hợp, chi tiết căn) | có (đề xuất) | **DEALS-CLEAN** |
| webapp/api_clients_deals.py | có (studio, cờ ước chừng) | | |
| webapp/static/v2/pages-more.js | có | có | |
| webapp/static/v2/pages-listings.js | có (nhãn chi tiết căn) | | |
| tests/test_bot_menu.py, tests/test_morning_brief.py (chỉ thêm trường vào căn mẫu, 2 test) | có | | |
| tests/test_xbroker_one_source.py, tests/test_matching_web_followup.py (chỉ bỏ dấu xfail) | | có | |

Thứ tự đề xuất: DEALS-CLEAN gộp → R2WEB → MATCHFIX B2 (trên main đã có REQSPECS). Hai lượt cùng sửa
api.py và pages-more.js nên không chạy song song.

## 7. Số đo test vòng 0 (đã đo, 23/10, sau khi sửa theo quyết định 23/10)

| Thư mục | Chạy thường | Chạy `--runxfail` |
|---|---|---|
| matchfix_b2 (56 test) | 56 xfailed | 56 failed, 56/56 do AssertionError |
| r2web (8 test, không đổi) | 8 xfailed | 8 failed, 8/8 do AssertionError |

Chia theo tệp của matchfix_b2: lý do khách đã đóng và chưa có tiêu chí 9, Đã cọc/Đã kí 6, thú cưng 5,
căn thiếu thông tin 5, chữ ngân sách 20, ngân sách ước chừng 5, studio 6. So với bản đầu (60 test):
bỏ 22 test "thiếu trường thì không ghép", thêm 5 + 6 + 5 test mới, thêm 2 test cho "khoảng 5tr",
viết lại 6 test studio.

Kiểu lỗi đọc từ tệp junit xml của từng ca, không đoán từ dòng tóm tắt.

## 8. Còn để ngỏ

- Kho thật có bao nhiêu căn thiếu trường (sẽ hiện trong dòng Hôm nay): **chưa ai kiểm**.
- Trang sửa căn trên mini app có tự cuộn tới trường `?field=` không: **chưa ai kiểm**, cổng kiểm bằng ảnh.
- Ngoài tin báo căn mới cho môi giới khác, có đường báo nào khác cho khách đã đóng không: tìm không thấy,
  **thiếu bằng chứng** rằng không có.
