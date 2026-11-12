# DUPCMP spec - "Cần xem -> Tin trùng" compares on the spot (round 0, Opus, 12/11/2026)

Base: dupcmp 5eb3235 (= main 3c8538c + mock). Approved mock (Khanh 12/11): ui/mock-dupcompare-2026-11-12/
(index.html = case 1, one old home; multi.html = case 2, three old homes; mock.js is the reference layout).
Acceptance tests: tests/acceptance/dupcmp/ (strict xfail, red by AssertionError on 5eb3235; test_guard_* are
green on purpose and pin what already works). Mutations: tests/acceptance/dupcmp/MUTATIONS.md.

Owner decisions this lane encodes (12/11), plus older ones still in force:
- D1 photos of both posts, two rows (Tin mới / Tin cũ), count + date, old row carries a status pill, tap = zoom.
- D2 compare table: Giá and Địa chỉ pinned on top; adds Địa chỉ, Tầng, Diện tích, Cọc, Thuê tối thiểu;
  groups "Khác nhau · N" then "Giống nhau hoặc thiếu tin · M"; one side empty shows "—" and is never coloured;
  Địa chỉ: one side contained in the other = a supplement, not a difference. The server computes the groups in
  ONE function; the page draws them and never recomputes.
- D3 old status pill + posting date; both raw texts in folded blocks. The raw text goes to the browser of the
  broker who owns both records, UNMASKED (only the mock masked phones).
- D4 several old homes (hold.old_ids >= 2): a row of pick cards, first one picked by default; the main button keeps
  the text "Cập nhật căn cũ" and sends the old_id of the picked card; the server refuses an old_id that is not in
  hold.old_ids or not owned by the broker (no change).
- D5 bottom buttons stay: main "Cập nhật căn cũ", secondary "Vẫn tạo tin mới". The duplicate-draft case
  (kind draft with an old home) uses the same compare block (its own button texts from CXDRAFT stay).
- D6 old photos and old raw text only when the old record belongs to the broker (same rule as _old_record).
  The four screen states (loading, empty, network error, 401) stay as UI.load gives them.
- Older, still in force: CANXEM 08/11 (one module review_queue for bot and web), CXTHUMB 08/11 (signed
  temporary photo URLs, never a raw Telegram file id, ownership re-checked when served), CXDRAFT 08/11
  (draft old = None when no match; draft buttons "Giữ làm căn mới"/"Gộp vào nháp kia"...), DUPUPDATE.

Raw text and the phone filters (checked, not changed): RAWDESC/DESCSRC filter phones out of text that can
reach a RENTER (description, /s/). This screen is broker-only and the existing "hold" detail already returns
raw_text unfiltered (review_queue.get_item kind hold). So no filter applies here; the coder must not route
these texts through the description filters. If Khanh later wants masking, it is a new decision.

## 1. Data (review_queue.py, domain layer, R24)

get_item(broker_id, "dup", token, photo_token=...) and get_item(broker_id, "draft", id, ...) when the draft has
an old home return, besides every key they return today (old, old_ids, diff, new, labels, thumbs ... stay):

new: adds
  thumbs     = the same list as item thumbs (signed URLs of the new post's photos)
  raw_text   = the new post's stored raw_text, byte for byte
  date_label = dd/mm of the item's received_at (dup: the question's created_at; draft: the listing's
               created_at) in Vietnam time (db.vntime), not the host clock

olds: a list, in hold.old_ids order (draft: draft_match old_ids order), ONE entry per old record that
_old_record returns for this broker (a foreign, deleted or missing old id is left out entirely: no id, no
title, no photos, no text). Each entry:
  id, kind ("listing" or "hold" for a pd: kept post), title (_label), status (raw column; "hold" for pd:)
  status_label: submitted, active -> "Đang đăng"; rented -> "Đã thuê"; negotiating -> "Đang thương lượng";
                deposited -> "Đã cọc"; draft, pending_info -> "Nháp"; expired -> "Hết hạn";
                uncertain -> "Chưa xác nhận"; pd: kept post -> "Bài chờ ảnh" (defaults, see Questions)
  date_label   dd/mm of created_at in Vietnam time
  photo_count, thumbs: listing -> _listing_thumbs(row); pd: kept post -> _held_thumbs("hold", pd_id, n)
               (no photo_token -> [] exactly like today)
  raw_text     stored raw_text, unmasked
  fields       readable values incl. address (below), area_m2, floor_number, deposit_months, min_lease_months
  rows         the compare table for (new, this old), from the ONE compare function below
  diff         keys of rows whose differs is true (pinned rows included), row order
  diff_count   number of rows in group "diff"; same_count = number of rows in group "same"
old: stays the FIRST olds entry (keeps today's keys id/title/fields/kind/status, may carry the new ones);
  draft without a match keeps old = None (CXDRAFT). Top-level diff = olds[0].diff.

The ONE compare function (new name, e.g. review_queue.compare_rows(new_parsed, old_parsed, labels)):
  Row order (COMPARE_FIELDS): price_vnd, address, district, bedrooms, bathrooms, property_type, area_m2,
  floor_number, furnishing, available_from, deposit_months, min_lease_months, pet_policy.
  address = ", ".join of building_name, "căn " + unit_number, street, ward (empty parts skipped; "" when none).
  Each row: {key, label, new, old, differs, group}. new/old are the raw values (None when empty; address the
  joined string or None). differs: both sides non-empty AND different. Numbers compare by value (2 == 2.0).
  address differs only when neither folded string contains the other (fold = lower case, no diacritics,
  collapsed spaces; "Hòa"/"Hoà" spellings fold the same).
  group: "pin" for price_vnd and address (always, even when they differ); else "diff" if differs, else "same".
  rows are returned pins first, then every "diff" row, then every "same" row, each in row order.
  labels: Vietnamese labels, address -> "Địa chỉ" (listing_rules.listing_field_label for the others).
Bot callers are unchanged; nothing here imports telegram or webapp.

## 2. Actions (unchanged code paths, now covered by guards)

POST /api/canxem/dup/<token>/update {"old_id": X}: review_queue.dup_update already refuses X not in
hold.old_ids (400 bad_target, nothing changes, hold stays open) and an X the broker does not own
(update_listing_from_duplicate not_found -> hold reopened -> 400). Keep both. A picked second old home is
the one updated; the first is untouched. Draft: draft_update keeps its own check against draft_match old_ids.

## 3. Page (webapp/static/v2/pages-canxem.js, front-end layer; app2.css for styles, colours via tokens only)

dup detail and draft-with-old detail draw (selectors are the test contract):
- [data-cx-photorow="new"] and [data-cx-photorow="old"]: header with "Tin mới"/"Tin cũ", the photo count
  and the date_label; the old header shows status_label as a pill. Each photo is a button [data-zoom]
  holding an img whose src is the server thumb URL. Tapping [data-zoom] opens [data-cx-lightbox] (visible)
  showing that photo; tapping it (or its close button) hides it. No photo: a short note, no buttons.
- [data-cx-compare] holding one [data-cx-row="<key>"] element per server row, in server order; inside each
  row the new and old cells are [data-cx-cell="new"] and [data-cx-cell="old"]; a cell whose value is empty
  reads "—"; both cells of a row with differs true carry class is-diff, no other cell does.
- group headers [data-cx-group="diff"] reading "Khác nhau · <diff_count>" (only when diff_count > 0) and
  [data-cx-group="same"] reading "Giống nhau hoặc thiếu tin · <same_count>" (only when same_count > 0).
  Counts and colouring come from the server rows; the page never compares values itself.
- details[data-cx-raw="new"] and details[data-cx-raw="old"], closed by default, holding the raw texts.
- olds.length >= 2: [data-cx-old="<old id>"] pick cards (role radio, aria-checked), first checked by default,
  showing price, address (or district), type · bedrooms · status_label. Tapping one redraws photo row, table
  and raw text for that old home (haptic select) without a new request.
- Bottom buttons: dup -> main "Cập nhật căn cũ" sending {"old_id": <picked card id>}, secondary
  "Vẫn tạo tin mới" (confirm as today). Draft-with-old keeps CXDRAFT texts and sends the picked id too.
- The "Xem tin cũ ›" link follows the picked old home when it is a listing.
Rules: no hex colours, no fetch/window.Telegram/location in the page, four states through UI.load.

## 4. Files to touch (layer)
review_queue.py (domain: compare function, olds, labels, dates) - webapp/api_canxem.py (no change expected:
it already passes get_item through) - webapp/static/v2/pages-canxem.js + app2.css (front-end).
Do not touch: webapp/share.py, /s/ pages, renter_* files, descsrc/rawdesc/listing_ai/offtopic modules,
bot.py lines ~1136-1280.

## 5. Must not happen
- An old record of another broker shows its id, title, photos or raw text.
- A one-side-empty field counted or coloured as a difference.
- The page computing its own differences or groups.
- The update button sending olds[0] after another card was picked; an old_id outside the hold updating anything.
- Today's keys disappearing (old, old_ids, diff, new.fields, thumbs), or draft old turning non-None without a match.

## 6. Questions for Khanh (defaults applied in the tests where they matter)
Q1 Pill for an old record that is a kept post (pd:, not yet a listing): default "Bài chờ ảnh". Not tested.
Q2 Pills for expired / uncertain old homes (mock silent): default "Hết hạn" / "Chưa xác nhận". Not tested.
Q3 Date on the old row = created_at (posting date), not last update. Tested as created_at.
