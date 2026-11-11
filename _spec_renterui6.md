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

## 2. Phan cho s9b (xfail strict, ly do `RUI6-WAIT-S9B`)
Hop dong dua tren `.coord/s9b/spec.md` o cay TrueNestS9B (muc 4, 5, 12, 13). Ung dung KHONG tu viet luat T1/T2/T3.
- Moi `home` trong GET debrief them `followup`: `{step: "t1"|"t2"|"t3"|null, n: <so dong renter_home_states>, progress}`.
  Do `renter_followup.web_state(conn, request_id, listing_id, now)` (ham s9b can them; ung dung chi doc, khong co thi
  `followup` vang va man cu chay nhu S9ONE).
- `POST /api/renter/followup/{request}` body `{home, kind: progress|move_in|close, code, seen, source}` -> goi
  `renter_followup.record(tg_id, request_id, home_key, kind, code, seen, source)` (muc 12) tra `(body, status)`; body co
  `home.followup` moi. `seen` khac `n` -> 409 `stale` (nhu `_stale` cua bot). Khong co ham -> 501.
- Man: sau [Co the chot] -> T1 `[data-followup="t1"]` 3 dong (da dat coc / dang thuong luong / chua con nghi), khong tag;
  T2 `[data-followup="t2"]` 4 o (tuan nay / tuan sau / trong thang / chua ro); T3 `[data-followup="t3"]` 2 dong
  (xong roi / tim tiep); moi buoc 1 cham; con nut day [Can tiep]/[Xong] nhu S9ONE; chu lay tu `texts.followup_*`.
- deal_check cung ghi them dong `renter_home_states` (spec s9b muc 9.3): xfail.

## 3. Tep
Sua: renter_text.py (them dong), renter_debrief.py (_labels + hook followup), webapp/api_renter.py, webapp/server.py,
webapp/static/v2/{pages-debrief.js, debrief.css, api2.js, ui2.js(icon), router/platform neu can startapp, index.html},
renter_hub.py, feat_renter_outbox.py, docs/design/navigation-2026-10-17.md. Moi: pages-dealcheck.js.
Test: tests/acceptance/renterui6/ (+ go skip renterui4 4b, viet lai 4 dong cu).
