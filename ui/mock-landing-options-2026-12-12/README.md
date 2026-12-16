# Ba phương án landing mới (12/12/2026) — CHỜ KHANH CHỌN

Mục tiêu (Khanh 12/12): showcase được nhiều tính năng. Môi giới thấy dùng hệ thống là chuyên nghiệp, tiện, tiết kiệm thời gian và công sức. Người thuê thấy trải nghiệm tìm nhà tốt hơn, không gặp các chuyện quen thuộc như hiện nay.
Khanh trả lời 12/12: ưu tiên điện thoại (390px trước); để Claude đề xuất chung hay tách trang; số liệu chỉ lấy từ repo (không bịa); 3 phương án dựng đầy đủ.

Mở trực tiếp các tệp HTML (không cần máy chủ). Ảnh màn app là ảnh chụp thật đang dùng trên landing (`landing/static/img`, dữ liệu demo), chép vào `shared/img/` với tên dễ đọc. Màu chỉ ở `shared/tokens.css` (chép từ `webapp/static/v3/tokens.css`), phông tự lưu từ `landing/static/fonts`.

| | A · Một ngày cùng Daisy | B · Hai phía, một hành trình | C · Phòng trưng bày |
|---|---|---|---|
| Tệp | `a-mot-ngay/index.html` (môi giới) + `a-mot-ngay/thue.html` (người thuê) | `b-hai-phia/index.html` (`?vai=kh` mở sẵn vai người thuê) | `c-trung-bay/index.html` |
| Cấu trúc | **Tách 2 trang** | 1 trang, **nút chuyển vai** ghim dưới thanh đầu | 1 trang dài, **lọc theo việc** |
| Bộ màu | `cl` (dải đất sét như hiện tại) | `clm` (mực đen + cam đất sét) | `cl` + khối nền tối |
| Câu chuyện | Dòng thời gian 07:30 → 21:00; mỗi mốc có «Trước đây / Với Daisy» và ảnh màn thật. Trang người thuê: 6 chuyện quen thuộc → cách Ember xử lý. | Một căn nhà đi qua 6 bước (Nhu cầu → Chốt), mỗi bước hai làn: người thuê thấy gì, môi giới thấy gì. Dưới đó bảng «Hôm nay bạn đang làm / Với Daisy» (hoặc «Tìm nhà kiểu cũ / Với Ember»). | Lưới 30 thẻ tính năng, mỗi thẻ một ảnh màn thật, lọc theo Đăng tin · Khách · Gửi căn · Lịch xem · Số liệu · Cho người thuê. Khối «Một buổi xem, hai góc nhìn». |
| Mạnh | Dễ thấy **tiết kiệm thời gian** nhất; giọng gần với môi giới; trang người thuê nói thẳng vào nỗi đau. Đường dẫn riêng cho từng đối tượng, dễ chạy quảng cáo. | Cho thấy **hệ thống nối hai phía**, đúng lợi thế khác biệt của TrueNest; một đường dẫn chung. | **Nhiều tính năng nhất** trên một trang; cảm giác sản phẩm lớn, chuyên nghiệp. |
| Yếu | Hai trang phải giữ đồng bộ; dài trên điện thoại (~12.900px). | Hình nhỏ trong hai làn khó đọc trên 390px; người thuê vào phải bấm chuyển vai. | Nhiều thẻ có thể loãng thông điệp «tiết kiệm thời gian»; ít kể chuyện. |
| Hợp khi | Kéo môi giới bằng bài đăng nhóm (đường dẫn môi giới) và sau này chạy riêng cho người thuê. | Trình bày cho đối tác / nhà đầu tư, hoặc một đường dẫn dùng cho cả hai. | Môi giới đã biết TrueNest, muốn xem hết tính năng trước khi dùng. |

**Claude đề xuất: A làm khung chính, mượn 2 khối từ B và C.** Khách vào chủ yếu từ điện thoại qua bài đăng nhóm, nên mỗi đối tượng cần một câu chuyện ngắn, thấy ngay mình được gì: A làm việc đó tốt nhất. Thêm vào trang môi giới của A:
1. khối «Một buổi xem, hai góc nhìn» của C (một cặp ảnh, nói được chuyện hai phía mà không cần cả mục hai làn của B);
2. thay lưới «Còn nữa» của A bằng lưới có bộ lọc của C, thu gọn khoảng 12 thẻ để vẫn showcase được nhiều tính năng.

## Lượt 2 (Khanh 12/12): «Vì sao» + «Tất cả tính năng»
Khanh: landing phải trả lời vì sao môi giới và khách thuê nên dùng TrueNest; tham khảo các đề xuất landing trong repo; vẫn có một khối liệt kê toàn bộ tính năng chưa được nêu nổi bật.

**Hai khối mới, chung cho cả 3 phương án**, sinh bằng `sections.py` (chạy lại sau khi sửa trang; khối nằm giữa `<!-- gen:why -->` / `<!-- gen:all -->`):
- **Vì sao dùng TrueNest.** Môi giới có 5 lý do: không cài thêm ứng dụng; bớt việc lặp lại (≤ 2 chạm); chuyên nghiệp trong mắt khách (5 ngôn ngữ); thêm nguồn khách (khách tự tìm không tính phí); bắt đầu 0 đ. Kèm bảng «Zalo, nhóm, sổ tay / Với TrueNest» 6 dòng. Người thuê có 5 lý do: nói nhu cầu một lần; căn được xác nhận còn trống; số được giữ kín; đúng ngôn ngữ; miễn phí. Kèm bảng «Tự tìm qua nhóm / Qua TrueNest».
  Vị trí: A đặt ngay sau dải số (môi giới) hoặc sau màn đầu (người thuê). B đặt ngay sau nút chọn vai, đổi theo vai. C đặt sau màn đầu, trước lưới thẻ, có cả hai phía.
- **Tất cả tính năng.** Mỗi trang khai trong `SHOWN` các tính năng đã nêu nổi bật; khối này liệt kê phần còn lại, gom theo việc, các nhóm mở sẵn, có nhãn Premium / Sắp có. Số mục còn lại: A môi giới 23, A người thuê 8, B 27 (môi giới) + 10 (người thuê), C 26 + 9.
- Ảnh: `shots/A-moi-*.jpg`, `B-moi-*.jpg` (vai người thuê), `C-moi-*.jpg`.

**Nguồn đề xuất đã đọc và áp dụng:**
| Nguồn | Lấy gì |
|---|---|
| `review-06-12/danh-sach-tinh-nang-mg.md` (70 tính năng MG, 06/12) | Danh sách gốc cho khối «Tất cả tính năng» (bỏ phần admin, cổng, phí nợ, hạ tầng) |
| MATCHFREE 12/12 (commit 7fc9dcec) | «Có căn mới hợp, Daisy báo ngay» là gói **Miễn phí**: bỏ nhãn Premium ở khớp khách |
| `account/help_commands.py` `SOON_MODES` | **@Daisy trong chat vẫn «Sắp có»**: đã gắn nhãn ở A, B, C (lượt 1 ghi như đã chạy, là sai) |
| `review-06-12/landing-gopy-khanh-06-12.md` | Câu đã duyệt: «Miễn phí trọn đời. Premium khi cần nhiều hơn.», dòng «Nhận khách tìm thuê qua hệ thống TrueNest…*» kèm ghi chú phí |
| `docs/research/landing-v33-review-2026-12-04.md` | Giữ nút cuối trang, hỏi đáp, bảng gói. Khanh từng muốn «việc nhỏ vuốt ngang, có chỉ báo»: thẻ «Vì sao» vuốt ngang trên điện thoại |
| `ui/mock-landhero-2026-12-10/kiem-ke.md` mục 4 | Trang Hôm nay có khối riêng (A 07:30); /s/ danh sách xem + đặt lịch (A, B) |
| `ui/landfix-2026-12-11/cau-nhap.md` | Dữ liệu thị trường, Dashboard thống kê ghi là Premium; hành trình người thuê gộp còn 4 bước |
| `renter/*.py` | Tính năng người thuê chưa có trên landing: báo khi căn đổi giá hoặc đã cho thuê (RENTNOTIFY), nhắc chuẩn bị trước buổi xem, đánh giá môi giới ẩn danh, lưu căn từ trang /m/, danh mục công khai |

**Lưu ý độ dài:** thêm hai khối làm trang dài thêm. Ở khổ 390: A môi giới ~16.000 px, C ~15.400 px, B ~11.300 px, trang người thuê ~8.000 px. Khanh từng chê «hơi dài» (04/12). Khi chọn phương án, có thể bỏ bảng so sánh trong «Vì sao» hoặc gập các nhóm của «Tất cả tính năng».

## Số liệu dùng trên trang (đều lấy từ repo, không có số tự đặt)
3 kênh nhận tin (Telegram, Zalo, WhatsApp) · 5 ngôn ngữ (vi, en, ko, zh, ru) · ≤ 2 chạm (luật CLAUDE.md) · 5 căn mỗi lần gửi, 500 ảnh/ngày, 10/30 tin mới mỗi giờ, Premium 149.000 đ/30 ngày, dùng thử 14 ngày, phí 25% trong 90 ngày (`landing/src/numbers.json`) · đường dẫn gửi khách 30 ngày (idx.069). Phần quyền lợi từng gói chép theo landing hiện tại (`landing/src/strings.json`, mục `mg-plans`). Trên landing thật, các số này vẫn đọc từ máy chủ như hiện nay.
Không dùng số đo thời gian tiết kiệm (phút/giờ) vì repo chưa có số đo; «tiết kiệm» được thể hiện bằng so sánh bước làm «Trước đây / Với Daisy».

## Còn mở, cần Khanh quyết
- Nút «Báo tôi khi Ember mở» (người thuê) chưa có chức năng: thu liên hệ bằng gì (bot Ember, form, hay bỏ nút).
- Khối chat «chuyển tiếp từ Zalo → Daisy đọc được căn này» là minh hoạ dựng bằng HTML, câu bot chưa đối chiếu với câu bot thật (`feat_*`); khi làm thật nên chụp tin bot thật.
- Ảnh màn app chỉ có bản sáng trong mẫu; landing thật đã có cặp ảnh sáng/tối, cần chép theo.
- Chưa làm bản tiếng Anh; cấu trúc dùng lại được `strings.json` (vi/en) như hiện tại.
- Chưa đụng `landing/` (landing đang chạy). Chọn xong phương án thì mới chuyển vào `landing/src/`.

## Ảnh (`shots/`)
`00-so-sanh-khung-dau.jpg`, `00-so-sanh-toi.jpg`: khung đầu 390px của cả 5 trang cạnh nhau (sáng / tối). Mỗi trang có `-390-khungdau.png` (ảnh độ phân giải x2), `-390-toi.png`, `-390-ca-trang.jpg` (cả trang), `-1440-khungdau.png`.

## Lượt 3 (12/12): D, E, F, G — mỗi tính năng nổi bật là một màn điện thoại đầy đủ
Khanh 12/12: «Mỗi highlight 1 màn điện thoại, nhưng có cách nào làm hợp lí hơn», «Làm thêm 3-4 phương án khác»,
ảnh «Chụp từ app v3 chạy demo». Bốn trang sinh bằng `build_dg.py` (một bộ dữ liệu tính năng `MG` 12 màn + `KH` 6 màn),
rồi `sections.py` điền «Vì sao» + «Tất cả tính năng». Khung máy mới `.dev` ở `shared/showcase.css` (màn đúng tỉ lệ 390×844).

| | Cách bày | Dài ở 390px | Dài ở 1440px | Hợp với |
|---|---|---|---|---|
| D · Sân khấu | Điện thoại dính trên đầu màn hình; cuộn chữ thì màn đổi theo | ≈ 17.200 | ≈ 18.700 | Người cuộn đọc hết |
| **E · Một máy (đề xuất)** | Một máy, chạm tên tính năng để đổi màn, tự chạy 6 giây/màn khi không chạm | ≈ 9.200 | ≈ 7.300 | 12 màn trong khoảng một màn hình; ngắn nhất |
| F · Kiểu App Store | Băng khung vuốt ngang, tiêu đề lớn + một màn, chấm vị trí + nút nhóm | ≈ 9.300 | ≈ 7.500 | Quen mắt, xem nhanh |
| G · Một căn, năm ngày | 9 chương theo căn Sông Hàn + khách Ivan (tiếng Nga), xen kẽ hai phía | ≈ 17.000 | ≈ 15.600 | Kể chuyện, chứng minh các tính năng nối với nhau |

Phần sau phần trưng bày (Vì sao, Tất cả tính năng, Gói, Hỏi đáp) chiếm ≈ 7.000px ở 390px trong mọi phương án; muốn ngắn hơn nữa
thì gập các nhóm «Tất cả tính năng» hoặc bỏ bảng so sánh.

**Tính năng mới đưa lên nổi bật** (lượt trước chưa có): Đăng Facebook/Zalo kèm ảnh 2 chạm (FBSHARE, nhãn «Đang mở dần theo tài
khoản» vì còn sau công tắc `POSTSHARE_BROKERS`), ảnh có dải tên môi giới (NAMEBAR), cầu Zalo/WhatsApp, hiệu quả từng căn
(LISTINGREPORT, nhãn «Đủ báo cáo: Premium» theo đặc tả mục 5), trang cá nhân /m/ (Premium), bản tin thị trường (Premium),
liên môi giới (màn bảng đề xuất). Ba dòng mới cũng vào danh sách «Tất cả tính năng» của A, B, C: `postshare`, `namebar`, `lreport`.

**Ảnh app chụp 12/12** (`shared/img/app/`): webapp chạy dev trên DB `scripts/dev/seed_demo.py`, thêm lượt mở link/trang mẫu
(`funnel.record_open`, `broker_page.record_page_open`, `broker_contacts.log_click`) và bài đăng mẫu để màn Hiệu quả căn, Bài đăng
có số; bật `POSTSHARE_BROKERS=all` trong DB tạm. Ảnh dải tên vẽ bằng chính `webapp/photo_namebar.render`. Ba ảnh bản tin thị trường
chép từ `ui/market-bulletin-code-2026-12-11/` (ảnh code thật). Ảnh G (`g-*.webp`) cùng khách Ivan Petrov + căn Sông Hàn.
Màn Ember (người thuê) vẫn là ảnh cũ từ landing, khác bộ dữ liệu: ở G có nhãn «Màn Ember, dữ liệu mẫu khác».

Còn mở thêm: Bản tin thị trường có câu chữ trong app ghi «CHƯA duyệt» (đặc tả 11/12); FBSHARE mới thử thật trên iPhone,
Android có thể chỉ chép chữ + tải ảnh. Chưa nên hứa hai mục này trên landing thật trước khi bật cho mọi tài khoản.

## Phương án H (12/12, Claude đề xuất, Khanh «Ok làm đi»): bản chốt
`h-chot/index.html`, sinh bằng `build_h()` trong `build_dg.py`. Khung chữ của A + phần trưng bày kiểu E + app bấm thử ở đầu trang.
Khanh 12/12 «Hero ko có ảnh demo đẹp, giới thiệu truenest và 2 bot như bản hiện tại à»: hero đổi sang kiểu `landing/` đang chạy (dải `--hero-bg`, đoạn giới thiệu TrueNest, 2 thẻ trợ lý Daisy / Ember «Sắp ra mắt», quạt 3 màn `hub` / `h-detail` / `g-match`); máy bấm thử chuyển xuống mục `#thu` ngay dưới hero. Lớp thẻ trợ lý tên `.asx` vì `.bot` đã là bong bóng chat Daisy.
1. **Đầu trang:** điện thoại bấm thử được 7 màn thật cùng căn Sông Hàn + khách Ivan: tin Zalo → «Đúng rồi» → chi tiết căn
   «Gửi khách» → chọn Ivan → xem lại (lời nhắn tự sang tiếng Anh) «Gửi» → Ivan mở trang tiếng Anh «Book a viewing» → chọn buổi sáng
   → lịch xem của môi giới. Môi giới 4 chạm, người thuê 2 chạm (chưa tính gõ số điện thoại). Có nút «Tự chạy», «Từ đầu».
   Vùng chạm lấy từ toạ độ nút thật lúc chụp (`TRY`); ảnh `shared/img/app/h-*.webp`. Khanh 12/12: khách trong bản thử dùng tiếng Anh (DB demo đổi `clients.language` của Ivan và `share_pages.lang` sang en trước khi chụp).
2. **Vì sao:** 5 thẻ vuốt cho mỗi phía, bỏ bảng so sánh.
3. **Môi giới:** một máy, 10 màn chia Đỡ việc (cầu Zalo, đăng bài 2 chạm, Hôm nay) / Thêm khách (căn hợp, link đúng ngôn ngữ,
   liên môi giới, trang /m/) / Nắm số (lịch xem, hiệu quả căn, bản tin thị trường). «Chuyển tiếp» đã có ở đầu trang nên không lặp.
4. **Người thuê:** một máy, 6 màn.
5. **Tất cả tính năng:** nhóm gập (`all_list(..., opened=False)`), chạm để mở.
6. Gói, 4 hỏi đáp, nút cuối.
Dài ≈ 7.500px ở 390, ≈ 6.500px ở 1440 (A môi giới ≈ 16.000px). Điều kiện trước khi lên landing thật như mục Lượt 3:
đăng bài kèm ảnh bật cho mọi tài khoản + thử Android; câu chữ bản tin thị trường được duyệt.

### H, lượt 12/12 chiều: bấm thử theo đúng từng bước với Daisy
Khanh: «thiếu từng bước tương tác với bot... fw tin thì bot hỏi thêm và xác nhận nữa chứ, sao lướt đi nhiều vậy».
Bản thử giờ 12 bước, 10 màn là chat Telegram dựng bằng HTML, chữ của Daisy do chính code bot sinh trên DB demo
(giả lập `scratchpad/sim_intake.py`: `_confirm_summary` → `_finalize_after_confirm` → `_ask_missing` → `edit_value_cb`;
`listing_match_notice`; `feat_sendclient._compose` + `sent_confirm_text`; `format_share_booking_lines` + `band_hour_rows`).
Tin Zalo bỏ trống thời hạn thuê và cọc (ghi sẵn thú cưng, vì thiếu 3 mục thì bot đưa nút «Mở form bổ sung» thay vì hỏi từng câu);
môi giới coi như đã chọn «Không dùng mặc định» (nếu chưa, bot hỏi 4 điều khoản mặc định trước). Câu «Đã xác nhận lịch xem»
theo mẫu v1 đã duyệt của landing đang chạy. Ảnh tin Zalo: `shared/img/app/sh-0/1.webp` (ảnh căn trong demo).

### H, hero kiểu phòng trưng bày (Khanh 12/12 «Phần hero có thể làm theo style phòng trưng bày dc ko?»)
Hero lấy khung của C: nền `--night-*`, nửa sau H1 màu `--night-signal`, hàng số liệu (5 ngôn ngữ gửi khách theo idx.082,
≤ 2 chạm, 0 đ gói Miễn phí theo dk.026), vòng cung 5 máy (`g-match`, `today`, `hub`, `h-en`, `dash` của app v3 demo).
Giữ đoạn giới thiệu TrueNest và 2 thẻ trợ lý Daisy / Ember «Sắp ra mắt». Máy bấm thử vẫn ở mục `#thu` ngay dưới.

### H, bỏ phần hỏi thông tin (Khanh 12/12 «Bỏ bớt phần hỏi thông tin mặc định đi, coi như là đã thiết lập rồi»)
Chị Yến coi như đã đặt mặc định cọc 2 tháng, thuê tối thiểu 12 tháng (`db.listing_defaults.set_default`). Code bot khi đó:
thẻ tóm tắt có «💵 Cọc: 2 tháng (mặc định)», «📆 Thuê tối thiểu: 12 tháng (mặc định)»; chạm «Đúng rồi, lưu tin» là «Đã lưu ✅» ngay.
Bản thử còn 10 bước, môi giới 5 chạm.

### H, vòng cung hero (Khanh 12/12): 5 máy đối xứng, 3 máy giữa ưu tiên
Trái → phải: Dashboard (`dash`), Căn hợp với khách (`g-match`), Chi tiết căn (`h-detail`, giữa, to nhất, trên cùng),
Trang cá nhân (`mpage`), Bản tin thị trường tab Số liệu (`market-data`). Hai máy trong đè lên hai máy ngoài, góc nghiêng đối xứng.
Ở 390 chỉ thấy 3 máy giữa; 2 máy ngoài tràn khỏi khung.

### H, chú thích bấm thử ngắn (Khanh 12/12 «Các câu chữ dưới màn hình dài quá»)
Mỗi bước một câu ≤ 31 ký tự, một dòng (đo ở 360px: dài nhất 297/320px); bỏ «Chạm …» vì nút cần chạm đã nhấp nháy trong máy.

### Khung máy luôn sáng (Khanh 12/12 «Mock màn đen khó đọc quá»)
`shared/tokens.css` thêm khối `.scope-light,.dev,.phone` mang bộ màu sáng, đặt sau khối tối: chat dựng bằng HTML trong máy (D–H) giữ nền sáng như ảnh app chụp thật, kể cả khi trang ở chế độ tối. Phần ngoài máy vẫn theo sáng/tối.

### H, slideshow hero + nhãn nhóm + chuyển động (Khanh 12/12)
- Vòng cung hero là slideshow: 7 màn (dash, g-match, h-detail, mpage, market-data, hub, post) trượt qua 5 vị trí cung mỗi 3,2 giây; máy giữa to nhất, trên cùng, có viền sáng nhẹ. Dừng khi rê chuột, khi khuất màn, khi tab ẩn; tắt hẳn với prefers-reduced-motion.
- Nhãn nhóm (Đỡ việc / Thêm khách / Nắm số) nằm TRÊN các chip của nhóm, nhóm sau có vạch ngăn: trên điện thoại nhãn nằm ngang cạnh chip trông như một nút.
- Chữ hero hiện dần; các mục hiện lên khi cuộn tới; màn điện thoại và chữ tính năng chuyển mượt khi đổi chip.

### H · hiệu ứng chat kiểu video quảng cáo (12/12)
- Phần «Bấm thử»: tin hiện dần từng cái, bot có bong bóng «đang gõ» trước mỗi tin, hàng nút trượt lên ngay sau tin.
- Xong một bước thì khung zoom vào chỗ cần chạm (nút, link, vùng trên ảnh app), phần còn lại mờ đi; chạm có gợn sóng rồi chuyển bước.
- Bước 1 zoom nhẹ vào tin Zalo chuyển tiếp; thẻ căn dài thì chỉ hàng nút sáng để chữ không bị cắt.
- Demo tự bắt đầu khi cuộn tới; «Tự chạy» chạy hết 10 bước; người bật giảm chuyển động thì không zoom, không hiệu ứng.
- Kiểm: 390 sáng và 1440 tối, bấm tay 10/10 và tự chạy 10/10, không lỗi trang.

### H · đổi sang «tin bật ra khỏi máy» (12/12)
- Khanh chọn kiểu này thay cho zoom bên trong màn hình: máy nghiêng 3D, màn tối và mờ đi, còn tin/nút cần chạm được nhấc ra khỏi khung máy, to hơn và có bóng.
- Bước 1 nhấc tin Zalo chuyển tiếp kèm nút «Chạm để Daisy đọc tin»; thẻ căn dài để lại, chỉ nhấc bàn phím; hàng nút 3 giờ xem thì chỉ nhấc hàng đó; ảnh app thì nhấc đúng vùng cần bấm.
- Chạm vào khối nổi (nút có viền) để sang bước; khối lún xuống rồi về chỗ cũ. Khối nổi luôn nền sáng như màn máy.
- Kiểm: 390 sáng và 1440 tối, bấm tay 10/10, tự chạy 10/10, không lỗi trang.
- Khanh 12/12: nghiêng máy nhiều hơn (rotateY -18°, rotateX 10°, xoay -3°, thu .92).
- Khanh 12/12: khối tin nổi nghiêng cùng góc với máy (chung biến --tilt), đẩy về phía người xem translateZ(70px).
- Khanh 12/12: máy nghiêng sẵn suốt demo (không chỉ lúc nổi). Mỗi tin mới tới thì bật ra khỏi máy, đọc ~1,5 giây rồi tự vào lại màn hình; tới khối có nút cần chạm thì nổi và chờ bấm. Tin dài (thẻ căn) bật ra một lượt rồi về, sau đó chỉ hàng nút nổi.
- Khanh 12/12: tin nổi nằm trong khung máy (preserve-3d), nên nghiêng đúng cùng góc với máy, chỉ nhấc lên theo trục Z. Màn mini app (trang căn tiếng Anh, đặt lịch) dựng dần: ảnh cắt theo từng khối (BANDS trong build_dg.py), mỗi khối từ trên cao hạ xuống mặt máy, cách nhau 0,19 giây; xong mới nổi vùng cần bấm.
- Khanh 12/12: chat chậm lại (đang gõ 0,65–0,8 s, mỗi tin nổi 2,4 s, nổi/về 0,85–0,9 s, tự chạy dừng 2,4 s). Bước 1 đúng thứ tự: tin Zalo bật ra trước, rồi «Đã nhận ảnh…» bật ra kèm nút «Chạm để Daisy đọc tin». Màn mini app: khối là đúng card bo góc (BLOCKS, px trên ảnh 780 rộng), chỉ card có bóng; mỗi khối rơi 1,05 s, cách nhau 0,3 s. Sửa lỗi ô chạm (.hot) của bước ảnh hiện viền trước khi tới lượt.
- Khanh 12/12: khung máy phần «Bấm thử» làm theo khung `.dm-phone` của landing hiện tại (landing/src/site.css): viền mực 6px, bo 30px, tỉ lệ 600/1298, thanh trạng thái 9:41 có đảo, đầu chat «Daisy · Trợ lý ảo TrueNest», ô «Message» ở đáy, tin của mình nền đất sét, nút bàn phím và cỡ chữ theo cùng số đo (đơn vị --u = 1% bề rộng màn). Màn mini app nằm dưới thanh trạng thái; ảnh `h-en-fit.webp` / `h-book-fit.webp` cắt bớt 82px để vừa khung (trang căn giữ thanh nút đáy). Tin nổi nhỏ lại (1,08–1,25), luôn nằm trong chiều cao máy; bỏ nút gợi ý trong màn ở bước 1 (đã có ở khối nổi).
- Khanh 12/12: tin mới xuất hiện ở trạng thái nổi trước (từ trên không), đọc xong mới hạ xuống đúng chỗ trong màn; trong màn chỉ chừa chỗ trống (lớp .ghost ẩn tin thật) tới khi khối nổi hạ xong thì tin thật hiện, khối nổi mới mờ đi.
- Khanh 12/12: cả demo là một cuộc chat liền mạch (CTX giữ tin Zalo, «Đã nhận ảnh», «Đã lưu»); tin bot sửa tại chỗ thì thay đúng chỗ (thẻ căn → đã lưu, báo hợp → lời nhắn soạn sẵn → đã ghi gửi) như bot thật. Bản chép để copy (bot thật gửi lại lời nhắn dạng chữ thường) hiện nhẹ, không bật ra. Màn mini app: ảnh cắt vừa đúng khung (780×1641, hiện object-fit:fill) nên ô tô sáng khớp nút; dựng theo từng phần tử (BLOCKS: «c» nền card vẽ bằng màu surface, «e» phần tử cắt từ ảnh), card hạ trước, phần tử trong card hạ lên sau.

### Vòng 12/12 đêm: làm mượt, demo người thuê, thử hero
- **Làm mượt demo bấm thử** (sửa theo nguyên nhân giật):
  - tin mới, «đang gõ» chen vào thì các tin cũ trượt lên (FLIP 0,55 s), không nhảy cả khung chat;
  - làm tối máy bằng một lớp phủ đổi độ mờ, thay `filter: brightness + blur` phải vẽ lại cả màn mỗi khung;
  - vòng nhấp nháy quanh nút chỉ đổi độ mờ và cỡ của một lớp `::after`, không còn đổi `box-shadow` mỗi khung;
  - thẻ hạ xuống không đổi bóng giữa chừng;
  - lớp nổi có `will-change`.
- **Demo người thuê (Ember)**, mục `#thu-kh` ngay trước phần tính năng người thuê. Gồm 7 bước:
  1. Tin báo 5 căn mới;
  2. So sánh đề xuất;
  3. So sánh cạnh nhau;
  4. Chi tiết căn, «Chọn căn này»;
  5. Chọn giờ rảnh, «Gửi 4 giờ rảnh»;
  6. Tin gửi giờ + môi giới xác nhận, «Xem lịch»;
  7. Lịch đã đặt.

  Lời bot chép nguyên từ `TN_DEMOS` k1/k2/k45 của landing đang chạy. Cùng hiệu ứng bật ra, hạ vào, dựng từng phần tử; toạ độ phần tử nằm trong `R_BLOCKS` (px trên ảnh 480×1009). Mã try đã tách thành `h_try(...)` dùng chung, JS chạy cho mọi `[data-try]`.
- **Hero thử dựng màn**: mở `h-chot/?hero=dung` để thử. Máy vừa vào giữa thì màn chia 4 dải, hạ xuống trong khoảng 0,7 s. Mặc định tắt (xem đề xuất trong tin nhắn).
- **Tin bot sửa tại chỗ hiện rõ** (Khanh: «màn sau báo căn hợp không còn tin báo hợp»). Bot thật dùng `edit_message_text` (feat_sendclient `_show_composed`) nên tin báo hợp biến thành tin soạn sẵn. Demo nay giữ tin cũ khoảng 0,7 giây, cho nó mờ đi, rồi tin mới bật ra đúng chỗ với giờ ghi «đã sửa», giống nhãn «edited» của Telegram. Áp dụng cho 3 chỗ:
  - thẻ căn → đã lưu;
  - báo hợp → lời nhắn soạn sẵn;
  - lời nhắn → đã ghi gửi.
- **Vòng sửa giật lần 2** (Khanh: «trùng tin gửi khách», «vẫn giật», «tăng tốc mini app»). Mình quay video demo, so từng khung để tìm khung đổi đột ngột, rồi sửa từng nguyên nhân:
  - Hiệu ứng hiện tin giữ `fill-mode: both`, nên lệnh trượt FLIP bị lờ với mọi tin đã hiện (chỉ tin cũ từ bước trước trượt, tin mới thì nhảy). Đổi sang `backwards`.
  - Neo cuộn của trình duyệt (scroll anchoring) tự cuộn cả trang khi tin trong máy dịch chỗ. Đặt `overflow-anchor:none` cho `.try`.
  - Màn mini app: ảnh hiện đủ rồi tắt phụt trước khi dựng. Nay ẩn ảnh từ trước khi chuyển màn.
  - Màn mini app: lúc dựng xong, ảnh thật mờ dần vào trong khi các mảnh đã gỡ, nên màn chớp. Nay ảnh hiện ngay rồi mới gỡ mảnh.
  - «Đang gõ» mờ đi 0,18 giây thay vì biến mất.
  - Quãng trượt dài thì chạy chậm hơn (0,42–0,9 giây), dễ vào dễ ra.
  - Màn không hiện thì `visibility:hidden`.
  - Dựng mini app nhanh gần gấp đôi: thẻ cách nhau 140 ms, phần tử 55 ms, mỗi mảnh hạ trong 0,55 giây.
  - Bỏ bản chép lời nhắn trong chat (trùng chữ). Lời nhắn soạn sẵn chạm thẳng «✅ Đã gửi cho khách»; demo môi giới còn 9 bước.
- **Tràn khung, răng cưa** (Khanh: «element bị cắt ra ngoài màn mock», «răng cưa»):
  - Lớp nổi trước được phóng tới 140% bề rộng màn, nên tràn ra ngoài khung máy và bị mép trang 390px cắt. Nay giới hạn ≤ 90% bề rộng màn; nổi ra bằng độ sâu và bóng đổ.
  - Thêm viền trong suốt (`outline: transparent`) quanh máy, lớp nổi và các mảnh mini app, để cạnh nghiêng được khử răng cưa.
  - Bỏ `will-change` trên lớp nổi, để chữ vẽ lại nét ở cỡ cuối.
  - Mảnh mini app hạ từ độ cao 50px (trước 80px), nên không phình quá mép màn.
- **Không bao giờ hai bản cùng tin** (Khanh: «4/9 hiện 2 tin nhắn gửi khách»). Trước đây khối nổi hạ về chỗ rồi còn hiện thêm 0,1–0,3 giây chồng lên tin thật. Nay khối nổi tắt ngay khi hạ xong, cùng lúc tin thật hiện.
- **Bỏ ô kết «5 chạm / Không gõ chữ nào»** (Khanh: ô hiện ra trước tin cuối, sau đó tin vẫn hiện). Cả hai demo nay kết bằng chính tin cuối của bot.
- **Hết nhấp nháy lúc đầu, chạy khi thấy trọn máy, bảng tuỳ chọn mẫu** (Khanh 13/12):
  - Máy giữ tối liền suốt chuỗi tin trong một bước. Trước đây mỗi tin làm máy tối rồi sáng rồi tối, nên nút «Chạm để Daisy đọc tin» trông nhấp nháy.
  - Demo chỉ bắt đầu khi thấy ≥ 92% máy (hoặc 92% chiều cao màn hình nếu máy cao hơn).
  - Nút «⚙ Mẫu» ở góc phải dưới (chỉ có trong bản mẫu), cho chọn hai thứ:
    - góc nghiêng: trái (đang dùng), nhẹ, phải, ngửa ra sau, ngửa + xoay, đứng thẳng;
    - hero: như hiện tại, dựng màn (4 dải), bật ra (thẻ chính của màn ở giữa nổi khỏi máy rồi hạ lại; vùng thẻ trong `popr`).

    Cũng mở thẳng được bằng `?tilt=...` và `?hero=...`.

### 13/12 — hero «Dựng màn» như mock hoàn chỉnh, demo không làm tối
- Máy hero có status bar 9:41 + tai thỏ; ảnh nằm dưới thanh. Khung hero cao theo máy (`--pw*2.11+28px`) nên máy giữa không bị cắt.
- «Dựng màn» viết lại: ảnh mờ dần khi máy vào giữa, rồi từng thẻ của màn (dải tách tự động từ ảnh thật, `data-bands`) nhô lên lần lượt; xong thì ảnh hiện tức thì, bỏ dải sau 2 khung hình, không nháy.
- Demo: bỏ lớp làm tối (`.dimv` opacity 0). Mỗi tin bật ra một lần cùng các nút của nó; tin chứa nút cần chạm ở nguyên trên cao chờ chạm.

### 13/12 (2) — chạm và hạ tin về màn mượt hơn, nhanh hơn
- Nguyên nhân giật khi tin «chìm» về màn: bản nổi lấy bề rộng làm tròn (offsetWidth) nên xuống dòng khác tin thật (cao hơn một dòng), và còn bóng đổ lớn; lúc đổi sang tin thật khung hình nhảy. Sửa: bề rộng lấy số lẻ thật (getComputedStyle), bóng + viền nhấn + nhãn chạm mờ dần trong lúc hạ (`.pop.dn`). Đo: bản nổi lúc chạm đất và tin thật chỉ lệch ~1 px mép dưới.
- Màn kế chỉ bắt đầu khi tin đã hạ xong (không còn hai việc chồng nhau). Nhấn nút chỉ co giãn (bỏ filter).
- Nhanh hơn: nổi lên 0,9 → 0,7 giây, hạ 0,85 → 0,6 giây, nhấn 260 → 180 ms, đọc tin giữa chuỗi 2,4 → 2,1 giây, nghỉ 0,9 → 0,65 giây.

### 13/12 (3) — rà khung hình từng 16 ms (CDP screencast) và sửa các chỗ khựng
- Hàng nút bật ra có bóng vuông (bóng đặt trên khung `.kb` không bo góc): bỏ, bóng chỉ còn trên từng nút bo góc.
- Hạ xong nhãn «Chạm để…» hiện lại đậm một khung (gỡ `.dn` trước khi lớp nổi tắt): giờ chỉ gỡ khi bật lần sau.
- Đổi bước chat → chat từng mờ chồng hai màn (.35 giây) lúc tin đang trượt, ra bóng ma: màn mới bắt đầu y hệt màn cũ nên đổi tức thì (`.try.cut`).
- Bản nổi mờ dần 0,25 giây ngay trên khung chat (hai lớp chữ chồng nhau, trước đây lớp tối che đi): giờ xuất phát ngay tại chỗ tin (đang trống) với scale .97, hiện tức thì rồi nổi lên.
- Hạ xong: tin thật đã nằm đúng chỗ bên dưới, lớp nổi tắt bằng opacity .12 giây (không còn vẽ lại bóng mỗi khung); bước kế và tin kế chỉ bắt đầu khi lớp nổi đã tắt hẳn (750 / 740 ms), hết cảnh tin nhân đôi lúc chat trượt lên.

### 13/12 (4) — bản một tệp để xem trên điện thoại
- `python3 mot_tep.py` (sau build_dg.py) gộp h-chot thành `h-mot-tep/index.html` tự chứa (~2,7 MB, không commit) để mở thẳng trên điện thoại.

### 13/12 (5) — khung giới thiệu bot ở đầu chat
- Như Telegram, đầu lịch sử chat có khung «Bot này có thể làm gì?» với đúng mô tả đang đặt cho bot thật (`deploy/vps/set_bot_profile_staging.py`: Daisy `BROKER[""]`, Ember `RENTER["vi"]`, bỏ dòng «Bản thử» của Daisy). Chat trống thì thấy trọn khung; tin tới nhiều thì khung bị đẩy lên khỏi màn như cuộn thật.

### 13/12 (6) — ảnh giới thiệu + ảnh đại diện bot, phóng to bước đặt lịch
- Khung «Bot này có thể làm gì?» có slide giới thiệu thật của bot (`/setdescriptionpic`, MP4 960×540 từ `docs/brand/bots/`, chép vào `shared/img/bot/`). Video chỉ nạp và chạy ở màn đang xem, các màn khác dừng; đổi màn thì tiếp đúng giây đang chạy. Thanh đầu chat dùng ảnh đại diện thật (Daisy/Ember) thay chữ D/E.
- Bước «Ivan chọn ngày và buổi xem» trước chỉ phóng nút «Morning»: giờ phóng cả khối Ngày + 3 buổi (`rect[4:8]` → `data-z`), nút Morning có vòng nhấn bên trong.
- `mot_tep.py`: video nhúng một lần vào `window.TNV` (bản một tệp ~4,1 MB).

### 13/12 (7) — phóng rộng bước trang căn tiếng Anh
- Bước 6/9 trước chỉ phóng nút «Book a viewing»: giờ phóng nửa dưới trang (tên căn, giá 28M, dòng «Matches…», thông số, môi giới, 2 nút), vòng nhấn ở «Book a viewing». Vùng phóng rộng gần hết khung nên cho phép bề rộng tới 98% máy (`geo.fw`), vẫn không tràn ra ngoài máy.

### 13/12 (8) — tin chìm vào màn êm hơn
- Đo vị trí khối nổi từng khung khi hạ: đường cong cũ (.3,.7,.3,1) dồn chuyển động vào 0,2 giây đầu (2,5 px/khung) rồi kéo đuôi ~20 khung nhích < 0,5 px, trên điện thoại chữ nhảy từng điểm ảnh nên trông như thiếu khung hình. Đổi sang ease-in-out (.45,0,.4,1) 0,55 giây: tăng dần, đỉnh ~2,4 px/khung, đuôi < 0,5 px còn ~5 khung. Bật lên: .6 giây (.3,1.12,.4,1), đuôi ngắn hơn.
- Nhãn chạm, nút được nhấn, vòng nhấn có lớp riêng (`will-change`): mờ / co lại lúc chạm không bắt cả khối nổi vẽ lại mỗi khung.
- Mốc thời gian theo: tin thật hiện 550 ms, sang bước kế 700 ms, tin kế trong chuỗi 690 ms.

### 13/12 (9) — hết răng cưa trong máy nghiêng
- Đo độ nét (phương sai biên, ảnh DPR 3): máy nghiêng có `perspective` chỉ đạt ~2.200, bỏ perspective ~4.600, bỏ nghiêng ~5.100; video, chuyển động, will-change không ảnh hưởng. Chrome vẽ lớp có phối cảnh ở độ phân giải thấp rồi phóng lên → chữ và khung slide bot răng cưa.
- Sửa: dựng máy to gấp đôi (`--pw2`, `--u` tính lại, viền 12px, bo 60px) rồi thu `.5` ngay trong phép 3D (`translate(-25%,-25%) perspective(2000px) var(--tilt) scale(.46)`), lề âm trả chỗ bố cục về cỡ cũ. Các số px trong máy nhân đôi (vòng nhấn 6px, khoảng cách khối nổi, ripple tính theo toạ độ bố cục, translateZ 110px). Cỡ nhìn thấy không đổi, chữ nét như ảnh phẳng.

### 13/12 (10) — status bar ở mọi khung máy, vòng nhấn hết răng cưa
- Rà cả trang H: 25 khung máy (7 hero, 2 demo bấm thử, 16 ở hai phần tính năng). 16 khung ở phần tính năng chưa có status bar: `dev(..., sbar=True)` thêm SBAR 9:41 + tai thỏ, ảnh nằm dưới thanh (`.dev.sb`).
- Vòng sáng lan quanh nút (`::after`, có `will-change`) là lớp riêng mà mép vòng trùng mép lớp → trong phép 3D mép bậc thang. Sửa: bỏ `will-change`, thêm viền trong suốt (`outline` + `outline-offset`) cho vòng và các nút được làm nổi để mép vòng nằm lọt trong lớp; phóng 6 lần thấy mép mịn.

### 13/12 (11) — Bước 6 và 7 chỉ bật các nút
- Bước 6 (trang căn tiếng Anh) chỉ nhấc 2 nút «Add to list» và «Book a viewing»; bước 7 (đặt lịch) chỉ nhấc 4 chip ngày + 3 nút buổi, không nhấc nền thẻ.
- `PARTS` trong `build_dg.py` giữ ô từng nút (px trên ảnh 780 px, tách tự động theo màu nền); mỗi nút là một mảnh `.pp` riêng, chỗ gốc che bằng `.pslot` cùng màu nền (`--bg` hoặc `--surface`). Nhóm nút phóng tối đa ×1,12 để không đè chữ xung quanh.
- Vòng sáng trên ảnh (`.hot`) luôn ẩn, chỉ hiện vòng trên nút bật ra.

### 13/12 (12) — Khung link ở bước 5 không còn nét đứt
- Link `truenest.vn/s/…` trong tin Daisy là phần tử inline với khung 3 px; trong máy vẽ 2× rồi thu ×0,46 và nghiêng, khung còn ~1,4 px nên vỡ thành nét đứt.
- Sửa: link thành `inline-block` có lớp riêng, khung 6 px (gấp đôi như các vòng khác trong máy 2×), thêm viền trong suốt để chống răng cưa.

### 13/12 (13) — Bước 6 cuộn xuống phần chi tiết rồi mới bật nút
- Dựng màn trang căn tiếng Anh xong, phần trên thanh nút cuộn xuống 800 px (Vị trí, Điều khoản thuê, Chi phí hằng tháng, đầu Tiện ích) như khách tự vuốt; thanh «Add to list / Book a viewing» ghim đáy đứng yên, rồi 2 nút mới bật ra.
- Ảnh cả trang `shared/img/app/h-en-long.webp` (780×3200) chụp từ `/s/DvFKul1LHQo5` trên DB demo, ẩn thanh ghim đáy (`.fx`). Khai báo trong `SCROLL` của `build_dg.py`; JS `scrollShot()` đặt lớp `.scv` trên ảnh màn, chuyển cảnh 1,6 s.

### 13/12 (14) — Bấm thử phần 2: sau khi chốt giờ (`#thu-sau`, `data-try="sau"`)
- Khanh 13/12: thêm báo lịch xem, follow up với khách và phản hồi cho cả hai bên. 9 bước, máy đổi qua lại chat Daisy (môi giới, tiếng Việt) và chat Ember (Ivan, tiếng Anh):
  Ember báo chốt giờ → tối hôm trước nhắc kèm 7 câu nên hỏi → Daisy nhắc 30 phút trước → Ember hỏi từng căn («Might take it») → chip thêm ý («Done») →
  tóm tắt + chấm sao môi giới («5★») → Daisy nhận tóm tắt phản hồi của khách + hỏi kết quả căn («🔑 Chốt») → Daisy chúc mừng, mời ghi giao dịch → Ember hỏi Ivan đã cọc chưa.
- Câu chữ từ code (danh sách nguồn ở chú thích `TRY2` trong `build_dg.py`); mô tả bot Ember tiếng Anh lấy từ `deploy/vps/set_bot_profile_staging.py` RENTER[""].
- **Lưu ý thật:** chuỗi nhắc/phản hồi phía khách chỉ chạy khi khách đặt lịch qua Ember. Khách đặt trên trang `/s/` bằng trình duyệt (như phần 1) không nhận tin Telegram nào, và Daisy chỉ hỏi kết quả kiểu chung (Đã xem / Khách thích), không có nút Chốt / Sắp chốt. Phần 2 vì vậy ghi rõ «lần này Ivan đặt lịch qua Ember».
- Khung bấm thử: mỗi bước có thể mang bot riêng (phần tử thứ 5 của bước: `D`, `E`, `Ee`), «đã thấy / tin trước» giữ riêng từng cuộc chat; đổi giữa hai bot thì chuyển màn mờ dần (không cắt). Tin có thể mang giờ riêng (phần tử thứ 4).

### 13/12 (15) — Tách phần 2 thành hai máy: môi giới riêng, khách riêng
- Khanh 13/12: «flow nhắc lịch, phản hồi, follow up hơi lộn xộn, flow đối với khách hơi kì… nên tách môi giới và khách ra». Bỏ bản đổi qua lại Daisy ↔ Ember (13/12 (14)).
- **Môi giới** (`#thu-sau`, `data-try="mg2"`, 5 bước, ngay dưới phần 1): nối tiếp Ivan đặt lịch trên trang `/s/`, nên dùng đúng luồng bot thật cho khách đặt qua link:
  nhắc 30 phút trước → «Khách phản ứng thế nào?» chạm «👍 Khách thích» → «Đã ghi: Khách thích ✓» chạm «Ghi deal» → hỏi hoa hồng, chị gõ «14tr» → «Đã lưu giao dịch… căn đã chuyển sang Đã cho thuê».
- **Người thuê** (`#thu-kh2`, `data-try="kh2"`, 7 bước, ngay dưới demo Ember): nối tiếp người thuê của demo Ember (The Monarchy, Linh Trần, 09:00 04/11), tiếng Việt:
  tối hôm trước + 7 câu nên hỏi → 30 phút trước + 4 điều cần nhớ → «Có thể chốt» → chip ý thêm, «Xong» → chấm 5★ → «bạn đang ở bước nào?» «Đã đặt cọc / ký» → «Chúc mừng… dừng gửi căn mới?».
- Giá «14 triệu» của The Monarchy là số mẫu (demo Ember chỉ cho biết tối đa 15 triệu). Câu chữ khác lấy từ code, nguồn ghi ở chú thích `TRY_MG2` / `TRY_KH2`.
- Tin người dùng gõ tay (không phải chuyển tiếp) hiển thị bằng `("me", chữ, None, giờ)`.

### 13/12 (16) — Nhãn ngày giữa cuộc chat (đoạn chat không liền một mạch)
- Khanh 13/12: «chia đoạn khách đặt lịch thành 1 ngày mới hoặc 1 giờ khác, kiểu đoạn chat không liên tục». Thêm nhãn ngày kiểu Telegram (`("day", "12 tháng 12")`, lớp `.tday`) và giờ riêng cho từng tin.
- Phần 1: nhập căn, gửi khách ngày 11/12 lúc 09:41; «Khách vừa đặt lịch xem!» sang ngày 12/12 lúc 19:05, chị chốt 19:06.
- Phần 2 môi giới: nhắc 30 phút sang ngày 13/12 (09:30), hỏi kết quả 12:00, ghi deal 16:20.
- Ember: đầu chat 3/11; phần 2 tối hôm trước 20:00 cùng ngày 3/11, nhắc 30 phút và các bước sau sang 4/11.
- Nhãn ngày mới hiện thẳng (không bật ra khỏi máy).

### 13/12 (17) — Phần 2 có màn mini app
- Khanh 13/12: «phần 2 mock trong mini app không thấy màn nào». Thêm màn app thật, mở từ chính nút web_app trong tin bot.
- **Môi giới** (7 bước): nhắc 30 phút → «Khách phản ứng thế nào?» chạm «📱 Mở buổi xem trong app» → màn Buổi xem (đã qua giờ hẹn) «Đã xem» → bảng «Lưu phản hồi» (gõ ý khách) «👍 Khách thích» →
  «Ghi nhận giao dịch» → form Ghi nhận giao dịch (khách, căn điền sẵn, hoa hồng 14.000.000) «Lưu hoa hồng» → «Đã ghi hoa hồng… Đã chuyển căn sang Đã cho thuê».
  Ảnh `shared/img/app/h2-*.webp` chụp 13/12 trên webapp dev + DB demo, buổi xem `vw:d6ad9ffc64eb` của Ivan đặt lại 10:00 13/12; giờ máy chủ giả bằng libfaketime (12:00) và giờ trình duyệt bằng `page.clock`, để màn hiện «đã qua giờ hẹn» đúng câu chuyện.
  Ảnh 780×1688 bớt 47 hàng nền trơn (chỗ trống) cho bằng khung 780×1641 như các màn khác.
- **Người thuê** (8 bước): tin 30 phút có nút «Xem lịch» → màn Lịch đã đặt (`r-booked.webp`, cùng bộ dữ liệu The Monarchy / Linh Trần) chạm «Gọi Linh Trần» → các bước sau buổi xem như cũ.
  Giá The Monarchy sửa thành 11 triệu theo màn app (trước ghi 14 triệu là số tự điền).
- Chỗ gốc của nút bật ra được che rộng thêm vài px để không lộ viền nút.

### 13/12 (18) — 3 tính năng «Đỡ việc» thành chuỗi chat ↔ mini app
- Khanh 13/12 «làm như phần 2». Tab Cầu Zalo, Đăng bài, Mỗi sáng trong phần trưng bày môi giới giờ là máy bấm thử nhỏ (`data-try="f-bridge|f-post|f-today"`, `data-emb`):
  mở tab là tự chạy chuỗi, chạy xong mới sang tab sau; chạm chip khác thì dừng chuỗi đang chạy. Các tab khác vẫn là ảnh tĩnh.
- **Cầu Zalo** (5): màn Liên kết Zalo «Lấy mã liên kết» → mã ZN-… «Gửi lại link vào Telegram» → tin Daisy có mã + nút «Mở Zalo» → «🔗 Đã liên kết Zalo!», tin chuyển từ Zalo, thẻ căn «✅ Đúng rồi, lưu tin» → «Đã lưu ✅».
  Bản demo không cấu hình tài khoản Zalo nhận tin nên màn app không có nút «Mở Zalo»; tin Daisy dùng bản có nút như khi chạy thật.
- **Đăng bài** (4): «Đã lưu ✅» → chi tiết căn, dòng «Bài đăng» → màn Bài đăng «Chia sẻ» → toast thật «Đã sao chép, mở Facebook rồi dán bài» (chưa bật chia sẻ kèm ảnh).
  Lưu ý thật: Daisy không có nút mở thẳng màn Bài đăng sau khi lưu căn; bước chat → app ở đây là mở app (nút menu của bot).
- **Mỗi sáng** (3): bản tin sáng 08:05 sinh bằng `reminders/feat_remind_digests._morning` trên DB demo (rút phần Việc khách hàng còn 2 dòng) → trang chính (ô 10:00 Ivan) → buổi xem 10:00.
  Nút trong bản tin mở Dashboard, không mở trang chính; bước chat → app cũng là mở app.
- Ảnh `shared/img/app/h3-*.webp` chụp trên webapp dev, giờ giả 08:05 13/12; DB demo: huỷ buổi xem trùng giờ của Ivan (Mỹ Khê) để trang chính và bản tin chỉ có buổi Sông Hàn.

### 13/12 (19) — đủ 16 tab trưng bày thành chuỗi chat ↔ mini app
- Khanh 13/12 «Còn các phần khác thì sao? Làm cho đầy đủ hết luôn đi». Mọi tab trong hai khung trưng bày (10 tab Daisy, 6 tab Ember) giờ là máy bấm thử tự chạy (`CHAINS` trong `build_dg.py`).
- Màn app chụp từ webapp demo thật (máy chủ dev, giờ giả 13–14/12, `WEBAPP_URL=https://truenest.vn` để tin gửi khách có link). Dữ liệu tạo bằng thao tác thật trên app: thêm khách Anna Kowalski bằng «Dán tin khách», gửi 3 căn tiếng Anh, Yến đăng tìm liên môi giới cho Lukas, Hà (môi giới demo khác) đề xuất villa Trường Sa, Yến xác nhận; khách Trần Minh Thư đặt lịch qua trang /m/, Yến chốt 11:00.
- Màn Ember chụp bằng bộ chụp `ui/v3-renter-code-2026-11-28/test_shoot_r3.py` (harness acceptance, ảnh 2×, tắt cổng điều khoản như `ui/wide-2026-12-07/shoot_r3.py`); hai màn r-home, r-sched dùng lại ảnh cũ.
- Lời bot chạy đúng hàm trên DB demo: `client_match_notice` (Khách mới), lead xbroker (`lead_recipients` + mẫu câu `notify_matching_brokers`), `build_booking_message` (đặt lịch từ /m/), `_morning` 14/12 (phễu khách xem, căn xem nhiều chưa ai hẹn, bản tin thị trường tuần), `_step_view_base` (Ember đọc lại nhu cầu), `listing_changed_text` (căn đổi giá). Bản tin sáng trong máy chỉ giữ đoạn liên quan tab.
- Dữ liệu thị trường là bộ mẫu của test (`tests/market_bulletin_fixture.py`, đổi tuần sang 07–13/12), không phải số thật.
- Đường chat → app không có nút thẳng (bước hiển thị như mở app): Ember sau phản hồi buổi xem → Lịch sử; mục Riêng tư.
- Sửa kèm: bộ đếm «n / N» của khung trưng bày trỏ nhầm vào bộ đếm của máy bấm thử đầu tiên (`.info [data-n]`).
- Hai lỗi app thật tìm thấy khi dựng, đã sửa và commit riêng: toast «false» khi đăng tìm liên môi giới; tin «👥 Khách … — nhu cầu phù hợp» không ghi nhu cầu.
- Ảnh mới: `shared/img/app/h4-*.webp` (31 ảnh, 780×1641).

### 13/12 (20) — rà lại mọi chuỗi tìm lỗi cùng loại
Rà bằng script (chú thích xưng hô, giờ tin lùi/nhảy không có nhãn ngày, nút bật không có trong tin, vùng chạm lệch/quá to, chữ «false/None/undefined/nhu cầu phù hợp») trên 4 máy bấm thử + 16 chuỗi trưng bày, và xem lại 27 ảnh app cũ.
- Máy bấm thử chính, bước 3: tin «Căn vừa đăng … phù hợp với 1 khách» còn ghi «Ivan Petrov — nhu cầu phù hợp» → ghi như app đã sửa: «Sơn Trà, 3PN, tối đa 48.000.000đ» (số Ivan trong dữ liệu demo).
- Người thuê 3/11: khách nhắn nhu cầu 20:14 mà tin Ember sau đó ghi 09:41, còn nhắc tối 20:00 «Ngày mai…» đứng sau tin 20:14 → đặt lại giờ: nhắn 08:14, có 5 căn 10:30, gửi giờ rảnh 10:48, môi giới chốt 11:20, nhắc tối 20:00.
- Không thấy lỗi xưng hô, nút thiếu, vùng chạm lệch trong các chuỗi khác; vùng chạm lớn ở chuỗi Trang /m/ là cả thẻ căn (chạm thẻ mở căn), giữ.
- Lỗi app cùng loại, sửa riêng: trang Điều khoản/Quyền riêng tư chữ dính viền thẻ (như thẻ «Căn còn trống không ạ?»); nút «Xem» phản hồi của yêu cầu liên môi giới (x2) trong tin tổng hợp và danh sách «Yêu cầu đang mở» dùng nút cũ `mresp:view` → mở bảng đề xuất trong mini app.

### 13/12 (21) — tải nhanh, hết giật/nháy/lỗi chữ
Đo bằng Playwright, iPhone 13 giả lập, CPU chậm 4 lần, mạng 12 Mbps (`perf/m.js`, `tryfr.js` trong thư mục nháp):

| | trước | sau |
|---|---|---|
| tải xong (load) | 1,9 s | 1,0 s |
| hình lớn nhất hiện (LCP) | 0,93 s | 0,31 s |
| khung hình > 50 ms khi cuộn hết trang | 15 (2 cái > 100 ms) | 1 |
| tác vụ chặn dài nhất | 464 ms | 178 ms |
| xô lệch bố cục (CLS) | 0,015 | 0,003 |
| video chạy ngầm khi đã cuộn qua | 5 | 0 |
| bản một tệp | 7,9 MB | 6,3 MB |

- Phần nào ra khỏi màn hình (máy bấm thử, dải máy đầu trang, từng section) thì gắn `.off`: dừng mọi hoạt ảnh lặp và dừng video giới thiệu bot; quay lại thì chạy tiếp.
- Ảnh màn trong máy bấm thử, ảnh đại diện bot, ảnh tin chuyển tiếp: `loading="lazy" decoding="async"`.
- Đổi bước: ảnh màn app phải tải và giải mã xong mới hiện (hết chớp trắng), ảnh bước kế tiếp được giải mã trước.
- Nạp trước 4 tệp phông Be Vietnam Pro dùng ở khung đầu (bớt nháy chữ lúc đổi phông).
- Lỗi chữ: JetBrains Mono chỉ có bộ Latin nên chữ hoa có dấu («BẤM THỬ», «MẪU H») lệch dấu → thêm bộ tiếng Việt (chép từ `webapp/static/v2/fonts`, OFL).
- Nhãn «MẪU H · 12/12» ở góc dưới đè lên chữ trên điện thoại → hiện 4 giây đầu rồi ẩn.
- Bản một tệp: ảnh/poster dùng nhiều lần nhúng một lần trong `window.TNI`.
- Còn lại: lúc dựng màn app cuối của máy bấm thử có 1 khung ~80 ms ở CPU chậm 4 lần (~20 ms trên máy thật).

### 13/12 (22) — hết khung giật lúc đổi màn trong máy bấm thử
Ghi vết trình duyệt (kèm lý do tính lại kiểu) đúng lúc đổi màn, tìm ra 4 nguyên nhân:
- Lớp `cut` (đổi chat → chat tức thì) gắn lên cả máy với luật `.try.cut .dev .zw>*` → trình duyệt tính lại kiểu cho ~520 phần tử của máy, hai lần mỗi lượt đổi. Giờ chỉ gắn lên đúng hai màn cũ/mới.
- Vòng nhấn trong chat: mọi bước (cả bước ẩn) giữ hoạt ảnh tạm dừng, bật/tắt `.dim` bắt tính lại ~140 hoạt ảnh. Giờ chỉ bước đang hiện có hoạt ảnh.
- Luật `.off *` (dừng hoạt ảnh phần đã khuất, thêm ở (21)) cũng bắt tính lại cả khối mỗi lần vào/ra màn hình → nhắm đúng các hoạt ảnh lặp.
- Đổi chat → chat cùng bot: mở trình phát video giới thiệu mới mỗi bước → chuyển chính video đang chạy sang màn mới. Màn chat có `contain:strict` (bố cục không lan ra cả trang).

Khung > 50 ms trong một lượt tự chạy (iPhone 13 giả lập):

| máy | CPU ×1 | CPU ×2 | CPU ×4 trước | CPU ×4 sau |
|---|---|---|---|---|
| Môi giới (9 bước) | 0 | 0 | 2 (tới 100 ms) | 0–1 |
| Người thuê phần 2 (8 bước) | 0 | 0 | 5 (tới 117 ms) | 1–4 |
| Môi giới phần 2, Người thuê | 0 | 0 | — | 0 |

### 13/12 (23) — máy người thuê phần 2: bớt giật lúc chuyển bước
- Hoạt cảnh dời tin trong chat (FLIP) trước đọc vị trí rồi ghi transform xen kẽ từng tin → giờ đọc hết rồi mới ghi (một lần tính bố cục thay vì mỗi tin một lần).
- Đổi màn và chạy tin của bước mới tách ra hai khung: khung đầu chỉ dựng màn, khung sau mới đo vị trí tin và chạy hoạt cảnh (trước dồn vào một tác vụ ~120 ms ở CPU ×4).
- Thanh tiến độ ở phần trình diễn chạy bằng `transform` thay vì đổi `width`, và chỉ chạy khi phần đó đang trên màn hình.
- Đã thử tách máy hay chú thích thành lớp riêng (`will-change`): tệ hơn (tới 12 khung > 50 ms), đã bỏ.

Khung > 50 ms trong một lượt tự chạy, đo không có chuột lơ lửng (giống chạm trên điện thoại): CPU ×1 và ×2: 0 (khung dài nhất 17–33 ms); CPU ×4: 1–4, đều đúng lúc chuyển bước. Phần còn lại ở ×4 chủ yếu là trình duyệt kiểm lại vị trí con trỏ sau mỗi lần bố cục đổi (Chrome giả lập); WebView iOS của Telegram không làm việc này.

### 14/12 (24) — tách hai nhánh Môi giới / Người đi thuê, câu chữ theo landing hiện tại
Theo cách landing hiện tại (`landing/src/pages/index.html` + `home-6.js`): vẫn một tệp, hai trang `<div data-page="moi-gioi">` và `<div data-page="nguoi-thue">`, đổi theo `#moi-gioi` / `#nguoi-thue`; mã neo `mg-…` / `kh-…` tự mở đúng nhánh rồi cuộn tới. Đầu trang có nút chuyển «Môi giới | Người đi thuê».
- **Môi giới:** hero «Bạn tập trung chốt khách. Vận hành để Daisy lo.» + dải ảnh app → bấm thử (2 phần) → Vì sao chọn Daisy → Tính năng → Tất cả tính năng → «Hai trợ lý. Một hệ thống kết nối.» (dẫn sang Ember) → Gói → Hỏi đáp → «Tinh gọn vận hành. Tập trung chốt giao dịch.»
- **Người đi thuê:** hero «Chia sẻ nhu cầu một lần. Tiếp cận đúng lựa chọn phù hợp.» + dải ảnh Ember → Vì sao tìm nhà cùng Ember → bấm thử (2 phần) → Tính năng → Tất cả tính năng → «Khi nào thông tin liên hệ của bạn được chia sẻ?» → Hỏi đáp người đi thuê → «Ember chưa mở cho người đi thuê.»
- Câu chữ viết lại theo `landing/src/strings.json`: câu đầy đủ, «người đi thuê», «tin cho thuê», «giao dịch», «đường dẫn», «ứng dụng», «xóa/hóa»; tiêu đề tính năng dạng danh từ («Tiếp nhận và chuẩn hóa tin cho thuê», «Quản lý và xác nhận lịch xem»). Chỉ tham khảo giọng văn và cách dùng từ, không chép câu: tiêu đề, Hỏi đáp, lời kêu gọi đều viết mới (rà tự động: không câu nào trùng nguyên văn `strings.json`, trừ nhãn chung «Câu hỏi thường gặp», «Điều khoản sử dụng», «Chat với Daisy trên Telegram»). Lời bot trong máy vẫn là câu thật của bot, không đổi.
- Kiểm: hai máy bấm thử, các chuỗi trình diễn chạy đủ ở cả hai nhánh; không cuộn ngang ở 390 px.

### 14/12 (25) — Rà lại màn app theo code mới (gộp main 14/12)
- Khanh 14/12: «rà lại các màn, chụp lại đúng các màn ở code hiện có». Gộp origin/main (133 commit) vào nhánh, chụp lại từng màn bằng cùng DB demo + giờ giả, so pixel code cũ (3cdf712d) với code mới.
- **Đổi theo code mới:**
  - `h2-deal` nút đáy «Lưu hoa hồng» → «Lưu giao dịch»; `h2-done` «Đã ghi hoa hồng» → «Đã ghi giao dịch» (chú thích bước sửa theo). Vùng chạm không đổi.
  - SAVEMSG: chạm «✅ Đúng rồi, lưu tin» giữ thẻ căn (chỉ bỏ nút), «Đã lưu ✅» là tin mới. Chuỗi chat bấm thử phần 1, Cầu Zalo, Đăng bài sửa theo.
  - `h4-mk1`, `h4-mk2` (Thị trường: tab Nên làm có thẻ theo từng khách, thanh Sửa giá, «Căn hợp với…»), `h4-xb` (nút Lưu đổi tim → dấu lưu), `h4-lr` («cho chị» → «cho bạn»).
  - Người thuê `h4-roff`, `h4-rcmp`, `h4-rhome`, `h4-rbook`, `h4-rwho`, `h4-rhist` chụp lại bằng `test_shoot_r3.py` trên code mới.
- **Không đổi** (so pixel trùng): trang chính, Dashboard, Đăng bài, trang /m/, Số liệu, Căn hợp, chi tiết căn, chọn gửi, xem lại tin, trang khách /s/, đặt lịch, Liên kết Zalo (chỉ khác mã ngẫu nhiên), buổi xem, các màn h4 còn lại.
- Câu bot phần 2 (hỏi hoa hồng, «Đã lưu giao dịch…») giữ nguyên: NOCOMM chỉ bỏ câu hỏi hoa hồng khi bật TRUENEST_FEE_ON_RENT (mặc định tắt).
- Màn Ember của landing (`r-offers`, `r-compare`, `r-home`, `r-sched`, `r-booked`, `r-debrief`, `r-me`, `r-request`, `r-kept`; bấm thử người thuê + tường ảnh đầu trang) chụp lại bằng chính bộ chụp của landing `ui/mock-landing-2026-11-29/v8/real_kh.py` trên code mới (nút Lưu tim → dấu lưu; ảnh căn mẫu khác). Bố cục giữ nguyên nên toạ độ `R_BLOCKS` không đổi. Ảnh của bộ chụp không commit (thư mục `v8/shots_kh` trả về như cũ).
- **Trang review** `review/index.html` (Khanh 14/12 «1 trang html gồm toàn bộ màn… cùng với câu chữ của bot»): `python3 review.py` đọc thẳng dữ liệu `build_dg.py`, liệt kê 20 chuỗi (96 bước): tin bot mới ở từng bước kèm nút, nút đang chờ chạm, màn app kèm khung vùng chạm, chú thích; cuối trang là các ảnh khác trên trang H. `python3 review.py --mot-tep OUT.html` ra một tệp nhúng ảnh.

### 14/12 (26) — Sửa theo đặc tả «Truenest_Landing_H_Chinh_Sua.md»
Chốt 4 điểm (bạn chọn 14/12): Premium **299.000 đ / tháng**; Daisy **phải được mời/duyệt** (nút đầu trang «Đăng ký dùng thử», giữ câu
«Giai đoạn thử nghiệm dành cho môi giới được mời»); Ember chạy trên **Telegram**; nút «Nhận thông báo khi Ember mở cửa» mở bot Ember.
Hai lỗi chữ app ở mục A.4 không có trong code: app đang ghi «Căn quá 60 ngày chưa xác nhận» (i18n v3), «Nên làm» là tên tab đúng
(Nên làm / Thị trường / Số liệu), nên không sửa app, không chụp lại.
- **Câu chữ (mục D):** thay nguyên văn hero, «Vì sao» (đánh số 01–05 thay 0 / ≤ 2 / 5 / + / 0 đ), thẻ Zalo · WhatsApp, banner Ember, bảng giá
  (bỏ câu nội bộ «Số và câu này đọc từ máy chủ…», thêm link «Xem chi tiết quyền lợi và giới hạn các gói →»), Hỏi đáp, lời kêu gọi cuối, chân trang
  (thêm Chính sách bảo mật và hotro@truenest.vn; câu ghi chú mới). Số điện thoại khách trong chat demo hiện «0905 ••• 209».
  Link bot: bản mẫu trỏ hai bot thử (`D_BOT`, `E_BOT` trong build_dg.py); trang thật đọc tên bot từ máy chủ như landing hiện tại.
- **Tất cả tính năng (mục B):** trang H bỏ các dòng «Sắp có», «Đang mở dần»; nhóm đổi tên «Kênh Zalo, WhatsApp và nhóm Telegram»;
  nhóm 1 dòng «Trang cá nhân và danh mục công khai» gộp vào «Gửi căn cho khách» (`sections.py: mg_h()`). Thẻ tính năng không gắn nhãn «Đang mở dần».
- **Một khối bấm thử, 3 giai đoạn (C.1):** `h_stages()` thay hai khối phần 1/phần 2. Daisy: Nhận tin & Khớp khách (5 bước) · Đặt & Nhắc lịch (3) ·
  Phản hồi & Chốt cọc (5). Ember: Nhận & So sánh căn (4) · Đặt lịch & Nhắc giờ (5) · Đánh giá & Kết thúc (5). Thanh giai đoạn ngay trên máy,
  danh sách bước bên chữ đổi theo giai đoạn, cuối mỗi giai đoạn có nút «Tiếp: … →». Giai đoạn 1 tự chạy khi thấy máy; giai đoạn khác mở từ bước 1.
  Bớt bước: «soạn tin» và «mở link» gộp (link trong lời nhắn là ô chạm); bỏ màn «ghi ý kiến» giữa «buổi xem» và «khách thích».
  Mã máy bấm thử: `mg1..mg3`, `kh1..kh3` (thay `mg`, `mg2`, `kh`, `kh2`).
- **Nút gợi ý ra ngoài máy (C.4):** viên «Chạm để…» không còn đè lên ô Message và tin cuối; thành nút «Chạm để đọc tiếp» dưới máy, cùng hàng
  «Tự chạy | Từ đầu» (sáng + vòng nháy khi đang chờ chạm, xám khi đang chạy). Chạm thẳng vào tin đang nổi vẫn sang bước được.
- **Điện thoại < 768px:** máy bấm thử nghiêng nhẹ 1,5° (máy tính giữ 3°); hero 1 máy giữa + 2 máy ló hai mép; tính năng: thẻ cuộn ngang ngay trên
  máy, mô tả dưới máy; đầu trang chỉ logo + công tắc «Môi giới / Người thuê» + «Dùng thử»; khoảng cách giữa các phần ~48–56px; chú thích dưới máy
  xuống dòng thay vì bị cắt. Bỏ bảng «⚙ Mẫu» và nhãn «MẪU H».
- Kiểm: 6 giai đoạn bấm hết bước bằng nút dưới máy + «Tự chạy» (390 và 1440, không lỗi JS); 10 chuỗi tính năng chạy hết; không tràn ngang ở 375;
  không còn «Tinh gọn», «Đang mở dần», «bịa», «máy chủ» trên trang; «phù hợp» chỉ còn trong câu thật của bot. Mã màu ngoài token: 0.
- **Hết răng cưa ở máy bấm thử (bạn báo 14/12):** máy nghiêng bằng phép 3D có phối cảnh thì trình duyệt vẽ máy thành ảnh rồi GPU thu nhỏ 0,46
  không làm mịn, mép thẻ và chữ vỡ bậc thang (thấy rõ ở màn DPR 1 và màn ảnh app). Đổi sang xoay phẳng `rotate(var(--tilt)) scale(.48)`,
  máy tính −3°, điện thoại −1,5° (vẫn đúng đặc tả C.2); chữ được vẽ lại theo độ phân giải màn hình. Chạy lại 6 giai đoạn: đủ bước, không lỗi.
- **Thanh 3 giai đoạn dạng bước tiến trình (bạn 14/12: «xuống dòng», «có điểm nhấn hơn»):** một dòng; giai đoạn đang xem là viên đất nung
  ghi số + tên đầy đủ, hai giai đoạn kia thu thành vòng số; đường nối và vòng của giai đoạn đã qua tô màu; đổi giai đoạn thì viên giãn/thu mượt.
  Đo: cao 44px, rộng 335px ở khổ 375, không xuống dòng ở cả 6 trạng thái.
- **Trả lại góc nghiêng gốc (bạn 14/12: «ai bảo sửa góc nghiêng»):** máy bấm thử dùng lại đúng `rotateY(-18deg) rotateX(10deg) rotateZ(-3deg)`
  + `perspective(2000px)` + `scale(.46)` cho MỌI khổ màn hình (bỏ cả bản 1,5° trên điện thoại theo đặc tả C.2 và bản xoay phẳng chống răng cưa);
  hai máy hai bên hero điện thoại về lại ±4° như cũ. Không tự đổi góc nghiêng nữa khi chưa hỏi bạn.
- **Làm mịn răng cưa mà giữ nguyên góc nghiêng (bạn 14/12):** máy bấm thử dựng gấp `--k: 3` (trước là gấp 2) rồi thu `1/k` trong chính phép 3D
  (`perspective(3000px)`, `scale(.3067)`, dịch −33,333%); mọi số px bên trong máy và các số cố định trong JS (độ nhô tin nổi, lề, đệm nút ảnh)
  nhân `k/2`. Đo DPR 1 và 2: cỡ máy như cũ (286 so với 289px), mép thẻ và chữ đều hơn rõ ở DPR 1, mịn hơn chút ở DPR 2; thử k = 1 (mờ),
  1,5 / 1,75 (không hơn), 4 (không hơn 3). Đổi lại máy tốn bộ nhớ GPU hơn (khung vẽ ~2,25 lần). Kiểm: 6 giai đoạn + 16 chuỗi tính năng chạy hết.
- **Chữ trong tin nhắn đậm 500 (bạn 14/12 «chữ trong tin nhắn»):** chữ tin nhắn ~11px qua thu nhỏ 3D nét mảnh, rỗ ở DPR 1. Thử 4 cách: đậm 500,
  `geometricPrecision` / `antialiased`, k = 4, k = 4 + đậm 500; đậm 500 rõ nhất, hai cách làm mịn không đổi gì, k = 4 không hơn. Áp cho `.tgc`
  (tin trong máy) và `.pop` (tin nổi ra); chữ in đậm vốn có giữ nguyên. Phông 500 có sẵn trong `shared/fonts.css`, không phải tô đậm giả.
- **Trả lại nút «Chat với Daisy trên Telegram» có icon bot ở đầu trang môi giới (bạn 14/12):** đặc tả 14/12 đổi nút thành «Đăng ký dùng thử», icon bot
  không còn đứng trước chữ Daisy; bạn chọn giữ nút cũ. Dòng «Giai đoạn thử nghiệm dành cho môi giới được mời» bên dưới và nút «Đăng ký dùng thử» trên
  thanh đầu giữ nguyên. Nút vừa khung ở 375/390px, không tràn.
- **Viền khung chat dày theo tỉ lệ máy (bạn 14/12 «răng cưa ở khung bot»):** viền 1px cố định của bong bóng tin, thẻ mô tả bot, nút bàn phím, đường kẻ
  thanh tên bot và ô nhập; máy dựng gấp 3 rồi thu lại nên viền chỉ còn ~0,3px, vẽ thành bậc thang. Đổi sang `u × 0,35` (hiện ra ~1px): đường viền
  liền và mịn ở DPR 1 và 2. Thử thêm `u × 0,5` (dày quá) và bỏ viền bong bóng bot (mất mép trên nền kem). Kiểm: 6 giai đoạn chạy hết, tự chạy ok.
- **Chữ trong thẻ «Bot này có thể làm gì?» to và rõ hơn (bạn 14/12 «chữ ở trong khung bot»):** chữ thẻ 3,15u (~9,5px trên trang) nhỏ hơn chữ tin nhắn nên vẫn rỗ.
  Thẻ rộng 84% → 92%, chữ 3,45u, dòng 1,3: xuống dòng y như cũ, dòng tiêu đề vẫn thấy. Thử chữ to mà giữ bề rộng (thẻ dài ra, mất tiêu đề) và đậm 600 (nét bết).
- **Đoạn mở đầu trang môi giới (bạn 14/12, câu bạn viết):** «Trợ lý AI trên Telegram kết hợp cùng phần mềm quản lý TrueNest dành riêng cho môi giới
  cho thuê tại Đà Nẵng: tạo danh mục cho thuê từ tin nhắn, theo dõi tệp khách hàng, tự động khớp nhu cầu, và gửi đề xuất chuyên nghiệp qua trang cá nhân
  hóa mang tên bạn.» Thay câu đặc tả 14/12. 390px: 6 dòng, không tràn.
- **Nút đầu trang «Chat với Daisy*» + chú thích nhỏ (bạn 14/12):** bỏ «trên Telegram» khỏi nút, thêm dấu * (chữ nhỏ, nhô lên). Dòng dưới thành chú thích
  12px: «* Đang thử nghiệm, chỉ dành cho môi giới được mời.» (bạn bảo ghi ngắn gọn)
  Nút cuối trang «Bắt đầu với Daisy trên Telegram» giữ nguyên.
- **«Xem Ember» → «Khám phá [icon robot] Ember» (bạn 14/12):** đổi ở dòng chuyển trang dưới nút đầu trang và dưới nút cuối trang môi giới.
  Phần «Khám phá Ember →» ở đầu trang màu cam (`--night-signal`, như dòng cam của tiêu đề), đậm 600; ở cuối trang giữ trắng vì nền đã cam.
  Bỏ gạch dưới cả dòng (bạn hỏi «phải gạch dưới cả dòng à»): không gạch; «Khám phá Ember →» đậm, chỉ gạch khi rê chuột; cả đầu và cuối trang.
  «Khám phá Ember →» phông JetBrains Mono 500, cỡ 0,9em (bạn 14/12); mono chỉ tự lưu độ đậm 500 nên không đậm 600 để tránh tô đậm giả.
- **Chú thích nghiêng, gạch dưới câu hỏi, nút cuối gọn (bạn 14/12):** «* Đang thử nghiệm…» in nghiêng (không có phông nghiêng tự lưu nên trình duyệt
  tự nghiêng); «Bạn đang tìm thuê nhà?» gạch dưới ở đầu và cuối trang; nút cuối trang môi giới «Bắt đầu với Daisy» (bỏ «trên Telegram»).
- **Icon cho bộ 3 số đầu trang + sửa câu «≤ 2 chạm» (bạn 14/12):** icon nét cam 22px trên mỗi số: môi giới 🌐 5 ngôn ngữ · ngón tay ≤ 2 chạm · hộp quà 0 đ;
  người thuê: bong bóng chat 1 lần · 🌐 5 · hộp quà 0 đ. Thêm 2 icon `tap`, `gift` vào `shared/icons.js` (đồng xu `coin` có dấu $, không hợp tiền đồng).
  Kiểm câu chữ: bản đồ trang `docs/design/v3-page-map-2026-11-23.md` chỉ cam kết ≤ 2 chạm cho *hành động thường dùng*, đếm tới màn bắt đầu hành động;
  vài màn xem số vượt 2 (Hiệu quả của căn 3 chạm, báo cáo kho 4 chạm). Nên «chạm cho mọi thao tác» nói quá → «chạm tới việc thường dùng».
  «5 ngôn ngữ» đúng: `db/send_message.py`, `webapp/share_text.py` = vi, en, ko, zh, ru.
  Sau đó (bạn «nhiều dòng quá, đổi icon thành tia chớp»): icon ≤ 2 thành tia chớp (`bolt`, thêm vào `shared/icons.js`); nhãn rút còn «chạm tới việc chính»;
  dưới 390px khoảng cột 12px, nhãn 11,5px. Đo: cả 3 nhãn một dòng ở 375 / 390 / 1440px.
  Icon và số chung một dòng (bạn 14/12 «sao không gom icon và số vào 1 dòng»): ô số là lưới 2 cột (icon | số), nhãn trải hết bên dưới, không xuống dòng;
  đo 375 / 390 / 1440px cả hai trang: nhãn một dòng, không tràn ngang.
  Trải đều 3 cột hết bề ngang (bạn 14/12): `justify-content:space-between`, rộng tối đa 620px như đoạn mở đầu; cột cuối thẳng lề phải đoạn chữ
  (đo: 1440px 192–812 khớp đoạn chữ 192–812; 375px 20–355 khớp; 390px lệch 1px do 3 nhãn gần đầy khung).
- **Tiêu đề bấm thử môi giới (bạn 14/12):** «Từ một tin nhắn đến lúc chốt cọc.» (thay «Từ tin nhắn Zalo…»); bỏ câu «Ví dụ: căn 3PN ven sông Hàn…», giữ «Bấm vào ô đang nháy hoặc chọn «Tự chạy».»
  Sau đó bỏ luôn câu «Bấm vào ô đang nháy hoặc chọn «Tự chạy».» (bạn 14/12); `h_stages` không in đoạn `.t` khi để trống. Trang người thuê chưa đổi.
- **3 bước giai đoạn 1 môi giới (bạn 14/12, câu bạn viết):** «Chuyển tiếp tin từ Zalo, WhatsApp hay Telegram — Daisy tự tách thông tin và tạo thẻ căn.» ·
  «Lưu xong, Daisy báo ngay những khách đang khớp nhu cầu và soạn sẵn tin nhắn.» · «Khách mở link giới thiệu, xem thông tin và đặt lịch xem.» (thêm dấu chấm cuối cho đều).
- **Trang người thuê bỏ câu dưới tiêu đề bấm thử (bạn 14/12):** bỏ «Ví dụ: tìm căn 2PN ở Sơn Trà… Bấm vào ô đang nháy hoặc chọn «Tự chạy».», như trang môi giới.
- **Nhãn «Giai đoạn n · …» không còn mono (bạn 14/12 «header trải nghiệm thử và giai đoạn 1 cùng mono hơi kì»):** nhãn trên tiêu đề giữ mono in hoa
  (kiểu chung mọi mục); nhãn giai đoạn đổi Be Vietnam Pro 600 15px, chữ thường, màu `--primary`, cả hai trang.
- **Điều khiển máy bấm thử (bạn 14/12):** chú thích bước + chấm 1/5 giữ nguyên. Hai nút cân đối: chính «Bước tiếp theo →» (thay «Chạm để đọc tiếp»),
  phụ viền «▶ Tự chạy», đang tự chạy thành «⏸ Tạm dừng» (bấm là dừng, không nhảy bước). «Từ đầu» thành icon ↺ nhỏ cạnh số bước, ẩn ở bước 1.
  Nút sang giai đoạn: viền mảnh rộng ngang, cách xa hơn, «Sang Giai đoạn 2: Đặt & Nhắc lịch →»; cuối: «↺ Xem lại từ giai đoạn 1».
  Icon `play`, `pause`, `redo` thêm vào `shared/icons.js` (ký tự ⏸ / → không có trong Be Vietnam Pro, trình duyệt lấy phông khác, lệch dòng).
  Kiểm: bấm tiếp, tự chạy → tạm dừng đứng yên 7 giây, ↺ về 1/5 và ẩn; 6 giai đoạn + 16 chuỗi tính năng chạy hết, 0 lỗi.
- **Chú thích bước lên trên máy, nhỏ lại, bớt khoảng trắng (bạn 14/12):** `.try .cap` lên đầu (`order:-1`), chữ 13px (nhãn 11px); ngữ cảnh (giai đoạn +
  bước) ở trên, điều khiển sát dưới máy. Khung máy chừa chỗ cho máy thẳng nên máy nghiêng để trống trên/dưới: kéo chú thích xuống 40px, hàng chấm lên 14px.
  Kiểm: mọi bước 2 trang × 375 / 1440px chú thích không đè máy, tin nổi không đè chú thích; 6 giai đoạn + 16 chuỗi chạy hết, 0 lỗi.
- **Khối «Vì sao môi giới chọn Daisy» (bạn 14/12):** H2 «Làm việc nhàn hơn, chốt khách chuyên nghiệp hơn — ngay trên nền tảng quen thuộc.»; 5 thẻ theo câu bạn viết.
  Điện thoại (< 1024px, lớp `.why-h`, không đụng `base.css` dùng chung): thẻ rộng `80vw − 16px`, bằng cao, hít từng thẻ (`scroll-snap` + `scroll-snap-stop`), thẻ sau ló ~16 % màn
  (~21 % thẻ); 5 chấm dưới hàng thẻ theo vị trí cuộn, chạm chấm thì cuộn tới thẻ. Máy tính giữ lưới 5 cột, ẩn chấm. Khối «Vì sao tìm nhà cùng Ember» dùng chung nên cũng có.
  Đo 375 / 390 / 430px: cao 222px cả 5 thẻ, chấm 0→4 đúng khi cuộn, không tràn ngang.
  Lưu ý câu chữ: thẻ 05 ghi không giới hạn *hồ sơ khách*; bảng giá Miễn phí mới ghi không giới hạn *số tin lưu*.
- **Thử riêng «đổi góc nhìn» (bạn 14/12), trang `goc-nhin/`:** chưa gắn vào H, để coi thử. Nhãn vai trên đầu khung máy
  (Môi giới = `--primary`, Khách = `--acc-teal`, đổi màu mượt); khung theo ngữ cảnh: môi giới là Telegram (Daisy · bot,
  ‹, ô Message), khách là trình duyệt có thanh URL `truenest.vn/s/song-han-3pn` (URL minh hoạ, link thật là mã ngắn) và
  ảnh chụp thật trang tiếng Anh («Book a viewing», «Confirm your viewing request»). Đổi vai thì máy lật ngang (rotateY),
  hiện nhãn ~1 giây «Chuyển sang màn hình của khách Ivan…», quầng sáng đổi từ cam đất sét sang xanh ngọc. 5 bước, tin bot
  là chữ thật. Máy để phẳng (không nghiêng 3D) trong trang thử. Đo 390 / 1440: không lỗi, không tràn ngang, đi hết 5/5.
- **Nút sang giai đoạn chỉ hiện ở bước cuối (bạn 14/12):** `.stnext` ẩn (giữ chỗ, không xô bố cục) tới khi máy bấm thử chạy
  xong bước cuối của giai đoạn, rồi hiện nền đặc màu nút với câu dẫn: môi giới «Xem Daisy giúp bạn quản lý lịch xem như thế
  nào», «Xem Daisy theo khách từ lúc xem nhà tới chốt cọc»; khách «Xem Ember giúp bạn đặt lịch và nhắc giờ xem nhà», «Xem
  Ember giúp bạn đánh giá căn và kết thúc tìm nhà». Giai đoạn cuối: «Xem lại từ đầu». ↺, đổi giai đoạn, xem lại thì nút ẩn lại.
- **Nút sang giai đoạn nằm TRONG màn hình máy (bạn 14/12):** `.stnext` chèn vào `.sc` (trước `.dimv`), thẻ ghim đáy màn
  (đơn vị `--u` nên co theo máy), nền màu nút, 2 dòng: nhỏ «Tiếp theo · Giai đoạn N: tên», lớn câu dẫn + →; giai đoạn
  cuối «Bạn đã xem hết 3 giai đoạn / Xem lại từ đầu ↺». Vẫn chỉ hiện khi xong bước cuối.
- **Bản một tệp của trang thử góc nhìn:** `python3 mot_tep.py goc-nhin goc-nhin-mot-tep` (mot_tep.py nhận nguồn/đích,
  mặc định vẫn h-chot → h-mot-tep); thư mục đầu ra không commit, đăng thành artifact riêng để mở trên điện thoại.
- **Trang thử góc nhìn trên điện thoại (bạn 14/12, «option chuyển màn đâu?»):** < 900px ẩn danh sách bước và đoạn dẫn
  (chú thích trên máy đã nói bước), máy co theo chiều cao màn (`100svh - 230px`) để nhãn vai + máy + 2 nút nằm trọn khung
  đầu, bấm không phải cuộn; URL một dòng, cắt «…» khi hẹp. Đo iPhone 13 / SE / Pixel 7: nút đáy trong khung, không tràn ngang.
- **Ghép «đổi góc nhìn» vào máy bấm thử trang H (bạn 14/12), bỏ chú thích trên đỉnh máy:** `.cap` ẩn (vẫn giữ trong DOM
  vì máy đếm bước theo nó, mỗi `.cap` thêm `data-r` = mg / web / kh), thay bằng nhãn vai `.rpill` trên đỉnh máy:
  Môi giới «📱 Góc nhìn Môi giới · Daisy Bot» (`--primary`), khách mở /s/ «👤 Góc nhìn Khách · Ivan (Trình duyệt)»,
  trang người thuê «👤 Góc nhìn Người thuê · Ember Bot» (`--acc-teal`). Màn /s/ (WEB = h-en-fit, h-book-fit) có thanh
  địa chỉ `truenest.vn/s/song-han-3pn` dưới thanh trạng thái. Đổi vai thì máy lật quanh trục dọc (`--fy` cộng vào phép
  nghiêng, góc nghiêng gốc giữ nguyên) + nhãn nổi ~1 giây, quầng sáng quanh máy đổi cam ↔ xanh. Đo 390 / 1440: Giai đoạn 1
  bước 3→4 lật sang khách, ↺ lật về môi giới, không lỗi, không tràn ngang.
- **Bỏ nhãn vai trên đỉnh máy; nhãn «Chuyển sang màn hình…» lên trên máy (bạn 14/12):** `.rpill` bỏ hẳn; `.try` chừa
  40px trên đầu, `.fnote` nằm đó (nền màu vai `--role`, chữ `--on-primary`), hiện ~1 giây lúc lật rồi mờ đi. Quầng sáng
  quanh máy vẫn đổi cam ↔ xanh ngọc. Đo 390 / 1440: nhãn không đè thanh giai đoạn, không tràn ngang, không lỗi.
- **Lật máy chậm + mượt hơn, nút gọn, bớt trống trên đỉnh (bạn 14/12):** lật ra .55s + lật vào .7s (trước .33 + .42); chờ
  ảnh màn mới tải xong mới lật; quầng sáng đổi màu tức thì lúc máy nằm nghiêng hẳn (bỏ chuyển dần `box-shadow`, vẽ lại bóng
  mờ của khung cỡ gấp 3 mỗi khung hình là chỗ giật); màn mới dựng nội dung sau khi lật xong (`hold` 700ms). Nhãn nổi nằm vắt
  ngang mép trên máy (đo vị trí đỉnh máy lúc lật), bỏ 40px chừa trên đầu, `.stp>.try` kéo lên 22px. Nút «Bước tiếp theo» /
  «Tự chạy» co theo chữ (`flex:0 0 auto`), không kéo giãn. Đo 360 / Pixel 7 / 1440: không tràn ngang, không lỗi.
- **Xanh dịu hơn trên nền tối; nút thành icon cạnh chấm chỉ bước (bạn 14/12):** chế độ tối `--role-kh` = xanh ngọc pha 35 %
  nền (`color-mix`, không thêm mã màu), quầng sáng 40 % (sáng vẫn 70 %); nhãn nổi theo `--role-kh`. Hàng `.trybar` bỏ, hai nút
  thành icon tròn 40px nằm cuối hàng chấm `dots · 1/5 · ↺ · ▶ · →` (▶/⏸ viền, → nền màu nút có vòng nhấn; chữ giữ trong
  `.vh` cho trình đọc màn hình, `title` đổi Tự chạy ↔ Tạm dừng). Đo 390 sáng / tối: lật, tự chạy đúng, không tràn, không lỗi.
- **Nhãn chuyển màn hiện ngay hàng chấm chỉ bước (bạn 14/12):** lúc lật, `.fnote` đặt giữa hàng `.trypos` (đo vị trí lúc lật)
  và hàng chấm mờ đi (`.try.fl`), lật xong nhãn tắt, hàng chấm hiện lại. Đo 390: không lỗi, không tràn.
- **Nút icon nhỏ lại, «Bước tiếp theo» dùng icon forward (bạn 14/12):** nút tròn 40 → 32px, icon 13px; thêm icon `skip`
  (▶| tam giác + vạch) vào `shared/icons.js` (tên `fwd` đã là mũi tên chuyển tiếp tin, không dùng lại).
- **Nút ▷ / ▶| cỡ như ↺, nằm trước chấm chỉ bước (bạn 14/12):** icon trơn 16px không khung tròn (giống `.rs`); ▶| màu nút
  với vòng nhấn nhỏ 2px, mờ ở bước cuối; hàng thành `▷ ▶| · chấm · 1/5 · ↺`. Đo 390: tự chạy, lật, ↺ đúng, không lỗi.
- **Nút ▶ / ▶| đặc và nhỏ hơn (bạn 14/12):** icon tô kín 13px; bỏ vòng nhấn quanh ▶| (làm nút trông to), thay bằng icon
  nhấp nháy nhẹ (dừng khi khối ra khỏi màn hình, tắt khi giảm chuyển động).
- **Tự chạy thì ▶| không nhấp nháy (bạn 14/12):** `A(v)` gắn `.try.auto`, luật `.try.auto … .go .ic{animation:none}`;
  tạm dừng thì nhấp nháy lại khi nút bấm được.
- **Nút ▶ / ▶| có khung tròn, to lên chút (bạn 14/12):** vòng tròn 30px viền mảnh `--line` (▶| viền màu nút; ▶ đang tự chạy
  viền màu nút), icon đặc 14px, dịch nhẹ sang phải cho cân thị giác.
- **Icon nút «Bước tiếp theo» = hai tam giác đặc chồng nhau (bạn 14/12, chọn trong 4 phương án):** thêm `ff` vào
  `shared/icons.js`, icon 15px trong vòng tròn 30px.
- **Icon «Bước tiếp theo» thêm vạch phải ⏭ (bạn 14/12):** `ff` = hai tam giác đặc + vạch đứng.
- **Khối 4 «Bộ công cụ chuyên sâu» (bạn 14/12), thay khối «Tính năng · Daisy» trên trang môi giới (`h_tools`, giữ id
  `mg-tinh-nang` cho menu; `h_demo` còn nguyên trong code, bật lại bằng dòng đã chú thích trong `build_h`):** eyebrow / H2 / dẫn
  đúng chữ bạn đưa; thanh 3 tab dạng segmented (dính dưới thanh đầu khi cuộn, nền trượt theo tab, phím ← →, `role=tab`);
  mỗi tab 1 mockup + 3 thẻ (chỉ hiện tab đang chọn). Ba tab chồng chung một ô lưới nên khung cao bằng tab cao nhất, đổi tab
  chỉ mờ + trượt nhẹ, không xô trang. Mockup: (1) thẻ căn «Tách từ 1 tin: 3 căn», ảnh thật có dải tên + SĐT ở đáy (cắt 16:9
  giữ đáy), chọn ngôn ngữ VI·EN·KR·CN·RU; (2) ảnh chụp thật Trang Môi giới cá nhân dưới thanh URL minh hoạ; (3) tin nhắc
  «1 tin đã quá 7 ngày chưa xác nhận. Căn còn trống không?» (chữ thật của `kho_stale_remind`) + giá trung vị Sơn Trà 2PN
  (20 tr / 16 tr, 40 % / 71 % lấy từ màn Thị trường thật). Đã dò code: 5 ngôn ngữ (`SUPPORTED_TRANSLATION_LANGS`), checklist
  21h (`feat_evening`), bản tin 8h / 12h / 20h (`feat_remind_digests`), AI đọc lại tin thị trường mỗi đêm (`db/market/ai_reader`),
  tách tin nhiều căn (`intake/feat_bridge`), dải tên ảnh (`webapp/photo_namebar`), @bot (`feat_inline`). Chưa thấy hỏi phòng
  trống «sau mỗi lần gửi khách» → thẻ ghi «cho từng tin cũ». Đo 375 / 390 / 430 / 1440: tab cao 48–49px, không tràn, không lỗi.
  Trang một tệp nhẹ đi ~6,3 → 4 MB (bỏ ảnh/video các chuỗi của khối cũ).
- **Nút ▶ / ⏭ gộp thành một viên chung (bạn 14/12, chọn trong 3 dạng):** `.tbi` viền mảnh bo tròn hai đầu, cao 26px, hai ô
  30px ngăn bằng vạch `--line`; icon 11 / 13px; ⏭ màu nút, mờ ở bước cuối; ▶ màu nút khi đang tự chạy.
- **Khối 4: 3 tính năng bỏ khung thẻ, chữ rút 2–3 dòng (bạn 14/12):** `.tcard` không nền / viền / bo, nằm thẳng trên nền
  trang, ngăn bằng vạch `--line`, mục cuối không vạch; icon nhỏ lại 32px. Tab 1 đúng chữ bạn đưa; tab 2–3 mình rút theo cùng
  tinh thần. Khung tab ở 390px thấp đi 850 → 733px. Đo 375 / 390 / 430 / 1440: không tràn, không lỗi.
- **Khối 4 bỏ hẳn cảm giác hộp (bạn 14/12):** tab gạch chân (không nền, vạch `--line` dưới cả hàng, gạch 2px `--primary`
  trượt theo tab; vẫn dính đầu trang, nền trùng `--bg`); màn minh hoạ tràn trên nền kem: tab 1 chip loại căn + ảnh bo 16 +
  giá + hàng ngôn ngữ (bỏ dòng «Tách từ 1 tin · trùng: 0» vì mình tự đặt, bot không hiện); tab 2 ảnh Trang Môi giới bo 16
  dưới dòng URL chữ nhạt; tab 3 bong bóng tin Daisy + biểu đồ giá thẳng trên nền. 3 tính năng bỏ, thay 1 dòng chú thích căn
  giữa mỗi tab (`TOOL_CAP`). Máy tính: tiêu đề + tab + màn căn giữa. Khung tab 390px 733 → 419px. Đo 375 / 390 / 430 / 1440 ổn.
- **Khối 4 tab 2 thành khung xem trước cuộn được (bạn 14/12):** thay ảnh chụp tĩnh bằng Trang Môi giới cá nhân dựng HTML
  (`truenest.vn/m/hai-yen`) trong khung cao 450px, bo 20, viền mực 8 % (`color-mix`, không rgba cứng), rộng `min(92vw,400px)`
  căn giữa, bên trong `overflow-y:auto`. Khung đầu thấy đủ: thanh địa chỉ dính đầu, ảnh bìa, avatar tròn, tên «Nguyễn Hải Yến»
  + huy hiệu «Đã xác minh», 4 nút Gọi / Zalo / WhatsApp / Telegram, chip Tất cả / Căn hộ 2-3PN / Biệt thự (đáy chip ở 306px).
  Cuộn xuống: «Căn nổi bật» 4 thẻ (ảnh, tên, khu, giá, m²) + chân trang mang tên môi giới. Đáy khung có lớp mờ 36px +
  nhãn «Vuốt để xem toàn trang ↓», nhãn ẩn khi bắt đầu vuốt, lớp mờ tắt khi tới cuối. Nội dung cao 867px.
  Không chặn cuộn chuỗi: hết trang trong thì vuốt tiếp chạy sang trang ngoài. Đo 375 / 390 (sáng, tối) / 430 / 1440 ổn.
  Lưu ý: trang /m/ thật có một nút «Liên hệ» và chip lọc theo khu vực, không có dải 4 nút và chip «Biệt thự»; mẫu theo đề bài.
- **Khối 4 bớt khoảng trống, thêm nội dung (bạn 14/12):** ba tab chung một ô lưới nên cao bằng tab dài nhất; tab 1 và 3 từng
  hụt 100–180px. Tab 1 bỏ hàng chip loại phòng trên ảnh, thêm danh sách «Vào kho · tách từ 1 tin» 3 dòng (Studio / 2PN / 3PN,
  ảnh nhỏ, giá, nhãn Còn trống; dòng 3PN «Đang xem» khớp ảnh trên). Tab 3 thêm «Hiệu quả của căn · 30 ngày» theo màn thật:
  4 ô Đã gửi / Lượt xem / Liên hệ / Lịch xem, thanh nguồn lượt xem Zalo / Facebook / Mở trực tiếp, một dòng gợi ý «gửi qua Zalo
  trước»; chú thích tab 3 đổi theo. Tab 2: khung cuộn giãn theo chiều cao chung (tối thiểu 450px, ruột cuộn `position:absolute`).
  Chú thích ba tab nằm cùng một đáy. Đo 375 / 390 (sáng, tối) / 430 / 1440: khoảng hở dưới chú thích ≤ 25px, không tràn.
- **Khối 4 tab 3 thêm «Căn được xem nhiều nhất · 30 ngày» (bạn 14/12):** theo màn Hiệu quả trang cá nhân thật, 3 dòng hạng
  1–3 (ảnh nhỏ, tên căn, liên hệ / lịch xem, số lượt xem), đặt giữa Hiệu quả của căn và biểu đồ giá; chú thích tab 3 đổi.
  Tab 3 thành tab dài nhất (823px ở 390) nên tab 1 thêm khung «Xem trước · Facebook» bài đăng soạn sẵn (theo màn Bài đăng
  thật, nút «Sao chép bài đăng») giữa hàng ngôn ngữ và danh sách căn; tab 2 khung cuộn tự giãn. Hở dưới nội dung ≤ 32px mọi khổ.
- **Khối 4 (bạn 14/12):** khung cuộn tab 2 rộng đúng bằng nội dung tab 1 và 3 (trước `min(92vw,400px)` nên hẹp hơn ở máy rộng,
  1440 hẹp 40px); tab 1 đổi tên «Đăng tin & quản lý»; trên ảnh thêm dòng «Hiển thị thông tin cá nhân chuyên nghiệp trên ảnh».
- **Khối 4 tab 1 (bạn 14/12):** «Vào kho · tách từ 1 tin» đổi thành «Quản lý căn · 22 căn · 3 khu vực», 3 căn từ 3 tin khác nhau
  (3PN Sông Hàn Còn trống, 2PN Sea Breeze Trống từ 20/12, 1PN Lotus Garden Đã thuê; nhãn màu `--open` / `--soon` / `--rented`).
  Chọn danh sách thay lưới 4 căn để tab 1 không dài hơn hai tab kia. Chú thích tab 1 bỏ ý tách tin, thêm ý quản lý trạng thái.
- **Khối 4 tab 2 «Danh mục & Trang cá nhân» dựng lại đúng trang /m/ thật (bạn 14/12):** theo `webapp/broker_page.py`
  (MPROFILE + MAVALEFT 10/12) thu nhỏ ~0,85: ảnh bìa + nút ngôn ngữ «VI ›», avatar tròn bên trái đè mép bìa, tên + dấu tích
  xác minh + nút viền «Liên hệ» cùng hàng, «22 căn · 4 khu vực · 9 căn đã cho thuê», «Môi giới · Đà Nẵng», tab Danh sách / Bản đồ,
  «Căn nổi bật» thẻ lớn (nhãn trạng thái, tim, giá VND 28 triệu / tháng, thông số) + chấm trang, ô tìm «Tìm theo tên, khu vực…»
  + nút lọc + nút lưới (đang bật), chip khu vực, lưới 2 cột 4 căn, «Chưa ưng căn nào? [Nhắn Ember]», chân «Powered by TrueNest».
  Bỏ dải 4 nút liên hệ và chip «Biệt thự» của bản trước (trang thật không có). Thêm icon `search`, `sliders`, `grid`, `brief`.
  Ảnh: không dùng ảnh tin thật trong `ui/mock-dupcompare-*`; thẻ 4 dùng nửa phải photo1 lật ngang. Nội dung khung cao 1154px.
- **Sửa lỗi ảnh bản một tệp (bạn 14/12):** `mot_tep.py` gắn src cho ảnh dùng lặp (`data-k`) chỉ trước script đầu tiên của trang,
  nên mọi ảnh lặp nằm sau script đó (Khối 4 cả 3 tab) chỉ còn ảnh giữ chỗ 1px. Giờ gắn thêm một lần trước `</body>`; kiểm 67/67.
- **Khối 4 tab 2 thêm dòng thông số và dòng xác nhận** như kiểu lưới /m/ thật (`m.css` luoi, `_fresh_line`): thẻ lưới có
  icon giường / tắm / diện tích, khu, «✓ Xác nhận hôm nay / hôm qua / N ngày trước», giá; thẻ Căn nổi bật có thông số icon +
  «Xác nhận 2 ngày trước». Thêm icon `bed`, `bath`, `area`.
- **Khối 4 tab 1 lưới Quản lý căn thêm dòng thông số + xác nhận (bạn 14/12):** icon giường / tắm / diện tích, khu đầy đủ,
  «✓ Xác nhận hôm nay / hôm qua / 3 ngày trước»; căn Đã thuê không có dòng xác nhận (chỉ căn trống mới được hỏi), giá dồn đáy thẻ
  cho hai thẻ cùng hàng thẳng nhau. Ba tab cao 1025px ở 390 (từ 948). Bản một tệp kiểm 67/67 ảnh.
- **Khối 4 tab 1 bỏ trùng với tab 2 (bạn 14/12):** lưới «Quản lý căn» giống lưới trang /m/ nên đổi sang đúng màn Quản lý căn
  thật trong mini app (kiểu dòng `chat` mặc định, ảnh `listings.webp`): chip Tất cả 22 / Còn trống 14 / Sắp trống 3 / Đã thuê 5,
  3 dòng ảnh 72px có chấm trạng thái, tên, icon thông số, đường + khu, tiện ích (Hồ bơi / Gym / Thang máy / Sân vườn),
  cột phải giá, số ngày, «Trống ngay» / «Trống 20/12» / «Đã thuê». Tab 2 giữ lưới (góc nhìn của khách). Thêm icon `pool`, `gym`,
  `lift`. Chú thích tab 1 đổi. Ba tab cao 943px ở 390.
- **Khối 4 tab 1 (bạn 14/12):** thêm dòng tiêu đề «Tạo bài đăng đa ngôn ngữ từ thông tin chi tiết» (icon globe, cùng kiểu dòng
  «Hiển thị thông tin cá nhân chuyên nghiệp trên ảnh») ngay trên hàng «Bài đăng VI EN KR CN RU»; vạch ngăn dời lên trên dòng này.
- **Khối 4 tab 1 (bạn 14/12):** vạch ngăn dưới khung xem trước bài đăng + dòng tiêu đề «Quản lý danh mục cho thuê chuyên nghiệp»
  (icon list, cùng kiểu hai dòng tiêu đề kia) thay tiêu đề nhỏ «Quản lý căn · Cập nhật trạng thái 1 chạm». Ba tab cao 988px ở 390.
- **Khối 4 dòng tiêu đề cho tab 2 và tab 3 (bạn 14/12)**, cùng kiểu tab 1 (icon màu đất sét + chữ nhỏ, từ khối thứ hai có vạch ngăn):
  tab 2 «Một link gom mọi căn bạn đang cho thuê» trên khung cuộn; tab 3 «Gợi ý việc nên làm mỗi tuần cho từng căn», «Mặt bằng giá
  thực tế theo khu vực» (phải: Sơn Trà · 2PN), «Theo dõi hiệu quả từng căn» (3PN Sông Hàn · 30 ngày), «Biết căn nào được khách quan
  tâm nhất» (30 ngày) thay các nhãn cũ. Mọi dòng một hàng ở 375. Chiều cao không đổi (988px ở 390).
- **Khối 4 tab 2 (bạn 14/12):** bỏ thanh địa chỉ `truenest.vn/m/hai-yen` đầu khung (khung bắt đầu từ ảnh bìa); nút lưu trên ảnh
  đổi từ trái tim sang bookmark như trang thật (Khanh 12/12, `share._BM_PATH`), thêm icon `bmark`.
- **Khối 4 tab 2 (bạn 14/12):** dòng tiêu đề đổi thành «Chuyên nghiệp hoá hình ảnh và danh mục của bạn».
- **Khối 4 cân lại độ dài (bạn 14/12):** đo tự nhiên ở 390 trước khi sửa: tab 1 988, tab 2 536 (khung tối thiểu), tab 3 918.
  Tab 3 «Theo dõi hiệu quả từng căn»: 3 thanh nguồn lượt xem + dòng gợi ý thay bằng «Từng khách · 2 / 5 khách đã mở link»
  (theo màn Hiệu quả của căn thật): Anh Tuấn gửi 12/12 · xem 9 lần · qua Zalo «Đã liên hệ», Ms. Kim gửi 13/12 · xem 4 lần ·
  qua Facebook «Chưa liên hệ». Tab 1 Quản lý danh mục còn 2 dòng (bỏ căn Đã thuê; chip vẫn có «Đã thuê»). Tab 3 «Biết căn nào
  được khách quan tâm nhất» còn 2 dòng để bằng tab 1. Sau sửa: tab 1 888, tab 3 ~880, khối 4 cao 888px ở 390 (từ 988).
- **Khối 4 (bạn 15/12):** tab 3 đổi tên «Thống kê & Tin thị trường»; bỏ dòng chú thích `.tcap` dưới cả 3 tab (`TOOL_CAP` vẫn giữ
  trong `build_dg.py` để khôi phục). Ba tab cao 825px ở 390 (từ 888), tab vẫn một hàng 2 dòng chữ.
- **Khối 4 mỗi tab cao đúng nội dung (bạn 15/12, ảnh iPhone):** ba tab chồng một ô lưới nên cao bằng tab dài nhất; tab 3 dàn
  `space-between` làm khoảng cách giữa khối không đều và đáy hở lớn. Giờ tab đang mở nằm trong luồng, tab ẩn `position:absolute`
  đè lên (vẫn mờ chéo); bỏ `1fr` / `space-between`. Khung cuộn tab 2 cao 740px. Ở 390: tab 1 811, tab 2 769, tab 3 803px;
  nội dung dưới khối dịch tối đa ~40px khi đổi tab. Đo 375 / 390 / 402 tối / 430 / 1440: hở dưới nội dung 0, không tràn.
- **Khối 4 tab 3 (bạn 15/12):** đổi tên «Thống kê & Thị trường»; bỏ vạch giữa từng dòng trong «Từng khách» và «Biết căn nào được
  khách quan tâm nhất» (chỉ còn vạch ngăn giữa các khối). Tab 3 cao 783px ở 390.
- **Khối 4 tab 1 (bạn 15/12):** bỏ vạch giữa các dòng căn trong «Quản lý danh mục», dòng tách bằng khoảng trắng. Tab 1 cao 802px ở 390.
- **Khối 4 thanh tab dính + vùng minh hoạ có nền chìm (bạn 15/12):** thanh tab `sticky` ngay dưới `header.top` (JS đo chiều cao
  header vào `--toph`, 57px; trước dùng giá trị đoán 58px), nền `--bg` 80 % + `backdrop-filter: blur(12px)`, vạch dưới mực 8 %
  (`color-mix`, tự hợp sáng/tối thay rgba cứng). Bấm tab mà đầu vùng nội dung đã trôi dưới thanh tab thì cuộn mượt về ngay dưới
  thanh (12px); chưa tới thì không cuộn. Toàn bộ phần minh hoạ bọc trong `.tshow`: nền mực 4 % trộn nền trang, bo 20, đệm 16
  (≤420px tràn thêm 8px mỗi bên để nội dung không hẹp), viền mực 6 %, nhãn «Giao diện trong app» 11px màu `--ink-3` góc trên phải.
  Nội dung, dữ liệu mẫu, bố cục 3 tab giữ nguyên. Đo 375 / 390 / 402 tối / 430 / 1440 tối: thanh tab dính top 57 = đáy header,
  sau khi bấm tab vùng minh hoạ bắt đầu 12px dưới thanh, không tràn, không lỗi; bản một tệp 64/64 ảnh.
- **Khối 4 (bạn 15/12):** bỏ nhãn «Giao diện trong app» (khung giữ đệm đều 16px). Cân lại ba tab: ở 375 hai dòng tiêu đề tab 3
  và dòng Ms. Kim xuống hàng (tab 3 cao hơn 54px) → ≤384px ẩn «· 30 ngày» (`.tmo`), bỏ chữ «qua» trước kênh; ở 1440 ảnh tab 1
  cao 248px (tab 1 hơn 68px) → `.tph` tối đa 200px; khung cuộn tab 2 cao 758px (738px ở ≤384px vì tiêu đề tab 2 xuống hàng).
  Sau sửa (tab 1 / 2 / 3): 375 786/787/783, 390 794/787/783, 402 801/787/783, 430 787/787/783, 1440 787/787/766.
- **Khối 4 tab 3 (bạn 15/12):** icon dòng «Gợi ý việc nên làm mỗi tuần cho từng căn» đổi từ tia sáng (`spark`) sang dấu tích trong vòng tròn (`check`).
- 15/12: H — khối trước Bảng giá đổi thành «Chi tiết đắt giá khác» (`all_h(H_EXTRA)` trong `sections.py`): 3 nhóm accordion kẻ mảnh, mặc định đóng, mỗi nhóm 4 tiện ích chưa nêu ở Khối 2 và 4; chú thích đáy «Gói Premium 299.000 đ / tháng · Dùng thử miễn phí 14 ngày». Dòng @bot không gắn nhãn (bạn 15/12); chú thích giá theo Bảng giá 299.000 đ. Các phương án khác giữ `all_list` cũ.
- 15/12: H «Chi tiết đắt giá khác» — mỗi dòng một icon nét theo nội dung (photo, group, sliders, note / lock, at, tpl, repeat / bell, cal, cols, sun), màu ink-2 thay dấu tick.
- 15/12: H nửa dưới — bỏ thẻ «Ember · Sắp ra mắt» trước Bảng giá; thẻ Miễn phí «danh mục căn» thay «rổ hàng»; Premium 6 dòng theo tính năng thật (bỏ tìm bằng câu nói thường, 30 tin/giờ), giá giữ 299.000 đ theo quyết định trước; FAQ bỏ link «Xem tất cả» (chưa có trang riêng, cả nhánh người thuê), thêm câu máy tính/iPad (5 câu); CTA cuối «Danh mục căn, hồ sơ khách…».
- 15/12: H CTA cuối — đổi phông hai vế: «Bạn đang tìm thuê nhà?» dùng JetBrains Mono, «Khám phá Ember →» dùng Be Vietnam Pro (cả CTA nhánh người thuê).
- 15/12: H đầu trang — link «Bạn đang tìm thuê nhà? Khám phá Ember →» (và «Bạn là môi giới?» nhánh người thuê) đổi phông giống CTA cuối: câu hỏi mono, vế «Khám phá» Be Vietnam Pro.
- 15/12: H nửa dưới rút gọn — «Tiện ích khác» (3 nhóm mới, câu ngắn), Bảng giá Premium 149.000 đ, mô tả và gạch đầu dòng ngắn, chú thích gộp phí 25% + trả trước 30 ngày (bỏ link «Xem chi tiết» chưa có trang); FAQ 5 câu ngắn; CTA cuối «Tin cho thuê, danh sách khách và lịch đi xem…».
- 15/12: H «Tiện ích khác» — tiêu đề «Thêm nhiều tính năng nhỏ mà tiện.», dòng phụ «Gom theo từng đầu việc hằng ngày của môi giới.», bỏ chú thích giá dưới accordion (đã có ở Bảng giá). Giá 149.000 đ khớp db/settings.py PREMIUM_PRICE_VND.
- 15/12: H Bảng giá gộp 1 bảng 2 tab (Miễn phí / Premium, mặc định Miễn phí): thanh chọn dạng viên thuốc, hai gói xếp chồng cùng ô lưới nên bảng không đổi cao khi đổi tab; phím mũi tên đổi tab; rộng tối đa 560px.
- 15/12: H sửa 5 chỗ sai so với code — làm mới tin 14 ngày (today.REFRESH_AFTER_DAYS), «thiếu giá, thiếu ảnh» (diện tích không bắt buộc), @bot (còn Sắp có) → đổi trạng thái một chạm, gia hạn hợp đồng (không có) → nhắc ghi giao dịch khi đã cọc; Premium «có báo cáo lượt xem trang» (biết khách mở link là gói Miễn phí).
- 15/12: H «Tiện ích khác» — bỏ dòng ảnh rời Zalo (nhóm 1 còn 3); dòng nhóm Telegram «bot tự nhận tin và xử lý — không cần nhắn riêng»; liên môi giới «bảo mật thông tin khách»; nhóm 3 đổi tên «Nhắc việc & Cá nhân hoá», dòng «Giao diện đa nền tảng: điện thoại, iPad, máy tính».
- 15/12: H nhóm 1 «Nhận & Bổ sung thông tin»; dòng nhóm Telegram «…không cần chuyển tiếp từng tin» (bot vẫn hỏi phần thiếu trong chat riêng).
- 15/12: H «Vì sao môi giới chọn Daisy» thêm mục 03 «Hệ thống quản lý chuyên nghiệp» (icon list, nền đỏ nhấn); 6 thẻ, chấm chỉ báo 6; máy tính xếp 3 cột × 2 hàng khi có 6 thẻ (nhánh người thuê 5 thẻ giữ 5 cột).
- 15/12: H «Vì sao…»: bỏ «thay cho sổ tay, album ảnh rời rạc»; thẻ 05 «…mà vẫn bảo mật thông tin khách».
- 15/12: H thẻ 04 «…cá nhân hoá theo ngôn ngữ của khách».
- 15/12: H thẻ 04 đổi tiêu đề «Xây dựng thương hiệu cá nhân».
- 15/12: H bỏ trùng giữa «Vì sao…» và khối dưới — thẻ 02 «Danh mục luôn sạch, tin luôn mới» (căn trùng, điểm 0–100, tạm ẩn tin quá hạn; icon spark), thẻ 03 mô tả trang Hôm nay + ≤ 2 chạm, thẻ 04 mô tả gộp ảnh/bài/trang mang tên bạn; FAQ câu 1 thành «Daisy đọc tin sai thì sao?»; Tiện ích khác thay dòng liên môi giới bằng nhắc theo dõi khách, dòng làm mới 14 ngày bằng hộp «Cần xem».
- 15/12: H bỏ trùng Bộ công cụ ↔ Tiện ích khác — dòng đổi trạng thái thành «Tìm căn tương tự cho khách chưa rõ nhu cầu», thẻ 02 bỏ «chỉ ra mục còn thiếu», mẫu tin «chọn là dùng», mô tả đầu Bộ công cụ bỏ «lọc tin trùng» (không tab nào thể hiện).
- 15/12: H nhánh người thuê làm giống nhánh môi giới — đầu trang (nút bot + «Xem demo tương tác» + link «Bạn là môi giới? Khám phá Daisy →»); thứ tự Trải nghiệm thử → Vì sao → Bộ công cụ Ember 3 tab (`R_TOOLS`, `_rtool_mock`: Nhu cầu & Đề xuất / So sánh & Đi xem / Sau buổi xem, chữ theo renter_text.py) thay khối «Tính năng · Ember» (h_demo để lại dạng chú thích) → Tiện ích khác accordion icon (`H_EXTRA_KH`) → Quyền riêng tư (bỏ link chính sách chưa có trang) → FAQ 5 câu ngắn → CTA. `h_tools` và `all_h` nhận tham số.
- 15/12: H Bộ công cụ Ember dựng lại theo màn thật (pages-r3-*.js, pages-schedule3.js, renter_text.py, ảnh r-*.webp): thẻ nhu cầu «≤ 15 triệu / tháng · Đang mở · Còn 3 lượt sửa»; đề xuất có hạng #, «Khớp x/5», nút Bỏ qua/Lưu (bỏ khoảng cách không có trong app); so sánh có ô Rẻ nhất/Hợp nhất, ô tốt tô xanh có dấu ✓; chọn giờ theo buổi Sáng 9–11h/Chiều 13–16h, «Cả buổi x/y»; nhắc tối «Ngày mai (…) bạn có 2 buổi xem» + «Xem cả 7»; phản hồi 4 ô Ưng/Không ưng/Có thể chốt/Không xem được + Điểm cộng; chấm môi giới 1★–5★ + nhãn; căn đã ưng «Lưu tới …».
- 15/12: thêm «Quảng cáo căn tới khách đang chờ, 5.000 đ/căn, chỉ trừ khi khách mở xem» (nhãn Sắp có) vào Tiện ích khác › Giữ khách & Tìm căn, và một câu ở ghi chú bảng giá. Theo code: SPONSOR_ENABLED mặc định tắt, SPONSOR_PRICE_VND 5.000, giữ 1 credit và chỉ trừ khi khách mở xem (sponsor_text SC2/SC6); khách phải đồng ý nhận căn quảng cáo, tối đa 3 căn/yêu cầu.
- 15/12: áp nội dung đã duyệt (`noi-dung-duyet-2026-12-15.md`, 22 mục A01–A11, B01–B10, C01) vào H, giữ nguyên CSS/JS/ảnh (đã so: giống hệt). Thêm khối A04 ngay sau Hero bằng thẻ .priv có sẵn. Câu hỏi bổ sung A10.7/B09.7 nối tiếp trong cùng danh sách Hỏi đáp. Bỏ nhãn trạng thái quảng bá. Bản tiếng Anh: `noi-dung-duyet-2026-12-15-en.md` (H chưa có bản tiếng Anh nên chưa gắn vào trang). Lỗi bố cục do chữ mới, chưa sửa, chờ duyệt: hàng tab giai đoạn tràn ngang ≤ 390px; nút đầu trang tràn ở 320px.
- 15/12 (bạn chọn qua popup): tab giai đoạn đang chọn co lại và cho tên xuống 2 dòng (text-wrap:balance) thay vì tràn ngang; màn ≤ 340px thu gọn khoảng cách và chữ công tắc Môi giới/Người thuê để nút đầu trang vừa. Đã đo: hết tràn ngang ở 320–430px, chữ duyệt vẫn đủ 232/232.
- 16/12: icon robot trước mọi chữ Daisy/Ember của landing H (hàm botify trong sections.py, bỏ qua màn app minh họa .tgw/.tmk, không nhân đôi khi chạy lại); nút đầu trang chỉ hiện icon từ 401px để không tràn ở 320–360px.
- 16/12: hero điện thoại ảnh to hơn (210→236px), máy giữa chồng lên hai máy bên; đổi giai đoạn 1·2·3 trượt + mờ theo hướng bấm (0,5s, tắt khi giảm chuyển động); thêm ý «Chấm điểm chất lượng từng tin đăng…» vào Tiếp nhận & Hoàn thiện tin đăng (code: schema.quality_score + gợi ý +điểm); rà khoảng trống: Bộ công cụ→Tiện ích và A04→demo về đúng nhịp 52/96px; sửa icon robot làm tách cột trong câu hỏi FAQ và bước giai đoạn (bọc span).
- 16/12: bỏ icon robot đứng trước chữ «Chat» ở nút chính hero môi giới (giữ icon trước «Daisy»).
- 16/12: thanh đầu trang bớt chật. Logo không còn bị bóp thành chấm ở 360px; 3 liên kết chỉ hiện từ 1024px (trước bị xuống 2 dòng ở 768px), không xuống dòng, khoảng cách 22px; điện thoại bỏ khoảng đệm thừa, 320px thu lề 14px. Đo vừa khung 320–1440 cả hai nhánh; ảnh `hdr-sau-2026-12-16.png`.
- 16/12: hero chừa thêm 24px dưới máy điện thoại (nền không còn cắt sát đáy mock: điện thoại 54px, máy tính ≥38px). Dòng chấm điểm tin bỏ «để tăng điểm».
- 16/12: bỏ icon robot ở nút «Nhận thông báo ra mắt» (hero nhánh khách). Ảnh 4 phương án nút đổi vai trò ở header (A hiện tại, B một nút «vai trò kia ⇄», C ẩn nút chính ≤360px, D chuyển xuống đầu hero) trong `header-doi-vai-tro-phuong-an-2026-12-16.png`, chờ bạn chọn.
- 16/12: nút đổi vai trò theo phương án B. Từ 400px trở xuống chỉ hiện vai trò kia thành một nút viền «Người thuê ⇄» / «Môi giới ⇄»; từ 401px giữ công tắc 2 nút. Ở 320px nút chính cách mép phải 14–20px. Ảnh `hdr-doi-vai-tro-b-2026-12-16.png`.
- 16/12: nút đổi vai trò bỏ viền pill (bạn: 2 pill cạnh nhau không đẹp). Ở màn dưới 768px là chữ «Người thuê ⇄» / «Môi giới ⇄» màu chữ phụ, vùng chạm cao 44px; header chỉ còn một pill là nút chính. Từ 768px giữ công tắc 2 nút.
- 16/12: icon robot trong nút nằm cao hơn đáy chữ vì `.btn svg{20px}` của base.css ghi đè cỡ .95em; nay `.btn .bi` giữ .95em, đáy icon ngang đáy chữ như trong đoạn văn. Nút «Tiếp theo» của demo: span chữ bên trong bị `display:flex` kéo icon lệch, nay là block.
- 16/12: dòng tiện ích đổi thành «Gợi ý thông tin cần bổ sung cho từng tin đăng.» (bỏ «thang điểm 100», tránh trùng thẻ «Danh mục chính xác»).
- 16/12: ảnh 6 phương án nút đổi vai trò trên điện thoại (A hiện tại, B nhãn + menu, C nút tròn icon, D công tắc 2 icon, E câu hỏi 2 dòng, F dải dưới header) trong `doi-vai-tro-6-phuong-an-2026-12-16.png`; chỉ là ảnh, chưa đổi trang.
- 16/12: **bản tiếng Anh** cho landing H. Nút «EN»/«VI» ở header đổi ngôn ngữ ngay tại chỗ, nhớ lựa chọn; `?lang=en` mở thẳng tiếng Anh. Demo (hội thoại .tgw, màn app .tmk, máy hero .wall) giữ tiếng Việt; tiêu đề tính năng trong khung công cụ (.tmh) và chú thích dưới demo được dịch. Bản dịch ở `en_map.txt` (22 mục đã duyệt lấy từ `noi-dung-duyet-2026-12-15-en.md`, phần còn lại dịch mới), gắn bằng `en.py` (data-en / data-en-a). Chân trang EN thêm câu «Demos are shown in Vietnamese.». Lệnh build mới: `python3 build_dg.py && python3 sections.py && python3 en.py && python3 mot_tep.py`.
- 16/12: **demo cũng sang tiếng Anh** (bạn: «À demo làm luôn tiếng anh»). Chữ trong hội thoại Daisy/Ember và màn app dựng HTML (.tgw/.tmk) đổi theo `demo_en.txt` (262 câu; 83 câu lấy từ `core.bot_text_en.to_en()`, còn lại dịch tay); tin gốc của chủ nhà (Zalo) và bài Facebook giữ tiếng Việt, tên địa danh giữ nguyên. Lời lật máy (TOV/TOE) và nút Tự chạy đi qua `window.TNL`.
  Ảnh màn app có bản tiếng Anh trong `shared/img/en/` (cùng tên): `en.py` gắn `data-en-src`, nút EN/VI đổi `src` (bản một tệp dùng `data-en-k` vào `window.TNI`).
  - Môi giới (hero + giai đoạn 2): chụp lại trên webapp dev bằng chính DB demo đã chụp ảnh tiếng Việt (snapshot `demo-backup-1312`/`demo-sim`/`demo-final`, giờ giả libfaketime + `page.clock`), mini app đặt `localStorage tn3.lang=en`, trang /m/ dùng `?lang=en`; cắt giống ảnh cũ (h2-* lấy 1641 dòng đầu, h2-deal bỏ 47 dòng đầu). Bản tiếng Việt chụp lại khớp ảnh cũ 0,97–1,0 (tương quan điểm ảnh).
  - Người thuê (r-*): chạy lại `ui/mock-landing-2026-11-29/v8/real_kh.py` (đã có sẵn chụp vi + en), lấy `kh-*-en.jpg`; `r-list` lấy `sl-list-en` của landing đang chạy. Ảnh ra của bộ chụp không commit (trả `v8/shots_kh` về như cũ).
  - Còn tiếng Việt: tên toà nhà (Sông Hàn Residence), tên đường, địa danh, tên người; tin gốc chủ nhà gửi qua Zalo; ảnh giới thiệu bot (bot/daisy-intro) là ảnh hồ sơ bot.
  - Bạn hỏi lại «Bài Facebook… Tên căn thì mắc gì tiếng Việt?»: bản EN của khung «Tạo bài đăng 5 ngôn ngữ» chọn ô EN và bài xem trước tiếng Anh (theo mẫu bài tiếng Anh của app); ảnh màn Bài đăng (`en/app/post.webp`) chụp lại sau khi chọn English (bài tiếng Anh đã có sẵn trong DB demo, app tạo bằng mẫu). Viết tắt trong màn app dựng HTML (3PN, 2WC, 28tr, 16,5tr, «20 tr»…) trước bị bộ lọc tên riêng bỏ sót, nay đổi sang 3BR, 2BA, 28M, 16.5M, 20M; «Broker · Đà Nẵng» → «Broker · Da Nang».
  - `r-list` bản EN chụp lại (bạn hỏi lại «môi giới tự đặt»): tiêu đề «Căn gợi ý cho Emma Wilson» là do `scripts/dev/seed_demo.py` đặt cứng, không phải môi giới. App thật (`db/send_rules.py`) đặt «Căn cho {tên}» và trang /s/ dịch thành «Homes for {tên}» (`share_text` khoá `homes_for`). Chụp trên DB seed_demo mới, đổi tiêu đề trang K01 về đúng dạng app thật, `/s/<token>?lang=en`, 540×1135 như ảnh cũ (`ui/mock-landhero-2026-12-10/shoot_s_list.py` bản Linux). Ảnh landing thật `sl-list-en` cũng mang lỗi dữ liệu này.
  - Chú thích cuối trang bản EN bỏ câu «Demos are shown in Vietnamese.».
