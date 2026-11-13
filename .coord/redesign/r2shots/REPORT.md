# REDESIGN r2shots - bang chung anh 390x844 (commit 68fa4bf)

Lenh: `python .coord/redesign/r2shots/shots.py .coord/redesign/r2shots/img` (script: shots.py; anh: img/; tam ghep: sheets/).
58 anh = 4 man x 5 trang thai (da tai, rong, loi mang, 401, dang tai) x sang/toi = 40, + toan trang man da tai (8) + chon-de-gui (vao/chon 2/matches chon 2) x sang/toi = 10 (gom toan trang).
An toan du lieu: DB_PATH = %TEMP%\r2shots_*\multi_acceptance.db (script assert khong phai broker_bot.db). broker_bot.db truoc/sau: 1306624 byte, 2026-11-07 06:17:00.510 (khong doi).
Anh listing: Pillow tao 3 JPEG 1200x900 -> photos.store_photo_bytes (PHOTO_DIR tam) -> /media/<ten>.jpg + .thumb.jpg -> listing_photos.add_entry(web_url) -> db.create_listing(photos=). Server phuc vu /media/. 6 trong 9 can co anh, 3 khong anh, 1 can thieu thong so.
Toi: init script dat Telegram.WebApp.colorScheme='dark' (platform.js applyTheme doc colorScheme khi inTelegram) - kiem duoc.
Dang tai: bat duoc (route giu /api/ khong tra loi, chup roi abort) - khung xuong (skeleton), khong chu.

## Bang cham (Dat / Khong dat / Khong kiem duoc)
| Man | 1 khung dau | 2 du 4 trang thai | 3 toi | 4 anh thu nho | 5 3 icon | 6 tab/FAB/nut day |
|---|---|---|---|---|---|---|
| Trang chinh | Dat (Hom nay + khach + 5 dong nav vua 1 man hinh) | Dat (rong, loi + Thu lai, 401, skeleton) | Dat | Khong ap dung | Khong ap dung | Dat |
| Quan ly can (thuong) | Dat (gia, trang thai, canh bao tung dong) | Dat | Dat | Dat (4:3 cat vuong kieu cover, khong meo) | Dat (thieu so lieu -> "?" ca 3) | Dat |
| Quan ly can - Chon de gui | Dat | Khong kiem duoc rieng (dung chung man) | Dat | Dat | KHONG DAT (xem L1) | KHONG DAT (L2) |
| Can hop voi khach | Dat (5 can + diem hop + chon 3 can nhat) | Dat (rong: "Chua co can nao con trong de gui"; loi; 401; skeleton) | Dat | Dat | Dat (WC "?" do harness khong tao so WC) | Dat (nut "Gui 2 can cho Lan" chi hien khi chon 2) |
| Chi tiet can | Dat (gia 9,5tr + so dien thoai + nut Gui/Hen xem deu o khung dau) | Dat ("Khong tim thay can nay" thay cho rong; loi; 401; skeleton) | Dat | Dat (anh bia 4:3, khong meo) | Dat (luoi 4 o: PN, WC "Chua ro", dien tich, noi that) | Dat (nut day khong che noi dung, khong tab/FAB) |

## Loi thay duoc
- L1 (loi that cua app) Quan ly can, Chon de gui, sang+toi, select__entered__*.png / select__picked2__*.png: dong can co o chon nen cot trai bi hep, icon dien tich bi cat thanh "..." (chi con PN + WC), vi pham "dong can luon du 3 icon". Dong thuong (khong chon) va man matches du 3 icon.
- L2 (lech spec, can xac nhan co chu y khong) cung man/anh: nut day "Tiep (0)" hien o 0 can da chon (mau xam, vo hieu), CLAUDE.md ghi chi hien khi da chon >= 1.
- L3 (quan sat) dong can khong anh trong Chon de gui (S0, S3) o chon bi aria-disabled (khong bam duoc); script chi chon can co anh. Co the la thiet ke (can anh de gui) - khong kiem.
- Chi tiet can: toan trang cuon ra "Hoat dong" rong va khoang trong sau nut day (anh detail__loaded__light__full.png) - chi la nhin tu full_page, khong xac nhan duoc loi.

## Gioi han cua harness / khong kiem duoc
- WC luon "?" va "Chu nha - Chua co" vi harness khong tao so WC/ten chu nha.
- Man Chon de gui khong co trang thai rong/loi/401 rieng (la man danh sach).
- Hop thoai ban phim mo / nut day khi focus o nhap: khong chup.
- Khong mo Telegram that (cong kiem yeu cau may that) - chua lam.
- So sanh bo cuc voi UI/Main.dc.html: khong lam; dong can dung kieu danh sach chat (anh trai, 3 hang chu, cot phai gia/trang thai/canh bao) theo CLAUDE.md, khac the can Main.dc.
