# Do cac muc UI chua lam (UI review 30/10), main dcc232c. Chi doc + chay may thu, khong sua ma chinh.

Cach do: harness tests/acceptance/multi (may chu that + Chromium 390x844 + DB tam), script o .coord/uipolish6/shoot.py, shoot2.py, probe3.py, price_q.py; anh o .coord/uipolish6/shots/ (log.json, log2.json, probe3.json, price_q.json). Nhan: DA XAC MINH = chay duoc/doc code; CHUA KIEM = thieu bang chung.

## Dem lai: con 21 muc, nhung chi 13 la loi that
Da lam (doi chieu commit): 1-4 (bbb810e), 5,6,16 (5f6a028), 7+13 (9ed0e4d), 8,9 + man Xem lai + dau thieu tren the (dcc232c), 27,28,32 (73965de). Con lai dung 21: 10,11,12,14,15,17-26 (15 muc) + 29,30,31,33,34,35 (6 muc anh iPhone).
Khong phai loi / da het (DA XAC MINH): 21, 24, 26, 33 (phan duong ke), 34, 35. Gop: 29 vao 15, 33 (cho goi y) vao 14.

## Tung muc
- 10 LOI THAT, muc thap. Mo /send/clients khong co ids: URL ve /listings nhung man trang chi co tieu de (anh shots/send_clients_noids.png). Co che: App.go goi ngay trong ham dung trang (pages-more.js:108, 121), router day trang danh sach roi day tiep trang rong len tren. Duong vao that: chi link cu/go tay (app luon truyen ids). Sua: hien trang thai "Chua chon can nao" + nut ve danh sach, khong goi App.go trong luc dung trang.
- 11 LOI THAT. /listings/new: dong "Can co it nhat 1 anh de luu tin." mau do (rgb 200,56,44) ngay khi mo; hint xam la rgb 92,107,122. pages-forms.js:338,344 class tn-photo-picker__reason. De xuat: xam luc moi mo, do chi sau khi bam Luu.
- 12 LOI THAT. Thanh ngon ngu o Bai dang: scrollWidth 664 / 390, 5 chip, chip thu 3 bi cat o x=406, thu 4-5 nam ngoai man (khong goi y cuon). pages-more.js:307 (.tn-chips). Can quyet mau (hoi chu du an, xem mock/).
- 14 LOI THAT (muc vua). /profile/edit: o phone, zalo, facebook khong co placeholder (do bang may); muon bo Zalo phai go "xoa" (hint co san, giu). 33 (Phi quan ly): management_fee khong placeholder (pages-forms.js:260). Duong ke giua o lech: DUNG THIET KE kieu iOS (app2.css:628 left 14px right 0), khong sua.
- 15 + 29 LOI THAT. Chi tiet can thieu thong tin: chu "Them ten duong..." (class tn-map-hint) left=16 bang mep the (padding 0); tieu de "Mo ta" o 26, o noi dung "Khong xac dinh" sat mep 16. 9 cho chu "Khong xac dinh" gach cham (pages-listings.js:423,472). De xuat "Chua co" + le 14px (mock/ D).
- 17 NHO, CHUA KIEM trong Telegram. Trinh duyet: tieu de tren cung "Cai dat" + muc "Cai dat" ngay duoi (anh settings.png). h1 trong trang la sr-only nen chi la tieu de header trinh duyet + tieu de nhom; trong Telegram header do Telegram ve (khong co tieu de app). Khong dua vao luot.
- 18 NHO. /shares: hai the cung ten "Can cho Khach Thu 02", dong phu lap "cho Khach Thu 02" (anh shares2.png). "Huy trang" nay da do/khac mau, khong con giong "Mo". Bao cao ghi the ten "Goi y nha cho thue": ten do do khach rong; chua ca nao khach rong de do. Phu hop de xuat: them gio/so can vao dong phu. Luot 2.
- 19 LOI THAT nho (pages-tools.js:69,73 "Cho trong se de [ ]"; pill do "Con 3 cho trong" = pill urgent; "chi chua co mau rieng" viet thuong dau cau = cach xung ho cua ham dia chi). Mau tin gui khach dung "em/anh/chi" la dung (tin gui khach). Luot 2.
- 20 LOI THAT nho. Vong 7/7: chu "dang bat" cham vien vong (nhin tren anh, chua do hinh hoc: probe lay nham phan tu). "Lead phu hop", "Luot dung thu" kho hieu. Luot 2.
- 21 KHONG PHAI LOI MA. "Chua cai thong tin chuyen khoan" do PAYMENT_BANK/PAYMENT_MOMO trong config.py:50-51; .env that khong co khoa PAYMENT_*. Cung dong do bot cung hien (feat_premium.py:135). Viec cua chu du an, truoc khi mo goi Premium.
- 22 NHO. UI.avatar (ui2.js:471) lay chu cuoi cua ten theo quy uoc Viet; "Khach Thu 02" thanh "0" chi vi ten thu co so. Sua nhe: bo tu chi la so. Luot 2.
- 23 CHUA KIEM/bo qua: dong phu "sap toi/khach/can lam moi" la nhan, khong phai thua; chi the dau cao hon 11px (xem N2).
- 24 KHONG PHAI LOI. /s/ co dien mao rieng (CLAUDE.md 18/10); nut So sanh den/trang cung bo voi .btn2 (share.py:818,862). Khong dung /s/ (phien khach).
- 25 LOI THAT nho. /viewings/new: tieu de nhom "Khach" lap nhan truong "Khach" (do bang may); "Can xem/Can". Cau huong dan dai. Luot 1 (pages-forms.js).
- 26 KHONG PHAI LOI. Khong noi nao dan toi /welcome (grep); nguoi chua dang ky vao "/" da thay loi chao. Co the xoa route (viec don dep).
- 30 LOI THAT. forms.js:126 ve MOI goi y, khong loc muc da chon: "Ho boi" (pool) da chon van hien trong "Goi y" (test do bang may). Chip da chon luu dang ma, muc go tay "Phong gym" khong khop ma "gym". De xuat: an goi y khi ma HOAC nhan trung (khong phan biet hoa thuong).
- 31 LOI THAT, phu thuoc may. o ngay la input[type=date] cua iOS: chu hien theo vung may (Oct 19, 2026 tren may en-US). Trinh duyet thu bao navigator.language=en-GB, html lang=vi: iOS bo qua lang cua trang. Khong the ep dinh dang; de xuat dong chu "19/10/2026" duoi o (can chu du an quyet, cau 2).
- 34 KHONG PHAI LOI. Nut tat (disabled, opacity 0.5) khi chua doi gi: forms.js:584 requireChange, comment pages-forms.js:5 "tat khi chua doi". Co chu y. Neu muon ro hon: dong hint "Chua co thay doi" (khong lam).
- 35 DA HET. Khong con chuoi "can goi Pro" trong ma san pham; Free (tier=free) mo /dashboard va /viewings binh thuong (log2.json). PLANRULES/TIERS 30/10 da thay.

## Viec moi: gia "?" tren tin toi khach (DA XAC MINH, chay ham that)
Can khong gia (parsed khong co price_vnd): tin gui khach in "1. 2PN NoPrice, Son Tra, ?" (vi), "...: ?" (en,ko,zh,ru). Do tren ba duong: Xem lai web (send_rules.preview_send, ca 5 ngon ngu), tin gui that POST /api/share (mau chao VA mau ngan "1. 2PN NoPrice, Son Tra, ?"), ban sao cua bot (h.compose + h.copy). Ca 3 co "?" trong tin toi khach. Nguon: db/send_message.py:190-196 _fmt_price_lang tra "?" khi khong co gia, _listing_brief:223 ghep vao dong. Luu y: utils.fmt_price tra "?" co chu dich (tests/acceptance/b7aud1/test_b7aud1.py:263, spec 8c da duyet, nhan bot cho moi gioi): KHONG DOI cai do, chi doi tin gui khach. Dua vao luot 1; de xuat o cau 1.

## Phat hien moi (chua dua vao luot)
- N1 CHUA KIEM: tren /dashboard the "Lich xem" cao hon hai the con lai 11px (top 164 vs 175, cung day 312), tren /shares tuong tu (anh). Nguyen nhan chua tim.
- N2 anh chi tiet can: hang 2 cua "Thong so" bi nut "Dat lich xem/Gui cho khach" che trong anh full-page; probe cho thay khung khong bi cat (h=152=scrollHeight): co the chi la nhieu ghim trong anh chup, khong tinh la loi.

## Chia 2 luot khong dung tep
Luot 1 (UIPOLISH6, co task + test): db/send_message.py (gia "?"), webapp/static/v2/forms.js (goi y, mo ta ngay), webapp/static/v2/pages-forms.js (11, 14, 33-placeholder, 25, 31). Khong app2.css.
Luot 2 (viet sau): webapp/static/v2/pages-more.js (10, 12, 20), pages-listings.js (15/29), pages-lists.js (18), pages-tools.js (19), ui2.js (22), app2.css (tat ca CSS cua luot 2). Khong dung forms.js, pages-forms.js, send_message.py. Moi doi thau my phai co mock/ truoc.
Tranh: feat_intake.py, parser.py, db/paste_drafts.py (FWDFIX); man khach thue va /s/ (phien khach).

## Mock cho chu du an xem (CHUA DUYET)
.coord/uipolish6/mock/mock-dark.png (CHU Y: ca ban "light" ra toi vi tokens theo scheme cua Telegram; mock dung CSS that nhung ngoai app nen la xap xi): A thanh ngon ngu xuong dong, B giu cuon + mo dan mep phai, C nhac anh xam, D "Chua co" + le. Dung de chon, khong phai ban cuoi.

## Can chu du an quyet (4 cau)
1. Can thieu gia trong tin gui khach: (a) bo han phan gia khoi dong, (b) in "Gia: lien he" ba ngon ngu (khong "?") [de xuat], (c) chan gui can thieu gia, bao o man Xem lai.
2. Ngay trong form sua can tren iPhone: (a) them dong chu "19/10/2026" duoi o [de xuat], (b) doi sang 3 o chon ngay/thang/nam, (c) de nguyen.
3. Thanh ngon ngu Bai dang (luot 2): (a) xuong dong 2 hang [de xuat], (b) giu cuon ngang + mo mep phai, (c) gon con ma ngon ngu + cham cho ngon ngu da co bai.
4. Muc "Khong xac dinh" tren chi tiet can (luot 2): (a) "Chua co" + dau cong de them [de xuat], (b) giu "Khong xac dinh" va chi sua le.
