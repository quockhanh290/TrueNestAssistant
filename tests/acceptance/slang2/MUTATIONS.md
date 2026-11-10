# SLANG2 fixed mutation list (Opus round 0, 09/11/2026). Gate runs each against the named test only.

Applied in-process (monkeypatch, or a temporary code edit + importlib.reload), never by editing the
test. Run after SLANG2 is coded; each must turn its test red.

| # | product place | how it is broken | test that must turn red |
|---|---|---|---|
| M1 | price helper (share.py `_price_parts` / new money fn) | en decimal mark back to "," ("12,5M ₫") | test_rent_written_the_local_way_everywhere[en], test_old_price_format_gone[en] |
| M2 | price helper | ko keeps millions ("12.5백만") instead of 만 units | test_rent_written_the_local_way_everywhere[ko] |
| M3 | price helper | zh groups 만-value with a comma ("1,250万") | test_rent_written_the_local_way_everywhere[zh], test_old_price_format_gone[zh] |
| M4 | price helper | whole millions keep ".0" for every language ("14.0M") | test_whole_millions_never_show_point_zero[en], test_rent_written_the_local_way_everywhere[en] |
| M5 | share.py compare table `price_cell` | compare cell keeps the old num+unit format (list + detail fixed only) | test_rent_written_the_local_way_everywhere[ru] (count 2 != 3) |
| M6 | share.py `_money_text` | fees keep vi grouping "3.500" on foreign pages | test_fees_use_local_grouping_and_dong_sign[en] |
| M7 | share.py `_facts` | fold only district, leave area_label/title unfolded ("Apartment Hải Châu") | test_place_names_folded_on_foreign_pages[multi-ko] |
| M8 | share.py `_facts` | fold building_name only on vi as well (vi page loses accents) | test_vi_place_names_keep_accents |
| M9 | share.py `_months_text` | ru count form ignores the number (always "месяца") | test_ru_months_agree_with_number |
| M10 | share_text / share.py compare button | ru `compare_n` fixed form "объекта" | test_ru_compare_button_counts_five_homes |
