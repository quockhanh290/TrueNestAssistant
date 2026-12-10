# CONSENTGATE — môi giới đồng ý Điều khoản + Chính sách trước khi dùng (04/12/2026)

Nguồn quyết định: Khanh, popup 04/12/2026 (ghi ở `docs/research/legal-privacy-2026-12-04.md` mục 7 và dưới đây).
Căn cứ luật: Luật 91/2025/QH15 Điều 9 và 11 (đồng ý trước khi thu, chủ động, kiểm chứng được, lưu bằng chứng);
Luật Giao dịch điện tử 2023 Điều 34 (bấm nút có giá trị khi lưu được nhật ký).
Phạm vi: **chỉ môi giới** (bot Daisy, mini app môi giới, cầu Zalo/WhatsApp). Bot khách (Ember) và form /s/ là lượt sau.

## 0. Quyết định đã chốt

| # | Quyết định | Nguồn |
|---|---|---|
| D1 | Hai ô tích riêng (Điều khoản sử dụng gồm phí 30%; xử lý dữ liệu theo Chính sách quyền riêng tư) + một nút «Tôi đồng ý», chỉ bật khi đã tích đủ cả hai | Khanh 04/12 |
| D2 | Toàn văn hai văn bản nằm **trong mini app**, theo phiên bản; đổi chữ = phiên bản mới = mọi môi giới đồng ý lại | Khanh 04/12 |
| D3 | Chưa đồng ý mà gửi tin/ảnh: **không lưu**, trả câu nhắc + nút mở màn đồng ý (tối đa 1 lần/phút) | Khanh 04/12 |
| D4 | Qua cầu Zalo/WA: một câu trên kênh đó (tối đa 1 lần/ngày/kênh) + một tin Telegram kèm nút | Khanh 04/12 |
| D5 | Môi giới đã có tài khoản trước lúc bật luật: dùng bình thường **7 ngày**, sau đó chặn như môi giới mới | Khanh 04/12 (Q3) |
| D6 | Cờ `CONSENT_GATE_ENABLED` (bảng settings), **mặc định tắt** ở mọi môi trường. Chỉ bật khi đủ điều kiện mục 9 | câu chữ chưa duyệt |

## 1. Khái niệm

- **TOS_VERSION** `"2026-12-06"` (CONSENTCOPY 06/12 nâng từ `"2026-12-04"` vì câu ô tích đổi): phiên bản Điều khoản sử dụng chung. Văn bản này **chứa** 7 điều phí, nhưng
  **không** nâng `db.broker_terms.CURRENT_VERSION` (vẫn `"2026-12-01"`): nâng sẽ làm mọi môi giới đã đồng ý bản phí
  01/12 bị FEEBLOCK chặn nhận khách ngay, kể cả khi cờ tắt. Đồng ý TOS đồng thời ghi đồng ý phí `CURRENT_VERSION`
  (nếu chưa có), vì người dùng đã đọc 7 điều đó trong văn bản. Khi 7 điều phí đổi chữ thì nâng cả hai.
- **PRIVACY_VERSION**: phiên bản Chính sách quyền riêng tư (`"2026-12-06"`, CONSENTCOPY 06/12 nâng từ `"2026-12-04"`), ghi riêng.
- **RULE_MARK** `"consent_rule"`: thời điểm luật bật lần đầu, lưu một lần bằng `db.ops_act.signal_mark`, chỉ đặt khi
  cờ bật (đọc cờ khi tắt không được đặt mốc).
- **Môi giới cũ**: `brokers.created_at < rule_since`. **Hạn ân hạn** = `rule_since + 7 ngày`.

## 2. Tầng dữ liệu — module mới `db/consent.py` (logic thuần, không import telegram/webapp)

```
TOS_VERSION, PRIVACY_VERSION, RULE_MARK = "consent_rule", GRACE_DAYS = 7
enabled(path=None) -> bool                      # settings CONSENT_GATE_ENABLED in ("1","true","on")
rule_since(now=None, path=None) -> int | None   # None khi cờ tắt và chưa có mốc
accept(broker_id, tos_version, privacy_version, now=None, path=None) -> None
    # sai một phiên bản -> ValueError, không ghi gì. Đúng -> một giao dịch: dòng broker_consent 'tos' và 'privacy'
    # (mỗi dòng chỉ khi chưa có đúng phiên bản đó) + broker_terms_acceptance CURRENT_VERSION nếu chưa có.
state(broker_id, now=None, path=None) -> "off" | "ok" | "grace" | "required"
    # off: cờ tắt. ok: có dòng broker_consent đúng TOS_VERSION và đúng PRIVACY_VERSION. grace: môi giới cũ, now < hạn.
    # required: còn lại. Quản trị (config.is_admin) luôn "ok".
grace_until(broker_id, path=None) -> float | None
nudge_due(broker_id, channel, now=None, path=None) -> bool
    # channel "tg": 60 giây; "zalo"/"whatsapp": 1 lần mỗi ngày giờ VN; "grace": 1 lần mỗi ngày giờ VN.
    # Trả True rồi ghi mốc (lần gọi kế trong khoảng trả False). Lưu ở ops_counters, không bảng mới.
```

Bảng mới `broker_consent(broker_id INTEGER NOT NULL, doc TEXT NOT NULL CHECK(doc IN ('tos','privacy')),
version TEXT NOT NULL, accepted_at REAL NOT NULL, channel TEXT NOT NULL)` — `channel` = `"miniapp"` (nơi duy nhất
bấm đồng ý ở lượt này). **Chỉ thêm** (trigger chặn UPDATE và DELETE, như `broker_terms_acceptance`). Tạo lười
khi `accept` lần đầu; đọc DB chưa có bảng = chưa đồng ý. `accept` ghi trong **một** giao dịch: dòng `tos`, dòng
`privacy`, và dòng `broker_terms_acceptance` phiên bản phí hiện tại nếu chưa có — hoặc không ghi gì.

## 3. Văn bản pháp lý trong app

- Nguồn chữ: `docs/legal/current/tos.vi.md`, `tos.en.md`, `privacy.vi.md`, `privacy.en.md` (Claude viết, Khanh duyệt).
  Định dạng dùng trong tệp: `# ` tiêu đề, `## ` mục, `### ` mục con, đoạn văn (các dòng liền nhau nối thành một đoạn),
  `- ` gạch đầu dòng (dòng thụt 2 dấu cách là gạch đầu dòng con), `1. ` danh sách số, bảng `|` (bỏ dòng `|---|`),
  chữ đậm `**…**`. Ô `[CẦN …]`, `[CHỜ …]`, `[NEEDS …]`, `[WAITING …]` giữ nguyên chữ (điều kiện bật cờ mục 9 là
  không còn ô nào; `legal_docs.open_markers()` liệt kê chúng).
  Dòng đúng `{{fee_articles}}` trong tos thay bằng 7 điều phí từ `db.broker_terms.articles(lang=...)`. Hàm này thêm
  tham số `lang` (mặc định `"vi"`, chữ vi giữ nguyên từng ký tự); bản `en` lấy nguyên văn bản dịch đã đăng trên trang
  Điều khoản (`ui/mock-landing-2026-11-29/v8/build_legal.py`, mục «phi»), số vẫn lấy từ settings.
- `docs/legal/current/VERSIONS.json` = `{"tos": {"version": ..., "sha256": {"vi": ..., "en": ...}}, "privacy": {...}}`.
  sha256 tính trên chữ UTF-8 sau khi đổi mọi CRLF thành LF (git trên Windows đổi đuôi dòng). Test: sha256 phải khớp; `version` phải bằng hằng số trong code. **Sửa chữ mà không nâng phiên bản →
  test đỏ.** Script `scripts/legal/stamp_versions.py --version YYYY-MM-DD` cập nhật tệp này.
- Module đọc `account/legal_docs.py`: `doc(kind, lang) -> {"kind","version","title","sections":[{"h","blocks":[...]}]}`;
  block là `{"p": text}`, `{"h3": text}`, `{"ul": [{"text", "sub": [..]}]}`, `{"ol": [..]}`, `{"table": [[..],..]}`,
  `{"fee": articles}`; chữ đậm trả dạng `[{"b": bool, "t": text}]` hoặc để nguyên `**` cho giao diện tách — chọn một, ghi trong code. Không trả HTML; giao diện tự dựng, escape mọi chữ.

## 4. API mini app (`webapp/api.py`, `webapp/server.py`)

- `GET /api/terms` (đang có) giữ mọi khoá cũ, thêm: `tos_version`, `tos_accepted`, `privacy_version`, `privacy_accepted`,
  `consent_state`, `grace_until`, `consent_accepted_at`.
- `GET /api/legal?doc=tos|privacy&lang=vi|en` → `account.legal_docs.doc(...)`. Lang khác → vi.
- `POST /api/terms/accept` nhận `{tos_version, privacy_version, checks: {"tos": true, "privacy": true}}` (khi cờ bật):
  - thiếu hoặc false một ô → 400 `{"error":"checks_required"}`, không ghi;
  - một trong hai phiên bản cũ → 409 `stale_version` (như hiện có), không ghi;
  - đúng → `db.consent.accept(...)`, trả `{"ok":true, "consent_state":"ok"}`. Gửi lại lần hai không thêm dòng.
  - Body cũ chỉ có `{version}` (mini app bản trước) → 400 `checks_required` khi cờ bật; **khi cờ tắt giữ nguyên hành
    vi cũ** (body `{version}` ghi đồng ý phí như hôm nay). Body mới khi cờ tắt cũng được nhận và ghi đủ (để thử trên
    staging trước khi bật).
- **Chặn chung:** trong `server.py`, với vai trò môi giới, sau `_auth` thành công, nếu `consent.state == "required"`
  và đường dẫn KHÔNG thuộc danh sách cho phép → 403 `{"error":"consent_required"}`. Danh sách cho phép:
  `GET /api/terms`, `POST /api/terms/accept`, `GET /api/legal`, `GET /api/profile`. Quản trị không bị chặn.
  Phiên ops (`_ops_session`) không bị chặn.

## 5. Mini app v3

- Lớp gọi API (một chỗ duy nhất): gặp 403 `consent_required` → `App.go('/terms')`, nhớ route định mở để quay
  lại sau khi đồng ý. Không trang nào tự xử lý lỗi này.
- Màn `/v3/terms` dựng lại theo mẫu dưới (bốn trạng thái: tải / lỗi mạng / hết phiên 401 / có dữ liệu; «rỗng» không
  áp dụng, ghi lý do trong đầu tệp như hiện có):
  ```
  [h1] Điều khoản và quyền riêng tư
  [khối tóm tắt]  (chữ ở mục 8, T-SUM)
  [nhóm dòng ›]   Điều khoản sử dụng          › /v3/terms/tos
                  Chính sách quyền riêng tư   › /v3/terms/privacy
  [ô tích 1]      T-CHK1     (mặc định KHÔNG tích)
  [ô tích 2]      T-CHK2     (mặc định KHÔNG tích)
  [nút đáy]       «Tôi đồng ý»  (mờ, không bấm được tới khi tích đủ 2 ô)
  ```
  Đã đồng ý: thay ô tích + nút bằng dòng «Anh/chị đã đồng ý ngày dd/mm/yyyy (bản …)» + dòng «Muốn rút đồng ý hoặc
  xóa dữ liệu: hotro@truenest.vn». Ân hạn: thêm khung cảnh báo T-GRACE trên cùng.
- `/v3/terms/tos`, `/v3/terms/privacy`: trang đọc toàn văn từ `GET /api/legal`, BackButton về `/v3/terms`.
- Sau khi đồng ý: rung `notificationOccurred('success')`, về route đã nhớ (mặc định hub).
- Cài đặt: thêm dòng «Điều khoản và quyền riêng tư» mở `/v3/terms`. Hub: khi `grace`, dòng đầu nhóm «Hôm nay» là
  T-GRACE-ROW mở `/v3/terms`.
- Tiếng Anh: mọi chữ trong `i18n-en.js`; toàn văn lấy `lang=en`.
- Tuân thủ CLAUDE.md (token màu, nút đáy tự vẽ, BackButton, ≤ 2 chạm, không hex ngoài tokens.css).

## 6. Bot Daisy (`bot.py` + module mới `account/consent_gate.py`, handler mỏng)

- Một `TypeHandler(Update)` chạy **sau** `_cc.scope_update` (group -4) và **trước** mọi handler đọc/ghi tin
  (flood gate, intake, ghi `intake_events`, `reply_log`). Nếu phải dời số group thì ghi lý do trong commit.
- Với update riêng tư của người dùng **không phải quản trị**, `state == "required"`:
  - `/start` (kể cả `/start <payload>`): gửi T-START + nút web_app «Đọc và đồng ý» (`/v3/terms`). Không hỏi tên,
    không chạy onboarding.
  - Tin, ảnh, album, tài liệu, forward: nếu `nudge_due(uid,"tg")` → gửi T-HOLD + nút; luôn `raise ApplicationHandlerStop`.
    **Không ghi gì**: không `intake_events`, không lưu ảnh, không gọi AI.
  - Callback query: `answer()` bằng T-HOLD-SHORT (popup ngắn), dừng.
  - Tin trong **nhóm** (group intake) từ môi giới chưa đồng ý: im trong nhóm, nhắn riêng T-HOLD (theo `nudge_due`), dừng.
- `grace`: không chặn gì. Nếu `nudge_due(uid,"grace")` → thêm một tin T-GRACE-DM (kèm nút) **sau** khi xử lý tin như thường.
- **Tạo dòng `brokers` trước khi đồng ý**: chỉ được ghi `user_id` và `created_at`. `username`, `display_name`, `name`,
  `phone` chỉ ghi sau khi `state` thành `ok`/`grace`. (Cần dòng `brokers` để mini app nhận đồng ý.)
- Sau khi đồng ý (bot biết qua tin web→bot sẵn có, ntype mới `consent_ok`): gửi T-THANKS; môi giới mới thì bắt đầu
  onboarding như `/start` hiện tại.
- Lúc bật cờ lần đầu (mốc `rule_since` vừa được đặt): xếp vào outbox **một** T-GRACE-DM cho mọi môi giới cũ chưa
  đồng ý; ngày thứ 5 sau mốc xếp **một** tin nhắc nữa. Không gửi cho người đã chặn bot (theo OUTBOXDROP).

## 7. Cầu Zalo / WhatsApp (`intake/feat_bridge.py`)

- Khi bot nhận một đợt `bridge_forward` của môi giới `state == "required"`: **không** đăng lại tin vào chat, **không**
  chạy intake; xóa nội dung đợt đó khỏi hàng chờ cầu; nếu `nudge_due(uid, channel)` → `db.bridge.add_relay` một câu
  T-BRIDGE trên đúng kênh; và gửi T-HOLD qua Telegram (theo `nudge_due(uid,"tg")`).
- `grace`: như thường.

## 8. Câu chữ — ĐÃ DUYỆT 04/12/2026 (Khanh «Duyệt hết» qua điều phối; không được sửa khi code)

CONSENTCOPY 06/12: Khanh duyệt nguyên văn câu vi mới của T-SUM, T-CHK1, T-CHK2 (bản en là đề xuất, chờ duyệt).

`{rate}` trong T-CHK1 = `numbers.rate_text` của `/api/terms` (từ settings `TRUENEST_FEE_RATE`, Khanh 04/12).

| Mã | vi | en |
|---|---|---|
| T-START | Chào anh/chị, em là Daisy. Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại, tin và ảnh anh/chị gửi, và dùng AI Claude (Anthropic, Hoa Kỳ) để đọc tin. Chi tiết ở Điều khoản sử dụng và Chính sách quyền riêng tư. Anh/chị bấm nút dưới để đọc và đồng ý. | Hi, I'm Daisy. To post listings and find clients for you, I keep your name, phone, and the messages and photos you send, and I use the Claude AI (Anthropic, USA) to read them. Details are in the Terms of use and the Privacy policy. Tap below to read and accept. |
| T-HOLD | Anh/chị đồng ý điều khoản trước giúp em, rồi gửi lại tin này nhé. Em chưa lưu tin vừa rồi. | Please accept the terms first, then send this again. I haven't kept that message. |
| T-HOLD-SHORT | Anh/chị đồng ý điều khoản trước giúp em nhé. | Please accept the terms first. |
| T-BRIDGE | Anh/chị mở Daisy trên Telegram để đồng ý điều khoản, rồi gửi lại tin này giúp em. Em chưa lưu tin vừa rồi. | Please open Daisy on Telegram to accept the terms, then send this again. I haven't kept that message. |
| T-GRACE-DM | TrueNest vừa có Điều khoản sử dụng và Chính sách quyền riêng tư mới. Anh/chị đọc và đồng ý trước ngày {dd/mm} để tiếp tục dùng Daisy. | TrueNest has new Terms of use and a Privacy policy. Please read and accept them by {dd/mm} to keep using Daisy. |
| T-THANKS | Cảm ơn anh/chị. Giờ anh/chị gửi tin cho em được rồi. | Thank you. You can send me messages now. |
| Nút | Đọc và đồng ý | Read and accept |
| T-SUM | Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại, tin và ảnh anh/chị gửi, và dùng AI Claude (Anthropic, Hoa Kỳ) để đọc tin. Số điện thoại và địa chỉ chi tiết không hiện trên danh mục cho thuê của hệ thống TrueNest. Anh/chị xem, sửa, xóa hoặc rút đồng ý được bất cứ lúc nào qua hotro@truenest.vn. | To post listings and find clients for you, I keep your name, phone, and the messages and photos you send, and I use the Claude AI (Anthropic, USA) to read them. Your phone and detailed address are not shown on the TrueNest public rental catalogue. You can see, correct, delete or withdraw consent any time via hotro@truenest.vn. |
| T-CHK1 | Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} hoa hồng, chỉ áp dụng cho khách giao dịch với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi được quản lý thông qua hệ thống TrueNest. | I accept the Terms of use, including the {rate} client introduction fee, which applies only to clients who deal with me through the TrueNest system, not to my own clients that I manage in the TrueNest system. |
| T-CHK2 | Tôi đồng ý TrueNest xử lý dữ liệu cá nhân của tôi theo Chính sách quyền riêng tư. | I agree that TrueNest processes my personal data under the Privacy policy. |
| T-GRACE | Anh/chị đồng ý trước ngày {dd/mm} để tiếp tục dùng Daisy. | Please accept by {dd/mm} to keep using Daisy. |
| T-GRACE-ROW | Đồng ý điều khoản trước {dd/mm} | Accept the terms by {dd/mm} |
| Nút đáy | Tôi đồng ý | I agree |

Mỗi câu đặt **một lần** trong code (module chữ của bot; `i18n-en.js` + một hằng chữ vi cho mini app). Test so chữ
nguyên văn với bảng này.

## 9. Điều kiện bật cờ (KHÔNG thuộc việc code — điều phối kiểm trước khi bật)

1. Khanh duyệt nguyên văn mục 8 và 4 tệp `docs/legal/current/*.md` (rồi nâng phiên bản nếu sửa chữ).
2. Ô danh tính bên kiểm soát dữ liệu trong `privacy.*.md` đã điền (chờ luật sư, Q2).
3. Ảnh bill không còn gửi AI (Q1), vì Chính sách ghi như vậy.
4. Ảnh 390px của `/v3/terms`, `/v3/terms/tos`, `/v3/terms/privacy` (bốn trạng thái + ân hạn + bàn phím không áp
   dụng) được Khanh duyệt; thử trên Telegram thật một máy.
5. Bật trên staging trước; prod sau khi Khanh thử.

## 10. Cổng kiểm của lượt code

- Test chấp nhận `tests/acceptance/consent/` (người viết code **không** sửa/skip/xfail).
- Tầng nhanh + `python -m pytest tests --ignore=tests/acceptance -n 4` (sửa `bot.py`, `server.py`, `db/*` dùng chung),
  luôn có `--timeout`.
- Tìm hex ngoài `tokens.css`, `window.Telegram`/`fetch(` ngoài lớp bọc + `api.js`: không có kết quả mới.
- Ảnh 390px các màn ở mục 9.4 (chưa cần duyệt để nộp lượt code).
- Cờ tắt: toàn bộ hành vi hiện tại không đổi (test đỏ nếu đổi).
