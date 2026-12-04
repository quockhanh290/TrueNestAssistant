# Công tắc «Tính phí hoa hồng» — khảo sát + đề xuất (04/12/2026)

Câu Khanh hỏi: *có tắt được chế độ tính phí giới thiệu khách (30% hoa hồng) không, và bật/tắt bằng một
công tắc trong tài khoản quản trị của Kevin?*

Lượt này chỉ khảo sát, không sửa code. Đọc trên main `cb2ffce4`. Ba nhãn: **[đã xác minh]** = đọc code thật,
**[thiếu bằng chứng]** = chỉ thấy qua tìm chuỗi, **[chưa kiểm]** = chưa ai xem.

---

## 1. Trả lời ngắn

**Công tắc đã có sẵn, và đang TẮT theo mặc định.** [đã xác minh]

- Tên: «Thu phí khách TrueNest» (`TRUENEST_FEE_ENABLED`), nằm trong nhóm **Tiền** của màn Quản trị mini app
  (`/v3/admin/money`), nút Bật/Tắt, có hỏi lại trước khi đổi (`webapp/static/v3/pages-admin3.js:342`).
- Chỉ admin đổi được: máy chủ kiểm `config.is_admin` (`db/settings.py:432`, `webapp/api_admin.py:147`),
  người khác nhận lỗi 403.
- Có nhật ký: mỗi lần đổi ghi một dòng vào bảng `settings_audit` (ai, lúc nào, cũ → mới, đổi từ web hay
  bot) (`db/settings.py:437-442`), xem ở màn **Nhật ký thay đổi** `/admin/log`.
- Bot và web dùng chung một giá trị trong DB; mỗi tiến trình nhớ tạm 2 giây, nên đổi ở web thì bot thấy
  sau tối đa ~2 giây, không cần khởi động lại (`db/settings.py:25`).
- Kevin là admin nếu `ADMIN_TELEGRAM_ID` trong tệp cấu hình máy chủ bằng id của Kevin. Số 9119079238 không
  viết cứng trong code chạy. **[chưa kiểm]** giá trị thật trên staging/prod (không mở `.env`).
- **[chưa kiểm]** công tắc đang bật hay tắt trên staging/prod: DB có thể đã ghi đè mặc định. Xem ở
  `/v3/admin/money` hoặc `/admin/log`.

Vậy câu hỏi đúng không phải «làm công tắc mới» mà là: **công tắc hiện có tắt được những gì, và còn sót gì.**

## 2. Đường đi của phí hôm nay

Hình dung như một dây chuyền 4 khâu: **ghi deal → sinh khoản phí → nhắc / chặn khi nợ → trả bill → duyệt.**

| Khâu | Ở đâu | Có nghe công tắc không? |
|---|---|---|
| Mức phí 30%, thời hạn 90 ngày | `db/settings.py:77` (`TRUENEST_FEE_RATE` 0,30), `:80` (90 ngày) | — |
| Mức phí cũ 20% | `core/config.py:76` `PLATFORM_FEE_RATE` — chỉ còn ghi vào `deal_audit` (`db/deals.py:66`). Nhánh pháp lý `e0e37d49` đưa về 0,30 cho khớp, chưa lên main | Không, và không quyết định phí thật |
| Sinh khoản phí | `db/deals.py:156 create_deal` → `db/deal_source.py:100 fee_terms`. Phí **đóng băng lúc ghi deal**: `fee_vnd = hoa hồng × 30%` | **Có** — `db/deal_source.py:62-68`: dùng thử → «pilot», công tắc tắt → «switch_off» (phí 0), bật → «charged» |
| Định nghĩa «còn nợ» | `db/gate.py:230 fee_owed_for_deal`: hoa hồng > 0, `fee_vnd` > 0, chưa trả, không được miễn | **Không** — đọc số phí đã đóng băng |
| Quá hạn | `db/deals.py:589 overdue_fees`: chưa trả quá 7 ngày sau ngày chốt | Không |
| Nhắc nợ | `account/ops_signals_money.py:67` (mốc 7 và 30 ngày), `:186` nhắc, `:169` báo «tin mới bị giữ» | Không |
| Chặn vì nợ (4 nhóm, ~12 chỗ gọi) | (a) đăng tin mới → giữ nháp `listings/write_core.py:79-92`, `db/debtgate.py`; (b) đăng lại căn đã thuê/hết hạn `db/listing_rules.py:1101`; (c) bot nhập tin `intake/feat_intake.py:5179`, web trả 402 `webapp/api.py:1045`; (d) không gửi khách TrueNest `db/broker_terms.py:81-93` | Không |
| Bill | Mini app `POST /api/pay/bill` (`webapp/server.py:1191`) → AI xét `account/bill_vision.py` → bot ops nút Duyệt/Từ chối (`account/admin_billing.py:53`) → `mark_deal_paid` | Không |
| Lệnh `/approve` | Là duyệt **Premium**, không phải duyệt bill (`account/feat_premium.py:262`) | — |

Còn một công tắc thứ hai chạm vào phí: **Chế độ dùng thử** (`PILOT_MODE`, `db/settings.py:89`; lệnh bot
`/pilotmode`). Bật thì mọi môi giới dùng như Premium **và** deal khách TrueNest không mất phí (chỉ ghi «phí lẽ
ra phải trả» cho admin xem). [đã xác minh `db/deal_source.py:66`, `:77-80`]

**Hệ quả quan trọng:** tắt công tắc hôm nay chỉ dừng **khâu sinh khoản phí mới**. Một deal đã sinh phí khi
công tắc còn bật vẫn là nợ: vẫn bị nhắc, vẫn bị giữ nháp, vẫn không nhận khách TrueNest cho tới khi trả.
[đã xác minh qua `fee_owed_for_deal` không đọc công tắc]. **[chưa kiểm]** hiện có bao nhiêu deal `charged`
chưa trả trên staging/prod — nếu bằng 0 thì chỗ hở này chưa gây hại thật.

## 3. Câu chữ về phí

| Nhóm | Số chỗ (đếm thô) | Theo công tắc? |
|---|---|---|
| Câu nằm trên **mọi thẻ gói**: «Phí khách TrueNest (30% hoa hồng) áp dụng cho mọi gói» (`db/broker_terms.py:131-135`, gọi ở `db/brokers.py:547`) | 1 nguồn, hiện ở mọi thẻ gói | **Không** — vẫn hiện khi tắt |
| Trang Điều khoản phí trong mini app (`db/broker_terms.py:149`, `webapp/static/v3/pages-terms.js`) | ~6 | **Không** |
| Bot hỏi «Ghi giao dịch luôn để TrueNest tính phí nhé?» (`broker_clients/feat_viewings.py:1346`) | 1 | **Có** — chỗ duy nhất đọc `fee_charging_now` |
| Màn Hoa hồng / deal / trả phí v3 (`pages-deals.js` ~47 dòng, `pages-forms-more.js` ~13, `pages-pay.js` 4, `pages-hub.js` dòng «Phí cần thanh toán») | ~65 | Gián tiếp: phần lớn chỉ hiện khi có khoản phí > 0 [thiếu bằng chứng — chưa đọc từng dòng] |
| Bot: `feat_deals.py` (~29), `feat_payment.py` (5), `feat_premium.py` (9), `fee_bill.py` | ~45 | Gián tiếp như trên [thiếu bằng chứng] |
| v2 (sắp bỏ) | ~85 | Không xét |
| Landing, trang khách `/s/` | 0 chỗ nói phí môi giới | — |
| Điều khoản pháp lý (bản nháp, `ui/mock-landing-2026-11-29/v8/build_legal.py:171`) | có câu «Giai đoạn thử nghiệm: TrueNest chưa thu khoản phí này.» | Viết tay, **không** đọc công tắc |

Không có chuỗi giao diện nào viết cứng «30%»: số lấy từ cài đặt `TRUENEST_FEE_RATE`. [thiếu bằng chứng — tìm
chuỗi, chưa đọc hết v3]

**Điều khoản có mâu thuẫn không?** Khi công tắc **tắt** thì không: điều khoản nói «phí 30% … giai đoạn thử
nghiệm chưa thu» — đúng với code. Mâu thuẫn xuất hiện ở **chiều bật**: bật lên mà câu «chưa thu» vẫn còn trên
trang điều khoản, còn thẻ gói thì luôn nói «áp dụng cho mọi gói» kể cả khi đang tắt. Nói cách khác: điều khoản
đúng khi tắt, thẻ gói đúng khi bật; không câu nào tự đổi theo công tắc.

## 4. Đề xuất: không làm công tắc mới, vá 3 chỗ hở của công tắc cũ

Ý định thiết kế hiện tại (DEAL30, ghi chú «Áp dụng cho deal ghi từ bây giờ») là **công tắc nhìn về phía
trước**: chỉ quyết deal mới có mất phí không. Ba chỗ hở là tàn dư, không ai thiết kế:

**H1. Nợ cũ khi tắt.** Cần Khanh chốt (Q1 bên dưới).

**H2. Câu chữ không theo công tắc.** Cho 3 nguồn đọc `fee_charging_now()`:
- thẻ gói (`plan_note_vi`): khi tắt hiện câu khác hoặc ẩn;
- trang Điều khoản phí trong mini app: thêm dòng trạng thái «Hiện TrueNest chưa thu phí này» khi tắt;
- câu «Giai đoạn thử nghiệm» trên trang điều khoản công khai: sinh từ công tắc, hoặc đổi thành câu đúng
  cả hai chiều (Q3).
Câu mới gửi môi giới phải được Khanh duyệt nguyên văn.

**H3. Bật lên không báo ai.** Bật là bắt đầu thu tiền của môi giới — nên có báo trước (Q4).

Các ý Khanh hỏi, trả lời từng ý:

| Ý | Đề xuất |
|---|---|
| Tắt thì gì ngừng | Ngừng sinh phí mới (đã có). Thêm: ẩn câu hứa phí (H2). Nhắc nợ / chặn vì nợ theo Q1 |
| Nợ đã có | Theo Q1 |
| Câu chữ đổi/ẩn | 3 nguồn ở H2; màn nợ/bill tự ẩn khi không có nợ |
| Quyền ở máy chủ, chỉ admin | **Đã có** (`settings.set` kiểm admin, API trả 403, `?demo=1` bị chặn) |
| Nhật ký ai bật/tắt | **Đã có** (`settings_audit` + `/admin/log`) |
| Bot và web đồng nhất | **Đã có** ở tầng dữ liệu (một bảng, trễ ≤ 2 giây). Bot ops chưa có lệnh bật/tắt; đi qua `/admin` mở mini app → nhóm Tiền → nút (2 chạm), đúng luật «bot ops một cửa» |
| Chạm tới công tắc | Bot ops `/admin` → nhóm Tiền → Bật/Tắt, có hỏi lại |

**Ước lượng sửa** (nếu Khanh chọn theo đề xuất):
- H2: `db/broker_terms.py`, `db/brokers.py` (có thể không cần), `webapp/static/v3/pages-terms.js`,
  nguồn trang điều khoản công khai (`build_legal.py` hoặc template sinh ra) → **3–4 tệp**.
- H1 phương án B: `db/broker_terms.py fee_overdue` (điểm đọc nợ duy nhất của FEEBLOCK) + `db/deals.py
  overdue_fees` + `account/ops_signals_money.py` → **2–3 tệp**.
- H3: một tín hiệu/tin báo khi công tắc đổi sang bật → **1–2 tệp**.
- Tổng **6–9 tệp sản phẩm + 2 tệp test chấp nhận**. Không đụng `bot.py`, `server.py`, `consent_gate.py`.

## 5. Cổng kiểm đề xuất (test chấp nhận, Opus viết, Codex không tự viết)

Đã có sẵn: `tests/acceptance/deal30/test_deal30_fee.py` (tắt → phí 0, lý do `switch_off`),
`tests/acceptance/admincfg/test_admincfg_api.py` (không phải admin → 403). Thêm:

1. **Tắt → không câu nào hứa phí**: thẻ gói, trang điều khoản phí, payload `/api/terms`, câu bot hỏi ghi deal
   đều không chứa tỉ lệ phí; bật lại → hiện đủ.
2. **Nợ cũ khi tắt** đúng phương án Q1: một deal `charged` chưa trả quá 7 ngày → đăng tin, đăng lại, nhận khách
   TrueNest, nhắc nợ cư xử đúng quyết định (4 khâu, mỗi khâu một ca).
3. **Bật lại không truy thu**: deal ghi lúc tắt vẫn phí 0 sau khi bật.
4. **Hai tiến trình**: đổi qua API web, đọc qua đường bot sau 2,5 giây thấy giá trị mới.
5. **Nhật ký**: admin bật rồi tắt → 2 dòng `settings_audit` đúng người, đúng cũ/mới; người thường gọi → 403, 0
   dòng mới.
6. Đột biến: bỏ dòng đọc công tắc ở `fee_charging_now` / ở chỗ đọc nợ → ít nhất một test đỏ.

## 6. Quyết định Khanh cần chốt

**Q1. Tắt công tắc thì khoản nợ đã có xử lý sao?**
- A. Nợ vẫn là nợ: vẫn nhắc, vẫn chặn (như hôm nay).
- **B (đề xuất). Treo:** khi tắt, không nhắc và không chặn vì nợ; khoản nợ vẫn hiện trong màn Hoa hồng và vẫn
  trả được; bật lại thì nhắc/chặn chạy tiếp. Lý do: «tắt tính phí» với môi giới nghĩa là không bị phạt vì phí;
  không xoá nợ nên đổi ý được, không mất dấu tiền.
- C. Miễn hẳn: tắt là xoá nợ (ghi nhật ký). Không lùi được — không đề xuất.
- Trước khi chọn: đo số deal `charged` chưa trả trên prod/staging (chỉ đọc). Bằng 0 thì Q1 chỉ là luật cho tương lai.

**Q2. Giữ hai công tắc hay gộp?** «Thu phí khách TrueNest» và «Chế độ dùng thử» đều làm phí về 0.
- **A (đề xuất). Giữ hai**, ghi rõ trong màn Quản trị: dùng thử = mở Premium cho mọi người + ghi «phí lẽ ra phải
  trả»; công tắc phí = chỉ quyết thu hay không. Không phải sửa code.
- B. Gộp làm một — mất số «phí lẽ ra phải trả» lúc dùng thử.

**Q3. Câu «Giai đoạn thử nghiệm: TrueNest chưa thu khoản phí này» trên trang điều khoản công khai?**
- **A (đề xuất).** Đổi thành câu đúng cả hai chiều, ví dụ ý: «TrueNest chỉ thu phí này từ ngày đã báo trước cho
  môi giới qua bot; ngày bắt đầu được ghi trong mini app.» Câu chính xác Khanh duyệt.
- B. Trang tự sinh câu theo công tắc (trang là tĩnh, phải dựng lại mỗi lần đổi — rườm).

**Q4. Bật công tắc có báo môi giới không?**
- **A (đề xuất).** Có: bật thì bot gửi mọi môi giới đã đồng ý điều khoản một tin báo «từ ngày … deal từ khách
  TrueNest tính phí X%» (câu Khanh duyệt); chỉ deal ghi sau lúc bật mới mất phí (đúng như code hiện nay).
- B. Không báo, chỉ đổi chữ trong app.

**Q5. Câu thẻ gói khi tắt:** ẩn hẳn (đề xuất), hay đổi thành «Hiện TrueNest chưa thu phí khách TrueNest»?

## 7. Chưa kiểm

- Giá trị công tắc và `ADMIN_TELEGRAM_ID` thật trên staging/prod.
- Số deal `charged` chưa trả.
- Từng dòng câu chữ ~65 chỗ v3 và ~45 chỗ bot có thật sự ẩn khi không có nợ.
- Trang điều khoản trên nhánh pháp lý (`claude/legal-privacy-terms-dccae8`) và màn đồng ý mới đang sửa ở phiên
  khác — đề xuất H2/Q3 phải khớp với bản đó khi gộp.

---

## 8. Đã làm (04/12/2026, Khanh chốt Q1–Q5 theo đề xuất)

Đặc tả `docs/design/feetoggle-spec-2026-12-04.md`; câu chữ C1–C5 ĐÃ DUYỆT
(`docs/research/fee-toggle-copy-2026-12-04.md`). C1 (điều khoản công khai) do phiên pháp lý dán.

**Hành vi mới** [đã xác minh bằng test]:
- Công tắc tắt: không giữ nháp, không chặn đăng lại, vẫn nhận khách TrueNest, không nhắc nợ, ops không báo nợ
  quá hạn. Nợ vẫn hiện (dòng «Phí cần thanh toán», màn Hoa hồng, `/v3/pay`) và vẫn tải bill được. Trang
  `/v3/pay` bỏ mệnh đề «tin mới vẫn được giữ ở nháp» khi tắt; ô «Bill chưa được duyệt» vẫn hiện, chỉ bỏ cụm
  «Tin vẫn giữ ở nháp,».
- Thẻ gói ẩn câu phí khi không thu phí (tắt, hoặc đang dùng thử).
- Trang Điều khoản phí có dòng trạng thái C2.
- Bật (tắt → bật, qua nút hoặc «về mặc định»): mỗi môi giới đã đồng ý điều khoản nhận một tin C3 kèm nút «Xem
  điều khoản phí», theo giờ yên lặng. Bật lúc đang bật, hoặc tắt: không gửi gì.
- Màn Quản trị: dòng giải thích và câu hỏi lại C4.

**Hàm/dòng bị chạm — để nhánh pháp lý (CONSENTGATE) ghép tay:**
- `webapp/api.py` — chỉ `get_pay`: dòng import `fee_enforced` (~2204) + khoá `"enforced"` trong dict trả về (~2225).
- `webapp/static/v3/pages-terms.js` — đúng **một dòng** thêm sau `var h = head(...)` (~52), đọc
  `data.fee_status`.
- `db/broker_terms.py` — dict `FEETOGGLE_TEXT` (sau `REFUSAL_TEXT_TERMS`), `fee_overdue` (3 dòng đầu hàm),
  `plan_note_vi`, hàm mới `fee_on_text`, `terms_payload` (thêm khoá `fee_status`).
- `db/settings.py` — import `FEETOGGLE_TEXT`, 2 dòng `help_` trong REGISTRY, hàm mới `_queue_fee_on_notices`,
  `set` (2 dòng), `reset` (gửi tin khi về mặc định mà mặc định là bật).
- Khác: `db/deal_source.py` (`fee_enforced`, `fee_started_at`), `listings/write_core.py` (cửa đăng tin),
  `db/listing_rules.py` (`debt_refusal`), `account/ops_signals_money.py` (`fee_overdue`),
  `broker_clients/feat_match.py` (`broker_text` nhận nút), `webapp/broker_text.py` + `i18n-en.js` (sinh lại),
  `webapp/static/v3/pages-pay.js`, `webapp/static/v3/pages-admin3.js`.

**Test:**
- `tests/acceptance/feetoggle/` 29 test: trước khi có code 21 đỏ đúng lý do, 8 khoá hành vi có sẵn; sau khi có code 29 xanh.
- 13 tệp test cũ (opsact r2, DEBTGATE, FEEBLOCK, cb2b, fee_overdue_tie) có tiền đề lỗi thời: dựng nợ khi công
  tắc để mặc định tắt. Đo: bản nền 810 xanh; sau sửa code 168 đỏ; cùng code với công tắc bật qua env 810 xanh.
  Sửa tiền đề: bật công tắc trong harness/fixture (+25 dòng, 0 assert đổi, 1 conftest mới
  `tests/acceptance/feeblock/conftest.py`).
- Cổng: tầng nhanh + 20 tệp test về nợ + feetoggle + deal30 + admincfg = **2.212 xanh, 0 đỏ, 5 bỏ qua**.
- Đột biến: M1, M3, M4, M6, M9 bị bắt (2 test đỏ mỗi cái). M13 sống: đột biến tương đương, vì `settings.set`
  thoát sớm khi giá trị không đổi.

**Chưa làm / chưa kiểm:**
- Chưa chụp 390px, chưa thử Telegram thật (trang Điều khoản phí, `/v3/pay`, màn Quản trị).
- Bật chỉ bằng env (không qua nút) thì `fee_started_at` là `None`, và dòng C2 sẽ hiện ngày 01/01/1970.
  Thực tế công tắc đổi qua màn Quản trị nên luôn có dòng nhật ký.
- Ô tích T-CHK1 có «30%» viết cứng (xem bảng câu chữ). Không sửa.
- Hai sửa nhỏ của phiên này sau Codex (Codex hết hạn mức): ô bill bị từ chối ở `/v3/pay`, và bỏ `__import__`
  trong `get_pay`.
