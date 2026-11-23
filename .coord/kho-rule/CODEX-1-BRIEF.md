# Codex round 1: duplicate-home kho rule (22/11/2026)

Report in Vietnamese only, at most 40 lines.

Worktree, the only place you may write: D:\TrueNest\TrueNestAssistant\.claude\worktrees\nifty-davinci-80c25c
Branch: feat/kho-rule-22-11. Base for comparison with main: 6af238e0. The acceptance tests are committed at HEAD.

## Read first
1. D:\TrueNest\codex_rules.md (all rules, especially R1, R2, R10, R20, R21, R24, R25, R26)
2. C:\Users\quock\.claude\projects\D--TrueNest-TrueNestAssistant\memory\project-kholabel-scope-decision-22-11.md (owner decisions)
3. .coord/kho-rule/spec.md sections 2.0 to 2.L, 3, 4.1, 4.2, 4.4, 5, 6.A row 1, 7, 8

## Task
Implement row 1 of spec section 6.A only: grouping by broker, holding a price at read time, the one gate in db,
five photos, age, card builder, the seven fields, updated date, links.

Files you may change:
- db/same_unit.py, db/unit_pick.py, db/public_stock.py, db/kho_review.py, db/kho_age.py
- db/kho_price.py (new, read part only)
- webapp/kho_public.py, db/listings.py, db/core.py
- webapp/api_admin.py (only to refuse "shown")

Do not change any other file. If the round cannot pass without another file, stop and report it.
Never change db/same_home.py, _judge_cross_broker, the intake flow, the behaviour of db/matching.py, or QUALITY_MIN.
No new user-visible sentence: the API returns error codes only. TEXTS-DRAFT.md is NOT approved, do not use it.
A technical default in spec section 10 is not an owner decision. Follow it, and do not label it as decided.

## Must pass
In tests/acceptance/kho_rule, the ten files test_kr_ plus:
ab_price, c_incomplete, d_hold, d_group, efh_card, j_links, mock_fields, photos, schema, updated (252 cases).
Cases of other rounds that are green at HEAD must stay green.

## Old tests that contradict the new rule (spec section 8)
Do not edit, skip or xfail them, and do not bend the rule to keep them green. Another round fixes those fixtures.
Report each one that turns red, with the decision it contradicts. Any other old test turning red is your regression.

## Limits
- No commit, push, merge, deploy, stash, VPS, downloads, messages to anyone, or writes to another worktree.
- Run app code only through pytest with a temp database. Never open secrets, *.session, key or token files.
- No background polling loops. If quota runs out, stop and report what is done.
- If a command is refused or blocked, stop and report it. Do not work around it. This includes pregate (R20).
- If the plan or a test looks wrong, say so with file:line and the reason.

## Report
Files changed, per-file test counts you ran, old tests turned red with reason, pregate output, what is not checked.
