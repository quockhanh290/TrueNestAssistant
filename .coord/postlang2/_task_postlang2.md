# POSTLANG2 - sua 4 loi dich bai ngoai ngu (vong 0, 30/10/2026)

Bang chung: .coord/postlang/real-run-claude-2026-10-30.txt (Claude, 12 bai),
.coord/postlang/real-run-mymemory-2026-10-30.txt (MyMemory). Chu du an da quyet
(30/10): dia danh trong bai ngoai ngu bo dau; nguong 3 tu con dau van giu.

## Tep duoc sua (chi cac tep nay)
- db/post_lang.py : them ham chung finish_translation, them ham shape_ok / fold_marked_words
- post_template.py : _translated goi finish_translation (thay translation_succeeded)
- translate.py : _anthropic (cau lenh + kiem cau truc), retranslate_posts (nhanh translate_post)
Khong sua: chuoi nguon trong translate(), translate_listing, test cu, bat ky tep UI.

## Hop dong
Ham chung db.post_lang.finish_translation(source, result, target_lang) -> str, hoac
raise TranslationFailed. Bot va web deu di qua no (ca hai deu goi build_post va
retranslate_posts). Thu tu kiem:
1. result khong phai chuoi hoac rong -> loi.
2. Kiem CAU TRUC (moi dich ra ngoai tieng Viet; target vi cung kiem muc 2a, 2b):
   2a. So dong khong trong cua result phai bang so dong khong trong cua source.
       Nguon mot dong thi ket qua mot dong (Claude hay them dong "Wait, ..." xuong dong).
   2b. result khong co ky hieu mui ten (->, =>, dau mui ten unicode U+2192, U+21D2)
       tru khi chinh source da co ky hieu do. Day la dau hieu AI giai thich/doi chieu.
   Khong dung danh sach cau tieng Anh co dinh.
3. Neu source co it nhat mot tu mang chu Viet rieng (dau thanh, a-mu, a-trang, o-rau, d-gach)
   va target khac vi: result trung nguyen van source sau khi bo moi khoang trang va khong
   phan biet hoa thuong (so ca ban da bo dau cua hai ben) -> loi. Nguon khong co tu dau
   Viet nao (vi du "WiFi", "Gym", "24/7") duoc phep tra nguyen.
4. Nguong cu: target khac vi ma vietnamese_word_count(result) > 2 -> loi (giu nguyen 3 tu).
5. Target khac vi: moi tu chu Latin con dau Viet trong result duoc bo dau tat dinh
   bang fold_place_name (d-gach thanh d). Chu Cyrillic, Han, Hangul va tu khong dau giu
   nguyen. Target vi: khong doi gi (khong bo dau).
Thu tu 4 truoc 5: nguong tinh tren ket qua chua bo dau.

## Cau lenh dich (translate._anthropic)
- Them yeu cau: ten rieng, dia danh, ten duong, cau, cho viet bang chu Latin khong dau
  (nguyen van tu "diacritics" trong cau lenh), moi dong nguon ra dung mot dong,
  khong mui ten, khong loi binh.
- Truoc khi tra ve, _anthropic ap kiem cau truc 2a, 2b len ket qua; vi pham thi tra None
  de translate() roi xuong MyMemory/Lingva nhu hien nay (khong luu vao cache).

- Thu lai dung MOT lan (dieu phoi yeu cau 30/10): neu ket qua Claude vi pham kiem cau truc
  2a/2b thi _anthropic goi Claude them dung mot lan truoc khi tra None. Lan hai sach thi dung
  lan hai; ca hai xau thi tra None (translate() roi xuong MyMemory/Lingva) va khong vao cache.
  Tong cong toi da 2 lan goi; lan dau sach thi khong goi lan hai. Chi thu lai khi vi pham cau
  truc, khong thu lai khi loi mang/HTTP (da co chinh sach thu lai rieng trong _call_provider).
- Luu y thoi gian toi da: moi lan goi co the 429/5xx va _call_provider thu toi 3 lan, nen
  _anthropic goi 2 lan van nam trong moi lan thu cua _call_provider (khong long them vong).
- Test cu tests/test_aitrans1.py co ca "echo" tra nguyen van nguon tieng Viet qua
  retranslate_posts (test_echo_post_preserves_description_and_building_count) mau thuan buoc 3
  ("tra nguyen van = loi"). Dieu phoi quyet: sua test do (them ban dich khac nguon) - khong
  noi long buoc 3.

## Nhanh retranslate_posts (translate_post)
Ket qua translate_post di qua finish_translation(edited_post, translated, lang) thay
cho translation_succeeded; ket qua da bo dau moi duoc luu. Bai nhieu dong: kiem 2a la
so dong khong trong bang nhau.

## Ngoai pham vi / quyet dinh danh cho chu du an
- Lỗi 4 (MyMemory dich sai nghia): KHONG doi chuoi nguon. Bao cao neu so lan va 3
  phuong an: (a) giu nhu nay, (b) chi dung MyMemory khi Claude het han muc va gan nhan
  "dich may", (c) bo MyMemory, de Lingva roi bao "chua dich duoc".
- Test pin: chuoi nguon translate() van la _anthropic, _mymemory, _lingva.

## Chap nhan
tests/acceptance/postlang2/test_postlang2.py xanh het, bo test cu postlang/ va toan bo
suite van xanh. Truoc khi bao ACHIEVED chay .coord/postlang2/holdout.py that 3 lan
(do dieu phoi chay), muc tieu: 0 vi pham moi loai tren bo giu rieng.
