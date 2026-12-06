# Bộ nhận diện khi chia sẻ link và khi mở bot — MẪU chờ Khanh duyệt (05/12/2026)

Dựng lại ảnh: `python ui/mock-brand-2026-12-05/build.py` → 16 ảnh trong `png/`, đúng cỡ thật.
Màu: bộ `cl` (kem ấm + cam đất sét) của `webapp/static/v3/tokens.css`. Phông: Be Vietnam Pro (chữ), Space Grotesk (giá, số), JetBrains Mono (nhãn nhỏ), lấy từ `webapp/static/v2/fonts/`. Ảnh căn trong mẫu là ảnh demo `data/demo/img/`, không phải căn thật.

## 1. Hiện trạng (đo 05/12/2026: đọc code + curl, chỉ GET, không đăng nhập)

### Link chia sẻ

| Link | og:title | og:description | og:image | twitter:card | favicon | Nhãn |
|---|---|---|---|---|---|---|
| truenest.vn (landing, Cloudflare) | không có | không có (cả `meta description` cũng không) | không có | không có | không có: `/favicon.ico` trả về chính trang landing (200, HTML) | đã xác minh (curl) |
| truenest.vn/TrueNest-hoi-dap | không có, chỉ `<title>` | không | không | không | không | đã xác minh (curl) |
| truenest.vn/TrueNest-dieu-khoan | không có, chỉ `<title>` | không | không | không | không | đã xác minh (curl) |
| `/gioi-thieu` (bản landing trong webapp) | “TrueNest · Kết nối môi giới và người thuê” | có | `/static/landing/og.jpg` 1200×630 (ảnh chụp đầu landing cũ, logo ô vuông cam) | `summary_large_image` | không | đã xác minh (curl staging) |
| `/s/<token>` trang căn gửi khách | tên căn (1 căn) hoặc tiêu đề trang (nhiều căn) | giá (chỉ khi 1 căn) | ảnh đầu tiên của căn, nguyên ảnh, chỉ khi có địa chỉ https công khai | `summary_large_image` khi có ảnh | không | đọc code; chưa curl được trang thật vì không có token |
| `/m/<slug>` trang môi giới | “Tên · N căn cho thuê ở …” | câu tự sinh theo khu nhiều căn nhất, hoặc câu MG tự viết | ảnh căn MG chọn → ảnh căn đầu → ảnh bìa | theo `/s/` | không | đọc code + test; trang 404 trên staging chỉ có `og:title` = “TrueNest” (curl) |
| `/kho` kho công khai | không có | không | không | không | không; trang để `noindex` | đã xác minh (curl staging) |
| link mở mini app `t.me/<bot>?startapp=…` | Telegram tự dựng từ hồ sơ bot: tên bot | mô tả ngắn của bot | **logo Telegram** (bot chưa có ảnh đại diện) | `summary` | — | đã xác minh (curl t.me) |
| app.truenest.vn (prod) | — | — | — | — | — | chưa kiểm: curl từ máy này không kết nối được (mã 000) |

Staging: `/favicon.ico` trả 404.

### Bot (đọc trang công khai t.me, không dùng token)

| Bot | Tên đang hiện | Mô tả ngắn | Ảnh đại diện | Ảnh giới thiệu |
|---|---|---|---|---|
| @truenest_assistant_stagingbot (MG staging) | Daisy · Trợ lý ảo TrueNest | đã đặt (“Em lo việc vặt cho môi giới…”) | **chưa có** | chưa kiểm được qua t.me (cần getMyDescription hoặc mở bot) |
| @truenest_sale_stagingbot (khách staging) | Ember · TrueNest Rental Assistant | đã đặt (tiếng Anh) | **chưa có** | như trên |
| @daisy_truenest_bot (MG thật) | Daisy@TrueNest | chưa đặt (Telegram hiện câu mặc định “You can contact…”) | **chưa có** | như trên |
| @ember_truenest_bot (khách thật) | Ember@TrueNest | chưa đặt | **chưa có** | như trên |
| bot ops | chưa biết tên: repo chỉ đọc token từ biến môi trường, không ghi tên | — | — | chưa kiểm |

Cách đo “chưa có ảnh đại diện”: trang t.me của bot có ảnh thì có khối `tgme_page_photo_image` và `og:image` trỏ về cdn telesco.pe (thử với @BotFather: có). Bốn bot trên đều không có khối đó, `og:image` là logo Telegram.

### Một chỗ lệch với đề bài
Đề bài nói landing có robot trước Daisy và **ngọn lửa trước Ember**. Đo landing đang chạy và mã nguồn v8: **cả hai tên đều dùng cùng biểu tượng robot** (51 chỗ trước Daisy, 47 chỗ trước Ember), không có ngọn lửa nào. Mẫu này đề xuất ngọn lửa cho Ember; nếu Khanh duyệt thì landing cũng phải đổi robot → lửa ở 47 chỗ đó (việc của đợt dựng lại landing).

## 2. Danh sách ảnh mẫu (`png/`)

| Số | Ảnh | Cỡ |
|---|---|---|
| 01 | Logo A — mái nhà ôm tổ có trứng | 1200×630 |
| 02 | Logo B — ngôi nhà đặc, đi tiếp từ ô vuông cam đang dùng | 1200×630 |
| 03 | Logo C — vòng tổ + quả trứng | 1200×630 |
| 04 | Ảnh đại diện Daisy: robot trắng trên nền cam đất sét | 640×640 |
| 05 | Ảnh đại diện Ember: ngọn lửa cam trên nền mực | 640×640 |
| 06 | Ảnh đại diện bot ops: khiên có dấu tích trên nền xám | 640×640 |
| 07 | Ảnh giới thiệu Daisy (/setdescriptionpic) | 640×360 |
| 08 | Ảnh giới thiệu Ember | 640×360 |
| 09 | og:image landing | 1200×630 |
| 10 | og:image trang căn `/s/` dựng từ ảnh căn + giá | 1200×630 |
| 11 | og:image trang môi giới `/m/` | 1200×630 |
| 12 | Ba ảnh đại diện trong danh sách chat Telegram, cỡ 54/40/28 px | 390×844 |
| 13 | Xem trước link landing trong Telegram | 390×844 |
| 14 | Xem trước link `/s/` trong Telegram | 390×844 |
| 15 | Xem trước link `/m/` trong Zalo | 390×844 |
| 16 | Chat trống với Daisy trước khi bấm Start | 390×844 |

Nhận xét đo được trên chính mẫu:
- Logo C và A ở cỡ lớn có thể đọc thành mặt người/người dưới mái; B ít nhầm nhất và gần logo đang dùng nhất.
- Ảnh 14: ở bề rộng bong bóng chat (~290 px) chữ nhỏ trong ảnh `/s/` tổng hợp **không đọc được**, chỉ đọc được giá; Telegram đã in tên + giá thành chữ ngay trên ảnh. Vì vậy có hai lựa chọn cho `/s/`: giữ nguyên ảnh căn như bây giờ (đơn giản, không phải dựng ảnh), hoặc ảnh căn + một nhãn giá lớn.
- Chữ trong ảnh giới thiệu, og:description landing và nhãn trong ảnh là **chữ mẫu, chưa duyệt**; tiếng Anh trong ảnh Ember lấy từ mô tả ngắn đã duyệt của Ember.

## 2b. Vòng 2 (05/12, sau ý Khanh)
Khanh đã quyết: `/s/` giữ ảnh căn như hiện tại (ảnh 10 và 14 không dùng nữa); chữ trong ảnh 07 và 09 đã duyệt nguyên văn; `/kho` dùng lại og của landing; ảnh ops tạm giữ. Khanh muốn xem thêm logo và thêm kiểu robot. Mỗi ảnh logo (cả A/B/C dựng lại) giờ có thêm cỡ 16 px, 32 px và ảnh tròn trong danh sách chat.

| Số | Ảnh | Nhận xét đo trên mẫu |
|---|---|---|
| 17 | Logo D: chữ T, giữa thanh ngang nhô thành mái | rõ ở 16 px; vẫn có thể đọc thành mũi tên lên |
| 18 | Logo E: chìa khoá, đầu chìa là ngôi nhà | ở 16 px mất răng chìa khoá |
| 19 | Logo F: khung cửa sổ vòm | ở 16 px còn thấy khung và chữ thập |
| 20 | Logo G: dấu ghim vị trí có ngôi nhà | dễ hiểu nhất; giống nhiều app bản đồ, bất động sản |
| 21 | Logo H: chỉ dùng chữ, ô nhỏ ghi “tn” | ở 16 px chữ tn sát mức đọc được |
| 22–25 | Robot Daisy: đầu tròn, mắt màn hình, khối đặc, nét đơn giản | 640×640 |
| 26–27 | Robot Ember: đầu tròn có ăng-ten lửa (nền mực), khối đặc mắt lửa (nền cam nhạt) | 640×640 |
| 28 | So sánh 8 ảnh đại diện (robot hiện tại, 4 robot Daisy mới, lửa, 2 robot Ember) trong danh sách chat ở 54/28/20 px | 390×844 |

## 2c. Vòng 3 (05/12, sau ý Khanh)
Khanh đã quyết: **Daisy dùng robot hiện tại của landing** → bản chính thức là ảnh **29** (640×640, nền cam, giống 04). Logo: «Tổ + nhà nhưng quả trứng ko đẹp» → 5 phương án tổ + nhà không trứng, không chấm tròn. Ember: thêm kiểu.

| Số | Ảnh | Nhận xét đo trên mẫu (ảnh 35, 41) |
|---|---|---|
| 30 | Logo I: nhà vẽ nét ngồi trong lòng tổ | đọc ra nhà trong tổ; ở 16 px chỗ chân nhà chạm vòng tổ hơi rối |
| 31 | Logo J: mái là các nét tổ đan chéo, thân nhà đặc có cửa | rõ ở mọi cỡ; nhìn giống túp lều/nhà tranh |
| 32 | Logo K: tổ ôm chân ngôi nhà đặc | khối đặc nên rõ nhất ở 16 px và ảnh tròn 20 px |
| 33 | Logo L: nhà ghép từ nét tổ cong | dễ đọc thành cái lều hay tam giác hơn là ngôi nhà |
| 34 | Logo M: mái nhà trên ba nét tổ xếp tầng | ở 16 px ba nét dính thành một khối |
| 35 | So sánh A (có trứng, để đối chiếu) với I–M: 112 / 32 / 16 px, ảnh tròn 54/28/20 px, nền tối | 1200×630 |
| 36–40 | Ember: lửa đặc đơn giản, lửa nét đôi, nhà có than hồng, robot họ Daisy có ăng-ten lửa, ngọn nến; đều nền mực + nét cam nhạt | 640×640 |
| 41 | Danh sách chat: Daisy đã chốt ở dòng đầu, dưới là 8 kiểu Ember (05, 26, 27, 36–40); cột phải đặt Daisy và Ember cạnh nhau ở 20 px | 390×844 |

Phân biệt Daisy và Ember ở 20 px chủ yếu nhờ màu nền: mọi kiểu Ember nền mực đều tách rõ khỏi Daisy nền cam. Riêng 27 (nền cam nhạt) sát màu Daisy. 39 (robot họ Daisy) ở 20 px chỉ khác Daisy ở màu nền.

## 2d. Vòng 4 (05/12)
Logo: Khanh «cho bạn tự quyết hướng»; điều phối chọn đi sâu vào K, cùng họ với robot Daisy (khối đặc, góc bo, cam đất sét). Ember: Khanh «Phải có kiểu là bot đó» → bắt buộc là robot, khác Daisy bằng hình.

| Số | Ảnh | Nhận xét đo trên mẫu |
|---|---|---|
| 42 | Ka: nhà đặc, cửa khoét, tổ một nét như cái bát | gọn, rõ ở 16 px |
| 43 | Kb: tổ hai nét đan, dày mỏng khác nhau | ở 16 px nét mảnh gần như mất, chỉ còn như Ka |
| 44 | Kc: mọi góc nhà bo tròn kiểu đầu robot Daisy | ở 32 px trở xuống gần như giống hệt Ka; khác biệt chỉ thấy ở cỡ lớn |
| 45 | Kd: khoảng rỗng trong nhà là chữ T | thấy chữ T ở 32 px trở lên; ở 16 px như cửa sổ |
| 46 | Ke: đơn sắc, cửa và khe là lỗ thủng thật | dùng được trên ảnh, xem 47 |
| 47 | Ke trên 4 nền ảnh (trắng, mực, cam) | trên ảnh rối (bếp) bản mực khó đọc: đặt lên ảnh nên kèm lớp tối hoặc chọn góc ảnh trơn |
| 48 | Logo + chữ TrueNest ngang (đầu landing), K và 5 biến thể, nền sáng và nền tối | 1200×630 |
| 49 | So sánh K gốc với Ka–Ke: 112 / 32 / 16 px, ảnh tròn 54/28/20 px, nền tối | 1200×630 |
| 50 | Ember bot: đầu tròn nét, mắt cười, đỉnh đầu là ngọn lửa | 640×640 |
| 51 | Ember bot: cả đầu là giọt lửa, mắt chấm | 640×640 |
| 52 | Ember bot: đầu vòm, mắt kính ngang, đỉnh lửa | 640×640 |
| 53 | Ember bot: khối tròn đặc, mắt hình ngọn lửa khoét rỗng, đỉnh lửa | 640×640 |
| 54 | Danh sách chat: Daisy đã chốt ở đầu; mỗi Ember 54/28/20 px nền mực, rồi Daisy và Ember **cùng nền cam** ở 20 px | 390×844 |
| 55 | Ảnh 54 chuyển xám (bỏ màu) | 390×844 |

Đo trên ảnh xám 55, phóng to cột 20 px cùng nền: 51 (giọt lửa) và 53 (khối tròn đặc) tách khỏi Daisy rõ nhất; 52 tách được nhờ dáng vòm; 50 gần Daisy nhất (cũng là đầu nét có ăng-ten) và dễ nhầm ở 20 px.

## 2e. Vòng 5 (05/12)
Khanh: «Ka nhưng phần cạnh dưới làm tròn thì sao?» (điều phối hiểu là đáy tổ bo tròn) và Ember «Ko đẹp, cùng phong cách với Daisy đi» (bỏ 50–53).

| Số | Ảnh | Nhận xét đo trên mẫu |
|---|---|---|
| 56 | Kf: Ka, đáy tổ bo tròn vừa (lòng bát) | ở 16 px gần như không khác Ka; khác thấy rõ từ 32 px |
| 57 | Kg: Ka, đáy tổ bo nhiều (gần chữ U) | khác Ka rõ ở 32 px và ảnh tròn 28 px; ở 16 px tổ thành vệt cong dày |
| 58 | So sánh Ka gốc, Kf, Kg: 112 / 64 / 32 / 16 px, ảnh tròn 54/28/20, nền tối | 1200×630 |
| 59 | Logo + chữ TrueNest ngang cho Ka, Kf, Kg, nền sáng và tối | 1200×630 |
| 60 | Ember y hệt robot Daisy, ăng-ten là ngọn lửa, nền mực nét cam nhạt | 640×640 |
| 61 | Ember y hệt robot Daisy, đầu ăng-ten là than hồng đặc có quầng, nền mực | 640×640 |
| 62 | Ember y hệt robot Daisy, ăng-ten lửa, nền kem nét cam (đảo màu so với Daisy) | 640×640 |
| 63 | Danh sách chat: Daisy + 3 Ember ở 54/28/20 px, kèm cột cùng nền cam | 390×844 |
| 64 | Ảnh 63 chuyển xám | 390×844 |

Đo độ sáng nền trên ảnh xám 64 (0 = đen, 255 = trắng): Daisy 106, Ember 60 và 61 là 20, Ember 62 là 233. Ở 20 px, ba Ember đều tách khỏi Daisy nhờ độ sáng nền, kể cả khi bỏ màu. Khi đặt cùng nền cam, chi tiết ăng-ten (lửa hay than hồng) ở 20 px gần như không thấy; đó là cái giá của việc cùng phong cách: hai bot chỉ còn phân biệt bằng nền.

## 2f. Vòng 6 (05/12)
Khanh: **Ember CHỐT 62** (robot Daisy, ăng-ten lửa, nền kem nét cam). Logo: «Thêm 1 vòng nữa theo hướng khác đi» (Ka, Kf, Kg chưa chốt). Hướng tôi chọn: TrueNest là trợ lý nói chuyện trong chat, nên logo gắn với chat và với hai robot, không còn nhà + tổ hình bát.

| Số | Ảnh | Nhận xét đo trên mẫu (ảnh 71) |
|---|---|---|
| 65 | **Ember chính thức** 640×640 (theo 62) | — |
| 66 | **Ảnh giới thiệu Ember** 640×360 theo 62, nền kem | chữ giữ như ảnh 08 cũ; ba nhãn «Homes that fit · Real photos · Book a viewing» chưa được duyệt nguyên văn |
| 67 | Na: bong bóng chat chứa ngôi nhà khoét rỗng | rõ ở 16 px; nói đúng «trợ lý trong chat» |
| 68 | Nb: ngôi nhà là con robot (ăng-ten, hai mắt khe như Daisy) | rõ ở 16 px; cố ý là gương mặt linh vật; ở cỡ lớn hơi giống tháp, tên lửa |
| 69 | Nc: tổ nhìn từ trên xuống, nhà nhỏ ở tâm | ở 16 px thành vòng rối, dễ đọc thành biểu tượng «đang tải» |
| 70 | Nd: ngôi nhà vẽ một nét, cửa vòm là chữ n | rõ ở mọi cỡ, nhẹ hơn họ K |
| 71 | So sánh Na–Nd cạnh Ka, Kg: 112 / 64 / 32 / 16 px, ảnh tròn 54/28/20, nền tối | 1200×630 |
| 72 | Logo + chữ TrueNest ngang cho Ka, Kg, Na–Nd, nền sáng và tối | 1200×630 |

og của `/s/`: đọc lại code, trang đã phát `og:title` (tên căn), `og:description` (giá, khi 1 căn), `og:image` (ảnh căn đầu, đường dẫn https công khai) và `twitter:card`. Đúng ý «giữ ảnh căn» nên chưa sửa gì. Còn thiếu bằng chứng trên trang thật: chưa có link `/s/` staging để curl.

## 2g. Vòng 7 (05/12): phác hướng logo + chữ ảnh giới thiệu Ember
Khanh: logo Na–Nd «Vẫn ko vừa ý» → chưa vẽ chi tiết, chỉ phác 5 hướng (600×315) để chọn hướng trước:
73 chỉ chữ (wordmark) · 74 đầu robot là logo · 75 chữ ghép T + N · 76 tổ trừu tượng ba vòng đan, không nhà · 77 cánh cửa mở có vệt sáng.

Chữ ảnh giới thiệu Ember: 3 phương án tiếng Anh (640×360, kiểu 62, giá mẫu «12.5M ₫/month» theo SLANG2). **Câu mới, chưa duyệt**, chưa đối chiếu từng lời hứa với cơ chế trong code của bot khách.
- 78 A: «Rental assistant · Da Nang» / «Find a home in Da Nang / without the endless scrolling» / Matched to your needs · Real photos · Book viewings in chat
- 79 B: «TrueNest Rental Assistant» / «Tell me what you need. / I'll bring the homes.» / Budget & area · Real photos · Pick a viewing time
- 80 C: «Your home search, by chat» / «Rent in Da Nang, / one chat away» / Homes from local agents · Clear prices · Book a viewing

## 2h. Vòng 8 (05/12)
Khanh chọn chữ Ember **B** nguyên văn. Logo: «Thêm 1 vòng nữa»; chưa chọn hướng nào.

**Ảnh 87: ảnh giới thiệu Ember chính thức**, chữ B, giá «12.5M ₫/month».
Đối chiếu ba lời hứa của B với code bot khách:
- «Budget & area» / «I'll bring the homes»: **đã xác minh**. Bot hỏi đủ ngân sách, số phòng ngủ, khu vực (thiếu bước nào thì hỏi bước đó) rồi mới tìm căn. Căn đến từ kho của môi giới, theo cùng một hàm ghép căn với khách; trong đợt thử, khu ít môi giới thì có thể không có căn nào.
- «Real photos»: **đã xác minh có ảnh, thiếu bằng chứng là ảnh "thật"**. Hàm ghép căn loại mọi căn không có ít nhất 1 ảnh, nên căn gửi khách luôn có ảnh do môi giới đăng. Code không kiểm ảnh có đúng là ảnh chụp căn đó hay không.
- «Pick a viewing time»: **đã xác minh**. Trong chat có nút «Viewings / Lịch xem» mở trang chọn giờ (mini app mở ngay trong Telegram). Khách chọn một hay nhiều khung giờ trong 7 ngày tới, mỗi ngày 9 khung (9–11 giờ, 13–16 giờ, 18–19 giờ), cách hiện tại ít nhất 4 giờ; môi giới xác nhận một giờ. Khách chọn giờ đề nghị, chưa phải giờ chốt ngay.

Logo, 5 hướng phác mới, khác mọi thứ đã thử:
81 dấu tích ✓ bằng cành cây có lá («True» = thật) · 82 con chim nhỏ, chủ của tổ · 83 hai mảnh ghép khớp nhau (môi giới + người thuê) · 84 con dấu tròn «TRUENEST · ĐÀ NẴNG», chữ T giữa · 85 mặt trời trên sóng biển Đà Nẵng.
**Ảnh 86:** tổng hợp 34 phương án từ vòng 1 tới 8, thu nhỏ cạnh nhau, ghi vòng để loại dần.

## 2i. Vòng 9 (05/12)
Khanh: «Thử thêm các options cho hướng M» (ảnh 34, mái + tổ ba nét); bỏ các hướng khác.

| Số | Biến thể | Nhận xét đo trên mẫu (ảnh 93) |
|---|---|---|
| 88 | Ma: nét đậm, mái rộng | ba nét tổ vẫn dính thành một khối từ 32 px trở xuống, như M gốc |
| 89 | Mb: mái + hai nét tổ, hở rộng | rõ nhất ở 16 px và ảnh tròn 20 px; bớt cảm giác tổ đan |
| 90 | Mc: chỉ ba nét tổ, không nhà | trừu tượng nhất; dễ đọc thành chồng bát hay ký hiệu sóng |
| 91 | Md: ngôi nhà nhỏ đặc trên ba nét tổ mảnh | ở 16 px nhà chỉ còn một chấm |
| 92 | Me: đầu nét cắt vuông, mái nhọn | cứng hơn; ở cỡ nhỏ giống M gốc |
| 93 | So sánh M gốc với Ma–Me: 112 / 64 / 32 / 16 px, ảnh tròn 54/28/20, nền tối | 1200×630 |
| 94 | Logo + chữ TrueNest ngang, sáng và tối | 1200×630 |

Ember B: Khanh «Đổi 2 chữ cho sát»; 3 cặp chữ chờ duyệt, chưa xuất ảnh:
1. «Photos of every home» · «Request a viewing time»
2. «Every home has photos» · «Suggest your viewing times»
3. «Photos from the agent» · «Pick times, agent confirms»

## 2j. Vòng 10 (05/12)
**Ảnh 95: ảnh giới thiệu Ember chính thức.** Chữ Khanh duyệt nguyên văn: «TrueNest Rental Assistant / Tell me what you need. — I'll bring the homes. / Budget & area · Photos of every home · Request a viewing time», giá «12.5M ₫/month».

Khanh hỏi «Sao 3 đường ở dưới dính nhau vậy?». Đo bằng `measure_m.py` (khe = khoảng cách nhỏ nhất giữa hai đường tâm nét trừ nửa bề dày mỗi nét; ở favicon 16 px, 1 đơn vị = 0,25 px):

| Bản | Khe nét 1–2 | Khe nét 2–3 |
|---|---|---|
| M gốc (34) | 0,25 px ở 16 px · 0,50 px ở 32 px | **−0,18 px**: hai nét chồng lên nhau ngay trong bản vẽ |
| Ma (88) | 0,09 px · 0,19 px | **−0,18 px**: chồng nhau |
| Mf, Mg (96, 97) | 1,15 px · 2,31 px | 1,07 px · 2,14 px |
| Mh (98) | 1,03 px · 2,06 px | 1,19 px · 2,39 px |

Nguyên nhân: ở M gốc, ba nét đặt quá sát và cong khác nhau, nên nét 2 và 3 chạm nhau ở hai đầu, còn nét 1 và 2 cách nhau chưa tới nửa px khi thu về 16 px; trình duyệt làm mịn thì hai nét nhoè thành một vệt. Bản mới cho ba nét cùng độ cong, cách đều 10 đơn vị, nét mảnh hơn.

| Số | Bản | Ghi chú |
|---|---|---|
| 96 | Mf: nét tổ mờ dần xuống dưới (100 % → 70 % → 45 %) | |
| 97 | Mg: mờ dần lên trên (45 % → 70 % → 100 %) | |
| 98 | Mh: mỏng dần (5 → 4 → 3 đơn vị), không làm mờ | giữ đủ màu: in một màu hay favicon vẫn được |
| 99 | So sánh M gốc, Mb, Mf, Mg, Mh: 112 / 64 / 32 / 16 px, ảnh tròn 54/28/20, nền tối | |
| 100 | Logo + chữ TrueNest ngang, sáng và tối | |

Độ tương phản của nét với nền (đo theo công thức WCAG):

| Độ đậm | Nền sáng: nét trắng trên cam | Nền tối: nét mực trên cam nhạt |
|---|---|---|
| 100 % | 5,06 | 5,95 |
| 70 % | 3,29 | 3,70 |
| 45 % | **2,22** | **2,26** |

Nét 45 % dưới ngưỡng 3 (ngưỡng tối thiểu cho hình đồ hoạ), và khi in một màu thì mất hẳn. Trên ảnh 99, nét 45 % ở 16 px gần như không thấy. Mh giữ tương phản 5,06 và 5,95 cho mọi nét.

## 2k. Vòng 11 (05/12): Mf, mái to hơn

Khanh: «Mf, cho mái nhà to lên ?». Hình học tìm bằng lưới (đỉnh, chân, độ rộng mái, vị trí và độ cong ba nét tổ), chỉ giữ bộ có mọi khe ≥ 1 px ở 16 px, kể cả khe mái–nét tổ trên. Số dưới đây do `measure_m.py` đo lại trên chính hình trong `build.py` (`_m_roof`), khớp lưới tìm.

| Ảnh | Bản | Mái chiếm (chiều cao khối) | Khe tổ 1–2 / 2–3 ở 16 px | Khe mái–tổ ở 16 px |
|---|---|---|---|---|
| 96 | Mf hiện tại (mái rộng 26 đơn vị) | 37 % | 1,15 / 1,07 | 0,84 |
| 101 | Mi: mái rộng 40, cao 21 | 46 % | 1,37 / 1,30 | 1,13 |
| 102 | Mj: mái rộng 44 = nét tổ trên | 49 % | 1,24 / 1,17 | 1,07 |
| 103 | Mk: mái hẹp 30, dựng cao | 54 % | 1,12 / 1,05 | 1,01 (sát ngưỡng) |
| 104 | Ms: hình Mi, mờ 100/82/64 % | 46 % | 1,37 / 1,30 | 1,13 |

- Đánh đổi (đã xác minh trên hình): để mái to mà khe không dính, ba nét tổ mỏng lại từ 4 xuống 3,4 đơn vị (0,85 px ở 16 px) và cong ít hơn (võng 2,5 thay vì 3). Với mái rộng 36, 40, 44 đơn vị (các mức đã thử) lưới không tìm được bộ nào đạt 55 % với mọi khe ≥ 1 px; 55 % chỉ đạt khi mái hẹp và cao (Mk).
- Tương phản nét nhạt nhất (`measure_m.py`): 45 % → 2,22 (nền sáng) / 2,26 (nền tối); 64 % → 3,01 / 3,30; 70 % → 3,29 / 3,70; 82 % → 3,96 / 4,61. Mức thấp nhất đạt 3 ở cả hai nền là 64 %, nên bản cỡ nhỏ Ms dùng 100/82/64 %; bản lớn giữ 100/70/45 %.
- Ảnh 105: so Mf hiện tại với Mi, Mj, Mk, Ms ở 112, 64/32/16, tròn 54/28/20, nền tối. Ảnh 106: chữ ngang, nền sáng và tối.
- Chưa kiểm: hiển thị favicon thật trên trình duyệt (ảnh là bản dựng thu nhỏ của Chromium, chưa xuất tệp .ico/.png favicon).

## 2l. Vòng 12 (05/12): ba phương án R, mái và tổ một hệ hình học, nét đậm

Khanh chê Mi/Mj/Mk: mái và tổ không hài hoà, nét mảnh. Hình học, phần vẽ SVG và số đo dùng chung một tệp `geo_r.py` (`python geo_r.py` in số đo; `python geo_r.py tune` chạy lại bộ dò), nên số đo không thể lệch khỏi hình như lỗi vòng 11. Mọi nét cùng độ dày, cùng đầu tròn; mái cách nét tổ trên đúng bằng bước giữa các nét tổ.

- **Ra · khối tròn (107):** chân mái và đầu mọi nét tổ chạm một vòng tròn chung.
- **Rb · cùng góc (108):** đầu mỗi nét tổ dốc đúng bằng mái (đối xứng gương), mái rộng bằng nét tổ trên.
- **Rc · hai cạnh xiên chung (109):** chân mái và đầu ba nét tổ nằm trên hai cạnh xiên chung, mái chìa ra như mái hiên.

Đã xác minh (đo bằng `geo_r.py`). Bản lớn dùng từ 33 px, nét 5,5 đơn vị (Mf gốc: mái 5, tổ 4), mờ 100/70/45 %. Khe tính bằng px, đo ở 32 px:

| Bản | Mái chiếm | Khe mái–tổ / tổ–tổ ở 32 px |
|---|---|---|
| Ra | 36 % | 2,42 / 2,02 / 1,54 |
| Rb | 36 % | 2,00 / 0,98 / 1,00 (sát 1 px) |
| Rc | 36 % | 2,60 / 2,10 / 2,04 |

Bản cỡ nhỏ (≤ 32 px), ba lựa chọn mỗi phương án (110–112). Khe tính bằng px, đo ở 16 px; ngưỡng là ≥ 1 px:

| Lựa chọn | Ra | Rb | Rc | Nét nhạt nhất (sáng / tối) |
|---|---|---|---|---|
| 1 · mái + 2 nét dày 7, mờ 100/70 % | 1,78 / 1,36 | 1,75 / 1,27 | 2,07 / 1,72 | 3,29 / 3,70 |
| 2 · mái + 2 nét dày 7, không mờ | như 1 | như 1 | như 1 | 5,06 / 5,95 |
| 3 · 3 nét như bản lớn, mờ 100/82/64 % | 1,21 / 1,01 / **0,77** | 1,00 / **0,49 / 0,50** | 1,30 / 1,05 / 1,02 | 3,01 / 3,30 |

- Lựa chọn 3 trượt ngưỡng khe ở Ra và Rb (in đậm); chỉ Rc giữ được 3 nét đậm ở 16 px.
- Giới hạn đã đo: với khối ≤ 52 đơn vị, mái 38–50 % và tổ võng ≥ 3 đơn vị, bộ dò không tìm được bộ 3 nét dày 5,5 nào có khe ≥ 1 px ở 16 px (khe lớn nhất 3,0 đơn vị ở Rc, 1,8 ở Ra, 0,7 ở Rb). Vì vậy bản lớn và bản cỡ nhỏ phải tách riêng. Số trong bảng trên đo với khối ≤ 54, mái 35–50 %, võng ≥ 2,5.
- 113: so với Mf gốc ở 112, 64/32/16, tròn 54/28/20 và nền tối; từ 32 px trở xuống mỗi phương án dùng lựa chọn 1. 114: chữ ngang sáng/tối (logo 46 px dùng bản lớn).
- Chưa kiểm: favicon thật trên trình duyệt; logo đổi bản theo cỡ cần xuất hai tệp ảnh (bản lớn và bản ≤ 32 px).

## 2m. Vòng 13 (05/12): ba nét tổ mỏng lại

Khanh: «Cho 3 nét ở dưới mỏng lại đi». Giữ nguyên hình và mái dày 5,5; ba nét tổ còn 4,5 hoặc 4 (Mf gốc: tổ 4). Số do `geo_r.py` đo; khe tính bằng px, đo ở 16 px, ngưỡng ≥ 1 px.

| Bản | Nét tổ | Khe mái–tổ / tổ–tổ ở 16 px | Đạt 16 px với 3 nét? |
|---|---|---|---|
| Ra (vòng 12) | 5,5 | 1,21 / 1,01 / 0,77 | không |
| Ra45 | 4,5 | 1,34 / 1,26 / 1,02 | đạt sát |
| Ra40 | 4 | 1,40 / 1,38 / 1,14 | đạt |
| Rb (vòng 12) | 5,5 | 1,00 / 0,49 / 0,50 | không |
| Rb45 | 4,5 | 1,12 / 0,74 / 0,75 | không |
| Rb40 | 4 | 1,19 / 0,87 / 0,88 | không |
| Rc (vòng 12) | 5,5 | 1,30 / 1,05 / 1,02 | đạt sát |
| Rc45 | 4,5 | 1,43 / 1,30 / 1,27 | đạt |
| Rc40 | 4 | 1,49 / 1,42 / 1,40 | đạt |

- Nét tổ mỏng thì khe rộng ra. Ra và Rc với tổ 4,5 hoặc 4 dùng được một bản duy nhất xuống tới 16 px, không cần bản cỡ nhỏ riêng. Rb vẫn cần bản cỡ nhỏ.
- Nếu dùng một bản ở mọi cỡ thì nét tổ cuối (mờ 45 %) chỉ có tương phản 2,22 / 2,26 ở cỡ nhỏ. Bản mờ 100/82/64 % thì đạt 3,01 / 3,30.
- Ảnh 115–117: mỗi phương án đặt Mf gốc, bản vòng 12 (tổ 5,5, từ 32 px trở xuống dùng bản cỡ nhỏ 1), tổ 4,5 và tổ 4 ở 112/64/32/16, tròn 54/28/20, nền tối; hai cột tổ mỏng dùng cùng một bản ở mọi cỡ. Ảnh 118: chữ ngang cả sáu bản.

## 3. Bước Khanh tự làm trong BotFather (sau khi duyệt, không làm bằng API)
Với mỗi bot (staging trước, bot thật sau):
1. `/setuserpic` → chọn bot → gửi ảnh 04 (Daisy), 05 (Ember) hoặc 06 (ops) **dạng ảnh**, không dạng tệp.
2. `/setdescriptionpic` → chọn bot → gửi ảnh 07 (Daisy) hoặc 08 (Ember). Bot ops không cần.
3. Bot thật @daisy_truenest_bot và @ember_truenest_bot đang chưa có mô tả: chạy cách đặt mô tả đã có cho staging (`deploy/vps/set_bot_profile_staging.py`, có bản thật khi Khanh cho) hoặc `/setdescription` + `/setabouttext` tay.
4. Kiểm: mở `https://t.me/<tên bot>` trên trình duyệt, ảnh đại diện phải hiện thay logo Telegram.

## 4. Sau khi duyệt sẽ code
- Thẻ og + favicon cho landing (theo hướng dựng lại landing: Cloudflare chèn, một bảng câu Việt–Anh), Hỏi đáp, Điều khoản, `/s/`, `/m/`, `/kho`.
- Ảnh đặt trong repo; test kiểm thẻ có mặt và ảnh đúng cỡ; mọi pytest có `--timeout=120`.
- Không sửa tệp landing `v8/web/*.html`, `gate.js`, `price.js` khi đợt gộp cổng nhóm chưa xong.
