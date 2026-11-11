# GEOLITE test-review (Sonnet CODE, Buoc 0 / G12, 10/11/2026)

Ket qua: 1 loi test (chan 12/16 test cua muc 2). Cac test con lai khong mau thuan dac ta.

## Loi: gl_harness.district_buttons khong bao gio khop (tests/acceptance/geolite/gl_harness.py:65-75)
Ma loi: `parts = data.split(":")` roi `parts[1] == str(lid)`. Id tin la "tg:<12 hex>" (db/listings.py:128,
feat_listings.parse_edit_cb docstring "Listing ids contain a colon"), nen callback
`editval:tg:0123456789ab:district:hoa_vang:0:s:a:i` tach thanh ['editval','tg','0123456789ab','district',...]
va parts[1] = "tg" != lid, parts[2] = "0123456789ab" != "district". Ham luon tra [].
Do duoc: voi code muc 2 da viet dung dac ta (nut co that, callback hop le), 12 test dung district_buttons van do
(assert [] == SEVEN ...). Khi thay ham bang ban doc dung bang plugin pytest ngoai cay (khong sua dia),
15/16 test muc 2 xanh, chi con test_gl2_edit_page_shows_the_same_chips (JS chip chua code).
Sua de nghi (cho nguoi viet test): khop bang regex `^editval:(tg:[0-9a-f]+):district:([a-z_]+):` hoac
`data.split(":")` roi gop parts[1:3] lam lid. Khong dung vao test trong lane code.
Test bi anh huong: unknown_street, no_street, known_street, threshold x4, bot_and_web, paste_parse,
tapping, second_tap, buttons_do_not_push (12).
