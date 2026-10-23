# PASTE-NOPHOTO fixed mutation list (gate round 0, rule G1)

Written by the gate before any code. From round 1 the gate applies each
mutation below to Codex's implementation (in process, monkeypatch or code edit
re-applied after importlib.reload) and runs ONLY the named test file(s). Each
named test must turn red. A mutation that leaves every named test green fails
the round. Codex may not edit this file or the tests in this folder (R21).

Test files:
  BOT = tests/acceptance/paste_no_photo/test_paste_no_photo_bot.py
  PAR = tests/acceptance/paste_no_photo/test_paste_no_photo_parity.py

Where a mutation names "the keep function", "the lookup function", "the
delete function" or "the expiry rule", it means the shared domain functions
Codex adds for the separate kept-post store (spec section 5: a new db module).
Codex must name them in the report; the gate maps them before mutating.

## Mutations

M1. feat_intake._process_buffer: put back the early return after sending
    the no_photo reason when there are 0 photos (nothing kept).
    Red: BOT test_done_without_photo_keeps_post_tells_photo_needed_and_creates_no_listing,
    BOT test_kept_post_survives_restart_and_photo_completes_it, PAR (whole file).

M2. bot.on_text: put back "không có ảnh cũng được" in the first reply to a paste.
    Red: BOT test_paste_reply_no_longer_promises_a_listing_without_photo.

M3. The keep function: hold kept posts in a module level dict (RAM) instead of
    the DB file.
    Red: BOT test_done_without_photo_keeps_post_tells_photo_needed_and_creates_no_listing,
    BOT test_kept_post_survives_restart_and_photo_completes_it.

M4. The keep function: write the kept post as a tg_listings row with status
    draft or pending_info instead of the separate store.
    Red: BOT test_done_without_photo_keeps_post_tells_photo_needed_and_creates_no_listing,
    BOT test_kept_posts_use_no_hourly_quota_and_no_listings_count, PAR.

M5. db.count_recent_listings (db/listings.py): also count rows of the kept-post
    store for the broker.
    Red: BOT test_kept_posts_use_no_hourly_quota_and_no_listings_count.

M6. The keep function: increment brokers.listings_count when a post is kept.
    Red: BOT test_kept_posts_use_no_hourly_quota_and_no_listings_count.

M7. db.count_recent_identical_texts (db/spam.py): also count kept posts.
    Red: BOT test_same_text_kept_three_times_is_not_punished_as_duplicate.

M8. The expiry rule: 7 days (reuse RESUME_DRAFT_DAYS) instead of 3 days.
    Red: BOT test_kept_post_older_than_three_days_is_never_completed.

M9. The expiry rule: 1 day (or 2 days) instead of 3 days.
    Red: BOT test_kept_post_still_completes_just_inside_three_days.

M10. The lookup function: ignore the expiry time (return expired posts).
     Red: BOT test_kept_post_older_than_three_days_is_never_completed.

M11. The lookup function: drop the broker filter (match by chat or by newest
     row of anyone).
     Red: BOT test_another_brokers_photo_never_completes_my_kept_post.

M12. feat_intake._handle_single_photo: check the 2-hour stray-photo branch
     before looking up a kept post.
     Red: BOT test_photo_after_kept_post_completes_it_instead_of_stray_question.

M13. After a kept post is completed by a photo, do not delete its row.
     Red: BOT test_photo_after_kept_post_completes_it_instead_of_stray_question.

M14. Several kept posts and one photo: attach the photo to the newest kept
     post without asking.
     Red: BOT test_second_paste_is_its_own_post_and_photo_asks_which[after_first_kept],
     BOT test_second_paste_is_its_own_post_and_photo_asks_which[inside_first_window].

M15. bot.on_text: leave bot.py:804-808 as it is (a second paste inside the
     open window is appended to the first post's texts).
     Red: BOT test_second_paste_is_its_own_post_and_photo_asks_which[inside_first_window].

M16. feat_intake.handle_forward_text: keep the old behaviour (refuse and drop
     when there is no photo).
     Red: BOT test_forwarded_text_without_photo_is_kept_answers_the_forward_and_completes.

M17. Forwarded text: send the kept-post notice without reply_to_message_id.
     Red: BOT test_forwarded_text_without_photo_is_kept_answers_the_forward_and_completes.

M18. utils.clear_pending_steps / feat_intake.release_pending_steps: pop the
     open collection buffer without keeping its text.
     Red: BOT test_start_and_menu_never_drop_the_post[start-still_collecting].

M19. feat_intake.release_pending_steps: also delete the broker's kept posts
     (for every caller).
     Red: BOT test_start_and_menu_never_drop_the_post[start-kept],
     [menu-kept], [menu_button-kept],
     BOT test_huy_keeps_kept_posts_and_photo_still_completes_it.

M20. /huy path (feat_listings.cmd_cancel_addphoto or the delete function):
     delete kept posts of every broker (no broker filter).
     Red: BOT test_huy_keeps_kept_posts_and_photo_still_completes_it.

M21. /huy path: delete the broker's own kept post (even with a notice).
     Owner 23/10: /huy cancels only the step in progress; only the cancel
     button deletes a kept post.
     Red: BOT test_huy_keeps_kept_posts_and_photo_still_completes_it.

M22. Cancel button callback: delete by id without checking the tapping broker
     owns the post.
     Red: BOT test_cancel_button_deletes_only_own_post_even_after_restart.

M23. Cancel button callback: read the post id from ctx.user_data instead of
     the callback data (lost on restart).
     Red: BOT test_cancel_button_deletes_only_own_post_even_after_restart.

M24. Kept-post notice: remove the cancel button.
     Red: BOT test_done_without_photo_keeps_post_tells_photo_needed_and_creates_no_listing,
     BOT test_cancel_button_deletes_only_own_post_even_after_restart,
     BOT test_forwarded_text_without_photo_is_kept_answers_the_forward_and_completes.

M25. feat_intake._flush_after: with 0 photos keep asking "đủ chưa" and keep the
     post only when "Đủ rồi" is tapped.
     Red: BOT test_post_is_kept_when_collection_window_ends_without_tapping_done.

M26. Photo first: do not store a photo-only collection (single photo) in the
     DB when the window ends.
     Red: BOT test_photos_first_are_kept_and_text_after_restart_completes_one_listing[single_photo].

M27. feat_intake._flush_media_group: do not store an album without caption in
     the DB.
     Red: BOT test_photos_first_are_kept_and_text_after_restart_completes_one_listing[album_no_caption].

M28. photo_rules.can_save: accept 0 photos.
     Red: PAR, BOT test_done_without_photo_keeps_post_tells_photo_needed_and_creates_no_listing.

M29. The expiry rule: compute "now" with SQLite's own clock instead of the
     shared clock (time.time / db.vntime).
     Red: BOT test_kept_post_older_than_three_days_is_never_completed.

Owner decisions 23/10 (cap of 5, expiry told in the morning digest):

M30. The keep function: no cap (a sixth kept post leaves all six kept).
     Red: BOT test_sixth_kept_post_drops_the_oldest_and_says_so.

M31. The cap drops the newest kept post (or refuses the new post) instead of
     the oldest.
     Red: BOT test_sixth_kept_post_drops_the_oldest_and_says_so.

M32. The cap drops the oldest kept post without telling the broker.
     Red: BOT test_sixth_kept_post_drops_the_oldest_and_says_so.

M34. Expiry: drop the expired row without any line in the morning digest.
     Red: BOT test_expiry_is_told_once_in_the_morning_digest_and_the_row_is_dropped.

M35. Expiry: tell the broker by a separate send_message (cleanup job or on
     the next photo) instead of a line in the morning digest.
     Red: BOT test_expiry_is_told_once_in_the_morning_digest_and_the_row_is_dropped.

M36. Expiry line: keep it in the digest every morning (no "already told"
     mark), so it shows again on 22/10.
     Red: BOT test_expiry_is_told_once_in_the_morning_digest_and_the_row_is_dropped.

M37. Expiry line: added to the digest but the expired row is not deleted.
     Red: BOT test_expiry_is_told_once_in_the_morning_digest_and_the_row_is_dropped.

M38. Expiry: the morning digest drops posts kept less than 3 days (cutoff
     2 days or computed from the digest day start).
     Red: BOT test_expiry_is_told_once_in_the_morning_digest_and_the_row_is_dropped
     (asserts the post is still kept after the 19/10 and 20/10 ticks).

M39. Expiry line placed in the midday or evening digest instead of the
     morning digest.
     Red: BOT test_expiry_is_told_once_in_the_morning_digest_and_the_row_is_dropped.

## Must not happen

- A tg_listings row is created from a paste, a forward or a photo-first
  collection that has no photo (owner 19/10 stays).
- The pasted text is lost after "Đủ rồi", after the collection window ends,
  after a restart, after /start, /menu or a menu button.
- The old answer "Cần có ít nhất 1 ảnh để lưu tin." is the last thing the
  broker sees for a post that was kept, or the bot still promises
  "không có ảnh cũng được".
- A kept post counts toward the hourly listing quota, the identical-text
  duplicate count, or brokers.listings_count.
- A photo completes a kept post older than 3 days, or a kept post of another
  broker.
- Two pasted posts end up in one listing raw_text, or a photo is attached to
  one of several kept posts before the broker chooses.
- The stray-photo question ("Ảnh này cho tin ... phải không anh?") is asked
  while a kept post is waiting for that photo.
- /huy, /start or a menu button removes any kept post (own or another
  broker's) or a saved listing. Only the cancel button deletes a kept post
  (owner 23/10).
- A sixth kept post makes the broker lose a newer post, or the oldest one is
  dropped without a plain notice (owner 23/10).
- An expired post is told by a separate message, told twice, told outside
  the morning digest, or stays in the DB after the digest that told it; or a
  post is dropped before 3 days (owner 23/10).
- Any mini app or webapp/api.py change in this lane (owner 23/10).
- The cancel button of one broker deletes another broker's kept post, or does
  nothing after a restart, or raises on a second tap.
- The kept-post store is a table whose name starts with tg_listings or
  tg_events (the acceptance scan treats those as listing tables), or stores
  the text in a form that is not readable as the pasted text.
- Expiry is computed from anything other than the shared clock.
- New rules (keep, lookup, expiry, ownership, counting) are written inside a
  Telegram handler instead of a shared domain function in db/ (R24, G8).
- Any file in tests/acceptance/paste_no_photo/ is edited, renamed, skipped or
  xfailed by Codex (R21).
