# Mời môi giới có căn GẦN hợp — đặc tả nháp 26/11/2026

Trạng thái: **ĐÃ DUYỆT 26/11/2026** — Khanh chọn phương án khuyên dùng ở cả 4 câu (mục 0).

## 0. Quyết định của Khanh (26/11/2026, qua phiên điều phối)

1. **Nới:** giá cao hơn trần đang áp tối đa 20% **HOẶC** căn ở quận kề (giá trong trần). Mỗi căn lệch **đúng một** trục; lệch cả hai không phải gần hợp.
2. **Khi nào:** chỉ khi khách bấm nút "Mời căn gần hợp". Nút hiện ở (a) màn "không ưng căn nào" khi không còn MG khớp đúng, và (b) tin báo cho khách khi nhu cầu mới sau **2 giờ** vẫn chưa có MG khớp đúng nào. Không tự động mời.
3. **Trần:** mỗi lần bấm mời tối đa **5 MG** mới; tối đa **2 lần** mỗi nhu cầu.
4. **Quận kề:** dùng bảng sẵn có `geo/cities.py` (`district_adjacency`). **Lưu ý: bảng này đang tính Hải Châu kề Liên Chiểu** (và Liên Chiểu kề Hải Châu); Khanh giữ nguyên bảng.
Số đo: `.coord/near-match/measure.py` (chỉ đọc), kết quả `.coord/near-match/measure-output-2026-11-26.txt`.

## 1. Bài toán

Khách xem xong, không ưng căn nào. Hôm nay bot chỉ có hai lối:
- vòng mời đã đầy (5 môi giới trả lời) **và** còn môi giới khác có căn khớp đúng → nút "Tìm thêm" mở vòng 5 chỗ mới;
- ngược lại → câu "nhu cầu vẫn mở… muốn có thêm căn, hãy nới tiêu chí" + nút "Sửa nhu cầu". Khách phải tự đoán nới chỗ nào.

Việc này thêm lối thứ ba: khi không còn môi giới khớp đúng, bot tìm môi giới có căn **lệch một chút** (đắt hơn ít, hoặc ở quận sát bên), hỏi khách có muốn mời họ không, và nói rõ cho cả hai bên căn lệch ở đâu.

## 2. Luật khớp đang chạy (đọc code 26/11, main 4771f7f1)

Một căn được coi là khớp đúng với khách khi qua **tất cả** các cửa cứng (`db/matching.py`, hàm lọc cứng):
- cùng thành phố; khách cấm thú nuôi thì căn cấm thú bị loại;
- **giá ≤ ngân sách trần**. Khách ghi ngân sách kiểu "khoảng 15tr" thì trần đã là +20% (15tr → 18tr) và sàn −20% nếu không có mức tối thiểu;
- số phòng ngủ đúng (hoặc nằm trong các mức khách chấp nhận; studio có luật riêng);
- **khu vực**: khớp theo **quận cũ**. Khách chọn phường thì bot đổi phường ra quận cũ chứa nó, rồi so quận — nên căn ở phường khác cùng quận vẫn khớp. Khách chọn nhiều khu thì khớp một khu là đủ; khu khách loại trừ luôn bị loại;
- đúng loại nhà (căn hộ / nhà nguyên căn) nếu khách chọn.

Sau đó căn dưới 80% mức tối thiểu bị ẩn; căn nháp, quá cũ (> 60 ngày chưa xác nhận), không ảnh/không giá bị bỏ. Môi giới được mời khi căn tốt nhất của họ đạt **≥ 40 điểm** (`db/renter_scan.py`). Mỗi vòng 5 môi giới; vòng sau +5 (`db/lead_priority.py`). Trong 30 phút đầu chỉ căn đạt ≥ 50 điểm chất lượng được gửi.

Hệ quả cho việc này:
- **"Nới phường" không có tác dụng gì** — khớp đã ở mức quận. Chỉ có "quận kề" là nới khu vực thật.
- Bảng quận kề đã có sẵn trong code (`geo/cities.py`): Sơn Trà kề Ngũ Hành Sơn, Hải Châu; Hải Châu kề 5 quận (Sơn Trà, Ngũ Hành Sơn, Cẩm Lệ, Thanh Khê, Liên Chiểu); Ngũ Hành Sơn kề Sơn Trà, Hải Châu, Cẩm Lệ; Liên Chiểu kề Thanh Khê, Hải Châu; Cẩm Lệ kề Hải Châu, Ngũ Hành Sơn, Thanh Khê; Thanh Khê kề Hải Châu, Liên Chiểu, Cẩm Lệ. Hòa Vang không có quận kề.
- Ngân sách "khoảng" đã tự nới 20%; nới giá của việc này tính **trên trần đang áp dụng** (khoảng 15tr → trần 18tr → +10% = 19,8tr).

## 3. Số đo

**Nguồn:** Nhà Tốt, tin cho thuê Đà Nẵng đang đăng, gộp trùng theo căn: 1.891 căn của 714 tài khoản (đã bỏ một tài khoản gom tin 388 tin để không lệch số). DB TrueNest chỉ là dữ liệu thử, không dùng. Không in tên/số điện thoại.

**Cách giả lập (thiếu bằng chứng, không phải dữ liệu khách thật):** chưa có nhu cầu khách thật, nên mỗi căn được coi là một nhu cầu: cùng quận, cùng số phòng, cùng loại nhà, ngân sách trần = giá căn đó. "Khớp đúng" = căn của tài khoản khác qua đúng các cửa ở mục 2 (ngân sách không "khoảng"). TrueNest không có 714 môi giới, nên đo theo cỡ kho: bốc ngẫu nhiên 20 / 50 / 100 môi giới (trung bình 10 lần bốc) và cả 714.

**Bảng A — nhu cầu không có môi giới nào khớp đúng, nới thì cứu được bao nhiêu**

| Cỡ kho MG | Nhu cầu 0 MG khớp đúng | +10% giá | +20% giá | Quận kề | +20% HOẶC quận kề (lệch 1 trục) | Lệch cả 2 trục | Vẫn 0 |
|---|---|---|---|---|---|---|---|
| 20 | 50,3% | 4,6% | 10,5% | 53,8% | 57,2% | 62,7% | 37,3% |
| 50 | 27,3% | 7,5% | 16,7% | 59,5% | 64,2% | 70,4% | 29,6% |
| 100 | 16,7% | 9,0% | 22,7% | 61,2% | 67,3% | 72,6% | 27,4% |
| 714 | 3,9% | 13,7% | 28,8% | 68,5% | 69,9% | 72,6% | 27,4% |

(cột "+10%…Vẫn 0" là % của nhóm "0 MG khớp đúng").

**Bảng B — đúng tình huống nút "Tìm thêm": khách có 1–5 MG khớp đúng, đã mời hết ở vòng 1**

| Cỡ kho MG | Số nhu cầu như vậy | +10% có ≥1 MG mới | +20% | Quận kề | MG mới (trung vị) khi quận kề | Cả 2 trục |
|---|---|---|---|---|---|---|
| 50 | 1.154 | 15,6% | 30,7% | 90,5% | 4 | 93,8% |
| 100 | 987 | 20,8% | 39,7% | 92,1% | 6 | 95,6% |
| 714 | 225 | 27,1% | 60,0% | 87,6% | 12 | 94,7% |

Số MG thêm khi nới: trung vị 2–3, p90 4–10 ở kho 20–100 MG (bảng A); ở cả 714 MG p90 tới 16.

**Đọc số:**
- Quận kề cứu gấp 3–5 lần nới giá. Nới giá chỉ cứu thêm 10–23% (+20%) ở kho thực tế; +10% gần như không đáng (5–9%).
- Lệch cả hai trục chỉ cứu thêm 3–6 điểm so với lệch một trục, nhưng căn vừa đắt hơn vừa khác quận thì khó gọi là "gần hợp".
- ~27–37% nhu cầu nới hết vẫn 0 — số phòng hoặc loại nhà là nút thắt, việc này không cứu được (chủ đích: không nới số phòng/loại nhà).
- Ở kho 50 MG, **27% nhu cầu ngay từ đầu không có MG khớp đúng nào** — tức chưa kịp tới bước "không ưng căn nào". Điều này ảnh hưởng câu hỏi "chạy tự động hay chờ khách bấm".

**Giới hạn của phép đo:** (1) nhu cầu giả lập từ căn, ngân sách = giá căn, nên "0 khớp đúng" ≈ "khách muốn rẻ hơn mọi căn cùng loại"; (2) quận kề theo bảng code, Hải Châu kề tới 5 quận nên số cứu ở Hải Châu cao; (3) chưa đo được bao nhiêu khách thật ghi ngân sách kiểu "khoảng" (đã tự nới 20%) — chưa có dữ liệu khách thật.

## 4. Định nghĩa "gần hợp" (đã duyệt — quyết định 1, 3, 4)

Căn **gần hợp** = qua mọi cửa cứng ở mục 2 **trừ đúng một** trong hai:
- **Giá**: trần đang áp < giá ≤ trần × 1,20;
- **Khu**: căn ở quận kề (theo bảng `geo/cities.py`) của một khu khách chọn, giá vẫn trong trần.

Không bao giờ nới: số phòng, loại nhà, thú nuôi, khu khách loại trừ, thành phố, cửa căn nháp/quá cũ/không ảnh. Khách không chọn khu thì không có trục "khu". Căn ở khu khách **loại trừ** không bao giờ là quận kề hợp lệ.

**Thứ tự ưu tiên** khi chọn MG mời thêm (mỗi MG lấy căn gần hợp tốt nhất của họ):
1. Lệch giá ≤ 10%;
2. Quận kề, trong ngân sách;
3. Lệch giá 10–20%.
Trong cùng bậc: điểm khớp hiện có (≥ 40), rồi điểm chất lượng tin. Căn khớp đúng luôn đứng trên căn gần hợp, kể cả trong cùng tin gửi MG.

**Trần:** mỗi lần khách đồng ý mời gần hợp = mở **một vòng 5 chỗ** như "Tìm thêm" (tính vào cùng bộ đếm vòng), không vòng nào vượt 5 MG mới. Một nhu cầu tối đa **2 lần** mời gần hợp (chống khách bấm mãi rồi bị MG ngập). MG đã được mời ở vòng trước (khớp đúng hoặc gần hợp) không mời lại.

## 5. Luồng và câu chữ

### 5.1 Khi nào chạy (đã duyệt — quyết định 2)

Khách bấm, không tự động. Nút xuất hiện ở hai chỗ:
- màn tóm tắt sau buổi xem khi "không ưng căn nào" và **không còn MG khớp đúng** (lý do `no_broker` ở `can_request_more`) **nhưng có MG gần hợp**: thay câu "hãy nới tiêu chí" bằng câu 5.2 + nút **"Mời căn gần hợp"**;
- tin báo 2 giờ khi nhu cầu mới chưa có MG khớp đúng nào (27% ở kho 50 MG). **Không thêm tin mới:** đã có tin `notice:no_offer` bắn đúng 120 phút sau khi tạo nhu cầu (cài đặt `RENTER_NO_OFFER_INVITE_MINUTES`, mặc định 120) khi chưa có đề xuất nào. Khi tin đó dựng mà **chưa MG khớp đúng nào được mời** và có MG gần hợp, tin thêm câu mời 5.2 và nút "Mời căn gần hợp" (giữ nút kho sẵn có). Có MG khớp đúng đã được mời mà chưa ai gửi đề xuất → tin giữ nguyên như hôm nay.
Còn MG khớp đúng để mời ("Tìm thêm" dùng được) thì vẫn là nút "Tìm thêm" như cũ; không bao giờ hiện cả hai nút cùng lúc. Trạng thái được đọc lại lúc khách bấm: không còn hợp lệ thì tin chuyển về câu "nhu cầu vẫn mở" (không khoá, không báo lỗi), giống luật của "Tìm thêm".

### 5.2 Câu chữ cho khách (tiếng Anh làm chuẩn, kèm tiếng Việt; dịch ru/zh/ko sau khi duyệt)

Mời:
- en: "No more agents have a home that matches every criterion. {n} agents have homes that are close: a little over your budget (up to {pct}% more) or in a district next to the one you chose. Invite them?"
- vi: "Không còn môi giới nào có căn khớp đủ mọi tiêu chí. Có {n} môi giới có căn gần hợp: đắt hơn ngân sách một chút (tối đa {pct}%) hoặc ở quận sát bên khu [[you]] chọn. Mời họ nhé?"
- Nút: "Mời căn gần hợp" / "Để sau".

Mỗi căn gần hợp trong danh sách đề xuất (màn Đề xuất `/offers`, thẻ căn trong bot) mang **một nhãn lệch**, không lẫn với căn khớp đúng:
- giá: "Gần hợp · hơn ngân sách {amount} (+{pct}%)" — en "Close match · {amount} over budget (+{pct}%)";
- khu: "Gần hợp · ở {district}, sát {wanted}" — en "Close match · in {district}, next to {wanted}".
Căn gần hợp xếp sau căn khớp đúng, thành nhóm "Gần hợp" riêng.

Đã mời xong: "Đã mời {n} môi giới có căn gần hợp. Căn họ gửi sẽ có nhãn 'Gần hợp' để [[you]] biết lệch ở đâu."

Không có gì để mời: giữ câu hiện tại "nhu cầu vẫn mở… nới tiêu chí", nhưng nói rõ nút thắt nếu đo được (ví dụ "Không có căn {bedrooms} phòng nào ở các quận lân cận trong khoảng giá này").

### 5.3 Câu chữ cho môi giới (tin mời)

Tin mời giữ khung hiện có (bài nhu cầu + "Tin phù hợp:"), thêm **một dòng đầu** nói thẳng đây là căn gần hợp và lệch ở đâu, và mỗi căn trong danh sách có đuôi lệch:

- Đầu tin: "Khách này chưa tìm được căn khớp đủ. Căn của {pn} **gần hợp** — khách đã đồng ý xem căn lệch một chút."
- Lệch giá: "• {tên căn} — {giá} (Match {điểm}%) · cao hơn ngân sách khách {amount} (+{pct}%)"
- Lệch khu: "• {tên căn} — {giá} (Match {điểm}%) · ở {district}, khách tìm {wanted}"
- Gợi ý (một dòng): lệch giá → "Nếu thương lượng được giá, {pn} ghi rõ khi gửi đề xuất."; lệch khu → "{pn} nói rõ khoảng cách/đường đi tới {wanted} khi gửi đề xuất."

Câu "Yêu cầu này đã đủ môi giới trả lời" (vòng đầy) dùng chung, không đổi.

### 5.4 Bất biến bot = mini app

Một hàm dùng chung quyết "có MG gần hợp không / căn nào / lệch gì" (đặt cạnh `can_request_more`), dùng cho nút bot, màn `/offers` và API. Test đối chiếu bot = web như luật hiện hành.

## 6. Câu hỏi đã hỏi Khanh (giữ để tra; đáp án ở mục 0)

**Câu 1 — Nới trục nào?**
- (khuyên dùng) **Giá đến +20% HOẶC quận kề, mỗi căn lệch một trục.** Kho 50 MG: cứu 64% nhu cầu 0-khớp; ở tình huống "Tìm thêm", 90% có thêm MG mới.
- Chỉ quận kề: 59,5% / 90,5% — gần bằng, đơn giản hơn, khách không bị đề xuất căn đắt hơn.
- Chỉ giá +10%/+20%: chỉ 7,5% / 16,7% — gần như không có tác dụng ở kho nhỏ.
- Cho lệch cả hai trục cùng lúc: thêm 6 điểm (70,4%) nhưng căn vừa đắt vừa khác quận.

**Câu 2 — Chạy khi nào?**
- (khuyên dùng) **Khách bấm**, nút hiện ở màn "không ưng căn nào" và ở tin báo khi nhu cầu mới không có MG khớp đúng sau 2 giờ (27% nhu cầu ở kho 50 MG).
- Chỉ khi khách bấm "Tìm thêm" sau buổi xem (hẹp nhất; bỏ sót 27% nhu cầu chưa từng có MG).
- Tự động mời gần hợp khi 0 MG khớp đúng (nhanh nhất nhưng gửi khách căn họ chưa đồng ý lệch; MG nhận lead "gần hợp" mà khách chưa xác nhận).

**Câu 3 — Trần MG mời thêm?**
- (khuyên dùng) **5 MG mỗi lần bấm, tối đa 2 lần mỗi nhu cầu**, tính chung bộ đếm vòng. Số MG gần hợp thêm: trung vị 2–3, p90 4–10 ở kho 20–100 MG → 5 phủ đa số, 2 lần đủ cho p90.
- 3 MG mỗi lần (ít làm phiền MG hơn, nhưng dưới p90).
- Không trần riêng, theo vòng như "Tìm thêm" (có thể mời tới 16 MG khi kho lớn).

**Câu 4 — Quận kề lấy theo bảng nào?**
- (khuyên dùng) **Bảng quận kề sẵn có trong code** (dùng chung với chấm điểm khách của môi giới): đã chạy, không thêm dữ liệu. Nhược: Hải Châu kề cả Liên Chiểu.
- Bảng hẹp hơn do Khanh duyệt (ví dụ bỏ Hải Châu–Liên Chiểu); cần đo lại.
- Theo khoảng cách thật (km từ tâm phường) — chính xác hơn nhưng phải dựng dữ liệu, làm lượt riêng.

## 7. Cổng kiểm khi code (sau khi có quyết định)

- Test chấp nhận viết trước (Opus): mỗi cửa cứng không nới vẫn chặn (số phòng, loại nhà, thú nuôi, khu loại trừ); căn lệch đúng 20,0% vào, 20,1% không vào; ngân sách "khoảng" tính trên trần đã nới; căn khớp đúng luôn đứng trên căn gần hợp; MG đã mời không mời lại; trần 5/lần, 2 lần/nhu cầu; không bao giờ hiện cả "Tìm thêm" và "Mời căn gần hợp".
- Bot = web: cùng nhu cầu, nút bot và `/offers` cho cùng danh sách MG + nhãn lệch.
- Tin mời MG: đúng một dòng đầu "gần hợp", mỗi căn có đuôi lệch; nhãn khách hiển thị đủ 5 ngôn ngữ.
- Chạy lại `.coord/near-match/measure.py` sau khi code: đếm theo hàm thật phải khớp bảng A ở kho 714 (cùng giả lập) ±1 điểm.

## 8. Giao diện code (cố định bởi cổng 26/11 — test chấp nhận gọi đúng các tên này)

Test chấp nhận: `tests/acceptance/near_match/` + `tests/acceptance/ux_renter_bot/test_uxr2_near_invite.py` (Opus viết; người code không sửa, không skip, không xfail). Lệnh: `python -m pytest tests/acceptance/near_match tests/acceptance/ux_renter_bot/test_uxr2_near_invite.py -q` (~50 s). Trước khi code: 34 đỏ vì thiếu mã, 4 xanh (hành vi hôm nay phải giữ).

**Mô-đun mới `db/near_match.py`** — nơi DUY NHẤT quyết luật gần hợp; bot, mini app và tin MG đều gọi nó.

- `deviation(listing, criteria) -> dict | None`
  `criteria` = `match.request_criteria(request)`. Trả `None` khi căn khớp đúng (qua `matching._passes_hard`), khi căn trượt một cửa không nới (số phòng, loại nhà, thú nuôi, khu loại trừ, thành phố), hoặc lệch cả hai trục. Ngược lại:
  - lệch giá: `{"axis": "price", "over_vnd": int, "pct": int}` — `over_vnd` = giá − trần đang áp (trần "khoảng" đã ×1,2); `pct` = làm tròn lên của `over_vnd / trần × 100`; điều kiện `0 < over_vnd ≤ trần × 0,20` (đúng 20,0% vào, trên đó không vào);
  - lệch khu: `{"axis": "area", "district": <quận cũ của căn>, "wanted": <khu khách chọn mà quận đó kề>}` — giá trong trần; quận lấy từ bảng `geo/cities.district_adjacency()`.
- `candidates(match_request_id, *, now=None, path=None) -> list[dict]`
  Mỗi phần tử: `{"broker_id": int, "tier": 1|2|3, "items": [{"listing": ..., "near": <deviation>}, ...]}`, xếp theo bậc (1 giá ≤10%, 2 quận kề, 3 giá 10–20%) rồi điểm. Chỉ MG: có căn gửi được (`matching.is_sendable`, không nháp/quá cũ), bật nhận lead, không bị chặn (nợ/khoá), **chưa có dòng `renter_lead` nào** trong `send_queue` cho nhu cầu này và chưa có `match_responses`; MG có căn khớp đúng không thuộc danh sách này.
- `can_invite(tg_id, renter_request_id, now=None, *, path=None) -> dict`
  `{"ok": True, "count": n, "uses": k}` hoặc `{"ok": False, "reason": r}`, `r` ∈ `not_found` (không phải chủ nhu cầu), `closed` (đóng/hết hạn), `find_more` (`lead_priority.can_request_more` đang ok → dùng "Tìm thêm"), `exact_left` (còn MG có căn khớp đúng chưa từng nhận lead), `limit` (đã mời gần hợp 2 lần), `no_near` (không có ứng viên).
- `invite(tg_id, renter_request_id, now, *, path=None) -> dict`
  Kiểm lại `can_invite` trong giao dịch; ok → mở vòng kế tiếp trong `lead_rounds` (cùng bộ đếm với "Tìm thêm", trần +5), ghi một lần dùng (bảng mới, ví dụ `near_invites(match_request_id, use_no, invited_at, broker_ids)`), xếp hàng tin `renter_lead` cho tối đa **5** MG đầu danh sách `candidates`. Payload lead có `"near": true` và danh sách lệch từng căn. Trả `{"ok": True, "invited": n, "round": r}`; bấm lần hai cho cùng tin không mời thêm.
- Bọc cho khách: `renter.renter_rules.invite_near(tg_id, request_id, now)` (gọi `near_match.invite`), API web `webapp.api_renter.post_near(tg_id, request_id)` → `(body, code)`, nút bot `rb:nm:<đuôi mã nhu cầu>` (đuôi = mã bỏ 3 ký tự đầu, như `rb:mo:`), khoá kiểu G như "Tìm thêm"; nhãn khoá en "✓ {n} agents invited", vi "✓ Đã mời {n} môi giới".
- `renter_debrief.completion` thêm loại `"none_liked_near"` (khi không có "Tìm thêm" mà `can_invite` ok): câu `near_invite_prompt` + nút `rb:nm:` + "Sửa nhu cầu" + "Dừng". `notice:no_offer` thêm câu + nút như mục 5.1.
- Màn Đề xuất `GET /offers` (`api_renter.get_offers`): mỗi căn trong `homes` có khoá `"near"` = `None` (khớp đúng) hoặc `{"axis", "label"}` với `label` là nhãn 5.2 theo ngôn ngữ khách. `body["request"]["can_invite_near"]` = `can_invite(...)["ok"]`.
- Khoá chữ mới trong `renter/renter_text.py`, đủ en/vi/ru/zh/ko: `near_invite_prompt` (có `{n}`, `{pct}`), `btn_near_invite`, `near_invite_done` (có `{n}`), `near_label_price` (có `{amount}`, `{pct}`), `near_label_area` (có `{district}`, `{wanted}`). Câu en là chuẩn ở 5.2.

**Đường MG — bẫy phải xử lý (đọc code 26/11):**
1. `renter_scan.refresh_leads` chạy mỗi lượt dispatch và đổi dòng `queued` thành `failed` khi MG không có căn khớp đúng → sẽ huỷ lead gần hợp trước khi gửi. Dòng có `"near": true` phải được xét bằng `near_match.deviation`, không bằng khớp đúng.
2. `scan_request` không được ghi đè payload gần hợp (dòng đã có thì vòng mới chỉ nâng `round` khi MG có căn khớp đúng).
3. `webapp.api.get_propose` / `submit_propose` chỉ nhận căn khớp đúng (`request_matching_listings`). MG được mời gần hợp phải thấy và gửi được **căn gần hợp của mình** cho nhu cầu đó; MG không được mời gần hợp thì vẫn bị từ chối căn lệch như hôm nay.
4. Tin lead gửi MG (`_lead_payload`): dòng đầu có chữ "gần hợp", mỗi căn có đuôi lệch 5.3. Lead khớp đúng không đổi chữ.
5. Không đụng: cửa sổ ưu tiên 30 phút (vòng gần hợp có cửa sổ riêng như vòng "Tìm thêm"), phí, lượt thử.
