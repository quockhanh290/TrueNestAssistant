# Tổng hợp inventory câu chữ

Snapshot `20261215-18cb10ce` · commit `18cb10ce1585940deeda3229517c29e9d4966456` · working tree sạch · extractor 1.0.0 · quét lúc 20261215T171651Z (UTC)

## Số chính

| Chỉ số | Giá trị |
|---|---|
| Tệp nguồn đã quét | 584 |
| Tệp có ít nhất một câu | 393 |
| Vị trí câu chữ (bản ghi) | 18944 |
| … trong đó có chữ tiếng Việt | 18547 |
| Chuỗi nội dung duy nhất (sau chuẩn hoá khoảng trắng) | 11459 |
| Chuỗi xuất hiện ở ≥ 2 vị trí | 2783 |
| Vị trí thuộc các chuỗi dùng chung đó | 10268 |
| Tham chiếu tới hằng câu chữ (hằng cấp tệp được dùng ở nơi khác) | 3578 |
| Ngoại lệ trích xuất | 85 |

## Theo thành phần

| Thành phần | Vị trí | Trong phạm vi biên tập (A/B/C/DONE) |
|---|---|---|
| daisy | 6739 | 5344 |
| miniapp_broker | 5588 | 5514 |
| public | 2575 | 706 |
| miniapp_admin | 1471 | 1471 |
| ember | 1271 | 1115 |
| ops | 704 | 648 |
| ops_tools | 202 | 0 |
| bridge | 176 | 109 |
| app_backend | 157 | 100 |
| ai | 60 | 0 |
| miniapp_renter | 1 | 1 |

Thành phần gán theo đường dẫn (`config/components.json`), không phải bằng chứng runtime. Mini app khách thuê (`pages-r3-*`) lấy gần như toàn bộ câu chữ từ `renter/renter_text.py`, nên câu của nó nằm trong **ember**.

## Theo nhóm phân loại

| Nhóm | Vị trí |
|---|---|
| A | 466 |
| AI | 35 |
| B | 13478 |
| C2 | 886 |
| C4 | 2 |
| DONE | 176 |
| P | 1817 |
| X_bare | 3 |
| X_en | 301 |
| X_internal_tool | 173 |
| X_symbol_only | 84 |
| X_technical | 1523 |

## Theo loại câu (chỉ phạm vi biên tập)

| Loại | Vị trí |
|---|---|
| prepared_text | 9282 |
| ui_text | 3839 |
| message | 595 |
| button | 540 |
| toast_or_alert | 144 |
| empty_state | 143 |
| page_title | 118 |
| fragment | 81 |
| error_state | 60 |
| confirmation | 25 |
| technical_key | 4 |
| technical_compare | 1 |

## 25 tệp nhiều câu nhất

| Tệp | Vị trí |
|---|---|
| renter/renter_text.py | 1019 |
| intake/feat_intake.py | 741 |
| webapp/static/v2/pages-admin.js | 490 |
| broker_clients/feat_clients.py | 430 |
| landing/src/strings.json | 398 |
| webapp/static/v2/pages-forms.js | 376 |
| landing/src/js/home-3.js | 362 |
| webapp/static/v2/pages-lists.js | 334 |
| webapp/static/v3/pages-admin-kho3.js | 324 |
| webapp/static/v3/pages-settings.js | 312 |
| webapp/static/v3/pages-listings.js | 309 |
| webapp/share_text.py | 308 |
| landing/src/js/home-4.js | 295 |
| webapp/static/v2/ui2.js | 284 |
| webapp/static/landing/demo.js | 280 |
| webapp/static/v2/pages-more.js | 272 |
| webapp/static/v3/pages-admin3.js | 271 |
| intake/parser.py | 268 |
| db/settings.py | 257 |
| listings/feat_listings.py | 257 |
| webapp/static/v2/pages-listings.js | 228 |
| broker_clients/feat_viewings.py | 227 |
| webapp/static/v2/pages-canxem.js | 220 |
| webapp/static/v3/pages-canxem.js | 208 |
| webapp/static/v3/pages-forms-listing.js | 198 |

