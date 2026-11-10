# DESCFIX4 — giữ ý có trong tin (nhóm khách, tính từ), chặn 4 lỗi mềm/bịa của holdout-7

Gốc: main 9301b2a. Chủ dự án 09/11: "Sửa thêm rồi chấm lại". Giữ nguyên: không bịa tính từ (DESCFIX3), không lặp
cọc/thời hạn/thú cưng/điện nước (DESCFIX2), ≤ 700 ký tự, 0 SĐT.
Test chấp nhận: `tests/acceptance/descfix4/` (người code không sửa thư mục này — R21).

## 1. Nguyên nhân gốc (đo 09/11 trên holdout-7, 3 lần chạy lại, mỗi ý thô của model kèm lý do bỏ)

Cách đo: `.coord/descfix4/diag/run_diag.py` chạy lại đúng pipeline (filtered_source → call_model → check_features)
trên 60 tin holdout-7, 3 lần × 2 kiểu known (rỗng như lúc chấm / lấy từ parser như Prod), ghi từng ý thô của
model và lý do bỏ của riêng ý đó (`diag/{empty,prod}_run{1,2,3}.jsonl`). `diag/classify.py` đối chiếu 66 ý "mất hẳn"
(không có trên thẻ) của bản chấm với ý thô bằng từ khoá bỏ dấu (gần đúng, có thể lệch vài ca).

Known rỗng (giống lúc chấm), 66 ý × 3 lần = 198 lượt quan sát:
| Loại | Số | Ghi chú |
|---|---|---|
| Lần này giữ được | 75 | model không tất định + khớp từ khoá lỏng |
| Model không trả (prompt) | 71 | tính từ ở TIÊU ĐỀ (LUXURY, PREMIUM, LUXURIOUS, BRAND NEW) bỏ qua; nhóm khách nằm chung câu với "long-term" bị né cả câu (#25, #28); câu nhóm khách bị cắt bớt (#52 bỏ "professionals"); #10 trả rỗng |
| Code bỏ NHẦM | 43 | xem bảng 1b |
| Code bỏ ĐÚNG | 9 (bỏ đúng: 6 tính từ tự thêm, 2 view từ chỗ gần, 1 quote cắt "chợ, biển") | model tự thêm chữ: "thoáng" từ "Great view", "sang trọng" từ "refined", "rộng" từ "bright & breezy", view biển từ "Steps to the Beach", "mới xây, hiện đại" từ "BRAND NEW PREMIUM" |

1b. 43 lần bỏ nhầm theo luật (vi ← quote thật của model):
| Luật | Lần | Ca |
|---|---|---|
| overclaim_unit_feature | 9 | #58 "ngang 17m" bị đọc là giá 17 triệu → villa/hồ bơi/sân vườn/khu vui chơi coi là "của một căn"; #42 khoảng giá "11,500,000 – 12,500,000" đếm thành 2 căn |
| quote_too_short | 12 | tiện ích một chữ "Sauna" (#42); "ban công", "sân vườn" < 8 chữ cái (#47, #58); "- MODERN -" không được coi là một mục danh sách vì gạch ngang có cách không phải dấu tách (#11) |
| overclaim_adjective | 7 | "privacy" không khớp "private" (#40, #41); "panoramic" → rộng (#30); "all cooking utensils" → đầy đủ (#20); "high-quality" → cao cấp (#26). Ngoài 66 ý, cùng lỗi: "rộng 7m5"/"rộng 5m" là số đo (#54, #04) |
| vi_unsupported | 6 | "Secure" không khớp "security" của bảng an ninh (#24, mất luôn "yên tĩnh" cùng ý) |
| known_price | 4 | số phòng/m² nằm trong ý tốt: "bố cục 5 phòng ngủ rộng rãi", "70m2 siêu rộng", "1 phòng ngủ khép kín" — cả ý bị bỏ thay vì bỏ con số |
| overclaim_bed | 3 | "bedsheet" không khớp `\bbeds?\b` (#07 dọn phòng + thay ga) |
| not_vietnamese | 2 | "wifi" (#35) |
| own_line_lease (ngoài 66 ý, cùng lỗi) | 2 | `_OWN_VI`/`_OWN_QUOTE` lease có "nhận khách" → "nhận khách nước ngoài" (#34), "chỉ nhận khách Việt" (#19) bị coi là thời hạn thuê |

Tổng bỏ mỗi lần (mọi ý, không chỉ ý mất): 35 / 36 / 26 ý trên 332 / 340 / 324 ý thô.
Ảnh hưởng known rỗng khi chấm: xem mục 4.

## 2. Sửa code — `db/rawdesc.py` (test: test_descfix4_check.py)

C1. Bảng `_ADJECTIVES` (chỉ NỚI từ cùng nghĩa, không nới luật): riêng += `privac`; rộng += `panoram`;
    đầy đủ += `\ball\b`; sang trọng|cao cấp += `high[\s-]*(?:quality|class|grade)`. "rộng" theo sau là số
    (`rộng\s*\d`) là số đo, không kiểm như tính từ. "refined" KHÔNG mở "sang trọng" (khoá #25).
C2. `_CONCEPTS` an ninh/bảo vệ: quote nhận `secur\w*` (secure).
C3. `_BED_OK`: nhận thêm bedsheet/bed sheet/bedding/bed linen/linen (ga giường).
C4. `_quote_status` (ký hiệu đổi được, ví dụ thêm `vi`): (a) gạch ngang có khoảng trắng hai bên (" - ", " – ",
    " — ") tách mục như dấu phẩy trong `_whole_items`; (b) quote ngắn (1 chữ hoặc < 8 chữ cái) vẫn "ok" khi `vi`
    thuộc một khái niệm của `_CONCEPTS` và `_vi_supported(vi, quote)` đúng (Sauna, ban công, sân vườn, hồ bơi).
    Tính từ một chữ KHÔNG được miễn (vẫn cần mục danh sách nguyên vẹn như "- MODERN -").
C5. not_vietnamese: vi chỉ gồm từ mượn quen dùng (wifi, wi-fi, internet, tv, tivi, smart tv, sofa, netflix, bbq, spa)
    + số/dấu thì giữ.
C6. Lease: bỏ "nhận khách" khỏi `_OWN_VI["lease"]` và `_OWN_QUOTE["lease"]` (nhận ai ≠ thuê bao lâu). Các mẫu
    khác của lease giữ nguyên ("ở lâu", "dài hạn"... vẫn bỏ — khoá #26).
C7. Giá trong `_overclaim_ctx`: (a) khoảng "A – B" (hoặc "A - B", "A đến B") là MỘT giá; (b) "số + m" chỉ là triệu
    khi có ngữ cảnh tiền (sau là "/", per, a month, month, tháng, vnd, đ, ₫ hoặc trước ≤ 15 ký tự là giá/price/rent/
    thuê), không bao giờ khi sau là ²/2 hoặc trước là ngang/rộng/dài/mặt tiền/wide/width/x. Test DESCFIX2
    "9,500,000" một căn vẫn xanh.
C8. Số phòng/m² trong `vi`: thay vì bỏ cả ý ở known_price, cắt CON SỐ (`\d+ phòng ngủ|PN|WC|phòng tắm` → bỏ số, giữ
    danh từ; `\d+ ?m2|m²` → bỏ cả cụm), gom khoảng trắng/dấu phẩy thừa, rồi: nếu phần còn lại chỉ gồm từ loại nhà
    (căn, hộ, nhà, phòng, ngủ, tắm, wc, pn, studio, villa, biệt thự, penthouse, bố cục, với, có, và) → bỏ
    known_price như cũ; ngược lại giữ ý ĐÃ CẮT và cho đi tiếp các luật sau (tính từ vẫn phải có trong quote).
    Giá thật (giá, triệu, tr, vnd, $, k...) vẫn bỏ cả ý.
C9. Luật chặn mới, lý do bắt đầu "overclaim_":
    - overclaim_fuel: vi có gas/bếp ga cần quote có gas/ga/lpg; điện từ cần induction/điện từ; hồng ngoại cần
      infrared/hồng ngoại (#15 "2-burner" → "bếp gas").
    - overclaim_done: vi "đã/mới (cải tạo|sửa|nâng cấp)" cần quote có renovated/refurbished/remodel(l)ed/upgraded
      hoặc "đã"/"mới", và quote KHÔNG có "có thể|can be|theo nhu cầu|on request|tùy" (#58).
    - overclaim_service_ad: quote là quảng cáo dịch vụ của môi giới — bắt đầu bằng "nhận|chuyên|cung cấp|we (also)
      offer|we provide" + thiết kế/thi công/sửa chữa/ký gửi/mua bán/dịch vụ/design/construction (#24).
    - overclaim_nature: vi "cây xanh|cây cối|nhiều cây" cần quote có green/tree/plant/garden/park/cây/vườn (#60).

C10. known_place (chỉ thấy khi known như Prod): (a) ý gần/xa — vi bắt đầu bằng gần|cách|đi bộ|kế bên|cạnh|sát|tới
    hoặc quote có near|next to|walk|close to|minutes — không bao giờ là known_place; (b) giá trị known là từ chung
    (nhà hàng, quán ăn, homestay, villa, café, khách sạn, căn hộ, chung cư — parser đọc nhầm thành building_name)
    không dùng để so. Địa chỉ của chính căn ("vị trí tốt ở Sơn Trà") vẫn bỏ (khoá #14).

## 3. Sửa prompt — `data/desc_ai_prompt.txt` (test chạy tay: test_descfix4_live.py)

P1. Tính từ ở tiêu đề/đầu tin (LUXURY, PREMIUM, LUXURIOUS, MODERN, BRAND NEW, SPACIOUS) là ý: mỗi tính từ một ý,
    quote là chữ đó kèm danh từ của nó; không đưa số phòng vào vi ("LUXURY 1BR APARTMENT" → "căn hộ sang trọng").
P2. Nhóm khách (families, professionals, executives, expats, digital nomads, international, foreigners, chỉ nhận
    khách Việt, phù hợp 2 người, phù hợp làm quán cà phê) luôn liệt kê, mỗi nhóm hoặc cả cụm, KỂ CẢ khi cùng câu có
    "long-term": quote chỉ phần nêu nhóm, vi không có "dài hạn/lâu dài/ở lâu".
P3. Dịch đúng chữ, không thêm: refined → tinh tế; high-quality → chất lượng cao; 2-burner → bếp hai vùng nấu (không
    thêm gas/điện); "được cải tạo theo nhu cầu" → có thể cải tạo; "Great view" → view đẹp (không thêm thoáng).
    Một tính từ chỉ đi vào vi khi chính quote có nó; hai tính từ thì hai chữ phải cùng có trong quote.
P4. Không liệt kê dịch vụ của môi giới/công ty (thiết kế, thi công nội thất, ký gửi, căn khác).
P5. Ví dụ: "Spacious 5-bedroom layout" → {"vi": "bố cục rộng rãi"}.
Không đổi: danh sách "Never list", "At most 24 features" (= MAX_FEATURES_IN), ví dụ định dạng.

## 4. Known rỗng lúc chấm holdout-7
run.py truyền `known = R._known(it)` nhưng items.jsonl không có `parsed` → known = {}. Prod có parsed. Hệ quả:
(a) luật known_place không chạy (Prod bỏ thêm ý chứa tên đường/phường/toà nhà — đúng, không phải đặc điểm);
(b) prompt không biết thẻ đã có nội thất/ngày trống → model vẫn liệt kê, bản chấm tính "trên thẻ" nên điểm thẻ+mô
tả không đổi. Số đo chạy lại với known từ parser (diag/prod_run*.jsonl, 3 lần): 66 ý mất × 3 → giữ 74, không trả 76, code bỏ
42 (gần như known rỗng: 75 / 71 / 52). Nhưng Prod bỏ THÊM 9 / 9 / 10 ý mỗi lần vì known_place, ~7 trong đó bỏ nhầm:
parser lấy "Lotte Mart", "Vincom Plaza", "nhà hàng", "Homestay" làm building_name nên "gần Lotte Mart", "gần Vincom
Plaza", "phù hợp làm quán ăn, nhà hàng" bị bỏ; "đi bộ tới bãi biển Sơn Trà" bị bỏ vì có tên quận. Tức là điểm
holdout-7 (known rỗng) CAO hơn Prod khoảng 2 % → sửa C10, và cổng holdout-8 phải chạy known như Prod.
Mô tả rỗng: known rỗng 1/1/1 tin, Prod 2/1/2 tin.
Cổng holdout-8 PHẢI chạy với known như Prod (mục 5).

## 5. Cổng holdout-8 (đề xuất)
- 60 tin mới: `python C:\tmp\descai_pick\pick.py --seed 20261113`, loại `used.json` (470 tin), 40 có SĐT + 20 không,
  rồi cộng 60 vào used.json (lưu used.before-h8.json).
- run.py như holdout-7 NHƯNG `known = R._known({"parsed": parser.parse_listing(raw)["fields"]})` (đúng Prod);
  assert R/desc_ai/parser lấy từ cây đang chấm; 3 lần, trộn mù A/B/C, người chấm chưa thấy prompt/test DESCFIX4.
- Chấm như notes2 holdout-7 (thẻ+mô tả, ô thẻ lấy từ known của chính lần chạy).
- ĐẠT khi: giữ thẻ+mô tả ≥ 90 % MỌI lần; bịa 0 mọi lần; sai mềm ≤ 2 / 60 tin mỗi lần; lộ SĐT 0/180; lặp
  cọc/thời hạn/thú cưng/điện nước 0; mọi mô tả ≤ 700 ký tự. Chi phí ~ $0.06.
- Trước cổng: tests/acceptance/descfix* + descfix4 xanh (không xfail còn lại), live test chạy tay 1 lần xanh.
