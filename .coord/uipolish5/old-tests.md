# UIPOLISH5: old tests that change, checked with Grep on main 9ed0e4d

## Phải đổi (red hoặc xfail strict theo đặc tả)
1. tests/acceptance/uistates/test_uistates_after_ab.py, dòng 55 và 62: bỏ hai dấu `@pytest.mark.xfail(strict=True, ...)`.
   Sau D (không có căn khớp thì không có tiêu đề "Hợp với khách", không có dòng đếm) hai test này xanh nên strict xfail sẽ
   báo XPASS thành đỏ. Dòng 16-17 của docstring cũng nên bỏ phần "đang đỏ". Test ở dòng 62 chỉ đòi "Chưa có căn khớp" có
   mặt và không có `\d+ căn phù hợp`: đúng với D.4.
   (Dòng 77, 85, 125 là xfail của việc khác, giữ nguyên.)

## Không phải đổi nhưng dễ tưởng là phải đổi (đã đọc, giữ nguyên)
- tests/test_profile_parity.py:48-60: một căn submitted + một căn deleted, kỳ vọng active/total = 1/1 cả web, score, bot. Đúng với tập mới
  (submitted vẫn nằm trong tập). Không đổi.
- tests/test_backend_hardening.py:914-916 (`test_profile_score_freshness`): helper `listing()` mặc định status="submitted"
  (dòng 808-811). Không đổi.
- tests/test_html_escape.py:173: giả `broker_profile_score` trả `{"score": 10}`, kiểm thoát HTML. Không đổi; chạy lại sau khi sửa
  feat_notify (đường in dấu gạch ngang nằm cạnh dòng này).
- tests/acceptance/multi/test_multi_gate_r5.py:190: ô "căn khớp" = số căn khớp (2). Vẫn đúng.
- tests/acceptance/groupe/test_ge_s7_no_match_next_steps.py:92: `"Tất cả căn còn trống" in html`. Tiêu đề thành "Tất cả căn còn trống (M)"
  vẫn chứa chuỗi này. Không đổi, nhưng nằm trong danh sách R26.
- tests/acceptance/uistates/test_uistates_empty_matches.py:93, 107 và test_uistates_gate_r1.py:145: kiểm tiêu đề "Chưa có căn khớp"
  còn/không còn. Không đụng. Docstring dòng 76 nhắc "Hợp với khách" rỗng là lịch sử, không phải khẳng định.
- tests/acceptance/b4pick/test_b4pick.py:233-238 và tests/acceptance/listname/test_listname.py:122,130: kiểm `item["title"]` khác nhau theo diện tích /
  đúng nhãn cũ. Đây chính là phần "giữ nguyên" của E: phải vẫn xanh (nếu đỏ nghĩa là Codex sửa nhầm nhãn bot).
- Không tìm thấy test nào khác khẳng định: chữ "Chọn tất cả", `data-all`, `.tn-pk__t`, `text-overflow`/`nowrap` của thẻ chọn căn, `segs`
  hay `.tn-legend` của Dashboard, "Tin đầy đủ" / "Độ mới của tin", `listed_count`, hay chuỗi "Điểm uy tín: X → Y" (Grep toàn tests/).
- "căn phù hợp" xuất hiện ở: uistates_after_ab (mục 1), test_match_parity.py:355 ("tin phù hợp", đây là bot, không đổi),
  test_listing_detail_layout.py:294-297 và uistates_empty_matches.py:69 ("Chưa có khách phù hợp", màn khác), x6close:66 và pronoun/readerfix
  (câu của bot). Không cái nào là màn matches.

## Danh sách tệp phải chạy R26 trước khi nộp (mọi test nhắc tệp đã sửa)
Lệnh gợi ý, một lần, đúng tệp:
```
python -m pytest .coord/uipolish5/tests/test_uipolish5.py tests/acceptance/uistates tests/acceptance/multi tests/acceptance/b4pick tests/acceptance/listname tests/acceptance/groupe/test_ge_s7_no_match_next_steps.py tests/acceptance/uipolish1 tests/acceptance/uipolish3 tests/acceptance/uipolish4 tests/acceptance/clientbr_web tests/acceptance/matchfix_b2 tests/acceptance/pronoun_web tests/acceptance/send_share_link tests/acceptance/small29 tests/test_profile_parity.py tests/test_backend_hardening.py tests/test_html_escape.py tests/test_api_reads.py tests/test_dashboard_tier_blocks.py tests/test_miniapp_hub_nav.py tests/test_miniapp_fixed_palette.py tests/test_miniapp_font.py tests/test_miniapp_rows_plain_icons.py tests/test_web_wiring_19_10.py tests/test_small_miniapp.py tests/test_money_premium.py tests/test_sales_flow_fixes.py tests/test_high_fixes.py -q
```
Lý do theo tệp đã sửa:
- utils.py, feat_notify.py: test_profile_parity, test_backend_hardening, test_html_escape, test_money_premium, test_sales_flow_fixes, test_high_fixes (false_refresh).
- db/listing_rules.py, db/send_rules.py, webapp/api.py: b4pick, listname, multi (cả thư mục), clientbr_web, matchfix_b2, pronoun_web, send_share_link, test_api_reads, test_small_miniapp.
- pages-more.js: uistates (cả thư mục), multi, groupe/test_ge_s7, uipolish1/3/4, small29.
- pages-hub.js, pages-lists.js, app2.css (đọc nguồn JS/CSS): test_miniapp_hub_nav, fixed_palette, font, rows_plain_icons, test_dashboard_tier_blocks, test_web_wiring_19_10.
Nhắc: tests/acceptance/uistates/test_uistates_after_ab.py phải bỏ xfail (mục 1) trước khi chạy, nếu không có hai XPASS strict.

## F và G (thêm 30/10, main 8802f90)
Tệp test mới: .coord/uipolish5/tests/test_uipolish5_fg.py (52 test: 33 đỏ, 19 guard xanh).

### G: gỡ phần 5 của tests/acceptance/uipolish3/test_uipolish3.py (dòng 316-429)
Chủ đã đảo quyết định ("N thiếu" trên ảnh), phần 5 ghim quyết định cũ. Gỡ nguyên khối (từ dòng comment "5. missing mark on the photo"
tới trước dòng comment "6. same building hint", dòng 431), gồm: FULL, _make, server_missing, three_cards, CARDS_JS, test_card_missing_is_not_a_strip,
test_card_missing_mark_number_equals_server_count, _tap_mark, test_card_missing_mark_opens_edit_form_on_first_missing_field,
test_card_missing_mark_photo_first_keeps_bot_link. Trước khi gỡ Grep xem phần 6 (test_same_building_*, dòng 431+) và docstring đầu tệp
(dòng 1-19, mục 5) có dùng FULL/_make/server_missing/three_cards không; nếu có thì giữ các hàm trợ giúp đó. Sửa dòng docstring nhắc `test_card_missing_*`.
Việc kiểm tương đương nay nằm ở test_uipolish5_fg.py (phần G).
Các tệp khác chạm thẻ căn nhưng không ghim "thiếu": Grep `lc__missing-mark|thiếu` trong tests/ chưa thấy tệp nào khác khẳng định; vẫn nằm trong R26 (uipolish1/uipolish4/uifix).

### F: test cũ phải đổi
- tests/acceptance/multi/test_multi_templates.py:47 (`test_preview_offers_three_templates`): đang đòi `"{link}" in text`. Đổi thành: preview không có
  `{link}`/`{compare_link}`/"http", vẫn `len(text) <= MAX_CHARS`, và có `text_limit` (số nguyên, nhỏ hơn max_chars).
- tests/acceptance/multi/test_multi_gate_r3.py:116-120 (`test_edited_text_without_link_gets_the_link_line`): comment "link line is added at the end". Nay chèn TRƯỚC dòng cuối
  (sau dòng duy nhất nếu chỉ một dòng); assert `toks[0] == token` vẫn đúng, chỉ sửa comment (và nếu muốn, thêm kiểm vị trí).
- tests/acceptance/multi/test_multi_template_text.py:60-62 + `_listing_block` (dòng 66-72) + `test_approved_wording` (dòng 78-92): dựng tin bằng `h.web_send(template=...)` không có text nên đi đường fill_template;
  nếu Codex giữ đường này nguyên thì không đổi. Nếu web_send mặc định đi qua preview rồi build với text= thì dòng 91 `lines[-1] == LAST[key]` và `links == LINKS[key]`
  vẫn phải đúng (link nằm trước dòng cuối, nhãn vi). Chạy để xác nhận, đổi chỉ khi đỏ.
- tests/acceptance/multi/test_multi_gate_r1.py:51-53 (hai lần preview vi/ngôn ngữ khác): so sánh text theo ngôn ngữ; xem lại nếu có so chuỗi chứa link.
- tests/acceptance/multi/test_multi_templates.py:116-151 (UI review: `[data-message]`, `[data-template]`, gõ `{link}` bằng tay): hook vẫn giữ nên không đổi; dòng 133 và 151 gõ `{link}` vẫn được thay tại chỗ (test guard của F).
- tests/acceptance/multi/test_multi_gate_r5.py:261-262 đòi `[data-template][aria-pressed="true"]` đúng 1: khớp ý đặc tả ("mẫu đang chọn có aria-pressed"); test mới của tôi chấp nhận pressed/selected/current. Kiểm lại trên main vì tôi đo `aria-pressed` hiện không có trên mẫu.
- tests/acceptance/multi/test_multi_gate_r5.py:170, 225: nhãn tiếng Việt, link riêng của môi giới ("Bản đồ: https://..."); giữ nguyên, phải xanh sau khi đổi "đã có link" theo URL chia sẻ.
- tests/acceptance/groupd/test_gd_s5_web_send.py:37, 60, 99: preview mặc định vi/ko và chip `data-lang="en"` aria-pressed. Chip nay hiện tên bản ngữ nhưng giữ data-lang, nên chỉ đổi nếu test so chữ "en"/mã trên nút.
- tests/test_err1_clean_sites.py:323 và tests/acceptance/multi/test_multi_gate_r7.py:43,166: trả lời giả của /api/send/preview thiếu `text_limit`; trang mới phải chịu được thiếu trường này (dùng 1000 mặc định) hoặc bổ sung `text_limit` vào dữ liệu giả.
- tests/acceptance/groupe/test_ge_s9_sent_label.py:72, tests/acceptance/clientgender/test_cg_tenant_word.py:124: gọi preview và đọc text; xem có kỳ vọng link trong text không (Grep không thấy "{link}" ở hai tệp).
- Không có test nào khác khẳng định `data-preview` hay `.tn-review-preview` (Grep toàn tests/).

### Thêm vào danh sách R26
tests/acceptance/uipolish5 (cả hai tệp), tests/acceptance/multi (cả thư mục, đặc biệt test_multi_templates, test_multi_template_text, test_multi_gate_r1/r3/r5/r7),
tests/acceptance/groupd/test_gd_s5_web_send.py, tests/acceptance/groupe/test_ge_s9_sent_label.py, tests/acceptance/clientgender/test_cg_tenant_word.py,
tests/acceptance/send_share_link (cả thư mục, dùng chung nhãn link), tests/test_err1_clean_sites.py, tests/acceptance/uipolish3, uipolish1, uipolish4, uifix (thẻ căn), tests/test_listing_card_fields.py.
