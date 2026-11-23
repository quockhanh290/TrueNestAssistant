# Đặc tả: luật kho căn trùng (KHOLABEL mở rộng)

Gốc đọc: `6af238e0`, nhánh `spec/kho-rule-22-11`. Quyết định của chủ dự án ngày 22/11/2026, tới quyết định 77 (nguồn: tệp quyết định trong bộ nhớ, đọc nguyên văn). Bộ test lượt 2 (22, 23, 24 và hai chỗ thiếu của 15, 16–17) viết trên `850341d0`.
Test chấp nhận: `tests/acceptance/kho_rule/`. Người code không sửa thư mục đó.

**Bản sửa 26–74 (22/11).** Chỗ nào ở mục 6–8 hay 11–13 trái mục 2 thì mục 2 thắng. Mục 7 và phần fixture cũ của mục 8 chưa soát lại theo 26–62.
Hết hiệu lực, không dựng lại: **3, 4, 5, 11, 15, 16, 24, 28, 29, 32, 37, 42, 43, 59, 60, 69**, quyết định 05/11 bỏ qua số phòng ở ≥2 ảnh (71–72 thay), luật phòng chặn cả nhóm của 71 (72 bỏ), vế "một bên trống vẫn gộp" của 71–72 ở kho và câu 2 riêng ô số phòng (74 sửa), chữ cũ của 56 và 61, vế "không có X thì hai thẻ" của 63, và hai dòng suy ra sau câu 45.
**Giá chính theo 54** (thay cách chọn của 52 và chữ "19 là giá to" của 53): 2.B. Test: `test_kr_b54_*`, lượt 3B.
**55–67** (người rao thấp hơn, giá khoá lúc xin, kho tự gộp tin cùng môi giới): ghi ở 2.0, 2.A, 2.M, **test lượt 3C: `ROUND3C-CASES.md`**. Ba chỗ từng chờ của 64/67 đã đóng ngày 22/11: 73 và mục 10.
**74** (bản không có số phòng không vào căn ở kho): 2.0.
**75** (cổng 12 ô và điểm kiểm trên thẻ đã gộp) và **76** (môi giới bị cấm không tính vào bảng giá khu): 2.0, 2.C, 2.I.
**77** (mẫu căn nhiều giá A1–A6 duyệt, sửa hai lỗi /pick): mục 6, đoạn 77.
**68, 71–73** (giá giữa theo từng tin, số phòng khi so cặp, bao nhiêu bản cũng một căn): ghi ở 2.0, 2.A, 2.B, 2.D, 2.I, **test ở lượt 3D, chưa viết**. 70 (tách bài nhiều loại phòng) là lượt riêng, không thuộc đặc tả này.

Nhãn dùng trong tài liệu:
- **ĐÃ QUYẾT**: chủ dự án đã chốt. Có test, trừ chỗ ghi "chưa test".
- **CHỜ**: chưa chốt, không có test khoá hành vi. Người code không tự chọn, phải hỏi điều phối.
- **MẶC ĐỊNH KỸ THUẬT, KHANH CHƯA QUYẾT**: khuyến nghị của người viết đặc tả, không phải quyết định.
- **SUY RA**: rút từ một quyết định, không phải lời chủ dự án.
- **ĐÃ ĐỌC**: xác minh bằng đọc code. **ĐÃ ĐO**: có chạy pytest hoặc có số. **CHƯA KIỂM**: chưa ai kiểm.

## 0. Tóm tắt một đoạn

Mỗi căn thật là một thẻ, **không giấu tin nào vì giá**. Chỉ tin còn trống, môi giới không bị khoá, chưa im tới 19 ngày, không dính báo thuê trái nhau mới góp vào thẻ. Mỗi bản phải có số phòng; thẻ đã gộp phải đủ 12 ô, trên 65 điểm và đủ 5 ảnh (75). Giá lệch quá 3 lần so với trung vị căn tương tự chỉ bị ghi "giá có thể sai". Khách xin xem ở giá chính, gửi mọi môi giới đang rao. `/kho` và kho bot khách chung một cửa.

## 1. Hiện trạng (ĐÃ ĐỌC)

| Chỗ | Hiện làm gì | Lệch với quyết định |
|---|---|---|
| `db/public_stock.py:21-22, 51-55` | cửa từng bản: submitted, >65, đủ 12 ô, có giá | bản thiếu không được làm giá; chưa có mức 5 ảnh |
| `db/public_stock.py:72-84` | `kho_copies` không lọc môi giới bị khoá | xem 3.1 |
| `db/public_stock.py:95-114` | chỉ lập chỉ mục link cũ cho căn admin đã gộp (`:110`) | nhóm tự gộp làm chết link cũ |
| `db/unit_pick.py:42-76` | thứ tự giá rồi id; bỏ bản bị khoá sau khi gom | chưa hoà theo độ đủ và độ mới |
| `db/kho_review.py:229-231, 1050-1079` | `shown_set` cho admin đổi sang giá cao | bỏ hẳn |
| `db/kho_review.py:181-188` | `field_value` đọc `parsed` thô | cờ thú cưng kiểu cũ ra trống |
| `db/kho_review.py:51-55` | không có đơn vị điện, nước | giá bị gắn sai đơn vị ở giao diện |
| `db/kho_review.py:249-262` | trường danh sách chỉ điền khi trống | phải hợp không lặp |
| `db/kho_review.py:289` | ngày thẻ = xác nhận hoặc `updated_at` của bản đại diện | sửa công khai không đổi ngày; bản khác không được tính |
| `db/kho_review.py:888-903` | chỉ lưu lựa chọn khác mặc định | xem câu hỏi 10 |
| `db/kho_age.py:72-90` | ẩn theo `hidden_at` và hold | chỉ ẩn nếu đã hỏi và tick đã chạy; tin chưa từng được hỏi ở lại mãi |
| `db/kho_age.py:172-224` | chỉ hỏi bản đủ chuẩn; ẩn sau nhắc 3 ngày; `reminded_at` ghi lúc xếp hàng, không phải lúc gửi | bản thiếu không được theo dõi; nhắc không xếp được thì không bao giờ ẩn |
| `renter/renter_stock.py:31-85, 218-264` | cửa riêng rộng: khớp ≥40, cũ quá 60 ngày mới bỏ, dưới 50 điểm xếp cuối, không nhãn người | hai cửa |
| `renter/renter_offers.py:488-521` | gom không dùng nhãn người (`:501`) | khác `/kho` |
| `geo/market.py:47-128, 160-195` | lọc theo ô rồi mới gom, không nhãn người | một căn đếm nhiều lần |
| `webapp/kho_public.py:57-86, 98-106` | đệm 60 giây; chỉ hiện ảnh có `web_url` | xem 3.6 |

## 2. Luật

### 2.0 Nhận cùng căn là đầu vào
Kết quả `sure / maybe / different` có thể đến từ luật F, late fusion hoặc nhãn admin. **Mọi luật dưới đây không phụ thuộc nguồn đó.** Chỉ `sure` và nhãn Cùng căn mới gộp. Đặc tả late fusion (LF3–5, và 100 cặp lệch giá chủ dự án sẽ chấm, quyết định 12) là lượt khác. Lượt này không sửa late fusion; `_judge_cross_broker` chỉ thêm điều kiện số phòng của 72. Theo 66–67, **đường gộp kho có thêm cặp cùng môi giới** (2.A): được sửa nhánh cùng môi giới của `db/same_home.py`, miễn luồng nhập tin không đổi kết quả.

**ĐÃ QUYẾT 71–72, số phòng khi so TỪNG CẶP, dùng chung bot và kho:**
- Hai tin đều ghi số phòng mà khác nhau: cặp đó `different`, mọi môi giới, mọi số ảnh. Không thành cạnh, nên không vào `refused` và không vào hàng chấm.
- Một bên trống: hàm so cặp và câu hỏi trùng của bot theo ảnh như cũ; **ở kho thì 74 bên dưới thắng**. Studio = 0 trong hàm dùng chung `_bedrooms_differ`.
- Không chặn cả nhóm, không sửa join/blocked, không đổi nhãn tay của Quản trị (nhãn thắng).
- `photo_score` đã có điều kiện; thêm ở `_judge_cross_broker`. Không thêm vào `find_same_post`: REFWD không đổi.
- **Điều phối chốt kỹ thuật 22/11:** lượt kho KHÔNG đụng bước so chữ (sang lượt 70, rút khỏi thiết kế 72) và KHÔNG sửa `_strict_fields_match` (đã đòi hai bên bằng số phòng). Ba ca REFWD giữ nguyên, test đối chứng.
- Cạnh sure bị nhãn Khác căn chặn (`refused`) vẫn vào hàng chấm nguồn `conflict` nếu chính cặp chưa có nhãn.

**ĐÃ QUYẾT 74, ở kho tin nối phải có số phòng.** Nguyên văn:
> Tin nối thì cũng cần so thông tin số phòng, nếu ko có thì coi như tin đã ko đạt chất lượng rồi vì số phòng ngủ là bắt buộc trên kho tin môi giới mà

- **SUY RA (điều phối):** bản không có số phòng bị loại **trước khi nối**: không làm cầu (kể cả qua nhãn Cùng căn), không góp giá, không góp ảnh, không nhận Xin xem của thẻ. Nhãn vẫn được lưu.
- Mọi đường gom của kho theo đúng luật này: /kho, kho bot khách, link cũ (`resolve_entry`, `find_entry`), màn Quản trị; bảng giá khu gom cùng cách nên cũng không nối qua bản trống.
- **"Có số phòng" = ô `bedrooms` qua đúng cửa bắt buộc của main (`critical_missing_fields`)** (điều phối đính chính 22/11). Studio ghi 0 là có; studio để trống ô là thiếu. Không đổi None thành 0 để cho qua, dù `same_unit` có quy đổi khi so.
- Câu hỏi trùng của bot không đổi: cửa này nằm ở bước gom của kho, không nằm trong `same_home`.
- **11 ô bắt buộc còn lại: KHÔNG theo luật này (75).** Xem đoạn 75 dưới.
- **Điều phối chốt kỹ thuật 22/11 (l, m, n, o; không phải lời Khanh): MỘT bộ lọc**, bỏ bản trống ô `bedrooms` khỏi ứng viên kho trước khi gom. Không đổi `same_unit` cho 74 (số phòng và cách nối; phần được sửa cho 67/73 ở mục 6, câu q), không thêm luật riêng cho ca chưa có thật.
  - l (điều phối đính chính): 49 giữ. Bộ lọc nằm ở `kho_copies`, `kho_age` đọc cùng tập đó như main: bản Còn trống trống số phòng không được hỏi, không là bên "còn trống". Bản Đã thuê được `_detect_holds` đọc riêng, vẫn gây tranh chấp. "Không sửa kho_age" chỉ nói về 74: lỗi ngày của 45 và các lỗi tranh chấp ở 2.O vẫn sửa.
  - Bản giữa đã thuê hoặc nháp của nhãn không nằm trong `kho_copies`: tập đem gom ở mục 1–2 dùng lại đúng điều kiện số phòng đó, không viết điều kiện thứ hai. Chỉ áp cho tập gom của kho, không áp vào phần Đã thuê của `_detect_holds`.
  - m: bản trống không vào hàng chấm vì hàng chấm đọc cùng ứng viên kho.
  - n: đã hỏi rồi mới trống ô thì nhận theo giá khoá (64), không nhánh riêng.
  - o: trang đề xuất không đổi (quyết định 7 không áp cửa kho cho đề xuất); studio trống ô là thiếu.
- `eligible()` hiện đã loại bản trống qua 12 ô. Khi nới ứng viên cho bản thiếu thì điều kiện ô số phòng phải còn.

**ĐÃ QUYẾT 75 (Khanh, popup 23/11 ~03:20 VN), nguyên văn:**
> Lúc chạy dedup chẳng phải đã gộp thông tin rồi sao?

Trả lời cho ví dụ: A 7 triệu đủ ô, B cùng căn 5 triệu có số phòng nhưng thiếu tiền cọc.
- **SUY RA (điều phối, ghi trong tệp quyết định):** cổng 12 ô + trên 65 điểm kiểm trên **THẺ ĐÃ GỘP**, không kiểm từng bản. Bản thiếu ô khác (cọc, tầng, mô tả...) hay dưới điểm vẫn góp giá và ảnh; ô thiếu lấy từ bản khác (quyết định 2 giữ nguyên). Thẻ ví dụ có hai giá 5 và 7, giá chính theo 54.
- Chỉ **số phòng ngủ** bắt buộc trên từng bản (74), vì nó là đầu vào xét cùng căn (72). Bản giữa có số phòng thì vẫn là cầu nối, dù thiếu ô khác.
- **MẶC ĐỊNH KỸ THUẬT, KHANH CHƯA QUYẾT (người viết đặc tả):** "thẻ đã gộp" là một tin dựng từ các ứng viên của căn: `parsed` = các ô hợp theo quyết định 2 (cùng phép hợp builder thẻ đang dùng), `photos` = ảnh khác nhau của thẻ, `status` = submitted. Cổng = `listing_rules.critical_missing_fields(thẻ, allow_legacy_pet_friendly=True)` rỗng và `listing_rules.listing_quality(thẻ) > QUALITY_MIN`. Một hàm dùng chung cho mọi nơi gom của kho (2.I). Không viết thang điểm mới, không đổi `QUALITY_MIN`.
- Hệ quả: hai bản cùng thiếu, mỗi bản thiếu một ô khác nhau, gộp lại đủ thì căn lên kho. Thẻ gộp vẫn thiếu ô hay ≤65 điểm thì không lên.
- `kho_age` đọc tập ứng viên (trước cổng thẻ, `include_hidden`): bản thiếu ô khác hay dưới điểm vẫn được hỏi, kể cả khi thẻ chưa qua cổng.
- Trang đề xuất không đổi (quyết định 7). Bước so cùng căn không đổi.
- **Điều phối chốt kỹ thuật s (23/11, không phải lời Khanh):** ngày vào ở **lấy từ bản khác cùng căn khi bản chính trống** (chỉ khi trống, không ghi đè), ghi nguồn tin + môi giới theo quyết định 1. Dòng cũ "trường khoá không lấy chéo" là suy ra của điều phối 22/11, nay bỏ cho ngày vào ở. Thẻ qua cổng thì không được hiện thiếu ô bắt buộc. **Số điện thoại** không lấy chéo và không phải ô của thẻ: liên hệ là môi giới bản rẻ nhất (14/65), yêu cầu đi qua bot (36); bản chính thiếu số điện thoại không làm thẻ thiếu ô.


Cách gom (nguồn mục 1–3: bản rà của điều phối, "lọc trước khi gom làm một căn tách thành hai thẻ"; không phải ĐÃ QUYẾT; làm ở bên gọi):
1. Gom trên mọi tin còn sống có số phòng (74), cộng hai đầu có số phòng của nhãn còn hiệu lực, **rồi mới lọc**.
2. Nhãn người nối bắc cầu kể cả khi bản giữa bị lọc (đã thuê, nháp, khoá, ẩn, thiếu ô khác hay dưới điểm theo 75), **trừ bản không có số phòng (74)**. Tin bị xoá thì nhãn vô hiệu (D11).
3. Luật F được nối qua bản giữa còn sống bị lọc, trừ bản không có số phòng (74). Không nối qua bản giữa hết sống nếu thiếu nhãn (câu hỏi 12).
4. Nhãn Khác căn giữ được trước mọi cầu nối.

`same_unit` giữ nguyên **cách nối** (dữ liệu nạp cho 67/73 được sửa, mục 6 câu q): chỉ nối trong id được đưa vào, chỉ đọc nhãn giữa các id đó (điều phối chốt kỹ thuật 22/11, bỏ mục 5 cũ).

Bốn lớp, tính theo đúng thứ tự:
- **Ứng viên** (từng bản): submitted, có giá, có số phòng (74), môi giới `user_id>0`, không bị khoá, không ẩn vì tuổi, không bị hold. Không xét ô khác hay điểm (75).
- **Căn lên kho** (cả nhóm, 75): thẻ gộp từ các ứng viên đủ 12 ô, `listing_quality>65` và có ít nhất 5 ảnh khác nhau, tính lại lúc đọc. Lớp "bản đủ chuẩn" cũ bỏ.
- **Bản chính**: bản mang giá chính, trong các ứng viên của căn (2.B).

### 2.A Trùng cùng môi giới
**ĐÃ QUYẾT 66–67 (bỏ câu 4), test `a66_merge`, `a66_doors`:** luật lọc trùng của kho chạy độc lập, áp cho cả tin cùng môi giới.
- Cặp cùng môi giới trùng từ 2 ảnh: tự gộp, không đọc "Vẫn tạo mới". **ĐÃ QUYẾT 73: bao nhiêu bản cũng một căn.**
- Chỉ đường kho cùng môi giới: khi xét ≥2 ảnh thì bỏ chốt đếm ảnh dùng chung (`COMMON_HOMES`). Giữ chốt ảnh một màu, khác toà có tên, khác phòng (72), khác số căn/tầng (`_refs_conflict`).
- Điểm một cặp = min hai chiều.
- Không chỉ bỏ điều kiện `a.broker == b.broker` của luật F (điều phối đo: kém hơn).
- Đúng 1 ảnh (đếm theo chốt cũ, có `COMMON_HOMES`, để hàng không nở): maybe, vào hàng admin chấm nếu chưa chung thẻ. Bỏ chặn `same_broker` ở `kho_review` cho cặp này. Chữ hay màn mới phải trình mẫu.
- SUY RA từ chữ của 67 (điều phối xác nhận 22/11): trùng chữ hoặc trùng ô mà 0 ảnh trùng thì không gộp, không gửi chấm.
- SUY RA từ 2 + 66 (điều phối xác nhận 22/11, bản thiếu được làm giá to): cùng một thẻ thì bản thiếu (có số phòng, 74) theo 2.C, kể cả khi bản đủ là của chính môi giới đó.
- Không đổi luồng nhập tin. Trong app của họ vẫn là hai tin. Nhãn Khác căn vẫn tách, thứ tự nối như 2.0.
- `kho_age` giữ `r[0] != k[0]`: một người báo Đã thuê tin trùng của chính mình không làm ẩn cả căn. Câu 49 vẫn chặn người đó nhận.
- Bot nhận tin và `find_same_post` không đổi.
**ĐÃ ĐO 22/11 trên code trước 73 (hàm thật, ảnh hash):** 2–3 tin giống hệt điểm 8; từ 4 tin điểm 0; một cặp xuôi 2, ngược 1. Trên cặp đã chấm (điều phối đo): code trước 73 ra 33 đúng/2 sai, luật 73 ra 38/3. Mốc 34/2 hết dùng, đo bằng chốt lỏng. **Sau 74 (điều phối đo, bỏ bản trống phòng, chưa lọc 11 ô còn lại và điểm): code nay 31/2, luật 73 ra 36/3; nhóm từ 4 tin 104 còn 44 (297 tin); thẻ lẫn phòng luật F + cùng môi giới 1 còn 0.**
**ĐÃ QUYẾT 63, test `a66_merge`, `a66_doors` (đảo 60):** kho thấy một căn thì một thẻ.
- A1–B–A2 (ảnh hoặc nhãn Cùng căn, qua một hay nhiều người) là một thẻ đủ các giá. Trong app của A vẫn là hai tin.
- Giữ cách nối bắc cầu của `same_unit_groups`. Không thêm luật chặn cùng môi giới, không cần luật hoà số ảnh. Theo 74 bản trống số phòng không nối nữa; thẻ chỉ còn lẫn phòng qua nhãn tay trực tiếp: đếm trước merge. Nhãn Khác căn vẫn tách.
- **58 + 64:** A có nhiều tin trong một thẻ thì được hỏi một lần cho căn đó, một giá theo 2.M.

### 2.B Một thẻ, một giá chính
- **Giá chính (ĐÃ QUYẾT 54, 68),** tính trên giá các ứng viên của căn:
  1. **m là của từng tin (68):** trung vị ô (quận, phòng ngủ, loại) chính tin đó ghi, theo 2.I. Dưới 5 căn để so hoặc thiếu ô: tin đó không có m, không nhãn. Không chọn nhóm cho thẻ, không bỏ phiếu.
  2. Tin bị ghi khi `p > 3m` hoặc `3p < m`. Một mức giá mang nhãn chỉ khi **mọi** tin ở mức đó bị ghi. ok = các mức không nhãn. ok rỗng: giá thấp nhất trong mọi giá, kèm nhãn.
  3. mốc = giá của tin không bị ghi, có m, gần m **của chính nó** nhất theo tỉ lệ, **so chính xác bằng số nguyên hoặc phân số, không qua log số thực**; hoà thì lấy giá thấp hơn (điều phối diễn giải từ 54).
  4. giá chính = `min(p trong ok, 5p >= 4*mốc)`. Đúng 20% vẫn được chọn. Không có mốc: thấp nhất trong ok (điều phối chốt kỹ thuật).
  5. Không phụ thuộc thứ tự nhập.
- Một hàm chọn dùng chung cho /kho, kho bot khách, xin xem và màn admin. "Giá khách đã thấy" (22/26) là giá chính.
- Thứ tự và lọc theo giá dùng chính giá chính: **SUY RA từ 54 (điều phối suy ra, Khanh chưa được hỏi riêng)**.
- Cửa kho không chọn giá: bản thiếu được làm giá chính (2.C). Mọi giá vẫn hiện (51, 53).
- Hoà cùng giá: `listing_quality` giảm dần, độ mới giảm dần (`confirmed_at`, không có thì `created_at`), id tăng dần.
- Ngoại lệ: bản khách đã ghim ở trang đề xuất.
- Bỏ `shown` đổi tay. Gửi `shown` khác bản máy chọn vào pair, preview hoặc publish thì trả 400 `bad_request`. Cờ `shown_set` cũ trong DB bị bỏ qua.
- Gộp một cặp không được che bản thứ ba.

### 2.C Bản thiếu thông tin
- **74:** bản thiếu ô **số phòng** không vào căn (2.0), các dòng dưới không áp cho nó.
- **75:** bản thiếu ô khác hoặc ≤65 điểm được góp giá, ảnh, ô, làm giá chính và nhận "Xin xem" khi căn lên kho.
- Thẻ gộp không qua cổng thì căn không lên. Một bản rời đi làm thẻ thiếu ô thì cả căn rời.
- Bản bị khoá, bị ẩn, không còn trống, không giá thì không bao giờ là giá. Điều này vẫn đúng sau khi bản thiếu được nhận vào nhóm giá.
- **75:** `kho_age` theo đúng tập ứng viên kho (`include_hidden`, trước cổng thẻ): hỏi và xét tranh chấp mọi bản còn sống có giá và số phòng, kể cả thiếu ô khác, dưới điểm, hay thẻ chưa qua cổng.

### 2.D Nhãn "giá có thể sai" (ĐÃ QUYẾT 47, 51, 53)
- **Không giấu, không chờ duyệt, không loại, không báo admin vì giá.** Không nút Duyệt giá, Giữ giá. Không lưu trạng thái giá.
- Tính lúc đọc cho từng mức giá: ghi khi `price > 3*median` hoặc `3*price < median`. Đúng 3 lần không ghi.
- `median` (68: của chính tin đang xét, không của thẻ): cùng quận + số phòng ngủ + loại, mỗi căn một giá, trừ cả căn đang xét, cùng hàm với bảng giá khu (2.I). Dưới `MIN_COMPARABLES` (5) căn thì không ghi. Không lùi sang ô rộng hơn. Thiếu quận, phòng ngủ hoặc loại thì không ghi.

| Trung vị | Giá | Ghi |
|--:|--:|--|
| 10 | 3,3 | có |
| 10 | 3,4 | không |
| 10 | 30 | không |
| 10 | 30,1 | có |
| 9 | 3 và 27 | không |
| 4 căn để so | 1,2 | không |
| 10 | 19 và 25 | không; hiện cả hai, không báo admin |

- Chữ: "giá có thể sai". Bản dịch và chỗ đặt chờ mẫu được duyệt; API chỉ trả cờ.

### 2.E Các mức giá khác
`other_prices` là các số nguyên khác nhau, tăng dần, của **mọi ứng viên**, trừ giá chính. Không có thì **không có khoá này**. Khi có từ hai mức: `price_counts` = `[{price_vnd, count}]` tăng dần, gồm cả giá chính, tổng bằng `copies`. `suspect_prices` = các mức bị ghi theo 2.D, tăng dần, không có thì không có khoá. API công khai không có tên, id, SĐT môi giới khác hay nguồn.

### 2.F Các trường khác (giữ quyết định 21/11)
- Mọi ý dưới đây xét mọi ứng viên, kể cả bản bị ghi nhãn giá.
- Trường trống của bản chính lấy theo thứ tự bản, kể cả điều khoản tiền. Trường đã có không bị đè.
- Trường khoá (`LOCKED_FIELDS`, ví dụ ngày vào ở) không lấy chéo.
- Lựa chọn A/B của admin thắng khi còn hiệu lực (D19) và sống qua việc bản chính đổi.
- Trường danh sách là hợp: bản chính trước, rồi theo thứ tự bản, bỏ lặp sau khi cắt khoảng trắng và không phân biệt hoa thường, giữ cách viết của bản chính, lọc SĐT.
- Ảnh gộp bỏ trùng, bản chính trước. Mô tả chỉ lấy bản đã được môi giới xác nhận.
- Giá điện hoặc nước cùng đơn vị là **một cặp** khi điền, khi admin chọn và khi ghi nguồn.
- Xem trước phải bằng thẻ đã đăng. Gộp không bao giờ sửa tin của môi giới.

### 2.G Nguồn gốc
Mỗi trường, phần tử danh sách, ảnh và mức giá chỉ về `listing_id` + `broker_id`. Chỉ admin đọc.
- Mức giá bị ghi nhãn vẫn là nguồn bình thường, kèm cờ nhãn.
- Lúc đọc: suy từ các tin hiện có, cùng builder với thẻ (`current`).
- Để truy được sau khi tin nguồn sửa hoặc xoá: bảng ảnh chụp thẻ, tick ghi khi thẻ đổi (`history`), tìm được từ id cũ. Đây không phải bảng tin kho và không bao giờ được dùng để dựng kho.
- Giới hạn: thay đổi xảy ra giữa hai lần tick không truy được (câu hỏi 13).

### 2.H Ngày cập nhật (ĐÃ QUYẾT C2)
- Ngày thẻ = lớn nhất trên các ứng viên, kể cả lần xác nhận mới nhất, của `confirmed_at` và mốc sửa công khai. Không có cả hai thì `created_at`. Không dùng `updated_at` vì sửa ghi chú riêng cũng tăng nó.
- Sửa công khai: giá, ảnh, mọi trường kho, mô tả đã xác nhận. Không tính: ghi chú riêng, đường, toà, SĐT, tin gốc, số lượt xem, lưu cùng giá trị.
- **Nguồn mốc: thêm cột `tg_listings.public_updated_at` (cho phép trống)**, đặt tập trung trong `update_listing_field` và `update_listing` khi hình chiếu công khai đổi.
- Không dùng `tg_events`: chỉ `update_listing_field` ghi (`db/listings.py:674`, lẫn cả ghi chú riêng). `update_listing(parsed|photos)` có khoảng 20 nơi gọi và không ghi gì.
- Người code phải kiểm thêm các câu UPDATE `parsed` trực tiếp: `db/core.py:841`, `db/listings.py:265`, `db/listing_rules.py:1666`, khoảng `descsrc.py:1645`.
- **Tuổi chỉ theo xác nhận.** Sửa tin hay bản hàng xóm mới không làm một bản cũ thành tươi.

### 2.I Một cách gộp cho ba nơi
- `/kho` và kho bot khách: cùng cửa, nhóm, nhãn, giá, builder. Trang đề xuất dùng chung nhóm và thứ tự giá, trên các bản đã đề xuất.
- **Bảng giá khu tính rộng (ĐÃ QUYẾT 17):** mọi tin đã đăng (`submitted` + `uncertain`), không theo cửa kho, 5 ảnh, tuổi hay nhãn giá. Gom trước (có nhãn người), rồi chia ô: một căn góp vào mỗi ô **một** giá, là giá thấp nhất của các tin ghi ô đó (68, điều phối chốt kỹ thuật). Căn đang xét bị loại ở mọi ô.
- **ĐÃ QUYẾT 76 (Khanh popup 23/11, "Không tính"):** tin của môi giới bị cấm **không tính** vào bảng giá khu (trung vị gắn nhãn "giá có thể sai"). Code hiện đang tính: sửa trong lượt kho, test đỏ trước. Tin của họ cũng không lên kho (luật cũ, xác nhận lại).
- **SUY RA (người viết đặc tả, như /kho ở 2.0):** trong bảng giá khu, tin bị cấm vẫn làm cầu nối khi gom nhưng không góp giá vào ô nào.
- **Điều phối chốt kỹ thuật t (23/11):** 76 là một luật cho mọi trung vị hay giá thị trường hiện cho người xem: bảng giá khu (`market_table`), nhãn "giá có thể sai", dòng thị trường `get_market_insight` (trang chia sẻ, chi tiết /kho). **ĐÃ ĐỌC:** cả hai hàm ở `geo/market.py`, cùng cách đếm, tệp thuộc lượt 1, nên sửa cùng chỗ trong lượt này.
- **Điều phối quyết kỹ thuật:** mỗi căn trong mỗi ô một giá **thấp nhất**, không phải giá chính (giá chính cần trung vị nên sẽ vòng tròn). Khớp code và câu 17.

### 2.J Link và mã cũ
- Lập chỉ mục mọi bản còn hiệu lực của mọi căn, không chỉ căn admin đã gộp.
- Id cũ hết sống được giải bằng gom nhóm, không cần tick. Tick ghi alias cho cả nhóm tự gộp để id đã xoá còn tới được.
- Không alias vào căn có nhãn Khác căn. Ghim của khách đi theo căn.
- "Xin xem" theo 2.M, kể cả bản không tự khớp bộ lọc. Khoá cũ của bất kỳ bản nào vẫn dùng được.

### 2.K Một cửa (ĐÃ QUYẾT C1)
**Thay spec kho 5/11 mục 2 và nhóm "thiếu thông tin, dưới 50 điểm".**
- Kho bot khách = các căn lên kho ở 2.0, rồi khớp nhu cầu bên trong (≥40, `_broker_refusal`). Căn khớp nếu có một ứng viên khớp. Giá hiện luôn là giá chính của căn.
- Không có nhóm thiếu. Xếp theo giá.
- `has_stock` và "Xin xem" dùng đúng tập đó.
- `uncertain` ẩn ngay ở cả hai nơi.
- Không đổi và **không theo cửa kho**: môi giới tự đề xuất căn, luồng khớp của môi giới, căn đã shortlist hoặc đặt lịch được ghim ở trang đề xuất.

Tuổi (**ĐÃ QUYẾT 13, đủ phạm vi**). Câu chủ dự án đã trả lời "Vẫn ẩn", nguyên văn:
> tin môi giới im quá 19 ngày thì ẩn khỏi kho. Nhưng nếu do bot bị lỗi nên chưa gửi được câu hỏi 'còn trống không' cho môi giới, thì tin đó xử lý thế nào?

- **Ẩn lúc đọc khi tuổi ≥ `REFRESH_AFTER_DAYS + 5` ngày (hiện 19, dung sai 1 giây) và vẫn còn cần xác nhận.** Không cần dòng `kho_age_asks`, `asked_at`, `reminded_at` hay tick. Đọc `REFRESH_AFTER_DAYS` mỗi lần gọi, không viết cứng 19.
- **Tuổi = từ `confirmed_at`; dòng cũ không có thì từ `created_at`. Không dùng `updated_at`**: sửa giá không gia hạn (quyết định 9). `today.listing_needs_refresh` và `kho_age._freshness` hiện lùi về `updated_at`, nên đường kho (lúc đọc và tick) không dùng thẳng hai hàm đó cho dòng thiếu `confirmed_at`. Không đổi hai luồng khác đang dùng hàm chung của `today`.
- **Hỏi muộn không được thêm hạn.** Tuổi 25, mới hỏi hôm qua: vẫn ẩn.
- Tick vẫn hỏi sau 14 ngày như hiện nay, **kể cả khi tin đã ẩn**. Nhắc ở hỏi +2 cho tin đã ẩn: khuyên giữ, chưa quyết, không có test. Khi xét căn nào cần hỏi, bỏ qua riêng điều kiện ẩn vì tuổi; nếu không, tin chưa từng được hỏi sẽ ẩn rồi không bao giờ được hỏi.
- **Ẩn chỉ theo tuổi lúc đọc.** Tick vẫn ghi `hidden_at` cho dashboard, nhưng đường đọc không dùng nó: câu hỏi cũ không làm chu kỳ sau ẩn ở ngày 14. Xác nhận thì đóng câu hỏi của chu kỳ cũ.
- Xếp lời nhắc hỏng không được làm tick chết và không được chặn việc ẩn.
- Xác nhận thì hiện lại ngay ở cả hai cửa, không cần tick.
- **48:** bấm Còn trống, kể cả từ Chưa chắc và ở tin nhắc: về `submitted`, `confirmed_at` = bây giờ, ngày cập nhật là hôm nay. Mọi đường đổi trạng thái về Còn trống dùng cùng một hàm.
- Bảng tuổi đọc lỗi không được làm hiện tin quá hạn.

### 2.L Ít nhất 5 ảnh (ĐÃ QUYẾT 10)
- Đếm trên thẻ sau gộp, từ mọi ứng viên, kể cả bản thiếu (không kể bản trống số phòng, 74). Bản đã rời không góp ảnh.
- Chỉ ảnh có `web_url` được đếm (**SUY RA từ quyết định 10**, xem 3.6).
- Ảnh trùng tính một: cùng URL hoặc `same_home.near`, cả trong một tin và giữa các tin. Ảnh nhiều môi giới cùng dùng vẫn tính một.
- Là điều kiện của **căn**, kiểm sau khi gom. Không nhét vào `eligible()` của từng bản, nếu không hai bản 3 + 4 ảnh sẽ không bao giờ gộp được thành thẻ 5 ảnh.
- Áp cho `/kho`, kho bot khách, `has_stock`, "Xin xem". Tick hỏi tuổi và xét tranh chấp thì không theo mức này.
- Giữ 65 điểm và 12 ô. **Không sửa `QUALITY_MIN`.** Điều phối đã đo: điểm ảnh dừng ở 3 ảnh, tin 1 ảnh vẫn đạt 67, nên 65 không thay được luật ảnh.


### 2.M "Xin xem" một căn nhiều giá (ĐÃ QUYẾT 14, 18, 22, 23)
- Gửi tới **mọi** môi giới đang rao của căn, gồm bản thiếu (không gồm bản trống số phòng, 74) và bản vượt ngân sách khách.
- Người rao cao hơn giá chính được báo có môi giới rao căn này ở giá đó, **không lộ là ai**. Đồng ý = nhận khách ở giá đó, **chỉ cho khách này**; tin của họ, kho và khách khác không đổi. Bỏ qua = không nhận khách, không mở liên hệ.
- Giá đang rao bằng giá khách đã thấy, căn một môi giới, môi giới tự đề xuất: như hiện nay, không thêm bước. Riêng người tự nâng sau khi khách bấm thì theo 27.
- Người rao thấp bỏ qua hay xác nhận không đồng ý thay ai. Một khách hai yêu cầu là hai lần đồng ý.
- **Giá khách xin là giá chính khách thấy lúc bấm "Xin xem" (ĐÃ QUYẾT 22 + 54). Nó là giá mời của người rao bằng hoặc cao hơn, là trần của người rao thấp hơn (55).** A đổi 10,5 / 11,5 hoặc cho thuê mất thì B vẫn được mời 11, và chỉ bị hỏi một lần: không tin hỏi giá thứ hai, không bước đồng ý thứ hai, giá mới không phải là đồng ý hợp lệ.
  - ĐÃ QUYẾT 31: cũng vậy khi A vượt 12, rơi xuống 5, bị khoá, bị ẩn vì tuổi, có môi giới thứ ba rẻ hơn, hoặc B tự nâng tin của mình. B tự hạ dưới 11: **ĐÃ QUYẾT 55–57, test `n64_price`, `n65_words`**.
  - SUY RA: khách khác bấm sau khi A đổi thì thấy giá mới nên B được mời giá mới cho khách đó.
  - Tin gửi lại vì khách đổi giờ là tin về giờ, vẫn ghi 11. Lời mời có trước deploy, không có dòng giá, thì không đòi đồng ý (chưa test).
- **Chọn từng căn (ĐÃ QUYẾT 23).** Khách xin X và Y của B: B bỏ X vẫn nhận khách xem Y, và tin gửi B có nút chọn căn.
  - SUY RA: buổi xem, lịch của khách, thông báo, danh sách liên hệ chỉ có căn B nhận. A vẫn được hỏi về X. Giá của căn không nhận không được ghi là đã đồng ý.
  - SUY RA: được chọn cả khi không căn nào lệch giá.
  - Không chọn căn nào: không nhận khách, không ghi gì, B vẫn trả lời lại được. Từ chối cả khách vẫn là nút Từ chối cũ.
  - Một câu trả lời cho mỗi khách: bấm lặp hoặc bấm lựa chọn khác sau khi đã nhận thì không đổi gì, không thêm lại căn đã bỏ.
  - MẶC ĐỊNH KỸ THUẬT, KHANH CHƯA QUYẾT: thiếu `listing_ids` = nhận hết, để bản app cũ còn chạy. Khi nhận, dòng shortlist của B được thu về đúng các căn đã nhận vì khoảng 15 chỗ đọc căn từ bảng đó (ĐÃ ĐỌC); dòng giá đã hỏi giữ nguyên.
- **Giá đổi trước khi bấm (26, 40, 41, 44):** app gửi giá khách đã thấy, máy chủ chỉ dùng để phát hiện lệch, không dùng để định giá. Lệch thì không gửi căn đó, hỏi lại ở cả app và bot: "Giá căn {home} vừa đổi từ {old} sang {new}. Bạn vẫn muốn xem chứ?", nút "Có" / "Không". Có = gửi luôn ở giá mới, một chạm. Đổi lần nữa thì hỏi lại. Không = bỏ căn đó, căn khác vẫn gửi.
- **Chính môi giới rao giá đó tự nâng sau khi khách bấm (27, 38):** cũng phải đồng ý giá khách đã thấy. Câu đúng chữ ở quyết định 38.
- **Bỏ một căn (30, 39):** "{broker} nhận cho bạn xem {taken}, không nhận {skipped}." nằm trong tin đã đặt, không gửi tin riêng.
- **49:** người đã báo Đã thuê tin của căn thì không nhận được giờ xem, tin đã xoá cũng không; từ chối sạch, không lỗi chương trình, không mở liên hệ. Môi giới khác vẫn nhận được. Test `n_changed`, `n64_gone`.
- Chữ 34, 35, 36 đã duyệt. `with_pronoun` sửa theo 33.
- **ĐÃ QUYẾT 55, 57, 64, 65, test `n64_price`, `n65_words`, `n64_silence`, `n67_rid`:** nhận = min(giá khách xin, giá thấp nhất của chính môi giới trong thẻ LÚC xin, giá thấp nhất hiện tại của họ). Áp cả người một tin. Sửa lên hay gỡ bớt tin không làm tăng; hạ thì theo giá thấp hơn; gõ nhầm cũng chỉ có nhận hoặc bỏ qua.
- Người có giá nhận thấp hơn giá khách xin **không bao giờ** được thấy giá khách xin (tin bot, tin nhắc, /pick, thân API). Họ nhận câu thay 56 của 65, {own} = giá nhận. Câu 57 báo khách, nằm trong tin đã đặt. Nguyên văn ở tệp quyết định.
- Gỡ hết tin của mình trong thẻ (không báo thuê): vẫn nhận ở giá khoá, đặt lịch không gãy (chữ 64). Chỉ người đã báo thuê bị chặn (49), kể cả báo rồi xoá. Test `n64_gone`, `n_changed`.
- Giá lúc xin = min tin còn sống của họ trong thẻ lúc đó, lưu một lần. Khoá 5, hạ 4, nâng 6 thì nhận 5, không lưu lịch sử giá. Test `n64_price`.
- 59 hết dùng theo 65: không còn ca người rao thấp hơn được biết giá khách xin.
- Chống lộ áp cho mọi thứ dựng ra từ lúc giá nhận của họ thấp hơn giá xin. Người rao cao đã nhận câu 34 rồi mới hạ: tin cũ không thu lại được, mọi thứ sau đó không có giá xin (SUY RA, đã hỏi điều phối).
- Tin hỏi và tin nhắc dựng chữ lúc gửi, hàng đợi chỉ giữ số căn (ĐÃ ĐỌC `renter/feat_renter_dispatch.py:58-64`): gửi trễ, gửi lại, mời lại đều lấy giá từ hàm của 64.
- CHỜ duyệt chữ, không ghim, không code: dòng trong tin nhiều căn của ca 38 và ca không còn ai rao giá xin (TEXTS-DRAFT A2b).
- **ĐÃ QUYẾT 65 (thay 61), 62, test `n65_words`:** dòng căn rao thấp hơn trong tin nhiều căn, và tin nhắc 12 giờ cho người đó (không có giá).
- **ĐÃ QUYẾT 58 + 64, test `n64_price`, `n65_words`, `n67_rid`:** một môi giới có nhiều tin trong một căn: một lời mời, một dòng, một giá nhận.
- Câu 38: lúc xin giá thấp nhất của họ bằng giá xin, rồi họ tự nâng.
- Tin nhắc 12 giờ của người rao thấp hơn dùng câu 62.
- CHỜ: màn /pick, A5, bản dịch của 57, 62 và hai câu của 65.
- KỸ THUẬT, suy từ 26 + 2.J: khoá căn phát ra trước khi bản chính đổi vẫn phải trỏ về đúng căn, để trả `price_changed`, không được 404 `not_found`. Khoá kho bot khách hiện theo tin đại diện, nên đây là chỗ phải sửa (đo trên bản tham chiếu tạm).
- Trang đề xuất chỉ thấy thẻ của căn: lưu lại thẻ đó phải **giữ mọi bản đã xin xem** của căn, bỏ chọn thẻ thì bỏ hết. Hiện nay `save_shortlist` xoá bản bị ẩn và huỷ lời mời của B (ĐÃ ĐO: hai test đỏ vì `cancelled` và mất B).

Các cửa có thể mở liên hệ (ĐÃ ĐỌC trên `6af238e0`):

| Cửa | Hôm nay | Phải thành |
|---|---|---|
| `renter_schedule.confirm` | nơi duy nhất ghi `contact_released_at`, nhận mọi căn | kiểm đồng ý và căn được chọn trong cùng giao dịch, trước khi ghi |
| `POST /api/renter-viewing/<id>/confirm` | chỉ chuyển `slot_at` | chuyển thêm `agreed_prices`, `listing_ids` |
| Tin bot và tin nhắc sau 12 giờ | nút mở /pick, không có callback xác nhận | cùng một hàm đọc giá đã hỏi; thêm nút chọn căn |
| Màn /pick | hiện giá riêng, chỉ gửi giờ | nhận `agree_price_vnd` từ cùng hàm đó; chọn từng căn |
| Đổi giờ, xác nhận buổi xem | chỉ chạy trên buổi do `confirm` tạo | không đổi |
| Đồng ý kết nối giữa môi giới | cần cả hai phía, chủ ảo của khách không bấm | không đổi, có test giữ |
| `add_contact_intents`, link `k_…` | không có nơi gọi / chỉ tạo nháp và ghim | không đổi |

### 2.O Báo thuê trái nhau (21/11 + ĐÃ QUYẾT 45, 46)
- R = bản đã thuê, L = bản còn trống, hai môi giới khác nhau, cùng căn. `|R.updated_at − L.confirmed_at| ≤ 7 ngày` thì ẩn **cả căn** và báo admin. Phía R không dùng `confirmed_at`, không dùng hàm tính tuổi.
- Không lọc người báo, kể cả bản chép mới đăng 5 phút. Môi giới bị khoá thì không gây tranh chấp.
- Bên Đã thuê: đọc riêng, không theo ô, điểm, ảnh hay tuổi, kể cả trống số phòng. Bên Còn trống: theo tập ứng viên kho (có số phòng theo 74, kể cả thiếu ô khác hay dưới điểm theo 75), không theo tuổi hay số ảnh của căn.
- Hold chỉ tự đóng khi căn hết bản còn sống, không đóng vì căn tụt dưới cửa: **đóng theo trạng thái còn sống, không theo tập ứng viên** (điều phối chốt kỹ thuật 22/11). Không kéo theo việc mở rộng bên Còn trống lúc phát hiện.
  - Đường thật (điều phối chạy hàm thật trên `6af238e0`): sửa và xoá ảnh cho điểm 85 → 68 → 61, vẫn `submitted`, tick đóng hold; trả dữ liệu thì tin lên kho không qua admin. Bước trả ảnh khi đó chưa đi đường của app. Xoá trống ô bắt buộc qua `edit_listing_field` bị từ chối (trừ `photos`).
- Admin bấm Hiện thì chỉ đóng **đúng vụ đó**. Lần báo mới là vụ mới. Thêm người vào nhóm không mở lại vụ đã xử lý.
- CHƯA DUYỆT, không làm: lấy lúc bấm Đã thuê thay `updated_at`.

### 2.P Hai câu bot (ĐÃ QUYẾT 50)
- "Đã đánh dấu chưa chắc. Khi chắc căn còn trống, bấm Còn trống."
- "{n} tin của {tên} đã quá 14 ngày chưa xác nhận. Căn còn trống không?"

### 2.N Vận hành và điều khoản
- **ĐÃ QUYẾT 19:** bật timer kho cùng lần deploy prod, chỉ sau khi Khanh duyệt lên prod. Bây giờ không đổi VPS, không có test.
- **ĐÃ QUYẾT 21:** điều khoản giữ tới trước prod, không code, không hỏi lại trước đó. Bản nháp `.coord/terms/` phải sửa theo 14, 17, 18 trước khi trình lại.

## 3. Đường lên kho và đối chiếu schema

### 3.1 Đường đi
1. Môi giới đăng, tin vào `tg_listings` với `submitted`. **Không cần đồng ý thêm** (quyết định 17/11) và không có thông báo hay dòng trạng thái kho cho môi giới.
2. Mỗi lần đọc: lấy tin còn sống, gom cùng căn, lọc ứng viên (tuổi, khoá, hold), kiểm có bản đủ chuẩn, gộp thẻ, kiểm 5 ảnh, chọn giá, `kho_review.build_entry` (builder duy nhất).
3. Không có bảng tin kho và không thêm. DB Windows và staging không thiếu bảng hay cột so với `core.init_db` (điều phối đo, tôi không đo lại).
4. Phễu Windows 326 → 320 submitted → 308 đủ ô → 30 trên 65 điểm là dữ liệu thử, không dùng để đổi ngưỡng.
5. Môi giới bị khoá: **ĐÃ XÁC MINH** bằng đọc và test. `kho_copies` không lọc, `stock_index` loại qua `unit_pick.py:68-73`, `kho_review.scan` loại ở khoảng dòng 395. `kho_age.tick` gọi thẳng `kho_copies` nên vẫn có thể hỏi hoặc đếm bản của họ (chỉ đọc, chưa đo).

### 3.2 Cờ thú cưng kiểu cũ
`schema.normalize_parsed` chỉ đổi `pet_friendly` khi **không có khoá** `pet_policy` (`core/schema.py:142-152`). Cửa kho còn nhận `pet_policy` rỗng kèm boolean. Vì vậy builder đọc qua `normalize_parsed` **và** `listing_rules.listing_pet_policy`. Test cả hai dạng. Dữ liệu thật hiện 0 ca.

### 3.3 Giá điện, nước kèm đơn vị
Thêm `water_unit`, `electricity_unit` vào thẻ, trống thì không có khoá. Đơn vị có sẵn: `per_kwh`, `per_m3`, `state_price`, `per_person`, `included`. `kho-data.js:206-207, 230-231` đang luôn gắn /kWh và /m³, và so sánh "rẻ nhất" giữa các đơn vị khác nhau: sửa sau khi duyệt mẫu. Windows có 10 tin dính, staging 4.

### 3.4 Không tin `missing_fields`
Cửa tính lại từ `parsed` mỗi lần đọc. Windows có 12 tin cũ và staging 1 tin thiếu ô mà `missing_fields` rỗng.

### 3.5 Xoá một ô bắt buộc của tin đang hiện
Status vẫn `submitted`. Đứng riêng thì rời kho ngay. Căn còn bản đủ chuẩn thì bản đó ở lại với vai trò bản thiếu và vẫn được tính giá. Nó là bản đủ chuẩn duy nhất thì cả căn rời.

### 3.6 Ảnh thấy được (SUY RA từ quyết định 10, không phải Khanh quyết)
Chỉ ảnh có `web_url` được đếm cho mức 5 ảnh, chung cho hai cửa, vì `/kho` chỉ hiện được ảnh đó. Tin chưa được đẩy ảnh lên kho ảnh sẽ chờ. Fixture cũ chỉ có ảnh Telegram sẽ rỗng kho.

### 3.7 Một cửa: đã quyết, xem 2.K.
### 3.8 Ngày cập nhật: đã quyết, xem 2.H.

### 3.9 Bảy trường của mẫu đã duyệt (ĐÃ QUYẾT 20)
`view`, `lease_type`, `pay_months`, `foreigner_ok`, `ev_policy`, `property_subtype`, `house_floors` (chỉ nhà và villa). Cùng luật điền và hợp. Đường, toà, căn, số nhà, SĐT luôn kín.

## 4. Hợp đồng dữ liệu và API

### 4.1 Thẻ công khai
- `id` là bản chính. `price_vnd` là giá chính. `copies` là số ứng viên của căn. `price_counts` và bảy trường theo 2.E, 3.9.
- `other_prices`, `suspect_prices`, `water_unit`, `electricity_unit`: không có thì không có khoá.
- `updated_at` theo 2.H. Hình dạng còn lại giữ nguyên.

### 4.2 Không có API duyệt giá
Không có `db/kho_price.py` kiểu giữ/duyệt, `pending`, `decide`, `/api/admin/khoprice`. Nhãn là hàm thuần tính lúc đọc.

### 4.3 Nguồn gốc: `db/kho_sources.py`
- `current(admin_id, listing_id, path=None, now=None)` nhận id của bất kỳ bản nào, trả
  `{entry_id, fields:{field:[{value,listing_id,broker_id}]}, photos:[{ref,listing_id,broker_id}], prices:[{price_vnd,listing_id,broker_id,state}]}`, `state` là `main` hoặc `other`, thêm `suspect: true` khi bị ghi nhãn.
- `history(admin_id, listing_id, path=None)`: các ảnh chụp tăng dần, có `recorded_at`.
- `GET /api/admin/khosources?id=` trả `{current, history}`.

### 4.4 Ràng buộc kỹ thuật
- Code đường đọc mới **không gọi hoặc định nghĩa `_now(now)` có tham số**: thế giới test CB3 thay mọi `db.*._now` bằng đồng hồ không tham số. Dùng tên khác, ví dụ `_moment(now)` với `time.time()`.
- Gom trên mọi tin sống ở mỗi lần đọc có rủi ro tốc độ. Phải đo trên bản sao dữ liệu trước khi deploy.

### 4.5 Giá đã hỏi và đã đồng ý
- Bảng mới, chỉ thêm: `renter_ask_prices(request_id, broker_id, listing_id, quoted_price_vnd, own_price_vnd, asked_at, agreed_price_vnd, agreed_at, PRIMARY KEY(request_id, broker_id, listing_id))`. Ghi trong giao dịch của `ask`. Không dùng cột của shortlist vì lưu shortlist xoá dòng. Xoá hồ sơ khách phải xoá bảng này.
- **Quyết định 64:** `own_price_vnd` = giá thấp nhất của chính môi giới trong thẻ lúc `ask` (tên cột do người viết đặc tả đặt), ghi một lần như `quoted_price_vnd`.
- Người nhận thấp hơn giá xin: `agree_price_vnd` = giá nhận theo 64. Nâng từ giá khoá trở lên thì giá nhận không đổi, không phải 409; hạ dưới giá khoá thì 409, màn tải lại. Hạ rồi nâng lại: theo công thức 64, không lưu lịch sử giá.
- **Điều phối chốt kỹ thuật 22/11:** bấm từ màn cũ khi tin đại diện vừa bị gỡ: giá nhận không đổi thì nhận; đổi thì `price_agreement`, màn tải lại, không ghi gì. Không 404 chỉ vì tin đại diện bị gỡ. Người đã báo thuê vẫn bị chặn (49).
- **Mặc định kỹ thuật (dòng 26 của bảng mục 10, không phải quyết định 26; điều phối xác nhận):** mời lại không dùng lại đồng ý cũ; mỗi lần xác nhận gửi `agreed_prices`, không thêm tin hay bước hỏi; giá khoá giữ nguyên.
- `/pick`: mỗi căn có `listing_id`; có `agree_price_vnd` khi cần đồng ý; `price_vnd` vẫn là giá của chính họ.
- **`listing_id` mà /pick phát ra luôn là một bản lúc khách xin** (điều phối chốt kỹ thuật 22/11). Bản đăng sau lúc xin chỉ được kéo giá nhận xuống, không làm id đại diện.
- Xác nhận: `agreed_prices: {listing_id: giá}`. Thiếu hoặc sai: 409 `{"error":"price_agreement"}` (sai dạng được phép 400), **không ghi gì**. Đúng: ghi giá đã đồng ý trong cùng giao dịch mở liên hệ.
- Hàm `confirm(..., agreed_prices=None)` tự từ chối, không dựa vào route.
- **Quyết định 22:** `quoted_price_vnd` = giá thẻ lúc `ask`, ghi một lần cho mỗi (yêu cầu, môi giới, tin). Bấm lại, lưu lại, gửi lại giờ không ghi đè. /pick, tin bot, tin nhắc, kiểm đồng ý đều đọc cột này, không tính lại từ giá hiện tại.
- **Quyết định 23:** thân xác nhận thêm `listing_ids: [id, …]` = căn B nhận. Hàm `confirm(..., agreed_prices=None, listing_ids=None)`.
  - Thiếu trường hoặc `None` = mọi căn của B trong yêu cầu. `[]`, sai dạng, căn không được hỏi: 400 hoặc 409, không ghi gì.
  - ĐÃ ĐỌC: `webapp/server.py` đã kiểm sở hữu khoá `listing_ids` ở mọi route (404 với tin người khác) nhưng **cho qua tin của chính B mà khách không xin**, và bỏ qua `[]`, `""`. Hàm phải tự kiểm vì bot cũng gọi được.
  - Chỉ đòi đồng ý cho căn được chọn và có giá đã hỏi. Giờ đã có người lấy: 409, không được bỏ căn nào trước khi trả lỗi.

## 5. Bảng ca biên

"Căn" nghĩa là căn đã có bản đủ chuẩn và đủ 5 ảnh, trừ khi dòng ghi khác.

| Bản | /kho | Kho bot khách | Đề xuất | Giá thị trường |
|---|---|---|---|---|
| đủ chuẩn, còn trống | vào | vào nếu khớp | như cũ, gom chung | đếm một lần |
| trống số phòng (74) | không nối, không giá, không ảnh | như /kho | không đổi (74 không áp) | không có ô, không làm cầu |
| thiếu ô khác hoặc ≤65, trong căn (75) | được làm giá, góp ảnh, góp ô | như /kho | như cũ | một lần, giá thấp nhất của căn (2.I, điều phối quyết kỹ thuật) |
| thẻ gộp vẫn thiếu ô hoặc ≤65 (75) | không | không | vẫn được đề xuất | đếm (17) |
| căn có 4 ảnh thấy được | không | không | vẫn được đề xuất | đếm (17) |
| căn 5 ảnh do gộp, không bản nào đủ 5 | vào | vào | như cũ | một lần |
| bị khoá | không giá, không ảnh, không ô; vẫn làm cầu nối | như /kho | như cũ | không tính (76); vẫn làm cầu nối (suy ra) |
| im từ 19 ngày, đã hỏi, hỏi muộn hay chưa từng hỏi | không | không | như cũ; đã ghim thì giữ | đếm (17) |
| dưới 19 ngày, đã hỏi hay chưa | vào | vào | như cũ | vào |
| đang hold | cả căn rời | như /kho | như cũ | đếm (17), chưa có test riêng |
| uncertain | không | không | như cũ | đếm, trùng thì một giá (17) |
| đã thuê, nháp, chờ bổ sung, không giá | không | không | như cũ | không đặt giá |
| giá bị ghi nhãn | hiện kèm nhãn, góp bình thường | như /kho | như cũ | đếm |
| cùng môi giới, trùng ≥2 ảnh (kể cả "Vẫn tạo mới") | một thẻ | một | một giá | một lần |
| cùng môi giới, trùng 1 ảnh, chưa chung thẻ | hai thẻ, chờ chấm | hai | hai | hai |
| nhãn Khác căn | hai thẻ | hai | hai | hai |

Ca của "Xin xem" (X: A 11, B 12; Y: B 9):

| Ca | B được mời | Kết quả |
|---|---|---|
| A đổi 10,5 / 11,5 / cho thuê mất, trước hoặc sau khi khách gửi giờ | 11 | đồng ý 11 là xong, không hỏi lại |
| gửi 10,5 hay 12 làm giá đồng ý | 11 | từ chối, không ghi |
| chọn Y | – | chỉ lịch Y; A còn được hỏi X |
| chọn X + đồng ý 11 | 11 | chỉ lịch X |
| chọn X, Y mà thiếu đồng ý | 11 | từ chối cả lượt, vẫn bấm lại được |
| không chọn căn nào | – | không nhận khách |
| bấm lặp, hai bấm cùng lúc | – | một lựa chọn thắng, cái kia 409 |
| người khác bấm | – | không ghi gì |
| giờ đã bị lấy | – | 409, X và Y còn nguyên |

## 6. Tệp được sửa và chia lượt

Tiền tố `t:` = `tests/acceptance/kho_rule/test_kr_`. Mỗi lượt chạy tệp của nó và của lượt trước.
Người code không được sửa test. Lỗi ở test thì báo người giữ test.

| Lượt | Việc | Tệp được sửa | Tệp test | Ca chấm |
|---|---|---|---|--:|
| 1 | đọc kho, nhãn, gom rồi lọc, tuổi, trái nhau, ngày, nguồn, số admin, trạng thái, hai câu 50 | `db/same_home.py` (nhánh cùng môi giới theo 73; nhánh khác môi giới chỉ điều kiện phòng của 72), `db/same_unit.py`, `db/unit_pick.py`, `db/public_stock.py`, `db/kho_review.py`, `db/kho_age.py`, `db/kho_sources.py` (mới), `db/listings.py`, `db/listing_rules.py`, `db/core.py`, `geo/market.py`, `webapp/kho_public.py`, `webapp/api_admin.py`, `webapp/server.py`, `listings/feat_stale.py`, `broker_clients/feat_match.py`; không tạo `db/kho_price.py` | `t:` `ab_price c_incomplete d_label d_review efh_card g_sources i_market j_links k_read mock_fields o_conflict p_status photos schema updated` (346); `b54_rules` (58), `b54_table` thẻ /kho (12); `a66_merge` (47), `a66_doors` trừ kho bot khách (4) | 467 |
| 2 | một cửa bot, hỏi lại khi giá đổi, đồng ý giá, chọn căn, tin đã đặt, đại từ, chặn người đã báo thuê, nhãn 36 | `renter/renter_stock.py`, `renter/renter_offers.py`, `renter/renter_schedule.py`, `listings/write_core.py` (chỉ một tham số của câu r), `renter/renter_notify.py`, `renter/renter_text.py`, `renter/renter_profile.py`, `renter/feat_renter.py`, `renter/feat_renter_outbox.py`, `renter/feat_renter_dispatch.py`, `db/renter.py`, `db/brokers.py`, `webapp/api_renter.py`, `webapp/server.py`, `webapp/static/v2/api2.js`, `webapp/static/v2/pages-schedule.js` (màn /pick, gửi `agreed_prices`), `webapp/static/v2/pages-kho.js`, `webapp/static/kho/*` | `t:` `i_renter j_renter k_doors n_changed n_consent n_message n_pick n_quote one_gate` (274); `b54_table` trừ thẻ /kho (41), `b54_renter` (15); `n64_price` (60), `n64_silence` (72), `n65_words` (51), `n67_rid` (21), `a66_doors` kho bot khách (2) | 536 |

Số ở bảng là của 3C. Cộng lượt 3D (`ROUND3D-CASES.md`):

| Lượt | Ca cũ sau sửa | Tệp mới | Tổng | CHỜ 11 ô | Giao được |
|---|--:|---|--:|--:|--:|
| 1 | 467 | `a72_bedrooms` 80, `a73_copies` 56, `a74_bedrooms` 211, `b68_rules` 146, `refwd_control` 3, `a73_doors` trừ kho bot khách 10, `b68_doors` /kho 6, `a75_card_gate` 30, `b76_banned_market` 10 | 1.019 | 0 | 1.019 |
| 2 | 537 | `a74_ask` 6, `n64_gone` 119, `a73_doors` kho bot khách 5, `b68_doors` kho bot khách và giá xin 12 | 679 | 0 | 679 |

1.019 + 679 = **1.698 ca = 1.244 đỏ + 454 xanh** trên bản sạch (23/11): 1.658 cũ, thêm 40 ca của 75–76 và câu t, hai ca đổi tên. 14 ca từng CHỜ đã soát theo 75 (`ROUND3D-CASES.md`): giữ 13, sửa 1.
### Điều phối chốt kỹ thuật q, r (22/11, không phải lời Khanh)

**q. `db/same_unit.py` ở lượt 1, phạm vi hẹp.** `Snapshot` luôn chấm khác môi giới và `_Listing` không có `raw_text`,
`building_name` mà 73 cần. Câu "same_unit giữ nguyên" chỉ nói về cách nối và về số phòng.

- Được sửa: dữ liệu `Snapshot`/`_Listing` nạp thêm và ngữ cảnh để `same_home` chấm nhánh cùng môi giới theo 67/73. Đọc một lần mỗi lượt gọi.
- Không được sửa: chỉ nối trong id đưa vào, chỉ đọc nhãn giữa các id đó, thứ tự nối, cách chặn của nhãn Khác căn, `COMMON_BROKERS`.
- Luật phán nằm ở `same_home`. Nơi dùng theo 2.I. Cần hơn thì dừng và báo.

**r. `listings/write_core.py` ở lượt 2, một thay đổi hẹp.** Bỏ id đã gỡ thì lịch mất căn (danh sách rỗng vẫn lưu được);
gọi thẳng `create_viewing` thì bỏ qua luật giờ, khách và lần chạm khách. Cả hai cách đều không nhận.

- `schedule_viewing(..., own_deleted_listing_ok=False)`: khi bật chỉ nhận thêm tin **đã gỡ** của chính `broker_id`
  (tên tham số do người viết test đặt theo cờ cùng tên của route). Không đổi `gate.usable_listing`, `owner_of`.
- Chỉ `renter_schedule.confirm` bật, **sau khi** tự kiểm mọi id của `listing_ids` và mọi khoá của `agreed_prices` thuộc
  lời mời này (căn và bản lúc khách xin) và đã chặn theo 49. `write_core` không chặn hộ 49: tin đã cho thuê vẫn lưu được.
- `webapp/server.py`: cờ `own_deleted_listing_ok`: trong luồng lịch xem chỉ gắn route POST confirm; POST /api/share giữ nguyên như SHARESENT (điều phối quyết 23/11). Cổng máy: đúng 2 route có cờ (share + confirm), không hơn. Khoá của `agreed_prices` không qua lớp sở hữu.
- Lịch lưu đúng các id đã nhận, kể cả đã gỡ. Kiểm bằng dòng `viewings`: tin nhắc trước giờ xem tự lấy shortlist khi
  danh sách rỗng nên không lộ lỗi.

- Hai lượt, không ít hơn: lượt 2 dùng thẻ, nhóm và cửa của lượt 1. Không chạy song song vì cùng sửa `webapp/server.py`.
- 7 tệp db nháp chưa commit của Codex không đạt. **Không xoá, không reset:** để nguyên ở cây cũ. Codex làm ở worktree mới từ HEAD đã commit.
- Test lượt 3D đã có. Danh sách tệp được về kỹ thuật sau q, r. Hết mốc chờ: 75 trả lời câu 11 ô (23/11). Lượt 1 và 2 **deploy cùng nhau**. 55–67 đã có test lượt 3C, phải xanh trước khi merge.
- **Trước khi xin merge bắt buộc** ca đầu-cuối bằng tin và ảnh RID thật xanh: `test_kr_b54_table.py`, `test_kr_n67_rid.py`.
- `broker_clients/feat_match.py`: hết mốc chờ (điều phối 22/11, hash OPSACT `ff6f1543`). Main nay `0827e8ef` (OPSACT 2c, điều phối báo 23/11). Worktree Codex **đưa main `0827e8ef` vào trước khi code**; từ `c76ec97b` tới đó main không sửa tệp nào của hai lượt (đo 22/11 tới `ff6f1543`, đo lại khi mở worktree).
- `_judge_cross_broker`: chỉ thêm điều kiện số phòng của 72, ngoài ra không sửa.

**ĐÃ QUYẾT 77 (Khanh 23/11 ~03:30 VN, "Duyệt 2 làm 3"; điều phối chuyển, đã đọc trong tệp quyết định):**
- Mẫu căn nhiều giá A1–A6 `ui/mock-kho-gia-2026-11-22/` **ĐÃ DUYỆT nguyên trạng**, chép từ cây điều phối, không sửa tệp mẫu. sha256 bắt đầu: ba be96b7bd, gan c40c9ac1, list 8af75898, mot 748378e3, nham 0b51677b, sheet-1 d744e14f, sheet-2 70739ffd, xa 04109918.
- Code trang kho theo mẫu này ở lượt có tệp trang kho (mục 6). Màu chỉ qua token `tokens.css`, không hex.
- Hai lỗi /pick trên main được sửa ở **lượt 2** (cùng `webapp/server.py` và trang /pick): tiêu đề bị che; ô giờ đang chọn không tô. Test đỏ trước cho từng lỗi, chụp 390px trước/sau.
- **CHƯA DUYỆT, không code:** mẫu /pick v2 (23 màn, `ff479843`) và câu chữ kèm theo.
- Thứ tự không đổi: lượt 1 nộp điều phối trước, rồi mới mở lượt 2.
- Không sửa: luồng nhập tin, hành vi `db/matching.py`, `QUALITY_MIN`.

### Hợp đồng kỹ thuật cho 26, 40, 41, 44 (người viết test đặt, **Khanh chưa quyết tên trường**)

- `POST /api/renter/stock/<rid>/ask` nhận thêm `seen_prices: {key: giá khách thấy}`. Thiếu thì như cũ.
- Căn có giá khác thì **không gửi căn đó**, các căn khác vẫn gửi. Trả 200 kèm `price_changed: [{key, câu đã duyệt, "Có", "Không"}]` (tên trường: điều phối quyết kỹ thuật; không phải `changed`, vì chữ đó mang nghĩa khác ở API khác). Tên trường của câu và hai nút không ghim.
- "Có" trong app là gửi lại đúng key đó với giá mới. Bot gửi cùng câu kèm hai nút. Lúc bấm giá lại khác thì hỏi lại.

## 7. Migration và lùi bản

- Chỉ thêm: bảng ảnh chụp nguồn, bảng `renter_ask_prices`, cột `public_updated_at`, và chỗ ghi "ca trái nhau nào đã được xử lý" nếu khoá hiện tại không đủ. **Không có bảng quyết định giá.**
- Không viết lại dữ liệu, chạy lại được. Bảng tuổi không đọc được thì không hiện tin quá hạn và không thả căn đang giữ vì trái nhau.
- Trước deploy phải đo trên bản sao: số căn rời kho vì 5 ảnh, số tin ẩn ngay vì im từ 19 ngày, số căn bị giữ vì trái nhau theo mốc 45, số giá bị dán nhãn, thời gian đọc kho. **Chưa ai đo.**
- Lùi code: bảng và cột thừa vô hại. Hành vi quay về cũ, gồm: nhận lại `shown_set`, bỏ nhãn và các giá khác, so sai mốc báo thuê, mở lại cửa rộng của bot, bỏ mức 5 ảnh, tin quá 19 ngày chưa được hỏi hiện lại, B xác nhận không cần đồng ý và nhận mọi căn trong shortlist.

## 8. Test cũ sẽ mâu thuẫn (không sửa; dự đoán từ đọc và phép dò fixture, **chưa chạy**)

**Mức 5 ảnh là nhóm lớn nhất.** Fixture mặc định có 4 ảnh:
- `kho_public/kho_public_harness.py:58` (`photos=4`): 8 tệp test, kể cả `test_kho_start`, `test_api`, `test_public_stock`.
- `khoreview/khoreview_harness.py:115, 139` (bù tới 4): 8 tệp test.
- `khodate/test_khodate.py:60` (4 ảnh).
- Ba bộ có tổng 181 hàm test; hàm nào cần tin nằm trên kho sẽ đỏ, số chính xác chưa đo. Sửa fixture lên ≥5 ảnh (có `web_url` nếu 3.6 được duyệt) là việc của người giữ test. `test_xb2_xt2.py::test_public_title_and_public_stock_never_print_it` dùng 2 ảnh nên có nguy cơ xanh rỗng.

**Một cửa** (fixture `home`, `poor` 40 điểm, `good` 52 điểm, đã dò trong pytest, đều không qua cửa):
- `kho/test_kho.py`: các test tồn kho, xếp giá và nhóm thiếu, trang, "Xin xem", tin hai giờ, lưới và ô chọn trên điện thoại. Hai test về nhóm thiếu (`…poor_listings_last`, `ask_poor_homes_go_straight_in…`, `phone_data_state_order_incomplete_heading…`) bị thay hẳn luật.
- `kho/test_kho_cap.py`: cả hai. `kho/test_market_lines.py`: các test tin hai giờ dùng `good()`.
- `c2/test_c2_decided.py`: ba test thẻ kho (dòng 141, 158, 169). `c2/test_c2_hub_api.py::test_kho_row_shows_the_matching_count`.
- `offerdedup/test_kho_real_photos.py`: cả sáu. `offerdedup/test_offers_dedup.py::test_the_offers_page_and_the_stock_show_the_same_price_for_the_home`.

**Bỏ đổi tin hiện bằng tay:**
- `khoreview/test_pair.py::test_shown_default_is_the_lowest_price_and_can_be_switched`.
- `khoreview/test_publish.py`: `test_shown_override_changes_the_kho_entry`, `test_old_link_and_start_code_follow_the_home`, `test_old_link_survives_the_old_copy_leaving`, `test_unmerged_copy_is_its_own_entry_again`. Ý định về link vẫn đúng, cần viết lại bằng bản rẻ hơn.

**Khác:**
- `khoreview/test_api.py::test_human_labels_that_contradict_are_409`: chờ id nhỏ khi hoà, nay bản mới hơn thắng.
- `kho_public/test_public_stock.py::test_nothing_that_identifies_a_contact_leaves`: bộ dò 8 chữ số bắt `other_prices`.
- `test_an_ineligible_cheaper_copy_does_not_become_the_contact`: theo 54 và 2.C, bản thiếu được làm giá chính. Kết quả phụ thuộc số căn để so, soát ở lượt fixture.
- `kho_public/test_api.py::test_a_second_request_inside_the_cache_window_does_not_regroup`: ghim bộ đệm 60 giây. **Điều phối quyết kỹ thuật: giữ nguyên**, vì lúc gửi yêu cầu đã kiểm lại giá theo 26/40/41. Không viết test mới.
- `khoreview/test_age.py` ghim câu bot cũ, trái quyết định 50 (tìm bằng grep, chưa chạy).
- Test nào dựa vào `confirmed_at` của bên báo thuê, hoặc coi tin ngoài cửa không được hỏi, trái 45 và 2.C: cần soát `khoreview/test_age.py`.
- `khoreview/test_age.py`, trái quyết định 13 (kết luận khi đọc, chưa chạy; dựng tin 20 hoặc 40 ngày rồi đòi còn hiện):
  - `test_ask_opens_for_due_copies_only_and_sends_nothing_at_once`: đòi tin 20 ngày vừa hỏi còn trên kho.
  - `test_remind_once_then_hide_after_three_days`: đòi tin 20 ngày còn hiện tới hỏi +4.
  - `test_age_dashboard_counts`: đòi tin 20 và 40 ngày là `new`, chờ, chưa ẩn.
  Cách sửa của người giữ test: dựng các tin đó ở tuổi 14,01. Các test còn lại của tệp vẫn đúng ý nếu tick tiếp tục hỏi và nhắc tin đã ẩn.

**Thêm do 14, 17, 18, 22, 23 (tệp tìm bằng grep, chưa mở từng hàm, chưa chạy):**
- Lượt 1: ba bộ 5 ảnh ở trên, `test_kho_rawwords`, `test_kho_page`.
- Lượt 1: test admin kho đọc `shown`.
- Lượt 2: test nào xin xem một căn nhiều giá rồi xác nhận không có `agreed_prices`. Cần soát `cb3/test_cb3_{after,gate_r4,pick,polish,privacy,timing,ui}`, `c2`, `contactlog`, `s5s12`, `s8`, `s9`, `s9one`, `viewdone`, `renterfix1`, `ruifix15`, `ruifix16`, `sec1`, `secfix15`, `offerdedup/test_kho_real_photos`, `tests/test_backend_hardening.py`. Đây là danh sách cần soát, không phải danh sách sẽ đỏ.

### Kế hoạch lượt sửa fixture riêng (chỉ kế hoạch, lượt 2 không sửa tệp nào trong đó)

Đếm bằng `ls` và grep trên `850341d0`: **26 tệp test + 2 harness = 28 tệp**.
26 = kho_public 9 (dòng trên ghi 8, đếm lại theo import harness là 9) + khoreview 8 + khodate 1 + kho 3 + c2 2 + offerdedup 2 + xbroker2 1.
Danh sách "cần soát" của lượt 2 nằm ngoài 28 tệp này.

| Bước | Khi nào | Người | Việc | Cổng |
|---|---|---|---|---|
| 1 | trước Codex lượt 1 | người giữ test | chạy 28 tệp trên nền, ghi đỏ/xanh từng ca | có bảng nền |
| 2 | cùng lúc | người giữ test | chỉ nâng fixture: ≥5 ảnh có `web_url`, đủ 12 ô và >65 điểm cho tin cần trên kho, tuổi 14,01 cho ba test tuổi | chạy trên code cũ: không ca xanh nào thành đỏ, trừ ca nêu tên |
| 3 | sau lượt 1 xanh | người giữ test | test trái quyết định (đổi tin hiện bằng tay, nhóm thiếu, hoà id nhỏ) viết lại theo quyết định, ghi số quyết định cạnh từng ca | báo từng ca trước / sau |
| 4 | sau lượt 2 xanh | người giữ test | soát danh sách lượt 2, thêm `agreed_prices` chỉ ở ca thật có lệch giá | ca một giá không đổi thân gửi |
| 5 | trước gộp | máy | chạy 28 tệp + danh sách cần soát + tầng nhanh | 0 đỏ mới |

Không được: hạ 5 ảnh, hạ 65 điểm, bỏ khẳng định, thêm skip/xfail, hay để người code sản phẩm sửa các tệp này.

## 9. Chờ chủ dự án

| Mục | Trạng thái |
|---|---|
| Môi giới bị khoá trong bảng giá khu | **ĐÃ QUYẾT 76: không tính** |
| Mốc báo thuê | đang theo 45 (`updated_at`); đề xuất đổi chưa duyệt |
| Hạ dưới giá khoá rồi nâng lại (5, 4, 6): công thức 64 ra 5, câu 65 ghi thấp nhất đã đăng là 4 | chờ điều phối, đề xuất theo công thức |
| Tin nhiều căn: ca 38, và ca không còn ai khác rao giá xin, dùng dòng nào | chờ chữ, dòng A2 sai sự thật ở hai ca này |
| Chỗ đặt và bản dịch nhãn, /pick, A5, bản dịch của 57, 62, 65, câu thay `kho.lowest_shown` | chờ mẫu và câu chữ |
| Nút gỡ tin khỏi kho | chưa duyệt, không làm |
| 19 timer, 21 điều khoản | đã quyết, làm trước hoặc cùng prod |

## 10. Còn mở

- **Cầu nối qua môi giới bị khoá: ĐÃ TRẢ LỜI** (điều phối 22/11, luật 8): theo 2.0, tin của họ vẫn làm cầu nối, không góp gì khác. Bản rà dòng 135 đã đính chính. Test: `b54_rules`, `b54_renter`.
- **ĐÃ TRẢ LỜI 22/11:** ô trung vị (68); từ 4 tin (73); gỡ hết tin (chữ 64); chiều so (min hai chiều, theo 73).
- **Chờ điều phối, không ghim:**
  (g, h, i, k đã trả lời 22/11: xem 2.0 và 2.M.)
  (l, m, n, o đã trả lời 22/11: xem 2.0.)
  (p đã trả lời 22/11: bỏ 2.0 mục 5 và một ca; xem 2.0.)
  (11 ô còn lại: ĐÃ QUYẾT 75, cổng trên thẻ gộp.)
- `offer_pairs` nguồn lf không lọc phòng và chưa có nơi gọi: lượt nối late fusion phải lọc.
- **Trước khi xin merge, bằng hàm thật trong pytest:** cặp đã chấm ra 36 đúng/3 sai khi bỏ bản trống phòng (74); 2–6 bản giống nhau đều gộp; khác số căn không gộp; đếm cặp 1 ảnh phải chấm; đếm thẻ còn lẫn phòng (bản viết lại, chỉ luật F: 84 về 0).
- **Việc mở ngoài lô này, chưa tự kiểm:** báo khi job tuổi dừng.

Các câu dưới là **mặc định kỹ thuật, Khanh chưa quyết**, không ghim thêm test.

| # | Câu hỏi | Mặc định |
|---|---|---|
| 5 | A1–B–A2 nối hai tin của một môi giới? | **ĐÃ QUYẾT 63 + 66:** một thẻ; không cần người nối khi trùng ≥2 ảnh |
| 8 | Đề xuất kéo bản rẻ chưa đề xuất vào? | không |
| 9 | Admin chọn A/B trên danh sách? | lựa chọn thắng phép hợp |
| 10 | Lưu lựa chọn trùng mặc định? | có |
| 11 | Cặp "có thể" dính bản thiếu vào hàng chấm? | có, nếu một phía đủ; bản trống số phòng: không (74) |
| 12 | Luật F nối qua bản đã thuê? | không |
| 13 | Độ mịn nguồn gốc? | tick khi đổi + lúc xin xem |
| 15 | Máy tự điền `web_url` là cập nhật? | không |
| 16 | Ảnh chưa băm? | trùng theo URL |
| 20 | Môi giới bị khoá trong bảng giá khu? | **ĐÃ QUYẾT 76:** không tính |
| 21 | Khách thấy giá nào ở lịch? | giá đã đồng ý |
| 22 | A và B cùng nhận một căn ở hai giờ? | cho cả hai như hiện nay |
| 25 | B tự hạ dưới giá đã hỏi? | **ĐÃ QUYẾT 55–57, 64, 65**, test `n64_price`, `n65_words` |
| 26 | Mở lại lời mời có dùng lại đồng ý cũ? | không |
| 27 | Xin xem căn có trên 5 môi giới? | đo trước |

## 11. Mẫu và câu chữ

Bốn tấm đã duyệt trong `ui/mock-kho-lf-2026-11-22/shots/` (SHA256 8 ký tự đầu): kho-1 `32ebe9de`, kho-2 `a58ddb95`, dashboard-1 `7657d60f`, dashboard-2 `add6005d`.

| Còn hiệu lực | Tấm |
|---|---|
| Thẻ: giá, "Còn được rao ở…", ngày. Chi tiết: "Các mức giá", số tin mỗi mức, "Gộp từ N tin đăng", "Xin xem" | kho-1 |
| Lưới ô đủ bảy trường và đơn vị điện nước, tiện ích, điểm nổi bật | kho-2 |
| Trang Quản trị, Chấm căn và ba nút | dashboard-1 |
| Căn đã gộp, nguồn từng mức và từng ô, không có nút đổi tin hiện | dashboard-2 |

**Hết hiệu lực theo 47, 51, 53:** mọi phần Duyệt giá, hàng chờ giá, "giữ", câu gom căn giữ giá trong dashboard-1 và dashboard-2. Không dựng các phần đó.

Câu đã duyệt, test ghim bản vi (nguyên văn ở `TEXTS-DRAFT.md`):

| Quyết định | Câu | Test |
|---|---|---|
| 26, 40 | hỏi lại khi giá đổi, "Có" / "Không" | `n_changed` |
| 38 | môi giới tự nâng giá sau khi khách bấm | `n_changed` |
| 34 | A4, tin nhắc | `n_changed` (ca tự nâng giá) |
| 34 | A1, có người rao thấp hơn | chỉ gửi người rao cao hơn giá chính; `b54_table` ghim con số |
| 65 (thay 56) | gửi người có giá nhận thấp hơn giá khách xin | `n65_words`, `n67_rid` |
| 57 | báo khách khi giá nhận thấp hơn giá xin | `n65_words`, `n67_rid` |
| 64 | khoá giá lúc xin, sửa hay gỡ bớt tin | `n64_price`, `n64_silence` |
| 66, 67 | gộp cùng môi giới, 1 ảnh chờ chấm | `a66_merge`, `a66_doors` |
| 65 (thay 61) | dòng căn rao thấp hơn trong tin nhiều căn | `n65_words` |
| 62 | tin nhắc 12 giờ cho người rao thấp hơn | `n65_words`, `n67_rid` |
| 35 | A2 đầu tin, dòng căn thường, hai nút | `n_changed`; dòng lệch giá chỉ cho người rao cao hơn giá chính |
| 36 | nhãn nhiều môi giới | `n_changed` (kiểm tĩnh: chữ có trong kho được phục vụ) |
| 39 | căn không nhận, trong tin đã đặt | `n_changed` |
| 50 | trả lời Chưa chắc, tin nhắc tuổi | `p_status` |

Chưa duyệt, **test không ghim**: chỗ đặt và bản dịch nhãn "giá có thể sai" và nhãn 36, /pick (A5), bản dịch của 57, 62, 65, giá đã đồng ý phía khách, kho rỗng, bản en/ru/zh/ko của các câu mới, câu báo trái nhau khi không có địa chỉ web.

Mẫu mâu thuẫn luật, nêu để hỏi, không tự đổi chữ: "Môi giới nhận khách: Môi giới A" không còn đúng khi mọi người đang rao đều được hỏi (36). `kho.lowest_shown` "Giá thấp nhất đang hiện" sai theo 54, **hết hiệu lực**. Câu thay "Giá đang hiện ở trên" chờ Khanh duyệt: test không ghim, Codex không dùng.

## 12. Kết quả chạy test trên code hiện tại

### Bổ sung câu r (lịch xem tin đã gỡ), đo 22/11/2026

Code sản phẩm: `git archive 9d619f06`, không có bản nháp. Không ca cũ nào đổi màu.

| Phép cộng với 3D | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| Nền 3D | 1.604 | 1.162 | 442 |
| Thêm `n64_gone` | +54 | +50 | +4 |
| **Nay** | **1.658** | **1.212** | **446** |

### Lượt 3D (câu 68, 71–74, gỡ hết tin), đo 22/11/2026

Code sản phẩm: `git archive 7459bf0c`, không có bản nháp, chép đè test của cây này. Phiên chính chạy lại.

| Phép cộng với 3C | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| Nền 3C | 1.003 | 823 | 180 |
| Bỏ, đổi tên | -6 | -6 | 0 |
| Thêm | +607 | +347 | +260 |
| Đổi kỳ vọng theo 68 | 0 | -2 | +2 |
| **Nay** | **1.604** | **1.162** | **442** |

### Lượt 3C (câu 55, 57, 58, 62–67), đo 22/11/2026

Code sản phẩm: `git archive ff479843`, không có 7 tệp nháp, chép đè test của cây này. Cả thư mục, 313 giây.

| Phép cộng với 3B | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| Nền 3B (đo lại trên `ff479843`) | 746 | 572 | 174 |
| Bỏ 2 ca trái 66 (đổi tên) | -2 | 0 | -2 |
| Thêm 2 ca thay | +2 | +2 | 0 |
| Sửa `price_gap_is_not_reported` theo 66 | 0 | +1 | -1 |
| Thêm 7 tệp 3C (1 harness, 6 tệp test) | +257 | +248 | +9 |
| **Nay** | **1.003** | **823** | **180** |

0 lỗi, 0 bỏ qua. Ngoài các dòng trên, không ca cũ nào đổi đỏ/xanh.
9 ca mới xanh sẵn: 7 đối chứng có tên `control`; 2 ca chặn gộp thừa hoặc ghim thứ tự nối
(`a66_the_area_prices_group_the_same_way[one_photo]`, `a67_a_same_label_is_joined_before_the_photos`).

Bản tham chiếu tạm (không phải code sản phẩm): 257/257 ca mới và 17 ca sửa xanh.
216 ca cũ không sửa vẫn đỏ trên bản đó vì nó không dựng phần của chúng; so với bản tham chiếu 3B không ca nào từ xanh sang đỏ.

### Lượt 3B (câu 54), đo 22/11/2026

Code sản phẩm: bản chép sạch `git archive 5aee5fe0`, không có 7 tệp nháp, cộng test và tài liệu của cây này. Cùng lệnh với 3A, 223 giây.

| Phép cộng với 3A | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| Nền 3A | 620 | 449 | 171 |
| trong đó 214 ca soát lại, giữ cả | 214 | 186 | 28 |
| trong đó phần còn lại | 406 | 263 | 143 |
| Thêm `b54_table` | +53 | +53 | 0 |
| Thêm `b54_rules` | +58 | +56 | +2 |
| Thêm `b54_renter` | +15 | +14 | +1 |
| **Nay** | **746** | **572** | **174** |

0 lỗi, 0 bỏ qua. 3 ca mới xanh sẵn là đối chứng: tin bị khoá không góp ảnh và ô (2 ca), ngân sách khi dưới 5 căn để so (1 ca).
Sửa ở ca cũ: đổi trường `changed` thành `price_changed` trong `n_changed` (vẫn 31 đỏ, 3 xanh) và chữ chú thích ở năm tệp.

### Lượt 3A

Lượt 3A, đo 22/11/2026, xong lúc 18:37 giờ Việt Nam (11:37 UTC). Code sản phẩm là bản chép sạch `git archive 2a064e8a`, không có 7 tệp nháp, cộng thư mục test của cây này.
Lệnh: `python -m pytest tests/acceptance/kho_rule -q -n 6 -p no:cacheprovider --tb=line`. 131 giây.

**620 ca: 449 đỏ, 171 xanh, 0 lỗi, 0 bỏ qua.**

| Phép cộng với nền | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| Nền (`f35c2a38`, code giống `2a064e8a`) | 633 | 481 | 152 |
| Bỏ (`REMOVED-ROUND3.md`) | −158 | −151 | −7 |
| Giữ lại | 475 | 330 | 145 |
| Thêm, sáu tệp mới | +145 | +119 | +26 |
| Nay | 620 | 449 | 171 |

- Hai ca cũ đổi màu, đều là ca đổi tên và đảo kỳ vọng theo 2.C / 2.L, một chiều mỗi ca nên tổng không đổi:
  - xanh → đỏ: `test_c_age_asks_an_incomplete_home_that_cannot_be_on_the_kho` (trước là "không hỏi").
  - đỏ → xanh: `test_l_the_age_job_asks_about_a_home_under_five_photos` (trước là "không hỏi").
- Ngoài hai ca đó, không ca cũ nào đổi màu. Tổng cộng 11 ca cũ bị sửa: hai ca trên, một ca nguồn giá, tám ca chỉ đổi đồng hồ đọc.
- 26 ca mới xanh sẵn là **ca đối chứng**, ghi trong docstring của ca hoặc của tệp.
- 119 ca mới đỏ: 117 do hành vi, 2 do thiếu bảng `renter_ask_prices` theo hợp đồng 4.5. Không ca nào đỏ vì import.
- Không chờ 52: 406 ca = 263 đỏ + 143 xanh. Chờ 52: 214 ca = 186 đỏ + 28 xanh.

| Tệp mới | Ca | Đỏ | Xanh |
|---|--:|--:|--:|
| d_label | 31 | 29 | 2 |
| o_conflict | 27 | 21 | 6 |
| k_read | 28 | 22 | 6 |
| k_doors | 11 | 4 | 7 |
| p_status | 14 | 12 | 2 |
| n_changed | 34 | 31 | 3 |
| Cộng | 145 | 119 | 26 |

Hai lỗi của bản nháp Codex, đo trên bản chép chồng 7 tệp nháp: đồng hồ không tham số 4/6 đỏ (HEAD 6/6 xanh), `web_url` 2/2 đỏ (HEAD 2/2 xanh).

## 13. Đã xác minh và chưa kiểm

**Đã xác minh**
- 126/126 ca của 3B xanh trên một bản tham chiếu tối thiểu của 54 trong thư mục tạm. Bản đó không phải code sản phẩm đúng: chỉ đủ để chứng minh ca xanh được.
- 153 trong 214 ca soát lại xanh trên cùng bản đó.
- Ca đầu-cuối dùng chữ và ảnh RID thật, băm bằng `compute_dhash`. Thay thế: giá, môi giới, các ô bắt buộc mà tin RID không có, chuỗi liên hệ.
- Đã chạy cả thư mục trên bản chép sạch, đối chiếu từng ca với nền 633.
- Hai ca bắt lỗi bản nháp đỏ trên bản nháp và xanh trên HEAD.
- Phép dò dữ liệu dựng: ô so giá đủ 5 và 6 căn, giá 1,2 triệu vào được kho bot khách, nút giả lập chạy qua bộ xử lý nút thật của bot.

**Thiếu bằng chứng**
- **61 ca trong 214 ca soát lại và 406 ca còn lại của 3A chưa chứng minh xanh được.** Ca đỏ ở khẳng định đầu chưa từng chạy tới khẳng định sau. Codex gặp ca không thể xanh thì báo, không sửa.
- 214 ca soát lại: đổi luật chọn không đổi kết quả ca nào trên bản tham chiếu, nhưng 61 ca đỏ có thể che khẳng định sau.
- Nhãn khi thiếu ô (quận, phòng ngủ, loại): không dựng được qua cửa kho vì ba ô này bắt buộc, chưa có ca.
- Nhãn 36 mới kiểm tĩnh, chưa thấy trên màn.

**Chưa ai kiểm**
- Đột biến trên code thật, kho rỗng, các tệp test cũ ngoài thư mục, tầng nhanh, tốc độ đọc.
- Job tuổi dừng thì không ai được báo: có thật khi đọc code. Ngoài lô này, việc mở, **chưa tự kiểm**.
- Bộ đệm web 60 giây: điều phối quyết kỹ thuật là giữ (mục 8). Không có test mới.
- Dữ liệu thật: ca biên vẫn dùng hash. Đầu-cuối RID chưa phủ chuyển tiếp qua Telegram, parser, tải và phục vụ ảnh.
- 55–67: đã có test lượt 3C. Chưa kiểm: màn /pick trên trình duyệt (tải lại sau `price_agreement`), bản dịch, tin S8, câu 68, 71–73 (lượt 3D).
- Giao diện, Telegram, tin gửi thật.
