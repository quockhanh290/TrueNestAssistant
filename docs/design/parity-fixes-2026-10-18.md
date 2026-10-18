# Kế hoạch sửa chênh lệch bot ↔ mini app (18/10/2026)

Đầu vào: bản rà soát `docs/reviews/bot-web-parity-2026-10-18.md` (161 dòng: 41 giống, 90 khác,
30 chỉ một bên có). Tài liệu này dành cho điều phối khi giao từng lượt cho Codex.

**Giờ viết.** Máy Calgary 23:37 MDT ngày 17/10, tức 12:37 giờ Việt Nam ngày 18/10.

**Mốc mã nguồn.** HEAD `6f03102`. Cây làm việc đang có thay đổi chưa commit của lượt sửa/xoá deal
2a ở `bot.py`, `feat_deals.py`, `feat_metrics.py`, `feat_payment.py`, `utils.py`, `write_core.py`.

**Luật của chủ dự án (18/10).** Bot và mini app phải làm giống nhau. Mỗi luật nghiệp vụ chỉ nằm
trong **một** hàm dùng chung, đặt ở `db/` hoặc `write_core.py`. Phía bot và phía web chỉ làm hai
việc: dịch đầu vào thành lời gọi hàm, và dịch kết quả thành câu chữ hoặc mã HTTP. Chủ dự án chọn sửa
hết 90 dòng "khác" và 30 dòng "chỉ một bên" trước khi thử trên máy thật.

**Quyết định đã có, kế hoạch phải theo:**
- **Gửi căn cho khách** theo luật của bot ở cả hai phía: bắt buộc gói Pro, tối đa 4 căn, luôn ghi
  vào hồ sơ khách.
- **Tổng hoa hồng tháng** (quyết ngày 18/10, sau khi bản rà soát ra): số lớn là hoa hồng của **mọi**
  deal chốt trong tháng. Ngay dưới là một dòng "phí sàn đã trả / còn nợ". Bot cũng hiện dòng này.
  Lượt này không còn bị chặn.
- **Ghép khách với căn:** **chưa quyết**. Một phiên khác đang so hai cách chấm trên dữ liệu thật.
  Lượt ghép được ghi là đang chờ, kèm cả hai phương án.
- Các quyết định trong bộ nhớ `project-*.md` được ưu tiên hơn bản rà soát khi hai bên mâu thuẫn.
  Tài liệu này dẫn quyết định theo mã của tệp gốc, ví dụ "Q4 lệnh ghi" hay "18/10 #3".
- Sửa/xoá deal (lượt 2a đang chạy, 2b sau đó) và mẫu tin nhắn (`templates-marketing-2026-10-18.md`)
  đã có kế hoạch riêng. Tài liệu này không lên kế hoạch lại hai việc đó, chỉ ghi những dòng rà soát
  mà chúng sẽ đóng.

**Nhãn ở mỗi dòng mà kế hoạch dựa vào:**
- **đọc lại**: một lượt đọc riêng đã lần lại đường code hiện tại và thấy đúng như báo cáo.
- **chạy lại**: tôi đã chạy lại trên cơ sở dữ liệu tạm.
- **chỉ theo báo cáo**: chưa ai kiểm lại, kế hoạch tin lời người rà soát.
- **sửa báo cáo**: kiểm lại thấy báo cáo sai hoặc thiếu; ghi rõ chỗ khác.

---

## 0. Bốn điều phải biết trước khi giao lượt nào

### 0.1 Phép chạy phía web của bản rà soát đã đi vòng qua lớp kiểm chủ của máy chủ

Người rà soát gọi thẳng hàm trong `webapp/api*.py`. Nhưng máy chủ thật kiểm mọi mã trong đường dẫn
và trong thân yêu cầu **trước** khi gọi hàm, tại `webapp/server.py`, `_ownership_ok`, dòng 161-183,
được gọi ở dòng 504. Lớp này dùng `db.owner_of`, mà hàm đó coi căn đã xoá như không tồn tại
(`db/ownership.py:23-27`).

Tôi đã chạy lại trên cơ sở dữ liệu tạm (`scratchpad/plan_own/own.py`). Môi giới A gửi các yêu cầu
sau và lớp kiểm chủ đều trả "không" (máy chủ sẽ báo 404):
- ghi deal gắn căn đã xoá;
- ghi deal cho khách của B;
- đặt lịch xem gắn căn đã xoá;
- tạo trang chia sẻ gồm căn đã xoá;
- tạo trang chia sẻ cho khách của B;
- xem danh sách khách hợp với một căn đã xoá.

Đối chứng: với căn còn sống và khách của chính A, lớp kiểm chủ trả "có" (3/3).

Hệ quả cho các dòng D4, D6, V5, C9, S3: **qua HTTP, phía web đã từ chối đúng**. Chỗ hở thật nằm
ở hàm dùng chung (`write_core.record_deal`, `write_core.schedule_viewing`, `api.create_share` khi
gọi trực tiếp) và ở bot, vì bot gọi các hàm đó mà không có lớp kiểm chủ. Kế hoạch vẫn chuyển luật
"căn dùng được, khách là của mình" vào hàm dùng chung, nhưng lý do là để **bot** nhận được luật
này, chứ không phải vì web đang hở.

**Bắt buộc cho mọi bài test đối chiếu:** phía web phải đi qua máy chủ thật, theo mẫu
`tests/test_backend_hardening.py` (dựng `server.Server` trên cổng 0 và gọi `req(...)`). Không gọi
thẳng hàm trong `webapp/api*.py`.

### 0.2 Một lỗi trong mã sửa deal đang làm dở

Tôi đọc lại và thấy: nút "💵 Sửa số tiền" gửi lệnh `deal:amt:<id>` (`feat_deals.py:180`), và
`bot.py:1147` chuyển đúng lệnh này tới `deal_edit_field`. Nhưng hàm đó chỉ tra mã `"am"`
(`feat_deals.py:193`). Kết quả: bấm nút sửa số tiền thì bot báo "deal không còn nữa".

Đây là việc của lượt 2a. Điều phối nên báo cho phiên đó trước khi nó commit.

### 0.3 Không ai được sửa `db/__init__.py`

Tệp này liệt kê tay mọi tên được xuất ra ngoài, nên lượt nào thêm hàm vào `db/` cũng sẽ muốn
sửa nó, và các lượt chạy song song sẽ đụng nhau ở đây. Quy ước cho mọi lượt dưới đây:
- Hàm dùng chung mới đặt trong **mô-đun mới của từng lượt** (ví dụ `db/gate.py`,
  `db/listing_rules.py`).
- Nơi gọi nhập trực tiếp, ví dụ `from db.gate import usable_listing`.
- Không thêm tên mới vào `db/__init__.py`.

### 0.4 Mọi lượt giả định lượt sửa deal 2a và 2b đã commit

Hai lượt đó đụng `bot.py`, `utils.py`, `write_core.py`, `feat_deals.py`,
`webapp/api_clients_deals.py`, `webapp/server.py` và `db/deals.py`. Chỉ lượt R0 chạy được ngay,
song song với chúng.

---

## 1. Thứ tự các lượt và tuyến tệp

```
R0 (nền, chạy ngay)
 └─ Đợt 1:  RL1  ‖  RC1
     └─ Đợt 2:  RL2  ‖  RP
         └─ Đợt 3:  RL3  ‖  RD
             └─ Đợt 4:  RX  ‖  RV
                 └─ Đợt 5:  RS
                     └─ Đợt 6:  RH (chờ quyết định "Hôm nay")  ‖  U1 (giao diện)
                         └─ Đợt 7:  RM (chờ quyết định ghép khách)
```

Bảng dưới liệt kê đúng những tệp mỗi lượt được sửa hoặc tạo, và chỉ những tệp đó. Mọi lượt đều
được tạo tệp test mới của riêng mình. Hai lượt trong cùng một đợt không có tệp chung; tôi đã đối
chiếu từng cặp theo bảng này.

| Lượt | Việc | Tệp được sửa/tạo | Chạy song song với |
|---|---|---|---|
| R0 | Nền: cổng gói, "căn dùng được", bộ test đối chiếu | `db/gate.py` (mới), `feat_premium.py`, `tests/parity_helpers.py` (mới), `tests/test_gate.py` (mới) | lượt sửa deal 2a/2b |
| RL1 | Thêm căn: một cổng, một luật thiếu, một lối gắn ảnh | `db/listing_rules.py` (mới), `write_core.py`, `feat_intake.py`, `feat_write.py` (chỉ dòng giới hạn ~682), `feat_listings.py` (chỉ `_commit_addphotos`), `bot.py` (chỉ `on_text` và nhánh tin chuyển tiếp), `db/listings.py` (chỉ `create_listing`), `photos.py`, `webapp/api.py` (chỉ `create_listing`), `tests/test_listing_create_parity.py` | RC1 |
| RC1 | Khách: tạo, sửa, trạng thái, ghi chú | `db/client_rules.py` (mới), `db/clients.py`, `feat_clients.py`, `utils.py` (chỉ bảng nhãn khách), `webapp/api_clients_deals.py` (chỉ hàm khách), `webapp/server.py` (chỉ khi câu hỏi C23 chọn A), `tests/test_client_parity.py` | RL1 |
| RL2 | Căn: sửa, đổi trạng thái, làm mới, xem chi tiết, quyền | `db/listing_rules.py`, `db/listings.py`, `db/refresh.py`, `feat_listings.py`, `feat_refresh.py`, `feat_stale.py`, `utils.py` (chỉ bộ lọc danh sách căn), `webapp/api.py`, `tests/test_listing_manage_parity.py` | RP |
| RP | Hồ sơ, gói, thông báo | `db/brokers.py`, `bot.py` (chỉ `_handle_contact_edit`), `feat_premium.py`, `feat_notify.py`, `feat_referral.py`, `webapp/api_clients_deals.py` (chỉ hồ sơ và gói), `tests/test_profile_parity.py` | RL2 |
| RL3 | Bài đăng | `db/listing_rules.py`, `feat_write.py`, `translate.py`, `webapp/api.py`, `webapp/server.py` (thêm route viết bài), `tests/test_post_parity.py` | RD |
| RD | Deal và tổng tháng | `db/deals.py`, `write_core.py` (chỉ `record_deal`), `feat_deals.py`, `webapp/api_clients_deals.py` (chỉ hàm deal), `tests/test_deal_parity.py` | RL3 |
| RX | Liên môi giới: giữ chỗ, đề xuất, tin báo | `db/match.py`, `db/core.py` (chỉ khi câu hỏi X10 chọn A), `feat_match.py`, `bot.py` (chỉ gỡ đăng ký `mpick:` và tiền tố ở dòng ~918), `webapp/api.py`, `tests/test_high_fixes.py` (chỉ bỏ test bộ chọn cũ), `tests/test_xbroker_parity.py` | RV |
| RV | Lịch xem | `write_core.py` (chỉ `schedule_viewing` và hàm mới), `db/viewings.py`, `feat_viewings.py`, `webapp/api_clients_deals.py` (chỉ hàm lịch), `webapp/server.py` (route huỷ/xong lịch), `tests/test_viewing_parity.py` | RX |
| RS | Gửi căn cho khách và trang chia sẻ | `db/send_rules.py` (mới), `db/share.py`, `db/clients.py` (chỉ hàm ghi "đã gửi"), `feat_sendclient.py`, `feat_clients.py` (chỉ `client_send_listing`), `feat_shares.py`, `feat_notify.py` (chỉ tin báo khách báo sai), `bot.py` (chỉ cổng ~1191-1199), `webapp/api.py`, `webapp/share.py` (chỉ đường báo sai), `webapp/server.py`, `tests/test_send_parity.py` | không |
| RH | "Hôm nay": khách cần theo dõi, căn cần làm mới | `db/today.py` (mới), `webapp/api.py` (chỉ `get_today`), `tests/test_today_parity.py` | U1 |
| U1 | Giao diện mini app cho mọi phần trên | `webapp/static/v2/*.js`, `docs/design/navigation-2026-10-17.md` (bản đồ trang) | RH |
| RM | Ghép khách với căn (**chờ quyết định**) | `db/matching.py` (mới), `feat_match.py`, `feat_clients.py`, `feat_sendclient.py`, `utils.py` (chỉ `completeness_score`), `webapp/api.py`, `tests/test_match_parity.py` | không |

**Đụng tệp với kế hoạch khác.** Đừng chạy cùng lúc những cặp sau:
- Mẫu tin nhắn lượt 2 (`webapp/server.py`, `webapp/api_clients_deals.py`) với RC1, RP, RL3, RD, RV,
  RS.
- Mẫu tin nhắn lượt 3 (`webapp/static/v2/*`) với U1.
- Nhắc việc lượt 0, 1 và 4 (`bot.py`, `feat_refresh.py`, `feat_stale.py`, `db/core.py`,
  `webapp/api_clients_deals.py`) với RL1, RL2, RP, RX, RS, RC1, RD, RV.
- Nhắc việc lượt 2 (`feat_viewings.py`, `bot.py`) với RV, RL1, RP, RX, RS.

Đếm theo tuyến tệp thì cách ít đụng nhất là:
1. xong R0 cùng lúc với sửa deal 2a/2b;
2. chạy nhắc việc lượt 0-1;
3. chạy các đợt 1-5 của tài liệu này;
4. chạy nhắc việc lượt 2-4 và mẫu tin nhắn lượt 2-3, xen vào chỗ nào không chung tệp.

---

## 2. Các lượt

Cách viết thống nhất cho mọi lượt:
- **Đóng dòng** liệt kê những dòng rà soát lượt này đóng, kèm nhãn.
- **Hàm dùng chung** ghi tên, tệp và chữ ký.
- **Nơi gọi phải chuyển** ghi chỗ bot và chỗ web phải chuyển sang gọi hàm đó.
- **Test đối chiếu**: cùng đầu vào, đi qua handler bot (giả lập như `tests/test_flows.py`) và qua
  route web (qua máy chủ thật, mục 0.1), rồi so dòng dữ liệu đã lưu (ảnh chụp bảng như
  `tests/test_write_parity.py::_rows`) và so loại lời từ chối.
- **Đột biến phải làm test đỏ**: phá bằng `monkeypatch` trong tiến trình, không sửa tệp trên đĩa,
  rồi khôi phục.

### R0. Nền dùng chung

**Đóng dòng:** chưa đóng dòng nào. Lượt này dựng nền cho RL1, RD, RV, RS, RP.

**Hàm dùng chung** (`db/gate.py`):
- Chuyển `FEATURE_TIER` và `FEATURE_NAME_VI` từ `feat_premium.py` vào đây, và thêm tên
  `"send2client": "Gửi tin cho khách"`. Hiện tên này thiếu, nên bot báo "Tính năng này" (S6, đọc
  lại).
- `feature_refusal(broker_id, feature) -> None | {"kind": "tier_required", "feature", "required_tier", "text_vi"}`.
- `usable_listing(broker_id, listing_id) -> dict | None`: căn của mình và chưa xoá. Dựa trên
  `db.owner_of`.
- `split_usable_listings(broker_id, ids) -> (ok_ids, bad_ids)`.
- `owned_client(broker_id, client_id) -> dict | None`.

**Nơi gọi phải chuyển:** `feat_premium.requires_tier`, `premium_gate_text` và `send_gate` thành vỏ
mỏng gọi `db.gate`. Các tên cũ giữ nguyên, để không tệp nào khác phải sửa.

**Bộ test chung** (`tests/parity_helpers.py`), các lượt sau chỉ nhập, không sửa:
- `bot_call(handler, user_id, text=None, callback=None)`: dùng `MockUpdate`/`MockContext` của
  `test_flows`.
- `web_call(method, path, body, broker)`: đi qua `server.Server` thật như
  `test_backend_hardening.req`.
- `snapshot(tables)`: lấy từ `test_write_parity._rows`, chuẩn hoá mã và giờ.

**Test** (`tests/test_gate.py`):
- `feature_refusal` theo đủ 3 gói × mọi khoá trong `FEATURE_TIER`.
- `usable_listing` trả `None` cho căn đã xoá và căn của người khác.
- `premium_gate_text("send2client")` có chữ "Gửi tin cho khách".

**Đột biến:** cho `usable_listing` bỏ điều kiện "chưa xoá" → test căn đã xoá đỏ.

### RL1. Thêm căn: một cổng vào, một luật thiếu, một lối gắn ảnh

**Đóng dòng:**
- L3 (sửa báo cáo: bot có một câu riêng cho lỗi giá dưới 1 triệu, mọi lỗi khác dùng câu chung).
- L5, L7, L9, L10, L13, L14, L17: đọc lại.
- Đóng kèm L8 (chỉ theo báo cáo): script tải ảnh lên không có trên máy, nên mã ảnh không bao giờ được
  so. Đây là dòng "giống" nằm ngoài 120 dòng, nhưng quyết định 18/10 #2 (quét trùng theo mã ảnh)
  dựa vào nó. **Phải đo lại trước khi giao.**
- Nếu chủ dự án trả lời câu 1 và câu 2 ở mục 3 thì lượt này làm luôn L1, L4, L15.

**Hàm dùng chung:**
- `db/listing_rules.py`: `listing_create_gate(broker_id, *, source) -> None | {"kind": "banned"|"rate_limited", "limit": int, "text_vi": str}`.
  - Một mức theo gói `config.RATE_LIMITS_PER_HOUR`, đếm bằng `db.count_recent_listings`.
  - Bỏ mức cũ 5 tin/giờ (`config.RATE_LIMIT_PER_HOUR`).
  - Kiểm `db.is_muted_or_banned`.
  - Vạ (strike) vẫn chỉ do bot ghi, theo Q7 lệnh ghi; xem mục 4.
- `db/listing_rules.py`: `listing_error_text(field, reason, suggested=None) -> str`. Một câu cho mỗi
  cặp (trường, lý do), bot dùng nguyên câu, web trả trong `error_vi` (L3).
- `write_core.submit_listing(...)`, sửa ba chỗ:
  - nhận thêm `source` và chuyển cho `db.create_listing(..., changed_by=source)`, để sự kiện đầu ghi
    đúng ai tạo (L13);
  - khi căn sang "đã đăng" thì **tự** xếp `referral_check` vào hàng đợi, bot bỏ lời gọi trực tiếp
    (L14);
  - kết quả `pending_info` trả đủ danh sách còn thiếu.
- `write_core.attach_photos(broker_id, listing_id, file_ids, *, source) -> {"kind": "not_found"|"appended"|"pending_info"|"possible_duplicate"|"submitted", "missing_fields": [...]}`.
  - Kiểm bằng `usable_listing`.
  - Căn nháp hoặc chờ bổ sung: chạy lại `submit_listing(duplicate_action="ask")`, nên có kiểm trùng
    (L7) và báo còn thiếu số điện thoại (L5).
  - Căn đã đăng hoặc chưa chắc: chỉ nối ảnh.
  - Căn đã thuê hoặc hết hạn: chỉ nối ảnh, **không** đổi trạng thái (L17).

**Nơi gọi phải chuyển:**
- Bot:
  - `bot.py` `on_text`: kiểm khoá ở ~604 và giới hạn ở ~829 đổi sang `listing_create_gate`; ghi vạ
    giữ nguyên.
  - `bot.py` nhánh tin chuyển tiếp ~630: thêm cổng.
  - `feat_intake.on_new_listing_prompt` (~99, ~103), `feat_write.on_write_new` (~682),
    `feat_intake.on_photo` (~1387): thêm cổng.
  - `feat_intake._try_final_submit` (~537-563) và `_finalize_after_confirm` (~646-658): bỏ bản sao
    luật thiếu, chỉ đọc kết quả `submit_listing`.
  - `feat_intake._handle_photo_answer` (~1307) và `_flush_web_photo_target` (~273, ~1331-1378):
    gọi `attach_photos`. Câu "Xong!" chỉ hiện khi kết quả là `submitted`.
  - `feat_listings._commit_addphotos` (~649): gọi `attach_photos`.
- Web: `api.create_listing` (~383-399) gọi `listing_create_gate` thay cho phép đếm riêng, và trả
  `error_vi`.
- `photos.py`: khi tải ảnh lên hỏng thì vẫn tính và trả mã ảnh, để bước so trùng có cái mà chạy.

**Test đối chiếu** (`tests/test_listing_create_parity.py`):
1. Môi giới gói miễn phí đã có 10 căn trong giờ: tin gõ chữ, nút "Tin mới", tin chuyển tiếp, ảnh
   gửi trước, và `POST /api/listings` đều bị từ chối, cùng loại `rate_limited`, và không thêm dòng
   nào.
2. Môi giới bị khoá: cả năm lối đều từ chối, cùng loại `banned`.
3. Căn web đang chờ, thiếu số điện thoại, nhận ảnh qua đường dẫn: căn vẫn `pending_info`, câu trả
   lời của bot có "số điện thoại", không có "Xong!".
4. Gửi ảnh qua đường dẫn cho căn trùng mã ảnh với căn có sẵn: kết quả `possible_duplicate`, số căn
   được duyệt không đổi.
5. Căn đã thuê nhận ảnh qua đường dẫn hoặc qua nút "Thêm ảnh": trạng thái vẫn là đã thuê.
6. Sự kiện đầu của căn tạo từ web ghi người đổi là `webapp`.

**Đột biến:**
- `listing_create_gate` luôn trả `None` → test 1 và 2 đỏ.
- Trả `feat_intake` về `config.RATE_LIMIT_PER_HOUR` → test 1 đỏ ở căn thứ 6.
- Ép `duplicate_action="new"` trong `attach_photos` → test 4 đỏ.
- Bỏ `changed_by=source` → test 6 đỏ.
- Phải sửa: `test_write_routes_more.py::test_rate_cap_has_no_spam_strike` vẫn đúng (web không ghi
  vạ). Kiểm lại nó còn xanh.

### RC1. Khách: tạo, sửa, trạng thái, ghi chú

**Đóng dòng:**
- C12, C13, C14, C27: đọc lại.
- C19 (sửa báo cáo):
  - Phần "web sửa từng trường" là có chủ ý, theo W4.
  - Nhưng bot gõ "1PN" thì **mất** ngân sách và khu vực (`db/clients.py:233-239`). Đó là mất dữ
    liệu, không phải chủ ý, nên lượt này sửa.
- C20 (sửa báo cáo):
  - Bot hỏi ghi hoa hồng ở cả "đã ký" lẫn "đã thuê".
  - Web chỉ ghi giờ liên lạc khi trạng thái thật sự đổi.
- C21 (sửa báo cáo: chênh **6** nhãn, và bot tự dùng hai nhãn cho "đã thuê").
- C26 (sửa báo cáo):
  - Qua HTTP, thân yêu cầu bị chặn ở 64 KB (`server.py:405`).
  - Trần thật là khoảng 65 nghìn ký tự không dấu, hoặc khoảng 21 nghìn ký tự có dấu, không phải
    100.000.
- Nếu chủ dự án trả lời câu 6 thì làm luôn C23.

**Hàm dùng chung** (`db/client_rules.py`):
- `CLIENT_STATUS_LABEL`: chuyển từ `utils.py`, một nhãn cho mỗi trạng thái; "rented" = "Đã thuê".
  `utils.py` nhập lại từ đây. Web trả `status_vi` và danh sách trạng thái từ cùng bảng này, để U1
  bỏ bảng nhãn riêng `CSTATUS` trong `pages-forms.js`.
- `validate_client_fields(fields, *, creating) -> list[FieldError]`:
  - tên bắt buộc, tối đa 100;
  - phần yêu cầu tối đa 2.000;
  - ghi chú tối đa 4.000 (dưới trần 4.096 của Telegram);
  - kiểm kiểu dữ liệu (C27: ghi chú không phải chữ thì báo 400, không phải 500).
- `client_error_text(field, reason) -> str`: câu báo đúng trường, ví dụ lỗi số phòng thì không
  được nói "1 triệu đến 200 triệu" (C13).
- `set_client_status(broker_id, client_id, status) -> {"ok", "changed": bool, "ask_commission": bool}`:
  - chỉ ghi giờ liên lạc khi trạng thái đổi;
  - `ask_commission` bật khi đổi sang đã ký hoặc đã thuê;
  - từ chối ghi mới trạng thái cũ "đang xem", nhưng vẫn đọc được dòng cũ (C20, C21).
- `merge_requirements(broker_id, client_id, text) -> dict`: chỉ thay những trường mà câu mới nhắc
  tới (C19).
- `parse_client_extras(text) -> {move_in, pets, lease_months}`: dùng cho bước dán tin và bước sửa của
  bot (C14).

**Nơi gọi phải chuyển:**
- Bot:
  - `feat_clients._finish_add_client` (~638) và `client_paste_confirm_cb` (~709): chế độ dán tin
    không có tên thì hỏi tên (C12).
  - `_handle_edit_client` (~1228): gọi `merge_requirements`; thêm ba trường mới vào
    `CLIENT_EDIT_FIELDS`.
  - `client_set_status` (~1120) gọi `set_client_status`.
  - `_handle_add_note` (~1062) kiểm độ dài.
- Web:
  - `create_client_api` (~204), `update_client_api` (~262), `add_client_note_api` (~313) dùng
    `validate_client_fields` và `set_client_status`.
  - Kết quả PUT trả thêm `ask_commission`, để U1 mở lời mời ghi hoa hồng.

**Test đối chiếu** (`tests/test_client_parity.py`):
1. Tên 150 ký tự qua bước dán tin của bot và qua `POST /api/clients`: cả hai từ chối, cùng
   `(name, out_of_range)`, không có dòng mới.
2. Đổi trạng thái sang đã thuê bằng nút bot và bằng `PUT`: dòng khách giống hệt nhau, và cả hai bên
   có `ask_commission`.
3. Đặt lại đúng trạng thái đang có: `last_contact_at` không đổi ở cả hai bên.
4. Bot sửa yêu cầu thành "1PN": ngân sách và khu vực vẫn giữ.
5. Ghi chú 4.001 ký tự: cả hai bên từ chối.

**Đột biến:**
- Cho `set_client_status` luôn gọi `touch_contact` → test 3 đỏ.
- Thay `merge_requirements` bằng cách ghi đè cũ → test 4 đỏ.
- Bỏ giới hạn tên → test 1 đỏ.

### RL2. Căn: sửa, đổi trạng thái, làm mới, xem chi tiết, quyền

**Đóng dòng:**
- L16, L19, L21, L24 (phần máy chủ; nút để U1), L25, L26, L27, L28, L35: đọc lại.
- L20 (sửa báo cáo: phần lớn nút trong `feat_write.py` đã kiểm chủ; còn hở là `feat_listings.py`
  và hai nút xem/viết bài ~706, ~740).
- Đóng kèm L22 (dòng "giống, cả hai thiếu"): tự nâng trạng thái lúc sửa phải đi qua đúng phần cuối
  của bước đăng.
- Nếu chủ dự án trả lời câu 3 và câu 4 thì làm luôn L18, L33.

**Hàm dùng chung** (`db/listing_rules.py`):
- `change_listing_status(broker_id, listing_id, new_status, *, source) -> {"ok", "kind": "not_found"|"bad_transition"|"missing_info"|"changed"|"unchanged"}`.
  - Chỉ nhận đúng các đích mà 6 nút bot đang có.
  - Đã xoá là trạng thái cuối, nên không sống lại (L26).
  - Từ chờ bổ sung sang đã đăng chỉ được khi đủ thông tin, và phải đi qua phần cuối của
    `submit_listing`: đếm số căn duyệt, sinh bài đăng, xếp kiểm giới thiệu (L25, L22).
- `refresh_listing(broker_id, listing_id, claimed_status=None, *, source) -> {"ok", "kind", "velocity_warning": bool}`.
  - Chuyển phần kiểm tốc độ làm mới và cảnh báo từ `api.refresh_listing` (~422-465) vào đây.
  - Chỉ đẩy ngày xác nhận, có ghi nhật ký làm mới (L27, L28).
  - Có đẩy ngày tạo hay không: xem câu 11.
- `edit_listing_field(broker_id, listing_id, field, value, *, source) -> {"ok", "kind", "missing_fields"}`.
  - Kiểm bằng `usable_listing` (L21).
  - Không cho xoá trống trường bắt buộc (giá, số điện thoại); xoá trường không bắt buộc thì được
    (L19).
  - Nâng trạng thái thì đi qua phần cuối của bước đăng (L22).
- `listing_quality(listing) -> int`: gọi `schema.quality_score`. Bot hiện điểm này ở
  `feat_listings.py:~324` (L16).
  - **Không** đổi `utils.completeness_score`, vì bước ghép khách đang dùng nó (`feat_match.py:121`).
    Việc ghép chờ quyết định, xem RM.

**Nơi gọi phải chuyển:**
- Bot:
  - Trong `feat_listings`: `show_detail` (~386), `set_status_cb` (~398), `refresh_listing_cb`
    (~416), `mark_rented` (~434), xoá (~448, ~474), `view_photos` (~516), `add_photos` (~600),
    chuỗi sửa (~742-1028), `mark_query_rented` (~141), và `cmd_edit` (~1060, lọc căn đã xoá).
  - `feat_refresh.rf_action` (~55) và `feat_refresh` (~50).
  - `feat_stale` (~137, ~154): thay `db.touch_listing` bằng `refresh_listing`.
  - `feat_write` (~706, ~740): kiểm chủ bằng `usable_listing`. Tệp này của RL1 và RL3; lượt RL2 chỉ
    được sửa hai chỗ này, nên cả ba lượt chạy nối tiếp.
- Web: `api.update_listing` (~297), `api.set_status` (~409), `api.refresh_listing` (~422).

**Test đối chiếu** (`tests/test_listing_manage_parity.py`):
1. Căn đã xoá: nút "Đánh dấu còn trống" trên tin cũ và `PUT /status submitted` đều từ chối, dòng
   căn không đổi.
2. Căn của B: mọi nút bot trong danh sách trên (dữ liệu nút giả) và mọi route web đều ra "không
   tìm thấy", không dòng nào đổi.
3. Làm mới một căn bằng nút bot và bằng route web: nhật ký làm mới giống nhau, và cảnh báo tốc độ
   xếp hàng ở cùng lần thứ N.
4. Xoá trống số điện thoại: cả hai bên từ chối.
5. Cùng một căn, điểm chất lượng bot hiện bằng điểm web trả.

**Đột biến:**
- Bỏ điều kiện "đã xoá là cuối" → test 1 đỏ.
- Trả một lối của bot về `db.touch_listing` → test 3 đỏ.
- Cho `edit_listing_field` nhận chuỗi rỗng cho số điện thoại → test 4 đỏ.

### RP. Hồ sơ môi giới, gói, nút thông báo

**Đóng dòng:**
- P2, P3, P4, G2, G4, N5: đọc lại.
- P5 (sửa báo cáo: tập trạng thái của bot nằm ở `utils.py:197`, không phải 262).
- G3 (sửa báo cáo: màn web có tự dựng vài dòng quyền lợi từ lượt dùng thử, nên không trống hẳn).

**Hàm dùng chung** (`db/brokers.py`):
- `update_broker_contact(broker_id, field, value) -> None`, ném `FieldError` khi sai.
  - Số điện thoại và Zalo qua `normalize_phone`.
  - Tên tối đa 50, ghi **cả** `name` lẫn `display_name`. Nhờ vậy mẫu tin nhắn cũng đổi theo mà không
    phải sửa `feat_templates.py`.
  - Xưng hô chỉ nhận anh hoặc chị; Facebook tối đa 200 (P2, P3, P4).
- `broker_display_name(broker) -> str`.
- `profile_listing_counts(broker_id) -> {"active", "total"}`: một tập trạng thái chung (P5).
- `premium_request_refusal(broker_id, tier) -> None | {"kind": "not_upgrade"|"pending_exists"|"bad_tier"}`
  (G4).
- `plan_cards() -> list[{tier, price_vnd, benefits_vi, transfer_info}]` (G3).

**Nơi gọi phải chuyển:**
- Bot:
  - `bot.py:_handle_contact_edit` (~542-578).
  - `feat_premium.premium_paid_cb` (~221): luôn gắn gói đã chọn, không mặc định Pro.
  - `feat_premium` (~102-147): dựng thẻ gói từ `plan_cards`.
  - `feat_notify.py:35` và `feat_referral.py:62`: nút `menu:main` đổi sang lệnh mà bot có xử lý
    (N5).
- Web:
  - `update_profile_api` (~606): nhận thêm `zalo` và `facebook`.
  - `get_profile_api` (~590) đọc qua `broker_display_name`.
  - `premium_status_api` (~38-56): sửa khoá `tier` thành `tier_requested` (G2) và trả `plan_cards`.
  - `request_premium_api` (~645).

**Test đối chiếu** (`tests/test_profile_parity.py`):
1. Đổi tên "Khanh" qua bot và qua `PUT /api/profile`: dòng môi giới giống hệt nhau, cả hai cột.
2. Số "abc": cả hai từ chối.
3. Đang gói Max mà xin Pro: cả hai từ chối `not_upgrade`.
4. Đọc trạng thái gói khi có yêu cầu chờ: `tier` = "pro".

**Đột biến:**
- Cho web ghi thẳng `db.update_broker` → test 2 đỏ.
- Bot chỉ ghi cột `name` → test 1 đỏ.

### RL3. Bài đăng

**Đóng dòng:**
- L30, L31, L32: đọc lại.
- L29:
  - Bản rà soát ghi là có chủ ý theo phạm vi 18/10 #1.
  - Quyết định 18/10 #7 ("làm HẾT các màn còn thiếu") và yêu cầu hôm nay thay chỗ đó, nên lượt
    này làm phần máy chủ; nút để U1.

**Hàm dùng chung** (`db/listing_rules.py`):
- `save_post_edit(broker_id, listing_id, lang, text) -> {"ok", "kind": "not_found"|"empty"|"bad_lang"|"tier_required"|"saved", "retranslate": [lang]}`.
  - Từ chối bài rỗng; chỉ nhận 5 thứ tiếng.
  - Tiếng Hàn, Trung, Nga cần Pro (dùng `feature_refusal("fb_multilang")`).
  - Sửa bài tiếng Việt thì trả danh sách thứ tiếng cần dịch lại (L30).
- `read_post(broker_id, listing_id, lang) -> {"ok", "kind", "text"}`: thứ tiếng lạ trả `bad_lang`
  (L31).
- `POST_TARGET_STATUSES`: nháp, chờ bổ sung, đã đăng, chưa chắc, theo bot. Web dùng cùng tập này để
  quyết căn nào có lối vào bài (L32).
- `translate.retranslate_posts(listing_id, langs)`: chuyển từ `feat_write`, cả hai bên gọi chung.
- `generate_post_for(broker_id, listing_id, lang)`: chung cho nút viết bài của bot
  (`feat_write.py:~636-674`) và route mới `POST /api/post/{listing}/generate` (L29).

**Nơi gọi phải chuyển:**
- Bot: `feat_write.handle_edit_post` (~512-594), `feat_write` (~376-378), `on_write_lang`.
- Web: `api.put_post` (~478), `api.get_post` (~468); route mới trong `server.py`.

**Test đối chiếu** (`tests/test_post_parity.py`):
1. Bài rỗng: cả hai từ chối, bài cũ còn nguyên.
2. Gói miễn phí sửa bài tiếng Hàn: cả hai trả `tier_required`.
3. Sửa bài tiếng Việt: cả hai gọi dịch lại đúng các thứ tiếng đã có. Giả lập bộ dịch, đếm số lần
   gọi.

**Đột biến:**
- Bỏ kiểm rỗng → test 1 đỏ.
- Web không gọi `retranslate_posts` → test 3 đỏ.

### RD. Deal và tổng hoa hồng tháng

**Đóng dòng:**
- D1, D2, D5, D12, D13, D14 (phần máy chủ; nút tháng trước để U1), D15: đọc lại.
- D4 (sửa báo cáo):
  - Qua HTTP, web trả 404 đúng (mục 0.1).
  - Hàm dùng chung thì vẫn trả "deal trùng" khi khách là của người khác.
- D6 (sửa báo cáo):
  - Qua HTTP, web đã chặn căn đã xoá.
  - Chỗ hở là bot nhận căn đã xoá, `_deal_line` và `_deal_listing_label` (mới, của lượt 2a) in tên
    căn mà không kiểm chủ, và `suggested_deal_pairs` không kiểm chủ cũng không kiểm đã xoá.
- Phải sau sửa deal 2b.

**Hàm dùng chung:**
- `db/deals.py`: `month_summary(broker_id, month=None) -> {"month": "YYYY-MM", "start", "end", "total_commission_vnd", "fee_paid_vnd", "fee_owed_vnd", "count", "deals": [...]}`.
  - Mốc: đầu tháng giờ Việt Nam tới ngày 1 tháng sau, ở cả hai bên (D13).
  - Số lớn là tổng mọi deal; dòng dưới là phí đã trả / còn nợ (theo quyết định 18/10) (D12).
  - `month` là tham số để xem tháng trước (D14).
  - `deal_month_summaries` của biểu đồ dùng cùng mốc.
- `db/deals.py` `create_deal`:
  - kiểm ngày chốt không ở tương lai, giống `update_deal` (D2);
  - khách không phải của mình thì ném `LookupError` hoặc trả loại `not_found` riêng, không gộp với
    "trùng" (D4).
- `write_core.record_deal`:
  - căn không bắt buộc (D5, theo W6), nhưng nếu có thì phải qua `usable_listing` (D6);
  - trả `not_found` tách khỏi `duplicate_deal`.
- `db/deals.py`: `deal_listing_label(broker_id, deal) -> str`, chỉ in tên căn khi căn là của mình
  (D6).
- Cổng Pro cho màn danh sách deal: `feature_refusal(broker_id, "commission")`, theo Q10 lệnh ghi.

**Nơi gọi phải chuyển:**
- Bot:
  - `feat_deals._send_commission` (~101) và `cms_nav` (~134-139, thêm cổng Pro cho nút chuyển
    tháng, D15) dùng `month_summary` và hiện thêm dòng phí.
  - `_handle_add_deal` (~528-549): cho số dưới 1.000 đi vào `commission_money` để hỏi "ý anh là X
    triệu?" (D1).
  - `deal_pick` (~412) và bước chọn căn: thêm nút "Không gắn căn" (D5).
  - `_deal_line` (~59-75), `_deal_listing_label` (~147-152).
- Web:
  - `list_deals_api` (~470-497) dùng `month_summary` và cổng Pro.
  - `create_deal_api` (~508): bỏ kiểm ngày riêng, đọc `not_found`.

**Test đối chiếu** (`tests/test_deal_parity.py`):
1. Bốn deal trong tháng, hai đã trả phí: số lớn bot gửi bằng `total_commission_vnd` của
   `GET /api/deals`, và hai số phí cũng khớp nhau.
2. Một deal chốt ngày 31 lúc 23:30 giờ Việt Nam: cả hai bên tính vào tháng đó.
3. Gõ "15": cả hai bên hỏi "ý anh là 15 triệu?", không ghi dòng nào.
4. Gọi `write_core.record_deal` với ngày chốt 3 ngày tới: từ chối.
5. Khách của B: `not_found`, không phải `duplicate_deal`.
6. Căn đã xoá: từ chối.
7. Gói miễn phí: `/commission`, nút chuyển tháng và `GET /api/deals` đều bị chặn, cùng loại.

**Đột biến:**
- Web cộng chỉ deal đã trả → test 1 đỏ.
- Bỏ kiểm ngày trong `create_deal` → test 4 đỏ.
- Gộp `None` về "trùng" như cũ → test 5 đỏ.

### RX. Liên môi giới: giữ chỗ, đề xuất, tin báo

**Đóng dòng:**
- X3, X5, X6, X7, X8, X9, X11, X12, H3: đọc lại, không chạy lại.
- X13 (sửa báo cáo: đăng ký ở `bot.py:~1255-1260`).
- Nếu chủ dự án trả lời câu 10 thì làm luôn X10.

**Hàm dùng chung** (`db/match.py`):
- `hold_slot(request_id, broker_id) -> {"kind": "held"|"already"|"full"|"closed"|"expired"|"own"|"debt"|"banned"}`.
  - Đếm chỗ **chỉ theo dữ liệu**, nguyên tử bằng `BEGIN IMMEDIATE`; bỏ phép cộng thêm danh sách
    `_pending_picks` trong bộ nhớ (X3, X9).
  - Kiểm cả nợ phí lẫn lệnh cấm 7 ngày (X11).
- `request_open(request) -> bool`: một định nghĩa duy nhất, theo `status`.
  `close_match_request` ghi luôn `closed_reason` (X7).
- `list_requests_for(broker_id, limit) -> list`: loại yêu cầu đã đóng, của chính mình, đã đủ chỗ.
  Trang chính đếm bằng đúng hàm này (X7, X8, X9, H3).
- `propose_refusal(broker_id, request, listing_ids) -> None | {"kind"}`:
  - yêu cầu đã đóng, không giữ chỗ, nợ phí hoặc bị cấm;
  - căn quá 60 ngày, dùng `freshness_info` có sẵn mà không sửa bộ lọc ghép chung (X5).
- `submit_propose` (web) xếp tin báo `propose_submitted`. Nhánh xử lý hàng đợi trong
  `feat_match.process_outbox_notifications` gửi đúng câu của `_notify_new_response` cũ, khi đủ 3
  thì gửi bản tóm tắt (X6).

**Nơi gọi phải chuyển:**
- Bot:
  - `feat_match.on_group_reply` (~1004-1089) gọi `hold_slot`.
  - `match_request_close` (~565).
  - Gỡ `_parse_mpick_cb`, `_picker_text_kb`, `match_pick_toggle`, `match_pick_cancel`,
    `match_pick_send` cùng phần đăng ký trong `bot.py`.
  - Giữ `_notify_new_response` và `_send_picker_dm` (X12, X13).
- Web: `api.submit_propose` (~829-902), `api.get_propose` (~675), `api.release_propose_slot`
  (~779), `api.get_xbroker_requests`, `api.get_today` (~1005).

**Test đối chiếu** (`tests/test_xbroker_parity.py`):
1. Ba môi giới lần lượt trả lời bài nhóm: cả ba được giữ chỗ.
2. Một người nhả chỗ trên web: người thứ tư giữ được ngay, không cần khởi động lại bot.
3. Yêu cầu đã đóng:
   - bot không cho giữ chỗ;
   - `POST /api/propose` từ chối;
   - danh sách web không còn yêu cầu đó;
   - số đếm trên trang chính giảm.
4. Người đang nợ phí: bot và web cùng từ chối loại `debt`. Người bị cấm: cùng từ chối loại
   `banned`.
5. Gửi đề xuất trên web: hàng đợi có đúng một dòng `propose_submitted`.

**Đột biến:**
- Cộng lại `len(pend)` vào phép đếm → test 1 đỏ ở người thứ ba.
- Bỏ kiểm "đã đóng" trong `propose_refusal` → test 3 đỏ.
- Bỏ lệnh xếp hàng → test 5 đỏ.
- Sửa kèm: `tests/test_high_fixes.py:~793-802` gieo `_pending_picks` và `match_picking`, cần sửa
  theo.

### RV. Lịch xem nhà

**Đóng dòng:**
- V2, V3, V4, V15, V16, V17: đọc lại.
- V10 (sửa báo cáo: còn thêm một lỗi, phép kiểm trùng giờ đếm cả lịch đã huỷ hoặc đã xong).
- V14 (sửa báo cáo: trang web chỉ gọi lịch sắp tới; phần "đã qua" có ở máy chủ nhưng giao diện
  không gọi).
- Đóng kèm V5 phía bot (dòng "giống, cả hai sai"; qua HTTP, phía web đã chặn).
- Nếu chủ dự án trả lời câu 9 thì làm luôn V7.

**Hàm dùng chung** (`write_core.py`):
- `schedule_viewing(...)`, thêm các luật:
  - giờ không quá 5 phút trong quá khứ và không xa hơn 1 năm, chuyển từ `create_viewing_api`
    (~355-359) vào đây (V2, Q4 lệnh ghi);
  - tối đa 3 căn, theo bot (V3);
  - căn không bắt buộc, theo Q4 (V4);
  - mỗi căn phải qua `usable_listing` (V5);
  - trả `overlap_warning`, chỉ xét lịch đang hẹn (V10).
- `close_viewing(broker_id, viewing_id, outcome, note="") -> {"ok", "kind"}`.
  - `outcome` là "cancelled", "done" hoặc "no_show". Riêng "no_show" ghi thành `cancelled` kèm
    ghi chú "Khách không đến", theo quyết định nhắc việc.
  - **Không xoá dòng** (V15, V16).
- `db/viewings.py`: `viewings_overview(broker_id) -> {"upcoming", "awaiting_feedback", "past"}` (V14).
  `client_viewings` phải hiện cả lịch không có căn (V4).
- Cổng Pro cho màn danh sách: `feature_refusal(broker_id, "viewings")`, theo Q10 (V17).

**Nơi gọi phải chuyển:**
- Bot:
  - `feat_viewings.vw_confirm` (~349-373) đọc lời từ chối giờ.
  - Bước chọn căn (~287-304, ~354): cho phép 0 căn.
  - `vw_delete` (~437-445) gọi `close_viewing(cancelled)`.
  - Bước phản hồi (~476-480, ~541-543): nhận lịch không có căn, kết thúc bằng `close_viewing(done)`.
  - `/viewings` (~386-406) dùng `viewings_overview`.
- Web:
  - `create_viewing_api` bỏ kiểm giờ riêng.
  - `list_viewings_api` (~389) thêm cổng Pro.
  - Route mới `POST /api/viewing/{viewing}/cancel` và `/done` trong `server.py`.
- **Báo lượt nhắc việc 2:** các nút `vw:seen`, `vw:noshow`, `vw:cancelrem` phải gọi
  `close_viewing`, không tự viết luật.

**Test đối chiếu** (`tests/test_viewing_parity.py`):
1. Hẹn giờ đã qua 28 giờ: bot `vw_confirm` và `POST /api/viewings` đều từ chối, không thêm dòng.
2. Hẹn 4 căn: cả hai từ chối.
3. Hẹn không có căn: cả hai lưu, và lịch hiện trong hồ sơ khách ở cả hai bên.
4. Huỷ bằng nút bot và bằng route web: dòng còn lại với `status = cancelled`, hai dòng giống nhau.
5. Gói miễn phí xem danh sách: cả hai bên chặn, cùng loại.

**Đột biến:**
- Cho `vw_delete` gọi lại `db.delete_viewing` → test 4 đỏ.
- Bỏ kiểm giờ trong `schedule_viewing` → test 1 đỏ ở **cả hai** bên.

### RS. Gửi căn cho khách và trang chia sẻ

**Đóng dòng:**
- S2, S5, S6, S7, S8, S13, S14, S17, C30: đọc lại.
- S3 (sửa báo cáo: qua HTTP web đã chặn căn đã xoá và khách của người khác; chỗ hở là bot và
  hàm gọi thẳng).
- S10 (đọc lại; thêm: máy chủ không giới hạn độ dài tiêu đề).
- S12 (sửa báo cáo: màn ghép khách có khoá chống bấm hai lần ở giao diện; lối thẻ căn thì không).
- Nếu chủ dự án trả lời câu 8 thì làm luôn S1, S9.

**Hàm dùng chung** (`db/send_rules.py`):
- `SEND_MAX_LISTINGS = 4`.
- `send_refusal(broker_id, listing_ids, client_id=None) -> None | {"kind": "tier_required"|"too_many"|"no_valid_listings"|"not_found", "text_vi"}`.
  - Bắt buộc Pro, **không còn lượt dùng thử** cho việc này (S5, S7).
  - Tối đa 4 căn (S2).
  - Căn phải qua `usable_listing` và đang ở trạng thái mà trang công khai hiện được (S3). Danh sách
    chọn của bot sẽ không còn căn nháp; xem mục 3, ghi chú cuối.
- `record_sent_to_client(broker_id, client_id, listing_ids, *, source) -> None`. Tách nguyên văn từ
  `feat_sendclient.s2c_sent` (~497-527):
  - `record_sent_listings`;
  - `link_listing` từng căn;
  - trạng thái "đã gửi";
  - `touch_contact`.
  Cả hai bên gọi mỗi lần gửi có gắn khách (S8, C30).
- `share_list(broker_id, client_id=None) -> [{token, url, active, cancelled, expired, views, bookings}]`
  và `cancel_share(broker_id, token)` (S13, S14).
- Tiêu đề trang tối đa 100 ký tự; để trống thì máy chủ điền "Gợi ý nhà cho thuê" (S10).
- Khách báo sai tiện ích có loại tin riêng, đi qua công tắc thông báo (S17).

**Nơi gọi phải chuyển:**
- Bot:
  - `bot.py:~1191-1199`: cổng gọi `send_refusal`, và lối `client:send` cũng phải qua cổng.
  - `feat_sendclient._candidates` (~167), `s2c_toggle` (~230-250, kiểm căn có trong danh sách
    chọn), `s2c_sent`.
  - `feat_clients.client_send_listing` (~1748).
  - `feat_shares.cmd_shares` hiện lượt xem và lượt đặt.
  - `feat_notify.notify_new_booking` (~171-183).
- Web:
  - `api.create_share` (~556): bỏ `require_trial` và `use_trial`; gọi `send_refusal` và
    `record_sent_to_client`; trả `error_vi` (S6).
  - `api.list_shares` (~588).
  - Route mới `POST /api/share/{share}/cancel`.
  - `POST /api/share` thêm `idempotent=True` (S12).
  - `webapp/share.py:~407-413` dùng loại tin riêng.

**Test đối chiếu** (`tests/test_send_parity.py`):
1. Gói miễn phí: bot `s2c_start`, bot `client:send` và `POST /api/share` đều từ chối
   `tier_required`; không có dòng chia sẻ, dòng khách không đổi, lượt thử không bị trừ.
2. Gói Pro gửi 5 căn: cả hai từ chối `too_many`.
3. Gói Pro gửi 2 căn cho khách: dòng khách ở hai bên giống hệt nhau (`sent_listings`,
   `viewed_listings`, trạng thái "đã gửi", có `last_contact_at`).
4. Căn đã xoá hoặc căn của B: cả hai từ chối.
5. Cùng `Idempotency-Key` gửi hai lần: chỉ một trang.
6. Huỷ trang trên web: bot `/shares` ghi "(đã huỷ)", web trả `cancelled = true`.

**Đột biến:**
- Bỏ lời gọi `record_sent_to_client` trong `api.create_share` → test 3 đỏ.
- `SEND_MAX_LISTINGS = 99` → test 2 đỏ.
- Gọi lại `require_trial` → test 1 đỏ.

### RH. "Hôm nay" (chờ câu 7)

**Đóng dòng:** C29, H2, sau khi chủ dự án chọn.

**Hàm dùng chung** (`db/today.py`):
- `followup_clients_for(broker_id, limit=10)`.
- `listings_to_refresh(broker_id, limit=10)`.

**Nơi gọi phải chuyển:**
- Web: `api.get_today` (~917, ~979-996).
- Bot: hiện chưa có bản tin chạy thật (H1). **Báo lượt nhắc việc 3A và 3B:** bản tin sáng, trưa,
  tối và nhắc tồn phải gọi hai hàm này, không gọi `stale_clients` hay `stale_listings` cũ.

**Test đối chiếu** (`tests/test_today_parity.py`): bốn khách như bản rà soát; tập khách web trả
bằng tập khách bản tin bot đưa vào.

**Đột biến:** cho web gọi lại `followup_clients(quiet_days=5)` → đỏ.

### U1. Giao diện mini app

**Đóng dòng:**
- L23: thêm ô phường theo danh mục phường đã quyết. Làm sau khi danh mục phường đầy đủ có nguồn
  được commit.
- S11: sau khi gửi, hiện nút "Hẹn xem" mở form lịch cho đúng khách đó.
- P1: màn sửa hồ sơ, có Zalo và Facebook.
- G1: màn xin nâng cấp, thẻ gói từ `plan_cards`.
- R2: trang giới thiệu riêng theo bản đồ điều hướng.
- C24: form cho xoá thời hạn thuê, gửi giá trị rỗng.

**Phần giao diện của các lượt trên:**
- RL2: nút đổi trạng thái và làm mới (L24).
- RL1, RS: hiện `error_vi` thay mã lỗi tiếng Anh (L3, S6).
- RS: danh sách link có nhãn đã huỷ / hết hạn và nút huỷ (S13).
- RV: nút huỷ và xong lịch, mục lịch đã qua (V15, V14).
- RD: nút xem tháng trước, và số lớn kèm dòng phí (D14, D12).
- RX: tên mục liên môi giới phải nói rõ là yêu cầu gửi tới (X8).
- RC1: nhãn trạng thái lấy từ máy chủ, và lời mời ghi hoa hồng khi đổi sang đã ký hoặc đã thuê (C21,
  C20).

**Ràng buộc:** theo CLAUDE.md của repo. Đủ bốn trạng thái mỗi màn; MainButton chỉ ở màn chi tiết
hoặc form; thao tác không hoàn tác được thì hỏi bằng `showConfirm`; cập nhật bản đồ trang và đếm
chạm. Đây không phải test đối chiếu mà là cổng giao diện ở cuối CLAUDE.md. Theo bộ nhớ chọn mô
hình, nên giao Sonnet.

### RM. Ghép khách với căn (CHỜ QUYẾT ĐỊNH)

**Đóng dòng:** C1, C2, C3, C4, C5, C9, C10, C17, C18, X4, X14.
- Đọc lại: C1, C2, C3, C4, C5, C17, X4, X14.
- C9: sửa báo cáo. Qua HTTP, căn đã xoá bị 404; phần thiếu lọc cứng và thiếu độ mới là thật.
- C10: đọc lại, thêm: chính web cũng không nhất quán, `submit_propose` lưu điểm chưa nhân độ mới.
- C18: sửa báo cáo một phần. Bộ đọc của bot có tìm phường trước; chuyện chữ "Hoà" chưa ai kiểm.
- Đóng kèm C8 (điểm chạm trần 100), dòng "giống" nằm ngoài 120 dòng.

**Hai phương án chờ quyết** (bản so trên dữ liệu thật đang làm):
- **A.** Cả hai dùng cách của web: lọc cứng, chấm điểm, nhân độ mới, chấm hết rồi mới cắt, mặc định
  ẩn căn quá 60 ngày.
- **B.** Cả hai dùng cách của bot: lọc bằng truy vấn, xếp theo từ khoá và độ đầy đủ, nhận cả căn
  nháp và chờ bổ sung, có lọc ngân sách tối thiểu.

Dù chọn A hay B, bot hiện vẫn **cắt 5 căn mới nhất trước khi xếp hạng** (C5). Đây là lỗi; cả hai
phương án đều phải xếp hạng rồi mới cắt.

**Hàm dùng chung** (`db/matching.py`):
- `client_matches(broker_id, client, *, include_stale=False, limit=30) -> [{listing, score, freshness}]`.
- `listing_clients(broker_id, listing, limit=20)`.
- `responder_candidates(responder_id, request)`.

Cùng một điểm cho mọi lối (api-coverage §7 Q4 đã quyết "một điểm chung").

**Nơi gọi phải chuyển:**
- Bot: `feat_clients._match_hits_content` (~1443), `feat_sendclient._candidates`,
  `feat_match._responder_candidates` (~225), `notify_matching_brokers` (~699),
  `on_group_reply` (~1066).
- Web: `api.get_client_matches` (~229), `api.get_listing_clients` (~263), `api.get_propose`,
  `api.submit_propose` (lưu điểm đã nhân).
- Bot có thêm lối "khách hợp với căn này" (C9). Ghép ngay sau khi tạo khách và nút đăng nhóm khi
  không có căn hợp đi vào màn web chi tiết khách (C17).

**Test đối chiếu** (`tests/test_match_parity.py`):
1. Một khách, 13 căn như bản rà soát: danh sách mã căn có thứ tự, bot bằng web.
2. Căn tốt nhất không nằm trong 5 căn mới nhất: vẫn đứng đầu ở cả hai bên.

**Đột biến:** trả về kiểu "LIMIT 5 rồi mới xếp" → test 2 đỏ.

---

## 3. Những chỗ chủ dự án phải chọn (dạng câu hỏi popup)

Mỗi câu có hai hành vi, không cái nào là lỗi rõ ràng. Mỗi câu kèm khuyến nghị và lý do.

1. **L1. Khu vực có bắt buộc khi thêm căn không?**
   - A: bắt buộc ở cả hai; bot hỏi thêm khi thiếu.
   - B: không bắt buộc ở cả hai; web cho bỏ trống.
   - **Khuyến nghị A.** Ghép khách lọc cứng theo quận, nên căn không khu vực không bao giờ được ghép.
2. **L4, L15. Căn thiếu ảnh sau 2 câu hỏi của bot thì sao?**
   - A: chờ bổ sung ở cả hai, chưa đăng, chưa sinh bài.
   - B: bot vẫn đăng không ảnh, web cũng cho đăng.
   - **Khuyến nghị A.** Q2 lệnh ghi đã chọn "căn web thiếu ảnh = chờ bổ sung **như bot**", tức là
     tiền đề lúc quyết cho rằng bot cũng chờ. Đo lại thì bot đang đăng không ảnh.
3. **L18. Bot có sửa được các trường mà web sửa được không** (loại nhà, phòng tắm, số tháng cọc,
   ngày trống)?
   - A: bot thêm 4 trường của form web; cả hai cùng một danh sách trường.
   - B: giữ bot 8 trường.
   - **Khuyến nghị A.** Hai bên chung một danh sách thì không có trường "chỉ sửa được ở một nơi".
4. **L33. "Còn trống" gồm những căn nào?**
   - A: chỉ căn đang đăng (đã đăng + chưa chắc); căn nháp và chờ bổ sung có bộ lọc riêng "Chờ bổ
     sung" ở cả hai.
   - B: gồm cả nháp và chờ bổ sung như bot.
   - **Khuyến nghị A.** Chữ "còn trống" nghĩa là đang chào thuê được. Hiện có 4 căn web đang chờ mà
     bot báo là còn trống.
5. **C7. Ghép khách tự động có cần Pro không?**
   - A: cần Pro ở cả hai; gói miễn phí chọn tay.
   - B: miễn phí ở cả hai.
   - **Khuyến nghị A.** Bảng gói hiện ghi tính năng này là Pro. Q10 chỉ nói về màn danh sách nên
     không áp vào đây.
6. **C23. Xoá khách.**
   - A: web cũng xoá được (hỏi lại bằng `showConfirm`); lịch xem và deal giữ tên đã chép; yêu cầu
     liên môi giới đang mở của khách thì đóng.
   - B: bỏ xoá hẳn, thay bằng chuyển sang "Đã huỷ" ở cả hai.
   - **Khuyến nghị B.** Xoá hẳn đang để lại lịch xem, deal, trang chia sẻ và yêu cầu liên môi giới
     trỏ vào một khách không còn tồn tại (đọc lại: không có khoá ngoại nào bật).
7. **C29, H2. "Hôm nay" đếm thế nào?**
   - Khách cần theo dõi:
     - A: im lặng quá 3 ngày tính theo lần liên lạc cuối, cộng khách gấp;
     - B: như web hiện nay, im lặng quá 5 ngày tính theo lần sửa, hoặc khách gấp.
   - Căn cần làm mới:
     - A: căn đang đăng quá 14 ngày chưa xác nhận;
     - B: 4 trạng thái trong 7 ngày.
   - **Khuyến nghị A cho khách, A cho căn.** "Liên lạc cuối" là thứ môi giới thật sự làm. Sửa hồ sơ
     không phải là liên lạc. Căn chưa đăng thì chưa có gì để làm mới.
8. **S1, S9. Bot có tạo trang chia sẻ `/s/...` không?**
   - A: có; đoạn chữ 5 thứ tiếng kèm đường dẫn trang, hạn 30 ngày như web.
   - B: giữ bot chỉ có đoạn chữ, web chỉ có trang.
   - **Khuyến nghị A.** Lượt xem và lượt đặt lịch của khách chỉ đo được qua trang.
9. **V7, D3. Lịch xem và deal có được ghi cho khách chưa có hồ sơ (chỉ gõ tên) không?**
   - A: không; bắt buộc chọn khách ở cả hai, như bot.
   - B: được ở cả hai, như đặc tả lệnh ghi (một trong `client_id` hoặc `client_name`); bot thêm lối
     gõ tên.
   - **Khuyến nghị A.** Deal không gắn khách thì không chặn trùng được (luật trùng cần cả khách lẫn
     căn), và cũng không tự chuyển khách sang "đã thuê".
10. **X10. Đồng hồ 60 phút của chỗ giữ.**
    - A: mỗi chỗ có giờ hết riêng; hết giờ mà chưa gửi thì tự nhả chỗ và báo "slot mở lại".
    - B: bỏ đồng hồ; chỗ chỉ mất khi người giữ tự nhả.
    - **Khuyến nghị A.** Câu báo 410 hiện đang hứa "slot đã chuyển cho người tiếp theo" mà không có
      mã nào làm việc đó. Chọn B thì phải sửa câu đó.
11. **L27 (phụ). Làm mới tin có đẩy căn lên đầu danh sách không?**
    - A: không; chỉ đẩy ngày xác nhận, như web.
    - B: có; đẩy ngày tạo như bot, ở cả hai.
    - **Khuyến nghị A.** Đẩy ngày tạo làm mất ngày đăng thật và là đường cho việc làm mới ảo mà luật
      16/10 muốn chặn. Phần nhật ký và kiểm tốc độ làm mới thì làm dù chọn gì.

**Ghi chú, không cần hỏi.** Một số chỗ tôi đã chọn theo nguyên tắc "luật của bot cho mọi giới hạn,
trừ khi đặc tả đã quyết khác", để danh sách câu hỏi ngắn:
- tối đa 3 căn mỗi lịch xem;
- ghi chú khách tối đa 4.000 ký tự;
- danh sách gửi khách bỏ căn nháp, vì trang công khai không hiện căn nháp;
- chỉ ghi giờ liên lạc khi trạng thái khách thật sự đổi;
- nhãn "Đã thuê" thay cho "Hoàn thành".

Chủ dự án muốn khác ở chỗ nào thì nói, lượt tương ứng sửa một hằng số.

---

## 4. Những dòng tôi coi là có chủ ý hoặc không đáng đổi (chờ chủ dự án xác nhận)

| Dòng | Lý do giữ |
|---|---|
| L2 | Bot lưu nháp rồi hỏi lại, web báo đỏ từng ô. Theo listing-quality §2.1: một bên là hội thoại, một bên là form; kết quả lưu vẫn qua cùng bộ kiểm. |
| L6 | Web cứ lưu, quét trùng theo mã ảnh sau (18/10 #2). Lưu ý: lưới quét theo mã ảnh hiện không chạy (L8), RL1 phải sửa chỗ đó, nếu không quyết định này không có tác dụng. |
| L12 | Dấu vân nội dung khác nhau (bot tính từ chữ + ảnh, web từ các trường), đã ghi nhận ở W1. Mã ảnh mới là thứ dùng để quét trùng giữa hai bên. |
| D11 | Phí nền tảng: bot trả lời ngay trong chat; web xếp hàng đợi để bot gửi vào chat, vì web không nhắn Telegram được. Nội dung giống nhau (đọc lại). Dòng hàng đợi dư là cách web tới được Telegram, không phải luật khác. |
| D18 | Trả phí (gửi ảnh bill, admin duyệt) chỉ qua bot, theo Q1 và W6. |
| X2 | Giữ chỗ chỉ bằng cách trả lời bài trong nhóm Telegram, theo Q12 = B. Web chỉ xem và đề xuất. |
| N3 | Nút "Tắt" ngay trong tin báo là nút của tin Telegram. Web có màn công tắc riêng, dùng cùng 4 khoá. |

Ngoài bảng, có hai phần nhỏ trong các dòng đã xếp vào lượt mà tôi giữ khác nhau:
- Bot ghi vạ khi vượt giới hạn tin mỗi giờ, web thì không (Q7 lệnh ghi; trong RL1).
- Gõ "hủy" trong bot là lệnh huỷ bước, nên không lưu được ghi chú có nội dung đúng chữ "hủy" (quy ước
  chung của bot; trong RC1).

---

## 5. Đếm đối chiếu

Danh sách 90 dòng "khác" gồm hai phần:
- 86 dòng ghi "Khác" trong bảng rà soát;
- 4 dòng ghi "giống X, khác Y" mà môi giới thấy hai kết quả khác nhau: **L15, C13, D1, V14**.

Bản rà soát không nêu tên 4 dòng này; tôi dựng lại theo luật nó ghi ở mục "Kết luận". Các dòng
"giống X, khác Y" còn lại (D9, D10, N2, G5) tôi coi là giống, vì môi giới thấy cùng một kết quả.

| Nhóm | Dòng | Số |
|---|---|---|
| Kế hoạch mẫu tin nhắn | T1, T2, T4, T8 | 4 |
| Kế hoạch nhắc việc (bản tin) | H1 | 1 |
| RL1 | L3, L5, L7, L9, L10, L13, L14, L17 | 8 |
| RL2 | L16, L19, L20, L21, L24, L25, L26, L27, L28, L35 | 10 |
| RL3 | L29, L30, L31, L32 | 4 |
| RC1 | C12, C13, C14, C19, C20, C21, C26, C27 | 8 |
| RD | D1, D2, D4, D5, D6, D12, D13, D14, D15 | 9 |
| RV | V2, V3, V4, V10, V14, V15, V16, V17 | 8 |
| RS | S2, S3, S5, S6, S7, S8, S10, S12, S13, S14, S17, C30 | 12 |
| RX | X3, X5, X6, X7, X8, X9, X11, X12, X13, H3 | 10 |
| RP | P2, P3, P4, P5, G2, G3, G4, N5 | 8 |
| U1 | L23, S11, P1, G1, R2, C24 | 6 |
| **Cộng các lượt** | | **88** |
| Chờ quyết định ghép (RM) | C1, C2, C3, C4, C5, C9, C10, C17, C18, X4, X14 | 11 |
| Chủ dự án chọn (mục 3) | L1, L4, L15, L18, L33, C7, C23, C29, H2, S1, S9, V7, D3, X10 | 14 |
| Có chủ ý (mục 4) | L2, L6, L12, D11, D18, X2, N3 | 7 |
| **Tổng** | 88 + 11 + 14 + 7 | **120** |

Sửa/xoá deal (lượt 2a/2b) không đóng dòng nào trong 120 dòng này. Nó đóng D16 và một phần D17, cả
hai thuộc nhóm "giống". Nó giúp một phần D2 và D4, nhưng chỉ ở đường sửa, không ở đường tạo; RD vẫn
phải làm hai dòng đó.

Dòng "giống" nằm ngoài 120 dòng nhưng được đóng kèm:
- L8 (RL1);
- L22 (RL2);
- V5 phía bot (RV);
- T3 (mẫu tin nhắn);
- C8 (RM).

Dòng còn thiếu: **không có**. Tôi đã chạy một script so tập 120 mã trong bảng trên với tập mã trích từ
bản rà soát. Kết quả: không thiếu mã nào, không thừa mã nào, không mã nào bị tính hai lần.

---

## 6. Chưa kiểm

- L8 (script tải ảnh không có trên máy): chỉ theo báo cáo, phải `ls` lại trước khi giao RL1.
- C18, chuyện chữ "Hoà" bị bỏ: chưa ai kiểm.
- Các phép chạy của X5, X7, X9, X10, X11: lượt đọc lại chỉ lần theo code, không chạy lại.
- Telegram có chặn dữ liệu nút giả mạo không (ảnh hưởng L20 và bước chọn căn của lịch xem): chưa
  kiểm. RL2 vẫn kiểm chủ ở máy chủ của bot, bất kể câu trả lời.
- Số dòng `~` trong tài liệu là số đọc lúc viết. Lượt sửa deal 2a đang đổi `feat_deals.py`,
  `bot.py`, `utils.py`, `write_core.py`, nên Codex phải tìm theo tên hàm, không theo số dòng.
- Đây không phải lượt quét cạn. Mỗi nhóm do một lượt đọc riêng làm, nên có thể còn chỗ lệch chưa ai
  nghĩ tới.
