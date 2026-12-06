# Landing A7 · B · C (06/12)

Nhánh `claude/bold-cori-ffa0cc`: 59e60037 (A7), ca35290a (B), 43487b5e (C). Chưa gộp main, chưa deploy (staging lẫn prod).
Test landing: `python -m pytest tests/test_landing4.py tests/test_landing_page.py tests/test_landingprice.py -q --timeout 120` → 49 đạt.
Ảnh 390 sáng/tối, Việt/Anh: thư mục `a7/`, `b/`, `c/` cạnh tệp này.

## A7: bước 3 trang khách thuê
- Đã xác minh: bản Việt là câu Khanh duyệt, nguyên văn (test giữ câu này).
- Bản Anh: bản cũ tả màn cũ, dài và không khớp bản Việt, nên dịch lại cả đoạn. **Chờ duyệt:**
  «Choose the times you are free. Ember passes them to the agents and lets you know as soon as a viewing is confirmed.
  With this process, your contact details are shared only with the agent of the home you chose, after they confirm a
  viewing time with you.»

## B: thẻ mẫu trang môi giới cá nhân
Chụp lại từ /m/ thật bằng `ui/mock-landing-2026-11-29/v8/real_mk.py` (dữ liệu mẫu; máy chủ tạm do script tự bật và tự tắt).
| Lỗi | Nhãn | Kết quả |
|---|---|---|
| Chạm dòng 8,5tr lại mở căn 45tr | đã xác minh | Toạ độ chạm đo từ phần tử thật; dòng 28tr mở đúng căn 28tr (test so giá) |
| Thiếu «Căn nổi bật», 19 ≠ 22 | đã xác minh | Khung đầu có «Căn nổi bật 3» và «Các căn còn lại 19», cộng lại đúng 22 |
| Cùng căn, hai địa chỉ | **chưa sửa được ở landing** | Lỗi có thật trong /m/: dòng danh sách in đường + quận («Trần Hưng Đạo, Sơn Trà»), trang chi tiết in phường + thành phố («An Hải, Đà Nẵng») |
| Bản Anh dùng ảnh tiếng Việt | đã xác minh | Kịch bản Anh riêng với 5 ảnh tiếng Anh |
| Khung chat trống khi phát lại | đã xác minh | Đếm số lần đọc rơi vào tab chat: bản cũ 5 lúc phát lần đầu + 9–10 khi phát lại; bản mới 0 + 0, cả 4 bản |
| Nút liên hệ khác /m/ | đã xác minh | Ảnh lấy từ /m/ hiện tại (Gọi · Telegram · Zalo) |
Thêm màn «Căn đã lưu (1)» vào giữa «Danh sách» và bảng căn đã lưu, để chuyển cảnh không bị nhảy.

Lỗi trên /m/ thật, cần phiên app xử lý:
1. Đã xác minh (đọc code + chụp): đường dẫn của dòng (`webapp/broker_page.py`, hàm `_row`) không mang `?lang=en`, nên từ danh sách tiếng Anh chạm vào căn sẽ mở trang chi tiết tiếng Việt. Vì vậy ảnh bản Anh của landing mở trang chi tiết bằng `?lang=en`.
2. Đã xác minh: địa chỉ ở danh sách và trang chi tiết lệch nhau như trong bảng trên. Bản Anh lệch thêm: dòng giữ dấu tiếng Việt, trang chi tiết bỏ dấu. Muốn hai bên giống nhau phải chọn một cách in; việc này cần Khanh quyết.

## C: thẻ «Kết nối mạng lưới môi giới»
| Việc | Nhãn | Kết quả |
|---|---|---|
| Ảnh màn đăng yêu cầu (chụp thật) | đã xác minh | Thẻ khách Lukas với nút «Đăng tìm liên môi giới», chụp trước khi đăng |
| Nút «Mini app» mở thẳng màn đó | đã xác minh | Màn hiện sau khoảng 40–50 ms; chuỗi màn: đăng → Đề xuất nhận được → chọn → đã mở liên hệ → tin bot gửi MG Thu Hà |
| Bản Anh 3 ảnh «Đề xuất nhận được» | **không làm được ở landing** | Đã chụp mini app thật ở tiếng Anh: ba màn vẫn toàn tiếng Việt (`i18n-en.js` có 0 câu của các màn này), thẻ khách in sai «35M – 60M tr». Ảnh bằng chứng: `c/m5x-ban-anh-that-chua-dich.png`. Phải dịch các màn này trong app trước (cần Khanh duyệt câu chữ Anh) |
Độ dài thẻ: khung máy vẫn cao 601 px. Chuỗi mini app thêm 1 màn, thời gian tới màn cuối tăng từ khoảng 13,2 giây lên khoảng 17,4 giây.
Bản Anh của thẻ m5 vẫn như trước: chat tiếng Việt và ảnh mini app tiếng Việt, nay có thêm màn đăng yêu cầu.

## Chưa kiểm
- Chưa deploy staging, chưa đọc lại trên trang thật truenest.vn.
- Chưa mở trên máy thật (iOS/Android).
- Chưa chụp ở khổ 1280.

## Câu mới chờ Khanh duyệt
- Bản Anh bước 3 trang khách thuê (A7, ở trên).
- Nhãn tab bản Anh của thẻ B: «Client view» (bản Việt là «Trang khách mở»).

## Không làm
- E (bảng gói cách A): chờ điều phối báo nhánh đổi gói đã lên staging.

## Đổi «kho căn» → «danh mục cho thuê» (commit d0307dd6)
- Đổi 11 câu bản Việt; bản Anh, khoá và đường dẫn giữ nguyên. `git grep -ni "kho căn" -- landing` rỗng. Ảnh: `khocan/`.
- (Đã đổi theo duyệt 06/12, xem mục «8 chỗ kho» cuối tệp.) Còn chữ «kho» đứng riêng ở 8 chỗ:
  «tạm ẩn khỏi kho những căn…», «tạm ẩn khỏi kho công khai», «kho chỉ hiển thị một lần…» (Hỏi đáp: «Danh mục cho
  thuê công khai là gì?», chữ «kho» giờ không còn gì phía trước để chỉ tới), «kho chỉ hiển thị tin có giá thấp nhất»,
  «gỡ khỏi kho khi…», «Số liệu lượt xem kho công khai», và thân tiểu mục C («trang kho chung…», «Kho chỉ hiển thị…»).

## Điều khoản mục 08: tiêu đề tiểu mục (commit c689638b)
- Việt: «Kho tin cho thuê chung của TrueNest» → «Danh mục cho thuê của TrueNest». Thân bài giữ nguyên.
- Anh hiện có: «TrueNest's shared rental listings board». Đề xuất, chờ duyệt: «TrueNest rental catalogue».

## Đối chiếu góp ý 06/12 (`review-06-12/landing-gopy-khanh-06-12.md`) với truenest.vn và nguồn
Đo bằng script lấy trang thật + bản dựng từ nguồn, dò từng câu đã duyệt (cả câu mới phải có và câu cũ phải mất).
| Mục | Trang thật | Ghi chú |
|---|---|---|
| A1–A15, A18, A19 | ĐÃ LÊN | đúng nguyên văn |
| A16 | ĐÃ LÊN | dòng «Giao diện thực tế…» có lớp chữ nhỏ |
| A17 | ĐÃ LÊN | khối Ember «Hai trợ lý…» không còn hai câu đã bỏ. Câu «chỉ mở cho môi giới được mời» vẫn có ở đầu trang khách thuê, Hỏi đáp và Điều khoản, ngoài phạm vi A17 |
| A20 | ĐÃ LÊN | câu hỏi «…có hiển thị số điện thoại…» không còn ở trang chủ lẫn trang Hỏi đáp |
| B | (không làm) | «tin mới mỗi giờ» giữ nguyên |
| C nội dung | ĐÃ LÊN | đúng nguyên văn |
| C tiêu đề | LỆCH CHỮ (có chủ ý) | trang thật: «Kho tin cho thuê chung của TrueNest»; nguồn đã đổi theo duyệt mới (c689638b), chưa deploy |
| D (bản Anh) | ĐÃ LÊN | có «→», không còn câu «sync needs» / «invited agents only» trong khối Ember. Nội dung dịch vẫn chờ Khanh duyệt ảnh |
| E trang khách thuê 9 chỗ | ĐÃ LÊN 8 | bước 3: trang thật vẫn là câu cũ «…số điện thoại của bạn chỉ được chia sẻ sau khi…»; nguồn đã có câu duyệt (A7, 59e60037), chưa deploy |
| E mẫu MG / thẻ liên MG | trên nhánh | B, C ở trên |
| E bảng gói | CHỜ | đợi báo nhánh đổi gói lên staging |
Không mục nào CHƯA LÊN hoặc LỆCH ngoài hai chỗ đang chờ deploy, nên không có commit sửa thêm.

## 8 chỗ «kho» → «danh mục» + tiêu đề Điều khoản bản Anh (Khanh duyệt 06/12)
- Đã xác minh: 8 chỗ ở Hỏi đáp (3) và Điều khoản (5) đổi «kho» → «danh mục»; thân tiểu mục 08 đúng hai câu duyệt, phần còn lại nguyên văn. Bản dựng 3 trang: 0 chữ «kho» đứng riêng trong bản Việt.
- Tiêu đề tiểu mục 08 bản Anh: «TrueNest rental catalogue».
- Test landing 49 đạt. Ảnh 390 sáng/tối: `kho8/`.
- Còn một chữ «Kho» trong màn mini app vẽ lại ở thẻ demo («5 căn khớp trong Kho», `landing/src/js/home-4.js`): đây là chữ của app, giữ nguyên tới khi app đổi.

## E: bảng gói, cách tối thiểu (Khanh chọn 06/12)
Giữ khung bảng gói hiện tại, thay đúng 5 câu đã duyệt (bản Việt nguyên văn, có test giữ):
| Gói | Câu mới | Thay cho |
|---|---|---|
| Miễn phí · Lịch xem và giao dịch | Lịch xem, nhắc trước giờ xem, ghi giao dịch và hoa hồng | «Lịch xem nhà, nhắc trước giờ xem, ghi kết quả từng căn» + «Ghi giao dịch và hoa hồng, Dashboard» (dòng này bỏ) |
| Miễn phí · Lịch xem và giao dịch | Báo ngay khi khách đặt lịch xem, bản tin việc mỗi sáng | «Bản tin việc trong ngày: sáng, trưa, tối» + «Báo ngay khi khách đặt lịch xem nhà trên trang giới thiệu căn» (dòng này ở nhóm Khách, bỏ để khỏi lặp) |
| Miễn phí · Liên môi giới | Liên môi giới: nhận yêu cầu không giới hạn, đăng yêu cầu 3 lần | «Thử liên môi giới: 3 lần đăng yêu cầu, 3 lần nhận yêu cầu» |
| Premium | Liên môi giới: đăng yêu cầu 3 lần → không giới hạn | «Liên môi giới không giới hạn: đăng yêu cầu và nhận yêu cầu» |
| Premium | Dashboard thống kê: doanh thu, hoa hồng, xu hướng theo tháng | (dòng mới, ngay sau dòng liên môi giới) |

Đã xác minh: test landing 53 đạt; ảnh 390 sáng/tối Việt/Anh cả hai tab (`e-goi/`, 8 ảnh), 0 px tràn ngang. Chưa deploy truenest.vn.

**Bản Anh, đề xuất chờ Khanh duyệt** (đang có trong nguồn để trang Anh không trống, chưa lên):
- Viewings, reminders before each viewing, deal and commission log
- Instant alert when a client books a viewing, a morning task briefing
- Cross-agent requests: receive unlimited, post 3
- Cross-agent requests: post 3 → unlimited
- Statistics Dashboard: revenue, commission, monthly trends

Lỗi cũ thấy khi chụp (chưa sửa, ngoài 5 câu): tiêu đề nhóm trong gói Premium bản Việt đang là chữ Anh «Premium only». Đề xuất: «Chỉ có ở Premium».

## E lần 2: khối nổi bật trong thẻ gói (Khanh duyệt 06/12)
- Đã xác minh: bản Anh 5 câu bảng gói Khanh duyệt nguyên văn, test giữ.
- Đã xác minh: tiêu đề nhóm gói Premium bản Việt «Chỉ có ở Premium», bản Anh giữ «Premium only».
- Đã xác minh: các dòng nổi bật không còn tô nền từng dòng. Chúng gom thành một khối trong thẻ gói: khung màu nhấn, nền nhạt pha từ màu nhấn, nhãn nhóm dạng thẻ trên đầu, chữ dòng đậm.
  - Gói Premium: «Chỉ có ở Premium» với 2 dòng.
  - Gói Miễn phí: «Khách từ TrueNest» với 1 dòng.
  - Chỉ dùng token sẵn có (`--b-signal`, `--b-on-signal`, `--b-surface`, `--b-ink`); không thêm mã màu.
- Test landing 53 đạt. Ảnh: `e-goi-box/` (8 ảnh 390 sáng/tối Việt/Anh, 2 ảnh 1280 bản Việt sáng), 0 px tràn ngang.
- Chưa kiểm: độ tương phản chữ trên nền nhạt chưa đo bằng script. Nhãn thẻ dùng đúng cặp màu của dòng tô nổi cũ.
- Chưa deploy truenest.vn.

## E lần 3: khối nổi bật phương án B (Khanh chọn 06/12)
Ảnh ba phương án đưa Khanh chọn: `e-goi-pa/`. Phương án B thay A (3024fb34) cho cả hai gói: nền đặc màu nhấn, chữ màu chữ-trên-nút, dấu tick, nhãn nhóm nhỏ gắn ở mép trên khối. Câu chữ không đổi.
Tương phản đo bằng script trên màu tính thật của trình duyệt (`e-goi-b/contrast_b.py`, số thô `e-goi-b/tuong-phan.json`), 4 bảng màu × sáng/tối:
| Cặp | Sáng | Tối | Ngưỡng |
|---|---|---|---|
| Chữ dòng trên nền khối | 5,06 | 5,95 | 4,5 |
| Dấu tick trên nền khối | 5,06 | 5,95 | 3 |
| Chữ nhãn trên nền nhãn | 17,65 | 14,17 | 4,5 |
| Nền khối so với nền thẻ | 4,84 | 4,78 | 3 |
Bốn bảng màu cho cùng số, vì trang dùng chung một màu nhấn và một màu nền thẻ cho cả bốn bảng (đã đọc site.css).
- Đã xác minh: test landing 54 đạt (thêm test khối B: chỉ token, đủ nhãn ở cả hai gói). Ảnh `e-goi-b/`: 8 ảnh 390 sáng/tối Việt/Anh, 2 ảnh 1280; 0 px tràn ngang.
- Không đụng khoá Điều khoản `dk.*` (đang chờ câu phí 30% mới). Câu chú thích phí ở cuối gói Miễn phí (idx.190) cũng giữ nguyên, chờ bảng câu mới.
- Chưa deploy truenest.vn.

## Phí 30% chỉ tính khách giao dịch qua hệ thống (Khanh duyệt nguyên văn 06/12, bảng `C:\tmp\consentcopy-cau-cho-duyet.md`)
Đã sửa đúng câu trong bảng, cả Việt lẫn Anh (bản Anh nằm sẵn trong bảng):
- dk.033 định nghĩa «Khách TrueNest»; dk.034 «Ngày giới thiệu» (chuyển liên hệ, khớp code); dk.028 gói Premium.
- Câu mới dk.127, đặt ngay sau «Giao dịch chốt sau 90 ngày thì không tính phí.»
- hd.043 (bảng ghi «dk.043 / hd.043», nhưng câu cũ chỉ có ở hd.043; dk.043 là tiêu đề mục 4, không đụng).
- idx.109 Hỏi đáp trang chủ.
Đã xác minh: test landing 55 đạt (thêm test giữ đúng các câu, và câu cũ «tìm đến môi giới», «đưa khách tới» không còn).

Không sửa, cần điều phối/Khanh:
- **idx.190** (chú thích dưới gói Miễn phí): bảng không có dòng nào cho khoá này. Câu hiện tại: «* Phí 30% áp dụng trên hoa hồng thực nhận đối với khách do TrueNest giới thiệu và chốt hợp đồng trong vòng 90 ngày.» Nghĩa đã khớp ý mới; giữ nguyên tới khi có câu duyệt.
- **dk.031**: bảng ghi hai cách («bỏ số phiên bản cố định, hoặc đọc phiên bản hiện hành»), chưa chọn. Lưu ý: câu này nói phần dưới là «nguyên văn điều khoản phí môi giới đã đồng ý… phiên bản 2026-12-01». Nay trang đã đổi chữ, nên câu đó sai cho tới khi Điều khoản trong mini app đổi theo và có phiên bản phí mới.
- **dk.039** (không có trong bảng): «Phí áp dụng cho mọi gói, gồm Miễn phí và Premium. Gói Premium hiện tại không bao gồm việc giới thiệu khách từ hệ thống TrueNest.» Không mâu thuẫn trực tiếp nhưng chưa nhắc ý «chỉ khách qua hệ thống».
Chưa deploy truenest.vn.

## Câu dẫn điều khoản phí (dk.031): bỏ số phiên bản (Khanh duyệt 06/12)
Câu đầy đủ, để điều phối đối chiếu lần cuối:
- Việt: «Dưới đây là nguyên văn điều khoản phí mà môi giới đã đồng ý trong mini app (Cài đặt › Điều khoản).»
- Anh: «This is the fee agreement agents accept in the mini app (Settings › Terms).»
Câu cũ chỉ bỏ cụm «, phiên bản 2026-12-01» / «, version 2026-12-01»; phần còn lại giữ nguyên chữ. Bản Anh vì thế cũng chỉ bỏ cụm version, không viết lại.
idx.190 và dk.039 giữ nguyên theo quyết định của Khanh.
Landing deploy cùng đợt với bản mini app có FEEVERSION; điều phối báo lúc deploy.

## Deploy landing đêm 06→07/12 (cho điều phối)
Chạy từ bản chính `D:\TrueNest\TrueNestAssistant` **sau khi** main đã có các commit landing của nhánh này (cuối cùng là commit của mục này) và bản mini app có FEEVERSION đã lên máy chủ mà landing đọc số.
1. Thử trước, không đẩy gì lên: `python landing/deploy.py --target staging --dry-run`.
   - Dòng «build xong» phải in đúng bot, và «phi mien» (PILOT_MODE bật).
2. Đẩy lên truenest.vn: `python landing/deploy.py --target staging`.
   - Hôm nay truenest.vn đọc số từ staging.truenest.vn (README landing). Khi chuyển sang prod: `python landing/deploy.py --target prod --bot https://t.me/<bot thật>`.
   - Lệnh tự đọc lại 3 trang trên trang thật và so chữ với bản dựng. Thoát 1 là có vấn đề, xem các dòng in ra.
3. Kiểm sau deploy theo luật landing 05/12 (390px + máy tính, Việt + Anh, chụp ảnh, ba nhãn): `python review-06-12/landing5/kiem_sau_deploy.py review-06-12/landing5/sau-deploy-0712`
   - 18 ảnh cả trang: 3 trang × Việt/Anh × (390 sáng, 390 tối, 1280 sáng).
   - Đo tràn ngang, dò 8 câu phải có và 3 câu cũ phải mất của đợt 06/12. Kết quả ở `ket-qua.json`; thoát 1 nếu thiếu câu hoặc tràn.
   - Đã chạy thử trên bản dựng cục bộ của nhánh: 18 ảnh, thiếu 0 câu, câu cũ còn 0, tràn 0.
4. Xem tay ít nhất 2 ảnh: bảng gói Premium 390 tối (khối «Chỉ có ở Premium» nền đặc) và Điều khoản mục phí bản Anh.
Chưa kiểm: máy iOS/Android thật.
Cuối cùng báo ba nhãn: đã xác minh / thiếu bằng chứng / chưa kiểm.

## Thẻ C bản Anh: bảng tiếng Anh liên môi giới (chờ Khanh duyệt sáng 07/12)
- Bảng đã sửa: `review-06-12/landing5/xbroker-en-de-xuat.md`, lấy từ bảng gốc ở commit b67e29e5.
  - Đổi «broker» → «agent» ở 18 câu cho khớp app và landing đã duyệt.
  - «Khu» → «District» vì «Area» đã dùng cho diện tích.
  - Danh sách từng câu đổi nằm cuối tệp.
- Ảnh tiếng Anh của thẻ C **chưa làm được ở landing**, kể cả khi chèn bảng lúc chụp. Đã đọc code: `pages-xboard.js`, `pages-xbroker.js`, `pages-clients.js` không gọi hàm dịch `UI.t` lần nào, chữ viết thẳng trong mã.
- Thứ tự cần: Khanh duyệt bảng → phiên app bọc chữ bằng `UI.t` + đưa bảng vào `broker_text.py` + chạy `tools/gen_broker_i18n.py` → phiên landing chụp lại bằng `ui/mock-landing-2026-11-29/v8/real_m5x.py` với `M5_LANG=en` (sáng + tối) và gắn vào thẻ C bản Anh.
- Chữ do máy chủ trả (lý do từ chối, «Đã xem lúc…», nhãn ngày trống, nhãn độ mới) vẫn tiếng Việt cho tới khi dịch phía máy chủ.
