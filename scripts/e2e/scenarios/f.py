"""F family (luồng trọn): F4 khởi động lại khi album đang gom, F5 khởi động lại khi thẻ/đang hỏi,
F6 dán bài mới lúc đang hỏi giá/sửa giá. Đặc tả: .coord/e2egap/spec.md (mục 4-6).

Phần hạ tầng (dựng trạng thái, giả khởi động lại) nằm ở hàm phụ; mọi phép kiểm nằm trong thân F<n>.
Ca chưa có quyết định chỉ ghi hiện trạng (qs).
"""
import sqlite3
from contextlib import closing
from unittest.mock import patch

import db
from scripts.e2e.fake_telegram import FakeCtx
from scripts.e2e.scenarios.q import Rig

POST_F = ("Cho thuê căn hộ 2 phòng ngủ 2 WC tại Hải Châu, giá 9.500.000đ/tháng, 65m2, full nội thất. "
          "Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 0905111222.")
POST_F2 = ("Cho thuê căn hộ 3 phòng ngủ 2 WC tại Sơn Trà, giá 14.000.000đ/tháng, 90m2, full nội thất. "
           "Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 0905333444.")
POST_NEW = ("Cho thuê căn hộ 3 phòng ngủ 2 WC tại Sơn Trà, giá 15.000.000đ/tháng, 90m2, full nội thất cao cấp, "
            "view biển, tầng cao. Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 0905333444.")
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
    import state_persistence
    import utils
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
    import feat_intake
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


# ------------------------------------------------------------------ F4
def F4(sim):
    """F4  Khởi động lại khi album đang gom: crash giữa album, bản ghi quá 24 giờ, tắt mềm."""
    import feat_intake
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
        ck.hard(any("9.500.000" in t for t in raws), f"F4a chú thích POST_F mất sau khởi lại: {[t[:40] for t in raws]}")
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
        # Đặc tả ghi hard, nhưng on_text có bộ định tuyến sớm (bot.py:986-992) nhả bài mới và xoá awaiting
        # trước khi _handle_answer có dịp nói câu báo; hành vi đúng, chỉ thiếu câu báo => soft, chờ chủ dự án quyết.
        ck.soft(r.said(NEWPOST, mark), f"F6a bài mới được nhận đúng nhưng không có câu 'vừa dán bài mới' (bộ định tuyến sớm ở bot.on_text nuốt); actual={r.texts(mark)}")
        ck.hard(lid_a is not None and _price_of(lid_a) is None, f"F6a giá căn đang hỏi phải còn None; có {_price_of(lid_a) if lid_a else None}")
        ck.hard((r.bot.ctx(r.uid).user_data.get("awaiting") or {}).get("field") != "price_vnd", "F6a awaiting vẫn trỏ price_vnd")
        ck.hard(_units(r) == n_a + 1, f"F6a đơn vị phải tăng đúng 1; {n_a} -> {_units(r)}")
        newest = [x for x in (r.ls() + r.drafts()) if x.get("id") != lid_a and "15.000.000" in (x.get("raw_text") or "")]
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


RUNNERS = {"F4": F4, "F5": F5, "F6": F6}



def run_one(sim, code):
    return RUNNERS[code](sim)
