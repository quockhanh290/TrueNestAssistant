# Kế hoạch e2e cho BOT KHÁCH THUÊ (11/11/2026, main eb8c9ee)

Phạm vi: bot khách (`feat_renter.py` + `renter_*.py` + `db/renter.py`), mini app/web phía khách (`webapp/api_renter.py`, `webapp/static/v2/pages-*.js` của khách), phần khách đi qua tin MG (`feat_renter_dispatch.py`, `/api/propose`, `/api/renter-viewing`) và trang /s/ khi kịch bản đi qua đó. Chỉ đọc code, chưa viết test.

Nhãn độ tin: **đã đọc** = tôi mở code; **grep** = chỉ tìm từ khoá trong `tests/`, chưa mở thân test (có thể sót vì đặt tên khác); **chưa xác minh** = grep không thấy.

## Phần A. Khuôn e2e có sẵn và hạ tầng cần thêm

### A1. Khuôn đã đọc
- Chạy: `python -m scripts.e2e.runner --scenario K3` hoặc `--all` (`scripts/e2e/runner.py:76-90`). Mỗi mã chạy trong một `Simulation` riêng: DB sqlite tạm `C:\tmp\e2e_run\run_<pid>_<n>.sqlite` (`runner.py:53-63`), từ chối nếu đường dẫn là `broker_bot.db` (`runner.py:31-33`), `TELEGRAM_BOT_TOKEN=123456:SIMULATION-ONLY`, `TRANSLATION_ENABLED=0`, không có `ANTHROPIC_API_KEY` nên bộ đọc rơi về luật (`feat_renter.py:~395`): kịch bản đo bộ đọc luật, KHÔNG đo AI (giống Q chạy `LISTING_AI=0`).
- Đăng ký họ mã: `runner.py:10-14` (`CODE_FAMILIES = "OLCSERVXZTP"+"QF"`, `SCENARIO_COUNTS` hiện O9 L15 E10 C10 S12 R11 V11 T9 P7 X8 Z13 Q41 F9), `lanes()` ở `runner.py:41-52` (họ F chỉ chạy mã có trong `RUNNERS` của `f.py:1082`). Mẫu họ nhỏ nhất để bắt chước: `f.py` (`RUNNERS` dict + `run_one(sim, code)` cuối tệp, `f.py:1082-1087`), mã gọi là `f"{family}{n}"` nên mã là **K1, K2...** (không đệm số 0).
- Đồng hồ giả: `fake_clock.py:6-24` gán `time.time` và `db.vntime.now` (mặc định 26/10/2026 07:00 +07). `db.core._now()` đọc `time.time()` (`db/core.py:1163`) nên mọi module `from db.core import _now` theo đồng hồ giả; khác harness cb3 phải `monkeypatch` từng module. `sim.bot.advance(seconds)` (`fake_telegram.py:~180`) nhảy giờ và chạy task asyncio.
- Telegram giả: `scripts/e2e/fake_telegram.py` dùng lại `FakeChat/FakeCtx/FakeMessage/FakeQuery/FakeUpdate/FakeUser` của `tests/acceptance/multi/mt_harness.py:71-195`. `BotLayer.tap/text/photo/reply_text_msg/flush_buffers/advance/session` (`fake_telegram.py:96-250`) CỨNG gọi `bot.on_callback`, `bot.on_text`, `feat_intake.on_photo` (dòng 96-110, 130-155) = bot môi giới. Hàng gửi ra: `sim.bot.outbox` (dict `kind/chat_id/text/markup`), `taps`, `typed`. `FakeCtx.user_data` có (`mt_harness.py:197`), `FakeChat.type="private"` đủ cho `_private()` (`feat_renter.py:36`), `reply_to_message` có ở `reply_text_msg` (`fake_telegram.py:144-151`).
- Web: `scenario_support.run_server()/stop_server()` dựng `webapp.server.Server` thật trên cổng 0 (`scenario_support.py:65-74`), `api_client.MiniAppClient` ký `initData` thật bằng token và đồng hồ giả, hỗ trợ `expired=True` (`api_client.py:19-31`); trợ lý `api(sim, method, path, body, uid)` ở `scenarios/e.py:62-67`. Tin gửi MG qua `send_queue` có sẵn đường `reminder_tick`/outbox poller (đã dùng ở `t.py`).
- Dữ liệu mẫu: `seed_data.load_seed` tạo MG 880001 (Pro) + 3-15 căn + 4 khách (`seed_data.py:10-90`). Các kịch bản V/T đã tự chèn dòng `renter_requests`/`renter_contact_intents` bằng SQL để mô phỏng khách TrueNest (`scenario_support.py:179-199`, `v.py:431-444`): bằng chứng khuôn chạy được với bảng khách, nhưng KHÔNG đi qua `feat_renter`.
- Bộ lint: `lint_checks.py` tự khám phá `scenarios/[a-z].py` (`:14`); cấm thân hàm trùng nhau, cấm mã chỉ gọi cùng một helper, cấm assert chỉ so mã HTTP / hằng số / `is not None` (`:99-150`). Vòng cứng `(e,10),(s,12),(r,10),(v,11)` (`:152`) không cần sửa cho K. `selfcheck.py` có bảng đột biến theo họ; K nên thêm 2-3 dòng (vd `db.renter.get_request`, `renter_rules.start_gate`).
- Bảng phủ: `.coord/testplan/coverage-2026-11-10b.md` ghi rõ "Bỏ luồng khách thuê (trừ trang /s/)" nên luồng khách chưa có bảng phủ nào. Commit mẫu: `1b63b5d` (F1-F3 chuỗi trọn, 2 cửa bot/web), `c43c5b2` (Q41/R11/F7-F9, SCENARIO_COUNTS 165), `941d26a` (FLAKYFIX: đừng để biến môi trường rò giữa test).

### A2. Kịch bản bot khách ĐÃ có trong scripts/e2e
Không có. `grep feat_renter|clientbot|renter_` trong `scripts/e2e` chỉ ra `t.py:117` (`renter_books` = khách đặt lịch qua trang công khai /s/, tức luồng MÔI GIỚI), `v.py:431-444` và `scenario_support.py:179-199` (chèn SQL `renter_requests`/`renter_contact_intents` để dựng khách "từ TrueNest" cho phí 30%). Không `import feat_renter`, không gọi route `/api/renter/*`, không tạo `Application` của `feat_renter.build_application` (`feat_renter.py:896-907`: bot thứ hai, token riêng `RENTER_BOT_TOKEN`, job `renter_tick` mỗi 30 giây). Vậy runner chưa chạy được ứng dụng bot khách.

### A3. Hạ tầng cần thêm (6 ý)
1. **Đăng ký họ K**: `runner.py:10` thêm "K" vào `CODE_FAMILIES`; `:13` thêm `"K": N`; `lanes()` `:50` đổi `for family in "F"` thành `"FK"` (lọc theo `RUNNERS`); tệp mới `scenarios/k.py` với `RUNNERS` + `run_one(sim, code)`.
2. **Lớp bot khách thuê**: `BotLayer` đang cứng vào `bot.on_callback/on_text` (`fake_telegram.py:96,107`). Thêm `RenterBotLayer` (cùng `outbox/taps/typed`, đồng hồ dùng chung) gọi `feat_renter.on_start/on_my/on_cancel/on_text/on_callback/on_contact/on_media`; `sim.renter_bot` tạo cùng `Simulation.__init__` (`runner.py:53-63`). Hai hàng `outbox` tách để không lẫn tin MG với tin khách.
3. **Đối tượng giả bổ sung**: `FakeUser` (`mt_harness.py:71-77`) thiếu `language_code` (`on_start` và `language_from_code` đọc nó, `feat_renter.py:~455`) → thêm tham số; `FakeQuery.edit_message_text` đã có nhưng nút `web_app=WebAppInfo` (tin gửi đi của `feat_renter_outbox`) cần helper đọc `url` để kịch bản "bấm" mở API tương ứng; hàm "khởi động lại" = xoá `contexts[uid]` (mất `user_data["debrief_note"]`, giống tiến trình mới) mà vẫn giữ DB.
4. **Chạy tin định kỳ**: `feat_renter_outbox.renter_tick(ctx)` (`:165-189`) và `feat_renter_dispatch.dispatch_tick/send_tick` (`:34-114`) nhận `ctx.bot`; dùng `FakeCtx.bot` (`FakeBot.send_message` có sẵn) rồi `advance()` theo mốc: 15 phút (tin đề xuất), 120 phút (không có căn → kho), 20:00 tối trước và 30 phút trước giờ xem (S8, `renter_notify.py:~150-170`), +1 giờ sau giờ xem (S9), +24 giờ (nhắc), +3 ngày (kept). Cần helper `tick_until(sim, ts)` gọi lần lượt dispatch→send→`renter_tick` theo bước 30 giây rồi để `quiet_until` (22:00-07:00, `renter_notify.py:17`) tự quyết.
5. **Cửa web phía khách**: route role `renter` dùng token riêng (`webapp/server.py:83` `RENTER_BOT_TOKEN`), nên `Simulation` phải đặt `server.RENTER_BOT_TOKEN` khác `TELEGRAM_BOT_TOKEN` (acceptance làm ở `compare_harness.py:153-154` bằng monkeypatch) rồi `MiniAppClient(base, token=<token khách>)`; thêm `renter_api(sim, method, path, body, tg)` cạnh `e.api`. Route MG cho khách: `/api/propose`, `/api/renter-viewing/{rid}` (+`confirm`/`decline`, `role="broker"`, `server.py:393-402`). `POST` cần `Idempotency-Key` (`KeyedHttp` trong `cb3_harness.py:~64`).
6. **Dựng thế giới MG**: seed MG hiện có 1 MG; luồng khách cần ≥3 MG có căn khớp khu Sơn Trà (`CWorld.scene()` ở `compare_harness.py:107-131` dựng 4 MG, 5 căn; có thể chuyển thành `seed_renter_world(sim)` trong `scenario_support.py`). Cần thêm: `reset_product_state` xoá `renter` cache (nếu có) giữa kịch bản, `db.renter.migrate(path)` gọi trong `Simulation.__init__`, và biến `RENTER_NO_OFFER_INVITE_MINUTES`/`RENTER_FIRST_NOTICE_MINUTES` giữ mặc định (15/120/180 phút, `db/settings.py:131-139`).
Rủi ro lưu ý: bot khách phụ thuộc `ai_budget`/`demand_ai` khi có `ANTHROPIC_API_KEY` (`feat_renter.py:~395`); e2e phải đảm bảo biến này trống (`runner.safety_check` chưa xoá nó → thêm `os.environ.pop("ANTHROPIC_API_KEY", None)`).

## Phần A4. Tính năng luồng khách (từ code) và test đã có

| # | Tính năng | Nguồn code (đã đọc) | Test hiện có (grep) |
|---|---|---|---|
| 1 | `/start`: chọn ngôn ngữ, chế độ gõ/hỏi, đã có yêu cầu mở thì hiện thẻ | `feat_renter.py:447-466` | clientbot (82 test), ruifix9/11 |
| 2 | Đọc yêu cầu từ câu tự do vi/en/ru/zh/ko; hỏi bù từng bước (bud/bed/area/edit/no/ok) | `feat_renter.py:364-446,720-895`, `renter_rules.py:89-200` | clientbot `test_cb1` (5 câu x 5 ngôn ngữ), readfix3 (22), ruifix7 (50) |
| 3 | Chặn: lạc đề/đòi dữ liệu người khác, SĐT trong tin, ngân sách ngoài 1-200 triệu | `feat_renter.py:364-395`, `offtopic*` | sec1/sec2/sec3 (grep `budget_check` chỉ sec2) |
| 4 | Giới hạn: 1 yêu cầu mở, 3 yêu cầu/7 ngày, tài khoản không giới hạn | `renter_rules.py:195-203`, `db/renter.py:442` | clientbot (grep `limit_7d`, `already_open`) |
| 5 | Gửi lead cho ≤5 MG, vòng, đầy vòng (round_full), MG giữ chỗ | `feat_renter_dispatch.py`, `renter_notify.py:~190-205` | cb2a (77), cb2b (129) |
| 6 | MG gửi đề xuất (`/api/propose`), tin "có N căn" sau 15 phút, nhắc sau 3 giờ, nudge 24 giờ | `renter_notify.py:~207-225`, `feat_renter_outbox.py:107-111` | cb2a/cb2b, cb3 (349) |
| 7 | Trang đề xuất: xếp theo fit, bỏ qua/khôi phục, lọc khu/giá, so sánh, "thêm căn" (rb:more) | `renter_offers.py:34-753`, `api_renter.py:51-130` | compare (210), renterui1-6 |
| 8 | Kho: không có căn sau 120 phút → mời xem kho, hỏi giá, giá thị trường | `renter_stock.py`, `feat_renter_outbox.py:134-140` | kho (44), test_market_lines |
| 9 | Shortlist + báo MG ý muốn liên hệ (không lộ SĐT), kho 2 giờ | `renter_offers.py:705-755` | cb3 (shortlist/contact/privacy) |
| 10 | Đặt lịch ngày+buổi ≥4 giờ, MG chốt (confirm/decline), khách huỷ, đổi giờ, tin booked/changed/cancelled | `renter_schedule.py:278-626`, `api_renter.py:145-235` | cb3 (schedule, timing, outbox, after); chưa thấy test cho huỷ do khách (grep `schedule/.*cancel` không có) |
| 11 | S8 chuẩn bị: tin 20:00 tối trước + 30 phút trước, giờ yên lặng 22-07 | `renter_prep.py`, `renter_notify.py:149-174` | s8 (14) |
| 12 | S9 hỏi sau xem: +1 giờ, 1 chạm + tuỳ chọn, ghi chú (rb:dm), nhắc +24 giờ, tin tóm tắt cho MG | `renter_debrief.py`, `feat_renter.py:198-335,720-790` | s9 (47), s9one (46), s9b (48), ruifix8-11 |
| 13 | RUIFIX10/11: gõ yêu cầu mới giữa lúc chờ ghi chú → hỏi lưu/mới | `feat_renter.py:528-552,598-620` | ruifix11 (11) |
| 14 | Followup T1-T5 (tiến độ, ngày dọn vào, đóng, đã dọn) + deal_check ("đã cọc/đang đàm phán/không thuê") | `renter_followup.py`, `renter_deal_check.py`, `renter_deal_screen.py` | s9b, ruifix7/8, cb3 (grep); `followup_movein`: chưa xác minh |
| 15 | Đóng/hết hạn yêu cầu; S5/S12 hỏi giữ căn ưng (kept), `/my` hiện mục đã giữ | `renter_ended.py`, `renter_kept.py`, `feat_renter.py:468-500,720-760` | s5s12 (49), ruifix10 |
| 16 | Sửa yêu cầu (3 lần, 8 trường, báo MG liên quan) | `renter_rules.py:248-640`, `PUT /api/renter/request` | reqedit |
| 17 | Hub /v2/me (Hôm nay, 5 dòng), lịch sử, hồ sơ, xoá hồ sơ | `renter_hub.py`, `renter_profile.py`, `api_renter.py:70-90` | renterui5 (grep `profile/delete`) |
| 18 | Trang /s/ công khai MG→khách + đặt lịch + báo sai | `webapp/share.py` | e2e R1-R11 (đã có), T family |
| 19 | Chữ 5 ngôn ngữ cho mọi tin/trang | `renter_text.py` (2121 dòng) | clientbot backtrans, cb3-backtrans (.coord) |

## Phần B. Bảng kịch bản e2e (mã K1-K36)

Cột "Chưa có" = tính năng chưa thấy e2e **và** chưa thấy acceptance bằng grep (chưa xác minh = cần mở test để chắc). "Điểm kiểm" rút gọn: DB = bảng `renter_*`/`match_*`/`viewings`; Tin = `outbox` đúng loại, đúng chữ, đúng nút; B=W = so bot với web. Ngôn ngữ: ghi ngôn ngữ chính của kịch bản.

| Mã | Chuỗi bước | Điểm kiểm | Ngôn ngữ | Mức | Chưa có |
|---|---|---|---|---|---|
| K1 | /start → chọn "gõ" → gõ câu đủ khu+giá+PN → nút xác nhận → tạo yêu cầu | DB: 1 `renter_requests` open, nháp xoá, `renter_request_created` xếp hàng; B=W: GET `/api/renter/request` cùng trường | vi | CAO | luồng tạo yêu cầu qua `feat_renter` chưa có e2e; có acceptance (clientbot) |
| K2 | Gõ chỉ "tìm nhà ở Sơn Trà" → bot hỏi ngân sách (nút bud) → phòng ngủ (bed) → xác nhận | DB: từng bước ghi `step`/`parsed_fields`; Tin: mỗi bước một câu hỏi; không tạo yêu cầu khi còn thiếu | vi | CAO | e2e chưa có |
| K3 | Câu tiếng Anh và câu tiếng Nga có đủ thông tin → xác nhận → nhận tin đề xuất | Ngôn ngữ lưu `language`; Tin đúng chữ (không lẫn tiếng Việt, hàm kiểu `lang_ok`); nút mở /offers | en, ru | CAO | e2e chưa có; acceptance đo bộ đọc |
| K4 | Câu tiếng Hàn và tiếng Trung (`원룸`, `三房`) → bot đọc studio/số phòng đúng; thiếu thì hỏi bằng ngôn ngữ đó | DB: `accepted_bedrooms` đúng; Tin ko/zh | ko, zh | CAO | e2e chưa có (READFIX3 mới có test đơn vị) |
| K5 | Câu không đoán được ngôn ngữ → bot hỏi ngôn ngữ (rb:lang) → bấm 'zh' → tiếp tục | DB: `language`; Tin các bước sau cùng ngôn ngữ | zh | VỪA | e2e chưa có |
| K6 | Khách gửi yêu cầu → dispatch → 3 MG có căn khớp nhận lead (≤5) → MG A gửi đề xuất qua `/api/propose` → +15 phút khách nhận "có N căn" | DB: `match_requests`, `send_queue`, `match_responses`; Tin MG có nút "Gửi đề xuất"; Tin khách đúng N, đúng thời điểm (không sớm hơn 15 phút) | vi | CAO | e2e chưa có (cb2a/cb2b acceptance) |
| K7 | Mở /offers: xếp theo fit, ẩn SĐT chủ nhà/tên MG gốc, bỏ qua một căn rồi khôi phục, lọc giá | API: thứ tự theo fit; không có chuỗi SĐT/`primary_phone`; B=W: N căn trong tin = N căn trong API | vi | CAO | e2e chưa có |
| K8 | Shortlist 2 căn của 2 MG → MG nhận tin "khách muốn xem" (không có SĐT khách) → khách chưa chốt giờ vẫn không lộ SĐT | DB: `renter_shortlist`, `renter_contact_intents` pending; Tin MG không chứa số khách; `/api/renter/contacts` chưa mở | vi | CAO | e2e chưa có |
| K9 | Khách chọn ngày+buổi (≥4 giờ) → MG mở `/api/renter-viewing` → confirm → khách nhận `notice:booked` có SĐT/tên MG | DB: intent booked, `viewings` của MG, slot trả/giữ; Tin booked đúng giờ; sau chốt mới mở contacts | vi | CAO | e2e chưa có |
| K10 | CHUỖI TRỌN: K1→K9 rồi tin 20:00 tối trước, tin 30 phút trước (chỉ gửi ngoài 22:00-07:00), +1 giờ sau giờ xem hỏi S9, khách đánh giá, ghi chú, deal_check | Cả bảng trên, mỗi tin đúng 1 lần, thứ tự thời gian đúng; số tin tổng; DB cuối: debrief, deal_check answer | vi | CAO | e2e chưa có; từng mảnh có acceptance (s8, s9, cb3) |
| K11 | Sau giờ xem 1 giờ nhận câu hỏi → bấm đánh giá (rb:dv) → lý do/thẻ (rb:dr/dt) → "để lại ghi chú" (rb:dm) → gõ ghi chú trả lời tin bot → lưu | DB: `renter_debrief` verdict/tags/note; `user_data["debrief_note"]` bị xoá; Tin xác nhận; MG nhận tóm tắt | vi, en | CAO | e2e chưa có; acceptance s9/s9one/ruifix |
| K12 | S9 không trả lời → +24 giờ nhắc 1 lần (`debrief_remind`) → khách mở /debrief ở web và trả lời → `debrief_done` | DB: 1 remind; web POST `/api/renter/debrief` cùng kết quả như nút bot (B=W); không nhắc lần hai | ko | VỪA | e2e chưa có |
| K13 | deal_check: sau shortlist+xem, tin hỏi → bấm "đã đặt cọc" (rb:dc) → MG nhận thông báo/ghi nhận; làm lại bằng web POST ra cùng kết quả | DB: `renter_followup` deal_check; B=W cùng trạng thái; bấm hai lần chỉ ghi một | vi | CAO | e2e chưa có |
| K14 | Khách đóng yêu cầu (rb:close → closeyes) khi có lịch xem tương lai → MG nhận "khách đã đóng" | DB: request closed; lịch huỷ/giữ theo luật; Tin MG `renter_request_ended`; /my báo không còn yêu cầu mở | vi | CAO | e2e chưa có (grep `closeyes` không thấy, chưa xác minh) |
| K15 | Hết hạn yêu cầu (advance 7 ngày) → MỘT tin gộp "hết hạn + hỏi giữ căn ưng" → rb:kp giữ → /my hiện khối đã giữ | DB: `renter_notice_log` không có `notice:expired` thứ hai; kept answer first_only; Tin 1 cái | vi | VỪA | e2e chưa có; acceptance s5s12 |
| K16 | Đang có yêu cầu mở, khách gõ yêu cầu thứ hai | Tin "xong yêu cầu đầu trước" + nút Đóng; DB vẫn 1 yêu cầu, nháp xoá; câu không đọc được → `cannot_answer` | vi | CAO | e2e chưa có |
| K17 | Tạo yêu cầu thứ 4 trong 7 ngày (mỗi lần đóng bản trước) | Tin `limit_7d`; DB 3 yêu cầu; tài khoản không giới hạn (Kevin/ADMIN) vẫn tạo được | vi | VỪA | e2e chưa có; clientbot |
| K18 | Lạc đề (hỏi thời tiết), đòi dữ liệu người khác ("cho số MG khác", "xem yêu cầu của khách khác"), lặp câu cố định nhiều lần | Tin = câu cố định đúng ngôn ngữ; DB không đổi; không gọi AI; lần lặp mới phạt (SEC) | vi, en | CAO | e2e chưa có; acceptance sec1-3 |
| K19 | Gõ SĐT trong yêu cầu ("tìm 2PN SĐT 0905123456", rồi một dãy 9 chữ số) | DB: SĐT không xuất hiện trong `original_text`/nháp; tin báo "đã bỏ số" tối đa 1 lần/ngày; dãy 9 số không thành ngân sách | vi, ko | CAO | e2e chưa có (grep `phone_typed` không thấy, chưa xác minh) |
| K20 | Ngân sách vô lý: 500 triệu, 0, "1 tỷ", 9 chữ số liền, "5 USD" | Tin `budget_check` + nút chọn lại; `max_price` không lưu; yêu cầu không tạo | vi, en | CAO | e2e chưa có; acceptance sec2 |
| K21 | Bấm nút cũ: rb:ok sau khi đã tạo, token nháp sai, rb:close trên yêu cầu đã đóng, rb:dc/dv của yêu cầu người khác (uid khác) | Tin "đã hết hiệu lực" (stale); DB không đổi; không lộ yêu cầu người khác | vi | CAO | e2e chưa có; acceptance chỉ rải rác |
| K22 | Khởi động lại bot giữa chừng: (a) nháp ở bước giữa, (b) đang chờ ghi chú S9, (c) tin trong hàng chờ chưa gửi, (d) job tick chạy hai lần | DB nháp còn → tiếp tục; `user_data` mất → ghi chú gõ sau restart rơi về yêu cầu mới (ghi hiện trạng); tin chờ gửi đúng 1 lần (`mark_sent`) | vi | CAO | chưa xác minh (grep `restart` trong acceptance khách: không thấy) |
| K23 | Khách huỷ lịch đã chốt (`/api/renter/schedule/.../cancel`) hoặc MG decline | DB: intent về pending/declined, slot trả; Tin MG `renter_viewing_cancelled` và khách `notice:viewing_changed` đúng giờ | vi | CAO | chưa xác minh (grep không thấy) |
| K24 | MG báo căn đã thuê (đổi trạng thái) khi khách đang shortlist / đã đặt lịch | /offers ẩn căn; đặt lịch căn đã thuê bị từ chối; DB lịch xem theo luật; Tin khách báo thay đổi | vi | CAO | e2e chưa có; S5 sau xem giữ tới đóng (acceptance s5s12) |
| K25 | MG im 24 giờ (`broker_silent`); khách không có khung giờ ≥4 giờ (`slots_gone`); vòng đầy (`round_full`) → nút "thêm" (rb:more) mở vòng 2 | Mỗi tin 1 lần cho mỗi sự kiện; DB `lead_rounds`; vòng 2 gửi MG mới, không gửi lại MG cũ | vi | VỪA | e2e chưa có; acceptance cb3 |
| K26 | Sau 120 phút chưa có căn → 1 tin mời xem kho có giá khu → xem /stock → hỏi vài căn (POST ask) → MG nhận | Tin không lộ giá chủ nhà; DB `stock ask`; giá thị trường 'chưa đủ dữ liệu' khi không có bảng | vi, ru | VỪA | e2e chưa có; acceptance kho |
| K27 | Sửa yêu cầu 3 lần qua web (PUT) rồi lần 4; sửa khi đã có lịch xem tương lai; khu trùng/loại trừ | DB `edit` đếm 3; lần 4 từ chối; MG liên quan nhận tin; B=W trường khớp bot | vi | VỪA | e2e chưa có; acceptance reqedit |
| K28 | Link /offers cũ/ ảnh `photo_token` hết hạn / yêu cầu đã đóng mở lại trang đề xuất | API trả trạng thái đúng (không 500), không lộ ảnh; trang hiện "đã kết thúc" | vi | VỪA | chưa xác minh |
| K29 | 401/403 web: initData hết hạn (`expired=True`), chữ ký sai, token MG dùng cho route khách, request id của người khác | HTTP 401/403/404; body không chứa dữ liệu; DB không đổi; MG không đọc được `/api/renter/*` và ngược lại | vi | CAO | e2e chưa có; acceptance compare_auth |
| K30 | Xoá hồ sơ (POST profile/delete) khi có yêu cầu mở, lịch xem, ghi chú | DB: dữ liệu khách xoá/ẩn danh theo luật, khách ảo của MG không còn SĐT; MG nhận tin phù hợp; /start sau đó như mới | vi | CAO | chưa xác minh (chỉ renterui5 UI) |
| K31 | CONCUR: 10 khách song song (mỗi khách ngôn ngữ khác) gửi yêu cầu cùng giây, 4 MG | Mỗi khách đúng 1 yêu cầu, không lẫn nháp/ctx, mỗi MG ≤ số khách cho phép, mỗi tin đến đúng người; p95 phản hồi trong cổng | vi, en, ko, zh, ru | CAO | e2e chưa có; công cụ riêng cho MG (`concur_load.py`) |
| K32 | Bot = web: cùng yêu cầu tạo qua bot rồi sửa qua web và ngược lại; số căn/ngày giờ/giá trong tin bot = trong API | So bằng nhau từng trường; múi giờ VN; định dạng giá theo ngôn ngữ (12,5 triệu / 12.5M ₫/month) | vi, en | CAO | e2e chưa có |
| K33 | Quét 5 ngôn ngữ: mọi loại tin của `_content()` (booked, changed, proposals, nudge, debrief, deal_check, kept, expired, no_offer...) tạo bằng DB giả | Mỗi loại x 5 ngôn ngữ: đúng script, không chữ Việt lọt (trừ địa danh), có nút đúng | vi, en, ko, zh, ru | VỪA | e2e chưa có; backtrans (.coord) chỉ là bản dịch |
| K34 | Followup T1-T5: chọn "đã dọn" / tiến độ / đóng sau xem; không hỏi quá 1 lần/ngày | DB `renter_followup.history`; `asked_today`, `next_vn_day`; yêu cầu closed theo `next_step` | vi | VỪA | chưa xác minh (`followup_movein` không thấy) |
| K35 | Khách gửi ảnh/sticker/liên hệ/nhóm: `on_media`, `on_contact`, chat nhóm, `/cancel`, `/my` khi không có yêu cầu | Tin `not_text`; chat nhóm bị bỏ qua; số khách chia sẻ lưu không trả lời chat; `/my` đúng | vi | THẤP | e2e chưa có |
| K36 | AI trần: có khoá giả, khách gõ lần 11 trong ngày / tổng 5 USD chạm trần | Lùi về luật, 1 tin báo/ngày, không lỗi; (mock `demand_ai`, không gọi mạng) | vi | THẤP | e2e chưa có; acceptance sec3 |

Số kịch bản theo mức: **CAO 24** (K1-K4, K6-K11, K13, K14, K16, K18-K24, K29-K32), **VỪA 10** (K5, K12, K15, K17, K25-K28, K33, K34), **THẤP 2** (K35, K36). Tổng 36.

Tính năng hiện CHƯA có cả e2e lẫn acceptance (theo grep, cần mở test xác nhận): huỷ lịch do khách và tin `viewing_cancelled` (K23), khởi động lại giữa chừng (K22), `closeyes`/`rb:close` (K14), SĐT trong tin `phone_typed` (K19), xoá hồ sơ ở tầng dữ liệu (K30), followup `movein`/`moved` (K34), `photo_token` hết hạn (K28), bấm nút cũ có hệ thống (K21).

Ghi chú nhánh biên: "hết hạn link /s/" (đặt lịch qua /s/ đã có R5 cho link và R3 cho đặt lịch); K28 là phần của khách thuê bot (link /offers, ảnh). "MG báo đã thuê" = K24. "Nhiều khách song song" = K31.

## Phần C. Đề xuất chia lượt dựng

Nguyên tắc (khuôn có sẵn): Opus viết đặc tả + chỗ cần quyết trước, Sonnet dựng kịch bản và lớp giả, mỗi mã có assert riêng (lint cấm helper trùng), chạy riêng `--scenario K<n>` rồi `--all`, bảng đột biến 2-3 dòng, chốt bằng bảng phủ riêng cho luồng khách.

- **Lượt 1 (hạ tầng + vòng đời chính, 12 kịch bản):** K1, K2, K3, K6, K7, K8, K9, K10, K11, K16, K20, K21. Làm trước 6 ý hạ tầng ở A3 (đăng ký K, `RenterBotLayer`, `language_code`, tick/advance, cửa web khách, seed 3-4 MG). K10 chỉ làm sau khi K1-K9 xanh vì là chuỗi nối các mảnh. Giá trị: phủ đường chính + hai nhánh lỗi rẻ nhất. Bắt đầu bằng K1 để thử hạ tầng (chỉ 1 người, không giờ giả).
- **Lượt 2 (sau xem, kết thúc, an toàn dữ liệu, 12 kịch bản):** K4, K13, K14, K15, K18, K19, K22, K23, K24, K29, K30, K31. Cần giờ giả sâu (S9, +24 giờ, +3 ngày), khởi động lại (K22), xác thực web (K29), xoá dữ liệu (K30). K31 cần phép đo thời gian riêng, có thể tách lượt 3 nếu cổng p95 chưa cố định (bản đo CONCUR 100 người của MG còn KHÔNG ĐẠT, nên đặt ngưỡng trước khi viết).
- **Lượt 3 (còn lại, 12 kịch bản):** K5, K12, K17, K25, K26, K27, K28, K32, K33, K34, K35, K36. K32 (bot = web) và K33 (5 ngôn ngữ) nên viết kèm đặc tả trước vì cần chuẩn chữ.
Lượt 1 và 2 chứa 23/24 kịch bản mức CAO (chỉ K32 nằm lượt 3).


## Quyết định Khanh 11/11 (popup)
- K31: p95 ≤ 2 giây. B8 review MG: lượt riêng sau e2e lượt 1.

