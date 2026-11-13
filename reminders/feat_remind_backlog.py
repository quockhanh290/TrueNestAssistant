"""Các phần nhắc việc và tin cũ được ghép vào bản tin buổi sáng."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
from html import escape
from telegram import InlineKeyboardButton, WebAppInfo

import db
from db import remind_backlog, remind_budget, remindlog, vntime
import db.today as today
import feat_premium
from utils import webapp_url


def _client_button(client_id, name):
    short = (name or "khách").strip()[:24]
    return InlineKeyboardButton(f"Mở {short}", callback_data=f"client:{client_id}:0:a:a")


def _line(kind, row, broker_id):
    if kind == "idle":
        client = db.get_client(row["id"], broker_id=broker_id)
        if not client:
            return None
        raw_name = client.get("name") or "khách chưa có tên"
        name = escape(raw_name)
        return row["id"], f"Khách mới {name} chưa được gửi tin.", InlineKeyboardButton(
            f"Gửi {raw_name[:24]}", callback_data=f"client:match:{row['id']}")
    if kind == "choice":
        client = db.get_client(row["id"], broker_id=broker_id)
        if not client:
            return None
        raw_name = client.get("name") or "khách chưa có tên"
        name = escape(raw_name)
        count = len(row.get("sent_listings") or [])
        button = (InlineKeyboardButton("Nhắc khách", callback_data=f"send2client:followup:{row['id']}")
                  if feat_premium.requires_tier(broker_id, "send2client")
                  else _client_button(row["id"], raw_name))
        return row["id"], f"Đã gửi {count} tin cho {name}, chưa biết khách chọn căn nào.", button
    if kind == "response":
        client = db.get_client(row["client_id"], broker_id=broker_id)
        if not client:
            return None
        raw_name = client.get("name") or "khách"
        name = escape(raw_name)
        return row["id"], f"Yêu cầu tìm nhà cho {name} có {row['n_resp']} phản hồi chưa xem.", InlineKeyboardButton(
            f"Xem {raw_name[:24]}", callback_data=f"mresp:view:{row['id']}")
    client = db.get_client(row["id"], broker_id=broker_id)
    if not client:
        return None
    raw_name = client.get("name") or "khách chưa có tên"
    name = escape(raw_name)
    return row["id"], f"{name} đã hơn 3 ngày chưa được liên lạc.", _client_button(row["id"], raw_name)


def morning_parts(broker_id, now):
    """Trả về các mục backlog/tin cũ, cùng khóa ledger và nút nhanh."""
    from feat_reminders import three_day_bucket
    now_ts = vntime.to_ts(now)
    bucket = str(three_day_bucket(now.astimezone(vntime.VN_TZ).date()))
    response_rows = remind_backlog.unseen_match_responses(broker_id, now_ts)
    candidates = (
        ("response", response_rows),
        ("idle", remind_backlog.idle_new_clients(broker_id, now_ts - 2 * 86400)),
        ("choice", remind_backlog.clients_awaiting_choice(broker_id, now_ts - 2 * 86400)),
        ("stale", today.followup_clients_for(broker_id, limit=20, now=now_ts)),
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
                            for candidate in ("idle", "choice", "stale"))
                refs.extend(response_refs.get(client_id, []))
            if any(remindlog.exists("client_backlog", ref, bucket) for ref in refs):
                continue
            built = _line(kind, row, broker_id)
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
