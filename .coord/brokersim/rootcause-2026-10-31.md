# Nguyen nhan goc 5 loi gia lap, 31/10 (Opus, chi doc, ban sao C:\tmp\rc, script exp1-6 trong C:\tmp\rc\exp). AI tat, chua thu Telegram that.

Loi 1, CAO. Dan bai day du luc tom tat dang cho. Bai sau KHONG mat (ca hai nam trong raw_text); bao cao truoc sai vi chi in 40 ky tu.
- Duoi 5 giay: bot.py:832-834 noi chu B vao gio dang mo, feat_intake.py:477 ghep: can lai, gia A, dia chi B, 2 anh, khong bao.
- Tu 6 giay: bot.py:709-712 coi bai B la cau sua, feat_intake.py:1515-1539 ghi de tung truong: gia 22tr thanh 5,9tr, chi bao "Em cap nhat roi nhe". Khong co han gio. Bien the anh co chu thich bi y het.
- Forward dung (hang cho feat_intake.py:574-589); buoc hoi gia co bo nhan bai moi (2195). Rieng duong nay thieu. FWDFIX khong doi: 5/5 van hong.
- price_answer_is_new_post bat 280/300 bai nhung nham 4/14 cau sua ngan ("2PN Hai Chau"): phai them dieu kien do dai, chua do.

Loi 5, CAO. Form web bao da dang ma can la draft. Nghi trung: cung so phong, gia +-10%, cung quan (db/listings.py:942). Form khong gui duplicate_action, api.py:742 mac dinh ask, write_core.py:108 tra possible_duplicate, api.py:768 bo mat. pages-forms.js:438 chi xet pending_info nen hien "Can da duoc dang" (doc code, chua chup). Bot co hoi, web khong: lech bot = web. Khach da co mau 409 + "Van tao khach moi".

Loi 2, TRUNG BINH. Xe: chu "nha" (quy khach nha) bi coi la nha, parser.py:1686, 1696, 1698. Cau thue dau vi ham khong xet cung/cau, "can thue" la tu khoa duong (1588, 1606). FWDFIX loc forward o feat_intake.py:197, 639, 2163 nhung ban va chi chan xe may + chu mua ban: lot 4/5 mau tu viet (iPhone, xe SH, o to, laptop). Bo "nha" tran: 300 bai gold khong doi, chan 5/6 mau. Anh co chu thich dan tay khong qua loc (doc code 2071-2161, chua chay). "Ban nha 3 ty" van dau. 2/300 bai thue that bi tu choi (khong co chu cho thue). Khong co duong cho bai cau thue; khong dung is_renter_request lam cong (gan co 91/300 gold); mau dau cau bat 1/300, do phu chua do.

Loi 3, TRUNG BINH. Bai nhieu can 23/300 (7,7%). Khong co khai niem nhieu can; gia lay mau khop dau. Khong ai quyet. PARSEGOLD loai bai nay (e2e_parse.py:35, ai_compare.py:59). AI production doc ra sao: chua ai kiem.

Loi 4, THAP, loi phep gia lap. part_a.py:146 tach sai callback_data vi ma can chua ":", bam lai "Trong ngay" 13 lan, khong go gia. Tra loi nhu nguoi that thi bot hoi du va can len submitted. Tat nho: cau gop 5 y chi doc gia.

premium:trial: dung quyet dinh 30/10 (db/gate.py:125-135).

Gop luot: loi 5 lam ngay, khong dung FWDFIX. Bo "nha" tran vao vong FWDFIX ke. Loi 1 + phan con cua loi 2 + loi 3: luot moi sau khi FWDFIX commit.
