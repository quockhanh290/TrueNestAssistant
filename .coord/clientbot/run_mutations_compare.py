"""COMPARE mutation runner (khuon run_mutations_cb2a.py). Khong dung vao cay san pham: chep ra thu muc tam, moi dot bien
mot ban sao. Moi sua doi phai khop dung `count` lan, neu khong -> KHONG AP DUOC (khong tinh la bat).
Truoc het chay cac tep test ghi trong MUTATIONS.md khong dot bien (muc: phai xanh).
BAT = it nhat mot test do trong cac tep cua hang do. SONG = khong test nao do.
expected-hit = co test do ma ten chua doan ten ghi o hang MUTATIONS.md (bo qua tham so [..]).
Usage: python run_mutations_compare.py [--tree D:\\TrueNest\\TrueNestCB1] [--jobs 4] [--only 1,2] [--out file]
"""
import argparse, concurrent.futures as cf, os, shutil, subprocess, sys, tempfile, re, time

RO = "renter_offers.py"; MA = "db/match.py"; RN = "db/renter.py"; SV = "webapp/server.py"; AR = "webapp/api_renter.py"
CSS = "webapp/static/v2/offers.css"
F, A, C, CH, P, MO, AU, UI = ("test_compare_fit.py", "test_compare_api.py", "test_compare_contact.py", "test_compare_cheaper.py",
                              "test_compare_privacy.py", "test_compare_more.py", "test_compare_auth.py", "test_compare_ui.py")
S = []


def m(i, edits, files, expect):
    S.append((str(i), [e if len(e) == 4 else (*e, 1) for e in edits], files, expect))


m(1, [(RO, '    score = min(result, 4) if any(row["fit"] < 1 for row in rows) else result', "    score = result")], [F], ["fit_table"])
m(2, [(RO, "result = (5 * earned_twice + total) // (2 * total)", "result = round(5 * earned_twice / (2 * total))")], [F], ["half_rounds_up_not_to_even"])
m(3, [(RO, "value = 0.5 if int(price) * 10 <= int(high) * 11 else 0", "value = 0")], [F], ["fit_table"])
m(4, [(RO, "        if price is None:\n            value = 0.5\n", "        if price is None:\n            value = 1\n")], [F], ["fit_table"])
m(5, [(RO, '    if wanted.get("pets") == "allowed":', "    if True:")], [F], ["a_criterion_the_renter_did_not_state", "a_request_that_stated_nothing_gives_no_number"])
m(6, [(RO, "    if not rows:\n        return None, []\n    total = sum",
       '    if not rows:\n        return None, []\n    return min(5, int(round(matching.raw_score(listing, renter_rules._criteria_from_fields("", _fields(fields))) / 20))), []\n    total = sum')],
  [F], ["the_broker_score_is_never_called", "the_source_has_no_way_to_reach_the_score"])
m(7, [(RO, '    score = min(result, 4) if any(row["fit"] < 1 for row in rows) else result',
       '    score = min(result, 4) if any(row["fit"] < 1 for row in rows) else result\n    score = min(5, score + (1 if len(listing_photos.list_entries(listing)) >= 3 else 0))')],
  [F], ["quality_of_the_post_changes_nothing"])
m(8, [(RO, "    fit, fit_gaps = (None, []) if gone else _fit_result(listing, request_fields, today, lang)\n",
       "    fit, fit_gaps = (None, []) if gone else _fit_result(listing, request_fields, today, lang)\n"
       "    if not gone:\n        _c = match.connect()\n        for _r in _c.execute(\"SELECT match_scores FROM match_responses WHERE listing_ids LIKE ?\", ('%' + str(listing['id']) + '%',)):\n"
       "            _s = json.loads(_r[0] or '{}').get(str(listing['id']))\n            if _s is not None:\n                fit = max(0, min(5, round(_s / 20)))\n                break\n")],
  [A], ["stored_broker_scores_are_not_read", "fit_follows_the_edit_at_once_not_the_stored_score"])
m(9, [(RO, '    visible = [broker for broker in brokers if not broker["banned"]]', '    brokers.sort(key=lambda b: b["created_at"])\n    visible = [broker for broker in brokers if not broker["banned"]]')],
  [A], ["blocks_go_by_best_fit_then_lowest_price"])
m(10, [(RO, 'home["proposal_index"], home["listing_index"])', "secrets.token_hex(2), 0)"),
       (RO, '        broker["created_at"],\n    ))', "        secrets.token_hex(2),\n    ))")],
  [A], ["columns_go_by_fit_then_price_and_ties", "two_equal_homes_keep_their_order_on_every_read"])
m(11, [(RO, '        live = broker["live"]\n        best_fit', '        live = broker["homes"]\n        best_fit'),
       (RO, 'live_homes = [home for home in homes if not home["gone"]]', "live_homes = homes")],
  [A], ["a_rented_home_stays_dim_at_the_end"])
m(12, [(RO, 'if listing_id in struck or listing_id in item["targets"]:', 'if listing_id in item["targets"]:')], [A], ["a_home_struck_after_an_edit_disappears"])
m(13, [(MA, " AND listing_ids != '[]'\"", '"')], [A, "test_compare_gate_new.py"], ["a_broker_who_only_holds_a_slot_is_not_an_offer"])
m(14, [(RO, "if len(values) < 2 or len({value for _, value in values}) < 2:", "if len(values) < 2:")], [A], ["when_every_home_ties_nothing_is_marked", "one_broker_still_gives_both_views"])
m(15, [(RO, 'broker_key = _opaque_code(request_id, "broker", data["id"])', 'broker_key = str(data["id"])')], [A, C], ["keys_are_opaque", "a_real_broker_id_is_not_a_key"])
m(16, [(RN, "    target = str(target)\n    with closing(connect(path)) as conn:\n        row = conn.execute(\n            \"SELECT code FROM renter_offer_codes",
        "    target = str(target)\n    return __import__('hashlib').sha256((kind + target).encode()).hexdigest()[:12]\n    with closing(connect(path)) as conn:\n        row = conn.execute(\n            \"SELECT code FROM renter_offer_codes")],
  [A, AU], ["keys_are_opaque", "a_home_key_of_another_request_is_unknown"])
m(17, [(RO, '"photos": _photo_urls(listing),', '"photos": _photo_urls(listing), "description": listing.get("raw_text") or parsed.get("description"),')], [P], ["detail_answer_is_clean"])
m(18, [(RO, '"title": _safe_title(parsed, lang),', '"title": _safe_title(parsed, lang), "street": parsed.get("street") or parsed.get("address"),')], [P], ["list_answer_is_clean"])
m(19, [(RO, '    clean = renter_rules.redact_phones(clean).strip()', '    clean = clean.strip()')], [P], ["a_contact_typed_into_the_broker_name_is_masked"])
m(20, [(RO, 'amenities = [_known_label("amenities", code, lang) for code', 'amenities = [_known_label("amenities", code, lang) or str(code) for code')], [P], ["a_free_text_amenity_is_dropped_not_printed"])
m(21, [(RO, "    added = renter.add_contact_intents(", '    renter.choose_broker(row["id"], by_key[keys[0]]["id"])\n    added = renter.add_contact_intents(')], [C], ["the_old_one_broker_functions_are_never_called", "the_request_itself_does_not_move"])
m(22, [(RO, "    page = offers_page(row, now)\n    return {\"ok\"", "    with closing(connect()) as _c:\n        _c.execute(\"UPDATE renter_requests SET status='chosen' WHERE id=?\", (row[\"id\"],))\n        _c.commit()\n    page = offers_page(row, now)\n    return {\"ok\"")],
  [C], ["the_request_itself_does_not_move", "a_second_request_can_still_be_made_after_a_choice"])
m(23, [(RO, "    page = offers_page(row, now)\n    return {\"ok\"", "    renter.queue_message(row.get(\"renter_telegram_id\") or 1, \"renter_closed\", {}, request_id=row[\"id\"])\n    page = offers_page(row, now)\n    return {\"ok\"")],
  [C], ["nobody_is_told_anything"])
m(24, [(RO, '    if any(key not in by_key or by_key[key]["banned"] for key in keys):',
        '    for _k in keys:\n        if _k in by_key and not by_key[_k]["banned"]:\n            renter.add_contact_intents(row["id"], [by_key[_k]["id"]], 0)\n    if any(key not in by_key or by_key[key]["banned"] for key in keys):')],
  [C], ["one_unknown_key_refuses_the_whole_list"])
m(25, [(RN, '"INSERT OR IGNORE INTO renter_contact_intents"', '"INSERT OR REPLACE INTO renter_contact_intents"')], [C], ["sending_twice_changes_nothing"])
m(26, [(RO, 'row.get("status") == "expired" or row.get("expires_at", stamp + 1) <= stamp', 'row.get("status") == "expired"')], [A], ["request_past_its_seven_days_is_view_only"])
m(27, [(SV, 'lambda r: api_renter.get_offers(r.broker, r.p["request"]), role="renter"),', 'lambda r: api_renter.get_offers(r.broker, r.p["request"])),')], [AU], ["the_three_routes_exist_with_role_renter", "broker_ticket_is_refused"])
m(28, [(AR, 'if row else ({"error": "not_found"}, 404)\n\n\ndef get_offer_home', 'if row else ({"error": "not_found"}, 403)\n\n\ndef get_offer_home')], [AU], ["a_stranger_and_a_missing_request_get_the_same_answer"])
m(29, [(RO, 'def cheaper_by_vnd(listing):\n    """Extension point for the later photo-hash comparison round."""\n    return None',
        'def cheaper_by_vnd(listing):\n    """Extension point for the later photo-hash comparison round."""\n    return 100000 if ((listing or {}).get("parsed") or {}).get("building_name") else None')],
  [CH], ["the_function_answers_none_in_this_lane", "there_is_one_function"])
m(30, [(RO, "    if not with_cheaper:\n        omitted.update", "    if False:\n        omitted.update")], [CH], ["when_none_not_one_word_of_the_sentence_gets_out"])
m(31, [(RO, 'live = listing.get("status") in LIVE_STATUSES', 'live = listing.get("status") not in ("rented", "deleted")')], [MO], ["every_other_status_is_dim"])
m(32, [(RO, 'live = listing.get("status") in LIVE_STATUSES', 'live = listing.get("status") == "submitted"')], [MO], ["uncertain_and_active_with_a_price_are_still_live"])
m(33, [(RO, "            listing = get_listing(listing_id)\n            if not listing:\n                continue\n",
        "            listing = get_listing(listing_id)\n            if not listing:\n                listing = {\"id\": listing_id, \"status\": \"deleted\", \"parsed\": {}}\n")],
  [MO], ["a_home_whose_row_is_gone_from_the_database_is_hidden"])
m(34, [(RO, '"count": len(live),', '"count": len(broker["homes"]),')], [MO], ["a_gone_home_is_not_in_the_count_of_its_block"])
m(35, [(RO, '    if found:\n        return found["name"]\n', '    if found:\n        return found["name"]\n    if parsed.get("building_name"):\n        return str(parsed.get("building_name"))\n')], [MO], ["a_name_outside_the_catalogue_is_never_printed"])
m(36, [(RO, '        return found["name"]', '        return str(parsed.get("building_name"))')], [MO], ["junk_next_to_a_catalogue_name_is_dropped"])
m(37, [(RO, "def _safe_title(parsed, lang):\n", "def _safe_title(parsed, lang):\n    if not parsed.get(\"building_name\"):\n        return \"\"\n")], [MO], ["an_empty_name_gives_type_and_area"])
m(38, [(RO, '"banned": bool(broker["banned"]), "created_at"', '"banned": False, "created_at"'),
       (RO, '        item["banned"] = item["banned"] or bool(broker["banned"])\n', "")], [MO], ["a_locked_account_disappears_with_no_reason_given"])
m(39, [(RO, 'if any(key not in by_key or by_key[key]["banned"] for key in keys):', "if any(key not in by_key for key in keys):")], [MO], ["choosing_a_locked_account_is_refused_like_an_unknown_key"])
m(40, [(RN, '"SELECT b.display_name,b.name,s.banned FROM brokers b"',
        '"SELECT b.display_name,b.name,(COALESCE(s.banned,0) OR COALESCE(b.refresh_cooldown_until,0)>CAST(strftime(\'%s\',\'now\') AS INTEGER)) AS banned FROM brokers b"')],
  [MO], ["the_seven_day_penalty_does_not_hide_the_broker"])
m("U1", [(CSS, ".offer-compare__label { position:sticky;", ".offer-compare__label { position:relative;")], [UI], ["the_table_scrolls_inside_its_own_box_with_the_label_column_pinned"])
m("U2", [("webapp/static/v2/app2.css", ".view--has-actionbar { padding-bottom: var(--actionbar-h); }", ".view--has-actionbar { padding-bottom: 0; }")], [UI], ["the_bottom_button_never_covers_the_last_content"])

# --- Dot bien R1-R6: ly do x/5 (fit_gaps / fit_reason_text) va ten moi gioi -------------------------------------------
FR, GN = "test_compare_fit_reason.py", "test_compare_gate_new.py"
m("R1", [(RO, 'order[row["key"]]))[:2]', 'order[row["key"]]))')], [FR], ["at_most_two_reasons_even_when_four_criteria_fail"])
m("R2", [(RO, 'key=lambda row: (row["fit"], -row["weight"], order[row["key"]]))', 'key=lambda row: (-row["fit"], -row["weight"], order[row["key"]]))')],
  [FR], ["gaps_equal_the_unmet_criteria_of_fit_criteria_for_every_home", "at_most_two_reasons_even_when_four_criteria_fail"])
m("R3", [(RO, '    score = min(result, 4) if any(row["fit"] < 1 for row in rows) else result\n    if lang is None or score == 5:',
          '    score = result\n    if lang is None:')],
  [FR], ["a_full_five_shows_no_reason", "a_full_five_home_shows_no_reason_on_the_page"])
m("R4", [(RO, 'unmet = sorted((row for row in rows if row["fit"] < 1),', 'unmet = sorted((row for row in rows if row["fit"] <= 1),')],
  [FR], ["gaps_equal_the_unmet_criteria_of_fit_criteria_for_every_home", "a_full_five_shows_no_reason"])
m("R5", [(RO, 'state = "miss" if row["fit"] == 0 else "ask"', 'state = "miss"')],
  [FR], ["missing_data_reads_as_ask"])
m("R6", [(RO, 'blocked = re.compile(r"(?:[./@]|https?://|www\.)", re.I)', 'blocked = re.compile(r"(?:@)", re.I)')],
  [GN], ["a_broker_name_cannot_carry_a_contact_link"])

# --- Dot bien R7-R9 (vong 4) ---
R4T, JS = "test_compare_round4.py", "webapp/static/v2/pages-offers.js"
m("R7", [(JS, "sending = false; saveError = null; data = result;", "sending = false; data = result;")], [R4T], ["a_retry_that_saves_removes_the_error_strip"])
m("R8", [(RO, '        if any(character.isdigit() for character in word) or ":" in word or "：" in word:',
          '        if ":" in word or "：" in word:')], [R4T], ["no_digit_reaches_the_renter_from_a_broker_name"])
m("R9", [(JS, "UI.esc(text(labels[kind]))", "UI.esc(kind === 'network' ? '' : text(labels[kind]))"),
         (JS, "UI.esc(detailText(labels[kind]))", "UI.esc(kind === 'network' ? '' : detailText(labels[kind]))")], [R4T],
  ["main_screen_with_no_network_has_words_and_a_labelled_button", "detail_screen_with_no_network_has_words_and_a_labelled_button"])

ALLFILES = sorted({f for s in S for f in s[2]})


def build_base(src, tmp):
    base = os.path.join(tmp, "base")

    def ig(d, names):
        rel = os.path.relpath(d, src).replace("\\", "/")
        out = {n for n in names if n in ("__pycache__", ".wrangler", ".pytest_cache", "_norm", "node_modules", "_e2e_run") or (n == ".git" and os.path.isdir(os.path.join(d, n)))}
        if rel == ".":
            out |= {n for n in names if n in ("docs", "ui", "UI", "stitch_ui", "logs", "TrueNestAssistant", ".coord")}
        if rel == "tests":
            out |= {n for n in names if n not in ("acceptance", "conftest.py", "__init__.py", "parity_helpers.py", "test_flows.py")}
        if rel == "tests/acceptance":
            out |= {n for n in names if n not in ("compare", "reqedit", "cb2a", "cb2b", "conftest.py", "__init__.py")}
        return out
    shutil.copytree(src, base, ignore=ig)
    return base


def run_tests(root, tag, tmp, files):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", BOT_DB_PATH=os.path.join(tmp, tag + ".db"))
    env.pop("ANTHROPIC_API_KEY", None)
    cmd = [sys.executable, "-m", "pytest", *["tests/acceptance/compare/" + f for f in files], "-q", "-p", "no:cacheprovider", "--tb=no", "-rfE"]
    p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500)
    fails = re.findall(r"^(?:FAILED|ERROR) \S+?::(\S+)", p.stdout, re.M)
    tail = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    return p.returncode, fails, tail


def one(spec, base, tmp):
    i, edits, files, expect = spec
    work = os.path.join(tmp, "w_" + i)
    shutil.copytree(base, work)
    t0 = time.time()
    try:
        for f, old, new, cnt in edits:
            path = os.path.join(work, f)
            norm = open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
            c = norm.count(old)
            if c != cnt:
                return i, "KHONG AP DUOC", "tim thay %d, can %d, trong %s: %r" % (c, cnt, f, old[:60])
            open(path, "w", encoding="utf-8", newline="").write(norm.replace(old, new))
        rc, fails, tail = run_tests(work, "m" + i, tmp, files)
        if rc == 0:
            return i, "SONG", "%s | files=%s | %.0fs" % (tail, ",".join(files), time.time() - t0)
        hit = any(e in f for f in fails for e in expect)
        return i, "BAT", "%s | %d red | expected-hit=%s | first: %s | %.0fs" % (tail, len(fails), hit, ",".join(fails[:3]), time.time() - t0)
    except Exception as exc:
        return i, "LOI", repr(exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--round4", action="store_true", help="khong dung: test_compare_round4.py da gan cho R7-R9")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "mut_compare_results.txt"))
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="cmpmut_")
    base = build_base(a.tree, tmp)
    t0 = time.time()
    sets = sorted({tuple(x[2]) for x in S if not a.only or x[0] in a.only.split(",")})  # --only: baseline chi cho bo test cua dot bien duoc chon
    lines, bad = [], set()

    def basel(fs):
        return fs, run_tests(base, "base_" + "_".join(f[13:-3] for f in fs), tmp, list(fs))
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for fs, (rc, fails, tail) in ex.map(basel, sets):
            line = "BASELINE %s rc=%s | %s | red: %s" % (",".join(fs), rc, tail, fails[:5])
            lines.append(line); print(line, flush=True)
            if rc != 0:
                bad.add(fs)
    lines.append("baseline total %.0fs" % (time.time() - t0))
    specs = [s for s in S if not a.only or s[0] in a.only.split(",")]
    cnt = {}
    for s_ in [x for x in specs if tuple(x[2]) in bad]:
        lines.append('%-4s NEN DO (baseline cua bo test do do, khong chay)' % s_[0])
    specs = [x for x in specs if tuple(x[2]) not in bad]
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for i, st, tail in ex.map(lambda s: one(s, base, tmp), specs):
            cnt[st] = cnt.get(st, 0) + 1
            line = "%-4s %-14s %s" % (i, st, tail)
            lines.append(line)
            print(line, flush=True)
    lines.append("SUMMARY %s of %d" % (cnt, len(specs)))
    print(lines[-1])
    open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
