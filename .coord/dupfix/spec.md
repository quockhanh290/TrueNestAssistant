# DUPFIX — luật tin trùng (đặc tả vòng 0, Opus, 12/11/2026)

Nguồn: `.coord/dupaudit/dup-2026-11-12.md` (đo 76 câu hỏi trùng đang mở, ≈2/3 là sai).
Quyết định của Khanh (popup 12/11): sửa ngay, coi là lỗi chặn, theo phương án "Ảnh khác hẳn thì không báo trùng".
Test chấp nhận: `tests/acceptance/dupfix/` (luật R21: người code không sửa, đổi tên, bỏ qua hay xfail test trong thư
mục này; thấy test sai thì dừng và báo tệp:dòng).

## 1. Luật (một hàm duy nhất: `db.listings.find_duplicate_listing`)

Thứ tự giữ nguyên: ảnh → chữ giống hệt → thông tin. Các đường phụ giữ nguyên: tin lặp 10 phút
(`db/paste_drafts.py:483`), mã băm nội dung (`db/listings.py:1242`), cùng căn giữa các môi giới (`db/same_unit.py`).

**L1. Ảnh khác hẳn thì không dùng luật thông tin.** Nếu tin mới có mã ảnh, và căn cũ cũng có mã ảnh, mà không ảnh nào
gần nhau (≤5 bit, như hiện nay) sau khi bỏ ảnh ở L3, thì căn cũ đó **không** được trả về bởi luật thông tin.
"Có mã ảnh" = ít nhất một dHash hoặc pHash, tính trên mã người gọi truyền vào **hoặc** mã đã lưu của tin mới
(`photo_hashes`/`photo_phashes` của `exclude_id`). Ảnh chỉ bị bỏ vì L3 vẫn tính là "có mã ảnh".

**L2. Luật thông tin chỉ dùng khi một trong hai bên chưa có mã ảnh**, và khi đó bắt buộc đủ cả ba:
- số phòng ngủ biết ở **cả hai** bên và bằng nhau (studio đọc như hiện nay);
- giá biết ở **cả hai** bên, lệch ≤10%;
- cùng toà (`building_name` cả hai bên có và bằng nhau), **hoặc** cùng tên đường mà **cả hai** bên đều có
  (so bằng `_street_key` / `_streets_differ` như hiện nay; đường của căn cũ đọc qua `_old_parsed`).
Thiếu một mục ở bất kỳ bên nào thì không khớp. Hết chuyện "mục trống coi như khớp" (`db/listings.py:1209-1214`) và
"thiếu đường coi như khớp" (`db/listings.py:1226-1230`). Cùng quận mà không cùng đường/toà thì không khớp.

**L3. Ảnh không tính là ảnh chung** khi:
- (a) ảnh của tin mới (dHash hoặc pHash) gần (≤5 bit) một ảnh của **≥3 tin đã lưu khác** của cùng tài khoản (không
  kể tin đang xét, không kể tin đã xoá) — ảnh toà nhà, ảnh mẫu, logo. Một ảnh như vậy không làm căn cũ nào thành trùng;
  ảnh khác của cùng tin vẫn được tính;
- (b) ảnh phẳng: mã có **≤8 bit 1 hoặc ≥56 bit 1** (ảnh một màu cho dHash = 0; lỗi E2EGF 597c8a8).

Số đo cho L3 (fixture 302 tin thật): 3248 mã, ít bit 1 nhất là 14, nhiều nhất 49 → ngưỡng 8/56 không đụng ảnh thật nào;
0 ảnh thật là ảnh phẳng. Ngưỡng "≥3 tin khác" (tức ≥4 kể cả tin đang xét) được chọn vì đo: nếu đếm cả tin đang xét
(≥3 kể cả nó) thì lần đăng thứ ba của **cùng một căn** (L259 ↔ L191/L220, 5 và 4 ảnh chung) mất hết ảnh và không được hỏi.
Cần Khanh xác nhận cách đọc "≥3 tin" này (xem mục 5).

**L4. Giữ nguyên** luật một ảnh chung mà quận/đường mâu thuẫn thì bỏ (`db/listings.py:1323-1328`), chọn căn nhiều ảnh
chung nhất, trả tối đa 3 ứng viên cho luật thông tin.

## 2. Nơi gọi — tất cả phải đi qua cùng luật

| Nơi | Tệp:dòng hiện tại | Việc phải sửa |
|---|---|---|
| Báo sau khi lưu → Cần xem | `review_queue.py:719-747` (`_find_match`), `:770-784` (`notice_duplicate`) | Không đổi cách gọi; hưởng luật mới |
| Nháp ở Cần xem | `review_queue.py:755-767` (`draft_match`) | Như trên |
| Hỏi lúc lưu (web 409, bot qua `submit_listing`) | `write_core.py:115-124` | Truyền mã ảnh theo **từng ảnh** (cặp dHash, pHash) như `review_queue._hash_groups`; hiện `{**dhash, **phash}` gộp theo URL làm pHash đè dHash (`write_core.py:118-119`) |
| Câu hỏi bot trước khi lưu | `feat_intake.py:2546-2552` (`_try_final_submit`) | Đang gọi thẳng `db.find_potential_duplicates` (luật cũ, không ảnh). Phải gọi `db.find_duplicate_listing` với mã ảnh đã lưu của tin |
| Bài forward xếp hàng | `feat_intake.py:2258-2272` | Truyền mã theo từng ảnh (đang truyền chỉ dHash) |
| Bài dán | `db/paste_drafts.py:610-616` | Hưởng luật mới |
| Quyết có băm ảnh không | `feat_intake.py:1058` | Được giữ `find_potential_duplicates` làm phép lọc rộng để quyết băm ảnh (không hỏi ai); không dùng nó để hỏi trùng |

`find_potential_duplicates` (`db/listings.py:1166`) chỉ còn là lọc rộng nội bộ; mọi câu hỏi trùng tới môi giới phải
qua `find_duplicate_listing`. Docstring dòng 1171 ("submitted, uncertain") sai so với code, sửa theo luật mới.

Nên dùng chung bộ lọc ảnh phẳng ở `db/listing_dupupdate.py:328-336` (bỏ ảnh trùng khi cập nhật căn cũ), nhưng không
có test chấp nhận cho chỗ đó trong lượt này.

## 3. Mục 4 của Khanh (thiếu mục / mục đổi): quyết định

- **"Không hỏi khi tin còn thiếu mục" — nằm trong lượt này, qua L2.** Đọc code: câu hỏi lúc thiếu mục sinh ở
  `write_core.py:96-105` và `photo_store.py:99-107`. Câu hỏi sai đo được (6/76) đều do mục trống được coi là khớp.
  L2 bỏ đúng điều đó. Câu hỏi bằng **ảnh** cho nháp thiếu mục vẫn giữ, vì quyết định CXDRAFT 08/11 (nháp giống căn cũ
  hiện như câu hỏi trùng ở Cần xem); chặn hẳn sẽ đảo quyết định đó.
- **"Mục đổi thì kiểm lại câu hỏi đang mở" — tách lượt sau (DUPFIX2).** Lý do: phải móc vào mọi đường ghi mục
  (bot sửa trường, web PATCH `webapp/api.py`, `listing_rules` đổi trạng thái), thêm trạng thái đóng cho
  `listing_duplicate_holds` và sửa/huỷ tin bot đã gửi — đụng tệp khác hẳn lượt này. Với L1+L2, cả 6 câu hỏi cũ sai do
  mục trống đều không còn được tạo (tin có ảnh, không ảnh gần), nên lợi ích còn lại nhỏ. 76 câu hỏi đang mở tự hết hạn
  khoảng 15:35 VN 13/11.

## 4. Cổng số (test `test_dupfix_gate.py`, fixture `fixture_rid302.json`)

Fixture: 302 tin thật của tài khoản thử, đã ẩn danh (không chữ, không SĐT, không URL; chỉ mã ảnh + giá/PN/quận/đường/
toà/diện tích), cùng 77 cặp đã chấm tay (76 câu hỏi mở + 1 cặp Yên Bái của câu hỏi đã trả lời). Test dựng lại DB tạm
theo đúng thứ tự tạo tin và hỏi luật ngay sau khi chèn tin mới (căn cũ chỉ gồm tin có trước), không đọc DB thật.

| Cổng | Trên main 597c8a8 | Phải đạt |
|---|---|---|
| G1 Câu hỏi sai: cặp nhãn "khác căn" (47) + "cùng toà khác căn" (3) mà luật vẫn chỉ đúng căn cũ đó | 30/50 | ≤5 |
| G1b 55 cặp chỉ khớp thông tin (hai bên đều có ảnh, không ảnh gần) mà luật trả căn cũ đó **bằng luật thông tin** | 34/55 | 0 |
| G2 13 cặp cùng căn qua ảnh: tin mới được trả về một căn cũ bằng **ảnh**, và căn đó có ít nhất một ảnh gần ảnh tin mới | 13/13 | 13/13 |
| G3 26 cặp chung ≥2 ảnh: tin mới được trả về một căn cũ bằng ảnh | 26/26 | 26/26 |

Mô phỏng tham chiếu (cách đọc L1–L3 ở trên, script `.coord/dupfix/ref2.py`): G1 = 3 (3 cặp cùng toà vẫn bị hỏi,
L3 không gỡ được chúng vì ảnh toà chỉ có ở 2 tin), G1b = 0, G2 = 13/13, G3 = 26/26.
Còn lại sau lượt này: 3 cặp cùng toà khác căn (3PN↔1PN, 1PN↔2PN) vẫn bị hỏi. Muốn gỡ cần luật thêm
"ảnh chung mà số PN khác nhau thì là cùng toà" — chưa có quyết định, không làm.

## 5. Cần Khanh quyết

- Cách đọc "≥3 tin": tôi chọn "≥3 tin **khác**". Đọc "≥3 kể cả tin đang xét" thì G3 còn 25/26 (lần đăng thứ ba của
  một căn bị mất câu hỏi) nhưng G1 giảm 3 → 2.
- Có làm luật "ảnh chung + số PN khác → cùng toà, không báo trùng" ở lượt sau không (gỡ nốt 3 câu sai).

## 5b. Test cũ có thể mâu thuẫn luật mới (chưa ai kiểm từng cái)

Các tệp sau nhắc tới luật trùng; test nào dựng "trùng" chỉ bằng quận + PN + giá (không đường/toà, hoặc hai bên có mã ảnh
khác nhau) sẽ đỏ dưới L1/L2. Đó là hành vi Khanh vừa bỏ, không phải lỗi của người code; người code chạy chúng (R26),
liệt kê test đỏ kèm lý do, và **không tự sửa test chấp nhận của lượt khác** — điều phối quyết:
`tests/acceptance/{canxem,compare,cxdraft,dupupdate,dupweb,fwdsplit,pronoun,simshape}/`, `tests/test_dup_street_rule.py`,
`tests/test_err1_clean_sites.py`, `tests/test_fixpack.py`, `tests/test_flows.py`, `tests/test_intake_gap3.py`,
`tests/test_listing_create_parity.py`, `tests/test_write_core.py`. Ví dụ đã thấy: `cxdraft/test_cxdraft.py`
`_similar_draft` dựng căn "giống" bằng Sơn Trà + 2PN + giá trong 10%, không tên đường.

## 6. Số đỏ/xanh trên main

Chạy trên main 597c8a8 (cây dupfix chưa sửa code), `LISTING_AI=0`, 11/11/2026: **22 đỏ / 14 xanh** trên 36 test.
Mọi đỏ là AssertionError ở dòng kiểm hành vi (không lỗi dựng, không lỗi import).

| Tệp | Đỏ | Xanh | Ghi chú |
|---|---|---|---|
| test_dupfix_rule.py | 13 | 8 | đỏ: L1 (2), L2 thiếu đường bên mới, thiếu PN/giá mỗi bên (4), hai bên không mã thiếu đường, L3 ảnh ở 3 tin, L3b ảnh phẳng (3). Xanh: 8 đối chứng + thiếu đường bên cũ + khác đường (main đã có luật đường khi bên cũ có đường) |
| test_dupfix_gate.py | 2 | 3 | G1 = 30/50 câu hỏi sai; G1b = 34/55 hỏi bằng luật thông tin. G2 13/13, G3 26/26 và kiểm fixture xanh |
| test_dupfix_callers.py | 7 | 3 | đỏ: Cần xem / 409 web / bot hỏi khi ảnh khác; bot≠web ở ca ảnh chung giá mới (bot dùng find_potential_duplicates nên không hỏi); 409 khi thiếu đường. Xanh: 2 đối chứng + ca không mã đủ mục |

Số G1b trên main (34) thấp hơn ~51 của báo cáo kiểm vì fixture dùng mục hiện tại của tin, không phải mục lúc hỏi.
Cổng điều phối ghi "23/23 cặp chung ≥2 ảnh"; đếm lại trên fixture là 26 cặp (đã kiểm trong
`test_fixture_is_what_the_audit_measured`), cổng dùng 26/26. "~51 câu hỏi sai" ứng với 50 cặp có nhãn khác căn.

Ảnh phẳng (tin điều phối 2): 0/3248 mã ảnh thật có dHash 0 hoặc ít bit 1 (ít nhất 14, nhiều nhất 49 bit 1).
Vẫn thêm L3b (≤8 hoặc ≥56 bit 1) và test `test_l3_flat_photo_does_not_count` vì E2EGF cho thấy ảnh phẳng gây trùng giả.
