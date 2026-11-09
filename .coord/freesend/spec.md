# FREESEND — bỏ hẳn giới hạn gửi của gói Free

Mốc: `e7a5240` (main), nhánh `freesend`, cây `D:\TrueNest\TrueNestFRS`.
Test chấp nhận: `tests/test_freesend.py` (Opus viết, lượt code không sửa).

## 0. Quyết định (chủ dự án 08/11, không đổi)

- Free **không còn giới hạn gửi**. Thay luật "Free gửi 10 lượt/tháng" của 30/10.
- Bỏ **hết dấu vết**: không đếm, không chặn (không 402, không từ chối), không câu "hết lượt",
  không dòng số lượt ("3/10 lượt") trên mini app và bot, không gợi ý nâng Premium gắn với việc gửi.
- Các khác biệt Free/Premium **khác giữ nguyên** (bảng 13 tính năng 30/10): lead liên môi giới
  Free 3 lượt thử (`db/trial.py TRIAL_LIMITS xbroker_match=3`) / Premium không đếm; tin báo căn khớp tự động
  Premium; tìm bằng ngôn ngữ tự nhiên, bài 5 ngôn ngữ, đăng yêu cầu liên môi giới, tạo mẫu tin riêng
  là Premium; Free có gợi ý làm mới tin cũ; thử 14 ngày do môi giới tự bấm; trần 5 căn mỗi lần gửi
  (cả hai gói); trần đăng tin theo giờ (`LISTING_RATE_*`). Lượt này **không đụng** các luật đó.

## 1. Đo trước — mọi chỗ đếm/chặn/hiển thị lượt gửi trên e7a5240

| # | Chỗ (tệp:dòng) | Loại | Việc |
|---|---|---|---|
| 1 | `db/gate.py:173-200` `send_quota_refusal` | đếm + chặn + câu hiển thị + gợi ý nâng cấp | Đếm `COUNT(*) share_pages` của môi giới từ đầu tháng giờ VN; ≥ trần → kind `send_quota_exhausted`, câu "đã dùng hết 10 lượt gửi trong tháng này… có thể nâng cấp để gửi tiếp". **Xoá hàm.** |
| 2 | `db/gate.py:17` `FREE_SENDS_PER_MONTH = 10` | cấu hình (hằng cũ) | Xoá (chỉ `settings` legacy dùng). |
| 3 | `db/send_rules.py:180` `send_listing_options` | chặn | Bỏ dòng gọi (màn chọn căn bot + `GET /api/send/listings`). |
| 4 | `db/send_rules.py:237` `send_client_options` | chặn | Bỏ dòng gọi (`GET /api/send/clients`). |
| 5 | `db/send_rules.py:266-268` `prepare_send` | ngoại lệ của chặn | Bỏ nhánh "dùng lại trang thì bỏ qua send_quota_exhausted" (không còn gì để bỏ qua). Giữ nguyên phần dùng lại `existing_token`. |
| 6 | `db/send_rules.py:352` `send_refusal` | chặn | Bỏ dòng gọi. Đây là luật chung bot = web: `POST /api/share`, `/api/share/prepare`, `/api/send/preview`, bot `send2client:start`, bot `client:send:<khách>:<căn>` đều qua đây. |
| 7 | `webapp/api.py:997, 1024, 1034, 1056` | chặn (mã HTTP) | Bỏ `"send_quota_exhausted"` khỏi bộ mã ra 402; 402 chỉ còn `tier_required`. |
| 8 | `feat_sendclient.py:219-221` `s2c_start` | chặn + gợi ý Premium | Bỏ `"send_quota_exhausted"` khỏi hai bộ kind (nhánh này mở bàn phím "💎 Xem các gói"). |
| 9 | `feat_clients.py:1225` `_client_detail_kb` | gợi ý Premium gắn việc gửi | Nút "📤 Gửi tin cho khách 💎" → bỏ "💎" (gửi là tính năng Free từ 30/10, dấu kim cương là tàn dư). |
| 10 | `db/settings.py:98-100` REGISTRY `FREE_SENDS_PER_MONTH` | cấu hình admin | Gỡ khỏi REGISTRY → màn admin không còn dòng "Lượt gửi gói Miễn phí" (màn dựng từ `settings.describe()`). |
| 11 | `webapp/static/v2/pages-admin.js:24` icon `FREE_SENDS_PER_MONTH: 'send'` | cấu hình admin (mini app) | Xoá mục trong bảng icon. |
| 12 | `webapp/static/v2/pages-more.js:616` `f === 'send2client' ? 'share' : 'link'` | hiển thị (tàn dư) | Dòng "Lượt thử" (pill "còn x/y lượt") có nhánh icon riêng cho send2client — máy chủ không còn trả send2client trong `trials`, nhưng là chỗ dựng sẵn để hiện số lượt gửi. Đổi thành icon cố định `'link'`. Pill "còn x/y lượt" của lead liên môi giới **giữ**. |
| 13 | `webapp/static/v2/pages-more.js:215` chú thích, `api2.js:280` chú thích | chú thích | Không bắt buộc; nếu sửa thì chỉ chữ. |
| 14 | `webapp/static/v2/forms.js:425` banner 402 chung | không phải luật gửi | Giữ (402 vẫn dùng cho `tier_required`). |
| 15 | `gate.FEATURE_TIER["send2client"] = "free"`, `bot.py:1701` `requires_tier(...,"send2client")`, `feat_premium.send_gate` | không đếm | Giữ — Free luôn qua; không phải phạm vi lượt này. |

Đo bằng Grep `send_quota|quota|10 lượt|hết lượt|lượt gửi|SEND_LIMIT|FREE_SEND|send_count|monthly`
trên `*.py`, `db/`, `webapp/`, `webapp/static/v2/*.js`, `feat_*.py`, `renter_*`. Không có kết quả nào khác
về lượt gửi ("hết lượt AI viết mô tả", "lượt sửa" của khách thuê, "lượt xem", "lượt thử" lead là luật khác).
Mẫu tĩnh cũ `stitch_ui/`, `ui/` không phải mã chạy — không sửa.

**Ranh giới phiên khách thuê:** `webapp/share.py`, route `/s/`, `renter_*`, `pages-me|offers|schedule|debrief|contacts|kept.js`
— Grep **0 kết quả**, luật đếm không nằm trong đó. Không sửa các tệp này.

## 2. Đặc tả cho lượt code

1. Làm đúng cột "Việc" của bảng mục 1, hàng 1-12. Không thêm hàm "trả không giới hạn": luật đếm nằm gọn
   trong `db/gate.py` + 4 chỗ gọi, xoá tận gốc là đủ (bot và web cùng đi qua `send_rules`).
2. **Dữ liệu cũ giữ nguyên:** không xoá/sửa dòng `share_pages` (vẫn là trang chia sẻ thật, dùng cho thống kê
   lượt xem/đặt lịch); dòng `FREE_SENDS_PER_MONTH` có sẵn trong bảng `settings` (nếu admin từng lưu) và
   `settings_audit` để nguyên — chỉ ngừng dùng. `settings.describe()` duyệt theo REGISTRY nên dòng cũ không hiện,
   không làm hỏng khoá khác (test 5c kiểm).
3. Không đổi câu chữ/luật của: trần 5 căn (`too_many`), khách đã huỷ, căn chưa gửi được, mẫu tin, trang `/s/`.
4. Không thêm câu mới nào về gửi "không giới hạn" (không quảng cáo; chỉ là không còn chặn).
5. Bot = web: một luật chung `send_rules.send_refusal`; test 4 đối chiếu ở 0/9/10/30 lượt.

## 3. Test chấp nhận `tests/test_freesend.py` (23 ca)

Trên e7a5240: **18 đỏ, 5 xanh**. Đỏ đúng lý do (đã đo): 402 `send_quota_exhausted` / bot trả câu
"đã dùng hết 10 lượt gửi" / nút có "💎" / còn chuỗi `send_quota`, `FREE_SENDS_PER_MONTH`, `lượt gửi` /
`pages-more.js:616` / admin còn khoá. Khi chỉ thay `send_quota_refusal` bằng hàm trả `None` (đột biến qua plugin pytest):
19 xanh, còn 4 đỏ (3c, 5, 5b, 5c) — tức các ca hành vi không xanh giả, các ca dấu vết đòi gỡ thật.

- 1, 1b, 1c: Free lượt thứ 11, 50 qua `POST /api/share` (1 và 5 căn), `GET /api/send/listings|clients`, `POST /api/send/preview` → 200, mỗi lần gửi đúng 1 trang mới, không chữ đếm.
- 2: `POST /api/share/prepare` lượt 11, 50 → 200, gọi `savePreparedInlineMessage` (giả) đúng 1 lần.
- 3, 3b: bot `send2client:start` → chọn → Xong → ngôn ngữ ở lượt 11, 50 → mở màn chọn, tạo trang; nút `client:send` mở màn chọn.
- 3c: nút gửi ở màn khách và cả luồng gửi không có "💎"/"Premium"/"nâng cấp"/nút `premium:`.
- 4: bot = web ở 0, 9, 10, 30 lượt: cả hai thành công, mỗi bên +1 trang.
- 5, 5b: quét tĩnh mã sản phẩm (`*.py` gốc, `db/`, `webapp/*.py`, `webapp/static/v2/*.js`): không `send_quota`, `FREE_SENDS_PER_MONTH`, `lượt gửi`; JS không dòng đếm lượt gắn với gửi.
- 5c: admin không còn khoá `FREE_SENDS_PER_MONTH`; dòng cũ trong bảng `settings` còn nguyên; khoá bên cạnh đọc đúng.
- 5d: không xoá `share_pages` cũ.
- 6, 6b, 6c, 6d (chốt giữ): Premium và Free gửi sau 50 lượt; trần 5 căn/lần; Free không tạo được mẫu tin riêng, Premium tạo được; tìm ngôn ngữ tự nhiên vẫn khoá Free; lead liên môi giới vẫn 3 lượt thử.

Chạy: `python -m pytest tests/test_freesend.py -q` (dùng harness `tests/acceptance/planrules` + `groupb`, DB tạm).

## 4. Test cũ kiểm luật 10 lượt — lượt code sửa/xoá (không phải Opus sửa)

Đo: chạy `planrules`, `test_redesign_r2a.py`, `test_unlimited.py` với `send_quota_refusal` thay bằng `None` → 11 đỏ.

| Test | Việc | Lý do |
|---|---|---|
| `tests/acceptance/planrules/test_planrules.py` `test_d1`, `test_d4`, `test_d7`, `test_d9`, `test_j3b`, `test_j3c`, `test_k1` | Xoá | Khẳng định lượt 11 bị 402/bot từ chối, tháng VN, trang huỷ vẫn tính — luật đã bỏ. FREESEND test 1-4 thay. |
| cùng tệp `test_d8`, `test_e6`, `test_e7`, `test_j4`, `test_d5`, `test_d6`, `test_d10` | Giữ (xanh), nên đổi tên/docstring | Tên còn nói "quota"/"monthly limit"; `j4` vẫn có giá trị chốt trần 5 căn. |
| cùng tệp, docstring đầu tệp mục D + dòng "Free: 10 sends per month" | Sửa chữ | Mô tả luật cũ. |
| `tests/acceptance/planrules/test_planrules_reuse.py` (cả 3 ca `test_m10_*`, hàm `_quota_text`) | Xoá cả tệp | Toàn bộ là "dùng lại trang ở trần 10, trang mới bị chặn". `test_d10` đã chốt "dùng lại không tạo trang mới". |
| `tests/acceptance/redesign/test_redesign_r2a.py` `exhaust_free_sends` + `test_free_broker_out_of_sends_still_gets_real_match_count` | Viết lại hoặc xoá | Bước dựng khẳng định `send_quota_exhausted`. Ý còn giá trị: Free nhiều lượt gửi vẫn thấy số căn khớp thật → bỏ dòng khẳng định dựng. |
| `tests/acceptance/unlimited/test_unlimited.py:147` | Xoá dòng | Gọi `gate().send_quota_refusal` — hàm bị xoá. |
| `tests/acceptance/admincfg/admincfg_harness.py:41` `FIRST_ROUND_KEYS` | Bỏ `FREE_SENDS_PER_MONTH` | `test_admincfg_store.py:23-26` đòi mọi khoá trong REGISTRY. |
| `tests/acceptance/multi/mt_harness.py:54` | Chú thích | Chỉ chữ "under the monthly quota". |
| `scripts/e2e/scenarios/p.py:142,167,189,246,276` | Chữ nhãn | Nhãn "gửi trong quota"; phép kiểm (HTTP 200) vẫn đúng. |

## 5. Song song và thứ tự merge

- **COPYLINK** (`TrueNestCPL`, `c238288`): sửa `webapp/api.py` (thêm `listing_link` ~dòng 478) + `server.py` (route mới),
  không gọi `send_quota_refusal`. Không trùng hàm với FREESEND (FREESEND sửa `api.py:997-1056`). Nhưng trên main hiện tại
  mỗi lần chép link tạo dòng `share_pages` → **bị đếm** vào hạn mức Free. Đề xuất: **merge FREESEND trước COPYLINK**
  (hoặc cùng đợt), để không có khoảng nào chép link làm Free hết lượt gửi.
- **TPLEN** (`TrueNestTEN`, `599df2d`): sửa `templates_core.py`, `feat_templates.py`, `webapp/api_templates.py`, `server.py` dòng mẫu tin.
  Không trùng tệp với FREESEND. Thứ tự tuỳ ý.
- Đề xuất: FREESEND → COPYLINK → TPLEN (TPLEN và COPYLINK chỉ cùng `server.py` khác hunk).

## 6. Câu hỏi mở (kèm đề xuất)

1. **Màn admin:** gỡ hẳn dòng "Lượt gửi gói Miễn phí" hay để hiện mà vô hiệu? Đề xuất **gỡ hẳn** (khớp "bỏ hết dấu vết";
   một ô số không còn tác dụng dễ làm admin tưởng vẫn đang giới hạn). Test 5c theo đề xuất này; nếu chủ dự án chọn
   giữ hiện, bỏ 5c và hàng 10-11 bảng mục 1.
2. **Nút "📤 Gửi tin cho khách 💎"** (bot): bỏ 💎 — đề xuất bỏ, vì gửi là Free từ 30/10; test 3c theo đề xuất.
3. **Trần 30 tin/giờ Premium, trần đăng tin Free theo giờ** không phải luật gửi khách → không đụng (ghi để khỏi hiểu nhầm).
4. Memory `project-tier-decisions-30-10` vẫn ghi "Free gửi 10 lượt/tháng" — đề xuất phiên điều phối thêm dòng "đã thay bởi 08/11".
