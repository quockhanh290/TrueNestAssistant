# Bảng câu chữ trang kho `/m/<tên>` + màn 05 + Cài đặt (03/12/2026) — CHỜ DUYỆT

Bảng này gồm mọi câu khách hoặc môi giới sẽ thấy trên các màn 01–08 của mẫu vòng 3, cộng các trạng thái mẫu chưa vẽ: rỗng, lỗi, 404 và hết premium.
- **MỚI** = câu mẫu chưa vẽ, đề xuất theo giọng bảng duyệt `docs/spec/approve-copy-luot1-2026-12-03.md` (nhánh có commit `02893da4`): câu ngắn, không chấm than, môi giới xưng `{you}`, khách xưng «bạn».
- Không đưa vào bảng các chữ chú thích của mẫu. Ví dụ ở màn 08: «Khi dán link /m/minh-anh», «Trong tin nhắn (kiểu Zalo)», và tin nhắn giả trong bong bóng chat.
- Câu do môi giới tự viết (giới thiệu, tên nhóm căn, dòng mô tả khi dán link) không dịch tự động. Trang hiện đúng chữ môi giới viết.
- Tên kênh (Zalo, Telegram, WhatsApp) và tên khu (Sơn Trà, Hải Châu…) giữ nguyên ở mọi tiếng.
- Bản ko/zh/ru cho phía khách làm sau khi duyệt vi + en, giống cách làm của lượt 1.

**Biến:**

| Biến | Nghĩa |
|---|---|
| `{broker}` | tên môi giới |
| `{city}` | thành phố |
| `{n}`, `{k}` | số |
| `{you}` | cách xưng hô môi giới đã chọn |
| `{slug}` | tên trang `/m/` |
| `{suggest}` | tên gợi ý thay thế |
| `{date}` | ngày theo giờ Việt Nam |
| `{price}` | giá theo kiểu bản địa (SLANG2: «15tr», en «15M ₫») |

## A. Trang kho (màn 01, 02, 03b–03d), khách thấy

| Mã | Màn | vi | en | Ghi chú |
|---|---|---|---|---|
| K1 | 01–03d, 07 | `VI` (nút chọn ngôn ngữ) | `EN` | Mở danh sách VI/EN/한/中/RU. Tên cho trình đọc màn hình: `Ngôn ngữ` / `Language`. |
| K2 | 01–03d | `Môi giới · {city} · {n} căn` | `Agent · {city} · {n} homes` | Dòng phụ dưới tên. |
| K3 | 01–03d | `Đã xác minh` | `Verified` | Vế đầu của dòng tin cậy. Ẩn khi môi giới chưa xác minh số. |
| K4 | 01–03d | `{n} căn đã cho thuê` | `{n} homes rented` | Vế sau. Chỉ đếm deal có nguồn TrueNest, bằng 0 thì ẩn. Có cả hai vế thì nối bằng ` · `. |
| K5 | 01–03d | `Gọi` | `Call` | Nút liên hệ. Các nút còn lại mang tên kênh. |
| K6 | 01–03d, 07 | `Danh sách` | `List` | Tab. |
| K7 | 01–03d, 07 | `Bản đồ theo khu` | `Map by area` | Tab. |
| K8 | 01–03d | `Tìm theo tên, khu vực…` | `Search by name or area…` | Chữ mờ trong ô tìm. |
| K9 | 01–03d | `Lọc` | `Filter` | Tên cho trình đọc màn hình của nút lọc. |
| K10 | 01–03d | `Tất cả` | `All` | Chip đầu; chip sau là tên khu kèm số căn. |
| K11 | 01–03d | `Căn nổi bật` | `Featured` | Tên nhóm mặc định. Tên nhóm khác do môi giới đặt («Gần biển», «Dưới 10tr»). |
| K12 | 01–03d | `Còn trống` | `Available` | Tình trạng trên dòng căn. Dùng lại nhãn của Quản lý căn v3. |
| K13 | 01–03d | `Sắp trống` | `Available soon` | Như trên. |
| K14 | 01–03d | `{n}PN` · `Studio` · `{n}WC` · `{n} m²` | `{n}BR` · `Studio` · `{n} bath` · `{n} m²` | Hàng thông số của dòng căn. |
| K15 | 01–03d, 07 | `Chưa ưng căn nào? Gửi nhu cầu` | `Nothing fits? Send your needs` | Nút cuối trang. Mở bước nhập nhu cầu (như màn 05). |
| K16 | 01–03d | `Xem thêm {n} căn` | `Show {n} more` | **MỚI.** Khi nhóm dài hơn số dòng hiện sẵn. |
| K17 | 01–03d | `{broker} chưa có căn nào đang cho thuê. Nhắn môi giới để hỏi thêm.` | `{broker} has no homes for rent right now. Message the agent to ask.` | **MỚI.** Kho 0 căn. Vẫn hiện đầu trang và nút liên hệ. |
| K18 | 01–03d | `Không có căn hợp. Thử bỏ bớt bộ lọc.` | `No homes match. Try removing a filter.` | **MỚI.** Có tìm hoặc lọc nhưng không ra căn nào. |
| K19 | 01–03d, 07 | `Chưa tải được trang. Kiểm tra mạng rồi thử lại.` | `Couldn't load the page. Check your connection and try again.` | **MỚI.** Lỗi mạng. |
| K20 | 01–03d, 07 | `Thử lại` | `Try again` | **MỚI.** Nút đi kèm K19. |

## B. Bản đồ theo khu (màn 07), khách thấy

| Mã | Màn | vi | en | Ghi chú |
|---|---|---|---|---|
| M1 | 07 | `{n} căn ở {k} khu` | `{n} homes in {k} areas` | Dòng phụ ở đầu trang gọn. |
| M2 | 07 | `Mỗi vòng là một khu, không phải vị trí căn. Chạm vào khu để xem căn.` | `Each circle is an area, not a home's location. Tap an area to see its homes.` | Dưới bản đồ. |
| M3 | 07 | `Vị trí theo khu, không ghi số nhà` | `Area only, no street number` | Dòng phụ của mỗi khu. |
| M4 | 07 | `{n} căn` | `{n} homes` | Cột phải của dòng khu. |
| M5 | 07 | `Chưa tải được bản đồ. Xem danh sách khu bên dưới.` | `The map didn't load. See the list of areas below.` | **MỚI.** Ảnh Google Static lỗi; danh sách khu vẫn hiện. |

## C. Thẻ link khi dán (màn 08), người nhận link thấy

| Mã | Màn | vi | en | Ghi chú |
|---|---|---|---|---|
| O1 | 08 | `{broker} · {n} căn cho thuê ở {city}` | `{broker} · {n} homes for rent in {city}` | `og:title`. |
| O2 | 08 | `{loại} ở {khu} từ {price}/tháng. Xem ảnh, giá và đặt lịch xem.` | `{type} in {area} from {price}/month. See photos, prices and book a viewing.` | `og:description` tự sinh khi môi giới chưa tự viết. `{loại}`/`{khu}` lấy loại và khu có nhiều căn nhất. |
| O3 | 08 | `TrueNest` | `TrueNest` | **MỚI.** `og:title` của trang 404 (mục D), để link hết hạn không lộ tên môi giới. |

## D. Trang «không còn» (404 chung), khách thấy

Một trang dùng chung cho mọi trường hợp: tên sai, môi giới free, hết premium (Khanh chốt 03/12: ẩn ngay, tên vẫn giữ cho môi giới), trang tạm ẩn. Câu chữ không cho biết là trường hợp nào, để không ai dò được tên.

| Mã | Màn | vi | en | Ghi chú |
|---|---|---|---|---|
| N1 | 404 | `Trang này không còn` | `This page is no longer available` | **MỚI.** Tiêu đề. |
| N2 | 404 | `Link có thể đã đổi hoặc trang đang tạm ẩn. Hỏi lại môi giới đã gửi link cho bạn.` | `The link may have changed or the page is hidden. Ask the agent who sent it to you.` | **MỚI.** |
| N3 | 404 | `Tìm căn qua TrueNest` | `Find a home with TrueNest` | **MỚI.** Nút mở bot khách để nhập nhu cầu, giống bước sau «Chưa ưng». |

## E. Trang /s/ của môi giới free sau «Chưa ưng căn nào?» (màn 05), khách thấy

Câu ở màn này thuộc lượt 3/4 của đặc tả `s-page-fallback-flow`. Bảng duyệt lượt 1 chưa có các câu này; khi duyệt thì đối chiếu với bảng copy gốc của lượt 3/4.

| Mã | Màn | vi | en | Ghi chú |
|---|---|---|---|---|
| F1 | 05 | `3 căn tương tự` | `3 similar homes` | Tiêu đề. Ít hơn 3 căn thì ghi đúng số. |
| F2 | 05 | `Gần giá, khu và số phòng của các căn {broker} đã gửi bạn` | `Close in price, area and rooms to the homes {broker} sent you` | |
| F3 | 05 | `/ tháng` | `/ month` | Đuôi giá. Dùng lại câu của /s/ hiện có. |
| F4 | 05 | `Vẫn chưa ưng?` | `Still nothing?` | Tiêu đề khung nhập nhu cầu. |
| F5 | 05 | `Nhập nhu cầu trong Telegram, TrueNest gửi nhu cầu (không kèm tên và số của bạn) tới các môi giới có căn hợp.` | `Enter your needs in Telegram. TrueNest sends them, without your name or number, to agents with matching homes.` | |
| F6 | 05 | `Nhập nhu cầu trong Telegram` | `Enter your needs in Telegram` | Nút. |
| F7 | 05 | `Không dùng Telegram? Nhắn môi giới ở dưới để tìm thêm căn.` | `No Telegram? Message the agent below to find more homes.` | |
| F8 | 05 | `Môi giới tại {city}` | `Agent in {city}` | Thẻ môi giới. Dùng lại câu của /s/ hiện có. |
| F9 | 05 | `Chưa có căn tương tự. Nhập nhu cầu để các môi giới tìm giúp bạn.` | `No similar homes yet. Enter your needs and agents will look for you.` | **MỚI.** 0 căn tương tự. |

## F. Cài đặt › Trang kho của tôi (màn 06), môi giới thấy

| Mã | Màn | vi | en | Ghi chú |
|---|---|---|---|---|
| C1 | 06 | `Trang kho của tôi` | `My listings page` | Tiêu đề màn và tên dòng trong Cài đặt. |
| C2 | 06 | `Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.` | `Changes save right away. Clients see them when they reopen the page.` | |
| C3 | 06 | `{n} căn đang hiện · {k} căn ẩn` | `{n} shown · {k} hidden` | Ô xem trước. |
| C4 | 06 | `Xem như khách` | `View as client` | Nút. |
| C5 | 06 | `Chia sẻ link` | `Share link` | Nút. |
| C6 | 06 | `Hồ sơ` | `Profile` | Tên nhóm. |
| C7 | 06 | `Ảnh đại diện` | `Profile photo` | |
| C8 | 06 | `Ảnh người hoặc chữ cái đầu` | `Your photo or your initial` | Dòng phụ của C7. |
| C9 | 06 | `Chữ {x}` | `Initial {x}` | Giá trị của C7 khi chưa có ảnh. |
| C10 | 06 | `Ảnh bìa` | `Cover photo` | |
| C11 | 06 | `Bỏ trống thì không có ảnh bìa` | `Leave empty for no cover` | Khanh chốt: không có bìa thì trang tự về H1. |
| C12 | 06 | `Chưa có` | `None` | Giá trị của C10 khi trống. |
| C13 | 06 | `Giới thiệu` | `About` | Giá trị bên phải là `{n}/300`. |
| C14 | 06 | `Tên trang` | `Page name` | |
| C15 | 06 | `Xác minh số` | `Verify number` | ĐÃ DUYỆT 04/12 (thay «Xác minh số qua Telegram») |
| C16 | 06 | `Qua nút chia sẻ của Telegram` | `With Telegram's share button` | Dòng phụ của C15. ĐÃ DUYỆT 04/12 |
| C40 | 06 | `Theo username Telegram của {you}` | `Your Telegram username` | Dòng phụ «Tên trang». ĐÃ DUYỆT 04/12 |
| C41 | 06 | `{You} chưa có username Telegram nên link dùng tên tạm. Đặt username trong Telegram (Cài đặt › Tên người dùng) rồi mở lại màn này, link sẽ đổi theo.` | `You have no Telegram username, so the link uses a temporary name. Set one in Telegram (Settings › Username), then open this screen again and the link will follow it.` | Khi chưa có username (tên tạm = mã số). ĐÃ DUYỆT 04/12 |
| C17 | 06 | `Xong` | `Verified` | Giá trị của C15. **ĐÃ DUYỆT 04/12** (phương án A, thay «Đã xác minh» để cột phải vừa 1 dòng ở 360px). |
| C18 | 06 | `Chưa` | `Not yet` | Giá trị của C15; chạm vào thì bot gửi nút chia sẻ số. **ĐÃ DUYỆT 04/12** (phương án A, thay «Chưa xác minh» / "Not verified"). |
| C19 | 06 | `Hiển thị` | `Display` | Tên nhóm. |
| C20 | 06 | `Bộ màu` | `Color theme` | Dùng lại tên 4 bộ màu ở Cài đặt v3 (`Kem ấm`…). |
| C21 | 06 | `Kiểu danh sách căn` | `Listing layout` | |
| C22 | 06 | `Dòng` · `Dày` · `Lưới` · `Ảnh lớn` | `Rows` · `Compact` · `Grid` · `Large photos` | Bốn nút chọn. Đối chiếu nhãn đang dùng ở Cài đặt v3 trước khi chốt. |
| C23 | 06 | `Nhóm căn` | `Groups` | Giá trị bên phải là `{n} mục` / `{n} groups`. |
| C24 | 06 | `Căn ẩn khỏi trang` | `Hidden homes` | Giá trị bên phải là `{n} căn` / `{n} homes`. |
| C25 | 06 | `Cho Google tìm thấy trang` | `Show in Google search` | Công tắc, mặc định bật. |
| C26 | 06 | `Tắt thì chỉ người có link mới mở được` | `When off, only people with the link can open it` | Dòng phụ của C25. |
| C27 | 06 | `Khi dán link lên Zalo, Facebook` | `When the link is shared on Zalo, Facebook` | Tên nhóm. |
| C28 | 06 | `Ảnh xem trước` | `Preview image` | Giá trị mặc định là `Ảnh căn nổi bật` / `Featured home photo`. |
| C29 | 06 | `Dòng mô tả` | `Description` | Để trống thì dùng câu O2. |
| C30 | 06 | `Dòng «Đã xác minh · N căn đã cho thuê» do TrueNest tính, không sửa tay. Chỉ đếm căn chốt qua TrueNest; chưa có căn nào thì ẩn số.` | `The "Verified · N homes rented" line is set by TrueNest and can't be edited. Only homes closed through TrueNest count; with none, the number is hidden.` | Chú thích cuối màn. |
| C31 | 06 | `Đã chép link trang kho.` | `Page link copied.` | **MỚI.** Thông báo nhỏ sau C5 khi chép link. |
| C32 | 06 | `Chưa lưu được. Kiểm tra mạng rồi thử lại.` | `Couldn't save. Check your connection and try again.` | **MỚI.** Lỗi khi lưu một mục. |
| C33 | 06 | `Tên này đã có người dùng. Thử {suggest}.` | `This name is taken. Try {suggest}.` | **MỚI.** Lỗi ở C14. |
| C34 | 06 | `Tên chỉ gồm chữ thường không dấu, số và dấu gạch ngang, dài 3–30 ký tự.` | `Use 3–30 lowercase letters, numbers or hyphens.` | **MỚI.** Lỗi ở C14. |
| C35 | 06 | `{you} đổi tên được lần nữa sau {date}.` | `You can change the name again after {date}.` | **MỚI.** Luật một lần mỗi 30 ngày. |
| C36 | 06 | `Số Telegram khác số trong hồ sơ. Sửa số trong Hồ sơ rồi xác minh lại.` | `Your Telegram number differs from your profile. Update it in Profile, then verify again.` | **MỚI.** Lỗi khi xác minh. |
| C37 | 06 | `Trang kho riêng có ở gói Premium. Khách xem được mọi căn của {you} qua một link.` | `Your own listings page comes with Premium. Clients see all your homes from one link.` | **MỚI.** Môi giới free mở màn này. |
| C38 | 06 | `Xem gói Premium` | `See Premium` | **MỚI.** Nút đi kèm C37. |
| C39 | 06 | `Trang kho đang ẩn vì gói Premium đã hết. Tên {slug} vẫn giữ cho {you}.` | `Your page is hidden because Premium ended. The name {slug} is still yours.` | **MỚI.** Khanh chốt 03/12: hết premium thì ẩn ngay, tên vẫn giữ. Đi kèm nút C38. |

## Tổng

| Mục | Số câu | Câu MỚI |
|---|---|---|
| A. Trang kho | 20 | 5 |
| B. Bản đồ | 5 | 1 |
| C. Thẻ link | 3 | 1 |
| D. 404 chung | 3 | 3 |
| E. Màn 05 | 9 | 1 |
| F. Cài đặt | 39 | 10 |
| **Cộng** | **79** | **21** |
