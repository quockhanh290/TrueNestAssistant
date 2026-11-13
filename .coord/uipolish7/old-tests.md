# UIPOLISH7 old tests, checked with Grep on UI6 tree (main e4f6515)

## Must change (name, line, what)
- tests/test_listing_detail_layout.py:193 and :293 assert the words "Không xác định" in the rendered detail (node render of pages-listings.js). They change to "Chưa có" (and the plus). Nothing else in those two tests changes.
- tests/test_detailfix.py:59 and :68, tests/test_quality_tip.py: they pin that an empty detail row is a button with data-tip and the tip popup. Rows of item 2 now navigate to the edit form; the tip stays for spec tiles ("Chưa rõ"). Expect a change only where the test builds an empty Thông tin thêm row; the UI.row tip helper itself (test_detailfix.py:39, :68) must stay.

## Must stay green (looks like it should change, must not)
- tests/acceptance/furn_ui/test_furn_ui.py:207-208: spec tile "Nội thất" shows "Chưa rõ". Unchanged.
- tests/test_share_page_full_info.py:137,156,182,234: the public /s/ page must NOT contain "Không xác định". Not touched (share.py out of scope).
- tests/test_err1_clean_sites.py:33: the error text "Lượt dùng thử đã hết, anh/chị xem các gói..." (ui2.js trial_exhausted) stays word for word.
- tests/test_miniapp_u1e.py:35 (server label mapping with "Lead phù hợp"): the server label stays, only the mini app shows another word.
- tests/acceptance/uistates/test_uistates_xbroker_empty.py: the empty page keeps title "Chưa có yêu cầu nào" and the go-target /profile/notifications (line 57-58). The comment on line 56 names the old switch; the words in the empty text change.
- tests/acceptance/pronoun/test_pron_inventory.py:55,90 (scanner of JS for address words): must stay green when pages-tools.js is rewritten with __ADDRESS__ markers.
- tests/acceptance/uipolish5/test_uipolish5.py part B (donut legend adds up) and tests/test_miniapp_hub_nav.py:33-36 (home has no statTile/donut, dashboard has both).
- tests/acceptance/uipolish1/test_uipolish1.py (BLOCK_SEL list of blocks, tn-tiles, tn-chips): block spacing checks must stay green after the tile margin fix.
- tests/acceptance/uipolish3/test_uipolish3.py and test_miniapp_u1d.py, test_miniapp_cleanup.py, test_sharebook1_regressions.py (shares page and share cards): a card with a unique title keeps "cho ... tạo ...".
- tests/test_err1_clean_sites.py:317-320: send error site on /send/clients with ids and a click on the no-client row.
- tests/acceptance/multi/test_multi_ui.py:337 and test_multi_clean_open.py:82 (/send/clients and /send/review with ids).
- tests/acceptance/multi/test_multi_gate_r5.py (avatar).
- tests/acceptance/b12map/test_b12map.py and tests/test_listing_codes.py (map_hint text and map block on the detail page).

## R26 list: files to run once before submit (each alone, own process, BOT_DB_PATH new temp file)
pages-more.js / pages-lists.js / pages-tools.js / pages-listings.js / ui2.js / app2.css: Grep tests/ for "pages-more|pages-lists|pages-tools|pages-listings|ui2.js|app2.css" for the full list; at least:
tests/test_listing_detail_layout.py, test_detailfix.py, test_quality_tip.py, test_share_page_full_info.py, test_err1_clean_sites.py, test_miniapp_hub_nav.py, test_miniapp_u1d.py, test_miniapp_u1e.py, test_miniapp_cleanup.py, test_sharebook1_regressions.py, test_listing_codes.py, test_btn6_clean_parity.py, test_miniapp_nav_header_swipe.py, test_send_parity.py,
tests/acceptance/{furn_ui,b12map,uistates,pronoun,uipolish1,uipolish3,uipolish4,uipolish5,multi,planrules,clientgender,labels_kzr}/ (all test_ files).
Also the new test: tests/acceptance/uipolish7/test_uipolish7.py.
