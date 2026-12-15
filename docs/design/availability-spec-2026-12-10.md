# Đặc tả «căn còn trống» (10/12/2026)

> **Tóm tắt phạm vi mới (Khanh chốt 10/12/2026, bản này thay mọi chỗ mâu thuẫn bên dưới)**
> 1. Có **hai lớp trạng thái tách hẳn**: *căn riêng* của từng MG (`tg_listings.status`, `confirmed_at`) và *thẻ kho TrueNest* (kho công khai `/kho`, bot khách, `renter_stock`).
> 2. **Căn riêng chỉ do chính MG chủ đổi**, bằng thao tác của họ hoặc tín hiệu trên căn của chính họ. Không có đường nào để MG khác, bài trùng hay lời khách đổi căn riêng của một MG.
> 3. **Mọi việc lan theo nhóm căn trùng chỉ chạm thẻ kho:** tin tốt (bài trùng mới, «Còn trống», chia sẻ) làm tươi thẻ kho; tin xấu (Đã thuê, Đã cọc, khách nói đã cọc) ẩn thẻ kho ngay.
> 4. Bỏ hết phần đổi căn của MG khác: không chuyển «chưa chắc», không tự áp «Đã thuê», không hỏi B, không nhắn B. Mẫu hỏi B (`ui/availability-ask-2026-12-10/`) bỏ.
> 5. Giữ 21/11 (một MG báo thuê, MG khác báo trống → ẩn khỏi kho, báo Khanh) và 29/11 XRENTCONFIRM (A báo căn của B đã thuê thì căn B chỉ đổi khi B bấm).
> 6. Mỗi lần chia sẻ đều hỏi «Còn trống?», trừ MG chọn «Luôn coi là còn trống» trong Cài đặt; cả hai cách đều làm tươi căn của chính MG đó và thẻ kho của nhóm.
> 7. Lọc tuổi: `/s/` và gợi ý cho khách của MG theo tuổi căn riêng (15 ngày «chưa chắc», 40 ngày ẩn); kho theo lần xác nhận mới nhất của cả nhóm.
> 8. Còn **31 câu** chờ duyệt (mục 9), **4 lượt** (mục 11), ước ~870 dòng code + ~900 dòng test.

Trạng thái: **bản nháp chờ Khanh duyệt**. Không có code. Đọc trên origin/main `49a48311`; phần đối chiếu `db/kho_age.py`, `db/public_stock.py`, `db/listing_rules.py` đọc lại trên cây làm việc ngày 10/12.
Nguồn số đo: `ui/availability-2026-12-10/do-staging.md`, `ui/availability-2026-12-10/do-rid.md`, `out_k3_t4.txt` cùng thư mục.

Hướng Khanh đã duyệt 10/12 (5 ý), cổng cùng căn **≥ 3 ảnh chung**, rồi quyết định phạm vi cùng ngày ở khung trên.

---

## 0. Bức tranh trong một phút

Hôm nay mỗi căn tự giữ "lần cuối được xác nhận còn trống" của riêng nó. Năm MG cùng chào một căn thì kho TrueNest có thể hiện một thẻ gộp mà bản nào trong thẻ cũng cũ, dù một MG vừa đăng lại hôm qua; và khi một MG báo đã thuê, thẻ kho vẫn hiện nhờ bản của bốn MG kia (trừ khi có MG kia vừa xác nhận trong 7 ngày, lúc đó `kho_age` mới tạo "hold").

Đặc tả này sửa **kho TrueNest**, không sửa kho riêng của MG:
- **Tin tốt lan lên thẻ kho:** một bài mới của cùng căn, một lần MG trả lời "Còn trống", một lần chia sẻ, làm tươi thẻ kho của cả nhóm. Căn của chính MG làm việc đó cũng tươi (vì đó là lời của chính họ). Căn của MG khác giữ nguyên.
- **Tin xấu lan lên thẻ kho:** MG báo đã thuê / đã cọc / ghi deal, hoặc khách nói đã cọc, thì thẻ kho của nhóm ẩn ngay. Căn riêng của các MG khác giữ nguyên, họ vẫn gửi cho khách của chính họ theo tuổi căn của họ.

Hình dung: kho riêng của MG là sổ tay của từng người, chỉ người đó viết. Thẻ kho là bảng tin chung của TrueNest; ai trong nhóm nói gì về căn thì bảng tin đổi theo, nhưng không ai viết vào sổ tay người khác.

Hai lớp đỡ cho phần không nối được (căn đăng lại bằng ảnh khác):
- hỏi "còn trống?" mỗi lần chia sẻ (mục 4);
- lọc theo tuổi trên trang khách và gợi ý (mục 5).

**Hệ quả của cổng ≥ 3 ảnh.** Cổng này bắt được ít cặp hơn cổng ≥ 2 ảnh.
- Trên 208 cặp Khanh chấm: độ đúng 1,000, độ phủ 0,224. Với cổng ≥ 2 ảnh, hai số này là 0,983 và 0,395. Bộ nhãn này lệch về cặp khó: 70/147 cặp trùng không có ảnh chung nào.
- Trên toàn bộ 8.076 tin Nhà Tốt: ≥ 3 ảnh ra 1.365 nhóm (1.041 nhóm nhiều MG); ≥ 2 ảnh ra 1.448 nhóm (1.104 nhóm nhiều MG). Tức là chỉ mất khoảng 6% số nhóm.

Căn đăng lại bằng chính bộ ảnh cũ thì vẫn bắt được. Căn đăng lại bằng ảnh khác thì gần như không bắt được, ở cả hai cổng. Phần đó **dựa vào hỏi khi chia sẻ và lọc theo tuổi**; hai lớp này là lưới chính, không phải phụ trợ.

Vì phạm vi mới không còn đổi căn của MG khác, cái giá của một lần ghép nhầm nhỏ đi nhiều: tệ nhất là một thẻ kho bị ẩn hoặc hiện sai, không còn là căn của một MG bị ẩn khỏi khách của chính họ.

---

## 1. Mô hình: căn riêng và thẻ kho

### 1.1 Hai lớp trạng thái

| | Căn riêng của MG | Thẻ kho TrueNest |
|---|---|---|
| Là gì | một dòng `tg_listings` của một MG | một thẻ gộp các bản cùng căn trên `/kho`, bot khách, `renter_stock` (dựng bởi `public_stock.stock_index`, `db/public_stock.py:133`) |
| Ai đổi | **chỉ MG chủ**: nút, mini app, ghi deal, trả lời câu hỏi về căn của mình, tín hiệu trên căn của mình | mọi MG trong nhóm (qua căn của họ), khách (nói đã cọc), Khanh (nút Hiện trong Quản trị) |
| Độ tươi | `fresh_ts` của chính căn (`db/listings.py:118`: `confirmed_at`, gia hạn chia sẻ ≤ `SHARE_FRESH_MAX_DAYS`, thêm tươi mềm ở L4) | **độ tươi kho** = lớn nhất của: `fresh_ts` của chính bản, và mọi lần xác nhận đã lan tới bản đó từ nhóm (bảng `kho_group_fresh`, mục 1.4) |
| Ẩn khi | MG chủ đổi trạng thái; tuổi riêng > 40 ngày thì ẩn khỏi `/s/` và gợi ý | độ tươi kho quá ngưỡng kho (hôm nay 19 ngày); có **dấu ẩn** vì tin xấu trong nhóm (bảng `kho_marks`); có hold 21/11 |
| Dùng ở | `/s/`, gợi ý cho khách của chính MG (`db/matching.py`), danh sách của MG | `/kho`, bot khách, `renter_stock` (`renter/renter_stock.py:67-73` đọc `public_stock.stock_index` + `kho_copies`) |

### 1.2 Định nghĩa «nhóm» để lan
Hai căn A, B là **cùng căn để lan lên kho** khi đủ cả bốn điều kiện:
1. **Hai MG khác nhau.** Giữ luật 29/11 (`db/same_unit.py:106` `same_broker`). Hai bản của cùng một MG do luồng trùng cùng MG lo (`find_same_post` `db/listings.py:1780`, `find_duplicate_listing` `:1677`, REFWD trong `intake/review_queue`).
2. **Luật F nói chắc chắn** (`same_home.judge_same_home(...).label == SURE`, gọi qua `same_unit.Snapshot.same`, `db/same_unit.py:162`).
3. **Số ảnh chung ≥ `AVAIL_MIN_SHARED_PHOTOS` (mặc định 3).** Lấy từ `Verdict.score` khi lý do bắt đầu bằng `photo:` hoặc `photo-set:` (`db/same_home.py:176-177`, `:213`). Nhánh "1 ảnh + quận + phòng ngủ + diện tích" của luật F (`db/same_home.py:191`) **không đủ** để lan.
4. **Giá lệch ≤ `AVAIL_MAX_PRICE_GAP_PCT` (mặc định 20%)**, tính trên giá thấp hơn. Thiếu giá ở một bên vẫn cho qua.

Ảnh chung theo luật F: Hamming ≤ 5; bỏ ảnh mà ≥ 3 MG cùng có (thường là ảnh toà nhà). Số đo RID dùng Hamming ≤ 4 và bỏ ảnh có ở ≥ 8 tin, nên cặp (≥ 3 ảnh, Hamming ≤ 5) **chưa ai kiểm**; lượt 1 đo lại trên 208 cặp nhãn trước khi bật.

Nhãn Quản trị được tôn trọng: cặp Khanh chấm "khác căn" và cặp SAMEMG2 "đăng như căn mới" không bao giờ lan (`same_unit.analyse(..., human_labels=True)`, `db/same_unit.py:218`).

### 1.3 Không bắc cầu
Lan **chỉ theo cạnh trực tiếp** giữa căn phát sự kiện và từng căn đạt cổng 1.2. Không nối chuỗi A–B–C. Số đo: RID ở cổng ≥ 3 ảnh có 130 nhóm bắc cầu giá lệch > 20% và 11 nhóm cỡ ≥ 10; bài học 30/11 (10/11/12/13 triệu thành "một căn").

Thẻ kho vẫn **gộp** theo `same_unit_groups` bắc cầu như cũ (`db/public_stock.py:145`, `unit_pick.lowest_price_units`). Đặc tả này không đổi cách gộp thẻ; nó chỉ đổi bản nào được giữ lại trên kho (`kho_age.excluded_ids`).

### 1.4 Lưu gì: mở rộng `kho_age`, không thay
Đối chiếu `db/kho_age.py` (đọc lại 10/12):
- `excluded_ids` (`:91`) là cửa đọc duy nhất mà kho đã gọi (`db/public_stock.py:105-107`). Nó ẩn một bản khi tuổi **riêng** của bản ≥ `today.REFRESH_AFTER_DAYS` + 5 = 19 ngày (`:96`), và ẩn mọi bản của một hold chưa giải (`:102-103`).
- `kho_age_asks` (`:72`) hỏi chính MG chủ về **căn riêng** của họ ở ngày 14, nhắc, rồi đánh dấu `hidden_at`.
- `kho_age_holds` (`:76`) là luật 21/11: một bên báo thuê, một bên báo trống trong 7 ngày → ẩn cả căn khỏi kho, báo Khanh qua bot ops, Khanh bấm Hiện (`hold_action` `:380`) hoặc hết bản sống thì tự giải.

**Đề xuất: mở rộng `kho_age`, giữ nguyên ba phần trên, thêm hai bảng và đổi một công thức.**

1. **Bảng mới `kho_group_fresh`**: (`listing_id` khoá, `fresh_at`, `source_listing_id`, `kind`, `at`). Mỗi lần một căn L được xác nhận (mục 2), ghi cho từng bản đạt cổng 1.2 với L: `fresh_at = max(cũ, fresh_ts(L) sau khi ghi)`. Ghi lúc có sự kiện, không tính lúc đọc, nên trang kho không phải mở `Snapshot`.
   Vì sao cần bảng chứ không lấy lớn nhất trên các bản sống của thẻ: căn phát có thể rời kho (thiếu giá/phòng ngủ theo `kho_candidate` `db/public_stock.py:64`, bị xoá, bị khoá phí), và thẻ gộp bắc cầu trong khi lan chỉ theo cạnh trực tiếp.
2. **Bảng mới `kho_marks`** (dấu ẩn): (`id`, `trigger_listing_id`, `trigger_broker_id`, `kind` = `rented` | `deposited` | `deal` | `deposit_said`, `listing_ids` JSON = căn phát + các bản đạt cổng 1.2 lúc đó, `created_at`, `lifted_at`, `lifted_reason`, `lifted_by`).
3. **Đổi công thức tuổi trong `excluded_ids`:** tuổi kho của một bản = bây giờ − max(`_freshness(bản)`, `kho_group_fresh.fresh_at`). Ngưỡng ẩn giữ như cũ (19 ngày). Thêm: mọi `listing_ids` của `kho_marks` chưa gỡ.
4. **Giữ `kho_age_asks` theo tuổi riêng.** Câu hỏi ở ngày 14 hỏi MG về căn của chính họ, nên tiếp tục tính theo tuổi riêng. Bảng điều khiển tuổi kho (`dashboard` `:286`) đổi sang đọc tuổi kho.
5. **Giữ `kho_age_holds` và `_detect_holds`** (21/11) nguyên. Thêm đường tạo hold từ dấu ẩn (mục 2.3).
6. **Bảng nhật ký `availability_events`** giữ, nhưng chỉ ghi tác động lên kho: căn nhận, căn phát, MG phát, loại, tác động (`kho_fresh` | `kho_mark` | `kho_mark_lift` | `kho_hold`), giá trị cũ, giá trị mới, thời điểm. Dùng để đo, kiểm và lùi. Không cần ghi `tg_events` như mục bổ sung cũ yêu cầu, vì không còn đổi căn của ai.

Mã nằm ở đâu: `db/availability.py` (mới) giữ `peers()` và các móc ghi; `db/kho_age.py` giữ cửa đọc `excluded_ids` và `tick`. Không gọi Telegram, không import webapp.

### 1.5 Luật 29/11 và staging
- Hai bản của cùng một MG không lan cho nhau (1.2 điều 1).
- XRENTCONFIRM 29/11 (`db/xbroker_rent.py:1-15`) giữ nguyên: A báo căn của B đã thuê thì hỏi B, căn B chỉ đổi khi B bấm. Đặc tả này **không còn đảo** luật đó.
- Staging hôm nay có **0 nhóm cùng căn khác MG** (17/18 căn thuộc một MG, chỉ 3 căn có băm ảnh). Tác dụng chưa đo được trên staging tới khi có nhiều MG thật.

---

## 2. Sự kiện → căn riêng → thẻ kho

Mọi lan đi qua **một hàm miền** `db/availability.py`. Bot, mini app và cầu Zalo/WA chỉ gọi vào đó (luật Bot = mini app). Hàm lan chạy sau khi giao dịch gốc ghi xong, bọc try/except; lỗi lan không chặn việc của MG, chỉ ghi log.

Cột "Căn riêng" chỉ nói về căn của **chính MG làm hành động**. Căn của MG khác trong nhóm: **không đổi gì, ở mọi dòng**.

| # | Sự kiện | Căn riêng (chỉ của MG làm) | Thẻ kho của nhóm | Móc |
|---|---|---|---|---|
| E1 | Căn mới đăng (bot, mini app, nhóm, cầu) | như cũ: `submitted`, `confirmed_at = now` (căn mới thì đương nhiên tươi) | `kho_group_fresh` cho các bản đạt cổng 1.2, **chỉ khi** là bài mới (2.1). Nếu nhóm đang có dấu ẩn: xem 2.3 | `availability.on_confirmed(listing_id, kind="new_post")` sau `db.set_listing_status(..., "submitted")` ở `listings/write_core.py:173` |
| E2 | Đăng lại / chuyển tiếp lại bài cũ (REFWD) | như cũ: `refresh_listing` làm tươi bản cũ của chính MG (`intake/review_queue` :1014, :1123) | như E1 nếu qua 2.1 | trong `db.listings.refresh_listing` (`db/listings.py:571`), sau commit, cạnh khối `kho_age_asks` `:600` |
| E3 | MG bấm "Còn trống" (nhắc tin cũ, Hôm nay, hỏi khi chia sẻ, XBROKER2, A1c, A13) | như cũ (`listing_rules.refresh_listing` `db/listing_rules.py:1162` → `db/listings.py:571`) | `kho_group_fresh` cho các bản đạt cổng; nếu chính MG này là người đặt dấu ẩn thì gỡ dấu (2.3) | cùng móc E2 |
| E4 | MG báo "Đã thuê" (nút, mini app, nhắc) **hoặc** ghi deal | như cũ: `rented` | **dấu ẩn** `kho_marks` kind `rented`/`deal`: căn phát + các bản đạt cổng rời kho ngay | `db/listings.py:563-567`, chỗ mọi đường sang `rented` đi qua, kể cả deal (`db/deals.py:216`) |
| E4b | MG báo "Đã cọc" (`deposited`) | như cũ: `deposited` (luật hiện có) | dấu ẩn kind `deposited` | cùng chỗ đổi trạng thái, khi trạng thái mới là `deposited` |
| E5 | Khách nói "đã cọc" (DEAL30) | **không đổi** (luật đã duyệt DEAL30; tín hiệu ops `deal_gap` giữ như cũ, `account/ops_signals_deal.py:23`) | dấu ẩn kind `deposit_said`: căn khách nói + các bản đạt cổng | `renter/renter_deal_check.py:15` `record_answer` khi `answer == "deposited"` |
| E6 | Khách nói "có thể chốt" | không đổi | **không lan** (Khanh 10/12) | không sửa |
| E7 | MG chia sẻ căn và trả lời "Còn trống" (mục 4) | `refresh_listing(..., check_velocity=False)` như XBROKER2 | như E3 | lớp vỏ chia sẻ |
| E8 | MG có cài đặt «Luôn coi là còn trống» chia sẻ căn | `confirmed_at = now` như một lần "Còn trống" (nguồn `send_auto`), không hỏi | như E3 | lớp vỏ chia sẻ |
| E9 | MG chia sẻ căn và chọn "Đã thuê" cho một căn | `rented` | như E4 | lớp vỏ chia sẻ |
| E10 | MG xoá căn | `deleted` như cũ | không lan, không coi là đã thuê; dấu ẩn do căn này đặt vẫn giữ | không sửa (`Snapshot` bỏ căn `deleted`, `db/same_unit.py:118`) |

**Đã bỏ khỏi bản trước:** câu hỏi E4/E5 tới MG khác, trạng thái `uncertain` + tạm ẩn cho căn MG khác, tự chuyển `rented` sau 3 ngày im (E9 cũ), `availability.answer_peer_ask`, cột mới cho `xrent_confirm`, nguồn `peer_signal`/`peer_timeout` trong `CHANGE_SOURCES`.

### 2.1 Thế nào là "bài mới" cho E1/E2
**Khanh 14/12 (AVAILFWD): bỏ hai luật «thời điểm gốc ≤ 7 ngày» và «bản chép chữ giống ≥ 0,9».** Lý do Khanh: «Người ta còn chuyển tiếp thì là còn trống.» Mọi bài mới hoặc chuyển tiếp, bất kể ngày gốc và độ giống chữ, đều làm tươi cả nhóm cùng căn, miễn:
- **Đúng cổng 1.2** (khác MG, đủ ảnh chung, giá lệch trong ngưỡng, không nhãn «khác căn», chỉ cạnh trực tiếp).
- Vẫn không ghi `tg_listings` hay nhật ký của MG khác.

`AVAIL_NEW_POST_DAYS` bỏ khỏi Quản trị 14/12 (Khanh): xoá khỏi registry vì không code nào đọc; dòng cũ trong DB (nếu có) bị bỏ qua, không làm hỏng Quản trị; `COPY_JACCARD` đã bỏ.

(Bản cũ, đã bỏ: ngày gốc ≤ `AVAIL_NEW_POST_DAYS`; chữ giống ≥ 0,9 với bản cùng căn thì không lan cho bản đó. RID: khác MG chỉ 4,4% cặp giống ≥ 0,9.)

Căn của chính MG gửi bài luôn tươi (đó là căn mới của họ), kể cả khi bài không qua 2.1. Số đo nền RID: 90,9% bài trùng xuất hiện khi bài trước còn sống (< 15 ngày); p75 khoảng giữa hai lần đăng là 7 ngày.

### 2.2 Bản trong nhóm đang `rented`, `negotiating`, `deposited`, `expired`, `uncertain`
Căn riêng không đổi (luật chung). Trên kho, các bản này vốn không có mặt (`kho_copies` chỉ lấy `LIVE_STATUS`, `db/public_stock.py:98-100`), nên `kho_group_fresh` ghi cho chúng cũng vô hại; chỉ ghi cho bản `submitted` để bảng gọn.

### 2.3 Dấu ẩn: đặt, gỡ, và khi có tin trái chiều
- **Đặt:** E4, E4b, E5, E9. Một (căn phát, loại) chỉ một dấu mở.
- **Gỡ tự động khi người gây ra rút lại:** MG đặt dấu tự đưa căn của mình về `submitted` (hoặc, với `deposit_said`, MG chủ căn khách nói xác nhận "Còn trống"). Lý do: chính nguồn tin xấu nói khác.
- **Gỡ bởi Khanh:** nút Hiện ở trang tuổi kho (`hold_action` `db/kho_age.py:380`) gỡ luôn dấu ẩn chứa các bản đó.
- **Một MG khác xác nhận "Còn trống" hoặc đăng bài mới (qua 2.1) cho một bản đang mang dấu:**
  - dưới `AVAIL_KHO_MARK_RELEASE_DAYS` (đề xuất 30) ngày kể từ dấu: tạo một hold `kho_age_holds` (luật 21/11), thẻ vẫn ẩn, Khanh được báo một lần qua bot ops và quyết;
  - từ 30 ngày trở đi: dấu tự gỡ, ghi `kho_mark_lift` lý do `relisted`. Hình dung: căn thuê xong, người thuê dọn đi, căn quay lại thị trường.
- `_detect_holds` (`db/kho_age.py:126`) giữ nguyên; trùng với hold tạo từ dấu thì `INSERT OR IGNORE` theo id như hiện nay.

### 2.4 Luật cũ được giữ
- **21/11:** đúng như trên, và nay mạnh hơn: thẻ ẩn ngay khi có báo thuê, không chỉ khi có bên kia vừa xác nhận trong 7 ngày.
- **29/11 XRENTCONFIRM:** A báo căn của B (không phải bản của A) đã thuê thì vẫn đi luồng hỏi B như cũ. Deal của A ghi trên căn của B (`db/deals.py:220-224`) vẫn đi XRENTCONFIRM. Có ẩn thẻ kho lúc A báo hay không: câu hỏi mở 4.

---

## 3. Một hàm miền dùng chung (`db/availability.py`)

- `peers(conn, listing_id) -> [(peer_id, shared_photos, price_gap)]`: cổng 1.2, không bắc cầu. Mở một `Snapshot`, chỉ so với căn có ảnh gần qua `Snapshot.index.near`.
- `on_confirmed(listing_id, kind, at=None)`: E1, E2, E3, E7, E8 và 4 tín hiệu mạnh. Chỉ ghi `kho_group_fresh` + `availability_events`; xử lý dấu ẩn theo 2.3. **Không** ghi `tg_listings` của bản nhận, không gọi `refresh_listing`, không ghi `listing_refresh_log` cho MG nhận.
- `on_bad_news(listing_id, kind)`: E4, E4b, E5, E9. Ghi `kho_marks` + `availability_events`. Không ghi `tg_listings` của ai.
- `lift_marks_for(listing_id, reason, by=None)`: gỡ dấu theo 2.3.
- `tick(now)`: tự gỡ dấu quá `AVAIL_KHO_MARK_RELEASE_DAYS` khi có tin tươi sau dấu; chạy cùng nhịp `kho_age.tick`.
- `own_hidden_ids(conn, ids, now)`: căn riêng quá `AVAIL_HIDE_DAYS` (40) theo tuổi riêng. Dùng cho `/s/` và gợi ý, **không** dùng cho kho.
- `kho_fresh_ts(conn, listing)`: max(`fresh_ts` riêng, `kho_group_fresh`). Dùng trong `kho_age.excluded_ids`.

**Phép kiểm bất biến nằm ngay trong hàm:** `on_confirmed` và `on_bad_news` không có câu `UPDATE tg_listings` nào. Test 1 ở 10.2 kiểm điều này trên mọi đường.

Phía đọc:
- `/s/` (`webapp/share.py`, `:365`, `:2230`, `:2245`): thêm lọc tuổi riêng (hiện 0 chỗ đọc `fresh_ts`).
- `db/matching.py`: `STALE_AFTER_DAYS = 60` ở `:42` đổi thành `AVAIL_HIDE_DAYS`; nhãn `freshness()` ở `:474` theo tuổi riêng. Với căn của MG khác (gợi ý liên MG), tuổi là tuổi riêng của MG chủ căn đó.
- Kho (`/kho`, bot khách, `renter_stock`): không sửa phía đọc; chúng đã đi qua `kho_copies` → `kho_age.excluded_ids`.
- Nhãn "chưa chắc" trên `/s/` dùng lại chip `uncertain` và câu `uncertain_warning` đã có (`webapp/share.py:551`, `:1231`; `db/matching.py:464`). Không thêm câu mới cho khách.

---

## 4. Hỏi "còn trống?" mỗi lần chia sẻ

Thay luật cũ "chỉ hỏi khi quá 7 ngày" (Khanh 10/12, mục bổ sung).

- **Mặc định: mỗi lần chia sẻ đều hỏi**, một lần cho cả lô:
  - một tin A7 kèm nút A8 "Còn trống cả N căn — gửi" (một chạm cho ca thường gặp);
  - mỗi căn thêm một nút A9 "{căn}: đã thuê";
  - một nút S4 "Lần sau không hỏi nữa" (bật cài đặt S3, báo S5);
  - mini app: cùng nội dung trên tấm đáy, nút đáy chính A8.
  - Trả lời thì đi E7 hoặc E9, rồi gửi phần còn lại; báo bằng A10 hoặc A11. Bấm A8 thì hiện ngay A12 tới khi gửi xong (không im lặng).
- **Cài đặt «Khi chia sẻ căn cho khách»** (S1) có hai lựa chọn: S2 «Hỏi còn trống» (mặc định) và S3 «Luôn coi là còn trống», kèm dòng giải thích S6. Lưu ở máy chủ, cột mới trong `brokers`, vì nó ghi `confirmed_at` (dữ liệu nghiệp vụ), không lưu CloudStorage.
- **MG chọn «Luôn coi là còn trống»:** không hỏi; mỗi lần chia sẻ đi E8: căn của chính MG `confirmed_at = now`, thẻ kho của nhóm được làm tươi ("lan cả nhóm" Khanh chọn, nay hiểu là lan trên kho TrueNest). Ghi `listing_refresh_log` nguồn `send_auto`, để luật phạt khai sai (`db.refresh.flag_false_refresh`) vẫn áp: chọn luôn coi là còn trống là nhận trách nhiệm về lời đó.
- **Một cửa:** mọi đường tạo `/s/` đều qua `db.share.create_share_page` (`db/share.py:104`). Nơi gọi: /send `db/send_rules.py:394`; link `db/copylink.py:64`; /m/ `db/broker_page.py:306`; Guest `db/guest_reply.py:109`; inline `broker_clients/feat_inline.py:137`; `db/prepared_share.py:20`. Không đặt câu hỏi trong `create_share_page` (inline và Guest không chờ được người). Mỗi lớp vỏ gọi `availability.share_mode(broker_id)` trước:
  - /send, link, /m/, Thư ký (MG bấm gửi bản soạn sẵn): hỏi như trên.
  - Inline: Telegram đòi trả kết quả ngay. Gửi luôn; căn có tuổi riêng > `AVAIL_UNCERTAIN_DAYS` xếp sau, mang dấu ⏳ (A19). Gửi xong bot nhắn riêng MG câu A13 kèm A3/A2 (Khanh duyệt 10/12). MG có cài đặt S3 thì không nhắn A13, đi E8.
  - Guest (bot tự trả khách thay MG): chỉ đưa căn có tuổi riêng ≤ 15 ngày (Khanh duyệt 10/12). Không tính là MG xác nhận.
- **XBROKER2** (`confirm_available_before_send`, `db/xbroker.py:621`) đang hỏi mỗi lần gửi, mọi căn (Khanh 17/11). Luật mới cũng hỏi mỗi lần, nên giữ như cũ; câu Q1 cũ (chỉ hỏi khi quá 7 ngày) hết hiệu lực. Cài đặt S3 có áp cho Đề xuất liên MG hay không: câu hỏi mở 3.

---

## 5. Lọc theo tuổi

| | `/s/` và gợi ý cho khách của MG (`db/matching.py`) | Kho TrueNest (`/kho`, bot khách, `renter_stock`) |
|---|---|---|
| Đồng hồ | tuổi **riêng** của căn (của MG chủ căn) | tuổi **kho** = lần xác nhận mới nhất của nhóm (1.4) |
| ≤ 15 ngày (`AVAIL_UNCERTAIN_DAYS`) | bình thường | bình thường |
| 15–40 ngày | hiện, chip "chưa chắc" + câu có sẵn; gợi ý xếp sau căn chắc (`db/matching.py:267`) | ngày 14: hỏi MG chủ về căn riêng (`kho_age_asks`, như cũ); ngày 19 theo tuổi kho: ẩn (như cũ, đổi đồng hồ) |
| > 40 ngày (`AVAIL_HIDE_DAYS`) | ẩn (thay 60 ngày hiện nay) | đã ẩn từ ngày 19 |
| Có dấu ẩn của nhóm (2.3) | **không ảnh hưởng** (căn riêng của MG khác giữ nguyên) | ẩn |
| MG chủ báo Đã thuê / Đã cọc | rời danh sách (trạng thái riêng, như cũ) | ẩn cả nhóm (dấu ẩn) |
| Khách nói "đã cọc" | không đổi (DEAL30 như cũ) | ẩn cả nhóm (dấu ẩn `deposit_said`) |

Hình dung một ca: MG A và MG B cùng chào một căn. A báo Đã thuê. Trên kho, thẻ căn đó biến mất ngay. B vẫn thấy căn của mình bình thường và vẫn gửi được cho khách của B; khi B chia sẻ, bot hỏi B "còn trống?" như mọi lần. B trả "Còn trống" trong 30 ngày thì Khanh được báo để xử thẻ kho.

---

## 6. Tín hiệu ngầm từ hành động có sẵn

Mạnh = MG khẳng định trạng thái hiện tại của căn. Yếu = gợi ý căn còn được chăm sóc.

**Áp ở đâu (Khanh 10/12):** lên căn của **MG làm hành động** và thẻ kho của nhóm. Không đụng căn MG khác.
- Tín hiệu mạnh: căn của MG làm hành động `confirmed_at = now` như một lần "Còn trống"; rồi `on_confirmed` lan lên kho.
- Tín hiệu yếu: cột mới `soft_signal_at` trên căn của MG làm hành động, cùng cách tính với `last_shared_at`: độ tươi = max(xác nhận, min(tín hiệu, xác nhận + `SHARE_FRESH_MAX_DAYS`)) (`db/listings.py:118-128`). Vì tuổi kho lấy max có cả `fresh_ts` riêng, tín hiệu yếu tự nâng thẻ kho trong trần đó; `on_confirmed` vẫn được gọi để ghi `kho_group_fresh` với giá trị đã có trần.

Hiện chỉ có 3 chỗ ghi `confirmed_at`: `db/listings.py:528-531`, `:590-593`, `:844-848`. Chỉ một chỗ ghi `last_shared_at`: `:136-138`.

| Hành động | Có trong code chưa (đã kiểm) | Mạnh/yếu | Căn của MG làm | Thẻ kho | Lượt 1? |
|---|---|---|---|---|---|
| MG sửa giá, thêm ảnh, sửa mô tả | `update_listing_field` `db/listings.py:610`, `edit_listing_field` `db/listing_rules.py:1259`, `add_photo_url` `db/listings.py:952`. Chỉ ghi `updated_at`; `core/utils.py:265` cố ý không làm tươi | yếu | tươi mềm | theo max | có: chỉ **giảm giá**; thêm ảnh, sửa chữ để sau |
| MG gửi căn qua /sponsor, /pick | `db/sponsor_offers.py:237` không ghi căn; `/pick` chỉ đọc | yếu | qua mục 4 nếu tạo `/s/` | qua mục 4 | đã có qua mục 4 |
| MG trả "còn trống" trong Đề xuất (XBROKER2) | `db/xbroker.py:649` → `refresh_listing` | mạnh | làm tươi | có (E3) | có (móc E2/E3 tự phủ) |
| MG ghim căn nổi bật /m/ | chưa có (chỉ `set_hidden` `db/broker_page.py:372`) | — | — | — | không |
| MG mua credit căn tài trợ | `db/sponsor_credit.py:151/172/205/240`, không ghi căn | yếu | tươi mềm | theo max | không (chưa code luồng bán, 07/12) |
| MG xác nhận lịch xem / nhận căn cho buổi xem | `confirm_viewing` `listings/write_core.py:601`, `answer_viewing_listing` `:705` (ok=True) | mạnh | làm tươi | có | **có** |
| MG dời lịch xem | `reschedule_viewing` `listings/write_core.py:652` | yếu | tươi mềm | theo max | có |
| Khách debrief "ưng / chưa ưng" | `renter/renter_debrief.py:426` | yếu | tươi mềm cho căn của MG chủ căn đó | theo max | có |
| Khách debrief "căn đã có người thuê" | lý do `already_rented` (`renter/renter_debrief.py:19`, nút `renter/feat_renter.py:466`), chưa ai dùng | mạnh-vừa (một lời khách) | hỏi MG chủ câu A1c, **không đổi, không ẩn** | không | có |
| MG trả lời "Xin coi căn" liên MG: còn | `db/xbroker_rent.py:180` `answer` | mạnh | làm tươi căn của MG trả lời | có | **có** |
| MG đăng lại trong nhóm / qua cầu Zalo-WA | REFWD → `refresh_listing`. Đường cầu riêng **chưa kiểm** | mạnh | làm tươi | có, qua 2.1 | đã có (móc E2) |
| Khách đặt lịch từ /s/, MG nhận | `db/share.py:360/711`, `mark_share_confirmed` `:1067`, chỉ ghi `share_bookings` | mạnh khi MG nhận | làm tươi | có | **có** |
| Cùng căn (≥ 3 ảnh) đăng mới trên Nhà Tốt/Radar ≤ 7 ngày | chưa có code so ảnh với Nhà Tốt/Radar | vừa | — (không phải MG nào làm) | có thể (sau) | không |
| MG xoá căn | `delete_confirm_cb` `listings/feat_listings.py:637` → `deleted` | không rõ | như cũ | không lan | giữ như cũ |
| Admin ẩn căn | `account/ops_signals_data.py:179` → `expired` (chưa đọc `_move`) | không rõ | như cũ | không lan | giữ như cũ |
| Khách báo đã thuê trên /s/ | `create_listing_report` `db/share.py:1336`; vào hàng duyệt + phạt (`:1409-1465`) | vừa | hỏi MG chủ A1c, không đổi | không | có |
| MG huỷ lịch xem vì căn đã thuê | chưa có lý do huỷ | — | — | — | không |
| Tin Nhà Tốt biến mất | chưa có; Nhà Tốt tự gỡ sau ~15 ngày | rất yếu | — | — | không |

**Lượt 1, 4 tín hiệu mạnh** (Khanh duyệt 10/12): MG nhận buổi xem; MG nhận lịch đặt từ /s/; MG trả "chưa thuê" cho câu liên MG; MG nhận căn trong buổi xem. **3 tín hiệu yếu:** giảm giá, dời lịch, debrief ưng/chưa ưng. Hai lời khách "đã có người thuê" (debrief, /s/) chỉ hỏi MG chủ (A1c), không đổi, không ẩn.

Trong tín hiệu mạnh, chỉ tín hiệu MG chủ động bấm mới ghi `listing_refresh_log`, để luật phạt khai sai vẫn đúng nghĩa. Tín hiệu yếu không ghi nhật ký phạt.

---

## 7. Ca biên

| Ca | Xử lý |
|---|---|
| MG nợ phí quá hạn | **Không cần nhánh riêng nữa.** Nhánh nợ phí ở Quyết định 10/12 ý 2 chỉ để mở lại căn bị hệ thống ẩn vì MG khác; nay không còn căn nào bị ẩn như thế. Đã kiểm các nơi còn lại: bấm "Còn trống" trên căn `submitted` không qua cổng nợ (`db/listing_rules.py:1183`); mọi đường đưa căn không-`submitted` về `submitted` vẫn qua cổng nợ như hôm nay (`:1127`, `:1184`), đó là việc MG tự mở lại căn của mình, không đổi. Lời "Còn trống" của MG nợ vẫn làm tươi thẻ kho của nhóm; bản của chính họ vẫn bị ẩn khỏi kho bởi FEEBLOCK (`db/public_stock.py:147-155`). |
| MG đã rời nhóm thử nghiệm (`core/group_gate.py`) | Không phát sự kiện mới (không dùng được bot). Căn riêng của họ không bị ai đổi. Câu hỏi mở cũ Q5 hết đối tượng. |
| MG bị khoá (`spam_strikes.banned`, `db/unit_pick.py:31`) | Không phát, không nhận, như `kho_age`. |
| `kho_age` đang chạy | Mở rộng, không gộp hai bảng hỏi (1.4). Trả lời "Còn trống" (`refresh_listing`) đóng `kho_age_asks` như cũ (`db/listings.py:600-604`). |
| Căn đang có deal (`negotiating`/`deposited`) | Không có mặt trên kho; nhận `kho_group_fresh` không có tác dụng. Chính nó sang `deposited` thì đặt dấu ẩn (E4b). |
| Căn đã xoá | Không phát, không nhận. Dấu ẩn nó đặt trước đó giữ tới khi gỡ theo 2.3. |
| Hai báo thuê cho cùng nhóm | Hai dấu ẩn; thẻ hiện lại khi mọi dấu đã gỡ. |
| MG chủ có 2 bản cùng căn | Luồng trùng cùng MG lo; không lan giữa chúng. |
| Bản chép nguyên văn của bài cùng căn | Không làm tươi bản đó (2.1). Căn riêng của người gửi vẫn tươi. |
| Một MG nói trống, một MG nói thuê | 21/11: hold, báo Khanh (đã có), nay cộng thêm 2.3. |
| Thẻ hiện nhờ tuổi kho nhưng một bản trong thẻ có tuổi riêng rất cũ | Câu hỏi mở 1. |

---

## 8. Ngưỡng trong Quản trị

Thêm vào `REGISTRY` (`db/settings.py`, cùng mẫu `SHARE_FRESH_MAX_DAYS` ở `:84`), nhóm `broker`, có trần dưới và trên.

| Khoá | Mặc định | Khoảng | Dùng ở |
|---|---|---|---|
| `AVAIL_ENABLED` | bật trên staging, tắt trên prod tới khi qua cổng | bool | mọi móc (tắt = không lan, không dấu ẩn, lọc tuổi về như cũ; hỏi khi chia sẻ có công tắc riêng là cài đặt của MG) |
| ~~`AVAIL_NEW_POST_DAYS`~~ | — | — | 2.1: bỏ khỏi Quản trị 14/12 (Khanh), đã xoá khỏi registry |
| `AVAIL_MIN_SHARED_PHOTOS` | 3 | 2–6 | 1.2 |
| `AVAIL_MAX_PRICE_GAP_PCT` | 20 | 0–50 | 1.2 |
| `AVAIL_KHO_MARK_RELEASE_DAYS` | 30 | 7–120 | 2.3 (mới) |
| `AVAIL_UNCERTAIN_DAYS` | 15 | 7–60 | mục 5, inline ⏳, Guest |
| `AVAIL_HIDE_DAYS` | 40 | 15–120, phải lớn hơn `AVAIL_UNCERTAIN_DAYS` | mục 5, thay `STALE_AFTER_DAYS` |

**Đã bỏ:** `AVAIL_PEER_SILENT_DAYS` (không còn hỏi B), `AVAIL_ASK_BEFORE_SEND_DAYS` (nay hỏi mỗi lần).

---

## 9. Câu mới cần Khanh duyệt nguyên văn (CHƯA DUYỆT)

`{ban}` = xưng hô MG theo luật chung (mặc định «bạn»). `{can}` = tên ngắn công khai của căn (`_public_name`, không số nhà). Cầu Zalo/WA dùng cùng câu, nút đổi thành số để gõ (1 = Còn trống, 2 = Đã thuê).

**Còn dùng (31 câu)**

| Mã | Nơi | Tiếng Việt | English |
|---|---|---|---|
| A1c | hỏi MG chủ khi khách nói đã thuê (debrief, /s/), không đổi, không ẩn | Có khách vừa nói căn {can} đã có người thuê. Căn còn trống không ạ? | A client just said {can} has already been rented. Is it still available? |
| A2 | nút | Đã thuê | Rented |
| A3 | nút | Còn trống | Available |
| A4 *(sửa)* | sau A3 | Đã ghi căn {can} còn trống ạ. | Saved: {can} is available. |
| A5 | sau A2 | Đã chuyển căn {can} sang Đã thuê ạ. | {can} is now marked as rented. |
| A7 *(sửa)* | trước khi gửi | Trước khi gửi: {n} căn này còn trống cả chứ ạ? | Before sending: are all {n} listings still available? |
| A8 | nút / nút đáy | Còn trống cả {n} căn — gửi | All {n} available — send |
| A9 | nút mỗi căn | {can}: đã thuê | {can}: rented |
| A10 | sau khi bỏ căn | Đã bỏ {k} căn đã thuê, đang gửi {m} căn còn lại. | Removed {k} rented listings, sending the other {m}. |
| A11 | không còn căn | Cả {n} căn đã thuê nên không còn căn nào để gửi ạ. | All {n} listings are rented, so there's nothing left to send. |
| A12 | đang xử lý | Đang xác nhận và gửi… | Confirming and sending… |
| A13 *(sửa)* | sau inline, kèm A3/A2 | {ban} vừa gửi căn {can}. Căn còn trống không ạ? | You just sent {can}. Is it still available? |
| A16 | bấm nút câu đã đóng | Câu hỏi này đã xong rồi ạ. | This question is already settled. |
| A17 | nhãn nhóm Quản trị | Căn còn trống | Listing availability |
| A18 *(sửa)* | gợi ý Quản trị | Lan trạng thái giữa các tin cùng căn của môi giới khác lên kho TrueNest (≥ ảnh chung, giá gần nhau). Không đổi tin riêng của môi giới. | Share availability between matching listings of different brokers on the TrueNest catalogue (shared photos, close prices). Brokers' own listings are not changed. |
| A19 | mô tả Inline (dấu ⏳) | Cần xác nhận còn trống | Needs availability check |
| A20 | Quản trị | Bật lan trạng thái căn | Turn on availability sharing |
| A21 *(sửa)* | Quản trị | Bài mới làm tươi thẻ kho trong | New posts refresh the catalogue card within |
| A22 | Quản trị | Số ảnh chung tối thiểu | Minimum shared photos |
| A23 | Quản trị | Giá lệch tối đa | Maximum price gap |
| A26 | Quản trị | Gắn «chưa chắc» sau | Mark "uncertain" after |
| A27 | Quản trị | Ẩn khỏi khách sau | Hide from clients after |
| A28 *(mới)* | Quản trị | Tự hiện lại thẻ kho đã ẩn vì báo thuê khi có tin còn trống sau | Show a catalogue card hidden for a rental report again when it is confirmed available after |
| A29 *(mới)* | trang tuổi kho, lý do ẩn | Ẩn vì một môi giới báo đã thuê / đã cọc | Hidden: a broker reported it rented / deposited |
| A30 *(mới)* | trang tuổi kho, số đo | Thẻ kho ẩn vì báo thuê rồi hiện lại trong 7 ngày | Catalogue cards hidden for a rental report and shown again within 7 days |
| S1 *(mới)* | Cài đặt, tên mục | Khi chia sẻ căn cho khách | When sharing listings with clients |
| S2 *(mới)* | Cài đặt, lựa chọn mặc định | Hỏi còn trống | Ask if still available |
| S3 *(mới)* | Cài đặt, lựa chọn | Luôn coi là còn trống | Always treat as available |
| S4 *(mới)* | nút trong câu hỏi A7 | Lần sau không hỏi nữa | Don't ask again |
| S5 *(mới)* | sau S4 | Đã lưu: lần sau em không hỏi nữa. {ban} đổi lại trong Cài đặt nhé. | Saved: I won't ask again. You can change this in Settings. |
| S6 *(mới)* | Cài đặt, dòng giải thích dưới S3 | Mỗi lần chia sẻ được tính là {ban} xác nhận căn còn trống. | Each share counts as you confirming the listing is available. |

A2/A3 có thể trùng chữ nút đã có; trùng thì dùng lại khoá cũ và bớt hai câu (còn 29).

**Đã bỏ** (không còn hỏi hay nhắn MG khác, không còn tạm ẩn căn riêng):
- A1, A1b (câu hỏi B khi MG khác báo thuê / khách nói đã cọc) — **đã bỏ**.
- A6 (tự chuyển Đã thuê sau 3 ngày im) — **đã bỏ**.
- A14 (nhãn "Tạm ẩn — chờ xác nhận") — **đã bỏ**.
- A15 (tuổi "từ tin cùng căn" trên căn riêng) — **đã bỏ**: tuổi căn riêng không còn mang dấu của nhóm.
- A24 (Quản trị: coi là đã thuê sau khi im), A25 (Quản trị: hỏi trước khi gửi nếu quá N ngày) — **đã bỏ**.
- Mọi câu Q… trong mẫu `ui/availability-ask-2026-12-10/` (3 phương án hỏi B, tin sau khi bấm, nhắc ngày 2, câu ẩn ngày 3) — **đã bỏ**.

---

## 10. Rủi ro và cổng kiểm

### 10.1 Rủi ro
1. **Ghép nhầm làm ẩn thẻ kho của một căn còn trống.** Nay chỉ mất thẻ kho, không mất căn của MG nào. Đỡ bằng: ≥ 3 ảnh (độ đúng 1,0 trên 147 cặp trùng/61 khác); không bắc cầu; nhãn "khác căn" của Khanh; hold báo Khanh khi có tin trái chiều; nhật ký để lùi. Còn hở: cặp ≥ 3 ảnh ở Hamming ≤ 5 **chưa ai kiểm**.
2. **Lan sai bài cũ chuyển tiếp lại** làm tươi thẻ kho của căn đã thuê. Đỡ bằng 2.1 và dấu ẩn (bài mới không gỡ dấu dưới 30 ngày, chỉ tạo hold). Còn hở: chưa biết intake có giữ ngày gốc của tin chuyển tiếp.
3. **Thẻ kho tươi nhưng bản hiện ra là của MG đã lâu không xác nhận** (câu hỏi mở 1).
4. **Tốn thời gian:** mỗi sự kiện mở một `Snapshot`. Chưa đo trên 10 nghìn căn.
5. **Phiền MG khi chia sẻ:** nay hỏi mỗi lần. Đỡ bằng một chạm A8 và S4 "Lần sau không hỏi nữa".
6. **MG chọn «Luôn coi là còn trống» rồi chia sẻ căn đã thuê:** khách thấy căn sai, thẻ kho bị làm tươi sai. Đỡ bằng nhật ký phạt nguồn `send_auto` và dấu ẩn khi có MG báo thuê.
7. **Đổi hành vi cũ:** gợi ý ẩn ở 40 ngày thay vì 60; kho ẩn thẻ ngay khi có báo thuê (trước đây chỉ khi trái chiều trong 7 ngày); kho dùng tuổi nhóm thay tuổi từng bản.

### 10.2 Test chấp nhận cần viết (Opus viết, không do người code tự viết)
Mỗi ca kiểm cả bot lẫn mini app (kiểu `tests/test_write_parity.py`) khi có lớp vỏ.

**Bất biến: căn của MG khác không bao giờ đổi**
1. Với **mọi** đường trong mục 2 và 6 (E1, E2, E3, E4, E4b, E5, E7, E8, E9, 4 tín hiệu mạnh, 3 tín hiệu yếu, A1c, gỡ dấu, hold, `tick`), dựng nhóm 3 MG (A làm, B và C cùng căn ≥ 3 ảnh). Chụp các cột `status`, `confirmed_at`, `last_shared_at`, `soft_signal_at`, `updated_at` của mọi căn B, C trước và sau: **bằng nhau**. Không có dòng mới trong `listing_refresh_log` hay `tg_listing_status_log` của B, C. Test này chạy theo tham số, mỗi đường một ca.
2. Đọc mã: `db/availability.py` không có câu `UPDATE tg_listings` (kiểm bằng tìm chuỗi trong test).

**Làm tươi thẻ kho (E1, E2, E3)**
3. Hai MG, 3 ảnh chung, giá lệch 15%, bài mới hôm nay: bản cũ 25 ngày của MG kia **ẩn** trước, **hiện** trên `/kho`, bot khách, `renter_stock` sau; `/s/` và gợi ý của MG kia vẫn thấy tuổi 25 ngày (chip "chưa chắc").
4. 2 ảnh chung → không lan; đặt `AVAIL_MIN_SHARED_PHOTOS = 2` → lan.
5. Giá lệch 25% → không lan. Thiếu giá một bên → lan.
6. Cùng một MG, 5 ảnh chung → không lan.
7. Nhãn "khác căn" của Khanh → không lan. SAMEMG2 "đăng như căn mới" → không lan.
8. Chuỗi A–B–C (A–B 3 ảnh, B–C 3 ảnh, A–C 0 ảnh): A đăng mới → `kho_group_fresh` có B, không có C.
9. Bài chuyển tiếp ngày gốc 10 ngày trước → không lan; căn của người gửi vẫn tươi.
10. Bài chép nguyên văn (Jaccard ≥ 0,9) → không lan cho bản đó; căn của người gửi vẫn tươi.
11. Bản nhận không có dòng mới trong `listing_refresh_log`, không bị phạt.

**Dấu ẩn (E4, E4b, E5, E9)**
12. E4 qua nút bot, mini app, ghi deal → cùng kết quả: thẻ kho của nhóm biến mất khỏi `/kho`, bot khách, `renter_stock`; căn B vẫn `submitted`, vẫn trên `/s/` và gợi ý của B.
13. E4b MG báo Đã cọc → như 12, căn của MG đó `deposited`.
14. E5 khách "đã cọc" → thẻ kho ẩn; căn khách nói giữ nguyên; `deal_gap` vẫn ra như cũ. "Có thể chốt" → không đổi gì.
15. Người đặt dấu tự về `submitted` → dấu gỡ, thẻ hiện. Với `deposit_said`, MG chủ căn bấm Còn trống → dấu gỡ.
16. MG khác bấm Còn trống 5 ngày sau dấu → hold, thẻ vẫn ẩn, Khanh nhận 1 tin. Khanh bấm Hiện → hold giải và dấu gỡ.
17. MG khác đăng bài mới 31 ngày sau dấu → dấu tự gỡ, thẻ hiện, có dòng `kho_mark_lift` lý do `relisted`. Chạy `tick` hai lần → như một lần.
18. Hai báo thuê → hai dấu; gỡ một → thẻ vẫn ẩn.
19. XRENTCONFIRM: A báo căn của B đã thuê → căn B không đổi tới khi B bấm (giữ test cũ 29/11).

**Hỏi khi chia sẻ (mục 4)**
20. Mặc định: mọi lần chia sẻ hỏi, kể cả căn 1 ngày tuổi. A8 → căn của MG tươi + thẻ kho tươi + gửi. A9 một căn → căn đó `rented` + dấu ẩn + gửi phần còn lại + A10. Tất cả A9 → A11, không tạo trang.
21. S4 → cột `brokers` đổi, câu S5, lần sau không hỏi. Cài đặt S3: chia sẻ → căn của MG `confirmed_at = now`, nhật ký nguồn `send_auto`, thẻ kho tươi; căn MG khác không đổi (ca của test 1).
22. Các đường /send, link, /m/, Thư ký cùng gọi `share_mode`. Inline gửi luôn rồi A13 (không A13 khi S3). Guest không đưa căn tuổi riêng > 15 ngày.
23. Không có khoảng im lặng: sau A8 luôn có A12 hoặc kết quả.
24. Cài đặt lưu ở máy chủ: đổi máy/mở web vẫn giữ; không có khoá CloudStorage nào cho nó.

**Lọc theo tuổi (mục 5)**
25. Tuổi riêng 14 ngày: `/s/` không chip. 16: chip `uncertain`. 41: ẩn ở `/s/` và gợi ý.
26. Kho: bản 20 ngày tuổi riêng, nhóm có xác nhận 3 ngày trước → hiện; không có → ẩn.
27. Đổi ngưỡng trong Quản trị → đổi ngay. Ngưỡng ẩn ≤ ngưỡng chưa chắc → Quản trị từ chối lưu.
28. `AVAIL_ENABLED` tắt → mọi ca về như origin/main (so ảnh chụp dữ liệu trước/sau).

**Tín hiệu ngầm (mục 6)**
29. MG nhận buổi xem → căn của MG đó tươi + thẻ kho tươi. Dời lịch → tươi mềm có trần 7 ngày. Giảm giá → tươi mềm. Tăng giá → không gì. Debrief "đã có người thuê" → A1c, không đổi, không ẩn.

### 10.3 Đo trước và sau
- **Trước khi bật** (chỉ đọc, bản sao DB):
  - P/R của cổng (≥ 3 ảnh, Hamming ≤ 5, giá ≤ 20%) trên 208 cặp nhãn.
  - Số nhóm khác MG trên staging, prod và RID.
  - Thời gian một lần `peers()` trên bản sao 8 nghìn căn: p50/p95. Ngưỡng p95 ≤ 300 ms; vượt thì đưa lan vào hàng việc nền.
  - Số thẻ kho hôm nay ẩn vì tuổi, và số sẽ hiện lại khi dùng tuổi nhóm (chạy công thức mới chỉ in).
  - Phân bố tuổi riêng trên `/s/` và gợi ý theo 3 dải.
- **Sau 7 ngày bật trên staging:** số dòng `availability_events` theo loại; số dấu ẩn đặt, gỡ theo lý do, số hold tạo từ dấu; **tỉ lệ thẻ ẩn vì báo thuê rồi hiện lại trong 7 ngày** (A30, thay số đo "MG kia tự mở lại" của mục bổ sung cũ); số lần hỏi khi chia sẻ trên mỗi lần chia sẻ; số MG chọn S3.
  Cổng đề xuất: tỉ lệ hiện lại trong 7 ngày ≤ 20%. Cao hơn nghĩa là ghép nhầm nhiều, siết cổng.

### 10.4 Cách lùi
- Một nút: `AVAIL_ENABLED = 0`. Móc không làm gì, `excluded_ids` về công thức tuổi riêng, bỏ qua `kho_marks`; phía đọc `/s/` và gợi ý về luật cũ (60 ngày, không lọc `/s/`).
- Dữ liệu: không có căn riêng nào bị hệ thống đổi, nên không cần script trả trạng thái. Xoá/bỏ qua hai bảng `kho_group_fresh`, `kho_marks` là đủ. Riêng `confirmed_at` ghi bởi E8 («Luôn coi là còn trống») là lời của chính MG, giữ.
- Code: mỗi lượt một commit, lùi riêng được.

---

## 11. Thứ tự làm (4 lượt, mỗi lượt một commit)

| Lượt | Nội dung | Ước số dòng (code + test) | Cổng |
|---|---|---|---|
| L1 | `db/availability.py` (`peers`, `on_confirmed`, `kho_fresh_ts`, `own_hidden_ids`); bảng `kho_group_fresh`, `availability_events`; đổi công thức tuổi trong `kho_age.excluded_ids` + bảng điều khiển tuổi kho; 7 khoá settings; móc E1/E2/E3; lọc tuổi riêng `/s/`, `matching`; nhãn Quản trị A17, A18, A20–A23, A26, A27 | ~250 + ~250 | test 1–11, 25–28; đo P/R, thời gian, số thẻ hiện lại trước khi gộp |
| L2 | Bảng `kho_marks`, `on_bad_news`, `lift_marks_for`, `tick`; móc E4/E4b/E5; hold từ dấu; nút Hiện gỡ dấu; A28–A30 trên trang tuổi kho | ~200 + ~250 | test 1 (phần L2), 12–19; ảnh 390px trang tuổi kho |
| L3 | Hỏi mỗi lần chia sẻ: `share_mode`, cột `brokers`, Cài đặt S1–S3/S6, S4/S5, lớp vỏ /send, link, /m/, Thư ký, inline (A13, A19), Guest; E7/E8/E9; A1c cho hai lời khách; câu A2–A5, A7–A13, A16 | ~300 + ~250 | test 1 (phần L3), 20–24; ảnh 390px tấm đáy hỏi khi chia sẻ (bàn phím đóng/mở) và mục Cài đặt |
| L4 | Tín hiệu ngầm (4 mạnh, 3 yếu) + cột `soft_signal_at` | ~120 + ~150 | test 1 (phần L4), 29; đo lại phân bố tuổi |

Tổng ước ~870 dòng code + ~900 dòng test (bản trước ~1.200 + ~1.050; bớt nhờ bỏ câu hỏi B, hẹn giờ 3 ngày, nhánh nợ phí, nhánh rời nhóm, script lùi trạng thái).

Tầng test theo luật 15/11. L1 và L2 sửa tệp dùng chung (`db/listings.py`, `listings/write_core.py`, `db/kho_age.py`), nên trước khi gộp chạy thêm tầng 2.

---

## 12. Câu hỏi mở cho Khanh

Năm câu cũ (Q1–Q5 của bản trước) đã duyệt ngày 10/12; theo phạm vi mới: Q1 hết hiệu lực (nay hỏi mỗi lần), Q2 giữ (lan lên kho), Q3 giữ, Q4 giữ (Đã cọc tính như Đã thuê, nay là dấu ẩn kho), Q5 hết đối tượng. Câu mới:

1. **Thẻ kho hiện nhờ tuổi nhóm, nhưng trong thẻ có bản của MG đã lâu không xác nhận.** Khách liên hệ qua thẻ có thể tới MG đó.
   *Đề xuất:* thẻ hiện theo tuổi nhóm, nhưng một bản có tuổi riêng > `AVAIL_HIDE_DAYS` (40) không được đứng làm bản đại diện/liên hệ của thẻ; thẻ còn ít nhất một bản thì vẫn hiện. **Chưa kiểm** thẻ hiện liên hệ của bản nào (`kho_review.build_entry`).
2. **Dấu ẩn tự gỡ sau bao lâu khi có tin còn trống mới?**
   *Đề xuất:* 30 ngày (`AVAIL_KHO_MARK_RELEASE_DAYS`). Dưới 30 ngày thì báo Khanh quyết (luật 21/11).
3. **«Luôn coi là còn trống» có áp cho Đề xuất liên MG (XBROKER2) không?** XBROKER2 đang hỏi mọi lần (17/11).
   *Đề xuất:* có, một luật cho mọi đường chia sẻ; MG chưa chọn S3 thì vẫn hỏi mọi lần như hôm nay.
4. **A báo căn của B (không phải bản của A) đã thuê (XRENTCONFIRM) có ẩn thẻ kho ngay không?**
   *Đề xuất:* không. Giữ 29/11 nguyên; thẻ chỉ ẩn khi B trả lời Đã thuê (lúc đó đi E4).

---

## Ba nhãn

- **Đã xác minh** (đọc code origin/main `49a48311` và cây làm việc 10/12, đo trong `ui/availability-2026-12-10/`):
  - mọi tệp:dòng trong mục 2, 3, 4, 6;
  - `kho_age.excluded_ids` là cửa đọc duy nhất của kho (`db/public_stock.py:105-107`), ẩn theo tuổi riêng ở 19 ngày và theo hold;
  - `renter_stock` đọc kho qua `public_stock.stock_index` + `kho_copies` (`renter/renter_stock.py:67-73`);
  - cổng nợ chỉ chặn đường đưa căn không-`submitted` về `submitted` (`db/listing_rules.py:1127`, `:1183-1186`);
  - chỉ 3 chỗ ghi `confirmed_at` và 1 chỗ ghi `last_shared_at`;
  - `/s/`, `renter_stock`, `public_stock` không tự đọc tuổi;
  - luật F cho `SURE` với ≥ 2 ảnh hoặc 1 ảnh + trường; P/R các cổng trên 208 cặp; số nhóm RID ở ≥ 2 và ≥ 3 ảnh;
  - staging có 0 nhóm khác MG.
- **Thiếu bằng chứng:**
  - P/R ở Hamming ≤ 5 (đo dùng ≤ 4);
  - ngưỡng 15/40 ngày cho nhóm Telegram/Zalo (đo trên Nhà Tốt, nơi tin tự hết hạn);
  - ngưỡng 30 ngày tự gỡ dấu ẩn;
  - tỉ lệ đăng lại khi căn đã thuê.
- **Chưa ai kiểm:**
  - intake có giữ ngày gốc của tin chuyển tiếp hay không;
  - đường cầu Zalo/WA có đi qua `refresh_listing` hay không;
  - thời gian chạy `peers()` trên DB lớn;
  - thẻ kho hiện liên hệ của bản nào (`kho_review.build_entry`);
  - `_move` của admin ẩn căn;
  - A2/A3 có trùng khoá nút cũ hay không;
  - cơ chế `rented → deposited` không ghi sự kiện (staging).

---

## Phụ lục F. Điểm độ tươi dùng chung (đặc tả, 10/12/2026, CHƯA DUYỆT)

Khanh quyết 10/12: (1) một điểm độ tươi cho **mọi** nơi xếp hạng căn; (2) MG thấy được: chấm độ tươi trên mỗi dòng căn + một dòng «N căn sắp tụt hạng» ở trang chính mở màn xác nhận hàng loạt «Còn trống cả N»; (3) sửa chữ tin nhắc ngày 14 để nói hậu quả. Phụ lục này chỉ đặc tả hành vi, API và test; mẫu màn do agent khác dựng. Không có code.

Đọc trên origin/main `5715b9f6` (10/12). Nguyên tắc giữ nguyên khung đầu tệp: **căn riêng chỉ tính từ tín hiệu trên căn của chính MG đó**; thẻ kho TrueNest dùng tuổi kho của nhóm (mục 1.4, `kho_fresh_ts`).

### F.1 Mọi nơi đang xếp hạng hoặc sắp thứ tự căn (đo bằng grep + đọc code)

Hình dung: hôm nay có **một bộ máy xếp hạng có tính tuổi** (`db/matching.py`) và khoảng **mười nơi khác tự sắp theo giá, theo ngày tạo, hoặc theo điểm chất lượng**, không nhìn tuổi. Ngoài ra có **năm cách đếm tuổi khác nhau**.

**a) Nơi sắp thứ tự căn cho khách hoặc cho MG chọn gửi (17 chỗ, 12 tệp)**

| # | Nơi (tệp:dòng) | Dùng ở | Sắp theo gì hôm nay | Có dùng tuổi? |
|---|---|---|---|---|
| 1 | `db/matching.py:265-283` `_compare_rank_items`, gọi từ `_rank` `:761` | gợi ý khớp khách (`client_matches` `:772`), Đề xuất liên MG (`responder_candidates` `:909`), căn tương tự (`similar_listings` `:811`), số «N căn hợp» (`header_matches` `:828`), Thư ký (`db/secretary.py:369`), báo căn mới hợp khách (`db/client_match_notice.py:56`), danh sách chọn gửi (`db/send_rules.py:97`) | căn `uncertain` sau; rồi `raw_score` (điểm khớp **đã nhân** hệ số tuổi), từ khoá, **tuổi**, số ảnh, id | **có**: nhân `freshness()["multiplier"]` ở `:683` (7/14/30/60 ngày → 1,0/0,9/0,7/0,5/0) + tuổi làm khoá phụ thứ 3; ẩn khi > `STALE_AFTER_DAYS` 60 (`:736-740`) |
| 2 | `db/matching.py:897` `listing_clients` | màn «khách hợp căn này» | như #1, nhưng mọi dòng là cùng một căn | tuổi như nhau trên mọi dòng → không đổi thứ tự (chỉ ẩn khi quá cũ, `:867-870`) |
| 3 | `db/near_match.py:125` `_near_items` | căn gần khớp (liên MG) | `-score` (đã nhân tuổi), chất lượng, id | **có**, gián tiếp qua `matching.score`; bỏ căn quá cũ `:116-118` |
| 4 | `db/near_match.py:192` | thứ tự MG trong gần khớp | bậc gần, điểm căn đầu, chất lượng, id | gián tiếp |
| 5 | `db/guest_reply.py:76` `own_matches` | Guest (bot trả khách thay MG) | `matching.score` giảm dần | gián tiếp qua hệ số; **không lọc căn quá cũ** (căn 61 ngày có điểm 0 nhưng vẫn vào danh sách) |
| 6 | `broker_clients/feat_inline.py:83-94` | kết quả @bot inline | ngày tạo mới nhất trước (`list_broker_listings` `ORDER BY created_at DESC`, `db/listings.py:865`) | **không** |
| 7 | `db/public_stock.py:189` `stock_index` | `/kho` mặc định, bot khách | giá tăng, id | **không** (tuổi chỉ dùng để ẩn qua `kho_age.excluded_ids`) |
| 8 | `webapp/kho_public.py:248-251` | `/kho` khi khách chọn «giá giảm» / «mới» | giá giảm / `updated_at` giảm | «mới» dùng `updated_at` (sửa giá cũng tính là mới), **không** dùng tuổi xác nhận |
| 9 | `renter/renter_stock.py:122` `stock_units` | kho trong bot khách (`renter_stock`) | giá tăng, id | **không** |
| 10 | `renter/renter_offers.py:650-658` `_home_order`, `:828`, `:836`; thứ tự MG `:829-834` | trang Đề xuất của khách | đã hết, gần khớp, vượt ngân sách, độ hợp `fit`, giá, thứ tự đề xuất | **không** |
| 11 | `db/unit_pick.py:43` `copy_order`, `:58` `offer_order` | bản nào của một căn được hiện (kho, Đề xuất) | còn sống, khách đã chọn, giá hợp lý, giá thấp, id | **không** |
| 12 | `db/unit_pick.py:104` `_quality_order` | chọn bản đại diện khi bằng giá | chất lượng, rồi `confirmed_at` mới hơn | **có** (khoá phụ, đọc thẳng `confirmed_at`, bỏ qua chia sẻ) |
| 13 | `webapp/broker_page.py:188` | /m/ «Căn nổi bật» tự động (`FEATURED_AUTO` = 3) | 3 căn tạo mới nhất (`:96` `ORDER BY created_at DESC`) | **không** |
| 14 | `webapp/broker_page.py:199`, `:751` | /m/ phần còn lại, /m/ khi lọc | giá tăng, id | **không** |
| 15 | `db/sponsor_offers.py:183` `pick_state` | màn chọn căn tài trợ của MG | gửi được trước, rồi ngày tạo mới nhất | **không** |
| 16 | `db/lead_priority.py:109` `broker_priority` | ưu tiên nhận khách (Premium báo trước 5 giây) | `listing_quality` | **không** (ứng viên đã qua `match`, tức đã bỏ căn quá cũ) |
| 17 | cổng điểm: `db/match.py:79` (≥ 40), `db/near_match.py:120` (≥ 40), `db/sponsor_offers.py:112` (`MIN_FIT` 60) | ai được nhận yêu cầu, căn nào được mua chỗ tài trợ | so điểm đã nhân tuổi với ngưỡng | **có** gián tiếp: căn 31 ngày có điểm khớp 70 → 35, rớt cổng 40 |

**b) Danh sách việc của MG (không phải xếp hạng cho khách, chỉ ghi để biết):** `db/today.py:148` (căn cần làm mới, cũ nhất trước), `listings/feat_stale.py:66` (lượt hỏi/xem nhiều trước), `webapp/api.py:289` + `db/listings.py:1233` (Quản lý căn: ngày tạo mới nhất trước), `webapp/api_posts.py:59`, `db/kho_age.py:321` (Quản trị).

**c) Năm cách đếm tuổi đang cùng tồn tại:**

| Nơi | Đồng hồ | Bậc |
|---|---|---|
| `db/matching.py:473-484` `freshness` | `fresh_ts` (xác nhận + chia sẻ có trần) | 7/14/30/60 |
| `core/utils.py:210-220` `freshness_badge`, gọi ở `:799` | `confirmed_ts` (bỏ qua chia sẻ) | 3/14/30 |
| `db/today.py:33-61` | `fresh_ts`, lùi về `updated_at`/`created_at` | 14 |
| `db/kho_age.py:45-48`, `:96`, `:123` | `fresh_ts` | 14 hỏi, 14 + 5 = 19 ẩn khỏi kho |
| `webapp/api.py:1663-1667` | **hai đồng hồ trong một hàm**: số ngày từ `confirmed_ts`, bậc từ `freshness()` (`fresh_ts`) | 7/14/30/60 |

Thêm hai chỗ lệch nhỏ: docstring `db/listings.py:119-120` ghi «Ranking badges still read confirmed_ts» nhưng `matching.freshness` đã đọc `fresh_ts`; `reminders/feat_notify.py:534` `sweep_stale_listings` không có nơi gọi (đã ghi trong `docs/reviews/bot-ux-review-2026-10-24.md:101`).

**Số đo nền (DB Windows `broker_bot.db`, đọc chỉ-đọc 10/12):** 320 căn đang đăng của 2 MG; 317 căn ở dải 30–60 ngày, 3 căn ở 14–30, 0 căn dưới 14 ngày. Tức là hôm nay 99% căn mang cùng hệ số 0,5 và tuổi **không phân biệt được căn nào** trên DB này. DB này là dữ liệu thử, không đại diện; số thật phải đo trên bản chép DB staging (F.6).

### F.2 Định nghĩa điểm độ tươi

**Một mô-đun duy nhất `db/freshness.py`.** Mọi nơi trong F.1a đọc tuổi qua đây; không nơi nào được tự đọc `confirmed_at`, `confirmed_ts`, `fresh_ts`, `last_shared_at` để xếp hạng.

- `anchor_ts(row, now)` — **mốc tươi của căn riêng**:
  `max(confirmed_ts, min(last_shared_at, confirmed_ts + N), min(soft_signal_at, confirmed_ts + N))`, với N = `SHARE_FRESH_MAX_DAYS`.
  - Tín hiệu mạnh (mục 6) đã ghi thẳng `confirmed_at`, nên `max(confirmed_at, tín hiệu mạnh)` chính là `confirmed_ts`.
  - Tín hiệu yếu có trần N ngày, như `fresh_ts` hôm nay (`db/listings.py:118-128`); `soft_signal_at` là cột của lượt L4.
  - Chỉ đọc cột của **chính dòng đó**, tức là tín hiệu trên căn của chính MG chủ.
- `kho_anchor_ts(conn, row, now)` = `availability.kho_fresh_ts` (mục 3): max(mốc riêng, `kho_group_fresh`). Chỉ dùng cho thẻ kho (#7, #8, #9).
- `level(row, now, *, kho=False)` → `{level, age_days, mult, next_level, drop_in_days}`.
- `rank_mult(row, now)` = `level(...)["mult"]`.
- `order_key(row, now, *, kho=False)` = `(hạng bậc, -mốc)`: khoá phụ cho nơi sắp theo giá.
- `matching.freshness`, `core.utils.freshness_badge`, `today._age_days_float`, `kho_age._freshness`, `webapp/api.py:1663` thành lớp bọc mỏng của `level()`. Giữ emoji/nhãn cũ cho bot tới khi câu mới được duyệt.

**Bậc: ba mức, khớp đặc tả (15/40), bỏ bậc 7/14/30/60 của matching.**

| Mức | Tuổi (ngày) | Hệ số xếp hạng | Ý nghĩa |
|---|---|---|---|
| xanh | < `AVAIL_UNCERTAIN_DAYS` (15) | 1,0 | bình thường |
| vàng | 15 … `AVAIL_HIDE_DAYS` (40) | **0,7** | «chưa chắc» trên `/s/`; xếp sau căn xanh |
| xám | > 40 | 0 (bị loại) | ẩn khỏi `/s/`, gợi ý, Guest, inline; đã ẩn khỏi kho từ ngày 19 theo tuổi kho |

Lý do chọn ba mức chứ không giữ 7/14/30/60:
- MG nhìn chấm phải hiểu ngay; năm mức thì không nói được «làm gì để lên lại».
- Bậc trùng với hai ngưỡng đã có trong Quản trị (mục 8), nên **một khoá đổi thì mọi nơi đổi theo**.

Lý do chọn 0,7:
- Đó là hệ số của dải 14–30 ngày hôm nay; căn vàng cần điểm khớp ≥ 58 để qua cổng 40 (40 / 0,7), như dải 14–30 hôm nay.
- So với hôm nay:
  - dải 7–14 ngày lên 1,0 (từ 0,9);
  - dải 30–40 ngày lên 0,7 (từ 0,5);
  - dải 40–60 ngày bị ẩn (từ 0,5).

Mức 0,7 và cả ba ngưỡng là **thiếu bằng chứng**: chưa ai đo khách chọn căn theo tuổi.

**Kết hợp với thứ tự hiện có ở từng nơi.** Luật chung:
- nơi đã xếp theo **điểm khớp** thì **nhân** hệ số;
- nơi xếp theo **giá hoặc lựa chọn người dùng** thì tuổi chỉ là **khoá phụ**, đứng ngay sau các khoá «được/không được» và trước giá.

| # | Cách dùng | Ghi chú |
|---|---|---|
| 1, 3, 4, 5, 17 | nhân `rank_mult` vào điểm khớp (thay `freshness()["multiplier"]` ở `matching.py:683`); khoá phụ tuổi trong `_compare_rank_items` đổi sang `-anchor_ts` | Guest (#5) đổi sang `matching.client_matches` để tự có lọc căn quá cũ; mục 4 đã quyết Guest chỉ đưa căn xanh (≤ 15 ngày) |
| 6 inline | không truy vấn: `order_key` rồi ngày tạo; có truy vấn: giữ lọc, sắp theo `order_key` | khớp mục 4 (căn quá 15 ngày xếp sau, dấu ⏳ A19) |
| 7, 9 kho mặc định | `order_key(kho=True)` rồi giá, id | thẻ kho đã ẩn sau ngày 19, nên thực tế chỉ còn xanh (< 15) trước vàng (15–19) |
| 8 kho «giá giảm» | giá giảm, rồi `order_key(kho=True)` | khách chọn giá thì giá thắng |
| 8 kho «mới» | `-kho_anchor_ts` thay `updated_at` | «mới» = mới xác nhận còn trống, không phải mới sửa |
| 10 Đề xuất của khách | thêm `order_key` (mốc **riêng** của bản đang hiện) sau `fit`, trước giá | Đề xuất là lời của MG đề xuất nên dùng tuổi riêng |
| 11 bản hiện của một căn | thêm khoá «bậc riêng không phải xám» sau «còn sống» và «khách đã chọn» | thi hành quyết định Khanh 10/12 câu 1: bản quá 40 ngày không làm bản đại diện |
| 12 | `-anchor_ts` thay `confirmed_at` | |
| 13 /m/ nổi bật tự động | 3 căn có `order_key` tốt nhất thay 3 căn tạo mới nhất | nhóm «Căn nổi bật» MG tự chọn giữ nguyên thứ tự của MG |
| 14 /m/ phần còn lại | `order_key` rồi giá | /m/ là trang của chính MG: tuổi riêng |
| 15 chọn căn tài trợ | «gửi được» trước, rồi `order_key` | xem luật tài trợ dưới đây |
| 16 ưu tiên Premium | **không đổi** | |
| b) danh sách việc | không đổi thứ tự; chỉ đọc tuổi qua `level()` | Quản lý căn giữ «mới tạo trước», thêm chấm + chip lọc (F.3) |

**Không phá luật đã có:**
- *Căn tài trợ* (memory 13/11, chốt 07/12):
  - mục riêng có nhãn, không chen vào các căn tự nhiên, chỉ gửi khi yêu cầu đã đủ chỗ miễn phí;
  - điểm độ tươi **không** đưa căn tài trợ vào hay ra khỏi danh sách tự nhiên, và không đổi thứ tự trong mục tài trợ (`renter/renter_offers.py:749-795`, theo thứ tự giữ chỗ);
  - thêm một điều kiện cho «gửi được» ở `sponsor_offers.listing_state`: căn **xám** không mua chỗ được. Điều này khớp cổng chất lượng đã đề xuất 13/11 («còn hạn xác nhận»).
- *Ưu tiên Premium* (memory 06/12, `db/lead_priority.py`): ưu tiên là **thời điểm báo** (trước 5 giây), không phải thứ hạng căn. Không đổi. Ứng viên đi qua `match` nên tự nhận bộ lọc mới.
- Luật «căn `uncertain` luôn sau căn đã xác nhận» (`matching.py:268-270`) đứng trước hệ số, giữ nguyên.

### F.3 API cho mini app

**1. Độ tươi trong danh sách căn.** `listing_summary` (`webapp/api.py:99`) và mọi dòng căn trong `/api/clients/:id/matches`, `/api/listings`, chọn gửi thêm:
```
"fresh": {"level": "green"|"yellow"|"grey", "age_days": 16,
          "next_level": "grey", "drop_in_days": 24,
          "soon": false,
          "thresholds": {"yellow_from": 15, "grey_from": 41, "warn_days": 2}}
```
- `drop_in_days` = số ngày nguyên (làm tròn lên) tới khi sang mức thấp hơn; căn xám thì `null`.
- `thresholds` đọc từ `AVAIL_UNCERTAIN_DAYS`, `AVAIL_HIDE_DAYS` và khoá mới `FRESH_WARN_DAYS`, để mini app không tự viết số.
- Cờ `attn` hiện có (`webapp/api.py:94-95`, mốc 14) đổi thành `level != "green"`, để chip «Cần chú ý» và chấm nói cùng một điều.
- Ba mức map sang token màu trạng thái có sẵn trong `v3/tokens.css`, không thêm màu.

**2. Số căn sắp tụt hạng cho trang chính.**
- «Sắp tụt» = căn của chính MG, trạng thái `submitted`/`uncertain`, đang xanh hoặc vàng, và `drop_in_days ≤ FRESH_WARN_DAYS`.
- Khoá mới `FRESH_WARN_DAYS`: mặc định 2, khoảng 1–7, nhóm `broker` trong `REGISTRY`.
- Với mặc định, «sắp tụt» là căn ở ngày 13–14 (sắp sang vàng) hoặc ngày 38–40 (sắp bị ẩn).
- Trả trong payload trang chính, cùng chỗ với dòng «Tin cần làm mới» (`db/today.py:352-357`):
  `{"kind": "fresh_drop", "n": 4, "ids": [...], "target": "/listings/confirm"}`.
- Dòng xuất hiện khi n ≥ 1 và chiếm một trong 3 dòng «Hôm nay» (xem câu hỏi mở F-Q4).

**3. Xác nhận hàng loạt.**

`POST /api/listings/confirm-available`, thân `{"ids": [...]}`, tối đa 50 id.
- Máy chủ tự tính lại tập «sắp tụt + đã vàng» của MG. Id ngoài tập đó, hoặc không phải của MG, bị bỏ và trả trong `skipped` kèm lý do (`not_owner`, `not_due`, `status`).
- Với mỗi id gọi `listing_rules.refresh_listing(broker_id, id, "available", source="bulk", check_velocity=False)` (`db/listing_rules.py:1162`). Không viết đường ghi thứ hai.
  - Mỗi căn ghi `listing_refresh_log` như bấm tay.
  - Gắn nhãn `bulk` để không cộng vào cửa sổ cảnh báo tốc độ (cùng cách nhãn `send`, `:1191-1194`). Nếu không làm vậy, một lần bấm 10 căn sẽ tự bật cảnh báo.
  - Mỗi căn gọi `availability.on_confirmed(id, "bulk")` để làm tươi thẻ kho của nhóm (E3).
- Trả `{"ok": [...], "failed": [{"id", "kind"}], "skipped": [...]}`. `kind` lấy từ `refresh_listing`: `debt_overdue` (căn `uncertain` gặp cổng nợ, `:1183-1186`), `missing_info`, `not_found`. Không gộp lỗi thành một.
- Bốn trạng thái: đang tải, rỗng («không còn căn nào sắp tụt»), lỗi mạng, 401. Nút đáy chính «Còn trống cả N»; bấm thì hiện «đang xác nhận…» tới khi xong (luật «không bao giờ im lặng»).
- **Luật phạt khai sai:** giữ nguyên `db.refresh.flag_false_refresh` (`db/refresh.py:60-101`): mỗi căn báo sai bị trừ 10 điểm; 3 lần thì khoá Đề xuất 7 ngày.
  - Mỗi căn trong lô là **một lời xác nhận riêng**, đúng tinh thần quyết định «Luôn coi là còn trống» (khung Quyết định 10/12).
  - Câu trên màn (F7) nói rõ điều đó trước khi bấm.
  - Một lô có 3 căn sai có thể khoá ngay: câu hỏi mở F-Q6.

**4. Chấm trên mỗi dòng căn.** Mini app vẽ chấm theo `fresh.level` trên dòng căn ở Quản lý căn, chọn gửi, Căn hợp với khách. Chạm chấm không làm gì (không thêm chạm); chú thích ba mức nằm trong màn xác nhận và Trợ giúp. Mẫu do agent khác làm.

### F.4 Tin nhắc ngày 14: câu hiện có và câu đề xuất (CHƯA DUYỆT)

Câu hiện có (chép nguyên văn từ origin/main):
- **(a)** Bản tin sáng, `db/remind_digests.py:108`: «• Tin cần làm mới — {stale_count} căn quá 14 ngày»
- **(b)** Dòng Hôm nay, `db/today.py:353-356`: nhãn «Tin cần làm mới», phụ «{n} căn quá {days} ngày»
- **(c)** Thẻ từng căn, `listings/feat_stale.py:267-271`: «📋 {Pn} có <b>{total}</b> tin cũ cần cập nhật (đang hiện {i}/{total}):» … «Chọn trạng thái hoặc bỏ qua tin này nhé 👇»
- **(d)** Nhắc kho, `broker_clients/feat_match.py:1548`: «%d tin của %s đã quá %d ngày chưa xác nhận. Căn còn trống không?»
- **(e)** `reminders/feat_notify.py:521-523` («… đã cũ (&gt;14 ngày)» / «Tin cũ khó được khách chọn. Cập nhật trạng thái nhé!») không có nơi gọi. Không sửa; đề xuất xoá ở lượt dọn.

Không câu nào nói hậu quả cụ thể. Câu (e) có nói nhưng không bao giờ được gửi.

| Mã | Thay | Tiếng Việt | English |
|---|---|---|---|
| F1 | (a) | • Tin cần làm mới — {n} căn quá 14 ngày chưa xác nhận, khách sẽ thấy sau căn mới xác nhận | • Listings to refresh — {n} not confirmed for over 14 days; clients will see them after recently confirmed ones |
| F2 | (b) phụ | {n} căn quá {days} ngày · đang xếp sau | {n} over {days} days · ranked lower |
| F3 | (c) dòng đầu | 📋 {Pn} có <b>{total}</b> tin quá 14 ngày chưa xác nhận (đang hiện {i}/{total}). Chưa xác nhận thì căn xếp sau căn mới; quá 40 ngày khách không thấy nữa. | 📋 You have <b>{total}</b> listings not confirmed for over 14 days (showing {i}/{total}). Unconfirmed listings rank below fresh ones; after 40 days clients no longer see them. |
| F4 | (d) | {n} tin của {ban} đã quá {d} ngày chưa xác nhận. Thêm {k} ngày nữa căn rời kho TrueNest; tới ngày 40 khách của {ban} cũng không thấy. Căn còn trống không? | {n} of your listings have not been confirmed for over {d} days. In {k} more days they leave the TrueNest catalogue; after 40 days your own clients stop seeing them too. Are they still available? |
| F5 | dòng mới trang chính | {n} căn sắp tụt hạng | {n} listings about to drop |
| F5b | phụ của F5 | Xác nhận còn trống để giữ thứ hạng | Confirm they're available to keep their place |
| F6 | nút đáy màn xác nhận | Còn trống cả {n} căn | All {n} available |
| F7 | dòng dưới danh sách màn xác nhận | Mỗi căn được tính là {ban} xác nhận còn trống; báo sai bị trừ điểm uy tín như bấm từng căn. | Each listing counts as you confirming it is available; a wrong confirmation costs reputation points, just like confirming one by one. |
| F8 | sau khi xác nhận | Đã xác nhận {k} căn. {m} căn chưa xác nhận được: {lý do}. | Confirmed {k} listings. {m} could not be confirmed: {reason}. |
| F9 | chú thích ba chấm | Mới xác nhận · Chưa chắc · Khách không thấy | Recently confirmed · Uncertain · Hidden from clients |

Ghi chú:
- `{k}` trong F4 là `5` hôm nay (ẩn kho ở 14 + 5).
- F3 chỉ thay dòng đầu; các nút và câu «Chọn trạng thái…» giữ nguyên.
- Tiếng Anh theo BOTLANG (`core/broker_lang` `bt()`, dfacfb24).
- Tổng 10 câu mới, cần Khanh duyệt nguyên văn trước khi code.

### F.5 Test chấp nhận cần viết (Opus viết, người code không tự viết)

1. **Một hàm duy nhất (quét mã):**
   - trong 12 tệp của F.1a, không còn chỗ đọc thẳng `confirmed_at`, `confirmed_ts(`, `fresh_ts(`, `last_shared_at` để sắp hay nhân;
   - chỉ `db/freshness.py` được đọc các cột đó;
   - `matching.freshness`, `core.utils.freshness_badge`, `today._age_days_float`, `kho_age._freshness` gọi `freshness.level`.
2. **Căn tươi đứng trước khi điểm khớp ngang nhau**, mỗi nơi một ca: hai căn giống hệt nhau (cùng giá, ảnh, trường), tuổi 3 và 20 ngày. Căn 3 ngày đứng trước ở:
   - #1 (`client_matches`, `responder_candidates`), #3, #5, #6 (truy vấn rỗng và có truy vấn);
   - #7, #8 «mới», #9, #10, #11 (bản đại diện), #13, #14, #15.

   Mỗi ca kiểm cả chiều ngược (đảo tuổi thì đảo thứ tự), để không đạt nhờ id.
3. **Đột biến bỏ hệ số tuổi thì đỏ:** script chạy test 2 ba lần:
   - `rank_mult` luôn trả 1,0;
   - `order_key` luôn trả hằng;
   - `anchor_ts` trả `created_at`.

   Mỗi đột biến phải làm đỏ ít nhất một ca của **mỗi** nơi trong test 2; nơi nào còn xanh là nơi chưa đi qua hàm.
4. **Ngưỡng:** tuổi 14,99 / 15,0 / 40,0 / 40,01 ngày → xanh / vàng / vàng / xám. Đổi `AVAIL_UNCERTAIN_DAYS`, `AVAIL_HIDE_DAYS` trong Quản trị thì mọi nơi đổi theo.
5. **Chỉ tín hiệu của chính MG:** căn B của MG khác cùng nhóm vừa xác nhận thì `anchor_ts` của căn A không đổi; `kho_anchor_ts` của A đổi.
6. **Tài trợ và ưu tiên không đổi:**
   - mục tài trợ giữ thứ tự giữ chỗ;
   - căn tài trợ không vào danh sách tự nhiên;
   - căn xám không mua chỗ được;
   - `lead_priority.broker_priority` cho cùng kết quả trên bộ mẫu không có căn > 40 ngày.
7. **Cổng điểm:** với căn < 15 ngày, tập vượt cổng 40 / 60 không đổi so với trước.
8. **API:** trường `fresh` đúng hình dạng; `drop_in_days`, `soon`, đếm «sắp tụt» trên trang chính khớp số id trong `ids`; `attn == (level != "green")`.
9. **Xác nhận hàng loạt:**
   - id của MG khác → `skipped`;
   - id không đến hạn → `skipped`;
   - mỗi id hợp lệ ghi 1 dòng `listing_refresh_log`, nguồn `bulk`;
   - không bật cảnh báo tốc độ với 10 căn;
   - `flag_false_refresh` sau đó trừ điểm đúng căn;
   - `debt_overdue` từng căn trả riêng;
   - 51 id → 400;
   - 401 khi hết phiên.
10. **Câu chữ:** sau khi duyệt, so nguyên văn F1–F9 vi + en.

### F.6 Đo trước/sau, thứ tự lượt, ước số dòng

**Đo** (trên bản chép DB staging, chạy cùng script trước và sau):
- phân bố căn theo xanh/vàng/xám, so với 7/14/30/60 hôm nay;
- mỗi khách đang mở: tỉ lệ trùng top-10 gợi ý trước/sau, và số căn bị ẩn thêm (dải 40–60);
- số yêu cầu liên MG có ít nhất một MG qua cổng 40;
- số căn sắp tụt mỗi MG mỗi ngày: nếu trung vị > 10 thì dòng trang chính thành tiếng ồn, phải xem lại `FRESH_WARN_DAYS`;
- sau 14 ngày chạy: tỉ lệ MG bấm «Còn trống cả N» và số lần `flag_false_refresh` từ nguồn `bulk`.

**Lượt** (mỗi lượt một commit, sau L1 của đặc tả chính vì cần `AVAIL_*` và `kho_fresh_ts`):

| Lượt | Nội dung | Ước dòng (code + test) |
|---|---|---|
| FR1 | `db/freshness.py`; lớp bọc cho 5 đồng hồ; #1–#6, #12, #17; trường `fresh` trong API; khoá `FRESH_WARN_DAYS` | ~180 + ~250 |
| FR2 | khoá phụ ở #7–#11, #13–#15; luật căn xám không mua chỗ tài trợ | ~110 + ~200 |
| FR3 | đếm «sắp tụt» trên trang chính; `POST /api/listings/confirm-available`; câu F1–F9 sau khi duyệt; màn mini app theo mẫu đã duyệt | ~170 + ~180 |

Tổng ~460 dòng code + ~630 dòng test. FR1 sửa `db/matching.py`, `webapp/api.py` (tệp dùng chung), nên trước khi gộp chạy tầng 2 theo luật 15/11.

### F.7 Câu hỏi mở (kèm đề xuất)

- **F-Q1. Cổng ≥ 40 / ≥ 60 dùng điểm đã nhân tuổi (như nay) hay điểm khớp thuần?**
  *Đề xuất:* giữ như nay. Căn cũ khó nhận khách hơn là chủ ý; đo số MG qua cổng trước/sau (F.6).
- **F-Q2. Hệ số vàng 0,7 hay 0,8?**
  *Đề xuất:* 0,7 (bằng dải 14–30 hôm nay, ít thay đổi nhất), đo lại sau 30 ngày.
- **F-Q3. `/kho` mặc định: bậc tươi trước rồi giá, hay giá thuần với tuổi chỉ làm khoá phụ khi bằng giá?**
  *Đề xuất:* bậc trước rồi giá. Thẻ kho chỉ sống tới ngày 19 nên thực tế là «xác nhận trong 15 ngày» trước «15–19 ngày».
- **F-Q4. Dòng «N căn sắp tụt hạng» có tính vào trần 3 dòng «Hôm nay» không?**
  *Đề xuất:* có. Khi có căn sắp tụt thì dòng này thay dòng «Tin cần làm mới»; không thêm dòng thứ tư.
- **F-Q5. Quản lý căn của MG có sắp theo độ tươi không?**
  *Đề xuất:* không; giữ «mới tạo trước», thêm chấm và chip lọc «Sắp tụt».
- **F-Q6. Một lô xác nhận có 3 căn báo sai thì khoá Đề xuất 7 ngày ngay?**
  *Đề xuất:* có, mỗi căn là một lời. Câu F7 báo trước; đo số lần xảy ra trong 14 ngày đầu.
- **F-Q7. Bậc 7/14/30/60 và ba emoji trên bot** (`matching.FRESHNESS_TIERS`, `core/utils.freshness_badge`) **đổi sang ba mức luôn hay để lượt sau?**
  *Đề xuất:* đổi trong FR1, giữ emoji 🟢🟡 và dùng ⛔ cho xám; nhãn chữ theo F9 sau khi duyệt.

**Ba nhãn của phụ lục:**
- *Đã xác minh:* mọi tệp:dòng ở F.1, F.3, F.4 (đọc origin/main `5715b9f6`); phân bố tuổi trên DB Windows.
- *Thiếu bằng chứng:* hệ số 0,7; ngưỡng 15/40 cho nhóm Telegram/Zalo; `FRESH_WARN_DAYS` = 2.
- *Chưa ai kiểm:* phân bố tuổi trên staging; tác động lên cổng 40; mini app đang đọc `age_days` ở những màn nào ngoài `pages-listings.js:238`, `pages-post3.js:227`, `pages-admin-kho3.js`.

---

## CHỐT MẪU độ tươi (Khanh 10/12, thay mọi mục độ tươi bên dưới)
- Mẫu: `ui/freshness-2026-12-10/` ảnh 48 (V1 danh sách), 49, 52–54 (màn xác nhận, nút nhỏ «Đã thuê»), 55 (trang chính H1). Dòng căn = dòng Quản lý căn thật; hàng 4 «● xác nhận {n} ngày trước» chấm + chữ cùng màu: xanh d < P−W (0–4), vàng P−W ≤ d ≤ P (5–7), đỏ P < d ≤ Z (8–21); không «còn n ngày», không «hết ưu tiên hôm nay». Tương phản đo 5,85–8,38 (cl sáng/tối).
- «Sắp hết ưu tiên» = vàng (d từ P−W tới P). Trang chính đếm số căn vàng.
- Câu DUYỆT NGUYÊN VĂN 10/12: bảng CHỐT vòng 7 trong `ui/freshness-2026-12-10/cau.md` (fresh.ago, fresh.agotoday, fresh.fall, fresh.btitle, fresh.explain, fresh.lgtxt, fresh.faq, fresh.allavail, admin.fresh.p, admin.fresh.w), số {p}/{z}/{w} đọc từ Quản trị.
- Hỏi đáp hd.066 phải viết lại theo mốc + màu mới (bản 002d64b0 đã lỗi thời: 14/30 ngày, chấm xám) — chờ duyệt khi bật lại.
- Còn chờ: câu tin nhắc bot gộp bản tin sáng.

## Quyết định Khanh 10/12 (cuối) — mốc ẩn 21 ngày
- «8-21 xếp sau, sau 21 ngày ẩn»: ưu tiên ≤7 · xếp sau 8–21 · ẩn >21 (Z mặc định 21, thay 30; X=7, Y=15 giữ). Mọi câu/chú giải/Hỏi đáp đổi theo.
- «Nên đưa các mốc này vào trang quản trị để khi cần mình tự chỉnh»: MỌI mốc chỉnh được trong Quản trị, nhóm «Căn còn trống» (A17):
  - đã có ở lượt 1: X (bài mới làm tươi thẻ kho, 7), Y (chưa chắc, 15), Z (ẩn khỏi khách, 21), số ảnh chung (3), giá lệch;
  - thêm ở lượt code độ tươi: P = số ngày ưu tiên (7), W = báo «sắp hết ưu tiên» trước bao nhiêu ngày (2). Mốc ẩn dùng chung Z, không thêm ô thứ hai.
  - Ràng buộc: W < P ≤ Y < Z; lưu sai thì báo lỗi, không lưu.
  - Mọi câu có số (fresh.explain, chú giải, «còn {n} ngày», Hỏi đáp hd.066) phải đọc số từ cấu hình, không gõ cứng; landing đọc qua đường LANDINGSYNC sẵn có. Test: đổi P/Z trong Quản trị → câu app + bot + landing đổi theo.
  - Câu nhãn Quản trị cho P, W: chờ duyệt.

## Quyết định Khanh 10/12 (muộn nhất) — ưu tiên 7 ngày
- «Giảm xác nhận còn trống xuống 7 ngày thay vì 14»: ưu tiên ≤7 ngày, xếp sau 8–30, ẩn >30. «Sắp hết ưu tiên» = xác nhận 5–6 ngày trước («· còn {7−d} ngày»), đúng ngày 7 «· hết ưu tiên hôm nay». Câu fresh.explain/chú giải/Hỏi đáp đổi 14→7 (chờ duyệt lại cùng mẫu vòng 5).
- Bỏ chấm màu độ tươi (trùng màu chấm tình trạng thuê trên ảnh); dựng C1/C2/C3 không chấm. Nút «Đã thuê» màn xác nhận: phương án B (nút nhỏ).
- Tin nhắc bot: gộp 1 tin/ngày trong bản tin sáng sẵn có khi MG có căn sắp hết ưu tiên (5–7 ngày), kèm nút mở màn xác nhận; không tin riêng từng căn. Câu F… mới chờ duyệt.

## Quyết định Khanh 10/12 (muộn) — mốc ẩn 30 ngày
- «Đổi xuống 30 ngày»: ẩn khỏi khách sau 30 ngày (thay 40 ở mọi chỗ: Z mặc định, ba mức xám 15–30, câu fresh.explain/lg3/lg4, Hỏi đáp hd.066).
- Danh sách màn «Căn sắp hết ưu tiên» dùng đúng kiểu dòng Quản lý căn; nhãn «Còn trống» đúng vị trí màn thật.
- Hỏi đáp landing hd.065/066 (câu duyệt, commit 002d64b0) đã lên truenest.vn rồi ẨN lại theo Khanh (revert 80ed4bb3) tới khi code xong độ tươi; lượt code độ tươi cuối cùng phải revert 80ed4bb3 và deploy landing cùng lúc.

## Quyết định Khanh 10/12 — độ tươi (thay đề xuất 15/40 của Phụ lục F)
- Ba mức: xanh ≤7 ngày (hệ số 1,0) · vàng 8–14 (0,85) · xám 15–40 (0,6) · >40 ẩn khỏi khách. «Cần nhắc» = sang mức sau trong ≤2 ngày (FRESH_WARN_DAYS=2).
- Từ ngữ: «{n} căn sắp hết ưu tiên» (thay «tụt hạng» ở mọi câu). Màn danh sách có khối giải thích đầu màn, ý duyệt: «Căn xác nhận còn trống trong 14 ngày được ưu tiên khi gợi ý cho khách và trên kho TrueNest. Quá 14 ngày, căn bị xếp sau căn mới xác nhận. Quá 40 ngày, căn không còn hiện cho khách. Bấm «Còn trống» để làm mới.» — câu chốt nguyên văn sau khi xem mẫu.
- Mẫu: D2 (chữ + chấm trên dòng căn), H1 (dòng dưới ô số liệu trang chính).
- Duyệt 6 đề xuất: /kho sắp độ tươi trước rồi giá; dòng này thay «Tin cần làm mới» trong trần 3 dòng Hôm nay; Quản lý căn chỉ thêm chấm + chip lọc; lô 3 căn báo sai → khoá Đề xuất 7 ngày; căn xám không mua tài trợ; Guest lọc căn quá cũ.
- Câu mẫu trong app: DUYỆT nguyên văn 10/12 (16 câu fresh.* trong `ui/freshness-2026-12-10/cau.md`, gồm chỉnh «còn {n} ngày» + «hết ưu tiên hôm nay»). Mẫu chốt: ảnh 12, 19–24. Bỏ chữ «độ tươi» khỏi mọi câu hiện cho MG (Khanh: «nghe kì»). Hỏi đáp landing hd.065/066 duyệt.
- Còn chờ: câu F1–F9 (tin nhắc bot) duyệt nguyên văn, không dùng chữ «độ tươi»/«tụt hạng».

## Quyết định Khanh 10/12 — chốt câu hỏi mở (bản phạm vi kho)
- Duyệt cả 4: (1) bản quá 40 ngày không làm bản đại diện/liên hệ của thẻ kho; (2) dấu ẩn thẻ kho tự gỡ khi MG khác báo còn trống ≥30 ngày sau, dưới 30 ngày → hold + báo Khanh (luật 21/11); (3) «Luôn coi là còn trống» áp cả Đề xuất liên MG; (4) A báo căn của B đã thuê → KHÔNG ẩn thẻ kho, chỉ ẩn khi chính B bấm.
- «Luôn coi là còn trống»: mỗi lần chia sẻ = xác nhận đầy đủ cho căn của chính MG, tính vào luật phạt khai sai như bấm tay.
- Không làm bộ đọc phía khách cho cọc / điện nước / phí (Khanh: khách ít khi biết giá cụ thể).
- Còn chờ: duyệt nguyên văn 31 câu (A…, A28–A30, S1–S6) trước khi code.

## Quyết định Khanh 10/12 — bổ sung (chia sẻ)
- Thay ý 3 (chỉ hỏi khi quá 7 ngày): MỖI lần MG chia sẻ căn cho khách đều hỏi «Còn trống?». Cài đặt mới «Khi chia sẻ căn cho khách»: mặc định = hỏi; MG chọn «Luôn coi là còn trống» thì thôi hỏi. Trong câu hỏi có lối tắt «Lần sau không hỏi nữa». → *Đã đưa vào mục 4 (câu S1–S6).*
- MG đã chọn «Luôn coi là còn trống»: lần chia sẻ coi như xác nhận còn trống và LAN CẢ NHÓM căn trùng (Khanh chọn, thay đề xuất «chỉ căn của mình»). → *Theo phạm vi mới: làm tươi căn của chính MG đó và thẻ kho của nhóm (E8); không đụng căn MG khác.*
- ~~Lan «đã thuê» (thay ý 2 và mẫu hỏi Q1–Q3): MG A báo Đã thuê / ghi deal / MG báo Đã cọc / khách nói đã cọc → các căn trùng của MG khác TỰ ÁP HOÀN TOÀN sang «Đã thuê» ngay, KHÔNG gửi tin báo hay câu hỏi cho MG kia. MG kia muốn mở lại thì bấm «Còn trống» như thường. Câu A1–A6/Q1–Q5 về hỏi MG kia bỏ. Bắt buộc: ghi sự kiện nguồn vào tg_events; đo số lần MG kia tự mở lại trong 7 ngày.~~ → **Đã thay bằng quyết định phạm vi 10/12 (khung đầu tệp):** không tự áp gì lên căn MG khác; các nguồn tin xấu này chỉ đặt **dấu ẩn thẻ kho** (mục 2.3). Câu hỏi MG kia vẫn bỏ. Số đo "MG kia tự mở lại" đổi thành "thẻ ẩn rồi hiện lại trong 7 ngày" (A30); nhật ký là `availability_events`.
- Tuỳ chọn này là dữ liệu nghiệp vụ ảnh hưởng máy chủ → lưu ở máy chủ (cột brokers), không CloudStorage. → *Giữ (mục 4).*

## Quyết định Khanh 10/12

Khanh chốt ngày 10/12/2026. Ghi chú in nghiêng sau mỗi ý cho biết ý đó còn hiệu lực thế nào dưới quyết định phạm vi (khung đầu tệp, thắng khi mâu thuẫn).

1. ~~**Đảo luật XRENTCONFIRM 29/11 theo ý 2.** MG A báo «Đã thuê», ghi deal, báo «Đã cọc», hoặc khách nói «đã cọc» thì căn trùng của MG B chuyển «chưa chắc» và tạm ẩn khỏi trang gửi khách. Hệ thống hỏi B một chạm; B im 3 ngày thì coi là đã thuê.~~ *Đã bỏ: XRENTCONFIRM giữ nguyên; các nguồn này chỉ ẩn thẻ kho.*
2. ~~**MG đang nợ phí vẫn được bấm «Còn trống»** qua một nhánh riêng. Nhánh này chỉ mở lại căn đã bị ẩn; **không mở lại quyền đăng căn mới** của MG nợ.~~ *Không còn cần: không còn căn nào bị hệ thống ẩn vì MG khác (mục 7, đã kiểm các nơi còn lại).*
3. **Duyệt cả 5 câu hỏi mở (mục 12 cũ) theo đề xuất:**
   1. ~~Đề xuất liên MG chỉ hỏi «còn trống?» khi căn quá 7 ngày.~~ *Hết hiệu lực: nay hỏi mỗi lần; xem câu hỏi mở 3.*
   2. «Còn trống» bấm ở tin nhắc căn cũ thì lan cho cả nhóm. *Giữ, lan lên thẻ kho.*
   3. Inline: gửi rồi hỏi sau (A13). Guest: chỉ đưa căn ≤ 15 ngày. *Giữ.*
   4. MG báo «Đã cọc» tính như «Đã thuê». Khách nói đã thuê (debrief, /s/) thì chỉ hỏi MG chủ (A1c), không ẩn. *Giữ; «tính như Đã thuê» = đặt dấu ẩn thẻ kho.*
   5. ~~MG đã rời nhóm: ẩn căn, không hỏi, không tự chuyển «Đã thuê».~~ *Hết đối tượng: không còn ẩn căn riêng.*
4. **Lượt 1 tín hiệu ngầm:** 4 tín hiệu mạnh và 3 tín hiệu yếu, đúng như mục 6. *Giữ; áp lên căn của MG làm hành động + thẻ kho.*
5. **Cổng gom nhóm:** **≥ 3 ảnh chung** (`AVAIL_MIN_SHARED_PHOTOS` = 3). *Giữ.*
6. ~~**Cách hỏi B:** mẫu ở `ui/availability-ask-2026-12-10/` (3 phương án Q1/Q2/Q3, tin sau khi bấm, tin nhắc ngày 2 và câu ẩn ngày 3).~~ *Đã bỏ: không còn hỏi B; mẫu và mọi câu Q… trong đó không dùng.*

## Quyết định Khanh 10/12 (tối) — giá lệch tối đa 15%
- `AVAIL_MAX_PRICE_GAP_PCT` mặc định **15%** (thay 20%). Số đo `avail-pricegap-10-12.md` (ghi chú điều phối): trên cặp Khanh chấm khác môi giới ≥ 3 ảnh chung (15 cặp, đều cùng căn) 15% và 20% sót 0, 10% sót 4 (27%); luật «10% hoặc chênh < 1 triệu» không cứu ca nào. Trên 5.384 cặp không nhãn, 15% chặn thêm 200 cặp so với 20% (chưa biết đúng sai). Vẫn chỉnh được trong Quản trị.

## Quyết định Khanh 10/12 (tối, sau) — dùng nhãn chấm cặp + đưa cặp lệch giá vào hàng chấm
- Cặp Khanh đã chấm «cùng căn» (`kho_review_labels`) với tin phát → luôn lan, bỏ qua giá lệch và số ảnh chung; vẫn chỉ cạnh trực tiếp, tin kia còn sống, khác MG, không bị khoá. «Khác căn» vẫn chặn.
- Cặp ≥ 3 ảnh chung nhưng giá lệch quá ngưỡng, chưa có nhãn → không lan, đưa vào hàng chấm cặp kho (nguồn `avail`) chỉ khi có sự kiện (không quét cả kho). Lý do trên trang chấm, duyệt nguyên văn: «Chung {x} ảnh, giá lệch {y}%». Chấm «cùng căn» xong thì lần xác nhận sau lan.
