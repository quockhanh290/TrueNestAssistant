"""HOTRO 07/12: /hotro (và tên khác /baoloi) trong bot môi giới - yêu cầu hỗ trợ (đặc tả review-06-12/hotro-dac-ta.md 2.1, 2.4).

- S1 chọn mục -> S2 chờ 10 phút một tin chữ (≥ 5 ký tự) hoặc ảnh (tối đa 3, album tính một lần gửi) -> S4 + O1.
- Tài khoản bị khoá: bỏ bước chọn, S2b, yêu cầu danh mục «khoa». Trần mục 3.1 trong db.support.
- Trả lời của TrueNest tới qua outbox support_reply (S7 + «Hỏi thêm» / «Đã xong» / «Xem yêu cầu»); đóng do quản trị: support_closed.
- Cầu Zalo/WA: chỉ trả S13, không mở yêu cầu. Mọi bước có đúng một câu trả lời (luật không im lặng).
Mọi tin gửi qua ctx.bot.send_message + group_gate.pass_kwargs: người ngoài nhóm thử vẫn dùng được hỗ trợ (Khanh 07/12)."""
import asyncio
import logging
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from core import confirm_channel, group_gate
from core.support_exempt import SUPPORT_FLAG
from core.utils import webapp_url
from db import support

log = logging.getLogger("linh")

STATE = "hotro"                 # user_data: {"mode": "new"|"more", "cat", "tid", "until", "photos", "token", "s3_gid"}
ALBUM_WAIT = 1.5                # giây gom album trước khi trả một câu


def _now():
    return time.time()


def _pn(uid):
    from db.brokers import broker_pronoun
    try:
        return broker_pronoun(uid)
    except Exception:  # noqa: BLE001 - an unreadable row: the fallback address (db.brokers owns it)
        return broker_pronoun(broker={})


def _app_button(label, path):
    return InlineKeyboardButton(label, web_app=WebAppInfo(url=webapp_url(path)))


async def _say(ctx, uid, text, markup=None):
    return await ctx.bot.send_message(chat_id=uid, text=text, reply_markup=markup, **group_gate.pass_kwargs(ctx.bot))


# ------------------------------------------------------------------ trạng thái chờ
def _state(ctx):
    st = ctx.user_data.get(STATE)
    if not st:
        return None
    if _now() > float(st.get("until") or 0):
        return None
    return st


def drop_wait(ctx):
    had = bool(ctx.user_data.pop(STATE, None))
    ctx.user_data.pop(SUPPORT_FLAG, None)
    return had


def _arm(ctx, uid, **st):
    until = _now() + support.WAIT_SECONDS
    token = f"{uid}:{until:.6f}"
    st.update(until=until, token=token, photos=st.get("photos") or [])
    ctx.user_data[STATE] = st
    ctx.user_data[SUPPORT_FLAG] = until            # core.support_exempt: tài khoản bị khoá vẫn qua cổng tới khi hết chờ
    jq = getattr(ctx, "job_queue", None)
    if jq is not None:
        try:
            jq.run_once(_expire_job, support.WAIT_SECONDS + 1, data={"uid": uid, "token": token},
                        name=f"hotro_expire:{uid}")
        except Exception:  # noqa: BLE001 - no job queue: the lazy check in expire_if_due still sends S5
            pass
    return st


def _refresh(ctx, uid, st):
    keep = {k: v for k, v in st.items() if k not in ("until", "token")}
    return _arm(ctx, uid, **keep)


async def _expire_job(ctx):
    data = ctx.job.data or {}
    uid = data.get("uid")
    ud = ctx.application.user_data.get(uid) if getattr(ctx, "application", None) else None
    if ud is None:
        return
    st = ud.get(STATE)
    if not st or st.get("token") != data.get("token"):
        return                                       # đã gửi, đã hủy, hoặc đã chờ lại: lần hẹn này cũ
    ud.pop(STATE, None)
    ud.pop(SUPPORT_FLAG, None)
    await _say(ctx, uid, support.text("S5", _pn(uid)))


async def expire_if_due(update, ctx):
    """Không có job queue: tin kế tiếp sau 10 phút gặp chờ đã hết -> S5 một lần, rồi tin đó đọc bình thường."""
    st = ctx.user_data.get(STATE)
    if st and _now() > float(st.get("until") or 0):
        drop_wait(ctx)
        await _say(ctx, update.effective_user.id, support.text("S5", _pn(update.effective_user.id)))
        return True
    return False


async def drop_wait_on_command(update, ctx):
    """Lệnh khác (ngoài /hotro, /baoloi, /huy) hủy chờ yêu cầu; lệnh vẫn chạy bình thường."""
    text = (getattr(update.message, "text", "") or "").split()
    name = text[0].split("@")[0].lower() if text else ""
    if name in ("/hotro", "/baoloi", "/huy"):
        return
    drop_wait(ctx)


# ------------------------------------------------------------------ /hotro, /baoloi
def _category_markup():
    rows, cats = [], [(k, n) for k, n, _ in support.CATEGORIES]
    for i in range(0, len(cats), 2):
        rows.append([InlineKeyboardButton(n, callback_data="hotro:c:" + k) for k, n in cats[i:i + 2]])
    rows.append([_app_button(support.BTN_OPEN_APP, "/support/new")])
    rows.append([InlineKeyboardButton(support.BTN_CANCEL, callback_data="hotro:x")])
    return InlineKeyboardMarkup(rows)


async def _refuse_cap(ctx, uid, pn, refusal):
    from account import ops_act
    if refusal.code == "open_limit":
        return await _say(ctx, uid, support.text("S11b", pn, so=refusal.extra["so"]))
    n = refusal.extra["n"]
    if await asyncio.to_thread(support.cap_notice_due, uid):
        try:
            name = await asyncio.to_thread(support.broker_name, uid)
            await asyncio.to_thread(ops_act.support_notice_sender("support"),
                                    {"text": support.text("O6", n=n, name=name, bid=uid), "broker_id": uid})
        except Exception as exc:  # noqa: BLE001 - a lost O6 never blocks the broker's answer
            log.warning("hotro O6 failed: %s", exc)
    return await _say(ctx, uid, support.text("S11", pn, n=n))


async def start_flow(ctx, uid):
    from account import feat_pilotbug
    drop_wait(ctx)
    feat_pilotbug.drop_wait(ctx)
    pn = _pn(uid)
    try:
        refusal = await asyncio.to_thread(support.check_can_open, uid)
        banned = await asyncio.to_thread(support.is_banned, uid)
    except Exception as exc:  # noqa: BLE001 - DB down: say so, never silent
        log.warning("hotro start failed: %s", exc)
        return await _say(ctx, uid, support.text("S12", pn))
    if refusal:
        return await _refuse_cap(ctx, uid, pn, refusal)
    if banned:
        _arm(ctx, uid, mode="new", cat="khoa")
        return await _say(ctx, uid, support.text("S2b", pn))
    return await _say(ctx, uid, support.text("S1", pn), _category_markup())


async def cmd_hotro(update, ctx):
    uid = update.effective_user.id
    if confirm_channel.current() in confirm_channel.BRIDGE_CHANNELS:
        # Mục 3.4: hỗ trợ chỉ mở trong Telegram; trả đúng kênh cầu đã gõ, không mở yêu cầu.
        await update.message.reply_text(support.text("S13", _pn(uid)))
        return
    await start_flow(ctx, uid)


async def cmd_huy(update, ctx):
    """True = /huy đã dùng để hủy yêu cầu đang chờ (S6)."""
    if ctx.user_data.get(STATE):
        drop_wait(ctx)
        await _say(ctx, update.effective_user.id, support.text("S6"))
        return True
    return False


# ------------------------------------------------------------------ nội dung yêu cầu
async def _submit(ctx, uid, st, body):
    from account import ops_act
    pn = _pn(uid)
    photos = list(st.get("photos") or [])[:support.MAX_PHOTOS]
    try:
        if st.get("mode") == "more":
            out = await asyncio.to_thread(support.add_message, uid, st["tid"], body, source="bot", photos=photos,
                                          notify_ops=ops_act.support_ops_sender())
            drop_wait(ctx)
            return await _say(ctx, uid, support.text("S8b", pn, so=out["id"]))
        out = await asyncio.to_thread(support.create_ticket, uid, st["cat"], body, source="bot", photos=photos,
                                      notify_ops=ops_act.support_ops_sender(),
                                      notify_cap=ops_act.support_notice_sender("support"))
    except support.SupportError as exc:
        if exc.code in ("daily_limit", "open_limit"):
            drop_wait(ctx)
            return await _refuse_cap(ctx, uid, pn, exc)
        if exc.code == "closed":
            drop_wait(ctx)
            t = await asyncio.to_thread(support.get, exc.extra["so"])
            return await _say(ctx, uid, support.text("S10", pn, so=exc.extra["so"], cat=(t or {}).get("category_name", "")))
        if exc.code == "followup_limit":
            drop_wait(ctx)
            return await _say(ctx, uid, support.text("S11", pn, n=exc.extra["n"]))
        return await _say(ctx, uid, exc.error_vi or support.text("S12", pn))
    except Exception as exc:  # noqa: BLE001 - S12: the wait stays, the broker sends again
        log.warning("hotro save failed uid=%s: %s", uid, exc)
        return await _say(ctx, uid, support.text("S12", pn))
    drop_wait(ctx)
    return await _say(ctx, uid, support.text("S4", pn, so=out["id"], cat=out["category_name"]),
                      InlineKeyboardMarkup([[_app_button(support.BTN_SEE, f"/support/{out['id']}")]]))


async def on_text_wait(update, ctx, text):
    """Gọi đầu on_text (trước cổng chặn tài khoản bị khoá). True = tin chữ này thuộc yêu cầu hỗ trợ."""
    if await expire_if_due(update, ctx):
        return False
    st = _state(ctx)
    if not st:
        return False
    await _submit(ctx, update.effective_user.id, st, text or "")
    return True


async def _store_photo(ctx, file_id):
    try:
        from media import photos as media_photos
        f = await ctx.bot.get_file(file_id)
        data = await f.download_as_bytearray()
        out = await asyncio.to_thread(media_photos.store_photo_bytes, bytes(data))
        if out and out[0]:
            return out[0]
    except Exception as exc:  # noqa: BLE001 - keep the Telegram id so the photo is not lost
        log.info("hotro photo store fallback: %s", exc)
    return "tg:" + file_id


async def _after_photos(ctx, uid, caption, gid=None):
    st = _state(ctx)
    if not st:
        return
    if caption and len(caption.strip()) >= support.TEXT_MIN:
        return await _submit(ctx, uid, st, caption)
    if gid and st.get("s3_gid") == gid:
        return                                       # cùng album: một lần gửi, một câu
    st["s3_gid"] = gid
    await _say(ctx, uid, support.text("S3", _pn(uid), n=len(st["photos"])))


async def _album_job(ctx):
    data = ctx.job.data or {}
    uid = data.get("uid")
    ud = ctx.application.user_data.get(uid)
    if ud is None:
        return
    shim = type("Ctx", (), {"user_data": ud, "bot": ctx.bot, "job_queue": ctx.job_queue})()
    st = ud.get(STATE)
    if not st or st.get("album") != data.get("gid"):
        return
    caption = st.pop("album_caption", None)
    st.pop("album", None)
    await _after_photos(shim, uid, caption, data.get("gid"))


async def photo_while_waiting(update, ctx):
    """Đang chờ nội dung yêu cầu: ảnh vào yêu cầu, không vào luồng đăng căn, không gọi AI. True = đã xử lý ở đây."""
    if await expire_if_due(update, ctx):
        return False
    st = _state(ctx)
    if not st:
        return False
    uid, msg = update.effective_user.id, update.message
    if msg.photo and len(st["photos"]) < support.MAX_PHOTOS:
        st["photos"].append(await _store_photo(ctx, msg.photo[-1].file_id))
    st = _refresh(ctx, uid, st)
    gid = getattr(msg, "media_group_id", None)
    jq = getattr(ctx, "job_queue", None)
    if gid and jq is not None:
        if msg.caption:
            st["album_caption"] = msg.caption
        st["album"] = gid
        for job in jq.get_jobs_by_name(f"hotro_album:{uid}"):
            job.schedule_removal()
        jq.run_once(_album_job, ALBUM_WAIT, data={"uid": uid, "gid": gid}, name=f"hotro_album:{uid}")
        return True
    await _after_photos(ctx, uid, msg.caption, gid)
    return True


# ------------------------------------------------------------------ nút hotro:*
async def on_callback(update, ctx):
    q = update.callback_query
    uid = q.from_user.id
    try:
        await q.answer()
    except Exception:  # noqa: BLE001 - a stale button must still act
        pass
    parts = (q.data or "").split(":")
    kind = parts[1] if len(parts) > 1 else ""
    pn = _pn(uid)
    if kind == "x":
        drop_wait(ctx)
        return await _say(ctx, uid, support.text("S6"))
    if kind == "start":
        return await start_flow(ctx, uid)
    if kind == "c" and len(parts) == 3 and parts[2] in support.CAT_NAME:
        if await asyncio.to_thread(support.is_banned, uid):
            return await start_flow(ctx, uid)        # bị khoá: luôn danh mục «khoa» (S2b)
        refusal = await asyncio.to_thread(support.check_can_open, uid)
        if refusal:
            drop_wait(ctx)
            return await _refuse_cap(ctx, uid, pn, refusal)
        _arm(ctx, uid, mode="new", cat=parts[2])
        return await _say(ctx, uid, support.text("S2", pn, cat=support.CAT_NAME[parts[2]]))
    if kind in ("more", "done") and len(parts) == 3 and parts[2].isdigit():
        tid = int(parts[2])
        t = await asyncio.to_thread(support.get_mine, uid, tid)
        if not t:
            return await _say(ctx, uid, "Không thấy yêu cầu này.")
        if t["status"] == "closed":
            drop_wait(ctx)
            if kind == "done":
                return await _say(ctx, uid, support.text("S9", pn, so=tid))
            return await _say(ctx, uid, support.text("S10", pn, so=tid, cat=t["category_name"]))
        if kind == "more":
            _arm(ctx, uid, mode="more", tid=tid, cat=t["category"])
            return await _say(ctx, uid, support.text("S8", pn, so=tid))
        await asyncio.to_thread(support.set_status, tid, "closed", None, actor="broker", broker_id=uid)
        drop_wait(ctx)
        return await _say(ctx, uid, support.text("S9", pn, so=tid))
    return await _say(ctx, uid, "Nút này không còn dùng được.")


def ban_markup():
    """Nút «Hỗ trợ» dưới câu chặn S14."""
    return InlineKeyboardMarkup([[InlineKeyboardButton(support.BTN_SUPPORT, callback_data="hotro:start")]])


# ------------------------------------------------------------------ outbox (web -> bot)
def _reply_markup(tid):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(support.BTN_MORE, callback_data=f"hotro:more:{tid}"),
         InlineKeyboardButton(support.BTN_DONE, callback_data=f"hotro:done:{tid}")],
        [_app_button(support.BTN_SEE, f"/support/{tid}")]])


async def _deliver(ctx, ticket_id, made, markup):
    from account import ops_act
    from db import notify as db_notify
    if not made:
        return
    broker_id, text = made
    try:
        await ctx.bot.send_message(chat_id=broker_id, text=text, reply_markup=markup,
                                   **group_gate.pass_kwargs(ctx.bot))
    except Exception as exc:  # noqa: BLE001
        if db_notify.classify_send_error(exc) == "transient":
            raise                                     # outbox thử lại
        reason = str(exc).strip().rstrip(".") or type(exc).__name__
        await asyncio.to_thread(support.mark_notified, ticket_id, False, reason[:300])
        name = await asyncio.to_thread(support.broker_name, broker_id)
        await asyncio.to_thread(ops_act.support_notice_sender("support"),
                                {"text": support.text("O5", so=ticket_id, name=name, reason=reason),
                                 "broker_id": broker_id})
        return
    await asyncio.to_thread(support.mark_notified, ticket_id, True)


async def send_support_reply(ctx, payload):
    tid = int(payload["ticket_id"])
    made = await asyncio.to_thread(support.reply_text_for_broker, tid, int(payload["event_id"]))
    await _deliver(ctx, tid, made, _reply_markup(tid))


async def send_support_closed(ctx, payload):
    tid = int(payload["ticket_id"])
    made = await asyncio.to_thread(support.closed_text_for_broker, tid)
    await _deliver(ctx, tid, made, None)


async def auto_close_job(ctx):
    try:
        closed = await asyncio.to_thread(support.auto_close)
        if closed:
            log.info("hotro auto-closed %s", closed)
    except Exception as exc:  # noqa: BLE001
        log.warning("hotro auto_close failed: %s", exc)
