"""F family (luồng trọn): F1-F3 chuỗi trọn môi giới (nhận tin, khách, gửi, đặt lịch, chốt giờ, chốt deal), F4 khởi động lại khi album đang gom, F5 khởi động lại khi thẻ/đang hỏi,
F6 dán bài mới lúc đang hỏi giá/sửa giá. Đặc tả: .coord/e2egap/spec.md (mục 4-6).

Phần hạ tầng (dựng trạng thái, giả khởi động lại) nằm ở hàm phụ; mọi phép kiểm nằm trong thân F<n>.
Ca chưa có quyết định chỉ ghi hiện trạng (qs).
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import json
import os
import sqlite3
import time
from contextlib import closing
from unittest.mock import patch

import db
from scripts.e2e.fake_telegram import FakeCtx
from scripts.e2e import rid_data
from scripts.e2e.scenarios.q import Rig

# Ba bài là tin RID thật (m300 chỉ số 61 / 43 / 58; quận Hải Châu do đoạn bổ sung ghi) + đoạn bổ sung các mục bài #25 còn thiếu
# (ngày trống, thú cưng, cọc, thuê tối thiểu) để căn đủ thông tin; ba tin khác nhau (SĐT, giá, diện tích).
_ADD = "\nQuận Hải Châu. 2 WC. Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng."
F_PRICE = 10_000_000   # giá bot đọc được từ POST_F (tin RID ghi 9.999.999 ở đầu, 10.000.000 trong thân)
POST_F = rid_data.text(61) + _ADD      # căn hộ 2PN Tôn Thất Đạm, 10 triệu (RID: 9.999.999), SĐT giả +84900000183 (đã che)
POST_F2 = rid_data.text(43) + _ADD     # nhà 3PN Hải Châu 13 triệu
POST_NEW = rid_data.text(58) + _ADD    # nhà 3PN Hải Châu 20 triệu
SAVE = "✅ Đúng rồi, lưu tin"


# ------------------------------------------------------------------ dựng / giả khởi động lại
def _noprice(n):
    """Bài cho thuê thiếu giá; mỗi n một quận/diện tích/SĐT khác nhau để không dính báo trùng."""
    district = ["Thanh Khê", "Liên Chiểu", "Cẩm Lệ", "Ngũ Hành Sơn", "Hòa Vang"][n % 5]
    return (f"Cho thuê căn hộ {1 + n % 3} phòng ngủ 1 WC tại {district}, {30 + 7 * n}m2, full nội thất. "
            f"Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 09057{n:05d}.")


def _rig(sim, uid):
    r = Rig(sim, uid)
    r.broker("free")
    return r


def _units(r):
    """Số đơn vị bài: căn chưa xoá + bài giữ."""
    return len(r.ls()) + len(r.drafts())


def _all_photos(r, uid=None):
    uid = uid or r.uid
    out = []
    for row in r.ls(uid):
        out += r.photos(db.get_listing(row["id"]) or row)
    for row in r.drafts(uid):
        out += list(row.get("photo_file_ids") or [])
    with closing(sqlite3.connect(r.sim.db_path)) as conn:
        for (raw,) in conn.execute("SELECT photo_file_ids FROM paste_photo_holds WHERE broker_id = ?", (uid,)):
            import json
            out += json.loads(raw or "[]")
    ud = r.bot.ctx(uid).user_data
    for s in list((ud.get("stray_photos") or {}).values()) + [ud.get("stray_photo") or {}]:
        out += s.get("file_ids") or ([s["file_id"]] if s.get("file_id") else [])
    return out


def _pending_rows(r):
    with closing(sqlite3.connect(r.sim.db_path)) as conn:
        return conn.execute("SELECT file_id FROM pending_album_photos WHERE broker_id = ?", (r.uid,)).fetchall()


def _reborn(r, uid, clear_albums):
    """Khởi lại: tác vụ chết, (tuỳ chọn) RAM album trống, user_data qua vòng lưu/đọc, ctx mới."""
    from core import state_persistence
    from core import utils
    r.bot.cancel_pending()
    if clear_albums:
        utils._media_groups.clear()
        utils._buffers.clear()

    async def go():
        await state_persistence.IntakeStatePersistence().update_user_data(uid, r.bot.ctx(uid).user_data)
        return (await state_persistence.IntakeStatePersistence().get_user_data()).get(uid) or {}
    loaded = r.bot.run(go())
    fresh = FakeCtx(r.bot)
    fresh.user_data.update(loaded)
    r.bot.contexts[uid] = fresh


def _restore_albums(r):
    from intake import feat_intake
    r.bot.run(feat_intake.restore_pending_albums(r.bot.ctx(0).bot, r.bot.ctx))
    r.bot.advance(5)
    r.bot.drain()


def _card_buttons(r, lid, start=0):
    """Các tin gửi ra từ vị trí start có nút cfm:save:<lid>; trả danh sách callback_data mỗi tin."""
    rows = [sorted(b.callback_data for row in getattr(item.get("markup"), "inline_keyboard", None) or [] for b in row)
            for item in r.bot.outbox[start:]]
    return [data for data in rows if f"cfm:save:{lid}" in data]


def _forward_one(r, text, fid):
    r.bot.fwd_photo(r.uid, fid, caption=text, origin=r.chan("Kênh Cho Thuê Đà Nẵng", 7))
    r.bot.advance(0.3)
    r.bot.flush_buffers(r.uid)
    r.bot.drain()


def _first_card(r, text, fid):
    """Forward 1 bài + 1 ảnh, không bấm; trả id nháp đang chờ xác nhận."""
    _forward_one(r, text, fid)
    conf = r.bot.ctx(r.uid).user_data.get("confirming") or {}
    return conf.get("listing_id")


def _album_send(r, fids, mg, caption):
    for i, fid in enumerate(fids):
        r.bot.fwd_photo(r.uid, fid, caption=caption if i == 0 else None, media_group_id=mg,
                        origin=r.chan("Kênh Cho Thuê Đà Nẵng", 7))


def _row(listing_id):
    return db.get_listing(listing_id) or {}


def _price_of(listing_id):
    return (_row(listing_id).get("parsed") or {}).get("price_vnd")


def _open_price_edit(r, lid):
    r.bot.tap(r.uid, f"editfield:{lid}:price_vnd:0:s:a")
    return r.bot.ctx(r.uid).user_data.get("editing") or {}


def _fresh_listing(r, price=9_000_000):
    from scripts.e2e.scenarios.e import mk
    return mk(r.sim, uid=r.uid, price_vnd=price)


# ------------------------------------------------------------------ F1-F3: dựng / gọi (không phép kiểm)
import re
from contextlib import contextmanager

from scripts.e2e.scenarios import r as _r
from scripts.e2e.scenarios.e import clear_seed, mk
from scripts.e2e.scenarios.r import Checks, Env, visible
from scripts.e2e.scenario_support import counters
from scripts.e2e.scenarios.s import TOKEN_RE

REQ_VI = ("Khách Lan cần thuê căn hộ 2 phòng ngủ ở {d}, dưới 13 triệu, dọn vào 2026-12-01, "
          "thuê 12 tháng, có nuôi 1 con mèo")
REQ_EN = ("Looking for a 2 bedroom apartment in {d}, budget under 13 million, move in 2026-12-01, "
          "12 months lease")
def unaccent(text):
    import unicodedata
    return unicodedata.normalize("NFD", text).replace("đ", "d").replace("Đ", "D").encode("ascii", "ignore").decode()


URL_RE = re.compile(r"https?://\S+")


@contextmanager
def _photo_boundary():
    """Giả đúng một ranh: getFile + tải ảnh Telegram; ảnh khác nhau theo file_id."""
    from media import photos

    def fake_path(file_id, *_a, **_k):
        return f"photos/{file_id}.jpg"

    def fake_get(file_path, *_a, **_k):
        from scripts.e2e.fake_telegram import rid_photo_bytes
        return rid_photo_bytes(file_path)
    with patch.object(photos, "_get_file_path", fake_path), patch.object(photos, "_download_file", fake_get),             patch.object(photos, "R2_ENABLED", False):
        yield


def _stock_l1(r, tag):
    """Forward album 3 ảnh (bài POST_F, quận seed), lưu; trả id căn mới (hoặc None)."""
    district = r.sim.seed["district"]
    text = POST_F.replace("Hải Châu", district)
    before = {x["id"] for x in r.ls()}
    with _photo_boundary():
        r.album([f"{tag}-a0", f"{tag}-a1", f"{tag}-a2"], text)
        r.bot.advance(3.0)
        r.bot.drain()
        r.save()
        r.bot.drain()
    new = [x["id"] for x in r.ls() if x["id"] not in before]
    return new[0] if len(new) == 1 else None


def _client_by_bot(r, text):
    """Khách dán qua bot (đường thật: clients:new, dán, pasteok, bỏ qua yêu cầu thêm); trả id mới nhất."""
    from scripts.e2e.scenarios.c import _saved_by_paste
    return _saved_by_paste(r.sim, r.uid, text)


def _client_by_web(e, text):
    """Khách thêm bằng web như màn Dán tin khách: /api/clients/parse rồi POST /api/clients với các ô đã điền."""
    st, _, parsed = e.api("POST", "/api/clients/parse", {"kind": "client", "text": text})
    f = (parsed or {}).get("fields") if isinstance(parsed, dict) else None
    if st != 200 or not f:
        return None, st, parsed
    q = f.get("requirements") or {}
    body = {"name": f.get("name"), "phone": f.get("phone"), "requirements_raw": f.get("requirements_raw"),
            "urgency": f.get("urgency"), "budget_min": q.get("min_price"), "budget_max": q.get("max_price"),
            "accepted_bedrooms": q.get("accepted_bedrooms"), "district": q.get("district"), "ward": q.get("ward"),
            "property_type": q.get("property_type"), "move_in_date": q.get("move_in_date"), "pets": q.get("pets"),
            "lease_months": q.get("lease_months"), "gender": q.get("gender")}
    body = {k: v for k, v in body.items() if v is not None and v != "" and v != []}
    st2, _, made = e.api("POST", "/api/clients", body)
    cid = (made or {}).get("id") if isinstance(made, dict) else None
    return cid, st2, made


def _match_ids_web(e, cid, stale=False):
    st, _, body = e.api("GET", f"/api/client/{cid}/matches" + ("?include_stale=1" if stale else ""))
    return [x["id"] for x in (body.get("items") if isinstance(body, dict) else []) or []], st


def _compose_bot(r, cid, lids, lang=None):
    """Gợi ý tin/soạn: send2client:start -> chọn -> done (-> ngôn ngữ nếu bot hỏi); trả (chữ soạn, bot có hỏi ngôn ngữ)."""
    r.bot.tap(r.uid, f"send2client:start:{cid}")
    for lid in lids:
        r.bot.tap(r.uid, f"send2client:toggle:{lid}")
    n = len(r.bot.outbox)
    r.bot.tap(r.uid, "send2client:done")
    asked = any("Chọn ngôn ngữ" in t for t in r.texts(n))
    if asked and lang:
        r.bot.tap(r.uid, f"send2client:lang:{lang}")
    return r.bot.texts()[-1], asked


def _sent_ids(cid):
    return [x["id"] if isinstance(x, dict) else x for x in db.get_client(cid)["sent_listings"]]


def _band_booking(e, token, lid, name, lang=None, phone="0911222333", date="2026-10-27", band="afternoon"):
    body = {"listing_id": lid, "name": name, "phone": phone, "preferred_date": date, "band": band, "note": ""}
    if lang:
        body["lang"] = lang
    return e.pubj(f"/s/{token}/book", body)


def _notice_data(notice):
    return [b.callback_data for row in getattr(notice.get("markup"), "inline_keyboard", None) or [] for b in row if b.callback_data]


def _fee_on():
    os.environ["TRUENEST_FEE_ENABLED"] = "true"


def _fee_off(old):
    if old is None:
        os.environ.pop("TRUENEST_FEE_ENABLED", None)
    else:
        os.environ["TRUENEST_FEE_ENABLED"] = old


def _count(e, table):
    return len(e.rows(f"SELECT 1 FROM {table}"))


# ------------------------------------------------------------------ F1
def F1(sim):
    """F1  Chuỗi trọn qua cửa BOT, khách tiếng Việt: forward căn, dán khách, gợi ý, gửi, khách đặt buổi,
    môi giới chốt giờ bằng nút, chốt deal, căn đã thuê rời danh sách gửi."""
    old_fee = os.environ.get("TRUENEST_FEE_ENABLED")
    _fee_on()
    try:
        with Env(sim) as e:
            r = Rig(sim, sim.seed["broker_id"])
            ck, uid = r.ck, r.uid
            clear_seed(sim)
            district = sim.seed["district"]
            with r.bot.session():
                r.watch_loop()
                l1 = _stock_l1(r, "f1")
                row1 = db.get_listing(l1) if l1 else {}
                ph = (row1 or {}).get("photos") or []
                ck.hard(l1 is not None and row1.get("status") == "submitted"
                        and (row1.get("parsed") or {}).get("price_vnd") == F_PRICE
                        and (row1.get("parsed") or {}).get("district") == district
                        and len([x for x in ph if x.get("telegram_file_id")]) == 3
                        and len([x for x in ph if x.get("web_url")]) == 3,
                        f"F1 tiền điều kiện: forward phải ra đúng 1 căn đang đăng 10tr, 3 ảnh có web_url; có {l1} {(row1 or {}).get('status')} ảnh={len(ph)}")
                l2 = mk(sim, building_name="SIM-F-L2", price_vnd=F_PRICE, bedrooms=2.0, pet_policy="allowed",
                        available_from="2027-01-15", photos=4)
                cid = _client_by_bot(r, REQ_VI.format(d=district))
                cl = db.get_client(cid) if cid else {}
                ck.qs("khách bot", {k: cl.get(k) for k in ("language", "bedrooms", "district", "move_in_date", "lease_months")})
                ck.hard(cid is not None and cl.get("language") == "vi" and cl.get("bedrooms") == 2
                        and str(cl.get("move_in_date")) == "2026-12-01" and cl.get("lease_months") == 12,
                        f"F1 tiền điều kiện: khách Lan dán qua bot: {sorted(k for k, v in cl.items() if v)}")
            if not (l1 and cid):
                return ck.finish("F1", ["tiền điều kiện"], sim, r.start)
            snap0 = e.snap()
            # 1. Gợi ý tin: bot = web, L1 trước L2
            r.bot.tap(uid, f"client:match:{cid}")
            card = r.bot.texts()[-1]
            web_ids, st = _match_ids_web(e, cid)
            ck.hard(st == 200 and l1 in web_ids and l2 in web_ids and web_ids.index(l1) < web_ids.index(l2),
                    f"F1 web gợi ý phải có L1 trước L2: {web_ids}")
            ck.hard("SIM-F-L2" in card and "10tr" in card, f"F1 bot gợi ý phải thấy L2 và giá 10tr: {card[:200]!r}")
            # 2. danh sách gửi web
            st, _, opts = e.api("GET", f"/api/send/listings?client_id={cid}")
            opts = opts if isinstance(opts, dict) else {}
            by = {x["id"]: x for x in opts.get("items") or []}
            ck.hard(st == 200 and by.get(l1, {}).get("matched") is True and str(l1) in [str(x) for x in opts.get("suggested_ids", [])],
                    f"F1 L1 phải matched và nằm trong suggested_ids: {st} {opts.get('suggested_ids')}")
            # 3. bot = web trước khi gửi
            composed, asked = _compose_bot(r, cid, [l1])
            st, _, pv = e.api("POST", "/api/send/preview", {"listing_ids": [l1], "client_id": cid})
            web_msg = (pv.get("message") or pv.get("text") or "") if isinstance(pv, dict) else ""
            bot_msg = "\n".join(x for x in URL_RE.sub("", composed).split("\n")
                                if not x.startswith(("🔗", "<i>👆"))).strip()
            web_clean = URL_RE.sub("", web_msg).strip()
            ck.hard(not asked, "F1 khách đã có tiếng Việt: bot không được hỏi chọn ngôn ngữ")
            ck.hard(st == 200 and "Chào" in bot_msg and "Chào" in web_clean and "10tr" in bot_msg and "10tr" in web_clean,
                    f"F1 bot và web phải cùng lời chào và dòng giá 10tr: bot={bot_msg[:120]!r} web={web_clean[:120]!r}")
            ck.soft(re.sub(r"\s+", "", bot_msg) == re.sub(r"\s+", "", web_clean), f"F1 chữ soạn bot khác xem trước web: {bot_msg!r} || {web_clean!r}")
            # 4. gửi
            before_sent = _sent_ids(cid)
            r.bot.tap(uid, "send2client:sent")
            after_sent = _sent_ids(cid)
            tok = TOKEN_RE.search(composed)
            page = db.share.get_share_page(tok.group(1), bump_view=False) if tok else None
            ck.hard(len(after_sent) == len(before_sent) + 1 and after_sent[-1] == l1 and page is not None
                    and list(page["listing_ids"]) == [l1] and page.get("client_id") == cid,
                    f"F1 gửi: sent_listings {before_sent}->{after_sent}, link={bool(tok)}, page={page and (page['listing_ids'], page.get('client_id'))}")
            if not page:
                return ck.finish("F1", ["gửi"], sim, r.start)
            token = tok.group(1)
            # 5. trang công khai
            st, _, raw = e.pub("GET", f"/s/{token}")
            txt = visible(raw)
            imgs = _r._gallery_imgs(raw)
            web_urls = [x["web_url"] for x in db.get_listing(l1)["photos"] if x.get("web_url")]
            srcs = [_r._src(i) for i in imgs]
            ck.hard(st == 200 and "10 triệu" in txt and f'href="tel:{_r.PHONE_MG}"' in raw
                    and len(imgs) == 3 and all(any(u in s_ for u in web_urls) for s_ in srcs),
                    f"F1 trang /s/: {st} giá={'10 triệu' in txt} tel={('tel:' + _r.PHONE_MG) in raw} ảnh={len(imgs)} khớp web_url={[any(u in s_ for u in web_urls) for s_ in srcs]}")
            # 6. khách đặt buổi chiều 27/10
            snap_b = e.snap()
            st, body = _band_booking(e, token, l1, "SIM-RENTER-F1")
            snap_a = e.snap()
            vw = e.added(snap_b, snap_a, "viewings")
            v = vw[0] if len(vw) == 1 else {}
            ck.hard(st == 200 and isinstance(body, dict) and body.get("ok") is True
                    and str(body.get("booking_id", "")).startswith("sb:") and str(body.get("viewing_id", "")).startswith("vw:"),
                    f"F1 /book: {st} {body}")
            ck.hard(len(e.added(snap_b, snap_a, "clients")) == 0 and len(vw) == 1 and v.get("status") == "pending"
                    and v.get("client_id") == cid and json.loads(v.get("listing_ids") or "[]") == [l1]
                    and [o["ntype"] for o in e.added(snap_b, snap_a, "outbox_notifications")] == ["booking_created"],
                    f"F1 sau đặt: clients +{len(e.added(snap_b, snap_a, 'clients'))}, viewings +{len(vw)} {v.get('status')} client={v.get('client_id')}")
            ck.hard(v.get("preferred_band") == "afternoon" and v.get("scheduled_at") == _r.epoch_vn(2026, 10, 27, 13, 0),
                    f"F1 lịch chờ phải ở giờ hợp lệ đầu của buổi chiều (13:00): band={v.get('preferred_band')} at={v.get('scheduled_at')}")
            # 7. tin báo môi giới
            _, msgs = e.drain()
            mine = [m for m in msgs if m["chat_id"] == uid]
            notice = next((m for m in mine if "Khách vừa đặt lịch xem" in (m.get("text") or "")), {})
            ck.qs("tin tới MG", [(m.get("text") or "")[:50] for m in mine])
            data = _notice_data(notice)
            vid = v.get("id", "")
            ck.hard(len([m for m in mine if "Khách vừa đặt lịch xem" in (m.get("text") or "")]) == 1 and (notice.get("text") or "").startswith("📅 <b>Khách vừa đặt lịch xem!</b>")
                    and "SIM-RENTER-F1" in notice["text"] and "27/10" in notice["text"] and "chiều" in notice["text"],
                    f"F1 tin báo: {len(mine)} tin; {notice.get('text', '')[:160]!r}")
            hours = [d for d in data if d.startswith("vw:cfh:")]
            ck.hard(hours == [f"vw:cfh:{h}:{vid}" for h in ("13", "14", "15", "16")] and f"vw:dc:{vid}" in data
                    and f"vw:rs:{vid}" in data and f"vw:cf:{vid}" not in data,
                    f"F1 nút tin báo phải là từng giờ của buổi chiều + Giờ khác + Từ chối, không còn một chạm Xác nhận: {data}")
            # 8. chốt giờ 14:00 bằng nút
            sim.clock.advance(minutes=1)
            r.bot.tap(uid, f"vw:cfh:14:{vid}")
            row = e.rows("SELECT status, scheduled_at FROM viewings WHERE id=?", (vid,))
            ck.hard(len(row) == 1 and row[0]["status"] == "scheduled" and row[0]["scheduled_at"] == _r.epoch_vn(2026, 10, 27, 14, 0),
                    f"F1 chốt giờ 14:00 bằng nút phải ra scheduled 14:00 ngày 27/10: {row}")
            # 9. chốt deal qua bot
            r.bot.tap(uid, f"deal:pick:{cid}:{l1}")
            r.bot.text(uid, "12000000")
            deals = e.rows("SELECT * FROM deals")
            d = deals[0] if len(deals) == 1 else {}
            ck.hard(len(deals) == 1 and d.get("listing_id") == l1 and d.get("client_id") == cid
                    and d.get("commission_vnd") == 12_000_000 and d.get("fee_vnd") == 0 and d.get("fee_reason") == "own_client"
                    and db.get_listing(l1)["status"] == "rented"
                    and e.rows("SELECT status FROM clients WHERE id=?", (cid,))[0]["status"] == "rented",
                    f"F1 deal: +{len(deals)} {d.get('commission_vnd')} phí={d.get('fee_vnd')}/{d.get('fee_reason')} căn={db.get_listing(l1)['status']}")
            # 10. căn đã thuê rời danh sách gửi (web + bot, khách seed K1)
            k1 = sim.seed["clients"]["K1"]
            st, _, after_opts = e.api("GET", "/api/send/listings")
            ids_web = [x["id"] for x in (after_opts.get("items") if isinstance(after_opts, dict) else []) or []]
            n = len(r.bot.outbox)
            r.bot.tap(uid, f"send2client:start:{k1}")
            bot_toggles = [d_ for m in r.bot.outbox[n:] for d_ in _notice_data(m) if str(d_).startswith("send2client:toggle:")]
            ck.hard(st == 200 and l1 not in ids_web and f"send2client:toggle:{l1}" not in bot_toggles and l2 in ids_web,
                    f"F1 sau thuê: L1 không còn trong danh sách gửi (web {l1 in ids_web}, bot {('send2client:toggle:%s' % l1) in bot_toggles}), L2 còn {l2 in ids_web}")
            # bảng hình dạng (viết cứng, cùng F2)
            snap_z = e.snap()
            shape = {t: len(snap_z[t]) - len(snap0[t]) for t in ("share_pages", "share_bookings", "viewings", "deals", "clients", "tg_listings")}
            ck.hard(shape == {"share_pages": 1, "share_bookings": 1, "viewings": 1, "deals": 1, "clients": 0, "tg_listings": 0}
                    and len(_sent_ids(cid)) == 1,
                    f"F1 hình dạng DB sau chuỗi (từ lúc có khách): {shape}")
            ck.hard(not r.bg_errors, f"F1 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
        return ck.finish("F1", ["forward", "khách bot", "gợi ý", "gửi", "/s/", "đặt buổi", "chốt giờ", "deal", "rời danh sách"], sim, r.start)
    finally:
        _fee_off(old_fee)


# ------------------------------------------------------------------ F4
def F4(sim):
    """F4  Khởi động lại khi album đang gom: crash giữa album, bản ghi quá 24 giờ, tắt mềm."""
    from intake import feat_intake
    import graceful_stop
    r = _rig(sim, 880604)
    ck = r.ck
    with r.bot.session():
        r.watch_loop()
        # a) crash giữa album: 2 ảnh trước, 3 ảnh sau khi khởi lại, cùng media_group_id
        _album_send(r, ["f4-b1", "f4-b2"], "f4-mg-a", POST_F)
        ck.hard(_units(r) == 0, f"F4a tiền điều kiện: trước crash phải 0 đơn vị; có {_units(r)}")
        ck.hard(len(_pending_rows(r)) == 2, f"F4a tiền điều kiện: 2 ảnh phải nằm trong pending_album_photos; có {len(_pending_rows(r))}")
        _reborn(r, r.uid, clear_albums=True)
        mark = len(r.bot.outbox)
        _restore_albums(r)
        _album_send(r, ["f4-b3", "f4-b4", "f4-b5"], "f4-mg-a", None)
        r.bot.advance(3)
        r.bot.drain()
        photos_a = _all_photos(r)
        ck.hard(_units(r) == 1, f"F4a phải đúng 1 đơn vị sau khi khởi lại + 3 ảnh sau; có {_units(r)} (căn={len(r.ls())}, bài giữ={len(r.drafts())})")
        ck.hard(sorted(photos_a) == ["f4-b1", "f4-b2", "f4-b3", "f4-b4", "f4-b5"], f"F4a tập ảnh phải đúng b1..b5 không trùng; có {sorted(photos_a)}")
        raws = [(x.get("raw_text") or "") for x in r.ls()] + [(x.get("raw_text") or "") for x in r.drafts()]
        ck.hard(any("900000183" in t for t in raws), f"F4a chú thích POST_F mất sau khởi lại: {[t[:40] for t in raws]}")
        ck.hard(len(r.texts(mark)) >= 1, "F4a môi giới không được báo gì sau khi khởi lại")
        ck.hard(len(_pending_rows(r)) == 0, f"F4a pending_album_photos phải rỗng sau khi gom xong; còn {len(_pending_rows(r))}")
        # b) bản ghi cũ hơn 24 giờ: bỏ, không tạo bài ma, khởi lại lần hai vẫn 0
        base = _units(r)
        _album_send(r, ["f4-o1", "f4-o2"], "f4-mg-old", POST_F)
        _reborn(r, r.uid, clear_albums=True)
        sim.clock.advance(hours=25)
        _restore_albums(r)
        after_first = _units(r)
        _reborn(r, r.uid, clear_albums=True)
        _restore_albums(r)
        ck.hard(after_first == base, f"F4b bản ghi 25 giờ không được tạo bài; đơn vị {base} -> {after_first}")
        ck.hard(_units(r) == base, f"F4b khởi lại lần hai vẫn không được tạo bài; đơn vị {base} -> {_units(r)}")
        ck.hard(not any(f.startswith("f4-o") for f in _all_photos(r)), "F4b ảnh của bản ghi quá hạn lọt vào kho")
        # c) tắt mềm giữa album: chờ gom xong rồi mới dừng; ảnh đến sau chỉ ghi hiện trạng
        log = []

        class _Updater:
            running = True

            async def stop(self_):
                self_.running = False
                log.append("updater.stop")

        class _App:
            updater = _Updater()

            def stop_running(self_):
                log.append(("stop_running", _units(r), sorted(p for p in _all_photos(r) if p.startswith("f4-s"))))
        before_c = _units(r)
        with patch.object(feat_intake, "MEDIA_GROUP_WINDOW", 0.6), patch.object(graceful_stop, "STOP_WAIT", 5):
            _album_send(r, ["f4-s1", "f4-s2"], "f4-mg-soft", POST_F)
            r.bot.run(graceful_stop.stop_gracefully(_App()))
        ck.hard(log and log[0] == "updater.stop" and len(log) == 2 and log[1][0] == "stop_running", f"F4c thứ tự tắt mềm sai: {log}")
        if len(log) == 2:
            ck.hard(log[1][1] == before_c + 1 and log[1][2] == ["f4-s1", "f4-s2"],
                    f"F4c lúc stop_running album phải thành 1 đơn vị 2 ảnh; có đơn vị {log[1][1]}-{before_c}, ảnh {log[1][2]}")
        _reborn(r, r.uid, clear_albums=True)
        with patch.object(feat_intake, "MEDIA_GROUP_WINDOW", 0.6):
            _album_send(r, ["f4-s3", "f4-s4"], "f4-mg-soft", None)
            r.bot.advance(3)
            r.bot.drain()
        mine = sorted(p for p in _all_photos(r) if p.startswith("f4-s"))
        ck.qs("F4c đơn vị mới sau tắt mềm + 2 ảnh tới sau", _units(r) - before_c)
        ck.hard(mine == ["f4-s1", "f4-s2", "f4-s3", "f4-s4"], f"F4c mất ảnh: có {mine}")
    ck.hard(not r.bg_errors, f"F4 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
    return ck.finish("F4", ["F4a crash giữa album", "F4b bản ghi 25 giờ", "F4c tắt mềm"], sim, r.start)


# ------------------------------------------------------------------ F5
def F5(sim):
    """F5  Khởi động lại khi thẻ chưa bấm / đang chờ giá / đang sửa giá / câu hỏi trùng."""
    r = _rig(sim, 880605)
    ck = r.ck
    with r.bot.session():
        r.watch_loop()
        # a) thẻ chưa bấm: sau khởi lại, bài thứ hai làm thẻ cũ được gửi lại đúng 1 lần
        first = _first_card(r, POST_F, "f5-a1")
        ck.hard(first is not None, "F5a tiền điều kiện: forward POST_F phải có thẻ đang xác nhận")
        orig_cards = _card_buttons(r, first)
        ck.hard(len(orig_cards) >= 1, "F5a tiền điều kiện: thẻ gốc phải có nút cfm:save")
        _reborn(r, r.uid, clear_albums=False)
        mark = len(r.bot.outbox)
        _forward_one(r, POST_F2, "f5-a2")
        again = _card_buttons(r, first, mark)
        ck.hard(len(again) == 1, f"F5a thẻ cũ phải được gửi lại đúng 1 lần; có {len(again)}")
        ck.hard(bool(again) and bool(orig_cards) and again[0] == orig_cards[-1], f"F5a thẻ gửi lại khác bộ nút gốc: {again[:1]} vs {orig_cards[-1:]}")
        ck.hard(any("/huy" in t for t in r.texts(mark)), "F5a thiếu câu nhắc /huy")
        ck.hard(len(r.bot.ctx(r.uid).user_data.get("confirming_queue") or []) == 1, "F5a hàng chờ phải dài 1")
        queued = ((r.bot.ctx(r.uid).user_data.get("confirming_queue") or [{}])[0]).get("listing_id")
        r.bot.tap(r.uid, f"cfm:save:{first}")
        r.bot.drain()
        ud = r.bot.ctx(r.uid).user_data
        ck.hard(_row(first).get("status") != "draft", f"F5a bấm nút thẻ gửi lại phải lưu căn; trạng thái {_row(first).get('status')!r}")
        ck.hard((ud.get("confirming") or {}).get("listing_id") == queued and not ud.get("confirming_queue"),
                f"F5a sau khi lưu, thẻ bài hai phải thành confirming, hàng chờ rỗng: {ud.get('confirming')} / {ud.get('confirming_queue')}")
        ck.hard(len(r.ls()) == 2, f"F5a tổng căn của MG phải 2; có {len(r.ls())}")
        r.bot.tap(r.uid, f"cfm:save:{first}")
        r.bot.drain()
        ck.hard(len(r.ls()) == 2, f"F5a bấm lại nút cũ không được thêm căn; có {len(r.ls())}")
        r.bot.tap(r.uid, f"cfm:save:{queued}")
        r.bot.drain()
        # b) đang chờ giá: bài không giá, bấm lưu, khởi lại, gõ 12tr
        n_before = len(r.ls())
        _forward_one(r, _noprice(2), "f5-b1")
        r.save()
        r.bot.drain()
        aw = r.bot.ctx(r.uid).user_data.get("awaiting") or {}
        ck.hard(aw.get("field") == "price_vnd", f"F5b tiền điều kiện: awaiting.field phải là price_vnd; có {aw}")
        lid_b = aw.get("listing_id")
        _reborn(r, r.uid, clear_albums=False)
        r.bot.text(r.uid, "12tr")
        r.bot.drain()
        ck.hard(lid_b is not None and _price_of(lid_b) == 12_000_000, f"F5b giá căn sau khởi lại + '12tr' phải 12.000.000; có {_price_of(lid_b) if lid_b else None}")
        ck.hard(len(r.ls()) == n_before + 1, f"F5b không được thêm căn ngoài căn đang hỏi giá; trước {n_before}, sau {len(r.ls())}")
        ck.hard((r.bot.ctx(r.uid).user_data.get("awaiting") or {}).get("field") != "price_vnd", "F5b awaiting vẫn trỏ price_vnd sau khi nhận giá")
        # c) đang sửa giá: editing không được giữ theo thiết kế; chỉ ghi hiện trạng
        lid_c = _fresh_listing(r, 9_000_000)
        editing = _open_price_edit(r, lid_c)
        ck.hard(editing.get("field") == "price_vnd", f"F5c tiền điều kiện: bước sửa giá phải mở; có {editing}")
        _reborn(r, r.uid, clear_albums=False)
        n_c, mark_c = _units(r), len(r.bot.outbox)
        r.bot.text(r.uid, "12tr")
        r.bot.drain()
        ck.qs("F5c giá sau khởi lại + '12tr' (không giữ editing)", _price_of(lid_c))
        ck.qs("F5c trả lời của bot", [t[:60] for t in r.texts(mark_c)][-2:])
        ck.hard(_units(r) == n_c, f"F5c chữ '12tr' không được tạo căn/bài giữ mới; đơn vị {n_c} -> {_units(r)}; bot nói {r.texts(mark_c)}; bài giữ {[d.get('raw_text') for d in r.drafts()][-1:]}")
        ck.soft(len(r.texts(mark_c)) >= 1, "F5c bot im lặng với '12tr' sau khởi lại khi đang sửa giá")
        # d) câu hỏi trùng: forward lại đúng bài đã lưu, khởi lại, bấm nút trên tin cũ
        _forward_one(r, POST_F, "f5-d1")
        n_d, mark_d = len(r.ls()), len(r.bot.outbox)
        _forward_one(r, POST_F, "f5-d2")
        labels = [b.text for it in r.bot.outbox[mark_d:] for row in getattr(it.get("markup"), "inline_keyboard", None) or [] for b in row]
        ck.hard(any("Vẫn tạo tin mới" in t for t in labels), f"F5d tiền điều kiện: forward lại phải hỏi trùng; nút={labels}")
        _reborn(r, r.uid, clear_albums=False)
        ck.hard(r.tap_like("Vẫn tạo tin mới"), "F5d không bấm được nút 'Vẫn tạo tin mới' trên tin cũ sau khởi lại")
        r.bot.drain()
        r.save()
        r.bot.drain()
        ck.hard(len(r.ls()) == n_d + 1, f"F5d sau khi bấm Vẫn tạo phải thêm đúng 1 căn mới; trước {n_d}, sau {len(r.ls())}")
    ck.hard(not r.bg_errors, f"F5 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
    return ck.finish("F5", ["F5a thẻ chưa bấm", "F5b chờ giá", "F5c sửa giá", "F5d câu hỏi trùng"], sim, r.start)


# ------------------------------------------------------------------ F6
def F6(sim):
    """F6  Dán bài mới lúc đang hỏi giá / đang sửa giá, qua on_text thật."""
    import db.listing_rules as listing_rules
    r = _rig(sim, 880606)
    ck = r.ck
    NEWPOST = "vừa dán bài mới"
    with r.bot.session():
        r.watch_loop()
        ck.hard(listing_rules.post_is_full_post(POST_NEW) is True, "F6 tiền điều kiện: POST_NEW phải là bài đầy đủ")
        # a) đang hỏi giá ở bước nhập
        _forward_one(r, _noprice(3), "f6-a1")
        r.save()
        r.bot.drain()
        aw = r.bot.ctx(r.uid).user_data.get("awaiting") or {}
        ck.hard(aw.get("field") == "price_vnd", f"F6a tiền điều kiện: awaiting.field phải là price_vnd; có {aw}")
        lid_a = aw.get("listing_id")
        n_a, mark = _units(r), len(r.bot.outbox)
        r.bot.text(r.uid, POST_NEW)
        r.bot.flush_buffers(r.uid)
        r.bot.drain()
        # PENDSKIP (Khanh 04/12): câu "tạm gác bước nhập giá" đã bỏ; câu hỏi giá nằm trong sổ pending_asks, hỏi lại sau thẻ
        ck.hard(not r.said("tạm gác bước nhập giá", mark), f"F6a còn câu 'tạm gác bước nhập giá'; actual={r.texts(mark)}")
        ck.hard(lid_a is not None and _price_of(lid_a) is None, f"F6a giá căn đang hỏi phải còn None; có {_price_of(lid_a) if lid_a else None}")
        ck.hard((r.bot.ctx(r.uid).user_data.get("awaiting") or {}).get("field") != "price_vnd", "F6a awaiting vẫn trỏ price_vnd")
        ck.hard(_units(r) == n_a + 1, f"F6a đơn vị phải tăng đúng 1; {n_a} -> {_units(r)}")
        newest = [x for x in (r.ls() + r.drafts()) if x.get("id") != lid_a and "20 milion" in (x.get("raw_text") or "")]
        ck.hard(len(newest) >= 1, "F6a đơn vị mới phải mang chữ của POST_NEW")
        # b) đang sửa giá
        lid_b = _fresh_listing(r, 9_000_000)
        editing = _open_price_edit(r, lid_b)
        ck.hard(editing.get("field") == "price_vnd", f"F6b tiền điều kiện: bước sửa giá phải mở; có {editing}")
        n_b, mark_b = _units(r), len(r.bot.outbox)
        r.bot.text(r.uid, POST_NEW)
        r.bot.flush_buffers(r.uid)
        r.bot.drain()
        ck.hard(r.said(NEWPOST, mark_b), f"F6b thiếu câu 'vừa dán bài mới'; actual={r.texts(mark_b)[-2:]}")
        ck.hard(_price_of(lid_b) == 9_000_000, f"F6b giá căn đang sửa phải còn 9.000.000; có {_price_of(lid_b)}")
        ck.hard(not r.bot.ctx(r.uid).user_data.get("editing"), "F6b editing vẫn còn")
        ck.hard(_units(r) == n_b + 1, f"F6b đơn vị phải tăng đúng 1; {n_b} -> {_units(r)}")
        # c) canh: câu giá ngắn vẫn là giá
        lid_c = _fresh_listing(r, 9_000_000)
        _open_price_edit(r, lid_c)
        mark_c = len(r.bot.outbox)
        r.bot.text(r.uid, "12 triệu/tháng")
        r.bot.drain()
        ck.hard(_price_of(lid_c) == 12_000_000, f"F6c sửa giá '12 triệu/tháng' phải ra 12.000.000; có {_price_of(lid_c)}")
        ck.hard(not r.said(NEWPOST, mark_c), "F6c câu giá ngắn bị coi là bài mới (sửa giá)")
        _forward_one(r, _noprice(4), "f6-c1")
        r.save()
        r.bot.drain()
        aw_c = r.bot.ctx(r.uid).user_data.get("awaiting") or {}
        ck.hard(aw_c.get("field") == "price_vnd", f"F6c tiền điều kiện: bước nhập giá phải mở; có {aw_c}")
        lid_c2 = aw_c.get("listing_id")
        mark_c2 = len(r.bot.outbox)
        r.bot.text(r.uid, "12 triệu/tháng")
        r.bot.drain()
        ck.hard(lid_c2 is not None and _price_of(lid_c2) == 12_000_000, f"F6c nhập giá '12 triệu/tháng' phải ra 12.000.000; có {_price_of(lid_c2) if lid_c2 else None}")
        ck.hard(not r.said(NEWPOST, mark_c2), "F6c câu giá ngắn bị coi là bài mới (nhập giá)")
        _forward_one(r, _noprice(5), "f6-c2")
        r.save()
        r.bot.drain()
        aw_d = r.bot.ctx(r.uid).user_data.get("awaiting") or {}
        lid_d = aw_d.get("listing_id")
        ck.hard(aw_d.get("field") == "price_vnd", f"F6c tiền điều kiện: bước nhập giá (lần 2) phải mở; có {aw_d}")
        r.bot.text(r.uid, "giá 12tr cọc 1 tháng")
        r.bot.drain()
        ck.hard(lid_d is not None and _price_of(lid_d) is None, f"F6c 'giá 12tr cọc 1 tháng' ở bước nhập không được ghi giá; có {_price_of(lid_d) if lid_d else None}")
        ck.hard((r.bot.ctx(r.uid).user_data.get("awaiting") or {}).get("field") == "price_vnd", "F6c câu hỏi giá phải còn mở sau câu nhập mơ hồ")
    ck.hard(not r.bg_errors, f"F6 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
    return ck.finish("F6", ["F6a hỏi giá + bài mới", "F6b sửa giá + bài mới", "F6c giá ngắn vẫn là giá"], sim, r.start)


# ------------------------------------------------------------------ F2
def F2(sim):
    """F2  Chuỗi trọn qua cửa WEB, khách tiếng Việt (đối xứng F1): cùng đầu vào thì cùng kết quả DB;
    khách tạo từ web, gửi bằng POST /api/share, chốt giờ bằng POST /confirm {time}, deal bằng POST /api/deals."""
    old_fee = os.environ.get("TRUENEST_FEE_ENABLED")
    _fee_on()
    try:
        with Env(sim) as e:
            r = Rig(sim, sim.seed["broker_id"])
            ck, uid = r.ck, r.uid
            clear_seed(sim)
            district = sim.seed["district"]
            with r.bot.session():
                r.watch_loop()
                l1 = _stock_l1(r, "f2")
                row1 = db.get_listing(l1) if l1 else {}
                ph = (row1 or {}).get("photos") or []
                ck.hard(l1 is not None and row1.get("status") == "submitted"
                        and (row1.get("parsed") or {}).get("price_vnd") == F_PRICE
                        and len([x for x in ph if x.get("web_url")]) == 3,
                        f"F2 tiền điều kiện: căn forward 10tr đang đăng, 3 ảnh có web_url; có {l1} {(row1 or {}).get('status')} ảnh={len(ph)}")
            l2 = mk(sim, building_name="SIM-F-L2", price_vnd=F_PRICE, bedrooms=2.0, pet_policy="allowed",
                    available_from="2027-01-15", photos=4)
            snap0 = e.snap()
            cid, st_c, made = _client_by_web(e, REQ_VI.format(d=district))
            cl = db.get_client(cid) if cid else {}
            ck.hard(cid is not None and cl.get("language") == "vi" and cl.get("bedrooms") == 2
                    and str(cl.get("move_in_date")) == "2026-12-01" and cl.get("lease_months") == 12,
                    f"F2 tiền điều kiện: khách Lan tạo từ web ({st_c} {str(made)[:300]}): lang={cl.get('language')} bed={cl.get('bedrooms')} move={cl.get('move_in_date')} lease={cl.get('lease_months')}")
            if not (l1 and cid):
                return ck.finish("F2", ["tiền điều kiện"], sim, r.start)
            # 1. gợi ý: web có L1 trước L2; bot cho khách tạo từ web cùng thứ tự
            st, _, mbody = e.api("GET", f"/api/client/{cid}/matches")
            items = (mbody.get("items") if isinstance(mbody, dict) else None) or []
            web_ids = [x["id"] for x in items]
            ck.hard(st == 200 and l1 in web_ids and l2 in web_ids and web_ids.index(l1) < web_ids.index(l2),
                    f"F2 web gợi ý phải có L1 trước L2: {st} {web_ids}")
            r.bot.tap(uid, f"client:match:{cid}")
            card = r.bot.texts()[-1]
            title = {x["id"]: str(x.get("title") or "") for x in items}
            ck.qs("tiêu đề web L1/L2", (title.get(l1), title.get(l2)))
            ck.hard("SIM-F-L2" in card and "10tr" in card
                    and card.index("10tr") < card.index("SIM-F-L2"),
                    f"F2 bot cho khách tạo từ web phải xếp L1 (dòng 10tr không tên) trước L2: {card[:300]!r}")
            # 3-4. gửi bằng web
            before_sent = _sent_ids(cid)
            st, _, sh = e.api("POST", "/api/share", {"listing_ids": [l1], "client_id": cid})
            sh = sh if isinstance(sh, dict) else {}
            msg = sh.get("message") or ""
            tok = TOKEN_RE.search(msg)
            page = db.share.get_share_page(tok.group(1), bump_view=False) if tok else None
            after_sent = _sent_ids(cid)
            ck.hard(st == 200 and "Chào" in msg and "10tr" in msg and tok is not None and page is not None
                    and list(page["listing_ids"]) == [l1] and page.get("client_id") == cid
                    and len(after_sent) == len(before_sent) + 1 and after_sent[-1] == l1,
                    f"F2 POST /api/share: {st} lời chào={'Chào' in msg} giá={'10tr' in msg} link={bool(tok)} sent {before_sent}->{after_sent}")
            if not page:
                return ck.finish("F2", ["gửi"], sim, r.start)
            token = tok.group(1)
            # 5. trang công khai
            st, _, raw = e.pub("GET", f"/s/{token}")
            imgs = _r._gallery_imgs(raw)
            urls = {x["web_url"] for x in db.get_listing(l1)["photos"] if x.get("web_url")}
            got = {_r._src(i) for i in imgs}
            ck.hard(st == 200 and "10 triệu" in visible(raw)
                    and f'href="tel:{_r.PHONE_MG}"' in raw and len(imgs) == 3
                    and all(any(u in g for g in got) for u in urls),
                    f"F2 trang /s/: {st} ảnh={len(imgs)} tel={('tel:' + _r.PHONE_MG) in raw}")
            # 6. đặt buổi chiều
            snap_b = e.snap()
            st, body = _band_booking(e, token, l1, "SIM-RENTER-F2")
            snap_a = e.snap()
            vw = e.added(snap_b, snap_a, "viewings")
            v = vw[0] if len(vw) == 1 else {}
            ck.hard(st == 200 and isinstance(body, dict) and body.get("ok") is True
                    and str(body.get("viewing_id", "")).startswith("vw:") and len(vw) == 1
                    and len(e.added(snap_b, snap_a, "clients")) == 0 and v.get("status") == "pending"
                    and v.get("client_id") == cid and json.loads(v.get("listing_ids") or "[]") == [l1]
                    and v.get("preferred_band") == "afternoon"
                    and v.get("scheduled_at") == _r.epoch_vn(2026, 10, 27, 13, 0)
                    and [o["ntype"] for o in e.added(snap_b, snap_a, "outbox_notifications")] == ["booking_created"],
                    f"F2 /book: {st} {body}; viewings +{len(vw)} {v.get('status')} {v.get('preferred_band')} at={v.get('scheduled_at')}")
            # 7. tin báo
            _, msgs = e.drain()
            mine = [m for m in msgs if m["chat_id"] == uid and "Khách vừa đặt lịch xem" in (m.get("text") or "")]
            vid = v.get("id", "")
            data = _notice_data(mine[0]) if mine else []
            ck.hard(len(mine) == 1 and "SIM-RENTER-F2" in mine[0]["text"] and "27/10" in mine[0]["text"]
                    and "chiều" in mine[0]["text"]
                    and [d for d in data if d.startswith("vw:cfh:")] == [f"vw:cfh:{h}:{vid}" for h in ("13", "14", "15", "16")],
                    f"F2 tin báo: {len(mine)} tin; nút={data}")
            # 8. web chốt giờ: thiếu giờ bị từ chối, giờ ngoài buổi bị từ chối, giờ trong buổi chốt được
            sim.clock.advance(minutes=1)
            s_none, _, j_none = e.api("POST", f"/api/viewing/{vid}/confirm", {})
            s_out, _, j_out = e.api("POST", f"/api/viewing/{vid}/confirm", {"time": "10:00"})
            still = e.rows("SELECT status FROM viewings WHERE id=?", (vid,))[0]["status"]
            ck.hard(s_none >= 400 and s_out >= 400 and still == "pending",
                    f"F2 xác nhận thiếu giờ ({s_none}) hoặc giờ ngoài buổi ({s_out}) phải bị từ chối và lịch còn chờ: {j_none} {j_out} {still}")
            s_ok, _, j_ok = e.api("POST", f"/api/viewing/{vid}/confirm", {"time": "14:00"})
            row = e.rows("SELECT status, scheduled_at FROM viewings WHERE id=?", (vid,))
            ck.hard(s_ok == 200 and row[0]["status"] == "scheduled" and row[0]["scheduled_at"] == _r.epoch_vn(2026, 10, 27, 14, 0),
                    f"F2 chốt 14:00 qua web: {s_ok} {j_ok} {row}")
            # 9. deal qua web
            s_d, _, jd = e.api("POST", "/api/deals", {"client_id": cid, "listing_id": l1, "commission_amount": 12_000_000})
            jd = jd if isinstance(jd, dict) else {}
            deals = e.rows("SELECT * FROM deals")
            d = deals[0] if len(deals) == 1 else {}
            ck.hard(s_d == 201 and len(deals) == 1 and d.get("commission_vnd") == 12_000_000 and d.get("fee_vnd") == 0
                    and d.get("fee_reason") == "own_client" and not (jd.get("fee") or {}).get("platform_fee_vnd")
                    and db.get_listing(l1)["status"] == "rented"
                    and e.rows("SELECT status FROM clients WHERE id=?", (cid,))[0]["status"] == "rented",
                    f"F2 deal: {s_d} +{len(deals)} phí={d.get('fee_vnd')}/{d.get('fee_reason')} {jd.get('fee')}")
            # 10. căn đã thuê rời danh sách gửi
            k1 = sim.seed["clients"]["K1"]
            st, _, after_opts = e.api("GET", "/api/send/listings")
            ids_web = [x["id"] for x in (after_opts.get("items") if isinstance(after_opts, dict) else []) or []]
            n = len(r.bot.outbox)
            r.bot.tap(uid, f"send2client:start:{k1}")
            toggles = [d_ for m in r.bot.outbox[n:] for d_ in _notice_data(m) if d_.startswith("send2client:toggle:")]
            ck.hard(st == 200 and l1 not in ids_web and l2 in ids_web
                    and f"send2client:toggle:{l1}" not in toggles and f"send2client:toggle:{l2}" in toggles,
                    f"F2 sau thuê: web {ids_web}, bot {toggles}")
            # bảng hình dạng (viết cứng, cùng F1); khách Lan do web tạo nên clients +1 so với lúc chưa có khách
            snap_z = e.snap()
            shape = {t: len(snap_z[t]) - len(snap0[t]) for t in ("share_pages", "share_bookings", "viewings", "deals", "clients", "tg_listings")}
            ck.hard(shape == {"share_pages": 1, "share_bookings": 1, "viewings": 1, "deals": 1, "clients": 1, "tg_listings": 0}
                    and len(_sent_ids(cid)) == 1,
                    f"F2 hình dạng DB sau chuỗi (từ lúc dựng căn): {shape}")
            ck.hard(not r.bg_errors, f"F2 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
        return ck.finish("F2", ["khách web", "gợi ý bot=web", "share web", "/s/", "đặt buổi", "chốt giờ web", "deal web", "rời danh sách"], sim, r.start)
    finally:
        _fee_off(old_fee)


# ------------------------------------------------------------------ F3
def _picker_state(r, cid, tap):
    """Mở/đổi màn chọn gửi của bot bằng một chạm, rồi lật hết trang; trả (id theo thứ tự, id đang tick, nhãn nút công tắc)."""
    r.bot.tap(r.uid, tap)
    ids, ticked, switch = [], set(), ""
    for _ in range(10):
        msg = r.bot.outbox[-1]
        nxt = None
        for row in getattr(msg.get("markup"), "inline_keyboard", None) or []:
            for b in row:
                data = b.callback_data or ""
                if data.startswith("send2client:toggle:"):
                    lid = data.split("toggle:", 1)[1]
                    ids.append(lid)
                    if b.text.startswith("✅"):
                        ticked.add(lid)
                elif ":s0" in data or ":s1" in data:
                    switch = b.text
                elif b.text.startswith("➡️"):
                    nxt = data
        if not nxt:
            break
        r.bot.tap(r.uid, nxt)
    return ids, ticked, switch


def F3(sim):
    """F3  Khách tiếng Anh + căn đã thuê + căn cũ (OLDDEFAULT): căn >60 ngày ẩn mặc định ở màn chọn gửi, Gợi ý tin
    và số "N căn hợp", công tắc hiện cả căn cũ, bot = web; căn đã thuê không bao giờ gửi được; trang /s/ và
    lỗi đặt lịch bằng tiếng Anh, tin báo môi giới vẫn tiếng Việt; mọi căn cũ thì báo trạng thái all_stale."""
    with Env(sim) as e:
        r = Rig(sim, sim.seed["broker_id"])
        ck, uid = r.ck, r.uid
        clear_seed(sim)
        district = sim.seed["district"]
        with r.bot.session():
            r.watch_loop()
            l1 = _stock_l1(r, "f3")
            lr = mk(sim, building_name="SIM-F-LR", photos=3)
            ls = mk(sim, building_name="SIM-F-LS", photos=3)
            lt = mk(sim, building_name="SIM-F-LT", photos=3)
            old = time.time() - 61 * 86400
            with closing(sqlite3.connect(sim.db_path)) as conn, conn:
                conn.execute("UPDATE tg_listings SET status='rented' WHERE id=?", (lr,))
                conn.execute("UPDATE tg_listings SET confirmed_at=? WHERE id=?", (old, ls))
            cid = _client_by_bot(r, REQ_EN.format(d=unaccent(district)))
            cl = db.get_client(cid) if cid else {}
            ck.hard(l1 is not None and cid is not None and cl.get("language") == "en" and cl.get("bedrooms") == 2
                    and cl.get("district") == district
                    and db.get_listing(lr)["status"] == "rented" and db.get_listing(lt)["status"] == "submitted"
                    and db.get_listing(ls)["status"] == "submitted",
                    f"F3 tiền điều kiện: L1={l1} khách en: lang={cl.get('language')} bed={cl.get('bedrooms')} quận={cl.get('district')}; Lr={db.get_listing(lr)['status']}")
        if not (l1 and cid):
            return ck.finish("F3", ["tiền điều kiện"], sim, r.start)
        fresh = {l1, lt}
        # 1. web: mặc định = ẩn căn cũ; bật công tắc thì thêm Ls (đánh dấu cũ), không bao giờ có Lr
        def web_list(query):
            st, _, body = e.api("GET", "/api/send/listings" + query)
            body = body if isinstance(body, dict) else {}
            return st, body, {x["id"]: x for x in body.get("items") or []}
        st0, b0, by0 = web_list(f"?client_id={cid}&include_stale=0")
        st_d, b_d, by_d = web_list(f"?client_id={cid}")
        st1, b1, by1 = web_list(f"?client_id={cid}&include_stale=1")
        ck.hard(st0 == 200 and set(by0) == fresh and st_d == 200 and set(by_d) == fresh and b0.get("stale_count") == 1,
                f"F3 web ẩn căn cũ (và mặc định cũng ẩn): include_stale=0 {sorted(by0)}, mặc định {sorted(by_d)}, stale_count={b0.get('stale_count')}; cần {sorted(fresh)}")
        ck.hard(st1 == 200 and set(by1) == fresh | {ls} and by1.get(ls, {}).get("stale") is True and lr not in by1
                and b1.get("stale_count") == 1,
                f"F3 web include_stale=1 phải thêm Ls (stale) và không có Lr: {sorted(by1)} stale_ls={by1.get(ls, {}).get('stale')}")
        # 2. bot: bật/tắt công tắc, cùng tập với web, tick giữ nguyên
        n = len(r.bot.outbox)
        ids_d, tick_d, sw_d = _picker_state(r, cid, f"send2client:start:{cid}")
        r.bot.tap(uid, f"send2client:toggle:{l1}")
        ids_t, tick_t, _ = _picker_state(r, cid, f"send2client:page:{cid}:0")
        ids_on, tick_on, sw_on = _picker_state(r, cid, f"send2client:page:{cid}:s1")
        ids_off, tick_off, sw_off = _picker_state(r, cid, f"send2client:page:{cid}:s0")
        ck.hard(set(ids_d) == fresh and "(1)" in sw_d, f"F3 bot mở mặc định phải ẩn căn cũ và có nút 'Hiện cả căn cũ (1)': {ids_d} nút={sw_d!r}")
        ck.hard(set(ids_on) == fresh | {ls} and lr not in ids_on and "Ẩn" in sw_on,
                f"F3 bot bật công tắc phải ra cùng tập web include_stale=1: {ids_on} nút={sw_on!r}")
        ck.hard(set(ids_off) == fresh and set(ids_off) == set(by0), f"F3 bot tắt công tắc phải về tập web include_stale=0: {ids_off} vs {sorted(by0)}")
        ck.hard(l1 in tick_on and l1 in tick_off, f"F3 tick của L1 phải giữ qua công tắc: bật {tick_on}, tắt {tick_off}")
        # 3. "N căn hợp" và Gợi ý tin đếm danh sách mặc định
        r.bot.tap(uid, "openclients:0")
        open_text = r.bot.texts()[-1]
        st_t, _, today = e.api("GET", "/api/today")
        mine = [x for x in (today.get("open_clients") if isinstance(today, dict) else []) or [] if x["id"] == cid]
        ck.hard(st_t == 200 and len(mine) == 1 and mine[0].get("match_count") == 2 and b0.get("matched_count") == 2
                and "2 căn hợp" in open_text and b1.get("matched_count") == 3,
                f"F3 'N căn hợp' phải đếm danh sách mặc định (2): web today={[x.get('match_count') for x in mine]}, send={b0.get('matched_count')}, bật cũ={b1.get('matched_count')}, bot={open_text[:120]!r}")
        st_m, _, m0 = e.api("GET", f"/api/client/{cid}/matches")
        st_m1, _, m1 = e.api("GET", f"/api/client/{cid}/matches?include_stale=1")
        ids_m0 = [x["id"] for x in (m0.get("items") if isinstance(m0, dict) else []) or []]
        ids_m1 = [x["id"] for x in (m1.get("items") if isinstance(m1, dict) else []) or []]
        r.bot.tap(uid, f"client:match:{cid}")
        card0 = r.bot.texts()[-1]
        r.bot.tap(uid, f"client:match:{cid}:old")
        card1 = r.bot.texts()[-1]
        ck.hard(set(ids_m0) == fresh and set(ids_m1) == fresh | {ls} and "SIM-F-LS" not in card0 and "SIM-F-LT" in card0
                and "SIM-F-LS" in card1 and "SIM-F-LR" not in card0 + card1,
                f"F3 Gợi ý tin bot = web: web mặc định {ids_m0}, bật cũ {ids_m1}; bot mặc định có Ls={'SIM-F-LS' in card0}, bot bật cũ có Ls={'SIM-F-LS' in card1}")
        # 4. soạn bằng tiếng Anh cho khách en, không hỏi ngôn ngữ
        r.bot.tap(uid, f"send2client:start:{cid}")
        r.bot.tap(uid, f"send2client:toggle:{l1}")
        n = len(r.bot.outbox)
        r.bot.tap(uid, "send2client:done")
        asked = any("Chọn ngôn ngữ" in t for t in r.texts(n))
        composed = r.bot.texts()[-1]
        r.bot.tap(uid, "send2client:sent")
        tok = TOKEN_RE.search(composed)
        page = db.share.get_share_page(tok.group(1), bump_view=False) if tok else None
        ck.hard(not asked and "Hi " in composed and "Which one" in composed and "Chào" not in composed
                and page is not None and page.get("lang") == "en" and list(page["listing_ids"]) == [l1],
                f"F3 soạn cho khách en: hỏi ngôn ngữ={asked}, Hi={'Hi ' in composed}, Which one={'Which one' in composed}, lang trang={page and page.get('lang')}")
        if not page:
            return ck.finish("F3", ["gửi en"], sim, r.start)
        token = tok.group(1)
        # 5. trang /s/ tiếng Anh
        st, _, raw = e.pub("GET", f"/s/{token}")
        txt = visible(raw)
        ck.qs("trang en", txt[:160])
        html_en = '<html lang="en"' in raw
        ck.hard(st == 200 and html_en and "10M ₫" in txt and "/ month" in txt and "Book a viewing" in txt
                and f'href="tel:{_r.PHONE_MG}"' in raw and "Hai Chau" in txt and "Hải Châu" not in txt,
                f"F3 trang /s/ en: {st} lang={html_en} giá={'10M ₫' in txt} month={'/ month' in txt} đặt={'Book a viewing' in txt} quận không dấu={'Hai Chau' in txt}")
        # 6. đặt lịch: SĐT sai bị từ chối bằng tiếng Anh, SĐT đúng được; tin báo môi giới vẫn tiếng Việt
        snap_b = e.snap()
        st_bad, bad = _band_booking(e, token, l1, "SIM-RENTER-F3", lang="en", phone="12")
        snap_m = e.snap()
        st_ok, ok = _band_booking(e, token, l1, "SIM-RENTER-F3", lang="en")
        snap_a = e.snap()
        ck.qs("lỗi SĐT en", bad)
        bad_txt = json.dumps(bad, ensure_ascii=False)
        ck.hard(st_bad == 400 and isinstance(bad, dict) and bad.get("error") == "invalid_phone"
                and not re.search(r"[À-ỹ]", str(bad.get("message"))) and bad.get("message") and len(e.added(snap_b, snap_m, "viewings")) == 0,
                f"F3 SĐT sai phải 400 invalid_phone, chữ lỗi tiếng Anh, không tạo lịch: {st_bad} {bad}")
        vw = e.added(snap_m, snap_a, "viewings")
        ck.hard(st_ok == 200 and isinstance(ok, dict) and ok.get("ok") is True and len(vw) == 1
                and vw[0].get("preferred_band") == "afternoon" and vw[0].get("client_id") == cid,
                f"F3 SĐT đúng phải đặt được: {st_ok} {ok}; viewings +{len(vw)}")
        _, msgs = e.drain()
        got = [m for m in msgs if m["chat_id"] == uid and "SIM-RENTER-F3" in (m.get("text") or "")]
        ck.hard(len(got) == 1 and "Khách vừa đặt lịch xem" in got[0]["text"] and "chiều" in got[0]["text"],
                f"F3 tin báo môi giới phải tiếng Việt: {[(m.get('text') or '')[:60] for m in got]}")
        # 7. mọi căn hợp đều cũ: trạng thái all_stale + nút công tắc, bot = web; đã thuê vẫn không lọt
        with closing(sqlite3.connect(sim.db_path)) as conn, conn:
            conn.execute("UPDATE tg_listings SET status='deleted' WHERE id IN (?, ?)", (l1, lt))
        st_a, b_a, by_a = web_list(f"?client_id={cid}")
        st_a1, b_a1, by_a1 = web_list(f"?client_id={cid}&include_stale=1")
        n = len(r.bot.outbox)
        r.bot.tap(uid, f"send2client:start:{cid}")
        first = r.bot.outbox[-1]
        sw = [b for row in getattr(first.get("markup"), "inline_keyboard", None) or [] for b in row if ":s1" in (b.callback_data or "")]
        ids_all, _, _ = _picker_state(r, cid, f"send2client:page:{cid}:s1")
        ck.hard(st_a == 200 and not by_a and b_a.get("empty_state") == "all_stale" and b_a.get("stale_count") == 1
                and set(by_a1) == {ls} and bool(sw) and "SIM-F-LS" not in (first.get("text") or "")
                and ids_all == [ls],
                f"F3 mọi căn cũ: web mặc định {sorted(by_a)} empty_state={b_a.get('empty_state')}; bật cũ {sorted(by_a1)}; bot có nút công tắc={bool(sw)}, bật cũ -> {ids_all}")
        ck.hard(not r.bg_errors, f"F3 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
    return ck.finish("F3", ["web ẩn/hiện căn cũ", "bot công tắc", "N căn hợp + Gợi ý tin", "soạn en", "/s/ en", "đặt lịch en", "all_stale"], sim, r.start)



# ------------------------------------------------------------------ F7
def F7(sim):
    """F7  Xếp mềm MATCHCODE (mục 47): khách nuôi mèo, dọn 1/12, thuê 12 tháng, 3 căn cùng giá/phòng/ảnh chỉ khác
    chính sách thú cưng và ngày trống (A cấm thú cưng, B hợp hết, C trống từ 15/1 lệch ngày dọn): thứ tự B, C, A
    và câu "vì sao hợp" (dòng Khớp, cảnh báo thú cưng) giống nhau giữa bot (client:match) và GET /api/client/:id/matches."""
    with Env(sim) as e:
        clear_seed(sim)
        r = Rig(sim, sim.seed["broker_id"])
        ck, uid = r.ck, r.uid
        district = sim.seed["district"]
        names = {"A": "SIM-F7-A", "B": "SIM-F7-B", "C": "SIM-F7-C"}
        with r.bot.session():
            r.watch_loop()
            ids = {"A": mk(sim, building_name=names["A"], pet_policy="not_allowed", available_from="2026-10-01",
                           min_lease_months=6, photos=4),
                   "B": mk(sim, building_name=names["B"], pet_policy="allowed", available_from="2026-10-01",
                           min_lease_months=6, photos=4),
                   "C": mk(sim, building_name=names["C"], pet_policy="allowed", available_from="2027-01-15",
                           min_lease_months=6, photos=4)}
            cid = _client_by_bot(r, REQ_VI.format(d=district))
            cl = db.get_client(cid) if cid else {}
            ck.hard(cid is not None and "mèo" in str(cl.get("pets")) and str(cl.get("move_in_date")) == "2026-12-01"
                    and cl.get("lease_months") == 12,
                    f"F7 tiền điều kiện: khách nuôi mèo, dọn 1/12, thuê 12 tháng: {cl.get('pets')} {cl.get('move_in_date')} {cl.get('lease_months')}")
            if not cid:
                return ck.finish("F7", ["tiền điều kiện"], sim, r.start)
            r.bot.tap(uid, f"client:match:{cid}")
            card = r.bot.texts()[-1]
        st, _, body = e.api("GET", f"/api/client/{cid}/matches")
        items = (body.get("items") if isinstance(body, dict) else None) or []
        web = {x["id"]: x for x in items}
        web_order = [x["id"] for x in items]
        want = [ids["B"], ids["C"], ids["A"]]
        ck.hard(st == 200 and web_order == want, f"F7 web phải xếp B (hợp hết), C (lệch ngày), A (cấm thú cưng): {st} {[x.get('title') for x in items]}")
        bot_order = sorted(ids, key=lambda k: card.find(names[k]) if names[k] in card else 10**9)
        ck.hard(all(names[k] in card for k in ids) and "".join(bot_order) == "BCA",
                f"F7 bot phải xếp cùng thứ tự B, C, A: vị trí={ {k: card.find(names[k]) for k in ids} }")
        # cái gì làm nên thứ tự: tiêu chí mềm khớp đúng theo từng căn, giống nhau hai cửa
        fit = {k: sorted(web.get(ids[k], {}).get("fit_matched") or []) for k in ids}
        ck.hard(fit == {"A": ["lease", "move_in"], "B": ["lease", "move_in"], "C": ["lease"]},
                f"F7 web fit_matched: B hợp ngày dọn + thời hạn, C chỉ thời hạn (trống 15/1 sau 1/12): {fit}")
        segments = {k: card.split(names[k], 1)[1].split("\n\n", 1)[0] if names[k] in card else "" for k in ids}
        for k in ids:
            note = str(web.get(ids[k], {}).get("fit_note") or "")
            ck.hard("hợp thời hạn thuê" in note and "Khớp: hợp thời hạn thuê" in segments[k],
                    f"F7 {k} lý do hợp: web fit_note={note!r}, bot={segments[k][-120:]!r}")
        pet = {k: bool(web.get(ids[k], {}).get("pet_note")) for k in ids}
        bot_pet = {k: "không nhận thú cưng" in segments[k] for k in ids}
        ck.hard(pet == {"A": True, "B": False, "C": False} and bot_pet == pet,
                f"F7 cảnh báo thú cưng chỉ ở A và giống nhau hai cửa: web={pet} bot={bot_pet}")
    ck.hard(not r.bg_errors, f"F7 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
    return ck.finish("F7", ["F7a thứ tự bot = web", "F7b lý do hợp bot = web"], sim, r.start)


# ------------------------------------------------------------------ F8
def F8(sim):
    """F8  Màn Cần xem (mục 72): bot giữ 3 loại (nháp, ảnh lạc, bài giữ) -> GET /api/canxem liệt kê đúng 3 và dòng
    Hôm nay ghi đúng số đó; xoá nháp thì cả hai cùng giảm đúng 1; quá 5 ngày (đồng hồ giả) ảnh lạc và bài giữ biến mất."""
    with Env(sim) as e:
        clear_seed(sim)
        r = Rig(sim, sim.seed["broker_id"])
        ck, uid = r.ck, r.uid
        with r.bot.session():
            r.watch_loop()
            mk(sim, building_name="SIM-F8-A", price_vnd=8_000_000)
            r.bot.photo(uid, "f8-p1")          # ảnh lẻ ngay sau căn mới: bot giữ hỏi ghép
            r.bot.advance(6)
            r.bot.drain()
            r.bot.fwd_text(uid, POST_F2, r.chan())   # bài chữ chưa có ảnh: bài giữ
            r.bot.advance(6)
            r.bot.drain()
            draft = mk(sim, building_name="SIM-F8-D", price_vnd=7_000_000, status="draft")
        st, _, listed = e.api("GET", "/api/canxem")
        items = (listed.get("items") if isinstance(listed, dict) else None) or []
        kinds = sorted(x.get("kind") for x in items)
        ck.hard(st == 200 and listed.get("count") == 3 and kinds == ["draft", "hold", "stray"],
                f"F8 /api/canxem phải liệt kê đúng 3 (nháp, bài giữ, ảnh lạc); {st} count={listed.get('count') if isinstance(listed, dict) else listed} kinds={kinds}")
        st, _, today = e.api("GET", "/api/today")
        line = ((today.get("today_items") if isinstance(today, dict) else None) or [{}])[0]
        ck.hard(line.get("kind") == "canxem" and line.get("count") == 3 and "3 tin" in str(line.get("label")),
                f"F8 dòng Hôm nay phải là canxem với count 3; có {line}")
        by_kind = {x.get("kind"): x for x in items}
        ck.hard(by_kind.get("draft", {}).get("id") == draft and (by_kind.get("stray", {}).get("photo_count") == 1),
                f"F8 nháp phải là căn vừa dựng và ảnh lạc đúng 1 ảnh: {[(x.get('kind'), x.get('id'), x.get('photo_count')) for x in items]}")
        # xoá nháp: cả danh sách lẫn Hôm nay giảm đúng 1
        st, _, gone = e.api("POST", f"/api/canxem/draft/{draft}/delete", {})
        st2, _, listed2 = e.api("GET", "/api/canxem")
        st3, _, today2 = e.api("GET", "/api/today")
        line2 = ((today2.get("today_items") if isinstance(today2, dict) else None) or [{}])[0]
        kinds2 = sorted(x.get("kind") for x in (listed2.get("items") if isinstance(listed2, dict) else None) or [])
        ck.hard(st == 200 and listed2.get("count") == 2 and line2.get("count") == 2 and kinds2 == ["hold", "stray"]
                and (db.get_listing(draft) or {}).get("status") == "deleted",
                f"F8 xoá nháp phải đưa danh sách và Hôm nay từ 3 xuống đúng 2, căn đã xoá: {st} {gone} count={listed2.get('count') if isinstance(listed2, dict) else listed2} hôm nay={line2.get('count')} kinds={kinds2}")
        # quá 5 ngày: ảnh lạc (và bài giữ) hết hạn, Hôm nay không còn dòng canxem
        sim.clock.advance(hours=121)
        st, _, listed3 = e.api("GET", "/api/canxem")
        st3, _, today3 = e.api("GET", "/api/today")
        kinds3 = [x.get("kind") for x in (listed3.get("items") if isinstance(listed3, dict) else None) or []]
        first3 = ((today3.get("today_items") if isinstance(today3, dict) else None) or [{}])[0]
        ck.hard(st == 200 and "stray" not in kinds3 and listed3.get("count") == 0 and first3.get("kind") != "canxem",
                f"F8 sau 121 giờ ảnh lạc phải biến mất, count 0, Hôm nay hết dòng canxem: kinds={kinds3} đầu Hôm nay={first3.get('kind')}")
    ck.hard(not r.bg_errors, f"F8 tác vụ nền văng ngoại lệ: {r.bg_errors[:2]}")
    return ck.finish("F8", ["F8a đếm 3 loại", "F8b xoá một", "F8c quá 5 ngày"], sim, r.start)


# ------------------------------------------------------------------ F9
def F9(sim):
    """F9  Chia sẻ thật (mục 59): máy chủ gọi savePreparedInlineMessage với đúng link /s/<token> (ranh Telegram ghi lại),
    token mở được trang /s/, lỗi Telegram trả 502, thiếu token bot trả 503, căn người khác bị chặn và không gọi Telegram."""
    import sys
    calls = []
    plan = {"reply": None}

    def fake_telegram(method, payload):
        calls.append((method, payload))
        return plan["reply"]
    ck = Checks()
    with Env(sim) as e:
        clear_seed(sim)
        api_mod = sys.modules.get("api") or __import__("webapp.api", fromlist=["x"])
        mine = e.listing("SIM-F9-MINE", 11_000_000, photos=2)
        e.broker(880909, tier="free")
        foreign = e.listing("SIM-F9-OTHER", 9_000_000, photos=1, uid=880909)
        with patch.object(api_mod, "_telegram_api", fake_telegram):
            plan["reply"] = ({"id": "prep-f9-1", "expiration_date": 1893456000}, None)
            st, _, body = e.api("POST", "/api/share/prepare", {"listing_ids": [mine], "title": "Căn F9"})
            body = body if isinstance(body, dict) else {}
            token = body.get("token")
            sent = calls[0] if calls else (None, {})
            result = sent[1].get("result") or {}
            buttons = (result.get("reply_markup") or {}).get("inline_keyboard") or [[{}]]
            link = (buttons[0][0] or {}).get("url") or ""
            tail = link.split("://", 1)[-1].partition("/")[2]
            page_st, _, raw = e.pub("GET", "/" + tail) if tail else (0, None, "")
            rows = e.rows("SELECT token, listing_ids FROM share_pages WHERE token=?", (token,)) if token else []
            ck.hard(st == 200 and body.get("id") == "prep-f9-1" and len(calls) == 1 and sent[0] == "savePreparedInlineMessage"
                    and sent[1].get("user_id") == e.uid and token and body.get("url") == link and link.endswith("/s/" + str(token))
                    and result.get("id") == f"share-{token}",
                    f"F9 phải gọi đúng 1 lần savePreparedInlineMessage cho môi giới với nút Mở căn = /s/<token>: {st} {body} gọi={[(m, str(p)[:200]) for m, p in calls]}")
            ck.hard(len(rows) == 1 and page_st == 200 and "SIM-F9-MINE" in visible(raw),
                    f"F9 token phải có trong share_pages và /s/ mở được căn: page={page_st} rows={rows} link={link}")
            # lỗi Telegram -> 502, không trả id
            calls.clear()
            plan["reply"] = (None, "telegram_failed")
            st_fail, _, fail = e.api("POST", "/api/share/prepare", {"listing_ids": [mine]})
            ck.hard(st_fail == 502 and isinstance(fail, dict) and fail.get("error") == "telegram_failed" and not fail.get("id") and len(calls) == 1,
                    f"F9 Telegram lỗi phải ra 502 telegram_failed, không có id: {st_fail} {fail}")
            # thiếu token bot -> 503
            plan["reply"] = (None, "missing_token")
            st_miss, _, miss = e.api("POST", "/api/share/prepare", {"listing_ids": [mine]})
            ck.hard(st_miss == 503 and isinstance(miss, dict) and miss.get("error") == "telegram_unavailable" and miss.get("url"),
                    f"F9 thiếu token bot phải ra 503 telegram_unavailable kèm link: {st_miss} {miss}")
            # căn của người khác: bị chặn trước khi gọi Telegram
            calls.clear()
            plan["reply"] = ({"id": "prep-must-not-happen"}, None)
            st_x, _, other = e.api("POST", "/api/share/prepare", {"listing_ids": [foreign]})
            ck.hard(st_x >= 400 and not (isinstance(other, dict) and other.get("id")) and calls == [],
                    f"F9 căn của môi giới khác phải bị chặn, không gọi Telegram: {st_x} {other} gọi={len(calls)}")
    return ck.finish("F9", ["F9a gọi đúng link", "F9b lỗi Telegram", "F9c căn người khác"], sim, counters(sim))


RUNNERS = {"F1": F1, "F2": F2, "F3": F3, "F4": F4, "F5": F5, "F6": F6, "F7": F7, "F8": F8, "F9": F9}



def run_one(sim, code):
    return RUNNERS[code](sim)
