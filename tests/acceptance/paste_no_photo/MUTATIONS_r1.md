# PASTE-NOPHOTO fixed mutation list, gate round 1 NEW tests (rule G1)

Added by the gate after round 1. This file adds to MUTATIONS.md and does not
change it. From round 2 the gate applies each mutation below to Codex's
implementation (code edit in a gate copy, restored after) and runs only the
named tests. Each named test must turn red. Codex may not edit this file or
the tests in this folder (R21).

Test file:
  R1 = tests/acceptance/paste_no_photo/test_pnp_gate_r1.py

"The photo routing function" and "the text routing function" mean the shared
domain functions in db/paste_drafts.py that fix list item F8 asks for. Codex
names them in the report; the gate maps them before mutating.

## Mutations

N1. Photo routing: ignore the caption (a photo or album with caption goes to
    the only kept post, as in round 1).
    Red: R1 test_album_with_caption_is_a_new_post_not_swallowed_by_the_kept_post,
    R1 test_single_photo_with_caption_is_a_new_post_not_swallowed.

N2. Album with one kept post: attach only the last photo of the album.
    Red: R1 test_captionless_album_with_one_kept_post_attaches_every_photo.

N3. Album with several kept posts: ask with buttons but do not store the
    waiting album photos (or store them in ctx.user_data only, then restart).
    Red: R1 test_album_with_several_kept_posts_completes_the_chosen_post.

N4. Window end with no photo: keep the row but leave the buffer in RAM and send
    nothing when a photo arrives (round 1 behavior).
    Red: R1 test_photo_after_window_ended_without_tap_gets_an_answer.

N5. When a buffer that has a kept row is made into a listing, do not delete
    that row.
    Red: R1 test_completed_post_leaves_no_kept_copy_and_never_makes_a_second_listing.

N6. bot.on_text: keep the open buffer again on a second paste even when it
    already has a kept row (writes the first post twice).
    Red: R1 test_second_paste_after_window_end_keeps_each_post_once.

N7. Photo routing: treat a photo-only row as a text post waiting for a photo
    (complete it with the new photo).
    Red: R1 test_second_photo_joins_the_photo_first_post_instead_of_an_empty_listing.

N8. The cap: count every row of the broker, expired ones included.
    Red: R1 test_expired_posts_do_not_count_toward_the_cap_of_five.

N9. Expiry: delete expired rows when the morning digest is built, not when it
    is sent (round 1 behavior).
    Red: R1 test_post_expiring_after_the_morning_brief_is_told_next_morning.

N10. Expiry: tell a post that expired after today's digest again in the
     midday or evening digest, or twice.
     Red: R1 test_post_expiring_after_the_morning_brief_is_told_next_morning.

N11. Put back any one of the round 1 double-encoded strings (feat_intake.py
     cancel text, choice question, choice labels, text after a choice).
     Red: R1 test_cancel_confirmation_is_readable_vietnamese,
     R1 test_album_choice_question_and_labels_are_readable_vietnamese,
     R1 test_text_after_picking_a_post_is_readable_vietnamese (the one whose
     string was broken).

## Must not happen (adds to MUTATIONS.md)

- A photo or album that carries text is attached to an older kept post, or
  its text is lost.
- Any photo of an album is dropped, or photos waiting for a choice are lost on
  the tap or on a restart.
- The same post is stored twice, or a post already made into a listing can
  make a second listing.
- A listing is made with no text from photos waiting for their text.
- Expired posts count toward the cap of 5, or make the broker read that the
  oldest post was dropped.
- An expired post is deleted without its one digest line, whatever the hour
  it expires.
- Any text the broker reads is double-encoded or has its accents removed.
