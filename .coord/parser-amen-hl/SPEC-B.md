# SPEC-B — Điểm nổi bật (highlights) do AI đọc, có chứng cứ, không trùng tiện ích

Ngày 15/11/2026. Người viết: Opus (đặc tả + test chấp nhận). Người code: Sonnet.
Mốc đo: main `071cf797`. Nhánh: `parseb` (worktree `D:\TrueNest\TrueNestPARSEB`).
Test chấp nhận: `tests/test_parseb_acceptance.py` (+ `tests/fixtures/parseb_cases.json`,
`tests/fixtures/parseb_legacy.json`). Đo AI thật: `tests/live_parseb_ai_measure.py`.

## 0. Quyết định của Khanh (15/11) — không bàn lại
1. Điểm nổi bật đi chung lời gọi `listing_ai` hiện có (0 lời gọi thêm), có bước kiểm chứng cứ.
   Chạm trần ngân sách 10/11 (`_call_model` trả None) → lùi về parser thuần.
2. Nhãn điểm nổi bật trùng tiện ích đã có (tự điền hoặc tay) thì bỏ, qua bảng ~10 dòng.
   Giữ "Sân tennis" (không có mã tiện ích).
3. Chữ tự do của AI dịch MỘT lần cùng mô tả rồi lưu (đường `translate.py` / `db/translations.py` sẵn có).
4. Từ khoá khách phải đọc tiện ích; xếp hạng không đổi trừ chỗ có chủ ý; cảnh báo làm giàu
   hồ sơ không được sai; `_enrich_missing` không ghi lại nhãn trùng.

## 1. Hiện trạng đã đo (main 071cf797, LISTING_AI=0)
| Đo | Số |
|---|---|
| Bài holdout parsea | 275; 62 bài có điểm nổi bật, 213 bài không có |
| Nhãn trùng tiện ích (holdout) | 44 nhãn / 34 bài; cả bẫy: 49 bài, 62 nhãn |
| Bẫy phủ định/"gần X" lọt | 11/11, đều "Phòng gym" (8 gần, 3 phủ định) — parser KHÔNG có chặn |
| Nhiều nhất một bài | 5 (holdout); bẫy có 1 bài > 6 (grp:28719572894362912) |
| Nhãn dài nhất | 23 ký tự |
| Nhãn tiện ích không có mã | 3, đều sai |
| `listing_ai` token ra (292 lời gọi log) | TB 552, trung vị 529, p90 809, max 1175; `max_tokens` 1500 |

Đường tạo căn: `db.create_listing` → `_check_parsed_fields` → `clean_listing_text_list`
(≤20 mục × ≤40 ký tự). Bot (`intake/review_queue.py:469`) kiểm trước chặt — một mục sai làm hỏng
CẢ lượt nhận tin (`_fail("field_error")`); web chặt; `feat_intake.py:5540` lỏng (bỏ trường im lặng).
=> AI phải trả mục ≤40 ký tự, nếu không là hỏng tin. Test B3 khoá điều này.

Trọng số: `COMMON_SCHEMA["highlights"]` = 3 điểm, `HIGHLIGHT_POINT_PER_ITEM = 0.5` → 6 mục đủ điểm.
Chữ "(tối đa 6 điểm)" trong lý do chỉ là câu chữ mập mờ, không xung đột code. Không đổi trọng số.

Hai test cũ (`tests/acceptance/ruifix12/test_rf12_s1_highlights_lang.py`,
`tests/acceptance/menufix/test_mf3_highlights.py`) chỉ gãy nếu (a) xoá khoá trong
`HIGHLIGHT_I18N`, hoặc (b) lọc trùng chạy khi amenities rỗng / chạy ở đường ĐỌC. Vì vậy: lọc trùng
chỉ ở đường GHI (mục 4.6), không trong `db.create_listing`/`update_listing`, không ở đường đọc.

## 2. Bảng nhãn → mã tiện ích (khoá bằng test B1)
`listing_rules.HIGHLIGHT_AMENITY_CODES` (dict, đúng 10 dòng):
| Nhãn | Mã |
|---|---|
| Hồ bơi vô cực | pool |
| Hồ bơi | pool |
| Phòng gym | gym |
| Spa | spa_sauna |
| Khu BBQ | bbq |
| Có thang máy | elevator |
| Chỗ đậu ô tô | parking |
| An ninh 24/7 | security |
| Sân thượng | rooftop_terrace |
| Ban công rộng | balcony |

`highlight_amenity_code(item)`: tra bảng (không phân biệt hoa thường, khoảng trắng), thêm nhãn
vi/en trong danh mục tiện ích (`data/listing_aliases.json`) → mã; không có → None.
`drop_amenity_highlights(highlights, amenities)`: hàm thuần, amenities là mã hoặc nhãn; bỏ mục có
mã nằm trong amenities, giữ thứ tự còn lại.

## 3. Hợp đồng AI (trong `data/listing_ai_prompt.txt` + `ai/listing_ai.py`)
Thêm vào JSON trả về (cùng lời gọi):
```
"highlights": [{"vi": "<nhãn tiếng Việt ≤40 ký tự>", "quote": "<đoạn nguyên văn trong bài ≤120 ký tự>"}]
```
- Tối đa 6 mục từ AI. Chỉ điểm bán hàng có thật trong bài (view, vị trí cụ thể, nội thất đặc biệt,
  phí đã gồm, chính sách...). KHÔNG lặp tiện ích (18 mã), KHÔNG lặp trường đã có (giá, PN, WC,
  diện tích, tầng, nội thất, thú cưng...), KHÔNG mục bị phủ định.
- Prompt phải chứa `"highlights"`, `"quote"`, `"vi"`; giữ nguyên khối "BẢO MẬT" và `<listing_post>`.
- `max_tokens` ≥ 2000 (cắt ngang JSON = mất CẢ kết quả AI; p90 hiện 809 + ~200).
- `highlights` không phải trường vô hướng: KHÔNG thêm vào `_AI_FIELDS` theo cách "thiếu thì pop
  giá trị luật". AI thiếu/sai dạng `highlights` → giữ nguyên nhãn luật, không lỗi.

## 4. Luật hợp nhất (một hàm, gọi từ `read_listing`)
4.1 **Chứng cứ:** `quote` phải có trong `evidence_text(text)` sau khi gấp dấu (fold) + gộp khoảng
    trắng. Không thấy → bỏ mục.
4.2 **Phủ định (cùng luật lượt A):** bỏ nếu ngay trước quote khớp `_NEG_BEFORE` của `db/rawdesc.py`,
    hoặc ngay sau quote bắt đầu bằng not/không/chưa/ko (`_NEG_AFTER`). Ví dụ bẫy: "Management fee"
    rồi "not included" → bỏ.
4.3 **Nhãn có mã tiện ích** (theo `highlight_amenity_code`) phải qua `rawdesc._machine_hit_ok`
    với mã đó tại vị trí quote; rồi bỏ nếu mã đã nằm trong amenities. Nhãn không có mã chỉ qua 4.2.
4.4 **Bỏ thêm:** mục > 40 ký tự; mục lặp trường (`highlight_repeats_field` khác None); mục chứa
    dãy số dài (≥ 6 chữ số liền, chống lọt SĐT); mục trùng (fold) với nhãn luật hoặc mục trước.
4.5 **Thứ tự + trần:** nhãn luật (đã qua chặn ở 4.7) đứng trước, rồi mục AI theo thứ tự AI;
    trần máy 6 mục. Sửa tay của môi giới không bị trần này (vẫn 20 × 40 của `clean_listing_text_list`).
4.6 **Lọc trùng tiện ích chạy ở đường GHI:** đầu ra `parse_listing`/`read_listing`,
    `edit_listing_field` (sửa highlights hoặc amenities), lưu làm giàu hồ sơ, migration.
    Sửa tay mà có nhãn trùng → bỏ và trả `notice_vi` có chữ "Tiện ích". Thêm tiện ích → tỉa nhãn
    tương ứng khỏi highlights.
4.7 **Parser (`intake/parser.py` parse_highlights):** nhãn có mã qua `_machine_hit_ok` (hết 11 bẫy
    "gần/không có gym"); "Phòng gym" trong danh sách xung quanh (gần chợ, spa, gym...) không thành
    nhãn; giữ "Sân tennis". Nhãn mới thêm phải có trong `core/highlight_i18n.py`
    `HIGHLIGHT_I18N` đủ en/ko/zh/ru (test amenen t5).

## 5. Dịch
Mục AI là chữ tự do tiếng Việt → dịch qua đường `translate_listing` có sẵn (gom chung mô tả,
`public_source_content` đã gồm highlights, hash nội dung đổi → hàng thành cũ → dịch lại một lần).
Không gọi AI khi dựng tin nhắn. Nhãn bảng tiếp tục dùng `HIGHLIGHT_I18N`.

## 6. Khớp khách + làm giàu (`db/matching.py`, `broker_clients/feat_clients.py`)
- `_keyword_hits`: từ khoá khách (gym, pool, hồ bơi...) đếm trúng nếu căn có MÃ tiện ích tương ứng
  HOẶC nhãn highlight như cũ. Chỉ là phá hoà; điểm chính không đổi.
- `_enrich_missing`: không đề xuất/ghi nhãn mà mã đã có trong amenities.
- `_enrichment_warnings`: đếm tiện ích là có thông tin (không báo "thiếu tiện ích" sai).

## 7. Migration căn đã lưu
`listing_rules.dedupe_stored_highlights(dry_run=False) -> {"checked","changed","removed"}`,
chạy qua `scripts/parseb_migrate_highlights.py` (mặc định dry-run, `--apply` mới ghi).
Giữ nguyên status, created_at, updated_at, confirmed_at (không làm căn "mới" lại). Bản dịch đã lưu:
bỏ đúng các mục tương ứng trong `highlights_json` và tính lại `content_source_hash` để bản dịch vẫn
dùng được (`stored_highlight_map` không rỗng); hàng `hand_edited` bỏ qua, không đụng.
Chạy trên VPS sau deploy: dry-run trước, báo số, Khanh duyệt rồi `--apply`.

## 8. Tệp Sonnet được sửa
`intake/parser.py`, `db/listing_rules.py`, `ai/listing_ai.py`, `data/listing_ai_prompt.txt`,
`db/matching.py`, `broker_clients/feat_clients.py`, `core/highlight_i18n.py`,
`core/schema.py` (chỉ câu chữ lý do), `db/translations.py` (hàm phụ cho migration),
`scripts/parseb_migrate_highlights.py` (mới). KHÔNG sửa tệp test chấp nhận, fixture parseb/parsea.

## 9. Không làm
- Không lời gọi AI thứ hai; không đổi trọng số 3 điểm; không đổi điểm xếp hạng.
- Không lọc trùng trong `db.create_listing`/`update_listing` hay đường đọc.
- Không xoá khoá `HIGHLIGHT_I18N`; không đổi trường khác ngoài highlights/amenities (R1 frozen).

## 10. Ngưỡng (đặt TRƯỚC khi code)
Test máy (không AI, phải XANH hết): `tests/test_parseb_acceptance.py` 32 test.
- 0 nhãn trùng tiện ích trên 348 bài; 0/11 bẫy lọt; trần 6 / 40 ký tự 100%; 0 trường lặp.
- R1: 275 bài holdout không đổi trường nào ngoài highlights/amenities.

Đo AI thật (`tests/live_parseb_ai_measure.py`, chạy 3 lần, lấy lần THẤP nhất):
- Holdout riêng: 60 bài en + 60 bài vi, rút seed cố định từ nguồn RID KHÔNG nằm trong fixture nào
  của repo; nhãn "điểm nổi bật thật" do agent CHƯA thấy prompt gắn; lưu ngoài repo
  (`D:\TrueNest\parseb_holdout\labels.json`).
- Recall điểm nổi bật thật ≥ 75% MỖI ngôn ngữ; mục sai ≤ 10% (chấm mù theo tiêu chí);
  0 nhãn tiện ích; 0 mục lặp trường; trần 100%; tỉ lệ lùi parser do lỗi JSON ≤ 1%.

## 11. Chi phí
0 lời gọi thêm. Token ra thêm ~100–200/bài (≤6 mục × ~30 token gồm quote) → ~+0,0001 USD/bài
(Haiku 0,50 USD/M token ra). Đo AI thật: 120 bài × 3 lần = 360 lời gọi ≈ 0,4 USD.

## 12. Câu hỏi cho Khanh (chưa quyết — Sonnet theo mặc định ghi trong ngoặc)
1. "Ban công rộng"/"Hồ bơi vô cực" mất chữ "rộng"/"vô cực" khi bỏ (mặc định: bỏ, theo quyết định 2).
2. Nhãn view khi trường view đã có giá trị: bỏ hay giữ? (mặc định: giữ, view chưa tự điền).
3. Nhóm "Tiện ích" của làm giàu hồ sơ nên ghi MÃ amenities thay vì highlights? (mặc định: chỉ không ghi trùng).
4. Trần máy 6 mục có hợp không? (mặc định: 6, khớp điểm).
5. Nhãn "Vị trí trung tâm" nhiễu (bắt cả "gần trung tâm 5 km") — sửa ở lượt này hay để sau? (mặc định: để sau, test không khẳng định).
6. Holdout đo AI: lưu đâu, ai gắn nhãn? (mặc định: ngoài repo, Sonnet chưa thấy prompt gắn).
7. Migration ghi lại bản dịch đã lưu (bỏ hàng hand_edited) — đồng ý? 
8. Đổi chữ "tối đa 6 điểm" → "tối đa 6 điểm nổi bật"?
9. Alias parking chưa bắt "chỗ đậu ô tô" (hở của lượt A) — vá ở lượt này?
10. Chấp nhận sửa `tests/fixtures/parsea_frozen.json` (thêm highlights vào excluded, băm lại 275 bài)?

## 13. Trạng thái
Test chấp nhận viết xong, đỏ vì chưa có code (xem báo cáo). Chưa code sản phẩm.
