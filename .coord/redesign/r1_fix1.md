REDESIGN R1 — fix round 1 (coordinator, 05/11 ~10:30 Calgary)

State measured by the coordinator on tree D:\TrueNest\TrueNestRD:
- tests/acceptance/redesign: 32 passed (72 s), run by the coordinator.
- Screenshots 390x844 light, real server + demo DB: home, list, matches, detail, compared with UI/mock-redesign-2026-11-05/shots/board-light.png.

Structure is right. The styling is not finished. The 6-line app2.css diff did not reset button chrome or size the hero. Fix only these, in app2.css unless stated:

1. Native button chrome shows: a grey square border and box around
   - `.tn-sel`: the selection circle on Căn hợp,
   - the call button in the contact card,
   - the "Chọn để gửi" text button on the list.
   Reset border, background, padding and appearance for every button the redesign added. Keep the 44px tap area and the visible ring/circle sizes from mock.css.
2. Detail hero: it is a ~220px box, not a full-width 166px hero. Match mock `.hero`. The "Điểm AI 42" badge overlaps a broken white strip at the top of the image.
3. Detail: the "Hoạt động" heading peeks above the bottom bar in the first frame. The mock rule is `.sec--gap { padding-top: 40px; }` before the reference sections. Ensure no text sits within 16px above the bar top.
4. Detail bottom bar: "Hẹn xem" must be the tinted secondary button (mock `.btn--t`), not bare text.
5. "Còn trống" pill has a dark outline. Match mock `.pill`, which has no border.
6. Căn hợp header "5 căn hợp · hợp nhất trước" wraps to 2 lines at 390px next to "Chọn 3 căn hợp nhất". Keep it one line: shorten or ellipsize the left side, never the action.
7. Home with 3 fresh clients (status new) shows no "Khách cần căn" group. Confirm against spec §(hub) whether followups should list them. If the empty group is correct by spec, say so in the report with the followups rule you read. Do not change server code.
8. router.js: the new block calls `root.history.replaceState` directly. Spec §1 says no router change is expected. Four-layer rule: URL and history go through platform.js (PF). Either remove the block, if no acceptance test needs it, or move the history write into a PF function.
9. Delete the temporary dirs you created at the repo root (.tmp-redesign-tests, .wrangler). Put temporary files under the scratch dir the tests already ignore.

Rules: same as prompt_r1.md. No ad-hoc probe scripts, and do not print HTML. Check with:
- `pytest tests/acceptance/redesign -q`, which must stay 32 passed,
- the R26 files once at the end.
Write the report to the -o file with exact counts.
