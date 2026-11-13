# Đặc tả lượt CLIENTGENDER (vòng 1 cho Codex)

Ngày viết: 25/10/2026. Gốc đo: main dce9b81.
Test chấp nhận (vòng 0, do cổng viết, là CHUẨN): tests/acceptance/clientgender/
(cg_harness.py + 5 tệp test + MUTATIONS.md). Trên main chạy --runxfail: xem mục 9.
Chỗ nào đặc tả và test lệch nhau thì TEST ĐÚNG, dừng lại và báo (luật R21).

Nguồn: quyết định chủ dự án 25/10 (CLIENTGENDER); lỗi S12 của chạy thử E2E 25/10
(docs/reviews/e2e-gaps-ranked-2026-10-25.md dòng 54 và 62: khách "Chị Lan" bị gọi "anh" vì
tin lấy xưng hô của môi giới). Đo trên main: tin bot và web cho khách "Chị Lan" của môi giới
xưng "anh" đều là "Chào Chị Lan! Em có 1 căn hợp với nhu cầu của anh đây ạ:" … "Anh ưng căn nào
để em sắp xếp đi xem ạ? 😊".

---

## 0. Quyết định chủ dự án áp dụng (luật R10)

| Quyết định | Nội dung | Test mã hoá |
|---|---|---|
| CLIENTGENDER 25/10 ý 1 | Thêm trường giới tính cho KHÁCH THUÊ, không bắt buộc | test_cg_storage.py (cả tệp) |
| ý 2 | Bot và form web (Thêm/Sửa khách, mini app v2) có chip Nam/Nữ | test_cg_bot_edit.py, test_cg_reader.py (sửa trên màn xác nhận), test_cg_web_form.py |
| ý 3 | Dán tin khách: đoán từ tiền tố "anh X" / "chị X", môi giới sửa được trên màn xác nhận; một bộ đọc chung read_client_requirements cho bot dán, bot sửa, web parse | test_cg_reader.py |
| ý 4 | Tin gửi KHÁCH THUÊ: Nam → anh, Nữ → chị, chưa rõ → anh/chị; xưng hô môi giới không áp cho khách (S12); một hàm chung chọn từ | test_cg_tenant_word.py |
| ý 5 | Bot = mini app: luật trong hàm dùng chung, test đối chiếu bot = web | test_bot_paste_and_web_parse_agree_on_gender, test_bot_and_web_compose_the_same_tenant_message |
| ý 6 | Cột mới theo cách migrate đang làm; dữ liệu cũ = chưa rõ | test_migration_adds_gender_and_old_clients_are_unknown |
| REQSPECS-CLEAN 23/10 (cũ, vẫn áp) | Môi giới chưa chọn xưng hô: tin gửi khách gọi khách "anh/chị", không "bạn" | test_control_unset_broker_unknown_tenant_says_anh_chi |
| PRONOUN 23/10 (cũ, vẫn áp) | Cổng quét xưng hô giữ vĩnh viễn: không thêm chữ trơn "anh"/"chị"/"anh/chị" ngoài chỗ được phép | tests/acceptance/pronoun (có sẵn, phải giữ xanh) |
| Bot = mini app 18/10 (cũ) | Luật trong hàm dùng chung | như ý 5 |
| Q1 = A (25/10) | Sửa nhu cầu: đoán giới tính chỉ điền khi đang chưa rõ | test_cg_reader.py |
| Q2 = B (25/10, khác đề xuất) | Trang /s/ xưng theo giới tính khách gắn trang; chưa rõ/không gắn khách = Anh/chị | test_cg_share_page.py |
| Q3 = A (25/10) | Tên lưu kèm tiền tố ("Chị Lan") giữ nguyên | test_control_template_for_named_tenant_keeps_name, _expect("Chị Lan") |
| Q4 = A (25/10) | Luồng hỏi từng câu: đoán từ tên, không thêm bước | không test (mục 4.5) |
| Q5 = B (25/10) | Mẫu "ngắn"/"nhắc xem nhà" khách không tên xưng theo giới tính thay "bạn" | test_cg_tenant_word.py test_nameless_* |

## 1. Luật bắt buộc (D:\TrueNest\codex_rules.md, đọc toàn bộ R1–R26)

Trúng thẳng lượt này:
- R1: liệt kê nơi gọi trước khi đổi hàm. Trúng: db.send_message.client_pronoun (1 nơi gọi sản phẩm:
  db/send_message.py:120 fill_template), db.clients.create_client (4 nơi: feat_clients.py:686 luồng hỏi từng
  câu, :837 dán; webapp/api_clients_deals.py:305; db/share.py:222 khách từ /s/ — nơi này không truyền gender,
  lưu NULL), db.clients.update_client (18 nơi gọi; chỉ thêm khoá gender vào allowed, mặc định không đổi),
  db.client_rules.read_client_requirements (feat_clients.py:305, :627; db/client_rules.py:436),
  db.client_rules.merge_requirements (feat_clients.py:1455), templates_core.render (feat_templates.py:40, :106;
  webapp/api_templates.py:36-37). Tham số mới có mặc định giữ hành vi cũ, TRỪ client_pronoun (mục 6.1).
- R2/R21: không sửa test có sẵn, không sửa tệp trong tests/acceptance/. Test có sẵn sẽ đỏ vì đổi hành vi
  có chủ đích: chỉ liệt kê (mục 8), điều phối xử lý.
- R11: nút mới client:setgender và clients:fixval:gender: bấm hai lần, sau importlib.reload, nút của
  môi giới khác, giá trị lạ.
- R13: tin cho khách thuê lấy chữ từ bảng mẫu tin, không lấy text_vi của môi giới.
- R14: giá trị giới tính lạ trả 400 kèm lý do tiếng Việt, không 500.
- R15: dùng db.validate.choice (db/validate.py:171), mẫu ALTER trong db/core.py:426 _migrate_clients.
- R17: bộ đọc giới tính có 5 mẫu phải đọc và 6 mẫu phải để trống (test_cg_reader.py).
- R24: luật nằm trong db/ (client_rules, clients, send_message) và templates_core.py; feat_clients.py,
  webapp/api_clients_deals.py, pages-forms.js chỉ đọc vào, gọi hàm chung, vẽ kết quả.
- R25: forms.js không đổi. pages-forms.js: chỉ thêm trường gender vào form khách; mọi form khác ra đúng
  từng byte như main.
- R20/R26: dán nguyên văn python scripts/dev/pregate.py --base dce9b81; chạy mọi tệp test nhắc tới tệp đã sửa.

## 2. Lưu trữ

- Cột mới clients.gender TEXT, NULL = chưa rõ. Giá trị chỉ có 'male' hoặc 'female'.
- db/core.py:95-122: thêm "gender TEXT" vào CREATE TABLE clients.
- db/core.py:426 _migrate_clients: thêm "gender" vào vòng ALTER có sẵn (dòng 448-452, mẫu
  for col, ddl in ...). Không UPDATE dữ liệu cũ (cũ = NULL = chưa rõ). db/migrate.py:64 main() đã gọi
  core.init_db, không cần sửa db/migrate.py.
- Hằng và hàm thuần ở db/client_rules.py (tầng domain):
  - GENDERS = ("male", "female")
  - GENDER_LABELS = {"male": "Nam", "female": "Nữ"}
  - gender_label(value) → "Nam" / "Nữ" / "(chưa rõ)"
  - clean_gender(value) → 'male' / 'female' / None; None hoặc "" → None; giá trị khác → FieldError("gender", "not_allowed")
    (gọi db.validate.choice).

## 3. Bộ đọc giới tính (một đường cho bot dán, bot sửa, web parse)

- Hàm mới db.client_rules.read_client_gender(text) → "male" / "female" / None.
- db.client_rules.read_client_requirements (db/client_rules.py:300) gọi nó và đặt parsed["gender"] CHỈ khi
  đọc được (không có khoá khi None). Mọi khoá khác giữ nguyên như main (R25).
- Luật đọc (đủ để qua test_cg_reader.py; Codex chọn cách viết):
  1. Tiền tố là từ "anh" hoặc "chị" đứng riêng (không phân biệt hoa thường, "CHỊ" cũng tính), theo sau là
     khoảng trắng rồi một từ tên.
  2. Từ tên phải viết hoa chữ đầu, HOẶC tiền tố là từ đầu tiên của tin (Zalo hay gõ "chị lan 09…").
  3. Từ tên không thuộc danh sách chặn: anh, chị, em, gái, trai, ấy, này, kia, ơi, ạ, và, với, cần, tìm,
     muốn, thuê, đang, có, ở, mình, chồng, vợ, bạn, nhà, ta, họ, làm.
  4. "anh/chị" (có gạch chéo) không phải tiền tố.
  5. Gặp cả tiền tố nam và tiền tố nữ có tên trong cùng tin → None (cặp đôi, không đoán).
  6. Không đọc "em", "Mr/Ms", "khách nam/nữ", tên riêng không tiền tố, "chi" không dấu.
- QUÉT XƯNG HÔ (PRONOUN, giữ vĩnh viễn): chữ "anh"/"chị" trong bộ đọc phải nằm trong biểu thức chính quy có
  \s, \b hoặc (?: (pron_scan.py:168 REGEX_LITERAL bỏ qua), KHÔNG viết thành chuỗi trơn hay tập {"anh", "chị"}:
  tests/acceptance/pronoun/test_pron_inventory.py::test_no_second_pronoun_rule_outside_db_brokers sẽ đỏ.
- Bot dán: feat_clients.parse_client_freetext (feat_clients.py:297) đã gọi read_client_requirements, nên
  parsed["requirements"]["gender"] tự có. Web parse POST /api/clients/parse
  (webapp/api_clients_deals.py:34) đi qua chính hàm đó: không viết đường đọc thứ hai.
- Bot sửa nhu cầu: db.client_rules.merge_requirements (db/client_rules.py:431) mang parsed["gender"] sang
  merged["gender"] CHỈ khi khách đang chưa rõ giới tính (không ghi đè lựa chọn của môi giới; Q1 = A, ĐÃ QUYẾT 25/10).
  db.clients.update_client(requirements=...) ghi gender chỉ khi khoá "gender" có trong dict.

## 4. Bot (tầng giao diện, feat_clients.py + một dòng bot.py)

4.1 Màn xác nhận dán (feat_clients.py:360 _paste_confirm_text): thêm dòng ngay sau dòng "👤 Tên":
    "🚻 Giới tính: <b>Nữ</b>" / "🚻 Giới tính: <b>Nam</b>" / "🚻 Giới tính: <b>(chưa rõ)</b>"
    (nhãn từ client_rules.gender_label, đọc parsed["requirements"].get("gender")).
4.2 Chọn phần cần sửa (feat_clients.py:399 _paste_fix_picker_kb): THÊM CUỐI danh sách ("gender", "🚻 Giới tính")
    → callback clients:fix:gender (R16: 7 mục cũ giữ nguyên trang, mục mới vào trang 2).
    client_paste_fix_cb (feat_clients.py:969) với field gender: sửa tin thành "Khách là nam hay nữ ạ?" với nút
    "Nam" (clients:fixval:gender:male), "Nữ" (clients:fixval:gender:female), "Chưa rõ" (clients:fixval:gender:none),
    "⬅️ Quay lại" (clients:pastefix).
    client_paste_fixval_cb (feat_clients.py:1071) field gender: male/female → req["gender"] = value; none → bỏ khoá;
    giá trị khác → không đổi. Sau đó về màn xác nhận như các trường khác (dòng 1110-1118).
    Bấm "Đúng rồi, tìm tin" (clients:pasteok, feat_clients.py:837): create_client lưu gender.
4.3 Sửa khách đã lưu: CLIENT_EDIT_FIELDS (feat_clients.py:52) THÊM CUỐI ("gender", "🚻 Giới tính")
    (3 mục/trang: trang 1–3 giữ nguyên, lease_months vẫn đầu trang 3).
    client_edit_field (feat_clients.py:1357) field gender: giống nhánh urgency (dòng 1366-1377): tin
    "Chọn giới tính của khách:" nút "Nam" (client:setgender:<id>:male), "Nữ" (client:setgender:<id>:female),
    "Chưa rõ" (client:setgender:<id>:none), "⬅️ Quay lại" (client:edit:<id>).
    Hàm mới client_set_gender (mẫu client_set_urgency, feat_clients.py:1402): kiểm chủ qua
    require_owned_client; giá trị ngoài male/female/none → q.answer("Lựa chọn này không còn dùng được.",
    show_alert=True), không ghi; hợp lệ → db.update_client(client_id, broker_id=uid, gender=None hoặc value),
    rồi sửa tin thành "Đã đổi giới tính ✓\n\n" + _client_detail_text(c, pn) với bàn phím chi tiết.
    bot.py: thêm MỘT nhánh elif data.startswith("client:setgender:") → feat_clients.client_set_gender,
    đặt cạnh client:seturg (bot.py:1415), TRƯỚC nhánh chung "client:" (bot.py:1427).
4.4 Chi tiết khách (feat_clients.py:1123 _client_detail_text): khi giới tính đã biết, thêm dòng
    "🚻 Giới tính: Nam" / "🚻 Giới tính: Nữ" ngay sau dòng SĐT; chưa rõ thì không có dòng.
4.5 Luồng hỏi từng câu (clients:addmode:guided): không thêm bước (Q4 = A, ĐÃ QUYẾT 25/10): giới tính đọc từ tên vừa gõ bằng cùng bộ đọc. Không test.

## 5. Web (tầng HTTP + giao diện)

5.1 webapp/api_clients_deals.py
    - _create_client (dòng 237): thêm "gender" vào allowed (dòng 244-246); truyền
      client_rules.clean_gender(data.get("gender")) sang db.create_client(gender=...).
    - _update_client (dòng 332): thêm "gender" vào allowed (dòng 338-341); None hoặc "" → NULL; giá trị lạ →
      400 {"error": "bad_field", "field": "gender", "reason": "not_allowed", "error_vi": …} qua đường lỗi có sẵn.
    - get_client_api (dòng 152): thêm out["gender"] = c.get("gender") or None.
5.2 webapp/static/v2/pages-forms.js
    - clientSections (dòng ~466): mục "Liên hệ" thêm sau phone:
      { name: 'gender', label: 'Giới tính', type: 'chips', options: [['male', 'Nam'], ['female', 'Nữ']], optional: true }
    - Form sửa (dòng 589): nạp gender: s(c.gender).
    - clientBody (dòng 493): không cần nhánh mới (chuỗi rỗng khi bỏ chọn ở form sửa → server lưu NULL).
    - Ô dán (dòng 98-104, fill): thêm put('gender', r.gender) trong khối if (any) cạnh name.
    - forms.js KHÔNG sửa (chips đã có).
5.3 webapp/api.py: không sửa (create_share vẫn truyền pronoun; client_pronoun không dùng nó nữa).

## 6. Tin gửi khách thuê

6.1 Hàm chung: db.send_message.client_pronoun (db/send_message.py:74) đổi nghĩa và tham số:
    client_pronoun(client) → "anh" nếu client["gender"] == "male", "chị" nếu "female", ngược lại "anh/chị"
    (client None, không phải dict, thiếu khoá, "", giá trị lạ đều "anh/chị"). Giữ TÊN hàm có chủ đích: nó đã
    nằm trong danh sách chỗ được phép của quét xưng hô (tests/acceptance/pronoun/pron_scan.py:126,
    scripts/dev/pron_check.py:29); hàm tên mới chứa chữ "anh"/"chị" trơn sẽ làm đỏ quét PRONOUN.
    Đây là đổi hành vi có chủ đích (R1 ngoại lệ, chủ dự án quyết 25/10); nơi gọi duy nhất là fill_template.
6.2 fill_template (db/send_message.py:80): ô {pronoun} tiếng Việt = client_pronoun(client) (dòng 120);
    ô {client} khi khách không tên, tiếng Việt = client_pronoun(client) (dòng 115). Tham số pronoun giữ trong
    chữ ký (nơi gọi cũ không đổi) nhưng không còn quyết từ gọi khách. Viết hoa ô {pronoun} cuối như main.
    NO_NAME_TEMPLATES tiếng Việt (Q5 = B, ĐÃ QUYẾT 25/10): "short" và "viewing" xưng theo giới tính thay "bạn",
    từ = client_pronoun(client) (client None = "anh/chị"); viết hoa đầu câu. Đầu ra chính xác (1 căn):
      short:   "Chào chị! Em gửi chị 1 căn nhé:" … dòng cuối "Chị xem rồi nhắn em nha!"
      viewing: "Chào chị! Em gửi lại chị 1 căn mình đã trao đổi:" … dòng cuối
               "Chị muốn đi xem căn nào, hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅"
      (Nam: anh/Anh; chưa rõ hoặc không có khách: anh/chị / Anh/chị.) Phần giữa (listings, link, compare_link) như main.
    Không viết chữ "anh/chị" trơn vào bảng: dùng ô (ví dụ {pronoun}) để fill_template điền, giữ quét PRONOUN xanh.
    Tiếng nước ngoài không đổi. Test: test_cg_tenant_word.py (test_nameless_*).
6.3 Đường đi qua: bot feat_sendclient.s2c_lang / s2c_copy / s2c_tpl → send_rules.prepare_send →
    build_client_message → fill_template; web POST /api/share (webapp/api.py:846) và POST /api/send/preview
    (db/send_rules.py:171). Không sửa feat_sendclient.py, db/send_rules.py, webapp/api.py: tự đúng qua 6.2.
6.4 Mẫu tin (templates_core.py:90 render): {client_name} khi khách không tên =
    send_message.client_pronoun(client) thay cho "anh/chị" cố định; dòng 98 viết hoa đầu câu áp cho cả
    "anh" / "chị" (ví dụ "… ạ. Chị đang tìm…"). Khách có tên: giữ tên như main.
6.5 Trang /s/ (Q2 = B, ĐÃ QUYẾT 25/10, khác đề xuất): lời đặt lịch/báo lỗi của trang xưng theo giới tính của
    khách gắn với trang. Đo 25/10 trên main dce9b81 (không đoán):
    - Bảng share_pages có cột client_id. Nơi tạo trang duy nhất: db/send_rules.py:149 prepare_send →
      db.share.create_share_page(..., client_id=client_id) (db/share.py:37). Gửi CÓ khách (bot send2client,
      web POST /api/share có client_id) → token gắn client_id (probe: ('…', 'cli:3b2a…')); gửi KHÔNG chọn khách
      (MULTI "Gửi" không khách) → client_id NULL (probe: ('…', None)).
    - Trang gắn khách: khách = db.clients.get_client(page["client_id"], broker_id=page["broker_id"]);
      từ = db.send_message.client_pronoun(khách) (một hàm chung, mục 6.1). Trang không gắn khách (client_id NULL),
      khách không còn, hoặc chưa rõ giới tính → "anh/chị". KHÔNG lấy giới tính từ khách mà
      db/share.py:220-222 tìm/tạo theo tên + SĐT lúc đặt lịch (trang không gắn khách vẫn "Anh/chị").
    - Câu chính xác (W = từ viết hoa đầu câu: Anh / Chị / Anh/chị; w = chữ thường giữa câu):
      webapp/share.py:141 "Ngày hẹn đã qua rồi ạ. W chọn ngày khác giúp em nhé."
      :143 "Ngày hẹn quá xa rồi ạ. W chọn ngày gần hơn giúp em nhé."
      :145 "Tin này không còn khả dụng. W liên hệ trực tiếp môi giới giúp em nhé."
      :146 "Chưa đặt được lịch, w liên hệ trực tiếp môi giới giúp em nhé."
      :1007 "Ngày hẹn không hợp lệ. W kiểm tra lại giúp em nhé."
      :1010 như :141; :1017 như :145.
    - Cách làm: luật trong db/ (R24), ví dụ hàm db.share.page_client_pronoun(page) trả client_pronoun của khách
      gắn trang; webapp/share.py chỉ gọi và điền. _share_booking_error nhận thêm từ xưng (tham số có mặc định
      "anh/chị" để giữ hành vi cũ). handle_booking giữ chữ ký; trang client_id None không gọi DB khách
      (tests/test_sharebook1_regressions.py vá db.get_share_page bằng dict client_id None).
    - Ngoài phạm vi Q2 (không đổi): "Họ tên của bạn" (share.py:504), "căn chọn riêng cho bạn" (:932, :935),
      "Bạn thao tác quá nhanh" (:982, :1063), "Môi giới của bạn" (:575), tiếng nước ngoài; error_vi chỉ tiếng Việt.
    - webapp/share.py đã nằm trong RENTER_FILES của quét xưng hô (pron_scan.py:129, pron_check.py:26).
    Test: test_cg_share_page.py.

## 7. Tệp sửa (đã Grep xác nhận) và trùng lượt DATALOSS

| Tệp | Mục | Tầng | Trùng DATALOSS |
|---|---|---|---|
| db/core.py | 2 (schema + _migrate_clients :426) | domain | CÓ: DATALOSS thêm noshow_at cùng hàm _migrate_clients. Gộp: thêm dòng, không viết lại vòng ALTER |
| db/clients.py | 2, 3 (create_client :20, update_client :388, _typed_requirements :190 bỏ qua gender) | domain | CÓ: DATALOSS sửa touch_contact :278 (khác hàm) |
| db/client_rules.py | 2, 3 | domain | không |
| db/send_message.py | 6.1, 6.2 | domain | không |
| templates_core.py | 6.4 | domain | không |
| db/share.py | 6.5 (hàm đọc từ xưng của khách gắn trang) | domain | không (DATALOSS không nhắc) |
| webapp/share.py | 6.5 (7 câu :141-146, :1007-1017; chỉ gọi hàm chung) | web handler | không |
| feat_clients.py | 4 | bot UI | không |
| bot.py | 4.3 (một nhánh) | bot UI | không (DATALOSS ghi rõ không sửa bot.py) |
| webapp/api_clients_deals.py | 5.1 | web handler | không |
| webapp/static/v2/pages-forms.js | 5.2 (chỉ form khách) | front-end | CÓ: DATALOSS sửa form sửa căn + photoPicker (khác đoạn) |
| db/__init__.py | chỉ khi cần re-export hàm mới | domain | DATALOSS có nhắc :138, :440 |

Không sửa: forms.js, webapp/api.py, db/today.py, db/send_rules.py, feat_sendclient.py,
db/migrate.py, tests/acceptance/pronoun/*. Lượt nào vào main sau thì gộp ba chiều, giữ dòng của lượt trước (R25).

## 8. Test có sẵn sẽ đỏ vì đổi hành vi có chủ đích (KHÔNG sửa, chỉ báo)

Đo 25/10 trên main dce9b81: vá tạm db.send_message.client_pronoun luôn trả "anh/chị" (đúng hành vi mới
cho khách chưa rõ giới tính) rồi chạy reqspecs_clean, send_share_link, multi, furn_send, test_flows.py,
test_sales_flow_fixes.py, test_multi_r5_blockers.py, test_client_flow_fixes.py; so với chạy không vá
(505 passed, 20 xfailed). 13 test đỏ vì chúng ghim luật cũ "từ gọi khách = xưng hô của môi giới":
- tests/acceptance/reqspecs_clean/test_rc_gate_r2.py::test_rc_gate2_client_message_chosen_pronoun_keeps_main_behaviour[anh], [chị]
- tests/acceptance/send_share_link/test_send_share_link_gate_r1.py::test_bot_message_keeps_the_original_template[vi]
- tests/acceptance/send_share_link/test_send_share_link_gate_r1.py::test_web_message_keeps_the_original_template[vi]
- tests/acceptance/multi/test_multi_template_text.py::test_approved_wording[greet|short|viewing × chị|anh] (6 ca)
- tests/acceptance/multi/test_multi_template_text.py::test_no_anh_for_chi[greet|short|viewing] (3 ca)
Các ca này tạo khách không có giới tính và đòi tin gọi khách bằng xưng hô môi giới (ví dụ
test_no_anh_for_chi: "says anh to a chị broker"). Theo quyết định 25/10 khách chưa rõ = "anh/chị".
Điều phối/cổng sửa theo G2 (đặt giới tính cho khách trong các test đó, hoặc đổi câu chờ thành "anh/chị").
Ghi chú đo: test_flows.py, test_sales_flow_fixes.py, test_client_flow_fixes.py cũng đỏ (18 ca) khi chạy
với bộ vá, nhưng đỏ cả ở các ca không liên quan (giới thiệu, thanh toán) và xanh khi chạy riêng không vá
(52 passed): đó là tác dụng phụ của cách vá (nạp db sớm), không phải đổi hành vi. Cổng đo lại trên cây đã gộp.
- Do Q5 = B (25/10), thêm:
  - tests/acceptance/multi/test_multi_gate_r5.py::test_nameless_vietnamese_templates_use_the_tenant_pronoun
    (R5N7, 4 ca, xfail chặt): thành XPASS (đỏ) → điều phối gỡ dấu xfail.
  - tests/test_multi_r5_blockers.py::test_nameless_template_matrix_has_exact_gate_shapes: ghim "Chào bạn! Em gửi
    bạn 1 căn nhé:" / "Chào bạn! Em gửi lại bạn …" (client None) → đỏ; đổi câu chờ thành "anh/chị" (G2).
  - Chú thích/mẫu cài trong tests/acceptance/pronoun (pron_scan.py:117, test_pron_gate.py:64,
    test_pron_inventory.py:64) chỉ là chuỗi tĩnh, không chạy mẫu thật: không đỏ.
- Do Q2 = B (25/10): KHÔNG test có sẵn nào đỏ thêm. Đã grep test ghim câu /s/ "Anh/chị": tests/test_sharebook1_regressions.py
  (:104, :115, :127) dùng trang client_id None hoặc khách không có giới tính → vẫn "Anh/chị";
  test_e2efix1_clean.py, test_sales_flow_fixes.py, test_send_parity.py gọi handle_booking nhưng không ghim câu xưng.
- Quét xưng hô tests/acceptance/pronoun: PHẢI giữ xanh (mục 3, 6.1).

## 9. Bảng test → mục

| Tệp test | Mục | Đỏ/đối chứng trên main |
|---|---|---|
| test_cg_storage.py | 2, 5.1 | 10 đỏ / 2 đối chứng |
| test_cg_reader.py | 3, 4.1, 4.2, ý 5 | 14 đỏ / 8 đối chứng (6 mẫu phải trống + dán vẫn lưu + một ca bot=web trống) |
| test_cg_bot_edit.py | 4.3, 4.4, R11 | 6 đỏ / 3 đối chứng |
| test_cg_tenant_word.py | 6.1–6.4, ý 5, 6.2 Q5 = B (test_nameless_*: 9 đỏ / 1 đối chứng) | 28 đỏ / 5 đối chứng |
| test_cg_web_form.py | 5.2 | 4 đỏ / 1 đối chứng |
| test_cg_share_page.py | 6.5 (Q2 = B) | 6 đỏ / 3 đối chứng |
| Tổng | | 68 đỏ (đều AssertionError, chạy --runxfail) / 22 đối chứng xanh; chạy thường: 22 passed, 68 xfailed, 0 failed |

Mọi ca đỏ đỏ vì AssertionError (đã chạy --runxfail). Khoảng trống biết trước: ô dán của form web
(pages-forms.js fill) không chạy được bằng bộ chạy node (ô không có name) — đọc giới tính được test qua
POST /api/clients/parse; Codex tự kiểm bằng tay và ghi trong báo cáo.

## 10. Lệnh kiểm trước khi nộp

- python -m pytest tests/acceptance/clientgender -q (0 failed, 0 xfailed sau khi làm xong; dấu XF điều phối gỡ).
- python -m pytest tests/acceptance/pronoun tests/acceptance/pronoun_web -q (quét xưng hô giữ xanh).
- R26: mọi tệp test nhắc feat_clients, client_rules, clients, send_message, templates_core, pages-forms,
  api_clients_deals, _migrate_clients.
- python scripts/dev/pregate.py --base dce9b81 và python scripts/dev/pron_check.py nếu có.

## Câu hỏi cho chủ dự án — ĐÃ QUYẾT 25/10 (Q1 = A, Q2 = B, Q3 = A, Q4 = A, Q5 = B)

Q1. Khi môi giới sửa nhu cầu bằng câu có "chị X"/"anh X" mà khách ĐÃ có giới tính khác, làm gì?  → ĐÃ QUYẾT: Q1 = A.
  A. Chỉ điền khi đang chưa rõ, không ghi đè (đề xuất: lựa chọn của môi giới thắng câu tự do).
  B. Luôn theo câu mới nhất.
  C. Khi sửa nhu cầu không đọc giới tính.
Q2. Trang công khai /s/ (lời đặt lịch, báo lỗi) có xưng theo giới tính khách gắn với trang không?  → ĐÃ QUYẾT: Q2 = B, khác đề xuất; xem mục 6.5.
  A. Giữ "Anh/chị" (đề xuất: người mở link có thể không phải khách, link hay bị chuyển tiếp).
  B. Theo giới tính khách gắn với trang.
Q3. Tên lưu kèm tiền tố ("Chị Lan") — khi đã đọc được giới tính có bỏ tiền tố khỏi tên không?  → ĐÃ QUYẾT: Q3 = A.
  A. Giữ nguyên tên như môi giới gõ (đề xuất: không đổi dữ liệu; tin vẫn "Chào Chị Lan!").
  B. Bỏ tiền tố: tên "Lan", tin thành "Chào chị Lan!" (thêm luật ghép, đụng dữ liệu cũ).
Q4. Luồng thêm khách hỏi từng câu (không dán) có hỏi giới tính không?  → ĐÃ QUYẾT: Q4 = A.
  A. Không thêm bước; đọc từ tên vừa gõ bằng cùng bộ đọc ("Chị Lan" → Nữ), sửa sau ở Sửa → Giới tính (đề xuất).
  B. Thêm một bước Nam / Nữ / Bỏ qua (thêm 1 chạm).
  C. Không làm gì, chỉ sửa sau.
Q5. Mẫu tin "ngắn" và "nhắc xem nhà" cho khách KHÔNG tên đang gọi khách là "bạn" ("Chào bạn! Em gửi bạn…").  → ĐÃ QUYẾT: Q5 = B; xem mục 6.2.
  A. Giữ "bạn" (không đổi câu đã duyệt).
  B. Theo giới tính: anh / chị / anh/chị (đề xuất: khớp luật mới và đóng luôn lỗ R5N7 đang ghim xfail ở lượt MULTI).
