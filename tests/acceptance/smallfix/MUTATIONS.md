SMALLFIX fixed mutation list (gate rule G1), updated round 0b (owner 23/10)

After round 1, the gate applies each mutation in process (monkeypatch or a
throwaway copy, never committed), runs tests/acceptance/smallfix, and checks
that at least the named test goes red. A mutation that leaves every named test
green means the tests do not pin that behaviour and the round fails.

SMALLFIX count: 16 tests (test_sf_a_reader_studio 3, test_sf_b_newline_numbers
3, test_sf_c_decimal_price 8, test_sf_d2_missing_cap 2).
test_sf_a_broker_paste.py (4 tests) BELONGS TO MATCHFIX B2 (owner 23/10); the
coordinator moves it with mutations MB1 and MB2 below. It is not counted and
not gated in SMALLFIX.

M1  client_request.py: remove "can" from the studio negation (back to
    not|no|khong + phai|thue).
    Red: test_sf_a_reader_studio::test_khong_can_studio_two_bedrooms_reads_two_bedrooms_only,
         ::test_ko_can_studio_never_sets_studio_type

M2  client_request.py: treat any mention of studio as a studio option again
    (drop the negation check entirely).
    Red: test_sf_a_reader_studio::test_khong_can_studio_two_bedrooms_reads_two_bedrooms_only

M3  client_request.py: read "đều được" / "cũng được" as an alternative even with
    no NPN nearby (every studio text gets [0, 1]).
    Red: test_sf_a_reader_studio::test_khong_can_studio_two_bedrooms_reads_two_bedrooms_only
         (plain "cần studio Sơn Trà 6tr" partner must stay [0])

M4  client_request.py: drop the new "hay ... đều được" / "cũng được" rule.
    Red: test_sf_a_reader_studio::test_studio_also_ok_keeps_both_bedroom_choices

M6  client_request._quantity: join the line break (raw.replace("\n", "")).
    Red: test_sf_b_newline_numbers::test_quantity_does_not_raise_on_a_line_break,
         ::test_numbers_split_by_a_line_break_are_never_one_amount

M7  client_request: wrap parse_client_request in try/except and return an
    empty result on ValueError (hides the crash, loses the real budget).
    Red: test_sf_b_newline_numbers::test_floor_then_room_number_keeps_the_real_budget

M8  forms.js moneyParse: strip every non-digit again (the f01dfb2 line 42).
    Red: test_sf_c_decimal_price::test_money_box_keeps_the_decimal_and_full_numbers_unchanged,
         ::test_web_price_box_14_5_saves_fourteen_and_a_half_million_without_confirm

M9  forms.js / db.money.parse_price_answer: read any dot as a decimal
    ("15.000" -> 15 triệu, "14.500" -> 14,5 triệu).
    Red: test_sf_c_decimal_price::test_money_box_keeps_the_decimal_and_full_numbers_unchanged
         (14500 and 15.000 partners), ::test_bot_and_web_save_the_same_price_for_the_same_typing
         (14.500.000 case)

M10 feat_listings.py edit price: go back to parser.parse_price only.
    Red: test_sf_c_decimal_price::test_bot_edit_price_14_5_and_bare_full_number_save,
         ::test_bot_and_web_save_the_same_price_for_the_same_typing,
         ::test_bot_and_web_share_one_money_reader

M11 feat_intake.py price answer: go back to parser.parse_price only.
    Red: test_sf_c_decimal_price::test_bot_intake_price_answer_14_5_and_bare_full_number_save,
         ::test_bot_and_web_share_one_money_reader

M12 db.money.parse_price_answer: read "14.5" as 145 triệu (decimal times ten).
    Red: every test in test_sf_c_decimal_price that saves 14,500,000

M13 db.money.parse_price_answer: accept any text (abc -> 0 or None stored).
    Red: test_sf_c_decimal_price::test_bot_edit_price_14_5_and_bare_full_number_save ("abc" partner)

M14 feat_intake._ask_missing: ignore config.MAX_MISSING_QUESTIONS (fixed 2).
    Red: test_sf_d2_missing_cap::test_cap_of_one_hands_two_message_questions_to_the_form

M15 feat_intake._ask_missing: off by one (hand off when messages >= cap).
    Red: test_sf_d2_missing_cap::test_cap_of_one_still_asks_a_single_message_in_the_bot,
         and the default-2 partner of test_cap_of_one_hands_two_message_questions_to_the_form

M16 server keeps the confirm for decimals: price_vnd "14.5" answers
    price_maybe_millions with suggested_value 14,500,000 instead of saving.
    Red: test_sf_c_decimal_price::test_web_price_box_14_5_saves_fourteen_and_a_half_million_without_confirm

M17 forms.js money field back to inputmode numeric / pattern="[0-9]*".
    Red: test_sf_c_decimal_price::test_price_box_opens_the_decimal_keyboard

M18 db/listing_rules.py:157 prints suggested_value in VND again
    ("ý anh là 145000000 triệu").
    Red: test_sf_c_decimal_price::test_web_small_number_still_asks_and_names_the_right_amount

M19 db.money.parse_price_answer: save a bare small number ("145" -> 145
    triệu) instead of asking.
    Red: test_sf_c_decimal_price::test_web_small_number_still_asks_and_names_the_right_amount
         (must-stay partner: 400 price_maybe_millions, price unchanged)

M20 bot reads a bare "14500000" only through its own parse, not the shared
    reader (feat_listings / feat_intake call parse_price first and never
    reach db.money for full numbers).
    Red: test_sf_c_decimal_price::test_bot_and_web_share_one_money_reader
         (only if the bot then skips db.money for "14.5" as well; the gate
         also reads the diff for a second money rule, G8 / R24)

MATCHFIX B2 (moved with test_sf_a_broker_paste.py, not SMALLFIX):
MB1 parser.py / shared client rule: for "studio hoặc 1PN" keep only the 1PN,
    or keep 1PN only for apartments.
    Red: test_sf_a_broker_paste::test_bot_paste_studio_or_one_bedroom_matches_studio_and_1pn
MB2 web parse uses its own reading instead of the shared rule.
    Red: test_sf_a_broker_paste::test_web_parse_studio_or_one_bedroom_keeps_both_choices,
         ::test_web_parse_khong_can_studio_equals_bot
