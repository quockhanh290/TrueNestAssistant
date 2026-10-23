# PASTE-NOPHOTO fixed mutation list, gate round 2 NEW tests (rule G1)

Added by the gate after round 2. This file adds to MUTATIONS.md and
MUTATIONS_r1.md and does not change them. From round 3 the gate applies each
mutation below to Codex's implementation (code edit in a gate copy, restored
after) and runs only the named tests. Each named test must turn red. Codex may
not edit this file or the tests in this folder (R21).

Test file:
  R2 = tests/acceptance/paste_no_photo/test_pnp_gate_r2.py

## Mutations

N14. Window end with no photo: after the kept notice, still send the
     "Anh gửi đủ chưa ạ?" question with its Đủ rồi button, or leave the buffer
     in RAM (round 2 behavior).
     Red: R2 test_window_end_without_tap_sends_only_the_kept_notice_and_leaves_ram.

N15. A cleanup caller other than /start, menu and /huy (the client flow entry
     /clients) keeps the post without sending the kept notice, or parks the
     notice so a later command sends it after the post became a listing.
     Red: R2 test_clients_command_during_collection_tells_the_kept_post_then_and_never_later.

N16. The keep decision ignores the guided flag (a guided photo buffer dropped
     by /start is kept as a photo-only post).
     Red: R2 test_guided_photos_dropped_by_start_never_join_the_next_post.

N17. The choice callback takes (deletes) the waiting photos before it checks
     that the chosen post still exists.
     Red: R2 test_choice_tap_on_a_cancelled_post_keeps_the_photo_for_the_other_choice.

## Must not happen (adds to the earlier lists)

- The broker reads that the post is kept and, in the same moment, a question
  that offers to process it now.
- A post is kept with no notice, or a notice arrives for a post that no longer
  waits for a photo.
- Photos from an intake the broker dropped end up on another listing.
- A tap on a dead choice destroys the photos the live choice needs.
