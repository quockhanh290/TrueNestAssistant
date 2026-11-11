# SEC3a — Trần chi phí AI (đặc tả, vòng 0, Opus, 10/11/2026)

Nguồn quyết định: chủ dự án 10/11 (mục 2, 3, 4 của đợt bảo mật). Bản đồ bề mặt:
`.coord/security/surface-map-2026-11-10.md` (bảng 1 và bảng 4). Test chấp nhận: thư mục này (R21: người
code không sửa, đổi tên, bỏ qua hay xfail test nào ở đây).

## 0. Đo trước — mọi chỗ gọi AI (main ca4141a)

Grep `api.anthropic.com` trong mã sản phẩm: đúng 5 tệp, 5 hàm gửi request (không còn nhà cung cấp AI nào khác;
`translate.py` còn đường dịch miễn phí mymemory/lingva — không phải AI trả tiền, ngoài phạm vi).

| # | Hàm gửi request | Ai gây ra (gọi từ đâu) | Biết người dùng ở chỗ gọi? | Đường lùi khi không có AI | Ghi chi phí hiện nay | Trần hiện nay |
|---|---|---|---|---|---|---|
| 1 | `listing_ai.py:65` `_call_model` | MG dán/forward/ảnh (`feat_intake.py:1548` prefetch, `:2093`), web `POST /api/listings/parse` (`webapp/server.py:409` → `api_clients_deals.py:33`, KHÔNG truyền broker), Cần xem (`review_queue.py:326,591`), bổ sung tin (`db/listing_supplements.py:136`) | Không: hàm chỉ nhận `text`; `feat_intake` (cấm sửa) gọi qua `asyncio.to_thread` / `create_task` từ handler | `read_listing` dùng `parser.parse_listing` (`listing_ai.py:472`) | Chỉ log (`:112`) | Không |
| 2 | `desc_ai.py:41` `call_model` | `db/rawdesc.py:859` `draft_from_source(listing, door=…)` | Có listing → chủ căn | `kind` ≠ ok → không tự điền mô tả | Bảng riêng của rawdesc (`_record_call`), tính từ usage | `DESC_AI_DAILY_CAP` 300/ngày toàn hệ thống (`rawdesc.py:855,868`) |
| 3 | `reply_ai.py:52` `call_model` | `db/listing_supplements.py:290-300` | Có broker_id | luật đọc câu trả lời ngắn | `reply_ai_calls` (`db/reply_ai_budget.py`) | 30/MG + 1500 toàn hệ thống (`REPLY_AI_*`) |
| 4 | `demand_ai.py:84` `read_demand` | Khách thuê nhắn bot khách (`feat_renter.py:393-396`) | Có `uid` ở `feat_renter` | `_fallback` = `renter_rules.read_request` | Không | 5/khách/24 giờ (`renter_rules.py:205`), thông báo `ai_limit` mỗi lần |
| 5 | `translate.py:211` `_anthropic` (qua `_call_provider`, thử tối đa 3 lần khi 429/5xx) | MG gửi căn (`db/send_rules.py:350` → `schedule_listing_translation`, luồng nền `threading.Thread`), sửa tin (`webapp/api.py:911`, `db/listing_rules.py:950`), tạo bài (`db/post_build.py:66`), `feat_write.py:51`, trang `/s/` công khai (`listing_for_public_render(schedule_missing=True)`) | Không ở hàm; `translate_listing` có listing → chủ căn; luồng nền mất ngữ cảnh | trả `None` → không lưu bản dịch, trang hiện bản gốc/cũ | Chỉ ước tính `estimate_anthropic_cost` vào log | Không |

Đơn giá trong mã hiện nay: `claude-haiku-5-5` 0,10 US$/triệu token vào, 0,50 US$/triệu token ra
(`listing_ai.py:36-37`, `reply_ai.py:93`). SEC3a giữ đúng số này trong bảng giá chung (không tự đổi giá).

## 1. Kiến trúc (ràng buộc để không đụng nhánh khác)

- Toàn bộ luật trần nằm trong **một tệp mới `ai_budget.py`** (gốc repo) + bảng DB mới tự tạo kiểu
  `CREATE TABLE IF NOT EXISTS` trong chính tệp đó (như `db/reply_ai_budget.py`).
- Câu báo người dùng/admin nằm trong **tệp câu chữ mới `ai_budget_text.py`**.
- 5 mô-đun AI chỉ thêm lời gọi tối thiểu: `reserve` ngay trước request, `settle` sau request.
- KHÔNG sửa `utils.py`, `tg_rate_limit.py`, `feat_intake.py`, `db/spam.py`.
- Được sửa (tối thiểu): 5 mô-đun AI, `bot.py` (đặt người gọi), `feat_renter.py`, `renter_rules.py`,
  `webapp/server.py` (đặt người gọi + truyền broker cho `/parse`), `webapp/api_clients_deals.py`, `db/rawdesc.py`,
  `db/settings.py` (khoá mới, bỏ `DESC_AI_DAILY_CAP`).

## 2. Giao diện `ai_budget.py` (test gọi đúng các tên này)

- `PRICES: dict[model -> (usd_in_per_million, usd_out_per_million)]`, có `"claude-haiku-5-5": (0.10, 0.50)`.
- `cost_usd(model, input_tokens, output_tokens) -> float` = in×giá_vào/1e6 + out×giá_ra/1e6. Model lạ → dùng
  giá cao nhất trong `PRICES` (thà tính dư) và log cảnh báo. Token thiếu/không phải số → 0.
- `acting_as(telegram_id, role, lang=None)` — context manager (đặt `contextvars.ContextVar`); `role` ∈
  `{"broker", "renter"}`. `current_actor()` trả `(telegram_id, role, lang)` hoặc `None`.
  ContextVar tự theo `asyncio.create_task` và `asyncio.to_thread`, nên đặt ở handler là đủ cho `feat_intake`.
- `reserve(module, *, actor=None) -> ticket | None`. `actor=(telegram_id, role)` ghi đè ngữ cảnh.
  `None` = bị chặn: KHÔNG được gửi request. Ticket ≠ None = đã ghi một dòng sổ (đếm 1 lượt) TRƯỚC khi gửi.
- `settle(ticket, model, input_tokens, output_tokens, ok=True) -> float` — cập nhật chi phí của dòng đó,
  trả chi phí; không bao giờ ném lỗi; `ticket=None` → không làm gì, trả 0.
- `blocked_reason(actor=None) -> None | "user" | "system"` — chỉ đọc, không đặt chỗ (cho `rawdesc`).
- `calls_today(telegram_id=None, role=None, module=None) -> int` (None = không lọc theo cột đó),
  `spent_today_usd() -> float` — theo ngày Việt Nam của `_now()`.
- Điểm nối cho test (chỉ dùng trong tệp này): `_now()` = đồng hồ duy nhất (epoch giây, mặc định `time.time()`);
  `_db()` = chỗ duy nhất mở kết nối SQLite (theo `config.DB_PATH`); `_spawn(fn, *args)` = chỗ duy nhất khởi
  luồng; `_deliver(role, chat_id, text) -> bool` = chỗ duy nhất gửi Telegram (role broker → bot môi giới,
  role renter → bot khách thuê; gọi Bot API đồng bộ, timeout ngắn, lỗi trả False, không lộ token).

Tên `module` ghi sổ: `"listing_ai"`, `"desc_ai"`, `"reply_ai"`, `"demand_ai"`, `"translate"`.

## 3. Hành vi

### 3.1 Trần theo tài khoản (quyết định 2)
- Đếm theo (telegram_id, role) trong một ngày Việt Nam (00:00–24:00 UTC+7), **cộng mọi mô-đun**.
- Môi giới: tối đa `AI_BROKER_DAILY_CAP` (mặc định **100**). Khách thuê: `AI_RENTER_DAILY_CAP` (mặc định **10**).
  Lượt thứ 100 được đi; lượt 101 bị chặn (khách: lượt 10 đi, 11 chặn).
- Một lượt = một request HTTP gửi đi (dịch thử lại 429/5xx là lượt mới; đọc từ cache không tính, không chặn).
- Request lỗi mạng/HTTP vẫn tính lượt (đã gửi); chi phí 0 nếu không có usage.
- **Miễn trần cá nhân:** `db.gate.is_unlimited(id)` hoặc `id == config.ADMIN_TELEGRAM_ID` (Kevin 9119079238 nằm
  trong `UNLIMITED_TELEGRAM_IDS`). Chi phí của họ vẫn ghi sổ và vẫn cộng vào tổng hệ thống.
- Không có người gọi (`current_actor()` None, ví dụ luồng khôi phục khi khởi động): không áp trần cá nhân, chỉ
  trần tổng; dòng sổ có actor NULL. Hai chỗ gắn với căn tự lấy chủ căn khi không có người gọi:
  `translate.translate_listing` và `db.rawdesc.draft_from_source` (role broker).

### 3.2 Trần toàn hệ thống (quyết định 3)
- Khoá cài đặt `AI_DAILY_BUDGET_USD` (float, mặc định **5.0**, nhóm system, admin đổi qua trang cài đặt như các
  khoá khác). Khi `spent_today_usd() >= ngân sách` → mọi `reserve` trả None, TRỪ người miễn trần (Kevin + ADMIN vẫn gọi được AI sau khi chạm trần
  tổng; chi phí của họ vẫn ghi sổ và vẫn cộng vào tổng — chủ dự án quyết 10/11, Q1). Request đang bay lúc chạm trần được phép làm vượt nhẹ.
- Cảnh báo admin khi tổng **vượt qua 80%** ngân sách lần đầu trong ngày (kiểm sau mỗi `settle`): đúng 1 tin/ngày.
- Chạm trần tổng: nhắn admin **ngay** ở lần chặn đầu tiên, đúng 1 tin/ngày (câu `admin_cap`).
- Đổi ngân sách lên cao hơn mức đã tiêu → `reserve` mở lại ngay trong ngày.

### 3.3 Ghi chi phí
- MỌI request của 5 mô-đun ghi một dòng sổ `ai_calls` (actor_id, role, module, model, called_at, input_tokens,
  output_tokens, cost_usd, ok, vn_day). Chi phí = `cost_usd(model, usage.input_tokens, usage.output_tokens)` lấy
  từ phản hồi API. Sổ cũ (`reply_ai_calls`, sổ của rawdesc) vẫn ghi như cũ.

### 3.4 Chạm trần (quyết định 4)
- Bị chặn → mô-đun trả đúng giá trị "không có AI" của nó, đi đường lùi có sẵn: listing_ai → parser; demand_ai →
  `_fallback`; reply_ai → None (luật); desc_ai → `draft_from_source` trả `{"ok": False, "kind": "cap"}` mà không
  gọi `desc_ai`; translate → None (không lưu bản dịch, lần sau thử lại).
- Kết quả bị chặn KHÔNG được lưu vào cache của `listing_ai` (để ngày mai cùng chữ vẫn được AI đọc).
- Mở lại lúc 00:00 giờ Việt Nam (không phải 24 giờ trượt, không phải 00:00 UTC).
- Báo người dùng **một câu, một lần mỗi ngày VN** cho mỗi người bị chặn (vì trần riêng hay trần tổng):
  `_deliver(role, telegram_id, ai_budget_text.text(<key>, lang))`, key `broker_cap` / `renter_cap`. Lang: từ
  `acting_as(lang=…)`; thiếu thì broker "vi", renter "en". Người miễn trần không bao giờ bị chặn nên không nhận câu này. Người gọi NULL không nhận gì.
- Dấu "đã báo hôm nay" ghi vào DB (bảng `ai_budget_notices`, khoá (kind, target_id, vn_day)) trước khi gửi, để
  nhiều luồng cùng lúc chỉ gửi 1 tin. Gửi qua `_spawn` (không chặn luồng chính).

### 3.5 Thay trần cũ
- `db/rawdesc.py`: bỏ kiểm `DESC_AI_DAILY_CAP`; khoá này bị gỡ khỏi `settings.REGISTRY`.
- Bot khách thuê: bỏ `renter_rules.ai_allowed` (5/24 giờ) và câu `ai_limit` hiện mỗi lần; `feat_renter` gọi
  `demand_ai` trong `ai_budget.acting_as(uid, "renter", lang=lang)`; trần mới 10/ngày VN.
- `REPLY_AI_DAILY_CAP` / `REPLY_AI_GLOBAL_DAILY_CAP` giữ nguyên (trần riêng của tính năng, chặt hơn) — Q3.

### 3.6 Đặt người gọi
- `bot.py`: một handler `TypeHandler(Update, …)` nhóm -1 đặt `acting_as(effective_user.id, "broker")` cho mọi
  update của bot môi giới (cùng chỗ `record_last_seen`).
- `webapp/server.py`: mọi route đã xác thực chạy trong `acting_as(user_id, "broker"|"renter")`;
  route `POST /api/listings/parse` truyền `r.broker` vào `parse_text_api`.
- `translate.schedule_listing_translation`: luồng nền chạy trong bản sao ngữ cảnh của người gọi
  (`contextvars.copy_context().run`), không có người gọi thì theo 3.1 (chủ căn).

### 3.7 An toàn
- Lỗi ở sổ (DB hỏng/khoá) không bao giờ ném ra ngoài `ai_budget`:
  - lỗi lúc `reserve` → coi như bị chặn (đóng, không gửi request), log cảnh báo — luồng chính đi parser (Q2);
  - lỗi lúc `settle` → kết quả AI vẫn được trả về bình thường.
  - lỗi lúc gửi tin báo → bỏ qua.
- Song song: `reserve` đếm và chèn trong một giao dịch `BEGIN IMMEDIATE`; 30 luồng cùng lúc không làm tổng lượt
  của một người vượt trần quá 1.

## 4. Câu chữ (chủ dự án DUYỆT NGUYÊN 10/11) (`ai_budget_text.py`, `text(key, lang, **slots)`; 5 ngôn ngữ vi/en/ru/zh/ko cho
`broker_cap`, `renter_cap`; `admin_warn`, `admin_cap` chỉ vi; ngôn ngữ lạ → en)

Bot môi giới không dùng anh/chị/bạn (luật xưng hô `tests/acceptance/pronoun`, `scripts/dev/pron_check.py`); bot khách
xưng "mình" như `renter_text.py`, nhưng tệp mới không nằm trong `RENTER_FILES` của pron_check nên câu vi cũng
không dùng "bạn".

| key | en | vi |
|---|---|---|
| broker_cap | Today's AI reading limit is used up. Until 0:00 (Vietnam time) posts are read by the standard reader; please check the fields on the card. | Hôm nay đã dùng hết lượt AI đọc tin. Tới 0:00 em đọc bằng bộ đọc tiêu chuẩn, nhờ kiểm lại các ô trên thẻ căn nhé. |
| renter_cap | Today's smart reading limit is used up. Until 0:00 (Vietnam time) I use the standard reader. | Hôm nay đã hết lượt đọc thông minh. Tới 0:00 mình dùng bộ đọc tiêu chuẩn. |
| admin_warn | — | Chi phí AI hôm nay đã tới {spent} US$ / {budget} US$ (80%). |
| admin_cap | — | Chi phí AI hôm nay đã chạm trần {budget} US$: AI tắt cho mọi người tới 0:00, bot dùng bộ đọc luật. Đổi trần ở Cài đặt › Hệ thống. |

ru/zh/ko: người code dịch từ bản en; soát dịch ngược trước khi nộp (luật tiếng Anh làm chuẩn 4/11).

## 5. Test cũ mâu thuẫn với đặc tả (lượt code cập nhật theo đặc tả, như SEC1)
- `tests/acceptance/rawdesc/test_rawdesc_autofill.py::test_daily_cap_stops_calls` (khoá `DESC_AI_DAILY_CAP`).
- `tests/acceptance/rawdesc/test_rawdesc_decided_0811.py` dòng 150–189 (trần 300).
- `tests/acceptance/descfix2/test_descfix2_route.py:59`, `tests/acceptance/rawdesc4/test_rawdesc4_route.py:59`
  dùng `DESC_AI_DAILY_CAP=0` để tắt AI → đổi sang ngân sách 0 hoặc `DESC_AI=0`.
- `tests/acceptance/clientbot/test_cb1.py::test_ai_allowance_is_5_calls_per_request_and_the_customer_is_told`
  (5 lượt + `ai_limit`) → 10 lượt + `renter_cap` qua `_deliver`.

## 6. Quyết định chủ dự án 10/11 (đã chốt)
- Q1: Kevin + ADMIN KHÔNG bị trần tổng chặn; chi phí vẫn ghi sổ và cộng vào tổng (test `test_exempt_accounts_pass_the_system_cap`).
- Q2: sổ lỗi lúc đặt chỗ → đóng, không gọi AI, đi parser (test `test_ledger_failure_at_reserve_blocks_quietly`).
- Q3: giữ trần riêng reply_ai 30/MG + 1500 toàn hệ thống, cộng thêm trần chung (test `test_reply_ai_own_caps_stay`).
- Q4: lượt dịch do khách ẩn danh mở `/s/` kích ra tính cho chủ căn (test
  `test_translate_listing_without_a_caller_counts_for_the_owner`, `test_public_page_translation_counts_for_the_owner`).
- Q5: đơn giá Haiku 5.5 0,10 / 0,50 US$ mỗi triệu token (prompt ≤100K) — đã đối chiếu bảng giá Anthropic, đúng.
- Được móc `bot.py` + `webapp/server.py` tối thiểu (mục 3.6).
