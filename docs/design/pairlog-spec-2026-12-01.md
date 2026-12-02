# PAIRLOG — nhật ký từng cặp khách ↔ môi giới (đặc tả 01/12/2026)

Quyết định của chủ dự án (01/12/2026): ghi đủ mọi bước tương tác giữa từng khách của bot khách
(một dòng `renter_requests`) với từng môi giới, vào **một bảng sự kiện chỉ thêm**. Bảng này là nguồn
của màn «Dòng thời gian» trong trang quản trị, chỉ admin xem: chọn một cặp khách–môi giới, hoặc
một môi giới, một khách, một căn.

Test chấp nhận: `tests/acceptance/pairlog/` (viết trước khi có code, phải đỏ trên main 536daeb9).
Các chỗ ghi **ĐỀ XUẤT** là việc chủ dự án cần quyết; test chỉ ghim phần không phụ thuộc các chỗ đó.

## 1. Hiện trạng (đã đo trên 536daeb9)

Không có bảng nào giữ lịch sử của một cặp. Các bảng hiện có hoặc ghi đè trạng thái, hoặc thiếu khoá
môi giới:

| Bước | Hàm ghi (tệp) | Bảng | Khoá có sẵn | Có giữ lịch sử? |
|---|---|---|---|---|
| Khách chọn căn (trang đề xuất) | `save_shortlist` (renter/renter_offers.py) | renter_shortlist | request, broker, listing | Không: bỏ chọn là DELETE |
| Khách chọn căn trong kho | `ask` (renter/renter_stock.py) | renter_shortlist | request, broker, listing | Không |
| Khách bỏ chọn | `save_shortlist`, `_skip` (renter/renter_listing_watch.py) | renter_shortlist DELETE; intent → cancelled | request, broker, listing | Không |
| Khách gửi giờ rảnh / mời môi giới | `save_schedule` (renter/renter_schedule.py) | renter_contact_intents INSERT hoặc UPDATE về pending | request, broker | Không: gửi lại ghi đè `notified_at` |
| Mở lại sau khi khách huỷ | `save_schedule` nhánh `reopen_count+1`; `reopen_closed_by`, `reinvite_cancelled` | renter_contact_intents | request, broker | Chỉ còn bộ đếm `reopen_count` |
| Môi giới xác nhận + mở số | `confirm` (renter/renter_schedule.py) | intent → booked, `viewing_id`, `slot_at`, `client_id`, `contact_released_at` | request, broker, viewing | Không: trạng thái bị ghi đè |
| Môi giới từ chối | `decline` (renter/renter_schedule.py) | intent → declined | request, broker | Không |
| Môi giới đổi giờ | `reschedule_viewing`, `confirm_viewing` → `_renter_viewing_changed` (listings/write_core.py) | intent.slot_at | viewing → request, broker | Không: giờ cũ mất |
| Huỷ buổi xem (khách hoặc môi giới) | `close_viewing` → `_renter_viewing_changed` (listings/write_core.py); khách huỷ qua route `/api/renter/schedule/{id}/cancel` | intent → cancelled, `cancelled_by`; thu hồi số | viewing → request, broker | Không |
| Lời mời hết hạn 48 giờ | `expire_stale_invites` (renter/renter_schedule.py) | intent → expired | request, broker | Không |
| Lời mời đóng vì căn đã có người đặt / kết thúc | `_close_other_stock_invitations` (renter_schedule.py), `end_pending_invites`, `settle` (db/renter_ended.py) | intent → closed | request, broker | Không |
| Nhắc môi giới 12 giờ | db/renter.py khoảng dòng 766 | intent.reminded_at | request, broker | Không |
| Khách đánh giá căn sau xem | `record` (renter/renter_debrief.py) | renter_debrief, khoá (viewing, listing), UPDATE tại chỗ | request, broker, listing, viewing | Không: câu cuối đè câu trước |
| Khách chấm sao môi giới | `record_stars` (renter/broker_review.py) | renter_broker_review, khoá viewing | request, broker, viewing | Lần đầu thắng; nhãn có thể bị sửa |
| Khách trả lời «đã cọc / đang thương lượng / không thuê» | `record_answer` (renter/renter_deal_check.py) | renter_deal_checks, ON CONFLICT DO UPDATE | request, listing (broker suy từ căn) | Không: đổi câu là ghi đè |
| Chiếu sang S9B | `append_deal_check`, `record` (renter/renter_followup.py) | renter_home_states, **chỉ thêm** | request, listing | Có |
| Khách bấm «chọn môi giới» trên trang đề xuất | `record_page_event` kind `choose_broker` (db/renter.py) | renter_page_events | page_token, listing | Có, nhưng không có broker |
| Bấm Gọi/Zalo trên trang `/s/` | `log_click` (db/broker_contacts.py) | share_contact_clicks | token, broker, client | Có, nhưng là luồng khách của môi giới, không phải `renter_requests` |
| Môi giới tạo / huỷ deal | `create_deal`, `cancel_deal` (db/deals.py) + `_audit` | deals, deal_audit | broker, client, listing | Có (deal_audit) nhưng không có request |
| Căn đổi trạng thái | `set_listing_status` (db/listings.py), `change_listing_status` (db/listing_rules.py), tạo deal | tg_events | listing | Có, nhưng không biết khách nào liên quan |

Không có kênh nhắn tin khách ↔ môi giới qua bot, nên không có sự kiện «tin nhắn».

## 2. Bảng `pair_events`

```sql
CREATE TABLE IF NOT EXISTS pair_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id  TEXT    NOT NULL,          -- renter_requests.id
    broker_id   INTEGER NOT NULL,
    listing_id  TEXT,                      -- tg_listings.id, NULL khi sự kiện thuộc cả cặp
    viewing_id  TEXT,                      -- viewings.id, NULL khi chưa có buổi xem
    kind        TEXT    NOT NULL,          -- một giá trị trong danh sách mục 3
    actor       TEXT    NOT NULL CHECK(actor IN ('renter','broker','admin','system')),
    detail      TEXT    NOT NULL DEFAULT '{}',   -- JSON, xem luật riêng tư mục 4
    source      TEXT    NOT NULL DEFAULT 'live' CHECK(source IN ('live','backfill')),
    dedup_key   TEXT,                      -- chỉ dòng backfill ("bf:...") có; NULL với dòng live
    created_at  REAL    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_pair_events_pair    ON pair_events(request_id, broker_id, created_at);
CREATE INDEX IF NOT EXISTS ix_pair_events_broker  ON pair_events(broker_id, created_at);
CREATE INDEX IF NOT EXISTS ix_pair_events_listing ON pair_events(listing_id, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS ux_pair_events_dedup ON pair_events(dedup_key) WHERE dedup_key IS NOT NULL;
CREATE TRIGGER IF NOT EXISTS pair_events_no_update BEFORE UPDATE ON pair_events
    BEGIN SELECT RAISE(ABORT, 'pair_events is append-only'); END;
CREATE TRIGGER IF NOT EXISTS pair_events_no_delete BEFORE DELETE ON pair_events
    BEGIN SELECT RAISE(ABORT, 'pair_events is append-only'); END;
```

- **Chỉ thêm.** Hai trigger trên chặn UPDATE và DELETE ở tầng SQLite, không chỉ dựa vào kỷ luật code.
  Test kiểm cả trigger lẫn việc các dòng cũ không đổi sau cả chuỗi thao tác.
- Bảng tạo trong `db/pair_events.py` (`migrate(path=None)`), được gọi từ `renter.migrate` để mọi đường
  đã gọi `renter.migrate` đều có bảng.
- Thời gian lấy từ `db.core._now` (đồng hồ test thay được), không dùng `datetime.now()`.

## 3. Danh sách `kind` (cố định)

Mỗi bước của người dùng sinh **đúng một** sự kiện cho cặp đó. Ngoại lệ duy nhất: môi giới xác nhận
sinh hai sự kiện liền nhau `viewing_confirmed` rồi `contact_opened`.

| kind | actor | listing_id | viewing_id | detail (khoá được phép) | Điểm ghi | Nhãn admin (gợi ý) |
|---|---|---|---|---|---|---|
| `home_picked` | renter | có | — | `{"via": "offers"\|"stock"}` | save_shortlist, renter_stock.ask, reinvite_cancelled | Khách chọn căn |
| `home_unpicked` | renter | có | — | `{}` | save_shortlist (bỏ chọn), _skip | Khách bỏ chọn căn |
| `broker_chosen` | renter | có/không | — | `{}` | record_page_event kind choose_broker (broker suy từ căn) | Khách chọn môi giới |
| `times_sent` | renter | — | — | `{"slot_count": n, "listing_count": n, "channel": "phone"\|"zalo"\|...}` | save_schedule, intent mới | Khách gửi giờ rảnh |
| `times_updated` | renter | — | — | như trên | save_schedule, intent đang pending | Khách gửi lại giờ rảnh |
| `invite_reopened` | renter (system khi do huỷ đặt của môi giới khác) | — | — | `{"from_status": "cancelled"\|"closed", "reopen_count": n}` | save_schedule nhánh mở lại, reopen_closed_by | Mở lại lời mời |
| `invite_reminded` | system | — | — | `{}` | nhắc 12 giờ | Nhắc môi giới trả lời |
| `invite_expired` | system | — | — | `{"after_hours": 48}` | expire_stale_invites | Lời mời hết hạn |
| `invite_closed` | system | — | — | `{"reason": "home_taken"\|"request_ended"\|"settled"}` | _close_other_stock_invitations, end_pending_invites, settle | Lời mời đóng |
| `viewing_confirmed` | broker | — | có | `{"slot_at": ts}` | renter_schedule.confirm | Môi giới xác nhận lịch xem |
| `contact_opened` | system | — | có | `{"to": "both"}` — KHÔNG có số | renter_schedule.confirm (cùng giao dịch) | Đã mở số cho hai bên |
| `viewing_declined` | broker | — | — | `{}` | renter_schedule.decline | Môi giới từ chối |
| `viewing_rescheduled` | broker | — | có | `{"from_slot_at": ts, "to_slot_at": ts}` | _renter_viewing_changed khi giờ đổi | Môi giới đổi giờ xem |
| `viewing_cancelled` | renter hoặc broker | — | có | `{"before_visit": bool, "contact_revoked": bool}` | _renter_viewing_changed(cancelled=True) | Huỷ buổi xem |
| `viewing_closed` | broker hoặc system | — | có | `{"outcome": "done"\|"no_show"\|"unknown"}` | close_viewing với outcome khác cancelled; deal_outcome.record_happened (câu trả lời đầu tiên: true=done, false=no_show); record_listing_outcome khi chưa có câu trả lời (kết quả căn ngầm hiểu buổi xem đã diễn ra = done); close_unknown_result (system, "unknown"). Chỉ ghi khi kết quả khác dòng viewing_closed cuối của buổi xem (đổi done→no_show→done ghi đủ 3 dòng; lặp lại hoặc hai đường báo cùng kết quả chỉ ghi một dòng). Backfill: deal_viewing_state.happened, viewings ghi chú "Không rõ kết quả" | Buổi xem kết thúc (unknown: "Buổi xem kết thúc: không rõ kết quả") |
| `home_outcome` | broker | có | có | `{"outcome": "closed"\|"closing"\|"considering"\|"dropped"}` | deal_outcome.record_listing_outcome (chỉ ghi khi khác dòng home_outcome cuối của cùng buổi xem + căn); backfill từ deal_outcomes | Môi giới báo kết quả căn (kèm kết quả: đã chốt / sắp chốt / khách đang cân nhắc / khách bỏ) |
| `home_rated` | renter | có | có | `{"verdict": ..., "tags": [...]}` — KHÔNG có lý do/ghi chú tự do | renter_debrief.record | Khách đánh giá căn |
| `broker_rated` | renter | — | có | `{"stars": 1..5 hoặc null, "tags": [...]}` | broker_review.record_stars | Khách chấm sao môi giới |
| `followup_answered` | renter | có | có/không | `{"kind": ..., "value": ...}` | renter_followup.record (không gồm phần chiếu của deal check) | Khách trả lời hỏi thăm |
| `deal_check_answered` | renter | có | — | `{"answer": "deposited"\|"negotiating"\|"not_renting"}` | renter_deal_check.record_answer (chỉ khi câu đổi) | Khách báo tình trạng thuê |
| `deal_created` | broker | có/không | — | `{"deal_id": ..., "listing_rented": bool}` — KHÔNG có tiền hoa hồng | deals.create_deal khi client_id khớp intent | Môi giới tạo deal |
| `deal_cancelled` | broker | có/không | — | `{"deal_id": ...}` | deals.cancel_deal | Môi giới huỷ deal |
| `listing_status_changed` | broker hoặc system | có | — | `{"from": ..., "to": ...}` | mọi chỗ INSERT tg_events, cho mỗi cặp có căn đó trong shortlist / buổi xem | Căn đổi trạng thái |

Luật gắn khoá:
- `listing_status_changed` ghi cho **mỗi cặp** (request, broker chủ căn) mà căn đó từng nằm trong
  renter_shortlist hoặc trong một buổi xem của cặp, kể cả khi dòng shortlist đã bị xoá. Căn đổi do tạo
  deal (`source="deal"`) không ghi `listing_status_changed` riêng; nó nằm trong `deal_created.detail.listing_rented`.
- `deal_created` tìm request bằng `renter_contact_intents (broker_id, client_id)`; deal không khớp khách
  nào của bot khách thì không ghi.
- `renter_followup.append_deal_check` là phần chiếu của cùng một câu trả lời: không ghi sự kiện thứ hai.
- `home_picked` là một sự kiện cho **mỗi căn** được chọn (một lần chạm chọn ba căn = ba sự kiện, mỗi cái
  một `listing_id`). Chọn lại căn đã có trong shortlist không ghi gì.

ĐỀ XUẤT 1 — `contact_clicked` (bấm Gọi/Zalo): bảng `share_contact_clicks` thuộc trang `/s/` của khách
riêng của môi giới, không gắn `renter_requests`. Đề xuất chưa đưa vào danh sách; nếu sau này trang khách
của bot khách có nút gọi thì thêm kind `contact_clicked` (actor renter, detail `{"channel": ...}`).

ĐỀ XUẤT 2 — Sự kiện của admin (actor `admin`): hiện chưa có thao tác admin nào chạm cặp; giữ giá trị
`admin` trong ràng buộc để dùng khi có (ví dụ admin đóng một lời mời thay môi giới).

## 4. Riêng tư

- `detail` không bao giờ chứa số điện thoại, tên khách, nội dung khách gõ (ghi chú, lý do tự do), địa chỉ
  liên hệ, số tiền hoa hồng. Chỉ chứa mã lựa chọn cố định, giờ, số đếm, mã định danh nội bộ.
- Việc mở số chỉ ghi là một sự kiện `contact_opened`; số nằm ở bảng gốc như hiện nay.
- ĐỀ XUẤT 3 — Khách xoá hồ sơ (`renter/renter_profile.py` đang DELETE intent và page_events): bảng sự kiện
  chỉ thêm nên **không xoá**; vì detail không có dữ liệu cá nhân, dòng còn lại chỉ là mã yêu cầu + mã môi giới
  + loại sự kiện. Nếu chủ dự án muốn xoá hẳn khi khách yêu cầu thì cần một đường xoá riêng của admin (tắt trigger
  trong một giao dịch có ghi lại), không làm trong luồng thường.

## 5. Ghi sự kiện

```python
# db/pair_events.py
KINDS = (...)       # đúng danh sách mục 3
ACTORS = ("renter", "broker", "admin", "system")

def record(conn=None, *, request_id, broker_id, kind, actor, listing_id=None, viewing_id=None,
           detail=None, now=None, path=None) -> bool
def _write(conn, row) -> None      # INSERT duy nhất vào pair_events
def migrate(path=None) -> None
```

- Nơi gọi luôn gọi qua tên mô-đun: `from db import pair_events` rồi `pair_events.record(...)`
  (không `from db.pair_events import record`), để thay được trong test.
- Có `conn` thì ghi trong cùng giao dịch với thao tác chính (thao tác lỗi và rollback thì sự kiện cũng mất).
- `record` **không bao giờ ném lỗi**: mọi lỗi (gồm lỗi của `_write`) bị bắt, ghi log mức WARNING trở lên qua
  logger tên `db.pair_events`, trả `False`. Thao tác chính vẫn thành công.
- `kind` hoặc `actor` ngoài danh sách: không ghi, ghi log, trả `False`.
- `detail` được lọc theo danh sách khoá ở mục 3 trước khi ghi.

## 6. Điền ngược dữ liệu cũ

```python
def backfill(path=None) -> int     # số dòng đã thêm
```

- Ghi qua `_write`, `source='backfill'`, `dedup_key = "bf:<bảng>:<khoá dòng gốc>:<kind>"`; chỉ mục UNIQUE
  trên `dedup_key` + `INSERT OR IGNORE` làm cho chạy lại không nhân đôi.
- Bỏ qua mọi cặp (request, broker) **đã có ít nhất một dòng `source='live'`**: cặp đó đã được ghi thật từ đầu
  (hoặc từ lúc bật), điền thêm sẽ trùng.
- Nguồn và giới hạn:

| Nguồn | Sinh ra | Giới hạn |
|---|---|---|
| renter_shortlist | `home_picked` tại `created_at` | Căn đã bỏ chọn hoặc bị xoá khi đặt lịch thì mất hẳn |
| renter_contact_intents.created_at | `times_sent` | Các lần gửi lại giờ mất |
| renter_contact_intents.contact_released_at | `contact_opened` | — |
| renter_contact_intents.status (trạng thái cuối) | một trong `viewing_confirmed` (booked), `viewing_declined`, `viewing_cancelled` (actor theo `cancelled_by`), `invite_expired`, `invite_closed`, tại `updated_at` | **Chỉ trạng thái cuối.** Chuỗi xác nhận → đổi giờ → huỷ → mở lại chỉ còn bước cuối; `updated_at` là giờ của lần ghi cuối, không chắc là giờ của bước đó |
| renter_contact_intents.reopen_count > 0 | một `invite_reopened` | Không biết giờ thật; ghi tại `updated_at`, `detail.reopen_count` |
| viewings (scheduled_at khác slot ban đầu) | không điền | Giờ cũ trước khi đổi đã mất |
| renter_debrief | `home_rated` tại `updated_at` | Chỉ câu cuối |
| renter_broker_review | `broker_rated` tại `created_at` | Nhãn sửa sau đó mất |
| renter_home_states | `followup_answered`, và `deal_check_answered` từ các dòng chiếu deal check | Đầy đủ (bảng này vốn chỉ thêm), từ khi có S9B |
| renter_deal_checks | `deal_check_answered` chỉ khi renter_home_states không có dòng tương ứng | Chỉ câu cuối |
| deals (client_id khớp intent) | `deal_created`; `deal_cancelled` từ deal_audit | Deal không gắn client thì không nối được với khách |
| tg_events (căn của cặp, sau `created_at` của intent) | `listing_status_changed` | Chỉ căn còn nối được qua shortlist hoặc viewings |
| renter_page_events choose_broker | `broker_chosen` | Cần nối page_token → request; căn không còn thì không biết môi giới |

ĐỀ XUẤT 4 — Chạy backfill một lần lúc deploy (trong migrate có cờ đã chạy trong `settings`) hay bằng lệnh tay
`python -m db.pair_events backfill`. Đề xuất: lệnh tay, chạy trên bản thử trước, đếm số dòng mỗi kind rồi mới chạy
bản thật.

## 7. Đọc

```python
def timeline(request_id=None, broker_id=None, listing_id=None, limit=200, path=None) -> list[dict]
```

- Phải có ít nhất một bộ lọc; không có thì `ValueError`. Các bộ lọc cộng dồn bằng AND (chọn cặp = request + broker).
- Thứ tự tăng dần theo `(created_at, id)`. `limit` cắt từ cuối (lấy `limit` sự kiện mới nhất, vẫn trả theo thứ tự
  tăng dần); trần 1000.
- Mỗi mục: `id, request_id, broker_id, listing_id, viewing_id, kind, actor, source, created_at, detail` (dict đã giải
  JSON), `label_vi` (câu tiếng Việt cho admin, không rỗng, không chứa số điện thoại), `actor_vi`
  (Khách / Môi giới / Quản trị / Hệ thống).

## 8. Endpoint quản trị

`GET /api/admin/timeline?request_id=&broker_id=&listing_id=&limit=`

- Hàm `get_timeline_api(broker_id, q, signed=True)` trong `webapp/api_admin.py`, khuôn như `get_reviews_api`:
  không có initData ký thật → 401; ký thật nhưng không phải `config.is_admin` → 403 với `_NOT_ADMIN`; không bộ lọc
  nào hoặc `broker_id`/`limit` không phải số → 400 `{"error": "bad_field"}`.
- 200: `{"items": timeline(...)}`.
- Màn «Dòng thời gian» (v3, trang Quản trị) là việc sau, cần mẫu ảnh 390px được duyệt; đặc tả này chỉ phủ dữ liệu
  và API.

## 9. Test chấp nhận (tests/acceptance/pairlog/)

Mọi test đi qua hàm/route sản phẩm thật, không chèn dòng vào `pair_events` bằng SQL. Mỗi test < 30 giây.

- Từng bước sinh đúng sự kiện, đúng kind, actor, khoá: chọn căn; gửi giờ; xác nhận (+ mở số); đổi giờ; khách huỷ
  trước giờ xem; mở lại; hết hạn; đánh giá căn; chấm sao; đã cọc rồi không thuê (hai sự kiện); tạo deal; căn sang
  đã thuê sau buổi xem.
- Cả chuỗi: thứ tự kind của một cặp đúng như thao tác.
- Chỉ thêm: trigger có; dòng cũ không đổi sau các bước sau; UPDATE/DELETE bị SQLite từ chối.
- `_write` hỏng: thao tác chính vẫn thành công, có dòng log.
- Backfill: tạo được dòng `source='backfill'` khi lúc chạy thật không ghi; chạy hai lần không nhân đôi; không điền cho
  cặp đã có dòng live.
- `timeline` theo cặp không lẫn môi giới khác; có `label_vi`.
- Endpoint: admin 200, môi giới thường 403, không ký 401.
- Không có số điện thoại (của khách hay môi giới) trong `detail` hay `label_vi` của bất kỳ sự kiện nào.

Lệnh: `python -m pytest tests/acceptance/pairlog --timeout=120 -q`
