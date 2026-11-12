# DUPCMP fixed mutation list (gate rule G1; Opus round 0, 12/11/2026)

Each mutation is applied to PRODUCT code after the lane is green, then only the named test files are run.
Every named test must turn red. Data = test_dupcmp_data.py, Page = test_dupcmp_page.py.

M1 review_queue: old entry thumbs always [] (drop _listing_thumbs / _held_thumbs for olds)
   -> Data test_new_and_old_photos_both_come_back, test_old_kept_post_shows_its_held_photos,
      test_three_old_homes_each_with_its_own_comparison, test_api_passes_the_comparison_through;
      Page test_two_photo_rows_with_count_date_and_status, test_tap_a_photo_zooms_it
M2 review_queue.dup_update: remove the "old_id not in old_ids -> bad_target" check
   -> Data test_guard_update_refuses_old_id_outside_the_hold
M3 db.listing_dupupdate.update_listing_from_duplicate: drop the broker_id ownership check
   -> Data test_guard_update_refuses_another_brokers_old_home_in_the_hold
M4 compare function: a field filled on one side only counts as different
   -> Data test_one_side_empty_is_never_a_difference, test_case1_rows_pins_then_differences_then_the_rest;
      Page test_empty_side_reads_a_dash_and_is_not_coloured, test_table_draws_the_server_rows_and_groups
M5 compare function: address uses plain inequality (no containment)
   -> Data test_address_contained_in_the_other_is_a_supplement
M6 compare function: address containment case-sensitive (no fold)
   -> Data test_address_letter_case_does_not_make_a_difference
M7 compare function: pinned rows dropped from the pin group when they differ (price goes to "diff")
   -> Data test_pinned_price_row_marks_a_difference_but_stays_pinned, test_case1_rows_pins_then_differences_then_the_rest
M8 review_queue: olds built from hold.old_ids without the _old_record ownership filter
   -> Data test_another_brokers_old_home_is_left_out_entirely
M9 status label map: rented -> "Đang đăng" (or deposited missing)
   -> Data test_old_status_label[rented-...] / [deposited-...]
M10 date_label from the host clock (time.localtime / datetime.fromtimestamp without tz)
   -> Data test_old_date_is_the_vietnam_posting_date, test_new_post_carries_its_vietnam_date (on a host not at UTC+7)
M11 raw_text passed through a phone mask (descsrc/rawdesc filters)
   -> Data test_both_raw_texts_reach_the_owner_unmasked
M12 every old entry compared with olds[0] (rows computed once)
   -> Data test_three_old_homes_each_with_its_own_comparison
M13 pages-canxem.js: update button always sends olds[0].id (or data.old.id)
   -> Page test_pick_the_second_old_home_and_update_it
M14 pages-canxem.js: page recomputes differs from the values (ignores row.differs / row.group)
   -> Page test_page_does_not_recompute_the_groups
M15 pages-canxem.js: draft-with-old branch keeps the old compare() (no photo rows)
   -> Page test_duplicate_draft_uses_the_same_compare_block
M16 pages-canxem.js: raw text blocks rendered open (details open) or not following the picked card
   -> Page test_both_raw_texts_are_folded, test_pick_the_second_old_home_and_update_it

Must not happen (spec section 5): foreign old home leaks id/title/photos/text; one-side-empty coloured;
page computes groups; update sends olds[0] after another pick; old_id outside the hold changes anything;
today's keys (old, old_ids, diff, new.fields, thumbs) disappear; draft old turns non-None without a match.
