# RENTERUI5 spec - "Who has your number", "Private and kept", new "Renter profile" (mock B, group e)

Round 0 by Opus, 09/11/2026, worktree TrueNestRUI5 (branch renterui5, base renterui2 c6e81c8 = lane 2 coded, gate
pending). Acceptance: tests/acceptance/renterui5/test_renterui5_api.py, test_renterui5_ui.py (strict xfail
"RENTERUI5"), guards test_renterui5_guards.py (NOT xfail, green today), harness rui5_harness.py, MUTATIONS.md.
Codex reads D:\TrueNest\codex_rules.md first. Frame rules (B look, flat, [data-renter], 4 states, no mock-only data):
_spec_renterui2.md sections 1 (P1, P5, Q3, Q5), 5, 6 and 8c (P7). CLAUDE.md rules A/B apply.

Mock: UI/mock-renter-2026-11-08/e/s12-contacts.html, e/s13-kept.html, e/s14-profile.html, e/group.css, _base/base.css.
The mock TEXT is not the spec where section 1 rewrites it (several mock sentences are false against S5/S12).

## 1. Decisions and the tests that encode them

Owner 08/11 (binding):
D1. Delete the renter profile. Deletes the renter's side: profile, requests, viewing history, kept list, contacts log,
    drafts, saved number, unsent renter messages. Keeps the broker's side: the viewing record (viewings rows, the client
    card's viewed homes), the client card (name becomes "Khách đã xoá", no number), deal rows and fee terms (the
    TrueNest link that makes a later deal pay the fee must survive, db/deal_source.truenest_link). A live request is
    first closed by the S12 path renter_rules.close_request_for (future viewings cancelled, brokers told, numbers taken
    back by renter_ended.settle) and only then deleted; the S12 keep question is never delivered to a deleted renter.
    In the app: a destructive bottom button, showConfirm (PF.confirm) before the call, nothing sent on Cancel.
    Tests: api::test_d1_* , ui::test_d1_*.
D2. "Kept homes" = S12 of main: the liked homes list shown up to 30 days (renter_kept.MY_DAYS) after the request ended,
    nobody is told, nobody is blocked. Mock lines "broker told" / "releasing tells the broker" are false: not shown. The
    keep question = two buttons INSIDE the content ([data-keep-choice=keep|drop]), never a bottom bar, on /kept/<rid> and
    on /me/privacy. Tests: api::test_d2_*, ui::test_d2_*.
D3. "Who has your number" of a closed or expired request stays readable (read only) as long as the profile exists:
    renter_hub.doors(request)["contacts"] = bool(request["availability_sent_at"]) for ANY status (was: not ended). The
    bot /my follows the same rule through one shared function (bot = web). Tests: api::test_d3_*.
D4. Contacts screen: no bottom bar; "View my viewings" is a link in the content to /booked/<rid> (lane 4 route, only the
    path is pinned here). Tests: ui::test_d4_*.

Coordinator 09/11 (spec decisions, owner may overrule):
C1. A broker who lost the number (S5: broker or renter cancelled, request ended) shows contacts_removed ("no longer has
    your number"); a holder shows contacts_held (new key), EXCEPT when VIEWDONE (owner popup 07/11, on main) gives the
    row a viewing label: then the VIEWDONE label (contacts_viewed / contacts_past ...) is shown exactly as on main
    (coordinator 10/11, after the full-suite compare caught the regression). The sentence "a shared number cannot be taken back" is gone
    (contacts_hint S5 wording stays as the callout).
C2. Each contact row: small photo per home ([data-contact-thumb]) + "you liked N" ([data-contact-liked], only N > 0).
    contacts_page adds two fields: items[].homes[].thumb, items[].liked (section 3).
C3. Channel label (channel_<x>) kept on every row. The renter's own number shown in full ([data-contacts-phone]) when
    the API sends it (it is NULL after a request ends: _finish clears phone; then the number card is not drawn).
C4. /kept/<rid> stays as its own page (the Today "keep" row opens it directly), restyled to B.
C5. /me/privacy: the kept group is hidden while the request is open; "Brokers never see" is an info row without a
    chevron and without data-go; "Homes you viewed" opens /history/<rid> (page unchanged, guard).
C6. Profile: the need of the newest request + counts; "Viewings and answers" opens /history/<rid>; no deal part;
    retention text "until you delete it" (no number of months).
C7. Every screen has the 4 states (loading, empty, error, expired/401).
C8 (this round). Thumbs on contacts and kept rows use STORED web photos only (listing_photos.web_url, thumb via
    photos.thumb_url, else the url), never the temporary /api/renter/tgphoto/ link: that link is refused once a request
    ends (renter_offers.renter_photo_file -> _read_only) and the contacts page must keep reading one API endpoint
    (contactlog test_the_page_reads_only_the_one_endpoint). No stored photo -> null -> [data-photo-empty].
C9 (this round). "Brokers never see" sub text must be true: skipped homes (2C), your kept list (S12), your number until
    a time is confirmed (CB3). The mock's "your notes, budget limit" is FALSE (S9 notes go into the broker summary,
    S9ONE 07/11) and is not used.
C10 (this round). Delete keeps renter_debrief rows that the broker card reads (db/viewings.py:108 viewed_listings) and
    renter_contact_intents rows (deal_source / deal_outcome link) as anonymous tombstones; renter_requests rows become
    tombstones: renter_telegram_id=0, name '', phone NULL, contact_channel NULL, original_text '', parsed_fields '{}'.
    Free text is cleared everywhere (renter_debrief note/reason/tags, intents confirmed_contact). Rows only the renter
    used are deleted (shortlist, availability, skips, page_seen, offer page tokens, drafts, contact_share, renter
    message queue rows not yet sent). renter_ai_calls (abuse counters, no content) kept. Tests check the OUTCOME only.

## 2. Files (lane 5)

Python: renter_hub.py (doors; NEW contact_logs; hub_state privacy block + top-level profile_path only - lane 4 owns
_viewing_items); renter_schedule.py (ONLY contacts_page and _contact_home_titles, plus new private helpers; lane 4
changes schedule_page and adds booked_page - guard test_g_renter_schedule_only_lane5_functions_change);
renter_kept.py (page: thumb/price_text/area_label per home + until; homes() output unchanged for the bot);
NEW renter_profile.py (page, delete); webapp/api_renter.py (get_contacts photo_token unchanged signature-compatible,
get_profile, post_profile_delete); webapp/server.py (2 routes: GET /api/renter/profile, POST /api/renter/profile/delete,
role renter; GET profile passes r.auth_user first_name like /api/renter/me); feat_renter.py (on_my: ended requests'
logs as web_app buttons); renter_text.py (ONLY new lines, guard).
Web: webapp/static/v2/pages-contacts.js, pages-kept.js, pages-me.js (ONLY the /me/privacy route; /me and /history/:id
byte-identical - guards), NEW pages-profile.js (route '/me/profile'), router.js (startapp mpf -> /me/profile),
api2.js (renterProfile, deleteRenterProfile), index.html (load pages-profile.js), me.css or a new privacy.css,
renter.css (add shared parts only, keep lane 1/2 names). docs/design/navigation-2026-10-17.md (page map + taps).
Not touched: pages-offers.js, pages-schedule.js, schedule.css, share.py, tokens.css, app2.css, api.py.
Overlap with lane 4 (renterui4, coded cd14c4a): router.js (bk_ vs mpf), api2.js, index.html, renter_schedule.py
(different functions), renter_hub.py (lane 4: _viewing_items path; lane 5: doors, contact_logs, privacy block). Merge
order is free; whoever rebases second keeps both.

## 3. Data contract

renter_hub.doors(request, now) - only "contacts" changes: bool(request.get("availability_sent_at")).
renter_hub.contact_logs(tg_id, now=None) -> [{"request_id", "path": "/contacts/<rid>", "ended": bool, "summary":
  renter_stock._summary, "count": released items}] for EVERY request of tg_id (any status, no 30-day cut) whose
  doors()["contacts"] is true, newest first (created_at DESC). Bot /my and GET profile both read it.
Bot /my (feat_renter.on_my): open requests as today (btn_contacts via doors); for every ended entry of contact_logs one
  more web_app button with text btn_contacts and url webapp_url("/contacts/<rid>") (in a message whose text names the
  request, new key my_ended_log with {summary}). The set of /contacts/ paths in /my == the set of logs paths.
GET /api/renter/contacts/<rid> (unchanged fields kept) + items[].homes[].thumb (str|null, C8) + items[].liked (int:
  homes of that broker in this request whose latest S9 verdict is liked or may_close).
GET /api/renter/kept/<rid> + homes[].thumb (C8), homes[].price_text (renter_text.money short, "—" when no price),
  homes[].area_label (same rule as renter_offers area_label) + "until": ended_at + MY_DAYS*86400 or null.
GET /api/renter/me: privacy.kept gains "shown" (request ended and the kept page has homes), "ask" (shown and
  choice is null), "homes" (the kept page homes when shown, else []), "until"; top level gains "profile_path":
  "/me/profile" when the renter has any request row, else null (also when privacy is null).
GET /api/renter/profile -> 200 {"lang", "texts", "profile": null | P}; 401 without session. profile null = the
  renter has no request row (never had one, or deleted).
  P = {"name": str|null (same rule as hub Q3, signed first_name only),
       "language": newest request language,
       "need": {"request_id", "status", "open": bool, "summary", "areas": [str], "bedrooms": [..], "budget_text": str,
                "move_in": str|null, "pets": bool}   (from renter_rules.edit_view of the newest request: newest live,
                else newest ended, no age cut; budget_text = money(min) + " - " + money(max), one side when one),
       "requests": {"path": "/request/<need rid>", "open": int, "closed": int},
       "viewings": {"path": "/history/<need rid>", "viewings": len(history homes), "answers": homes with a verdict},
       "logs": contact_logs(tg), "retention": "until_deleted"}
POST /api/renter/profile/delete -> 200 {"deleted": true, "closed": [rids closed by this call]}; 404 {"error":
  "not_found"} when no request row; 401 without session. After it: GET /api/renter/me request null, requests [],
  profile_path null; every old rid -> 404 on request/offers/contacts/kept/history/schedule/debrief.

## 4. Screens (mock block -> code) and DOM contract

Contacts /v2/contacts/<rid> (s12): kept from main: [data-contacts-page][data-contacts-state=loading|ready|empty|error|
session], [data-contacts-count], [data-contacts-phone], [data-contact-row=<key>][data-contact-state][data-contact-held=
yes|no], [data-contact-name], [data-contact-homes], [data-contact-slot], [data-contact-received], [data-contact-reopen],
[data-contact-removed] (not held), [data-contacts-ended], no <button> in ready. New: [data-renter] root; [data-q=main]
wraps head + list; rows inside ONE B card (inset 16 px, rounded, own surface); each row [data-avatar] (initial),
[data-contact-thumb] (img per home with thumb, else [data-photo-empty]), [data-contact-liked] (N > 0 only),
[data-contact-chip] (state label), [data-contact-channel]; [data-contacts-hint] callout = contacts_hint;
a[data-contacts-booked][data-go="/booked/<rid>"] only while the request is not ended. No .actionbar.
Privacy /v2/me/privacy (s13): [data-privacy-page][data-privacy-state=loading|ready|empty|error|expired] [data-renter];
kept group [data-privacy-kept] (only when privacy.kept.shown): [data-kept-home] rows (img or [data-photo-empty],
[data-price], area), [data-kept-gone] on gone homes, [data-keep-choice=keep|drop] when ask; private group
[data-privacy-private]: [data-privacy-row=contacts] (data-go = privacy.contacts.path, or data-disabled), [data-privacy-row=
history] (data-go /history/<rid>), [data-privacy-row=profile] (data-go /me/profile, whenever profile_path), [data-privacy-
row=never] (no data-go, no chevron); [data-privacy-note] = privacy.note. No .actionbar. privacy null + profile_path ->
ready with the profile and never rows only; privacy null + no profile_path -> empty.
Kept /v2/kept/<rid> (s13 list part): [data-kept-page][data-kept-state=loading|ready|empty|error|session] [data-renter],
[data-kept-home], [data-kept-gone], [data-keep-choice] x2 when choice is null; no .actionbar; a choice POSTs as today
and repaints with the buttons gone.
Profile /v2/me/profile (s14, startapp mpf): [data-profile-page][data-profile-state=loading|ready|empty|error|expired]
[data-renter]; [data-q=main] card with [data-avatar], [data-profile-name] only when name, [data-profile-chips] >
[data-chip] (status chip, one per area, pets chip only when pets), [data-profile-cells] > [data-profile-cell=bedrooms|
budget|areas|move_in|kept|language]; [data-profile-row=requests] (data-go requests.path), [data-profile-row=viewings]
(data-go viewings.path), one [data-profile-row=contacts][data-go=<log path>] per log, [data-profile-row=retention] (no
data-go); [data-profile-delete-note]; the ONE bottom button = delete (destructive: background var(--c-bad)), only in
ready. Tap -> PF.confirm(profile_delete_confirm) -> OK: POST delete, haptic success, repaint state empty; Cancel:
nothing sent. States: empty (no profile) state block, no bottom bar; error [data-retry]; expired [data-open-bot].
Each non-loading state: [data-state-block] with svg + h2 + p (lane 2 rule).

## 5. Texts (renter_text.py, ONLY new lines; en source, 5 languages, vi may use [[you]])
privacy_head ("Private and kept"/"Riêng tư và đã giữ"), privacy_head_sub, privacy_group_private ("Private"/"Riêng tư"),
privacy_profile ("Renter profile"/"Hồ sơ thuê"), privacy_profile_sub, privacy_never ("Brokers never see"/"Môi giới
không thấy"), privacy_never_sub (C9), keep_until ("Kept until {date}"/"Lưu tới {date}"), contacts_head_sub,
contacts_own_number, contacts_held ("Has your number"/"Đang có số"), contacts_homes_n ("{n} homes"), contacts_liked
("you liked {n}"/"[[you]] ưng {n} căn"), contacts_names_note, contacts_booked_link ("View my viewings"/"Xem lịch của
tôi"), profile_title, profile_sub, profile_active, profile_ended, profile_pets, profile_cell_bedrooms/_budget/_areas/
_move_in/_kept/_language, profile_kept, profile_group, profile_requests, profile_requests_sub ("{open} open, {closed}
closed"), profile_viewings, profile_viewings_sub ("{viewings} viewings, {answers} answers"), profile_contacts_sub,
profile_keep_until, profile_keep_until_sub, profile_delete_note (true to D1: no "numbers stay with brokers"),
profile_delete ("Delete my profile"/"Xoá hồ sơ của tôi"), profile_delete_confirm, profile_deleted, profile_empty_title,
profile_empty_body, my_ended_log; broker-facing constant renter_text.DELETED_RENTER_NAME = "Khách đã xoá".
Profile/privacy keys come with hub texts (GET /api/renter/me, /api/renter/profile); contacts/kept keys with
schedule texts. Must not appear on these screens: "cannot be taken back", "không thu hồi", "broker told", "môi giới đã
biết", "tells the broker", "báo môi giới", "24 months", "24 tháng".

## 6. Must not happen
A bottom bar on contacts, privacy or kept; a hex colour or rgba in the lane files; fetch/window.Telegram/location in
screen files; a temporary tgphoto link on contacts/kept; the keep question as bottom buttons; delete without
showConfirm; a deleted renter receiving the keep question; the broker losing the viewing record or the fee link;
/history or /me (hub) markup changing; schedule_page/save_schedule/confirm/cancel_booking/broker_page changing.

## 7. Old tests rewritten in round 0 (meaning kept, green on today's code)
| test | old assert | new assert | reason |
|---|---|---|---|
| c2/test_c2_ui.py::test_kept_opens_from_me_in_two_taps | tap privacy row 'kept' -> /kept | renamed test_privacy_opens_from_me_in_one_tap_with_contacts_and_history: hub -> privacy (1 tap) shows contacts + history rows, note without "không thu hồi"; kept list reachable from Today row (unchanged) | D2/C5: kept is a group inside privacy, no 'kept' row |
| memulti/test_memulti_ui.py::test_privacy_follows_the_choice | tap 'kept' row -> /kept/<A> | tap 'history' row -> /history/<A> | same meaning (privacy follows the chosen request), the kept row is gone |
| renterui2/test_renterui2_guards.py::test_r25_privacy_and_history_pages_are_identical_to_main | params privacy + history | history only | /me/privacy is lane 5 (that guard said so) |
| renterui2/test_renterui2_guards.py::test_p6_and_other_lanes_files_untouched | list incl. pages-kept.js, pages-contacts.js, router.js, api2.js | those four removed | lane 5 owns them; guard is merge-base diff, so it reds on this branch |

## 8. Open questions for the owner
None blocking. C8-C10 are coordinator choices in this round; overrule = change the named tests.

## 9. Vòng sửa cổng 1 (09/11)
Cổng 1 (Opus, 09/11) CHƯA ĐẠT. Mỗi mục là một luật (ý); test: tests/acceptance/renterui5/test_renterui5_fix.py
(xfail strict "RUI5FIX" tới khi code sửa; Codex không sửa/bỏ đánh dấu, coordinator gỡ khi xanh).
- F1 Ngân sách trên Hồ sơ đọc theo triệu như trang chính và kho: 12 000 000 - 18 000 000 đ hiện "12 triệu - 18 triệu"
  (ko "1200만…"), không bao giờ ra con số triệu lần.
- F2 Câu phụ của dòng Yêu cầu / Lịch xem trên Hồ sơ hiện số thật (đang mở, đã đóng, buổi xem, phản hồi); bản chữ gửi
  xuống mini app vẫn giữ chỗ trống {open} {closed} {viewings} {answers} để trang điền, không bị điền sẵn "—".
- F3 (QUYẾT ĐỊNH CHỦ DỰ ÁN 09/11) Ô "Đã giữ" = số căn trên trang Đã giữ của nhu cầu đó (0 khi không có); chạm ô mở
  trang Đã giữ của nhu cầu đó. Không phải số nhật ký liên hệ.
- F4 Ngày dọn vào hiện tháng/năm theo ngôn ngữ (ví dụ "12/2026"), không hiện ISO "2026-12-13"; Ngôn ngữ hiện mã viết
  hoa ("VI") hoặc tên ngôn ngữ, không hiện mã thô "vi".
- F5 Dòng, tiêu đề nhóm trên Hồ sơ và Riêng tư có lề trong: chữ không dính mép thẻ (cách ≥ 8 px trái, ≥ 4 px trên);
  tiêu đề nhóm (cả ko "활동") không bị cắt.
- F6 Đầu trang Riêng tư dùng kiểu tiêu đề trang chung (cỡ chữ token --t-h1, câu phụ nằm dưới, không chồng nhau), giống
  đầu trang Ai có số / Đã giữ.
- F7 Dòng căn đã giữ trên Riêng tư: tên, giá, khu vực là các khối tách nhau, không dính chữ; nhóm có tiêu đề kèm số
  căn ("Căn bạn đã giữ · N"); có dòng "Lưu tới {ngày}"; hai nút giữ/thả cách phần dưới ≥ 8 px.
- F8 Riêng tư có đủ bốn trạng thái chuẩn: đang tải (khung xương), rỗng, lỗi mạng (có nút Thử lại), hết phiên (có nút
  mở bot); mỗi trạng thái là một khối có icon, tiêu đề, câu thân.
- F9 Trên mọi màn của lượt (Đã giữ, Hồ sơ, Ai có số, Riêng tư), tiêu đề khối trạng thái khác câu thân và cả hai có chữ
  (khoá chữ riêng cho tiêu đề và thân; thiếu khoá thì thêm mới, chỉ thêm dòng).
- F10 Icon trạng thái: lỗi mạng ≠ hết phiên ≠ icon ngôi nhà (lỗi = cảnh báo, hết phiên = khoá) trên Ai có số, Đã giữ,
  Riêng tư.
- F11 Ai có số: con số luôn đi cùng nhãn "môi giới đã nhận liên hệ" ở đầu trang (giữ [data-contacts-count] chỉ là số);
  thẻ số của khách (avatar tròn + số + câu "Số của bạn") chỉ hiện khi có số, tách khỏi con số đếm.
- Nhỏ (cùng vòng): giữ/thả trên Riêng tư rung khi chạm và báo kết quả, khoá khi đang lưu (chạm hai lần chỉ gửi một),
  401 thì hiện trạng thái hết phiên; bỏ hẳn route /me/privacy-old; dòng "Môi giới không thấy" xuống dòng, không cắt "…";
  dòng Hồ sơ và Riêng tư có ô icon màu nhấn, Riêng tư có tiêu đề nhóm "Riêng tư", ghi chú xoá là khung màu đỏ nhạt
  (--c-bad-soft), chip thú cưng màu xanh lá (sáng và tối).

## 9b. Vòng sửa cổng 2 (10/11)
Cổng 2 (Opus, 10/11) CHƯA ĐẠT: F1–F11 đạt, còn 3 chặn + 2 mục cùng vòng. Test: tests/acceptance/renterui5/
test_renterui5_fix2.py (xfail strict "RUI5FIX2"; Codex không sửa/bỏ đánh dấu, coordinator gỡ khi xanh).
- G1 Ai có số của nhu cầu đã đóng: máy chủ đã xoá kênh liên hệ, nên dòng môi giới không được có huy hiệu/pill rỗng
  (chỉ in ô kênh khi có kênh). Không ô nào trong dòng có khung mà không có chữ/ảnh/icon.
- G2 Riêng tư bấm "Không giữ" thành công: khối căn đã giữ và dòng "Lưu tới" biến mất ngay (tải lại trang như trang
  Đã giữ), trang vẫn ở trạng thái sẵn sàng.
- G3 Trang Đã giữ rỗng (khách có nhu cầu đang mở chạm ô "Đã giữ 0"): câu thân là khoá mới keep_empty_body đủ 5 ngôn
  ngữ (chỉ thêm dòng), khác tiêu đề keep_empty và khác tiêu đề trang keep_title; không mượn câu tiêu đề làm thân.
- G4 Trang Đã giữ sẵn sàng: đầu trang cách thẻ danh sách ≥ 8 px; dòng "Lưu tới" đánh dấu [data-keep-until] và màu
  --c-muted, giống khối Đã giữ trên Riêng tư.
- G5 Riêng tư lưu giữ/thả gặp lỗi mạng (không phải 401): rung lỗi, hai nút còn nguyên và bấm lại được (không nút nào
  bị khoá), có câu báo lỗi nhìn thấy (toast hoặc [data-keep-error]).
