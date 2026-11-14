# CLIENTGENDER — fixed mutation list (gate round 0, rule G1)

Each mutation is applied in process to a PRODUCT function (monkeypatch or a
temporary edit re-applied after importlib.reload). Run each one only against
the files named (rule G7). Every named test must turn red; if it stays green
the test is weak and the gate says so.

| id | product function | how it is broken | must turn red |
|----|------------------|------------------|---------------|
| M1 | db.client_rules.read_client_gender | always returns None | test_cg_reader.py: test_web_parse_reads_gender_from_anh_chi_prefix (all 5), test_bot_paste_saves_guessed_gender, test_bot_paste_and_web_parse_agree_on_gender (2 read cases), test_shared_reader_returns_gender_key |
| M2 | db.client_rules.read_client_gender | returns the FIRST prefix found instead of None when both anh X and chị Y appear | test_cg_reader.py: test_web_parse_leaves_gender_empty_without_a_clear_prefix[anh Minh và chị Lan ...] |
| M3 | db.client_rules.read_client_gender | accepts a lower-case next word anywhere in the text (drops the "capitalised name, or prefix first word" rule) | test_cg_reader.py: test_web_parse_leaves_gender_empty_without_a_clear_prefix[... gần chỗ anh làm] |
| M4 | db.client_rules.read_client_requirements | does not put "gender" in the dict (reader kept, call removed) | test_cg_reader.py: test_web_parse_reads_gender_from_anh_chi_prefix, test_bot_paste_confirm_shows_guessed_gender, test_shared_reader_returns_gender_key |
| M5 | db.send_message.client_pronoun | returns the broker word again (fill_template passes pronoun) | test_cg_tenant_word.py: test_bot_message_to_tenant_uses_tenant_gender (4), test_web_share_message_to_tenant_uses_tenant_gender (4), test_bot_and_web_compose_the_same_tenant_message, test_client_pronoun_never_returns_the_broker_word_for_unknown_tenant |
| M6 | db.send_message.client_pronoun | unknown tenant -> "bạn" | test_cg_tenant_word.py: test_client_pronoun_unknown_tenant_is_anh_chi, test_control_client_pronoun_none_is_anh_chi, test_control_unset_broker_unknown_tenant_says_anh_chi, the two None cases of each bot/web message test |
| M7 | db.send_message.client_pronoun | swaps male and female | test_cg_tenant_word.py: test_client_pronoun_picks_word_from_tenant_gender, [anh-female-chị] and [chị-male-anh] message cases |
| M8 | templates_core.render | unnamed {client_name} back to the fixed "anh/chị" | test_cg_tenant_word.py: test_template_for_unnamed_female_tenant_says_chi |
| M9 | db.clients.update_client | drops "gender" from the allowed fields (silently ignored) | test_cg_storage.py: test_web_put_sets_gender, test_web_put_clears_gender_to_unknown; test_cg_bot_edit.py: test_set_gender_saves_and_shows_on_detail |
| M10 | db.clients.create_client | ignores gender (kwarg and requirements) | test_cg_storage.py: test_web_post_creates_client_with_gender; test_cg_reader.py: test_bot_paste_saves_guessed_gender; test_cg_web_form.py: test_new_client_form_saves_gender_end_to_end |
| M11 | db.core._migrate_clients | does not add the gender column | test_cg_storage.py: test_migration_adds_gender_and_old_clients_are_unknown |
| M12 | db.client_rules.merge_requirements | does not carry parsed gender into the merge | test_cg_reader.py: test_bot_requirement_edit_fills_unknown_gender |
| M13 | feat_clients.client_set_gender | skips the owner check (db.update_client without broker_id) | test_cg_bot_edit.py: test_control_other_broker_cannot_set_gender |
| M14 | feat_clients.client_set_gender | writes any value (no male/female/none check) | test_cg_bot_edit.py: test_control_set_gender_bad_value_writes_nothing |
| M15 | webapp/static/v2/pages-forms.js clientBody | drops the gender key (temporary edit of the file) | test_cg_web_form.py: test_new_client_form_sends_chosen_gender, test_edit_form_changes_gender |
| M16 | webapp/api_clients_deals._update_client | accepts any gender string (no choice check) | test_cg_storage.py: test_web_put_refuses_unknown_gender_value_with_vietnamese_reason |

## Must not happen

- The broker's own pronoun (db.brokers.broker_pronoun, utils.get_pronoun) decides the word for the tenant in any message sent to the tenant.
- A gender is guessed from anything but the prefix "anh X" / "chị X" (no guess from "em", "Mr", "khách nam", first names, or a couple "anh chị").
- A pasted lead with both an anh-name and a chị-name stores a gender.
- An old client row gets a gender from the migration.
- A bot or web write of an unknown gender value is stored.
- Another broker's client gender changes through a bot button or the web.
- A broker who has not chosen a pronoun sees a tenant message saying "bạn" in the greet template (REQSPECS-CLEAN 23/10).
- A new bare "anh" / "chị" / "anh/chị" literal appears outside db/send_message.client_pronoun, templates_core.py, webapp/share.py and the choice sites (PRONOUN scan, tests/acceptance/pronoun).
- The /s/ booking replies keep a fixed "Anh/chị" for a page tied to a client with a known gender (owner Q2 = B), or lose the lower case inside "Chưa đặt được lịch, … liên hệ" (test_cg_share_page.py).
- The /s/ page reads a gender from a client it is not tied to (page client_id NULL, booking name/phone matching a female client) (test_control_page_without_client_says_anh_chi).
- The nameless Vietnamese "short" / "viewing" templates keep "bạn" or ignore the tenant gender (owner Q5 = B, test_nameless_*).
