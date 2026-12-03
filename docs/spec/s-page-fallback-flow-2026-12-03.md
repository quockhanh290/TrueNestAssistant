# Đặc tả thiết kế: khách không ưng căn trên /s/ → xem kho MG → nhập nhu cầu thành khách TrueNest (03/12/2026)

Chỉ đo + thiết kế, chưa có code, chưa có test. Đo trên nhánh `worktree-agent-af55ed8bd73c5339c` (gốc main `a4eead1b`).
Câu chữ mới ở §6, tất cả **CHỜ DUYỆT**.
Nguồn ý: Khanh 03/12 (không chọn "điền sẵn nhu cầu ±20%"):
> «nếu môi giới gởi căn cho khách, mà khách ko thích thì cho khách xem kho căn của môi giới (tính năng premium), sau khi coi xong mà vẫn ko có dc căn nào vừa ý thì có phần nhập nhu cầu để tìm thêm căn, lúc này sẽ tính là khách từ hệ thống truenest, đồng thời báo với môi giới đã gởi căn … đồng thời báo cho các môi giới có căn hợp coi như đó là khách của truenest»

Khanh bổ sung 03/12: **căn tương tự (việc 7 phía MG, việc 8 trên /s/) chỉ lấy từ kho của chính MG đó.** Không lấy kho TrueNest, liên MG hay /kho công khai. Căn của MG khác chỉ xuất hiện ở bước (c), khi khách đã nhập nhu cầu và thành khách TrueNest.

## 1. Hiện trạng đã đo (tệp:dòng)

| Chủ đề | Hiện trạng | Tệp:dòng |
|---|---|---|
| Gói premium của MG | 2 gói `free` / `premium` (`pro`, `max` là tên cũ, quy về `premium`). Kiểm bằng `gate.feature_refusal(broker_id, feature)` tra bảng `FEATURE_TIER`; tính năng không có trong bảng thì mặc định cần `premium` | `db/brokers.py:181-182`; `db/gate.py:40-52`, `:344-354` |
| Số MG premium | DB bot Windows (chỉ đọc): 5 MG, **5 free, 0 premium**. DB staging chưa đọc | đo 03/12 |
| /kho công khai | `GET /kho`, `/kho/{entry}`, `/api/kho`; gộp căn của mọi MG thành một thẻ mỗi căn thật. Bộ lọc: giá, phòng, sắp xếp. **Không có lọc theo một MG** | `webapp/server.py:571-572`; `webapp/kho_public.py:166-180`; `db/public_stock.py:90-98`, `:128` |
| /kho → bot khách | Deep link `t.me/<bot>?start=k_<code>` → `on_start` → nháp điền sẵn từ căn (`draft_fields_from_home`: ngân sách làm tròn lên triệu, phòng, khu) → khách bấm Đăng → `submit_draft`, ghim căn (`pin_home`), ghi nguồn kho (`kho_metrics.link_request`) | `webapp/static/kho/kho-data.js:299-303`; `renter/feat_renter.py:885-899`, `:849-883`; `renter/renter_rules.py:356-380`, `:323-353` |
| Nhập yêu cầu ở Ember | `submit_draft` cần đủ 3 trường: ngân sách, phòng, khu (`missing_steps`). `create_request` gắn với `renter_telegram_id`, mỗi khách 1 yêu cầu mở, giới hạn trong 7 ngày | `renter/renter_rules.py:224-233`, `:323-353`; `db/renter.py:511-530` |
| Yêu cầu tới MG khác | `renter_scan.bridge_request` tạo `match_request` thuộc chủ ảo `PLATFORM_BROKER_ID=-900000001`, khách ảo `renter-client:<rid>`. `refresh_leads` xếp hàng tin `renter_lead` cho MG có căn hợp; chữ tin dựng bằng `renter_post.build_broker_post`: không danh tính, không nguyên văn | `db/renter_scan.py:14-30`, `:262`; `db/renter.py:22-23`; `renter/renter_post.py:99-111` |
| Ai được nhận tin khách | Yêu cầu chủ ảo: mọi MG đều nhận. Yêu cầu do MG đăng: premium nhận; MG free nhận trong lượt thử `xbroker_match` | `db/matching.py:865-881` |
| Khách TrueNest + phí | Deal tính "truenest" khi MG có `renter_contact_intents` đã mở số (`contact_released_at`) trong 90 ngày (`TRUENEST_FEE_WINDOW_DAYS`) và khách hoặc căn khớp. Phí = `TRUENEST_FEE_RATE` 0,30 × hoa hồng, chỉ khi `TRUENEST_FEE_ENABLED` (mặc định **tắt**) và không ở chế độ thử (chế độ thử: ghi "phí bóng") | `db/deal_source.py:14-57`, `:60-75`, `:101-120`; `db/settings.py:74-80` |
| Intent sinh ra lúc nào | Khách TrueNest chọn giờ xem trong Ember → `renter_contact_intents` (pending) + tin `renter_viewing_ask` cho MG; MG nhận → mở số → tạo/gắn hồ sơ khách ở MG (khớp số với khách sẵn có thì gắn vào khách cũ) | `renter/renter_schedule.py:525-545`, `:911-922`, `:1038-1060` |
| Chủ khách | Khách /s/ thuộc MG sở hữu trang: trang gắn khách → khách đó; không thì khớp số với khách mở của MG; không thì khớp Telegram qua intent; không thì tạo mới | `db/share.py:408-430`, `:387-402` |
| Nguồn khách | **Không có cột nguồn** trong `clients` (việc 7a đề xuất thêm) | `db/clients.py:21-45` |
| XBROKER đăng tìm liên MG | MG đăng yêu cầu cho khách của mình (`post_xbroker_request`). Cần khách có tiêu chí (`not_matchable`) và qua giới hạn đăng; tin `xbroker_lead` tới MG khác. Khách vẫn là khách của MG đăng | `db/xbroker.py:204-262` |
| Tín hiệu "không ưng" trên /s/ | **Không có.** /s/ chỉ có: xem trang (`view_count`), bấm liên hệ (`/contact`), đặt lịch, huỷ lịch, báo tin sai. **Shortlist / Bỏ qua chỉ có ở màn Đề xuất trong mini app Ember**, không có trên /s/ | `webapp/server.py:555-569`; `webapp/server.py:498-501`; `db/renter.py:149-155` (`renter_shortlist`) |
| Khách không có Telegram | Mọi yêu cầu Ember gắn `renter_telegram_id`. Luồng khách web không Telegram (KHOWEB) đang gác | `db/renter.py:511`; bộ nhớ dự án "KHOWEB đang gác 24/11" |
| Dữ liệu thật để ước lượng | DB Windows: 12 trang /s/ (5 có lượt xem), 12 yêu cầu Ember, 7 intent, 18 khách. Toàn là dữ liệu thử, **không dùng để ước lượng hành vi khách** | đo 03/12 |

## 2. Luồng đề xuất (3 bước)

```
/s/ (căn MG gửi) ──► [việc 8] Căn tương tự (≤3, kho của chính MG, mọi gói)
      │
      ├─ MG premium ──► (b) «Xem tất cả căn của MG» trên chính /s/ (kho của chính MG)
      │
      └─ (a) nút «Chưa ưng căn nào?» ──► (c) Ember: nháp nhu cầu điền sẵn ──► khách bấm Đăng
                                                    │
                                     ┌──────────────┴──────────────┐
                              báo MG gốc (N1)            yêu cầu TrueNest → tin renter_lead tới MG có căn hợp
```

### (a) Tín hiệu "không ưng"
- **Đề xuất: nút rõ ràng `F1` «Chưa ưng căn nào?»**, đặt cuối danh sách /s/ (sau căn MG chọn + căn tương tự) và cuối mỗi chi tiết căn. Một chạm.
- Không suy từ "mở trang mà không đặt lịch": đo được nhưng nhiễu (khách có thể gọi MG trực tiếp; nút Gọi/Zalo trên /s/ là `/contact`, đếm được nhưng không biết kết quả).
- Ghi sự kiện `share_events(token, kind='not_interested', at, tg_user_id NULL)` để đếm phễu (không phải dữ liệu nghiệp vụ trên máy khách).

### (b) Khách xem kho căn của MG trên /s/
- **Ở ngay trang /s/**, không dắt sang /kho: /kho không lọc được theo MG (`kho_public.py:166-180`), lại gộp căn của nhiều MG, sẽ lộ MG khác trước bước (c).
- Nội dung: mọi căn đang gửi được của MG sở hữu trang (`send_rules.send_listing_options` khi không truyền khách: gửi được, chưa cũ, chưa thuê/xoá), trừ căn đã có trên trang. Thẻ và luật lộ thông tin giống thẻ /s/ (`_facts`). Phân trang 10 căn, lọc nhanh theo giá/phòng.
- Đặt lịch căn trong kho: dùng lại `_booking_form`. Máy chủ chỉ nhận `listing_id` thuộc MG sở hữu trang và gửi được (mở rộng luật `listing_ids ∪ suggested_ids` của việc 8 §7.3).
- **Gói:** tính năng mới `s_stock` trong `FEATURE_TIER` = `premium`; kiểm theo **MG sở hữu trang**, ở máy chủ, lúc render.
- MG free: không có (b). Khách thấy việc 8 (≤3 căn tương tự, mọi gói) rồi tới (a). Không hiện chữ "nâng gói" cho khách (khách không cần biết gói của MG).

### (c) Khách nhập nhu cầu → khách TrueNest
- **Đề xuất: dùng lại luồng nhập yêu cầu của Ember**, không làm form mới trên /s/. Lý do: yêu cầu, đề xuất, Shortlist/Bỏ qua, đặt giờ, mở số và luật phí đều dựa trên `renter_requests.renter_telegram_id` (`db/renter.py:511`); form trên /s/ sẽ phải làm lại cả chuỗi đó cho khách không danh tính.
- Nút `F1` → `F2` (giải thích + đồng ý) → deep link `t.me/<bot khách>?start=s_<mã>` (cùng cơ chế mã một lần, lưu băm, hết hạn của việc 5 `bk_`; mã `[a-z0-9_]{1,64}`).
- `on_start` nhánh `s_`: máy chủ đọc mã → trang /s/ gốc → dựng nháp như `/kho` (`draft_fields_from_home` của căn đầu trang, cùng luật làm tròn); khách sửa trong luồng nháp hiện có, bấm Đăng → `submit_draft`.
- Ghi nguồn: bảng nối `renter_request_origins(request_id, share_token, origin_broker_id, created_at)`. Yêu cầu là **yêu cầu TrueNest** (chủ ảo `PLATFORM_BROKER_ID`, như mọi yêu cầu Ember), nên MG khác nhận qua `renter_scan` sẵn có và phí theo `deal_source` sẵn có. Không viết đường phân phối mới.
- **Báo MG gốc** (`N1`, tin bot MG, qua `send_queue`): khách không chọn căn nào trong N căn đã xem trên trang của MG + tóm tắt nhu cầu (`build_broker_post` summary, không danh tính) + nút mở trang /s/ đó. Gửi một lần cho mỗi yêu cầu.
- **Báo MG có căn hợp:** tin `renter_lead` hiện có (`build_broker_post`), thêm dòng `N2` "Khách TrueNest" chỉ khi phí đang bật (`fee_charging_now()`), để không hứa phí khi đang thử.
- Khách đã có yêu cầu mở trong Ember (`already_open`): không tạo yêu cầu mới, hỏi gắn nguồn /s/ vào yêu cầu đang mở (theo mẫu `khostart_has_request` / `rb:kp`, `renter/feat_renter.py:862-868`).

## 3. Điểm Khanh phải quyết (mỗi điểm có đề xuất + lý do)

**ĐÃ QUYẾT (Khanh 03/12): theo đúng các đề xuất dưới đây.**
- Điểm 1–2: MG gốc giữ khách, gửi căn tiếp được. MG gốc chốt căn hợp nhu cầu mới trong 90 ngày thì **không tính phí**: `fee_terms` trả `own_client` khi `renter_request_origins.origin_broker_id == broker_id`.
- Điểm 6/8: MG premium cho khách xem cả kho của MG ngay trên /s/ (`s_stock`). Mọi gói đều có 3 căn tương tự, rồi tới F1.
- Điểm 4: F1 dẫn sang Ember. Khách không dùng Telegram thấy dòng F4 mời liên hệ MG gốc. Lượt này không làm form web.
- Điểm 3, 5, 9, 10 giữ mặc định:
  - số khách lộ theo luật Ember;
  - N1 không kèm số, không kèm tên;
  - F2 ghi rõ nhu cầu tới MG khác;
  - mỗi trang + mỗi Telegram một lần F1;
  - giới hạn tần suất chống lách.
- Câu chữ §6 vẫn CHỜ DUYỆT (lượt 4).

1. **MG gốc có còn giữ khách không, có gửi căn tiếp được không?**
   Đề xuất: giữ. Hồ sơ khách ở MG gốc (nếu có) không đổi; MG gốc gửi tiếp /s/ mới được. Yêu cầu TrueNest là một đường song song, không xoá quan hệ cũ.
   Lý do: `clients` thuộc MG (`db/share.py:408-430`), còn yêu cầu Ember thuộc chủ ảo; hai bên vốn tách rời, không phải gỡ dữ liệu.
2. **MG gốc có căn hợp nhu cầu mới thì có tính phí 30% không?**
   Đề xuất: **không** tính trong 90 ngày (cùng cửa sổ `TRUENEST_FEE_WINDOW_DAYS`): khách tới từ trang của MG gốc.
   Cách làm: `fee_terms` trả `own_client` khi `renter_request_origins.origin_broker_id == broker_id`.
   Lý do: hiện `truenest_link` (`db/deal_source.py:47-57`) sẽ tính TrueNest cho cả MG gốc khi số được mở qua Ember, tức MG gốc bị phạt vì đã gửi link.
3. **Số khách lộ cho ai, lúc nào?**
   Đề xuất: giữ luật Ember: MG khác chỉ thấy số sau khi khách chọn giờ và MG nhận (`renter_schedule.py:1038-1060`). MG gốc **không** nhận số mới qua N1 (nếu khách đã đặt lịch /s/ thì MG gốc đã có số theo luật /s/). N1 không có tên Telegram của khách.
4. **Khách không có Telegram (mở /s/ bằng trình duyệt)?**
   Đề xuất: lượt này chỉ hỗ trợ khách có Telegram. Khách không có Telegram thấy F2, kèm dòng `F4`: liên hệ MG gốc qua các nút liên hệ sẵn có.
   Lý do: mọi yêu cầu cần `renter_telegram_id`; luồng khách web (KHOWEB) đang gác. Nếu muốn mở thì đó là một dự án riêng (email/SMS + danh tính).
5. **Chống lách:**
   - (5a) MG gốc tự bấm F1 trên trang của mình để biến khách mình thành khách TrueNest: không có lợi (phí chỉ tăng). Ngược lại, khi phí bật, MG gốc được miễn ở điểm 2, nên cũng không có lợi gì để lách. Đề xuất: không chặn thêm.
   - (5b) MG khác (B) giả làm khách trên /s/ của A để xem kho A: (b) chỉ hiện thông tin công khai như /kho. Đề xuất: giới hạn tần suất như `/api/kho` (`kho_public.py:168`), không gì thêm.
   - (5c) MG nhận lead (B) tự tạo hồ sơ khách trùng số để né phí: số chỉ lộ sau khi mở, nên B không thể tạo trước. Nhưng `truenest_link` hiện không so `clients.created_at` với thời điểm mở số. Đề xuất: hồ sơ tạo **sau** khi mở số vẫn tính TrueNest (giữ nguyên code, thêm test giữ luật).
   - (5d) Khách gốc của A (trang /s/ gắn khách) bấm F1 rồi chốt với B: A mất khách. Đề xuất chấp nhận: đúng ý Khanh "khách từ hệ thống". N1 báo A để A còn cơ hội gửi căn mới.
6. **Cổng premium (b):** hiện 0/5 MG premium trên DB Windows, nên lúc đầu (b) gần như không ai thấy.
   Đề xuất: vẫn giữ premium như Khanh nói. Việc 8 (≤3 căn tương tự, mọi gói) là bản miễn phí của cùng ý.
   Cần Khanh xác nhận: việc 8 vẫn miễn phí cho mọi gói?
7. **Việc 7 đổi gì:**
   - Bỏ 7c (điền sẵn ±20%, Khanh không chọn). Test `test_add_needs_prefill_comes_from_booked_home_and_is_not_saved` trong `tests/acceptance/viewingtime/test_client_source.py` thành **lỗi thời**: cần xoá trước khi giao lượt 1b. Chưa xoá ở lượt này vì lượt này không sửa test.
   - Giữ 7a (nguồn), thêm giá trị nguồn `truenest` cho hồ sơ MG B tạo từ khách TrueNest.
   - Giữ 7b (ẩn đăng tìm khi khách trống). «Thêm nhu cầu» mở form trống.
   - Giữ 7d (căn tương tự, chỉ kho MG).
   - Đề xuất: khách /s/ có yêu cầu TrueNest sau F1 thì chi tiết khách ở MG gốc hiện dòng `N3`.
8. **Việc 8 đổi gì:**
   - Mục căn tương tự (≤3, kho của chính MG, bật sẵn, công tắc tắt trong Cài đặt, bỏ căn đã gửi khách này — Khanh duyệt 03/12) là bậc đầu của luồng.
   - (b) premium nối tiếp ngay dưới.
   - `F1` đứng cuối.
   - Luật máy chủ nhận `listing_id`: mở rộng từ `listing_ids ∪ suggested_ids` thành thêm "căn gửi được của MG sở hữu trang" khi MG premium.
9. **Một hay nhiều lần?** Đề xuất: mỗi trang /s/ + mỗi Telegram một lần F1 → một yêu cầu. Khách đã có yêu cầu mở thì gắn vào (§2c). Giới hạn 7 ngày của `create_request` giữ nguyên.
10. **Câu chữ cho khách nói rõ yêu cầu sẽ tới MG khác** (`F2`), vì khách đang ở trang của một MG cụ thể. Đề xuất bắt buộc câu này (đồng ý có hiểu biết).

## 4. Xếp lượt (đề xuất)
- Phụ thuộc: việc 5 (mã deep link một lần), việc 8 (mục căn tương tự, `suggested_ids`), việc 7a (nguồn).
- **Lượt 4** (sau lượt 2 và 3): (b) + (a) + (c). Đụng `webapp/share.py`, `share_text.py`, `db/gate.py` (`s_stock`), `db/share.py`, `renter/feat_renter.py` (nhánh `s_`), `renter/renter_rules.py` (nháp từ trang), `db/deal_source.py` (miễn phí MG gốc), `db/core.py` (bảng `renter_request_origins`, `share_events`).
  - Đụng `renter/` → chờ phiên `renter/` gộp.
  - Sửa `deal_source.py` → test phí DEAL30 + COMMREC chạy kèm.
- Test chấp nhận viết khi Khanh chốt §3.

## 5. Chưa kiểm được
- Tỉ lệ khách mở /s/ mà không đặt lịch, hay bỏ đi: DB Windows là dữ liệu thử; DB staging chưa đọc.
- Số MG premium trên staging/prod.
- Ember xử lý `start=s_...` khi khách chưa từng mở bot: cùng câu hỏi mục C với `bk_`.
- `fee_terms` có nơi nào khác đọc `source='own'` mà miễn MG gốc làm lệch (chưa grep hết nơi đọc `deals.source`).

## 6. Câu chữ mới — CHỜ DUYỆT
Trang /s/ dùng 5 thứ tiếng `vi en ko zh ru`; tin bot MG chỉ tiếng Việt.

| Mã | Nơi | vi | en | ko | zh | ru |
|---|---|---|---|---|---|---|
| F1 `r_none_fit` | Nút cuối danh sách / chi tiết | `Chưa ưng căn nào?` | `None of these fit?` | `마음에 드는 집이 없나요?` | `没有合适的房源？` | `Ничего не подошло?` |
| F2 `r_none_fit_body` | Hộp giải thích sau khi bấm F1 | `Nhập nhu cầu trong Telegram, TrueNest gửi nhu cầu (không kèm tên và số của bạn) tới các môi giới có căn hợp.` | `Tell us what you need in Telegram. TrueNest sends it, without your name or number, to agents with matching homes.` | `텔레그램에서 원하는 조건을 입력하세요. TrueNest가 이름과 번호 없이 맞는 집이 있는 중개인에게 전달합니다.` | `在 Telegram 中填写需求，TrueNest 会把需求（不含您的姓名和号码）发给有合适房源的经纪人。` | `Опишите, что ищете, в Telegram. TrueNest передаст запрос без вашего имени и номера агентам с подходящим жильём.` |
| F3 `r_none_fit_btn` | Nút mở Ember | `Nhập nhu cầu trong Telegram` | `Continue in Telegram` | `텔레그램에서 계속` | `在 Telegram 中继续` | `Продолжить в Telegram` |
| F4 `r_none_fit_notg` | Dòng dưới F3 | `Không dùng Telegram? Nhắn môi giới ở trên để tìm thêm căn.` | `No Telegram? Message the agent above for more homes.` | `텔레그램을 쓰지 않나요? 위의 중개인에게 연락해 더 많은 집을 찾아보세요.` | `不用 Telegram？请联系上方经纪人寻找更多房源。` | `Нет Telegram? Напишите агенту выше, чтобы найти ещё варианты.` |
| K1 `r_all_stock` | Nút mở kho MG (premium) | `Xem tất cả căn của môi giới ({n})` | `See all homes from this agent ({n})` | `이 중개인의 모든 집 보기 ({n})` | `查看该经纪人的全部房源（{n}）` | `Все варианты этого агента ({n})` |
| K2 `r_all_stock_empty` | Kho MG không còn căn khác | `Môi giới chưa có căn khác lúc này.` | `This agent has no other homes right now.` | `이 중개인은 현재 다른 집이 없습니다.` | `该经纪人目前没有其他房源。` | `Сейчас у агента нет других вариантов.` |
| E4 `sstart_intro` (Ember) | Mở nháp từ /s/ | `[[You]] vừa xem căn trên trang của môi giới. Em điền sẵn theo căn đó, [[you]] sửa lại rồi bấm Đăng để em tìm thêm căn.` | `You were looking at an agent's homes. I've filled this in from them. Edit it, then tap Post and I'll find more homes.` | `중개인 페이지에서 본 집을 바탕으로 미리 채웠습니다. 수정한 뒤 게시를 누르면 더 많은 집을 찾아 드릴게요.` | `我已根据您在经纪人页面看的房源预填了需求。修改后点“发布”，我会为您找更多房源。` | `Я заполнил запрос по жилью, которое вы смотрели у агента. Поправьте и нажмите «Опубликовать» — я найду ещё варианты.` |
| E5 `sstart_gone` (Ember) | Mã hết hạn/đã dùng | `Liên kết này đã hết hạn. [[You]] mở lại trang môi giới gửi để lấy liên kết mới nhé.` | `This link has expired. Open the agent's page again to get a new one.` | `이 링크는 만료되었습니다. 중개인 페이지를 다시 열어 새 링크를 받으세요.` | `此链接已失效。请重新打开经纪人的页面获取新链接。` | `Ссылка устарела. Откройте страницу агента снова, чтобы получить новую.` |

| Mã | Nơi (bot MG, vi) | Câu |
|---|---|---|
| N1 | Báo MG gốc | `🔎 Khách xem {n} căn trên trang {you} gửi nhưng chưa ưng căn nào, đã nhập nhu cầu mới qua TrueNest:\n{summary}\n{You} có căn hợp thì gửi trang mới cho khách nhé.` |
| N1b | Nút dưới N1 | `Mở trang đã gửi` |
| N2 | Dòng thêm trong tin `renter_lead` khi phí đang bật | `Khách TrueNest: chốt được thì phí {rate}% hoa hồng.` |
| N3 | Dòng trong chi tiết khách ở MG gốc | `Khách đã nhập nhu cầu mới qua TrueNest {date}` |
