# RENTERUI6 - man "Hoi sau buoi xem" (debrief) + buoc 4b: dac ta vong 0 (10/11/2026)

Nhanh `renterui6` tu main a5dfedd. Mau duyet: `UI/mock-renter-2026-11-08/` man s11-debrief, huong B (the bo goc le 16px,
nen xam nhat, anh trong the). Nguon: brief.md muc 11 + dong 41-43, memory s9-debrief / s9b-4-4c / s9b-texts / 2c-hub / s8-pack.
Luat: R1-R26, CLAUDE.md (mau chi qua token, khong hex; window.Telegram/location/fetch chi o lop boc + api2.js; nut day tu ve,
toi da 2 nut; 4 trang thai; <= 2 cham; chu moi du vi/en/ru/zh/ko dich that; renter_text.py chi them dong).

## 1. Phan lam ngay (khong cho s9b)
### 1a. Man `/v2/debrief/:id` ve lai theo mau B (logic S9ONE giu nguyen)
- Giu moi selector cu: `[data-debrief-page]`, `[data-debrief-state=loading|ready|empty|error|session]`, `[data-verdict]`,
  `[data-tag]`, `[data-note]`, `[data-reason]`, `[data-summary-line]`, `[data-retry]`; nut day: buoc tag = 1 nut ("Can tiep"/"Xong"),
  buoc hoi = khong nut day.
- Buoc hoi (moi can): dong dau `[data-debrief-count]` = chip "Can n tren N" + dong "Da xem <ngay gio> - <moi gioi>";
  the anh `[data-debrief-hero]` (le 16px, goc >= 14px, nen rieng): anh, dai gia, ten + chip phong/dien tich; cau hoi
  `[data-q="main"]` + 4 nut `[data-verdict]` luoi 2x2, moi nut co o icon mau nhan (tile) + chu; dong goi y "Mot cham la du".
  Tra loi duoc cau hoi chinh ngay khung nhin dau (390x844), khong cuon. Cham 1 lan = dung 1 POST, khong tag, khong ghi chu.
- Buoc tuy chon: chip da ghi (`[data-debrief-recorded]`), tag chia hai nhom `[data-tag-group="good"]` (4 tag) va
  `[data-tag-group="bad"]` (3 tag) voi tieu de nhom, o ghi chu, dong "Tu dong sau 2 phut ... ghi chu khong gui moi gioi".
- Man "khong xem duoc": 4 ly do (`[data-reason]`) dang dong `.grow`. Man tom tat: dong `[data-summary-line]` nhu cu.
- Chu moi (them vao DEBRIEF_KINDS, 5 ngon ngu): `debrief_count` {n}{total}, `debrief_viewed_at` {at}{broker},
  `debrief_hint_one_tap`, `debrief_group_good`, `debrief_group_bad`, `debrief_hint_autoclose`. May chu them
  `texts.tag_groups = {good:[...], bad:[...]}` (renter_debrief._labels) de ung dung khong tu nho nhom tag.
- Icon moi `heart` trong ui2.js. Mau chi qua `--acc-*`/`--c-*`.

### 1b. Man `deal_check` (DEAL30, 1 cham) - `/v2/deal/:id/:home`
- API `GET /api/renter/deal-check/{request}/{home}` -> `{home:{key,title,price_text,thumb}, answer, texts}`; `POST` body
  `{answer: deposited|negotiating|not_renting}` goi `renter_deal_check.record_answer` (ham dung chung cua bot; ghi de
  theo (request, can)). Chu khac chu = 404; answer la = 400; sai home = 404.
- Man: cau hoi trung tinh `deal_check_ask` {home} (khong neu loi moi gioi, khong ten moi gioi), 3 dong `[data-deal-answer]`,
  cham 1 lan = 1 POST roi trang thai cam on `[data-deal-state="done"]`; khong nut day; BackButton; 4 trang thai
  (`[data-deal-state=loading|ready|error|session|done]`, 404 = `empty`). startapp `dc_<tail>_<home>` mo man nay.
- Loi vao tu tin bot (them nut mo web vao tin deal_check) de lai: feat_renter_outbox.py dang do nhanh s9b sua.

### 1c. Buoc 4b
- `renter_hub.py` dong Hom nay "viewing": path `/booked/<rid>`; dong `schedule` van `/schedule/<rid>`.
- `feat_renter_outbox.py`: nut "Xem lich" cua tin S8 (toi truoc, 30 phut) va nut tin `notice:booked` mo `/v2/booked/<rid>`.
- Go dau skip o `renterui4/test_renterui4_4b.py`; viet lai theo nghia bon dong cu ghim `/schedule/`
  (c2/test_c2_hub_api.py:128, memulti/test_memulti_api.py:94, s8/test_s8.py:48 va :135).

## 2. Phan T1/T2/T3 tren web (hop dong CHOT 10/11/2026, theo S9B that o main 16442a6)
Nguon luat: `.coord/s9b/spec.md` muc 4, 5, 9.3, 12, 13 va `renter_followup.py` tren main. Web KHONG viet luat thu hai:
buoc tiep theo chi do `renter_followup.next_step` quyet (dung ham bot goi o feat_renter.py `rb:f*`).

### 2a. `renter_followup.web_state(conn, request_id, listing_id, now) -> dict` (ham mien moi, lop mien; luon tra dict, ke ca step None)
- Nhan `conn` dang mo (renter_debrief.page dang giu conn; hook `_followup_state` da goi dung chu ky nay), khoa theo
  `listing_id` (nhu `_rows`/`current`/`asked_today`), KHONG theo home_key. Khong migrate, khong commit, khong ghi gi.
  `now` giu cho dong bo chu ky hook; luat hien tai khong dung no.
- Tra ve dung 3 khoa: `{"step": "t1"|"t2"|"t3"|None, "n": int, "progress": str|None}`.
  `n` = so dong `renter_home_states` cua (request, listing) = `seen_count` (= `{n}` trong callback bot, muc 13).
  `progress` = value cua dong progress moi nhat (deposited|negotiating|thinking|dropped) hoac None.
- Luat chon `step` (thu tu):
  1. Chua co dong nao: verdict moi nhat cua `renter_debrief` cho (request, listing) la `may_close` -> `t1`; nguoc lai None.
     (T1 tren web con hien toi khi tra loi, ke ca khi bot da bo qua T1 bang [Xong]; `seen` chan cham trung.)
  2. Co dong: lay dong moi nhat (id lon nhat) `last`. `last.source == "deal_check"` -> None (bot sau deal_check chi
     cam on, khong hoi T2 - spec s9b 9.3). Nguoc lai `s = next_step(last.kind, last.value, progress, request.status)`;
     `"move_in"` -> `t2`, `"close"` -> `t3`, `"end"` -> None.
  He qua (deu tu next_step, khong viet lai): thinking/dropped -> None; deposited|negotiating (t1 hoac t4) -> t2;
  sau T2 bat ky gia tri (KE CA unsure) -> t3 neu progress moi nhat = deposited va yeu cau chua closed/expired, khac -> None;
  sau T3 (yes/no) -> None; dong moved (t5) -> None.
- None nghia la man ve `[data-followup="end"]` (cam on) neu dang trong chuoi, hoac khong ve buoc nao.

### 2b. Ma tra loi: `data-answer` cua man -> `code` trong body -> `value` cua `record`
Bang ma la cua S9B muc 13 (dang nam o feat_renter.py `_FP/_FM/_FC`); lan nay CHUYEN vao `renter_followup.CODES`
(lop mien) va feat_renter import lai - bot va web dung mot bang.
| buoc | kind | source | data-answer (man) | code | value (record) |
|------|------|--------|-------------------|------|----------------|
| t1 | progress | t1 | deposited / negotiating / thinking | d / n / t | deposited / negotiating / thinking |
| t2 | move_in | t2 | this_week / next_week / this_month / unsure | w / x / m / u | this_week / next_week / this_month / unsure |
| t3 | close | t3 | yes / no | y / n | yes / no |
`x`=dropped chi co tren T4 (bot), web T1 khong co -> 400. `moved` (T5) va source t4/deal_check khong co tren web -> 400.

### 2c. `POST /api/renter/followup/{request}` body `{home, kind, code, seen, source}`
api_renter.post_followup chi goi mot ham mien `renter_followup.web_answer(tg_id, request_id, body, now=None, path=None)
-> (body, status)`:
1. body khong phai dict, kind khong thuoc progress|move_in|close, source khac (t1|t2|t3 dung cap voi kind), code khong
   thuoc hang cua bang 2b -> 400 `bad_answer`. Khong ghi.
2. Doi code -> value, goi `record(tg_id, request_id, home, kind, value, seen, source, now)`: khong phai chu -> 404
   `not_found`; home la/`seen` khac so dong hien tai/khong phai so -> 409 `stale` (nhu `_stale` cua bot).
3. Truoc khi ghi, buoc hien tai `web_state(...).step` phai bang `source` (t1/t2/t3); khac (ke ca None) -> 409 `stale`,
   khong ghi (bot chi co nut cua buoc dang hien).
4. 200: tra `{**body_cua_record, "home": {"key": home, "followup": web_state(conn, request_id, listing_id, now)}}`
   (doc lai SAU khi ghi; close=yes thi ca `close_status` cua record). Man chi doc `home.followup`.
5. `renter_followup` thieu ham `web_answer` -> 501 `not_implemented` (giu duong lui cua api hien tai).
Thu tu ma loi: 400 truoc (khong dong DB), roi 404, roi 409.

### 2d. Man (giu nhu ban nhap)
Sau [Co the chot] -> T1 `[data-followup="t1"]` 3 dong khong tag; T2 `[data-followup="t2"]` 4 o; T3 `[data-followup="t3"]`
2 dong; moi buoc 1 cham; nut day [Can tiep]/[Xong] nhu S9ONE; chu tu `texts.followup_*`.
deal_check (`/api/renter/deal-check`) ghi them dong progress source deal_check (s9b 9.3, da co tren main qua
`renter_deal_check.record_answer -> append_deal_check`): deposited->deposited, negotiating->negotiating, not_renting->dropped.

### 2e. Cho ban nhap lech S9B that (theo S9B)
- Ban nhap/de bai: "T3 chi khi co ngay don vao". S9B that (spec 5 + next_step + test_s9b_chain
  test_t3_yes_closes... dung unsure): T3 sau MOI tra loi T2 khi progress = deposited va yeu cau mo; unsure cung toi T3.
- Ban nhap: POST goi `record(..., code, ...)`. record nhan `value` ten dai; code 1 chu phai doi qua `CODES` truoc.
- Ban nhap khong noi ve buoc hien tai; them luat 2c.3 (409 khi kind khong khop buoc) va 400 cho `x`/`moved`.
- Ban nhap: home la -> 404. record that tra 409 `stale` (S9B 13: "ma la -> _stale"); theo record.
Test: tests/acceptance/renterui6/test_renterui6_deal_followup.py (cuoi tep) + test_renterui6_web_state.py; dot bien
MUTATIONS.md (thu muc renterui6).

## 3. Tep
Sua: renter_followup.py (them web_state, CODES, web_answer - muc 2; feat_renter.py import CODES thay _FP/_FM/_FC/_FV), renter_text.py (them dong), renter_debrief.py (_labels + hook followup), webapp/api_renter.py, webapp/server.py,
webapp/static/v2/{pages-debrief.js, debrief.css, api2.js, ui2.js(icon), router/platform neu can startapp, index.html},
renter_hub.py, feat_renter_outbox.py, docs/design/navigation-2026-10-17.md. Moi: pages-dealcheck.js.
Test: tests/acceptance/renterui6/ (+ go skip renterui4 4b, viet lai 4 dong cu).
