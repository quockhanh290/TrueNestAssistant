"""PILOTBUG lượt B (bot): /baoloi (B1-B6), tin B7/B8 khi Khanh đổi trạng thái, nhắc ngày 1/3/7 (N1-N3) kèm câu hỏi
phản hồi F1-F8. Câu chữ lấy nguyên văn ui/mock-pilotbug-2026-12-06/cau-chu.md.

Quy tắc: bot không đọc, không trả lời, không tự đăng trong nhóm; thời gian truyền vào được (time.time() chỉ gọi ở một chỗ)."""
import asyncio
import logging
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import db
from core.utils import get_pronoun, webapp_url
from db import pilot_bugs, vntime

log = logging.getLogger("linh")

WAIT_SECONDS = 600                       # Q7: chờ mô tả / chữ trả lời 10 phút
STATE_BUG = "pilotbug"                   # user_data: {"cat": key, "until": ts}
STATE_FB = "pilotbug_fb"                 # user_data: {"day": n, "q": "F1", "until": ts}
NUDGE_DAYS = (1, 3, 7)
NUDGE_FROM_HOUR = 10                     # Q9: từ 10:00 giờ VN

WRITE_BUTTON = "✍️ Gõ câu trả lời"
KILL_BUTTON = "🔕 Tắt thông báo này"
OPEN_TRIAL_BUTTON = "📱 Mở Việc cần thử"
APP_REPORT_BUTTON = "📱 Báo lỗi trong app"
SEE_BUGS_BUTTON = "📱 Xem lỗi đã báo"

# F1..F6: (nút trả lời nhanh, không kể nút «Gõ câu trả lời»; F5 có nút «Bỏ qua» đứng sau nút gõ)
F_ANSWERS = {
    "F1": ["Đăng được căn", "Gửi được căn cho khách", "Chưa làm được gì"],
    "F2": ["Bot đọc sai, phải sửa nhiều", "Không biết bắt đầu từ đâu", "Bot trả lời chậm", "Không có chỗ nào"],
    "F3": ["Dùng tiếp", "Có thể", "Không"],
    "F4": ["Dưới 100.000 ₫", "100.000–200.000 ₫", "200.000–500.000 ₫", "Trên 500.000 ₫"],
    "F5": [],
    "F6": ["Có", "Chưa"],
}
F_TAIL = {"F5": ["Bỏ qua"]}              # nút đứng sau «✍️ Gõ câu trả lời»
CHAIN = {1: ("F1", "F2"), 3: ("F1", "F2"), 7: ("F3", "F4", "F5", "F6")}


def _cap(p):
    return p[:1].upper() + p[1:]


def f_text(code, p):
    return {
        "F1": f"{_cap(p)} làm được gì với bot rồi?",
        "F2": f"Chỗ nào làm {p} muốn bỏ?",
        "F3": f"Sau đợt thử, {p} có dùng tiếp TrueNest không?",
        "F4": f"Gói này đáng bao nhiêu mỗi tháng với {p}?",
        "F5": f"Một tính năng {p} muốn có nhất là gì?",
        "F6": f"{_cap(p)} có thể giới thiệu TrueNest cho ai không?",
        "F7": f"{_cap(p)} gõ câu trả lời trong một tin nhé.",
        "F8": f"Em cảm ơn {p}! Gặp lỗi gì cứ gõ /baoloi.",
    }[code]


def _now():
    return time.time()


def _app_button(label, path):
    return InlineKeyboardButton(label, web_app=WebAppInfo(url=webapp_url(path)))


# ------------------------------------------------------------------ /baoloi (B1-B6)
def _state(ctx):
    st = ctx.user_data.get(STATE_BUG)
    if not st:
        return None
    if _now() > float(st.get("until") or 0):
        ctx.user_data.pop(STATE_BUG, None)            # Q7: hết hạn thì bỏ, không nhắn
        return None
    return st


def _fb_state(ctx):
    st = ctx.user_data.get(STATE_FB)
    if not st:
        return None
    if _now() > float(st.get("until") or 0):
        ctx.user_data.pop(STATE_FB, None)
        return None
    return st


def drop_wait(ctx):
    """Lệnh khác chạy thì hủy mọi chờ của PILOTBUG (báo lỗi + chữ trả lời)."""
    had = bool(ctx.user_data.pop(STATE_BUG, None))
    had = bool(ctx.user_data.pop(STATE_FB, None)) or had
    return had


async def drop_wait_on_command(update, ctx):
    """Đăng ký ở bot.py (nhóm riêng): gõ lệnh nào ngoài /baoloi, /huy cũng hủy chờ; lệnh vẫn chạy bình thường."""
    text = (getattr(update.message, "text", "") or "").split()
    name = text[0].split("@")[0].lower() if text else ""
    if name in ("/baoloi", "/hotro", "/huy"):
        return
    drop_wait(ctx)


async def cmd_baoloi(update, ctx):
    uid = update.effective_user.id
    drop_wait(ctx)
    p = get_pronoun(uid)
    names = [(key, name) for key, name, _ in pilot_bugs.CATEGORIES]
    rows = []
    for i in range(0, len(names), 2):
        rows.append([InlineKeyboardButton(name, callback_data="pb:c:" + key) for key, name in names[i:i + 2]])
    rows.append([_app_button(APP_REPORT_BUTTON, "/report")])
    rows.append([InlineKeyboardButton("Hủy", callback_data="pb:x")])
    await update.message.reply_text(
        f"{_cap(p)} gặp lỗi gì? Chọn một mục bên dưới. Cần gửi kèm ảnh chụp màn hình thì bấm «{APP_REPORT_BUTTON}».",
        reply_markup=InlineKeyboardMarkup(rows))


async def cmd_huy(update, ctx):
    """/huy: đang chờ phiếu hỗ trợ thì S6 (HOTRO); đang chờ chữ trả lời phản hồi thì hủy (B5); không thì đường cũ."""
    from account import feat_hotro
    if await feat_hotro.cmd_huy(update, ctx):
        return
    if _state(ctx) or _fb_state(ctx):
        drop_wait(ctx)
        await update.message.reply_text("Đã hủy báo lỗi.")
        return
    from listings import feat_listings
    await feat_listings.cmd_cancel_addphoto(update, ctx)


async def photo_while_waiting(update, ctx):
    """B6 (Q3): đang chờ mô tả mà gửi ảnh -> không đọc ảnh như ảnh căn. True = ảnh đã được xử lý ở đây."""
    if not _state(ctx):
        return False
    p = get_pronoun(update.effective_user.id)
    await update.message.reply_text(
        f"Em chưa kèm ảnh này vào báo lỗi. {_cap(p)} gõ mô tả trước; cần ảnh chụp màn hình thì bấm «{APP_REPORT_BUTTON}».")
    return True


async def on_text_wait(update, ctx, text):
    """Gọi đầu on_text. True = tin chữ này đã được dùng làm mô tả báo lỗi hoặc câu trả lời phản hồi."""
    uid = update.effective_user.id
    st = _state(ctx)
    if st:
        await _save_report(update, ctx, uid, st, text)
        return True
    fb = _fb_state(ctx)
    if fb:
        ctx.user_data.pop(STATE_FB, None)
        answered = await asyncio.to_thread(_answer_feedback, uid, fb["day"], fb["q"], None, text)
        if answered:
            await _send_next(ctx.bot, uid, fb["day"], fb["q"])
        return True
    return False


async def _save_report(update, ctx, uid, st, text):
    from account import ops_act
    p = get_pronoun(uid)
    try:
        out = await asyncio.to_thread(
            pilot_bugs.create_report, uid, st["cat"], text, source="bot",
            notify_ops=ops_act.pilot_ops_sender("bug_report"))
    except pilot_bugs.PilotBugError as exc:
        if exc.code == "daily_limit":
            ctx.user_data.pop(STATE_BUG, None)
        await update.message.reply_text(exc.error_vi)
        return
    ctx.user_data.pop(STATE_BUG, None)
    await update.message.reply_text(
        f"Em đã nhận báo lỗi #{out['id']} ({pilot_bugs.CAT_NAME[st['cat']]}). TrueNest sẽ xem và nhắn lại {p} khi sửa xong.",
        reply_markup=InlineKeyboardMarkup([[_app_button(SEE_BUGS_BUTTON, "/report/mine")]]))


# ------------------------------------------------------------------ callbacks pb:*
async def on_callback(update, ctx):
    q = update.callback_query
    data = q.data or ""
    uid = q.from_user.id
    try:
        await q.answer()
    except Exception:  # noqa: BLE001 - a stale button must still act
        pass
    parts = data.split(":")
    kind = parts[1] if len(parts) > 1 else ""
    if kind == "x":
        drop_wait(ctx)
        await ctx.bot.send_message(chat_id=uid, text="Đã hủy báo lỗi.")
    elif kind == "c" and len(parts) == 3 and parts[2] in pilot_bugs.CAT_NAME:
        drop_wait(ctx)
        ctx.user_data[STATE_BUG] = {"cat": parts[2], "until": _now() + WAIT_SECONDS}
        p = get_pronoun(uid)
        await ctx.bot.send_message(
            chat_id=uid,
            text=(f"Mục: {pilot_bugs.CAT_NAME[parts[2]]}. {_cap(p)} gõ một tin mô tả chuyện xảy ra: đang làm gì, "
                  f"chỗ nào sai. Gõ /huy để bỏ."))
    elif kind == "k":
        db.set_notify_pref(uid, "notify_pilot", False)
        await ctx.bot.send_message(chat_id=uid, text="Đã tắt tin nhắc dùng thử. Bật lại ở Cài đặt thông báo.")
    elif kind == "f" and len(parts) == 5:
        await _on_answer_button(q, ctx, uid, int(parts[2]), parts[3], int(parts[4]))
    elif kind == "w" and len(parts) == 4:
        ctx.user_data[STATE_FB] = {"day": int(parts[2]), "q": parts[3], "until": _now() + WAIT_SECONDS}
        await ctx.bot.send_message(chat_id=uid, text=f_text("F7", get_pronoun(uid)))


async def _on_answer_button(q, ctx, uid, day, code, index):
    labels = _answer_labels(code)
    if code not in F_ANSWERS or not 0 <= index < len(labels):
        return
    answered = await asyncio.to_thread(_answer_feedback, uid, day, code, labels[index], None)
    try:
        await q.edit_message_reply_markup(reply_markup=None)
    except Exception:  # noqa: BLE001 - message too old or unchanged
        pass
    if answered:
        await _send_next(ctx.bot, uid, day, code)


def _answer_labels(code):
    """Nút chạm được của câu, theo thứ tự hiển thị, không kể «Gõ câu trả lời» (có callback riêng)."""
    return F_ANSWERS.get(code, []) + F_TAIL.get(code, [])


def _answer_feedback(uid, day, code, choice, text):
    """Ghi câu trả lời. False nếu câu chưa từng được hỏi hoặc đã trả lời rồi."""
    from contextlib import closing
    from db import core
    now = _now()
    with closing(core.connect()) as conn:
        pilot_bugs.migrate(conn)
        cur = conn.execute("UPDATE pilot_feedback SET choice=?, text=?, answered_at=? "
                           "WHERE broker_id=? AND day=? AND question=? AND answered_at IS NULL",
                           (choice, text, now, int(uid), int(day), code))
        conn.commit()
        return cur.rowcount == 1


def _record_asked(uid, day, code, now):
    from contextlib import closing
    from db import core
    with closing(core.connect()) as conn:
        pilot_bugs.migrate(conn)
        conn.execute("INSERT OR IGNORE INTO pilot_feedback (broker_id, day, question, asked_at) VALUES (?,?,?,?)",
                     (int(uid), int(day), code, now))
        conn.commit()


def question_markup(day, code):
    rows = []
    labels = F_ANSWERS[code]
    for i, label in enumerate(labels):
        rows.append([InlineKeyboardButton(label, callback_data=f"pb:f:{day}:{code}:{i}")])
    rows.append([InlineKeyboardButton(WRITE_BUTTON, callback_data=f"pb:w:{day}:{code}")])
    for j, label in enumerate(F_TAIL.get(code, [])):
        rows.append([InlineKeyboardButton(label, callback_data=f"pb:f:{day}:{code}:{len(labels) + j}")])
    return rows


async def _send_next(bot, uid, day, code):
    """Gửi câu kế của ngày ngay khi trả lời câu trước; hết chuỗi thì F8."""
    chain = CHAIN[day]
    p = get_pronoun(uid)
    i = chain.index(code) if code in chain else len(chain) - 1
    if i + 1 >= len(chain):
        await bot.send_message(chat_id=uid, text=f_text("F8", p))
        return
    nxt = chain[i + 1]
    await asyncio.to_thread(_record_asked, uid, day, nxt, _now())
    await bot.send_message(chat_id=uid, text=f_text(nxt, p),
                           reply_markup=InlineKeyboardMarkup(question_markup(day, nxt)))


# ------------------------------------------------------------------ B7 / B8 / O4 (outbox)
async def send_bug_status(ctx, payload):
    """Hàng outbox «pilot_bug_status»: gửi B7/B8 cho môi giới. Lỗi vĩnh viễn -> ghi notify_error + O4 cho Khanh."""
    from telegram.error import TelegramError
    from db import notify as db_notify
    bug_id, broker_id = int(payload["bug_id"]), int(payload["broker_id"])
    text = await asyncio.to_thread(pilot_bugs.status_message, bug_id, payload.get("status"))
    if not text:
        return
    try:
        await ctx.bot.send_message(chat_id=broker_id, text=text)
    except Exception as exc:  # noqa: BLE001
        if db_notify.classify_send_error(exc) == "transient":
            raise                                     # để đường thử lại của outbox lo
        reason = str(exc).strip().rstrip(".") or type(exc).__name__
        await asyncio.to_thread(pilot_bugs.mark_notified, bug_id, False, reason[:300], _now())
        await asyncio.to_thread(_tell_ops_undelivered, bug_id, broker_id, reason)
        if not isinstance(exc, TelegramError):
            log.warning("pilot bug %s status notice failed: %s", bug_id, exc)
        return
    await asyncio.to_thread(pilot_bugs.mark_notified, bug_id, True, None, _now())


def _tell_ops_undelivered(bug_id, broker_id, reason):
    from tgkit import admin_notify
    row = db.get_broker(broker_id) or {}
    name = row.get("display_name") or row.get("name") or (("@" + row["username"]) if row.get("username") else "") \
        or f"Môi giới {str(broker_id)[-3:]}"
    from tgkit import ops_topics
    with admin_notify.event_scope(kind="bug_report", ref=f"bug:{bug_id}", level="warn", broker_id=broker_id):
        admin_notify.send_ops_sync(f"Không nhắn được {name} về báo lỗi #{bug_id}: {reason}.", [],
                                   topic=ops_topics.HO_TRO)    # HOTRO 07/12: chủ đề «Hỗ trợ»


# ------------------------------------------------------------------ nhắc ngày 1/3/7 (N1-N3)
def _vn_date(ts):
    return vntime.from_ts(ts).date()


def _nudge_text(p, broker, total, first_question):
    from core import pilot_progress as pp
    if broker["all_done"]:
        head = f"🎉 {_cap(p)} đã thử đủ {total} việc. Cảm ơn {p}!"
    else:
        picks = pp.nudge_pick(broker["tasks"])
        label = {t.code: pp.broker_text(t.broker_label, p) for t in pp.TASKS}
        if not picks:
            picks = [m["code"] for m in broker["tasks"] if m.get("status") != "done"][:3]
        lines = "\n".join("• " + label[c] for c in picks if c in label)
        head = f"📋 {_cap(p)} đã làm {broker['done']}/{total} việc dùng thử TrueNest. Nên thử tiếp:\n{lines}"
    return head + "\n\n" + first_question


async def nudge_run(rs, now):
    """Handler của reminder_tick: tin nhắc ngày 1/3/7 (spec «Bot (lượt B)»). Giờ yên lặng, notify_pilot, chống gửi
    trùng và đếm lỗi đều do ReminderSender.send lo; ở đây chỉ chọn ai, hôm nay là ngày thứ mấy, và soạn tin."""
    local = now.astimezone(vntime.VN_TZ)
    if local.hour < NUDGE_FROM_HOUR:
        return
    from db import gate
    if not gate.pilot_mode_status().get("enabled"):
        return
    from core import pilot_progress as pp
    data = await asyncio.to_thread(pp.progress)
    today = local.date()
    total = data["measured_n"]
    for broker in data["brokers"]:
        if broker.get("opened_at") is None:
            continue
        day = (today - _vn_date(broker["opened_at"])).days
        if day not in NUDGE_DAYS:
            continue
        bid = int(broker["broker_id"])
        p = get_pronoun(bid)
        code = CHAIN[day][0]
        text = _nudge_text(p, broker, total, f_text(code, p))
        rows = question_markup(day, code)
        if not broker["all_done"]:
            rows.append([_app_button(OPEN_TRIAL_BUTTON, "/trial")])
        rows.append([InlineKeyboardButton(KILL_BUTTON, callback_data="pb:k")])
        ts = vntime.to_ts(now)
        await rs.send("pilot_nudge", bid, [(str(bid), f"d{day}")], text, markup=InlineKeyboardMarkup(rows),
                      pref="notify_pilot", parse_mode=None, now=now,
                      on_sent=lambda b=bid, d=day, c=code, t=ts: asyncio.to_thread(_record_asked, b, d, c, t))
