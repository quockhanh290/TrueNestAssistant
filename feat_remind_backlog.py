"""Backlog reminders R6 and old-listing reminders R7."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import db
from db import remind_backlog, remindlog, vntime
import db.today as today
import feat_premium
import feat_stale
from utils import get_pronoun


def _inside(now, start_hour, start_minute=0):
    local = now.astimezone(vntime.VN_TZ)
    return (local.hour, local.minute) >= (start_hour, start_minute) and local.hour < 12


def _client_button(client_id):
    return InlineKeyboardButton("Mở khách", callback_data=f"client:{client_id}:0:a:a")


def _reminder_parts():
    from feat_reminders import off_button, three_day_bucket
    return off_button, three_day_bucket


def _line(kind, row, broker_id):
    if kind == "idle":
        client = db.get_client(row["id"], broker_id=broker_id)
        if not client:
            return None
        name = client.get("name") or "khách chưa có tên"
        return row["id"], f"Khách mới {name} chưa được gửi tin.", InlineKeyboardButton(
            "Gửi tin", callback_data=f"client:match:{row['id']}")
    if kind == "choice":
        client = db.get_client(row["id"], broker_id=broker_id)
        if not client:
            return None
        name = client.get("name") or "khách chưa có tên"
        count = len(row.get("sent_listings") or [])
        button = (InlineKeyboardButton("Nhắc khách", callback_data=f"send2client:followup:{row['id']}")
                  if feat_premium.requires_tier(broker_id, "send2client")
                  else _client_button(row["id"]))
        return row["id"], f"Đã gửi {count} tin cho {name}, chưa biết khách chọn căn nào.", button
    if kind == "response":
        client = db.get_client(row["client_id"], broker_id=broker_id)
        if not client:
            return None
        name = client.get("name") or "khách"
        return row["id"], f"Yêu cầu tìm nhà cho {name} có {row['n_resp']} phản hồi chưa xem.", InlineKeyboardButton(
            "Xem phản hồi", callback_data=f"mresp:view:{row['id']}")
    client = db.get_client(row["id"], broker_id=broker_id)
    if not client:
        return None
    name = client.get("name") or "khách chưa có tên"
    return row["id"], f"{name} đã hơn 3 ngày chưa được liên lạc.", _client_button(row["id"])


async def _send_backlog(rs, now):
    if not _inside(now, 9, 30):
        return
    now_ts = vntime.to_ts(now)
    off, bucket = _reminder_parts()
    window_key = str(bucket(now.astimezone(vntime.VN_TZ).date()))
    active_ids = remindlog.active_broker_ids(now_ts, 30)
    for broker_id in active_ids:
        candidates = (
            ("idle", remind_backlog.idle_new_clients(broker_id, now_ts - 2 * 86400)),
            ("choice", remind_backlog.clients_awaiting_choice(broker_id, now_ts - 2 * 86400)),
            ("response", remind_backlog.unseen_match_responses(broker_id, now_ts - 24 * 3600)),
            ("stale", today.followup_clients_for(broker_id, limit=20, now=now_ts)),
        )
        lines = []
        for kind, rows in candidates:
            for row in rows:
                ref_id = f"{kind}:{row['id']}"
                if remindlog.exists("client_backlog", ref_id, window_key):
                    continue
                built = _line(kind, row, broker_id)
                if built:
                    lines.append((ref_id, built[1], built[2]))
        if not lines:
            continue
        pn = get_pronoun(broker_id)
        text = pn.capitalize() + " có vài việc khách hàng cần xử lý:\n\n" + "\n".join(
            f"{index}. {line}" for index, (_, line, _) in enumerate(lines, 1))
        markup = InlineKeyboardMarkup([[button] for _, _, button in lines] + [[off("notify_followup")]])
        keys = [(ref_id, window_key) for ref_id, _, _ in lines]
        await rs.send("client_backlog", broker_id, keys, text, markup, pref="notify_followup", now=now)


async def _send_stale(rs, now):
    if not _inside(now, 10):
        return
    now_ts = vntime.to_ts(now)
    off, _ = _reminder_parts()
    window_key = now.astimezone(vntime.VN_TZ).date().isoformat()
    for broker_id in remindlog.active_broker_ids(now_ts, 30):
        if remindlog.sent_since("stale_listings", str(broker_id), now_ts - 3 * 86400):
            continue
        text, markup, total = feat_stale.build_stale_batch(broker_id, now=now)
        if not text or not total:
            continue
        rows = list(markup.inline_keyboard)
        markup = InlineKeyboardMarkup(rows + [[off("notify_followup")]])
        await rs.send("stale_listings", broker_id, [(str(broker_id), window_key)], text,
                      markup, pref="notify_followup", now=now)


async def run(rs, now):
    await _send_backlog(rs, now)
    await _send_stale(rs, now)
