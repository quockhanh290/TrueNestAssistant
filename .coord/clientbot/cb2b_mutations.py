"""CB2b mutations (81 from tests/acceptance/cb2b/MUTATIONS.md + 3 for test_cb2b_r2.py = 84).

Format for scripts/dev/gate_mut_plugin.py: MUTATIONS = {name: (patch_fn, [target tests])}.
Every patch runs inside the pytest process (pytest_configure) and rewrites functions in memory by editing their
source text and re-exec'ing it in the module; nothing on disk is touched. A patch whose `old` text is not found in the
current source raises RuntimeError("BUILD_ERROR ...") and the runner records LOI DUNG (not a catch).
Targets are test names, optionally with one or more [param] fragments.
"""
import importlib
import inspect
import pathlib
import re
import textwrap

M = {}


def _build_error(msg):
    raise RuntimeError("BUILD_ERROR " + msg)


def sp(modname, func, *edits):
    """Source patch: edits are (old, new) or (old, new, count)."""
    mod = importlib.import_module(modname)
    fn = getattr(mod, func)
    src = textwrap.dedent(inspect.getsource(fn))
    for e in edits:
        old, new = e[0], e[1]
        count = e[2] if len(e) > 2 else 1
        if src.count(old) != count:
            _build_error(f"{modname}.{func}: expected {count} x {old!r}, found {src.count(old)}")
        src = src.replace(old, new)
    exec(compile(src, getattr(mod, "__file__", modname), "exec"), mod.__dict__)


def setattr_(modname, name, value):
    setattr(importlib.import_module(modname), name, value)


def mut(num, tests, *fns):
    def patch():
        for f in fns:
            f()
    M[f"M{num}"] = (patch, list(tests))


def S(modname, func, *edits):
    return lambda: sp(modname, func, *edits)


def regex_sub(modname, name, pattern):
    return lambda: setattr_(modname, name, re.compile(pattern))


RP = "renter_post"
RS = "db.renter_scan"
SQ = "db.send_queue"
MA = "db.match"
DI = "feat_renter_dispatch"
API = "webapp.api"

MONEY_TOKEN_COND = '(not token.startswith(("+", "0")) and _GROUPED_MONEY.fullmatch(token)\n            and re.split(r"[.,]", token)[-1] == "000")'

# ---- mask_contacts family
mut(1, ["test_a_budget_string_survives_masking[100.000.000]"],
    S(RP, "_mask_digitish", ("_GROUPED_MONEY.fullmatch(compact)", "False")),
    S(RP, "mask_contacts", ("_GROUPED_MONEY.fullmatch(token)", "False")))
mut(2, ["test_a_budget_string_survives_masking[123456789k]"],
    S(RP, "_mask_digitish", ("if _MONEY_SUFFIX.match(compact):", "if False:")))
mut(3, ["test_a_phone_or_handle_is_removed[+84 905 123 456]"],
    regex_sub(RP, "_DIGITISH", r"\+?\d+(?!\w)"))
mut(4, ["test_a_phone_or_handle_is_removed[lien he @lan_thue]"],
    regex_sub(RP, "_HANDLE", r"(?<!\w)@[A-Za-z0-9_]{10,}"))
mut(5, ["test_a_link_email_or_app_handle_is_removed[wa.me/84905123456]"],
    regex_sub(RP, "_LINK", r"(?i)\b(?:https?://|t\.me/|zalo\.me/)\S+"))


def _m6():
    # a phone right after money is swallowed as money: money exception applies to the whole run
    sp(RP, "_mask_digitish", ("if _MONEY_SUFFIX.match(compact):", "if re.match(r'(?i)\\s*\\d', compact):"))


mut(6, ["test_money_next_to_a_phone_keeps_the_money_and_loses_the_phone"], _m6)


def _wrap_post(extra):
    def patch():
        mod = importlib.import_module(RP)
        orig = mod.build_broker_post

        def build_broker_post(request_row):
            return orig(request_row) + "\n" + extra(request_row, mod)
        mod.build_broker_post = build_broker_post
    return patch


mut(7, ["test_broker_post_never_carries_who_the_renter_is"],
    _wrap_post(lambda row, mod: str((row or {}).get("original_text") or "")))
mut(8, ["test_broker_post_never_carries_who_the_renter_is"],
    _wrap_post(lambda row, mod: "\n".join(f"{k}: {v}" for k, v in mod._fields(row).items())))

# ---- queue / bridge
mut(9, ["test_fetch_unsent_can_be_limited_to_one_kind"],
    S("db.renter", "fetch_unsent_messages", ("if kinds is not None:", "if False:")))
mut(10, ["test_pin_fetch_unsent_default_output_is_every_kind_in_order"],
    S("db.renter", "fetch_unsent_messages", ("kinds=None):", 'kinds=("renter_request_created",)):')))
mut(11, ["test_crash_after_bridge_before_mark_makes_no_second_match_request"],
    S(RS, "bridge_request", ("    if existing:", "    if False:")))
mut(12, ["test_dispatch_leaves_other_message_kinds_unsent"],
    S(RS, "dispatch_once", (', kinds=("renter_request_created",)', "")))
mut(13, ["test_crash_during_the_scan_does_not_lose_the_request"],
    S(RS, "dispatch_once", ("for mr_id in ids:", "for mr_id in bridged:")))
mut(14, ["test_match_request_row_holds_no_renter_original_text"],
    S(RS, "bridge_request", ('summary = match.request_summary_line({"client_id": client_id}, path=path)',
                             'summary = row.get("original_text") or ""')))
mut(15, ["test_stored_summary_is_the_broker_flow_summary_line"],
    S(RS, "bridge_request", ('summary = match.request_summary_line({"client_id": client_id}, path=path)',
                             'summary = "Yeu cau thue moi"')))

# ---- prefilter
PASS = "if matching._passes_hard(listing, criteria):"
mut(16, ["test_prefilter_never_drops_a_broker_the_full_matcher_keeps"],
    S(RS, "prefilter_broker_ids", (PASS, PASS[:-1] + ' and (not criteria.get("district") or listing["parsed"].get("district") == criteria.get("district")):')))
mut(17, ["test_prefilter_never_drops_a_broker_the_full_matcher_keeps"],
    S(RS, "prefilter_broker_ids", (PASS, PASS[:-1] + ' and not (listing["parsed"].get("ward") and not listing["parsed"].get("district")):')))
mut(18, ["test_prefilter_never_drops_a_broker_the_full_matcher_keeps"],
    S(RS, "prefilter_broker_ids", (PASS, PASS[:-1] + ' and not isinstance(listing["parsed"].get("price_vnd"), str):')))
mut(19, ["test_prefilter_removes_brokers_rather_than_passing_everyone"],
    S(RS, "prefilter_broker_ids", (PASS, "if True:")))
mut(20, ["test_scan_never_picks_a_non_positive_broker"],
    S(RS, "_candidate_rows", ('" WHERE b.user_id > 0 AND l.status=\'submitted\'"', '" WHERE l.status=\'submitted\'"')))
mut(21, ["test_scan_respects_the_lead_off_switch_and_default_on"],
    S(RS, "_candidate_rows", ("COALESCE(b.notify_match,1)=1", "COALESCE(b.notify_match,0)=1")))
mut(22, ["test_scan_skips_a_broker_already_told_or_already_engaged"],
    S(RS, "_candidate_rows", ('"   WHERE n.request_id=? AND n.broker_id=b.user_id)"', '"   WHERE n.request_id=? AND 0)"')))

ALL_BROKERS = 'broker_ids = [row[0] for row in connect(path).execute("SELECT user_id FROM brokers WHERE user_id > 0").fetchall()]'
mut(23, ["test_scan_ranks_only_the_brokers_the_prefilter_kept"],
    S(RS, "scan_request", ("broker_ids = prefilter_broker_ids(match_request_id, path=path)", ALL_BROKERS)))
mut(24, ["test_every_matching_broker_is_told_whatever_the_renter_cap"],
    S(RS, "scan_request", ("for broker_id in broker_ids:", "for broker_id in broker_ids[:renter_owner.request_cap(request, path=path)]:")))

# ---- dispatcher
mut(25, ["test_the_scan_runs_off_the_event_loop_thread"],
    S(DI, "dispatch_tick", ("await asyncio.to_thread(renter_scan.dispatch_once)", "renter_scan.dispatch_once()")))
mut(26, ["test_dispatch_tick_queues_and_never_sends_a_private_message"],
    S(DI, "dispatch_tick", ("    channel_id = getattr(config",
                            "    from db.core import connect as _c\n"
                            "    for _r in _c().execute(\"SELECT broker_id FROM send_queue WHERE status='queued'\").fetchall():\n"
                            "        await ctx.bot.send_message(chat_id=_r[0], text='x')\n"
                            "    channel_id = getattr(config")))
mut(27, ["test_private_message_shows_at_most_three_listing_lines"],
    S(RS, "_listing_lines", ("for item in items[:3]:", "for item in items:")))
mut(28, ["test_private_message_has_the_web_app_button_and_the_off_button"],
    S(DI, "send_tick", ('web_app=WebAppInfo(url=webapp_url("/xbroker/" + payload["request_id"])))])',
                        'url=webapp_url("/xbroker/" + payload["request_id"]))])')))
mut(29, ["test_private_message_has_the_web_app_button_and_the_off_button"],
    S(DI, "send_tick", ("rows.append([_off_button()])", "pass")))


def _m30():
    sp(SQ, "enqueue", ("if not isinstance(broker_id, int) or broker_id <= 0:", "if broker_id == renter.PLATFORM_BROKER_ID:"))
    sp(SQ, "send_due", ('" AND broker_id!=?"', '" AND ?<>999"'))


mut(30, ["test_a_negative_id_in_the_queue_is_never_sent_to"], _m30)
mut(31, ["test_failed_channel_post_blocks_nothing_and_is_tried_again"],
    S(DI, "dispatch_tick", ('log.warning("board post failed for %s: %s", row["id"], exc)', "raise")))
mut(32, ["test_channel_post_is_one_masked_summary_with_a_url_button"],
    S(DI, "_post_board", ('url=f"https://t.me/{username}?startapp={code}")]])',
                          'web_app=WebAppInfo(url=f"https://t.me/{username}?startapp={code}"))]])')))
mut(33, ["test_channel_text_is_masked_whatever_the_post_builder_returns",
         "test_channel_text_hides_a_phone_that_sits_in_a_printed_field"],
    S(DI, "_post_board", ('text=renter_post.mask_contacts(row["board_text"])', 'text=row["board_text"]')))
mut(34, ["test_channel_button_opens_this_request_with_a_rule_16_startapp_code"],
    S(DI, "_post_board", ('code = "x_" + tail', 'code = request_id')))
mut(35, ["test_closing_the_request_edits_the_channel_post_once"],
    S(DI, "dispatch_tick", ('renter_scan.mark_board_closed(row["id"])', "pass")))
mut(36, ["test_a_failed_closing_edit_harms_nothing"],
    S(DI, "dispatch_tick", ('log.warning("board closing edit failed for %s: %s", row["id"], exc)', "raise")))
mut(37, ["test_empty_channel_setting_skips_the_post_keeps_private_and_logs_once_per_request"],
    S(DI, "dispatch_tick", ('if row["id"] not in _board_skip_logged:', "if True:")))

# ---- web propose
mut(38, ["test_pin_opening_the_page_takes_no_slot"],
    S(API, "get_propose", ('hold_on_submit = req.get("broker_id") == renter.PLATFORM_BROKER_ID\n',
                           'hold_on_submit = req.get("broker_id") == renter.PLATFORM_BROKER_ID\n'
                           '    if hold_on_submit:\n        xmatch.take_slot_on_submit(request_id, broker_id)\n')))
TAKE = ('    if req.get("broker_id") == __import__("db").renter.PLATFORM_BROKER_ID:\n'
        '        xmatch.take_slot_on_submit(request_id, broker_id)\n')
mut(39, ["test_a_listing_that_does_not_fit_is_refused_and_takes_no_slot"],
    S(API, "submit_propose", ("    # Validate ownership\n", TAKE + "    # Validate ownership\n")))
mut(40, ["test_pin_a_broker_in_debt_is_refused_and_takes_no_slot"],
    S(API, "submit_propose", ("    refusal = xmatch.propose_refusal(broker_id, req, listing_ids)\n",
                              TAKE + "    refusal = xmatch.propose_refusal(broker_id, req, listing_ids)\n")))
mut(41, ["test_a_stale_listing_is_refused_and_takes_no_slot"],
    S(MA, "propose_refusal", ("for listing_id in listing_ids or ():",
                              "for listing_id in (() if renter_request else (listing_ids or ())):")))
mut(42, ["test_a_failed_save_releases_the_slot_and_a_retry_works"],
    S(API, "submit_propose", ("db.release_empty_slot(request_id, broker_id)\n        raise", "pass\n        raise")))
mut(43, ["test_a_released_slot_does_not_turn_into_slot_expired"],
    S(MA, "propose_refusal", ("        if not row:\n            with closing(connect(path)) as conn:",
                              "        if not row:\n            if _has_slot_history(request[\"id\"], broker_id, path=path):\n"
                              "                return _refusal(\"slot_expired\", broker_id=broker_id)\n"
                              "            with closing(connect(path)) as conn:")))
mut(44, ["test_racing_for_the_last_slot_has_exactly_one_winner"],
    S(MA, "hold_slot", ("    with _immediate(path) as conn:",
                        "    with closing(connect(path)) as _c0:\n        _pre = _held_count(_c0, request_id)\n"
                        "    __import__('time').sleep(0.05)\n    with _immediate(path) as conn:"),
      ("        if _held_count(conn, request_id) >= cap:", "        if _pre >= cap:")))
mut(45, ["test_the_renter_cap_decides_who_gets_a_slot_and_one_more_is_told_full"],
    S(MA, "hold_slot", ("cap = renter_owner.request_cap(dict(req), path=path)", "cap = MAX_RESPONDERS")))
mut(46, ["test_who_already_proposed_can_open_and_resend_on_a_full_request"],
    S(MA, "propose_refusal", ("        if not row:\n            with closing(connect(path)) as conn:",
                              "        if True:\n            with closing(connect(path)) as conn:")))
mut(47, ["test_a_full_request_does_not_open_the_form"],
    S(API, "get_propose", ('("closed", "expired", "debt", "banned", "full")', '("closed", "expired", "debt", "banned")')))
mut(48, ["test_an_empty_slot_older_than_an_hour_can_still_send"],
    S(MA, "propose_refusal", ("    stale_titles = []",
                              "    if renter_request and row:\n        _e = slot_expires_at(row)\n"
                              "        if _e is not None and now >= _e:\n"
                              "            return _refusal(\"slot_expired\", broker_id=broker_id)\n    stale_titles = []")))
mut(49, ["test_an_empty_old_slot_is_not_shown_as_expired_on_the_page"],
    S(API, "get_propose", ("expires_at = None if hold_on_submit else xmatch.slot_expires_at(slot_row)",
                           "expires_at = xmatch.slot_expires_at(slot_row)")))
mut(50, ["test_sending_never_touches_a_trial_use"],
    S(MA, "consume_first_proposal_trial", ("    if request and request.get(\"broker_id\") == renter.PLATFORM_BROKER_ID:\n        return {\"kind\": \"ok\", \"first\": True, \"consumed\": False}\n", "")))
mut(51, ["test_pin_broker_request_still_refuses_without_a_hold"],
    S(MA, "propose_refusal", ('            return _refusal("no_slot", broker_id=broker_id)\n        expires = slot_expires_at(row)',
                              '            return None\n        expires = slot_expires_at(row)')))
mut(52, ["test_pin_broker_request_empty_slot_still_expires_after_an_hour"],
    S(MA, "propose_refusal", ("if expires is not None and now >= expires:", "if False:")))
mut(53, ["test_preselect_follows_the_ranking_it_is_given", "test_preselect_is_the_top_five_in_ranked_order"],
    S(API, "get_propose", ('[item["id"] for item in scored[:db.PROPOSE_MAX_LISTINGS]]',
                           '[item["id"] for item in sorted(scored, key=lambda i: str(i["id"]))[:db.PROPOSE_MAX_LISTINGS]]')))
mut(54, ["test_preselect_is_empty_once_the_broker_has_proposed"],
    S(API, "get_propose", ("if hold_on_submit and not already_submitted else []", "if hold_on_submit else []")))
mut(55, ["test_broker_request_page_has_no_preselect_and_no_hold_on_submit"],
    S(API, "get_propose", ('hold_on_submit = req.get("broker_id") == renter.PLATFORM_BROKER_ID',
                           "hold_on_submit = True")))
mut(56, ["test_the_propose_page_data_exposes_nobody"],
    S(API, "get_propose", ('"requirements_raw": "" if hold_on_submit else (req.get("requirements_raw") or ""),',
                           '"requirements_raw": req.get("requirements_raw") or "",')))


def _m57():
    # pages-more.js is read from disk by the test: serve it without `full:` in REFUSAL_TITLE
    orig = pathlib.Path.read_text

    def read_text(self, *a, **k):
        text = orig(self, *a, **k)
        if self.name == "pages-more.js":
            text2 = text.replace("full: 'Đã đủ môi giới', ", "")
            if text2 == text:
                _build_error("pages-more.js: `full: 'Đã đủ môi giới', ` not found")
            return text2
        return text
    pathlib.Path.read_text = read_text


mut(57, ["test_page_has_a_title_for_the_full_refusal"], _m57)
mut(58, ["test_500_messages_go_out_paced_through_429s_without_a_duplicate"],
    lambda: setattr_(SQ, "OVERALL_PER_SECOND", 40))
mut(59, ["test_500_messages_go_out_paced_through_429s_without_a_duplicate"],
    S(SQ, "send_due", ('status = "queued"\n                next_try = now + _retry_seconds(exc)',
                        'status = "sent"\n                next_try = now + _retry_seconds(exc)')))
mut(60, ["test_the_channel_shows_the_stored_summary_not_a_second_one", "test_same_summary_in_private_message_channel_and_page"],
    S(DI, "_post_board", ('text=renter_post.mask_contacts(row["board_text"])',
                          'text=renter_post.mask_contacts(renter_post._summary(row.get("parsed_fields") or {}))')))


def _m61():
    sp(RP, "_mask_digitish", ('not compact.startswith(("+", "0"))', 'not compact.startswith(("0",))'))
    sp(RP, "mask_contacts", ('not token.startswith(("+", "0"))', 'not token.startswith(("0",))'),
       (r'(?<![\w+])\d{1,3}', r'(?<!\w)\d{1,3}'))


mut(61, ["test_a_phone_ending_in_000_is_still_a_phone", "test_a_dotted_international_phone_is_not_read_as_grouped_money"], _m61)
mut(62, ["test_round_grouped_money_is_kept[905.123.000]"],
    regex_sub(RP, "_GROUPED_MONEY", r"^([1-9]\d?)([.,]\d{3}){2,}$"))

# ---- D12 / D13
mut(63, ["test_a_queued_lead_is_dropped_when_the_request_closed",
         "test_a_queued_lead_is_dropped_at_the_cap_and_who_proposed_is_not_affected"],
    lambda: setattr_(RS, "lead_still_due", lambda *a, **k: True))
mut(64, ["test_a_queued_lead_is_dropped_when_the_request_closed[expired]"],
    S(RS, "lead_still_due", ("if not request or not match.request_open(request, now):", "if not request:")))
mut(65, ["test_the_drop_rule_reads_the_renter_cap_not_the_old_constant_of_3", "test_the_drop_rule_is_one_shared_domain_function"],
    S(RS, "lead_still_due", ("renter_owner.request_cap(request, path=path)", "match.MAX_RESPONDERS")))
mut(66, ["test_a_queued_lead_is_dropped_at_the_cap_and_who_proposed_is_not_affected"],
    S(RS, "lead_still_due", ("    if proposed:\n        return True", "    if proposed:\n        return False")))
mut(67, ["test_a_queued_lead_is_dropped_when_the_request_closed"],
    S(SQ, "send_due", ("UPDATE send_queue SET status='failed' WHERE id=?", "UPDATE send_queue SET next_try_at=next_try_at WHERE id=?")))
mut(68, ["test_a_queued_lead_is_dropped_when_the_request_closed"],
    S(SQ, "send_due", ("UPDATE send_queue SET status='failed' WHERE id=?", "UPDATE send_queue SET status='sent' WHERE id=?")))
mut(69, ["test_a_broker_in_debt_hears_of_the_lead_without_its_details"],
    S(RS, "scan_request", ("payload = _limited_payload(match_request_id, refusal)", "continue")))
mut(70, ["test_a_broker_in_debt_hears_of_the_lead_without_its_details"],
    S(RS, "scan_request", ('refusal.get("kind") in ("debt", "banned"):', 'refusal.get("kind") in ("banned",):')))
mut(71, ["test_a_broker_in_debt_hears_of_the_lead_without_its_details"],
    S(DI, "send_tick", ('if not payload.get("limited"):', "if True:")))
mut(72, ["test_a_banned_broker_hears_the_true_reason_and_the_end_date"],
    S(DI, "send_tick", ("        rows.append([_off_button()])", '        if not payload.get("limited"):\n            rows.append([_off_button()])')))
mut(73, ["test_a_broker_in_debt_hears_of_the_lead_without_its_details"],
    S(RS, "scan_request",
      ("broker_ids = prefilter_broker_ids(match_request_id, path=path)", ALL_BROKERS),
      ('        if not items or float(items[0].get("score", 0)) < 40:\n            continue',
       '        if (not items or float(items[0].get("score", 0)) < 40) and not match.propose_refusal(broker_id, request, [], now=now, path=path):\n            continue')))
mut(74, ["test_a_banned_broker_hears_the_true_reason_and_the_end_date"],
    S(RS, "_limited_payload", ('if refusal["kind"] == "debt":', "if True:")))

BROKER_REFUSAL_OLD = ('    if has_unpaid_debt(broker_id, path=path):\n        return _refusal("debt", broker_id=broker_id)\n'
                      '    until = get_refresh_cooldown(broker_id, path=path)\n    if until:\n'
                      '        return _refusal("banned", broker_id=broker_id, until=vntime.fmt(until, "%d/%m/%Y"),\n'
                      '                        until_ts=until)\n')
BROKER_REFUSAL_NEW = ('    until = get_refresh_cooldown(broker_id, path=path)\n    if until:\n'
                      '        return _refusal("banned", broker_id=broker_id, until=vntime.fmt(until, "%d/%m/%Y"),\n'
                      '                        until_ts=until)\n'
                      '    if has_unpaid_debt(broker_id, path=path):\n        return _refusal("debt", broker_id=broker_id)\n')
mut(75, ["test_debt_and_a_ban_together_read_as_debt"], S(MA, "_broker_refusal", (BROKER_REFUSAL_OLD, BROKER_REFUSAL_NEW)))
mut(76, ["test_a_429_attempt_counts_against_the_limit_in_send_due"],
    S(SQ, "send_due", ('"SELECT COUNT(*) FROM send_queue WHERE attempted_at>?"', '"SELECT COUNT(*) FROM send_queue WHERE sent_at>?"')))
mut(77, ["test_many_messages_for_one_chat_go_one_per_second"],
    S(SQ, "send_due", ('if row["broker_id"] in seen_chats:', "if False:")))
mut(78, ["test_bridge_gives_the_match_request_the_renter_requests_expiry"],
    S(RS, "bridge_request", ('"UPDATE match_requests SET expires_at=? WHERE id=?"',
                             '"UPDATE match_requests SET expires_at=expires_at WHERE ?>-1 AND id=?"')))
mut(79, ["test_pin_sending_on_a_closed_request_takes_no_slot"],
    S(API, "submit_propose", ("    # Deduplicate, preserve order, cap at max\n", TAKE + "    # Deduplicate, preserve order, cap at max\n")))
COND_000 = 're.split(r"[.,]", {v})[-1] == "000"'
mut(80, ["test_a_dotted_run_that_is_not_round_money_is_a_phone[905.123.456]",
         "test_a_dotted_run_that_is_not_round_money_is_a_phone[337.123.142]"],
    S(RP, "_mask_digitish", (COND_000.format(v="compact"), "True")),
    S(RP, "mask_contacts", (COND_000.format(v="token"), "True")))
mut(81, ["test_a_phone_ending_in_000_is_still_a_phone", "test_a_dotted_run_that_is_not_round_money_is_a_phone[090.512.300]"],
    S(RP, "_mask_digitish", ('not compact.startswith(("+", "0"))', 'not compact.startswith(("+",))')),
    S(RP, "mask_contacts", ('not token.startswith(("+", "0"))', 'not token.startswith(("+",))')))

# ---- three extra mutations for test_cb2b_r2.py
mut(82, ["test_a_phone_glued_to_a_word_is_masked"],
    regex_sub(RP, "_DIGITISH", r"(?<!\w)\+?\d(?:[\d\s.,-]*\d)?(?!\w)"))
mut(83, ["test_the_rerun_of_a_bridge_still_mirrors_the_renter_expiry"],
    S(RS, "bridge_request", ('"UPDATE match_requests SET expires_at=? WHERE id=?",\n                     (row["expires_at"], mr_id))',
                             '"UPDATE match_requests SET expires_at=? WHERE id=? AND ?",\n                     (row["expires_at"], mr_id, 0 if existing else 1))')))
mut(84, ["test_the_fallback_summary_does_not_round_a_budget_down"],
    S(RP, "_summary",
      ("format_vnd(minimum)", "format_vnd(int(minimum) // 1_000_000 * 1_000_000)"),
      ("format_vnd(maximum)", "format_vnd(int(maximum) // 1_000_000 * 1_000_000)", 2)))

MUTATIONS = M
