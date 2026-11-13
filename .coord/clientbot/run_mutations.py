"""CB1 mutation runner. Never touches the CB1 tree: copies it once to a temp base, then per mutation copies the base,
applies a text edit (old -> new, must match exactly `count` times), runs the named tests with -k, prints RED/GREEN.
RED = at least one named test failed (good). GREEN = survivor (hole). NOAPPLY = edit did not match. NOTEST = -k selected nothing.
Usage: python run_mutations.py [--tree D:\\TrueNest\\TrueNestCB1] [--jobs 4] [--only M6a,M7]
"""
import argparse, concurrent.futures as cf, os, shutil, subprocess, sys, tempfile, json

R = "renter_rules.py"; F = "feat_renter.py"; D = "demand_ai.py"; T = "renter_text.py"; B = "renter_bot.py"; DB = "db/renter.py"

# (id, file, old, new, tests joined by ' or ' for -k)  ; count defaults to 1 unless a 6th item is given
M = []
def m(i, f, old, new, tests, count=1): M.append((i, f, old, new, tests, count))

MS = "test_missing_steps_order_multi_choice_and_falsy_zero"
m("M1", R, 'if data.get("bedrooms") is None and not data.get("accepted_bedrooms"):', 'if not data.get("bedrooms") and not data.get("accepted_bedrooms"):',
  MS + " or test_read_request_vi_en_samples_and_phone_does_not_hide_budget")
m("M2", R, "    return missing\n\n\ndef _bedroom_scalar", '    return sorted(missing, key=lambda s: ["area", "budget", "bedrooms"].index(s))\n\n\ndef _bedroom_scalar',
  MS + " or test_questions_follow_budget_bedrooms_area_order_and_progress_lives_in_the_db")
m("M3", R, '    return None\n\n\ndef detect_language', '    return "en"\n\n\ndef detect_language',
  "test_language_from_code_returns_none_when_unsupported or test_start_with_an_unsupported_code_asks_the_language_first")
m("M4", R, '    value = str(text or "")\n    if re.search(r"[\\uac00', '    value = re.sub(r"[\\uac00-\\ud7af\\u4e00-\\u9fff\\u0400-\\u04ff]", "", str(text or ""))\n    if re.search(r"[\\uac00',
  "test_detect_language_uses_scripts_only or test_language_button_then_scripts_decide_and_undetectable_text_keeps_it")
m("M5", R, '        return "vi"\n    return None\n\n\ndef redact_phones', '        return "vi"\n    if re.search(r"\\b(can|phong|gia)\\b", value, re.I):\n        return "en"\n    return None\n\n\ndef redact_phones',
  "test_detect_language_uses_scripts_only")
M6T = "test_mask_contacts_removes_phones_zalo_usernames_but_keeps_money or test_ai_gets_no_phone_zalo_or_username_but_keeps_the_budget or test_contacts_are_never_stored_echoed_or_asked"
m("M6a", D, '    value = phone.sub("", value)\n', "", M6T)
m("M6b", D, '    value = phone.sub("", value)\n', '    value = phone.sub("", value)\n    value = re.sub(r"\\d[\\d.]{4,}\\d", "", value)\n', M6T)
m("M7", D, '"content": clean}', '"content": raw_text}', "test_ai_gets_no_phone_zalo_or_username_but_keeps_the_budget")
m("M8a", D, "1_000_000 <= budget <= 200_000_000", "True", "test_ai_values_that_fail_the_checks_are_left_empty")
m("M8b", D, "catalogue.get(_fold(item)) if isinstance(item, str) else None", "item", "test_ai_values_that_fail_the_checks_are_left_empty")
m("M8c", D, "0 <= item <= 10 and item not in clean", "True", "test_ai_values_that_fail_the_checks_are_left_empty")
m("M9a", D, "    except Exception:\n        return _fallback(raw_text, now)", "    except Exception:\n        raise", "test_ai_failures_fall_back_to_the_rules")
m("M9b", D, "    if not key:\n        return _fallback(raw_text, now)", "    if False:\n        pass", "test_ai_failures_fall_back_to_the_rules")
M10T = "test_ai_request_shape_model_key_timeout_and_length_cap"
m("M10a", D, '_MODEL = "claude-haiku-5-5"', '_MODEL = "claude-haiku-4-5"', M10T)
m("M10b", D, "timeout=8", "timeout=30", M10T)
m("M10c", D, "[:2000]", "", M10T)
m("M10d", D, '"x-api-key": key', '"x-api-key2": key', M10T)
m("M11a", D, "parsed = _validated(model_result)", "parsed = model_result", "test_ai_values_come_back_in_the_reader_shape_and_catalogue_names")
m("M11b", D, '            result["bedroom_options"] = clean\n', "", "test_ai_values_come_back_in_the_reader_shape_and_catalogue_names")
m("M12", F, "await asyncio.to_thread(demand_ai.read_demand, raw, now)", "demand_ai.read_demand(raw, now)", "test_the_bot_reads_with_the_ai_in_a_worker_thread_and_goes_straight_to_the_summary")
M13T = "test_ai_allowance_is_5_calls_per_request_and_the_customer_is_told"
m("M13a", R, "< 5\n\n\ndef submit_draft", "< 10\n\n\ndef submit_draft", M13T)
m("M13b", R, "    return renter.count_ai_calls(tg_id, _ts(now)) < 5", "    return True", M13T)
m("M13c", R, "    return renter.count_ai_calls(tg_id, _ts(now)) < 5",
  "    _MEM[tg_id] = _MEM.get(tg_id, 0) + 1\n    return _MEM[tg_id] <= 5", M13T + " or test_cancelling_the_draft_does_not_reset_the_ai_count_and_it_survives_a_reload")
M.append(("M13c0", R, "MINIAPP_EDIT_READY = False", "_MEM = {}\nMINIAPP_EDIT_READY = False", "", 1))  # helper, merged below
M14T = "test_cancelling_the_draft_does_not_reset_the_ai_count_and_it_survives_a_reload or test_a_saved_and_closed_request_gives_the_next_request_a_fresh_allowance"
m("M14a", F, "    deleted = renter.delete_draft(uid)\n",
  "    deleted = renter.delete_draft(uid)\n    from contextlib import closing\n    with closing(renter.connect(None)) as _c:\n        _c.execute('DELETE FROM renter_ai_calls WHERE renter_telegram_id=?', (uid,)); _c.commit()\n", M14T)
m("M14b", DB, "        if saved is None:\n            return conn.execute", "        saved = None\n        if saved is None:\n            return conn.execute", M14T)
m("M14c", DB, "              updated_at=excluded.updated_at, expires_at=excluded.expires_at\"\"\",\n            (renter_telegram_id, token, step, encoded, original_text or \"\",\n             language or \"en\", stamp, stamp, stamp + 86400))\n",
  "              updated_at=excluded.updated_at, expires_at=excluded.expires_at\"\"\",\n            (renter_telegram_id, token, step, encoded, original_text or \"\",\n             language or \"en\", stamp, stamp, stamp + 86400))\n        conn.execute('DELETE FROM renter_ai_calls WHERE renter_telegram_id=?', (renter_telegram_id,))\n", M14T)
m("M15", F, 'notice = text.get("ai_limit", lang)', 'notice = ""', M13T)
M16T = "test_longer_text_is_merged_and_only_read_fields_overwrite"
m("M16a", F, "            merged.update(incoming)", "            merged = dict(incoming)", M16T)
m("M16b", F, "            merged.update(incoming)", '            merged.update({k: incoming.get(k) for k in ("max_price", "accepted_bedrooms", "bedrooms", "district", "areas")})', M16T)
m("M17", F, "short = rules.answer_typed(parsed, pending, raw) if pending else None", "short = None", "test_short_number_answers_the_pending_question or test_answer_typed_short_numbers_only")
m("M18", F, '        step = pending if pending in rules.STEPS else "mode"', '        step = (rules.missing_steps(merged) or ["confirm"])[0]',
  "test_sentences_nothing_can_read_get_the_two_choices_not_the_questions or test_ai_that_reads_nothing_gives_the_two_choices")
m("M19", F, '    if not read_something:\n        step = pending', '    if not read_something:\n        merged = {}\n        step = pending', "test_text_that_reads_nothing_mid_flow_changes_nothing_and_asks_again")
M20T = "test_bedrooms_and_areas_take_many_choices_a_toggle_and_a_done_button or test_apply_answer_toggles_choices_and_rejects_bad_values"
m("M20a", R, "        if value in choices:\n            choices.remove(value)\n        else:\n            choices.append(value)", "        choices = [value]", M20T)
m("M20b", R, "        if match:\n            areas.remove(match)\n        else:\n            areas.append({\"name\": district, \"district\": district, \"ward\": None})", "        areas = [{\"name\": district, \"district\": district, \"ward\": None}]", M20T)
m("M21", F, '            if not selected:\n                await query.answer(text.get("bad_value", lang))\n                return\n', "", "test_done_with_nothing_chosen_is_refused")
M22T = "test_fully_readable_text_needs_one_confirm_tap_and_saves_everything or test_broker_count_defaults_to_five_and_a_later_tap_only_updates"
m("M22a", R, 'fields["max_brokers"] = 5', 'fields["max_brokers"] = 3', M22T)
m("M22b", R, '    fields["max_brokers"] = 5\n', "", M22T)
M23T = "test_broker_count_defaults_to_five_and_a_later_tap_only_updates or test_broker_count_ignores_other_accounts_bad_values_and_closed_requests"
m("M23a", R, "if n not in (3, 5, 10):", "if n not in (3, 5, 7, 10):", M23T)
m("M23b", R, '    if row["renter_telegram_id"] != tg_id:\n        return "not_yours"\n    if row["status"] not in ("open"', '    if row["status"] not in ("open"', M23T)
m("M23c", R, '    if row["status"] not in ("open", "proposed", "chosen"):\n        return "closed"\n', "", M23T)
m("M23d", R, '    renter.update_request_fields(rid, {"max_brokers": n})\n', '    renter.update_request_fields(rid, {"max_brokers": n})\n    renter.queue_message(tg_id, "renter_request_created", {"request_id": rid}, request_id=rid)\n', M23T)
M24T = "test_broker_count_text_says_max_no_guarantee_disturbance_and_five_listings_in_every_language"
# text mutations: drop one idea per language
m("M24en", T, "TrueNest does not guarantee that many replies; more contacts may bother you. ", "", M24T)
m("M24vi", T, "TrueNest không đảm bảo đủ số người trả lời; nhiều liên hệ hơn có thể làm phiền [[you]]. ", "", M24T)
m("M24ru", T, "больше риелторов может означать больше сообщений, которые могут вас беспокоить. ", "", M24T)
m("M24zh", T, "更多联系可能造成打扰。", "", M24T)
m("M24ko", T, "연락이 많으면 귀찮을 수 있습니다. ", "", M24T)
m("M24five", T, "Each broker sends at most 5 listings.", "Each broker sends listings.", M24T)
M25T = "test_note_kind_is_a_pure_flagged_function_defaulting_to_the_temporary_wording or test_the_note_is_in_the_write_invitation_and_before_the_confirmation"
m("M25a", T, 'return "edit_note_miniapp" if miniapp_edit else "edit_note_temp"', 'return "edit_note_miniapp"', M25T)
m("M25b", T, 'return "edit_note_miniapp" if miniapp_edit else "edit_note_temp"', 'return "edit_note_temp"', M25T)
m("M26a", F, '    body = text.get("summary", lang, **values) + "\\n\\n" + note', '    body = text.get("summary", lang, **values)', M25T)
m("M26b", F, '        return prefix + text.get(kind, lang) + "\\n\\n" + note, None', '        return prefix + text.get(kind, lang), None', M25T)
M27T = "test_saved_request_has_virtual_owner_with_all_choices_and_nothing_goes_to_brokers"
m("M27a", DB, "         json.dumps(accepted_bedrooms, ensure_ascii=False),\n", '         "[]",\n', M27T)
m("M27b", DB, "         json.dumps(accepted_areas, ensure_ascii=False),\n", '         "[]",\n', M27T)
M28T = "test_old_message_button_after_a_new_text_is_stale_and_changes_nothing or test_a_mode_button_tapped_after_the_flow_moved_on_is_stale or test_another_accounts_button_changes_nothing"
m("M28", F, ' or token != draft["token"]', "", M28T)
m("M29a", F, 'draft["step"] not in expected[action] or ', "", "test_tapping_the_same_answer_twice_advances_only_once or test_a_mode_button_tapped_after_the_flow_moved_on_is_stale")
m("M29b", R, "    renter.delete_draft(tg_id)\n    return {\"ok\": True", "    return {\"ok\": True", "test_confirm_twice_makes_one_request_and_one_queue_row or test_a_confirmed_request_leaves_no_draft_behind")
M30T = "test_malformed_callbacks_never_crash_or_change_state or test_broker_count_ignores_other_accounts_bad_values_and_closed_requests or test_close_needs_two_taps_and_a_second_close_says_already_closed"
m("M30a", F, '_prefix, action, rest = data.split(":", 2)', '_prefix, action, rest = data.split(":")', M30T)
m("M30b", F, '    except ValueError:\n        return await _stale(query, lang)\n    if action in ("nb"', '    except ValueError:\n        raise\n    if action in ("nb"', M30T)
M31T = "test_draft_still_valid_just_inside_24_hours or test_expired_draft_creates_nothing_and_is_removed"
m("M31a", DB, 'if row["expires_at"] <= stamp:', 'if row["expires_at"] <= stamp + 3600:', M31T)
m("M31b", DB, 'if row["expires_at"] <= stamp:', 'if row["expires_at"] <= stamp - 3600:', M31T)
m("M31c", DB, 'if row["expires_at"] <= stamp:', 'if False:', M31T)
M32T = "test_another_account_cannot_close_my_request or test_close_needs_two_taps_and_a_second_close_says_already_closed"
m("M32a", R, '    if row["renter_telegram_id"] != tg_id:\n        return "not_yours"\n    if row["status"] in ("closed"', '    if row["status"] in ("closed"', M32T)
m("M32b", R, '    if row["status"] in ("closed", "expired"):\n        return "already_closed"\n', "", M32T)
M33T = "test_open_request_blocks_a_second_one_and_offers_close or test_three_requests_in_seven_days_then_allowed_again or test_value_errors_at_confirm_become_customer_messages"
m("M33a", R, ">= 3:\n        return \"limit_7d\"", ">= 4:\n        return \"limit_7d\"", M33T)
m("M33b", R, 'reasons.get(str(exc), "stale")', "str(exc)", M33T + " or test_an_unlisted_create_error_reads_as_the_stale_message_not_a_raw_code")
m("M33c", R, '    if renter.get_active_request(tg_id):\n        return "already_open"\n', "", M33T)
m("M34", F, "clean = rules.redact_phones(raw)", "clean = raw", "test_contacts_are_never_stored_echoed_or_asked", 2)
m("M35", F, "    uid, now = update.effective_user.id, vntime.now()  # ui-timer\n    gate =", "    import datetime as _d\n    uid, now = update.effective_user.id, _d.datetime.now()\n    gate =", "test_reader_gets_the_vietnam_clock_not_the_host_date")
M36T = "test_start_with_a_supported_code_greets_with_language_and_mode_buttons"
m("M36a", F, 'step = "mode" if lang else "lang"', 'step = "lang"', M36T)
m("M36b", F, 'return await _reply(update, body, _mode_markup(current["token"], lang))', 'return await _reply(update, body, _mode_markup(current["token"], lang, False))', M36T)
m("M37", B, "return token if token and token != main_token else None", "return token or None", "test_token_equal_to_main_bot_counts_as_missing")
m("M38", R, 'if data.get("bedrooms") is None and not data.get("accepted_bedrooms"):', 'if data.get("bedrooms") is None and not data.get("accepted_bedrooms") and data.get("property_type") != "room":', "test_a_boarding_room_text_still_asks_for_the_bedroom_count")
M39T = "test_ai_gets_no_phone_zalo_or_username_but_keeps_the_budget or test_the_bot_never_puts_a_phone_or_username_into_the_ai_http_body"
m("M39", D, '"max_tokens": 1500,', '"max_tokens": 1500, "metadata": {"user_id": raw_text[:100]},', M39T)

M40T = "test_confirm_summary_shows_a_15_million_budget_with_its_currency_unit or test_confirm_summary_zh_shows_12_5_million_as_1250_wan"
m("M40", F, "text.money(budget / 1_000_000, lang) if isinstance", 'f"{budget / 1_000_000:g}" if isinstance', M40T)


def ignore(src, names):
    rel = os.path.relpath(src, SRC)
    out = {n for n in names if n in ("__pycache__", ".git", ".wrangler", ".pytest_cache")}
    if rel == ".":
        out |= {n for n in names if n in ("TrueNestAssistant", "tests", "docs", "ui", "stitch_ui", "logs")}
    return out


def build_base(tmp):
    base = os.path.join(tmp, "base")
    shutil.copytree(SRC, base, ignore=ignore)
    shutil.copytree(os.path.join(SRC, "tests", "acceptance", "clientbot"), os.path.join(base, "tests", "acceptance", "clientbot"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    return base


def run_pytest(root, k, tag, tmp):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BOT_DB_PATH=os.path.join(tmp, tag + ".db"))
    env.pop("ANTHROPIC_API_KEY", None)
    cmd = [sys.executable, "-m", "pytest", "tests/acceptance/clientbot", "-q", "-x", "-p", "no:cacheprovider", "-k", k]
    p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    tail = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    return p.returncode, tail, p.stdout


def one(spec, base, tmp):
    i, f, old, new, tests, count = spec
    work = os.path.join(tmp, "w_" + i)
    shutil.copytree(base, work)
    try:
        extra = [x for x in M if x[0] == i + "0"]     # helper edits (e.g. M13c0)
        for (_i, f2, o2, n2, _t, c2) in [(i, f, old, new, tests, count)] + extra:
            path = os.path.join(work, f2)
            src = open(path, encoding="utf-8", newline="").read()
            norm = src.replace("\r\n", "\n")
            if norm.count(o2) != c2:
                return i, "NOAPPLY", "found %d of expected %d" % (norm.count(o2), c2)
            open(path, "w", encoding="utf-8", newline="").write(norm.replace(o2, n2))
        rc, tail, _ = run_pytest(work, tests, i, tmp)
        status = {1: "RED", 0: "GREEN", 5: "NOTEST"}.get(rc, "ERR%d" % rc)
        return i, status, tail
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    SRC = a.tree
    tmp = tempfile.mkdtemp(prefix="cb1mut_")
    base = build_base(tmp)
    allk = " or ".join(sorted({t for s in M if s[4] for t in s[4].split(" or ")}))
    rc, tail, _ = run_pytest(base, allk, "baseline", tmp)
    print("BASELINE (no mutation, all named tests):", "GREEN" if rc == 0 else "NOT GREEN rc=%s" % rc, "|", tail, flush=True)
    specs = [s for s in M if s[4] and (not a.only or s[0] in a.only.split(","))]
    res = {}
    with cf.ThreadPoolExecutor(max_workers=min(4, a.jobs)) as ex:
        for i, st, tail in ex.map(lambda s: one(s, base, tmp), specs):
            res[i] = (st, tail)
            print("%-7s %-8s %s" % (i, st, tail), flush=True)
    c = {}
    for st, _ in res.values():
        c[st] = c.get(st, 0) + 1
    print("SUMMARY", json.dumps(c), "of", len(specs))
    shutil.rmtree(tmp, ignore_errors=True)
