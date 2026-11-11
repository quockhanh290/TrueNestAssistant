# GEOLITE - ca golden/RID doi ket qua (main ca4141a -> geolite)

Tom tat: 23.283 van ban (13.323 golden multicity1 + 9.960 bai RID). Doi: 7 ca, tat ca la loai `trong -> co quan` o bo doc khach (guess_client_area), do bang duong co chu D da duoc dung lai khoa. Khong co ca `quan A -> quan B`, khong co ca `co quan -> trong`; bo doc tin (guess_area, find_street, find_ward, listing_ai.read_listing AI tat) KHONG doi ca nao.
Hai test multicity1 do vi ly do nay (test_text_readers_unchanged_on_frozen_inputs, test_every_catalogue_reads_the_same - hash bang du lieu). Cho Khanh duyet roi moi dung lai golden.

Tong ca doi (theo van ban): 7 / 23283. Khong sua golden_multicity1.json truoc khi Khanh duyet. Cot cuoi de trong: Khanh danh dau dung/sai.

- golden / client: 7

## golden / client (7)

- đường Đại An 5 | (trong)/- -> Ngũ Hành Sơn/- | dung/sai: ?
- đường Đặng Thái Thân | (trong)/- -> Ngũ Hành Sơn/Ngũ Hành Sơn | dung/sai: ?
- Đường Ba Đình | (trong)/- -> Hải Châu/- | dung/sai: ?
- Đường Đặng Thái Thân | (trong)/- -> Ngũ Hành Sơn/Ngũ Hành Sơn | dung/sai: ?
- Đường Đặng Xuân Thiều | (trong)/- -> Ngũ Hành Sơn/Ngũ Hành Sơn | dung/sai: ?
- Đường Đặng Đoàn Bằng | (trong)/- -> Ngũ Hành Sơn/Ngũ Hành Sơn | dung/sai: ?
- Đường Đặng Đình Vân | (trong)/- -> Thanh Khê/- | dung/sai: ?
