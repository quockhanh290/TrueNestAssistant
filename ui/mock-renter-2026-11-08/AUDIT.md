# AUDIT 14 man (08/11/2026) - doi chieu brief voi code that + memory
Nguon: webapp/server.py (route /s/), webapp/share.py, webapp/static/v2/router.js + pages-*.js, renter_text.py, memory 2C/CB3/S8/S9/CONTACTLOG.
Ky hieu: CO = co route + man that; THIEU = chua co route/man; SAI = brief mo ta lech.

| # | Man | Route that | Trang thai da co |
|---|-----|-----------|------------------|
| 1 | Danh sach /s/ | GET /s/{token} (server.py:353) | 5 ngon ngu + nut doi (share.py:1097); co them BANG SO SANH `_compare_table` khi >=2 can (brief khong nhac) |
| 2 | Chi tiet can /s/ | cung trang, neo `#can-N` | ban do hien la OSM (cho GMAP); thanh lien he; ban dau 410/404 |
| 3 | Dat lich /s/ | POST /s/{token}/book | la form trong trang + JS; man "da gui" la thong bao JS, khong phai trang rieng |
| 4 | Bao tin sai | POST /s/{token}/report | modal radio (co ly do "da cho thue"); khong phai trang rieng |
| 5 | Trang thai | 410 (het han/da go), 404, the "da thue" | KHONG co man "loi mang" rieng: chi loi fetch o nut Dat lich/Bao sai |
| 6 | Hub /v2/me | /me (pages-me.js) | 5 dong: Offers, Schedule, Yeu cau cua toi (mo bot `data-open-bot`), Kho, Rieng tu; chon yeu cau khi >=2 (ME-MULTI gac) |
| 7 | De xuat | /offers/:id | co loc + Bo qua; hang nut Shortlist/Bo qua (ngoai le 06/11) |
| 8 | So sanh | SAI: khong co route rieng, la VIEW `compare` ben trong /offers/:id (nut chuyen list/compare, pages-offers.js:115-174) | mau cu A-D |
| 9 | Dat lich nhieu can | /schedule/:id (pages-schedule.js:35) | chon gio ranh, thong bao chia so tren nut gui; `/pick/:id` la man MOI GIOI chon gio, KHONG thuoc khach |
| 10 | Lich da dat / goi S8 | THIEU: khong co route, S8 chi la 2 tin bot (20:00 + 30 phut truoc) | man moi hoan toan; loi vao = dong Lich xem tren hub |
| 11 | Hoi sau xem | /debrief/:id | S9ONE (1 cham + tuy chon + Xong/Can tiep, tu dong dong 120 s) |
| 12 | Nhat ky lien he | /contacts/:id | ten "Who has your number / Ai co so cua ban"; yeu cau dong van xem chi doc |
| 13 | Rieng tu / kept | /me/privacy + /kept/:id | /kept chua co loi vao rieng, dat duoi Rieng tu |
| 14 | Ho so thue (4C) | THIEU: khong co route | chi doc, giu lau, khach xoa duoc (D11) |

## THIEU trong brief (co trong code, khach thuc su thay)
- Chi tiet can trong mini app: /offers/:id/home/:key (pages-offers.js:351) -> them `s7b-home` (nhom b).
- Kho cua khach /kho/:id (pages-kho.js:26), Yeu cau cua toi /request/:id (pages-request.js:11, form sua REQEDIT), Lich su da xem /history/:id (pages-me.js:152), Rieng tu /me/privacy (pages-me.js:115). KHONG co trong 14 man -> nho Khanh quyet co mau hay giu man hien tai. Mau nay chi dung /me/privacy trong s13.
## THUA / luu y
- s8 chi la view cua s7 (cung route); s3 + s4 la thanh phan trong trang /s/, mau dung chung hinh nhung man "da gui" la view phu (`?view=sent`).
- /pick/:id (moi gioi) khong phai man khach. DEAL30 deal_check hien chi la tin bot, chua man mini app (dung nhu brief).
- Cong thuc 4 trang thai: /s/ dung `expired` thay 401; man khong goi mang (s10, s14) van co loading/error de dong deu.
- Kho dong bo DB: tg_listings 17 tin dang (submitted/pending_info), 5 nhap, 1 xoa; phien ban lam mau lay 9 can (xem CONTRACT/bao cao).
