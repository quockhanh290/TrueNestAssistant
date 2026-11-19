# DUPHARNESS-K - bo kiem 140 cap late-fusion (do mot lan, khong chinh gi tu day)

- Nhan Khanh: `C:\Users\quock\AppData\Local\Temp\claude\72bf9592db3b4ec4\c6576129-2331-4f68-946c-edde7bebaa98\scratchpad\labels-dump\labels.jsonl` sha256 `59f8b209ccb082f52bbd569af5663a282393bbec334106737cc4b72fde953208` (140 dong). Cap: `D:\TrueNest\lf0c\tools\kho_label\pairs.jsonl` sha256 `aab3d88b3ee86fdf0823dbc505823d5c720bd0aead7e34db8e469738338957d2` (140 dong).
- Commit TrueNest `8a2d6ba2a4752ba061ac315936dce5f8bbacf63c` (+ tep harness_k.py chua commit luc chay neu dang sua); Python 3.11.4; production import sau BOT_DB_PATH tam; DB nguon mo mode=ro.
- LUU Y MAU LECH: 140 cap KHONG ngau nhien, duoc chon o vung luat hien tai chua chac (dac biet 'mot anh chung lech quan', 'chi anh toa nha', 'cung thong so khong anh'). So lieu o day khong ngoai suy ra toan bo kho; chi dung so sanh cac luat voi nhau tren cung mau.
- Bo kiem KHONG duoc dung chinh nguong. Nguong co dinh tu bo A/spec: hamming<=5, DT lech>30%, G>2 tin, DINO 0.88 (5 muc duong cong), chac chan = >=2 anh + cung PN + gia +-10%. Neu can xem ket qua nay de chinh gi thi bo kiem het hieu luc.
- Danh gia tren n=136 (bo 4 skip); nhan {'same': 83, 'different': 53, 'skip': 4} tren 140.

## Tu kiem (SC)

- [PASS] SC1: 140 cap, nhan {'same': 83, 'different': 53, 'skip': 4}
- [PASS] SC2: duong T tren bo B: G1=0/50 (<=5), G1b=0/55, G2=13/13, G3=22/22
- [PASS] SC3: 140 cap: thieu anh=0, thieu duong=31, thieu PN=0; anh local thieu 0/1368; tin khong co dHash nao=0/224
- [PASS] SC4: broker_bot.db worktree (khong ton tai): truoc=None, sau=None; DB chinh cua bot dang chay (thong tin, KHONG phai tieu chi vi bot tu ghi): truoc=(1795060496819845300, 4169728), sau=(1795060496819845300, 4169728); harness chi mo DB tam qua BOT_DB_PATH
- [PASS] SC5: dHash local khop evidence 718/718 anh (119 tin NT trong evidence, 0 tin NT khong co trong evidence); lech: {} {}

## Du lieu anh / dHash / pHash

- dHash+pHash tinh bang `media.photos.compute_dhash/compute_phash` cua production (PIL 10.2.0), tren anh local; thu tu ma hoa nhu T: moi anh = nhom (dHash,pHash), tung ma so voi nguong <=5 bit.
- Phan nguon: facebook/co_dHash=105, facebook/co_pHash=105, nhatot/co_dHash=119, nhatot/co_pHash=119
- Anh local thieu: 0/1368 (ghi nhan, khong tai them).
- SC5 chi kiem duoc dHash (evidence chi co dHash, khong co pHash) va chi voi tin Nha Tot; anh Facebook khong co doi chieu.

## Muc co gang: luat hien tai rule_f_same (moc)

- rule_f_same tren n=136: 19/0/64/53 (n=136); dung 100.0%; bat 22.9%.

## Ket qua (TP/FP/FN/TN), n=136

Che do `prod` = T/D dung duong production (chi so sanh cung broker; cap khac seller luon la 'khong'). Che do `x` = GIA DINH mo rong (khong phai production): moi tin coi la mot broker de luat cung-broker chay tren cap khac seller; pho bien 'anh chung >=3 tin' tinh tren ca 224 tin. Muc dich: biet luat ANH+TRUONG chay cheo broker se ra sao.

| Che do | Luat | TP/FP/FN/TN | dung | bat (n=83 cung) | so voi 19/83 | nhom noi nham | Cong (0FP; bat>19; 0 nhom) |
|---|---|---|---|---|---|---|---|
| prod | T | 18/0/65/53 | 100.0% (n=18) | 21.7% (18/83) | 18 vs 19 | 0 | KHONG (0FP; <=19; 0 nhom) |
| prod | T+A | 18/0/65/53 | 100.0% (n=18) | 21.7% (18/83) | 18 vs 19 | 0 | KHONG (0FP; <=19; 0 nhom) |
| prod | T+G | 18/0/65/53 | 100.0% (n=18) | 21.7% (18/83) | 18 vs 19 | 0 | KHONG (0FP; <=19; 0 nhom) |
| prod | T+A+G | 18/0/65/53 | 100.0% (n=18) | 21.7% (18/83) | 18 vs 19 | 0 | KHONG (0FP; <=19; 0 nhom) |
| prod | T+V | 18/0/65/53 | 100.0% (n=18) | 21.7% (18/83) | 18 vs 19 | 0 | KHONG (0FP; <=19; 0 nhom) |
| prod | D | 9/4/74/49 | 69.2% (n=13) | 10.8% (9/83) | 9 vs 19 | 4 | KHONG (4FP; <=19; 4 nhom) |
| x | T | 56/1/27/52 | 98.2% (n=57) | 67.5% (56/83) | 56 vs 19 | 1 | KHONG (1FP; >19; 1 nhom) |
| x | T+A | 56/1/27/52 | 98.2% (n=57) | 67.5% (56/83) | 56 vs 19 | 1 | KHONG (1FP; >19; 1 nhom) |
| x | T+G | 56/1/27/52 | 98.2% (n=57) | 67.5% (56/83) | 56 vs 19 | 1 | KHONG (1FP; >19; 1 nhom) |
| x | T+A+G | 56/1/27/52 | 98.2% (n=57) | 67.5% (56/83) | 56 vs 19 | 1 | KHONG (1FP; >19; 1 nhom) |
| x | T+V | 56/1/27/52 | 98.2% (n=57) | 67.5% (56/83) | 56 vs 19 | 1 | KHONG (1FP; >19; 1 nhom) |
| x | D | 19/13/64/40 | 59.4% (n=32) | 22.9% (19/83) | 19 vs 19 | 9 | KHONG (13FP; <=19; 9 nhom) |

### Tach theo group (TP/FP/FN/TN, n)

| Che do | Luat | cross_broker | same_broker |
|---|---|---|---|
| prod | T | 0/0/62/37 (n=99); dung —; bat 0.0% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| prod | T+A | 0/0/62/37 (n=99); dung —; bat 0.0% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| prod | T+G | 0/0/62/37 (n=99); dung —; bat 0.0% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| prod | T+A+G | 0/0/62/37 (n=99); dung —; bat 0.0% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| prod | T+V | 0/0/62/37 (n=99); dung —; bat 0.0% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| prod | D | 0/0/62/37 (n=99); dung —; bat 0.0% | 9/4/12/12 (n=37); dung 69.2%; bat 42.9% |
| x | T | 38/1/24/36 (n=99); dung 97.4%; bat 61.3% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| x | T+A | 38/1/24/36 (n=99); dung 97.4%; bat 61.3% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| x | T+G | 38/1/24/36 (n=99); dung 97.4%; bat 61.3% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| x | T+A+G | 38/1/24/36 (n=99); dung 97.4%; bat 61.3% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| x | T+V | 38/1/24/36 (n=99); dung 97.4%; bat 61.3% | 18/0/3/16 (n=37); dung 100.0%; bat 85.7% |
| x | D | 10/9/52/28 (n=99); dung 52.6%; bat 16.1% | 9/4/12/12 (n=37); dung 69.2%; bat 42.9% |

### Tach theo kind (TP/FP/FN/TN, n)

| Che do | Luat | building_photos_only | close_price_area | one_photo_rule_no | one_photo_rule_yes | same_broker_photo | same_specs_no_photo |
|---|---|---|---|---|---|---|---|
| prod | T | 5/0/20/3 (n=28) | 1/0/2/29 (n=32) | 0/0/21/0 (n=21) | 0/0/19/0 (n=19) | 10/0/0/1 (n=11) | 2/0/3/20 (n=25) |
| prod | T+A | 5/0/20/3 (n=28) | 1/0/2/29 (n=32) | 0/0/21/0 (n=21) | 0/0/19/0 (n=19) | 10/0/0/1 (n=11) | 2/0/3/20 (n=25) |
| prod | T+G | 5/0/20/3 (n=28) | 1/0/2/29 (n=32) | 0/0/21/0 (n=21) | 0/0/19/0 (n=19) | 10/0/0/1 (n=11) | 2/0/3/20 (n=25) |
| prod | T+A+G | 5/0/20/3 (n=28) | 1/0/2/29 (n=32) | 0/0/21/0 (n=21) | 0/0/19/0 (n=19) | 10/0/0/1 (n=11) | 2/0/3/20 (n=25) |
| prod | T+V | 5/0/20/3 (n=28) | 1/0/2/29 (n=32) | 0/0/21/0 (n=21) | 0/0/19/0 (n=19) | 10/0/0/1 (n=11) | 2/0/3/20 (n=25) |
| prod | D | 4/0/21/3 (n=28) | 0/0/3/29 (n=32) | 0/0/21/0 (n=21) | 0/0/19/0 (n=19) | 5/1/5/0 (n=11) | 0/3/5/17 (n=25) |
| x | T | 13/0/12/3 (n=28) | 1/0/2/29 (n=32) | 11/0/10/0 (n=21) | 18/0/1/0 (n=19) | 10/0/0/1 (n=11) | 3/1/2/19 (n=25) |
| x | T+A | 13/0/12/3 (n=28) | 1/0/2/29 (n=32) | 11/0/10/0 (n=21) | 18/0/1/0 (n=19) | 10/0/0/1 (n=11) | 3/1/2/19 (n=25) |
| x | T+G | 13/0/12/3 (n=28) | 1/0/2/29 (n=32) | 11/0/10/0 (n=21) | 18/0/1/0 (n=19) | 10/0/0/1 (n=11) | 3/1/2/19 (n=25) |
| x | T+A+G | 13/0/12/3 (n=28) | 1/0/2/29 (n=32) | 11/0/10/0 (n=21) | 18/0/1/0 (n=19) | 10/0/0/1 (n=11) | 3/1/2/19 (n=25) |
| x | T+V | 13/0/12/3 (n=28) | 1/0/2/29 (n=32) | 11/0/10/0 (n=21) | 18/0/1/0 (n=19) | 10/0/0/1 (n=11) | 3/1/2/19 (n=25) |
| x | D | 6/3/19/0 (n=28) | 1/1/2/28 (n=32) | 0/0/21/0 (n=21) | 7/0/12/0 (n=19) | 5/1/5/0 (n=11) | 0/8/5/12 (n=25) |

Hai nhom rieng (TP/FP/FN/TN):

- one_photo_rule_no | prod | T: 0/0/21/0 (n=21); dung —; bat 0.0%
- one_photo_rule_no | prod | T+A: 0/0/21/0 (n=21); dung —; bat 0.0%
- one_photo_rule_no | prod | T+G: 0/0/21/0 (n=21); dung —; bat 0.0%
- one_photo_rule_no | prod | T+A+G: 0/0/21/0 (n=21); dung —; bat 0.0%
- one_photo_rule_no | prod | T+V: 0/0/21/0 (n=21); dung —; bat 0.0%
- one_photo_rule_no | prod | D: 0/0/21/0 (n=21); dung —; bat 0.0%
- one_photo_rule_no | x | T: 11/0/10/0 (n=21); dung 100.0%; bat 52.4%
- one_photo_rule_no | x | T+A: 11/0/10/0 (n=21); dung 100.0%; bat 52.4%
- one_photo_rule_no | x | T+G: 11/0/10/0 (n=21); dung 100.0%; bat 52.4%
- one_photo_rule_no | x | T+A+G: 11/0/10/0 (n=21); dung 100.0%; bat 52.4%
- one_photo_rule_no | x | T+V: 11/0/10/0 (n=21); dung 100.0%; bat 52.4%
- one_photo_rule_no | x | D: 0/0/21/0 (n=21); dung —; bat 0.0%
- building_photos_only | prod | T: 5/0/20/3 (n=28); dung 100.0%; bat 20.0%
- building_photos_only | prod | T+A: 5/0/20/3 (n=28); dung 100.0%; bat 20.0%
- building_photos_only | prod | T+G: 5/0/20/3 (n=28); dung 100.0%; bat 20.0%
- building_photos_only | prod | T+A+G: 5/0/20/3 (n=28); dung 100.0%; bat 20.0%
- building_photos_only | prod | T+V: 5/0/20/3 (n=28); dung 100.0%; bat 20.0%
- building_photos_only | prod | D: 4/0/21/3 (n=28); dung 100.0%; bat 16.0%
- building_photos_only | x | T: 13/0/12/3 (n=28); dung 100.0%; bat 52.0%
- building_photos_only | x | T+A: 13/0/12/3 (n=28); dung 100.0%; bat 52.0%
- building_photos_only | x | T+G: 13/0/12/3 (n=28); dung 100.0%; bat 52.0%
- building_photos_only | x | T+A+G: 13/0/12/3 (n=28); dung 100.0%; bat 52.0%
- building_photos_only | x | T+V: 13/0/12/3 (n=28); dung 100.0%; bat 52.0%
- building_photos_only | x | D: 6/3/19/0 (n=28); dung 66.7%; bat 24.0%

## T+V (DINOv2 da cache)

- Phu: {'khong_phai_NT-NT': 86, 'NT-NT_thieu_embedding': 37, 'do_duoc': 13}. Chi cap Nha Tot-Nha Tot co du embedding DINOv2 trong cache cu cua Danang moi do duoc; cap co Facebook = khong do duoc V (khong tai mo hinh).
- Duong cong 5 muc tren luat T (che do prod), chi cac cap do duoc moi co the them:

| nguong | TP/FP/FN/TN | dung | bat |
|---|---|---|---|
| 0.7 | 18/0/65/53 (n=136) | 100.0% | 21.7% |
| 0.8 | 18/0/65/53 (n=136) | 100.0% | 21.7% |
| 0.88 | 18/0/65/53 (n=136) | 100.0% | 21.7% |
| 0.92 | 18/0/65/53 (n=136) | 100.0% | 21.7% |
| 0.95 | 18/0/65/53 (n=136) | 100.0% | 21.7% |

## Muc chac chan (>=2 anh chung dHash/pHash + cung PN + gia +-10%, trong cap T goi trung)

- prod: 15 cap = TP 15, FP 0; dung 100.0% (n=15).
- x: 50 cap = TP 49, FP 1; dung 98.0% (n=50).

## Nhom noi nham (union-find tren 224 tin; canh = cap luat goi trung)

- prod/T: 0 nhom co >=1 cap different; so canh 23.
- prod/T+A: 0 nhom co >=1 cap different; so canh 23.
- prod/T+G: 0 nhom co >=1 cap different; so canh 23.
- prod/T+A+G: 0 nhom co >=1 cap different; so canh 23.
- prod/T+V: 0 nhom co >=1 cap different; so canh 23.
- prod/D: 4 nhom co >=1 cap different; so canh 32.
- x/T: 1 nhom co >=1 cap different; so canh 82.
- x/T+A: 1 nhom co >=1 cap different; so canh 81.
- x/T+G: 1 nhom co >=1 cap different; so canh 82.
- x/T+A+G: 1 nhom co >=1 cap different; so canh 81.
- x/T+V: 1 nhom co >=1 cap different; so canh 82.
- x/D: 9 nhom co >=1 cap different; so canh 114.

### Nhom nham lon nhat moi luat (de soat tay)

- prod/D: 3 tin; cap different: [('nt:132535582', 'nt:134473621')]
    - nt:131690706 | gia 15000000.0 | PN 2.0 | duong Võ Chí Công, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:3206206
    - nt:132535582 | gia 16000000.0 | PN 2.0 | duong Hòa Hải, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:3206206
    - nt:134473621 | gia 16000000.0 | PN 2.0 | duong Hòa Hải, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:3206206
- x/T: 4 tin; cap different: [('fb:28625708753749327', 'fb:28625983350388534')]
    - fb:28625708753749327 | gia 20000000 | PN 3.0 | duong ha huy tap | seller fb:0935984489
    - fb:28625983350388534 | gia 20000000 | PN 3.0 | duong  | seller fb:0971377559
    - fb:28626012717052264 | gia 20000000 | PN 3.0 | duong 25 ha huy tap car access directly to the house | seller fb:0862149839
    - nt:135006800 | gia 20000000.0 | PN 3.0 | duong Đường Hà Huy Tập, Phường An Khê, Quận Thanh Khê, Đà Nẵng | seller nt:31143821
- x/T+A: 4 tin; cap different: [('fb:28625708753749327', 'fb:28625983350388534')]
    - fb:28625708753749327 | gia 20000000 | PN 3.0 | duong ha huy tap | seller fb:0935984489
    - fb:28625983350388534 | gia 20000000 | PN 3.0 | duong  | seller fb:0971377559
    - fb:28626012717052264 | gia 20000000 | PN 3.0 | duong 25 ha huy tap car access directly to the house | seller fb:0862149839
    - nt:135006800 | gia 20000000.0 | PN 3.0 | duong Đường Hà Huy Tập, Phường An Khê, Quận Thanh Khê, Đà Nẵng | seller nt:31143821
- x/T+G: 4 tin; cap different: [('fb:28625708753749327', 'fb:28625983350388534')]
    - fb:28625708753749327 | gia 20000000 | PN 3.0 | duong ha huy tap | seller fb:0935984489
    - fb:28625983350388534 | gia 20000000 | PN 3.0 | duong  | seller fb:0971377559
    - fb:28626012717052264 | gia 20000000 | PN 3.0 | duong 25 ha huy tap car access directly to the house | seller fb:0862149839
    - nt:135006800 | gia 20000000.0 | PN 3.0 | duong Đường Hà Huy Tập, Phường An Khê, Quận Thanh Khê, Đà Nẵng | seller nt:31143821
- x/T+A+G: 4 tin; cap different: [('fb:28625708753749327', 'fb:28625983350388534')]
    - fb:28625708753749327 | gia 20000000 | PN 3.0 | duong ha huy tap | seller fb:0935984489
    - fb:28625983350388534 | gia 20000000 | PN 3.0 | duong  | seller fb:0971377559
    - fb:28626012717052264 | gia 20000000 | PN 3.0 | duong 25 ha huy tap car access directly to the house | seller fb:0862149839
    - nt:135006800 | gia 20000000.0 | PN 3.0 | duong Đường Hà Huy Tập, Phường An Khê, Quận Thanh Khê, Đà Nẵng | seller nt:31143821
- x/T+V: 4 tin; cap different: [('fb:28625708753749327', 'fb:28625983350388534')]
    - fb:28625708753749327 | gia 20000000 | PN 3.0 | duong ha huy tap | seller fb:0935984489
    - fb:28625983350388534 | gia 20000000 | PN 3.0 | duong  | seller fb:0971377559
    - fb:28626012717052264 | gia 20000000 | PN 3.0 | duong 25 ha huy tap car access directly to the house | seller fb:0862149839
    - nt:135006800 | gia 20000000.0 | PN 3.0 | duong Đường Hà Huy Tập, Phường An Khê, Quận Thanh Khê, Đà Nẵng | seller nt:31143821
- x/D: 6 tin; cap different: [('nt:133989654', 'nt:135091869'), ('nt:133989654', 'nt:135092604'), ('nt:133989654', 'nt:135094233')]
    - nt:133989654 | gia 12500000.0 | PN 1.0 | duong Đường Đa Phước 2, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:1502229
    - nt:135057040 | gia 13000000.0 | PN 1.0 | duong Đường Nước Mặn 4, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:12410901
    - nt:135091869 | gia 12500000.0 | PN 1.0 | duong Đường Đa Phước 2, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:30318165
    - nt:135092604 | gia 12500000.0 | PN 1.0 | duong Đường Đa Phước 2, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:32277334
    - nt:135094233 | gia 12500000.0 | PN 1.0 | duong Đường Đa Phước 2, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:31710268
    - nt:135199922 | gia 13000000.0 | PN 1.0 | duong Đường Mỹ Đa Tây 12, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng | seller nt:27401463

## FP cua moi luat (de Khanh soat)

- prod/D: 4 FP
    - nt:134139157 - nt:135172070 (same_broker/same_broker_photo) ly do rule_b; gia [12000000.0, 12000000.0]; PN [2.0, 2.0]; duong ['Ngô Quyền, Phường Thọ Quang, Quận Sơn Trà, Đà Nẵng', 'Ngô Quyền, Phường Thọ Quang, Quận Sơn Trà, Đà Nẵng']
    - nt:132535582 - nt:134473621 (same_broker/same_specs_no_photo) ly do rule_b; gia [16000000.0, 16000000.0]; PN [2.0, 2.0]; duong ['Hòa Hải, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng', 'Hòa Hải, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng']
    - nt:135089779 - nt:135148531 (same_broker/same_specs_no_photo) ly do rule_b; gia [9000000.0, 9000000.0]; PN [2.0, 2.0]; duong ['Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng', 'Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng']
    - nt:135154451 - nt:135182184 (same_broker/same_specs_no_photo) ly do rule_b; gia [15000000.0, 15000000.0]; PN [2.0, 2.0]; duong ['Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng', 'Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng']
- x/T: 1 FP
    - fb:28625708753749327 - fb:28625983350388534 (cross_broker/same_specs_no_photo) ly do photo; gia [20000000, 20000000]; PN [3.0, 3.0]; duong ['ha huy tap', '']
- x/T+A: 1 FP
    - fb:28625708753749327 - fb:28625983350388534 (cross_broker/same_specs_no_photo) ly do photo; gia [20000000, 20000000]; PN [3.0, 3.0]; duong ['ha huy tap', '']
- x/T+G: 1 FP
    - fb:28625708753749327 - fb:28625983350388534 (cross_broker/same_specs_no_photo) ly do photo; gia [20000000, 20000000]; PN [3.0, 3.0]; duong ['ha huy tap', '']
- x/T+A+G: 1 FP
    - fb:28625708753749327 - fb:28625983350388534 (cross_broker/same_specs_no_photo) ly do photo; gia [20000000, 20000000]; PN [3.0, 3.0]; duong ['ha huy tap', '']
- x/T+V: 1 FP
    - fb:28625708753749327 - fb:28625983350388534 (cross_broker/same_specs_no_photo) ly do photo; gia [20000000, 20000000]; PN [3.0, 3.0]; duong ['ha huy tap', '']
- x/D: 13 FP
    - nt:134139157 - nt:135172070 (same_broker/same_broker_photo) ly do rule_b; gia [12000000.0, 12000000.0]; PN [2.0, 2.0]; duong ['Ngô Quyền, Phường Thọ Quang, Quận Sơn Trà, Đà Nẵng', 'Ngô Quyền, Phường Thọ Quang, Quận Sơn Trà, Đà Nẵng']
    - nt:131690706 - nt:135082166 (cross_broker/same_specs_no_photo) ly do rule_b; gia [15000000.0, 15000000.0]; PN [2.0, 2.0]; duong ['Võ Chí Công, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng', 'Võ Chí Công, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng']
    - nt:132535582 - nt:134473621 (same_broker/same_specs_no_photo) ly do rule_b; gia [16000000.0, 16000000.0]; PN [2.0, 2.0]; duong ['Hòa Hải, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng', 'Hòa Hải, Phường Hoà Hải, Quận Ngũ Hành Sơn, Đà Nẵng']
    - nt:132912420 - nt:135132380 (cross_broker/same_specs_no_photo) ly do rule_b; gia [18000000.0, 18000000.0]; PN [2.0, 2.0]; duong ['An Trung 2, Phường An Hải Tây, Quận Sơn Trà, Đà Nẵng', 'An Trung 2, Phường An Hải Tây, Quận Sơn Trà, Đà Nẵng']
    - nt:134323891 - nt:135008077 (cross_broker/same_specs_no_photo) ly do rule_b; gia [5500000.0, 5500000.0]; PN [2.0, 2.0]; duong ['Hòa Hiệp Nam, Phường Hòa Hiệp Nam, Quận Liên Chiểu, Đà Nẵng', 'Hòa Hiệp Nam, Phường Hòa Hiệp Nam, Quận Liên Chiểu, Đà Nẵng']
    - nt:134679494 - nt:134943831 (cross_broker/same_specs_no_photo) ly do rule_b; gia [18000000.0, 18000000.0]; PN [2.0, 2.0]; duong ['An Trung 2, Phường An Hải Tây, Quận Sơn Trà, Đà Nẵng', 'An Trung 2, Phường An Hải Tây, Quận Sơn Trà, Đà Nẵng']
    - nt:134754682 - nt:135120074 (cross_broker/same_specs_no_photo) ly do rule_b; gia [35000000.0, 36000000.0]; PN [2.0, 2.0]; duong ['Trần Hưng Đạo, Phường An Hải Bắc, Quận Sơn Trà, Đà Nẵng', 'Trần Hưng Đạo, Phường An Hải Bắc, Quận Sơn Trà, Đà Nẵng']
    - nt:135089779 - nt:135148531 (same_broker/same_specs_no_photo) ly do rule_b; gia [9000000.0, 9000000.0]; PN [2.0, 2.0]; duong ['Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng', 'Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng']
    - nt:135154451 - nt:135182184 (same_broker/same_specs_no_photo) ly do rule_b; gia [15000000.0, 15000000.0]; PN [2.0, 2.0]; duong ['Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng', 'Đường Ngô Thì Nhậm, Phường Hòa Khánh Bắc, Quận Liên Chiểu, Đà Nẵng']
    - nt:133989654 - nt:135091869 (cross_broker/building_photos_only) ly do rule_b; gia [12500000.0, 12500000.0]; PN [1.0, 1.0]; duong ['Đường Đa Phước 2, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng', 'Đường Đa Phước 2, Phường Khuê Mỹ, Quận Ngũ Hành Sơn, Đà Nẵng']

## Cho harness di lech duong production (can biet khi doc so)

- Tin cua bo kiem khong co timestamp: observed_at = thu tu id trong tung nguon (NT roi FB); 'tin moi' trong judge_pair la tin co id lon hon.
- parsed (PN, gia, DT, quan, duong) lay tu the RID cua cap, khong qua parser TrueNest; raw_text = text the.
- broker_id = seller trong the; cap cung seller = cung broker (40/140 cap).
- T luon 'khong' voi cap khac seller (dung nhu production: ngu canh theo broker). Che do `x` la gia dinh.
- T+V dung vector DINOv2 cache cu cho NT; FB khong co. Chac chan dem anh bang ca dHash+pHash (harness bo A chi dHash).
