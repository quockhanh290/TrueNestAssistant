# STREETGATE 29/11/2026 - rule parser tra bang duong da hoc (cam OFF)

Co: env `RULE_LEARNED_STREETS=1` (mac dinh tat). Ham: `geo/locations.learned_street_district(street, ward)`;
moc vao `intake/parser._parse_listing_uncached` (chi khi tin chua co quan va co duong). Khong dung khi:
duong trong street_conflicts / AMBIGUOUS / ten so chung / count<3 / ratio<0.9 / bang doan duong (street_segments)
bao ambiguous hoac noi quan khac / phuong da viet khong the nam trong quan do.

Do: `python -X utf8 -I .coord/streetgate-2026-11-29/measure.py` (tu goc repo); chi tiet `out.txt`, `result.json`, `evidence.py`.

## Nguon dap an (quan trong)
Dap an = truong `district` luu trong `scripts/e2e/fixtures/rid_texts.json` = `parsed.district` trong broker_bot.db.
KHONG phai chan ly doc lap. Trong 158 tin khong ghi quan: **58 tin co nhan do bo dien e2e DIEN NGAU NHIEN**
(`.coord/ridseed/m300.json` -> `filled_random.district`), nen nhan cua chung vo gia tri; 100 tin con lai la nhan
luc nhap (rule/AI luc do), khong phai toa do.

| tap | truoc dung/sai/thieu | sau dung/sai/thieu |
|---|---|---|
| 158 tin (ca nhan ngau nhien) | 75 / 12 / 71 | 93 / 17 / 48 |
| 100 tin nhan that | 71 / 0 / 29 | 88 / 1 / 11 |
| 58 tin nhan ngau nhien | 4 / 12 / 42 | 5 / 16 / 37 |

## Tin chuyen sang SAI (5), thieu->sai
| # | nhan | random | duong -> quan moi | bang chung doc lap |
|---|---|---|---|---|
| 40 | Lien Chieu | khong | Vu Dinh Lien -> Cam Le | hoc 14/14 Cam Le; OSM 33 diem, 1 quan (Hoa Xuan). Nhan co ve sai |
| 201 | Cam Le | co | Nguyen Duc An -> Son Tra | hoc 5/5; OSM 22 diem, 1 quan |
| 235 | Cam Le | co | Pho Duc Chinh -> Son Tra | hoc 10/10; OSM 77 diem |
| 256 | Hoa Vang | co | Pham Van -> Son Tra | hoc 8/8; OSM 20 diem |
| 266 | Lien Chieu | co | Dinh Dat -> Son Tra | hoc 8/8; OSM 12 diem |
Khong co tin nao dung->sai. 18 tin thieu->dung (17 nhan that + #64 nhan ngau nhien). Tong 23 tin doi (18+5).

## Phan quyet cong (dat truoc: SAI khong tang VA THIEU giam)
- Theo nhan luu: **TRUOT theo chu** (158: sai 12->17; 100 that: sai 0->1). THIEU giam ro (71->48; 29->11).
- 5 tin sai deu co hai nguon doc lap (bang hoc + hinh hoc OSM) ung ho quan MOI; 4/5 la nhan ngau nhien. Neu doi dap an
  theo bang chung do: sai moi = 0. Day la danh gia lai dap an SAU khi do, nen KHONG tinh la dat cong. Khanh quyet.
- Chua do: tin bai co duong ma bang hoc sai (bang hoc tu hoc tu chinh nhan cua cac tin RID/Nha Tot, do tin cay cua no chua
  duoc kiem bang tap dap an doc lap ngoai OSM).
- Bat (neu Khanh duyet): dat bien moi truong `RULE_LEARNED_STREETS=1` cho bot + webapp.
