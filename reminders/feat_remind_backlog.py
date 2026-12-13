"""Các phần nhắc việc và tin cũ được ghép vào bản tin buổi sáng."""
from html import escape
from telegram import InlineKeyboardButton, WebAppInfo

import db
from db import remind_backlog, remind_budget, remindlog, vntime
import db.today as today
from account import feat_premium
from core.utils import webapp_url


def _client_button(client_id, name, number=1):
    # BTNFIT: the numbered line above carries the name; the button only says
    # which line it belongs to ("1. Mở"), so 3 buttons per row never get cut.
    # APPLINK2 (Khanh 29/11): same slot, but it opens the client's screen in the
    # Mini App (one tap to edit) instead of the bot card.
    return InlineKeyboardButton(f"{number}. Mở", web_app=WebAppInfo(url=webapp_url(f"/clients/{client_id}")))


def _line(kind, row, broker_id, number=1):
    if kind == "idle":
        client = db.get_client(row["id"], broker_id=broker_id)
        if not client:
            return None
        raw_name = client.get("name") or "khách chưa có tên"
        name = escape(raw_name)
        return row["id"], f"Khách mới {name} chưa được gửi tin.", InlineKeyboardButton(
            f"{number}. Gửi", callback_data=f"client:match:{row['id']}")
    if kind == "choice":
        client = db.get_client(row["id"], broker_id=broker_id)
        if not client:
            return None
        raw_name = client.get("name") or "khách chưa có tên"
        name = escape(raw_name)
        count = len(row.get("sent_listings") or [])
        button = (InlineKeyboardButton(f"{number}. Nhắc", callback_data=f"send2client:followup:{row['id']}")
                  if feat_premium.requires_tier(broker_id, "send2client")
                  else _client_button(row["id"], raw_name, number))
        return row["id"], f"Đã gửi {count} tin cho {name}, chưa biết khách chọn căn nào.", button
    if kind == "rented":
        # FLOWFIX-D F22: the client is already "Đã thuê" but no deal (commission) was recorded.
        name = escape(row.get("name") or "khách chưa có tên")
        return row["id"], f"Khách {name} đã thuê nhà nhưng chưa có giao dịch được ghi nhận.", InlineKeyboardButton(
            f"{number}. Ghi deal", callback_data="deal:new")
    if kind == "response":
        client = db.get_client(row["client_id"], broker_id=broker_id)
        if not client:
            return None
        raw_name = client.get("name") or "khách"
        name = escape(raw_name)
        # Yêu cầu liên môi giới (x2) xem đề xuất trên bảng ở mini app, như tin «Có môi giới phản hồi»;
        # mresp:view chỉ đọc phản hồi kiểu cũ nên báo «chưa có ai phản hồi» cho yêu cầu x2.
        if db.xbroker.is_xbroker_request(row["id"]):
            button = InlineKeyboardButton(f"{number}. Xem", web_app=WebAppInfo(url=webapp_url(f"/xbroker/board/{row['id']}")))
        else:
            button = InlineKeyboardButton(f"{number}. Xem", callback_data=f"mresp:view:{row['id']}")
        return row["id"], f"Yêu cầu tìm nhà cho {name} có {row['n_resp']} phản hồi chưa xem.", button
    client = db.get_client(row["id"], broker_id=broker_id)
    if not client:
        return None
    raw_name = client.get("name") or "khách chưa có tên"
    name = escape(raw_name)
    return row["id"], f"{name} đã hơn 3 ngày chưa được liên lạc.", _client_button(row["id"], raw_name, number)


def morning_parts(broker_id, now):
    """Trả về các mục backlog/tin cũ, cùng khóa ledger và nút nhanh."""
    from reminders.feat_reminders import three_day_bucket
    now_ts = vntime.to_ts(now)
    bucket = str(three_day_bucket(now.astimezone(vntime.VN_TZ).date()))
    response_rows = remind_backlog.unseen_match_responses(broker_id, now_ts)
    candidates = (
        ("response", response_rows),
        ("rented", remind_backlog.rented_clients_without_deal(broker_id, now_ts - 86400)),
        ("idle", remind_backlog.idle_new_clients(broker_id, now_ts - 2 * 86400)),
        ("choice", remind_backlog.clients_awaiting_choice(broker_id, now_ts - 2 * 86400)),
        ("stale", remind_backlog.drop_clients_booked_since_contact(
            broker_id, today.followup_clients_for(broker_id, limit=None, now=now_ts))[:20]),
    )
    response_refs = {}
    for response in response_rows:
        response_refs.setdefault(response.get("client_id"), []).append(
            f"response:{response['client_id']}")
    task_lines, task_buttons, task_keys, seen_clients = [], [], [], set()
    folded = 0
    for kind, rows in candidates:
        for row in rows:
            client_id = row.get("client_id") or row.get("id")
            ref_id = f"response:{client_id}" if kind == "response" else f"{kind}:{row['id']}"
            refs = [ref_id]
            if kind != "response":
                refs.extend(f"{candidate}:{client_id}"
                            for candidate in ("idle", "choice", "stale", "rented"))
                refs.extend(response_refs.get(client_id, []))
            if any(remindlog.exists("client_backlog", ref, bucket) for ref in refs):
                continue
            built = _line(kind, row, broker_id, len(task_lines) + 1)
            if built:
                if client_id in seen_clients:
                    continue
                seen_clients.add(client_id)
                if remind_budget.mention_count(broker_id, "client:%s" % client_id) >= 2:
                    folded += 1
                    task_keys.append(("client_backlog", ref_id, bucket))
                    continue
                task_lines.append(built[1])
                task_buttons.append(built[2])
                task_keys.append(("client_backlog", ref_id, bucket))

    sections = []
    if task_lines:
        numbered = [f"{i}. {line}" for i, line in enumerate(task_lines, 1)]
        if folded:
            numbered.append("• Còn %s việc cũ" % folded)
        sections.append(("📌 Việc khách hàng", numbered))
    elif folded:
        sections.append(("📌 Việc khách hàng", ["• Còn %s việc cũ" % folded]))
    if folded:
        task_buttons.append(InlineKeyboardButton(
            "Hôm nay", web_app=WebAppInfo(url=webapp_url("/dashboard"))))
    return sections, task_buttons, task_keys


async def run(rs, now):
    """Không gửi riêng lúc 09:30/10:00; phần này do bản tin 08:00 gọi."""
    return None
