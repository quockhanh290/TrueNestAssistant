"""Admin MVP metrics dashboard (/metrics).

Simple text dashboard proving the MVP works. Admin-only — Khanh uses it
to track brokers, matches, revenue and debts (công nợ cross-check).
"""
import html
import time

from telegram import Update
from telegram.ext import ContextTypes

from core import config
import db
import db.listing_rules as listing_rules

WINDOW_DAYS = 7


def _fmt_vnd(v):
    """Compact VND for dashboard: 2400000 -> '2.4tr', 150000 -> '150K'."""
    try:
        v = float(v or 0)
    except (TypeError, ValueError):
        return "0đ"
    if v >= 1_000_000_000:
        return f"{v / 1e9:.1f}".rstrip("0").rstrip(".") + "tỷ"
    if v >= 1_000_000:
        return f"{v / 1e6:.1f}".rstrip("0").rstrip(".") + "tr"
    if v >= 1_000:
        return f"{v / 1e3:.0f}K"
    return f"{v:.0f}đ"


async def cmd_metrics(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin-only /metrics — MVP dashboard for the last 7 days."""
    uid = update.effective_user.id
    if not config.ADMIN_TELEGRAM_ID:
        await update.message.reply_text("Chưa cấu hình admin (ADMIN_TELEGRAM_ID).")
        return
    if not config.is_admin(uid):
        _note_nonadmin(uid)
        await update.message.reply_text("Lệnh này chỉ dành cho admin ạ 😊")
        return

    since = time.time() - WINDOW_DAYS * 86400
    m = db.get_metrics_summary(since)

    per_broadcast = (m["match_reserve"] / m["match_broadcast"]
                     if m["match_broadcast"] else 0)

    lines = [
        f"📊 <b>TrueNest Metrics ({WINDOW_DAYS} ngày qua)</b>",
        "",
        "👥 <b>Broker:</b>",
        f"• Active: <b>{m['brokers_active']}</b>",
        f"• Mới: <b>{m['brokers_new']}</b>",
        f"• Tổng tin: <b>{m['listings_total']}</b>",
        "",
        "🤝 <b>Match:</b>",
        f"• Broadcast: <b>{m['match_broadcast']}</b>",
        f"• Reserve: <b>{m['match_reserve']}</b> ({per_broadcast:.1f}/broadcast)",
        f"• Submit: <b>{m['match_submit']}</b>",
        f"• Khách chọn: <b>{m['match_chosen']}</b>",
        "",
        "💰 <b>Doanh thu:</b>",
        "• Concierge: 0 job (chưa triển khai)",
        f"• Hoa hồng: <b>{m['deals_count']}</b> deal × "
        f"{_fmt_vnd(m['commission_total'])}",
    ]
    try:   # SMALLFIX 3 (COMMREC): fee the trial-mode TrueNest deals would have owed, statistics only
        from db.deal_source import pilot_fee_shadow
        shadow = pilot_fee_shadow(since=since)
        lines.append(f"• Phí lẽ ra phải trả (dùng thử): <b>{shadow['deals']}</b> deal — "
                     f"<b>{_fmt_vnd(shadow['total_vnd'])}</b>")
    except Exception:
        pass

    # ---- công nợ: per-broker list for bill cross-check ----
    if m["debts"]:
        total_debt = sum(d["total"] for d in m["debts"])
        lines.append(
            f"• Công nợ: <b>{len(m['debts'])}</b> broker — "
            f"{_fmt_vnd(total_debt)} (chưa thanh toán)"
        )
        for d in m["debts"][:10]:
            lines.append(
                f"  └ {html.escape(d['name'])}: "
                f"<b>{_fmt_vnd(d['total'])}</b> "
                f"({d['deals']} deal, quá hạn {d['days_overdue']} ngày)"
            )
    else:
        lines.append("• Công nợ: không có 🎉")

    lines += ["", "⚠️ <b>Cảnh báo:</b>"]
    if m["pending_confirm"]:
        by_broker = {}
        for p in m["pending_confirm"]:
            by_broker[p["broker_name"]] = by_broker.get(p["broker_name"], 0) + 1
        who = ", ".join(
            f"{html.escape(n)} ({c})" for n, c in list(by_broker.items())[:5]
        )
        lines.append(
            f"• {len(m['pending_confirm'])} deal cần xác nhận (30 ngày): {who}"
        )
    else:
        lines.append("• Không có deal nào cần xác nhận")
    if m["flagged_brokers"]:
        bits = []
        for f in m["flagged_brokers"][:5]:
            label = html.escape(f["name"])
            if f["banned"]:
                bits.append(f"{label} (BAN)")
            elif f["muted"]:
                bits.append(f"{label} (mute)")
            else:
                bits.append(f"{label} ({f['strikes']} strike)")
        lines.append(f"• Broker vi phạm: {', '.join(bits)}")
    else:
        lines.append("• Không có broker vi phạm")

    try:   # PHOTOFIX2: photos that used every retry (admin only; the photo itself is kept)
        from db import photo_retry
        failed = photo_retry.count_failed()
        if failed:
            lines += ["", f"🖼 Ảnh chưa lên máy chủ sau mọi lần thử: <b>{failed}</b>"]
    except Exception:
        pass

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


# ================================================== /baocao (17/10)
# Admin view of share-page reports from clients, with a "Gỡ phạt" button
# for each report whose automatic strike was applied.

REPORTS_SHOWN = 20
_UNPEN_PREFIX = "rpt:unpen:"
_PEN_PREFIX = "rpt:pen:"
_DISMISS_PREFIX = "rpt:dismiss:"


def _note_nonadmin(uid):
    """OPS2 06/12: count a non-admin typing an admin command (bot-ops alert from the 3rd in 10 minutes)."""
    try:
        from webapp import public_rate
        public_rate.note_nonadmin_command(uid)
    except Exception:
        pass


def _is_admin(uid):
    return config.is_admin(uid)


async def cmd_deallog(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin-only audit view for deal edits and deletions in the last 7 days."""
    if not _is_admin(update.effective_user.id):
        _note_nonadmin(update.effective_user.id)
        await update.message.reply_text("Lệnh này chỉ dành cho admin ạ 😊")
        return
    rows = db.audit_for_admin(time.time() - WINDOW_DAYS * 86400)
    if not rows:
        await update.message.reply_text("📭 7 ngày qua chưa có sửa hoặc xóa deal.")
        return
    groups = {}
    for row in rows:
        groups.setdefault(row["broker_id"], []).append(row)
    lines = ["📒 <b>Nhật ký deal — 7 ngày</b>"]
    for broker_id, entries in groups.items():
        broker = db.get_broker(broker_id) or {}
        name = html.escape(str(broker.get("display_name") or broker.get("username") or broker_id))
        edits = sum(r["action"] == "edit" for r in entries)
        deletes = sum(r["action"] == "delete" for r in entries)
        delta = sum((r["fee_new"] or 0) - (r["fee_old"] or 0) for r in entries)
        lines.append(f"\n👤 <b>{name}</b>: {edits} sửa, {deletes} xóa, chênh phí {delta:+,}đ")
        for r in entries[:10]:
            action = "ĐÃ XOÁ" if r["action"] == "delete" else f"{r['field']}: {r['old_value']} → {r['new_value']}"
            lines.append(f"• {db.vntime.fmt(r['at'], '%H:%M %d/%m')} — {action}")
    await update.message.reply_text("\n".join(lines)[:4000], parse_mode="HTML")


def _short(s, n=40):
    s = str(s or "")
    return s if len(s) <= n else s[:n - 1] + "…"


def _report_line(r):
    """One report as an HTML line; every user-supplied value is escaped."""
    from db import vntime
    p = r.get("listing_parsed") or {}
    title = listing_rules.listing_display_name(p)
    who = (r.get("broker_name") or
           (("@" + r["broker_username"]) if r.get("broker_username") else "")
           or str(r.get("broker_id")))
    reason = db.REPORT_REASON_VI.get(r.get("reason"), r.get("reason") or "?")
    token = r.get("token") or ""
    base = (getattr(config, "WEBAPP_URL", "") or "").rstrip("/")
    link_txt = html.escape(f"/s/{token[:8]}…")
    link = (f'<a href="{html.escape(base + "/s/" + token, quote=True)}">'
            f"{link_txt}</a>") if base else link_txt
    state = {
        "applied": "⚠️ đã phạt",
        "revoked": "↩️ đã gỡ phạt",
        "reserved": "⏳ chờ áp phạt",
    }.get(r.get("penalty"), "không phạt")
    return (
        f"#{int(r['id'])} · {vntime.fmt(r['created_at'], '%H:%M %d/%m')}\n"
        f"🏠 {html.escape(_short(title))} · 👤 {html.escape(_short(who, 30))}"
        f" (<code>{html.escape(str(r.get('broker_id')))}</code>)\n"
        f"Lý do: {html.escape(reason)} · Link: {link} · {state}")




def _baocao_message(page=0):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    reports = db.list_recent_reports(REPORTS_SHOWN)
    if not reports:
        return "📭 Chưa có báo cáo nào từ trang giới thiệu căn.", None
    per_page = 1
    page = max(0, min(int(page or 0), max(0, (len(reports) - 1) // per_page)))
    visible = reports[page * per_page:(page + 1) * per_page]
    text = "\n\n".join([f"🚩 <b>{len(reports)} báo cáo gần nhất — trang {page + 1}</b>"] +
                         [_report_line(r) for r in visible])
    rows = []
    for r in visible:
        rid = int(r["id"])
        if not r.get("reviewed"):
            rows.append([InlineKeyboardButton(f"⚠️ Phạt #{rid}", callback_data=f"{_PEN_PREFIX}{rid}"),
                         InlineKeyboardButton(f"✅ Bỏ qua #{rid}", callback_data=f"{_DISMISS_PREFIX}{rid}")])
        elif r.get("penalty") == "applied":
            rows.append([InlineKeyboardButton(f"↩️ Gỡ phạt #{rid}", callback_data=f"{_UNPEN_PREFIX}{rid}")])
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"rpt:page:{page - 1}"))
    if (page + 1) * per_page < len(reports):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"rpt:page:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    return text, InlineKeyboardMarkup(rows)


async def baocao_page_cb(update, ctx):
    q = update.callback_query
    await q.answer()
    text, kb = _baocao_message(int(q.data.rsplit(":", 1)[-1]))
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb,
                              disable_web_page_preview=True)


async def cmd_baocao(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin-only /baocao — newest share-page reports."""
    if not _is_admin(update.effective_user.id):
        _note_nonadmin(update.effective_user.id)
        await update.message.reply_text("Lệnh này chỉ dành cho admin ạ 😊")
        return
    text, kb = _baocao_message()
    await update.message.reply_text(text, parse_mode="HTML",
                                    reply_markup=kb,
                                    disable_web_page_preview=True)


async def baocao_unpen_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """rpt:unpen:<report_id> — admin takes back that report's strike."""
    q = update.callback_query
    if not _is_admin(q.from_user.id):
        await q.answer("Không có quyền.", show_alert=True)
        return
    try:
        rid = int((q.data or "")[len(_UNPEN_PREFIX):])
    except ValueError:
        await q.answer()
        return
    res = db.revoke_report_penalty(rid)
    if not res:
        await q.answer("Báo cáo này không còn lượt phạt để gỡ.",
                       show_alert=True)
        return
    await q.answer("Đã gỡ phạt ✓")
    tail = " Đã mở khoá đề xuất." if res["unlocked"] else ""
    await ctx.bot.send_message(
        q.from_user.id,
        f"↩️ Đã gỡ phạt báo cáo #{rid} cho môi giới"
        f" <code>{html.escape(str(res['broker_id']))}</code>:"
        f" còn {int(res['false_count'])} lượt phạt.{tail}",
        parse_mode="HTML")


async def baocao_decide_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Admin decides a queued public report: penalise or dismiss."""
    from db import share as share_db
    q = update.callback_query
    if not _is_admin(q.from_user.id):
        await q.answer("Không có quyền.", show_alert=True)
        return
    try:
        _, action, raw_id = (q.data or "").split(":", 2)
        report_id = int(raw_id)
    except (TypeError, ValueError):
        await q.answer()
        return
    if action == "dismiss":
        share_db.dismiss_listing_report(report_id)
        await q.answer("Đã bỏ qua báo cáo.")
    elif action == "pen":
        result = share_db.approve_listing_report_penalty(report_id)
        if not result:
            await q.answer("Báo cáo đã xử lý hoặc không thể phạt.", show_alert=True)
            return
        await q.answer("Đã phạt môi giới.")
    else:
        await q.answer()
