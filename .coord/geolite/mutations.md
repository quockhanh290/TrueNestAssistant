# GEOLITE - dot bien (11/11/2026), plugin trong tien trinh .coord/geolite/mut_plugin.py, khong sua dia
Chay: GL_MUT=<ten> PYTHONPATH=.coord/geolite python -m pytest <tep test> -p mut_plugin -p no:cacheprovider -p no:randomly
Ban dau (GL_MUT=M0, khong dot bien): test_gl1 12 passed. Muc JS (M2.7, M3.2, M4.x) chay tren ban sao tam cua webapp/static/v2.

| Dot bien | Mo ta | Ket qua (test do) |
|---|---|---|
| M1.1 | bo cham "duong co so" o ca hai duong (khop tien to tra lai) | 9 do: 8 test_gl1_numbered_* + ai_path_agrees |
| M1.2 | chi bo cham o buoc quet van ban | 9 do: nhu tren |
| M1.3 | bo moi cach doc "hoa son" | 2 do: written_commune_hoa_son_stays_hoa_vang, commune_named_without_number_still_read |
| M2.1 | district_options luon 7 quan | 5 do: known_street, threshold (x?), paste_parse, edit_page_chips |
| M2.2 | sap theo thu tu OLD_DISTRICTS | 3 do: known_street_most_seen_first, threshold Chia, paste_parse |
| M2.3 | handler web tu tinh danh sach (rong) | do: threshold x4, bot_and_web, paste_parse, edit_page (ban dau SOT vi vá sai ten module: server import `api`, `api_clients_deals` o cap cao; da sua plugin) |
| M2.4 | _handle_answer khong doc district_from_code | 2 do: tapping_a_district_button, second_tap_and_other_broker |
| M2.5 | dem nut quan vao tran 6 nut | 9 do, gom buttons_do_not_push_the_question_to_the_web_form |
| M2.6 | edit_value_cb bo kiem chu/da tra loi cho quan | 1 do: second_tap_and_other_broker_tap_change_nothing |
| M2.7 | khong ve chip tren trang sua | 1 do: edit_page_shows_the_same_chips |
| M2.8 | khong co duong thi tra [] | 1 do: no_street_gets_the_seven_districts |
| M2.9a/b | khong nguong / nguong 4 | 2 do moi dot bien (threshold) |
| M3.1 | hoan nhan notify_match + notify_trial | 4 do |
| M3.2 | JS ghi de ten notify_trial khac | 2 do: api_label_and_page_name, every_switch_has_one_name |
| M3.3 | hoan notify_match | 1 do: bot_names_notify_match_like_the_web |
| M4.1 | App.go thay App.replace | 1 do: registered_broker_goes_to_hub |
| M4.2 | chuyen huong ca nguoi chua dang ky | 1 do: unregistered_still_sees_welcome |
| M4.3 | tra lai errorState 404 | 2 do: ca hai test da dang ky |
| M5.1 | ALTER vo dieu kien trong try/except | 2 do |
| M5.2 | bo ALTER hoan toan | 1 do: old_table_without_the_column_still_gains_it |
| M6.1 | dung lai khoa tu address_norm (mat d) | 6 do (ba bang + 3 test khac) |
| M6.2 | chi dung lai bang counts | 2 do (bang con) |
| M6.3 | bo cac dong khong co dia chi dung duoc | 5 do gom total_listings_not_lower |

Tat ca 25 dot bien bi giet. Luu y thanh that: (1) lan chay dau M1.2/M1.3 bi nhiem boi mot lan `git stash` cua toi giua luc chay; da chay lai sach. (2) Dot bien M1.1 rieng buoc "value" khong tu do lam do (buoc quet van ban cung bao ve), nen M1.1 duoc dinh nghia la bo cham o ca hai duong.
