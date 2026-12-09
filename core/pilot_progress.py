"""PILOTTRACK (Khanh 06/12): how far each trial broker of the test group got through the things to try.

ONE declarative table, TASKS, drives everything: the admin screen /v3/admin/pilot (webapp/api_admin.py) and the line of
the ops morning report (tgkit/ops_report.py) both call progress() and nothing else, so the two never count two ways.
Adding a task = adding one Task(...) entry; the screen and the report read the list (code, label, unit, queries).

A task with queries=() cannot be measured from the database: it is shown as «không đo được tự động», never guessed,
and is not part of the x/N count (N = the tasks that are measured).

Each query returns (count, first_ts) for one broker id (the only parameter). A missing table means the feature never
ran on this database, so it counts as 0; any other database error marks the task «không đọc được» for that broker.

Members: brokers whose last getChatMember answer recorded by GROUPGATE (db.group_status) says «in the group». A group
member who never wrote to the bot was never asked, so he is not in this list; the Telegram member count (which also
counts the admin and the bots) is read separately by member_count() and may be None.
"""
import json
import logging
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import namedtuple
from contextlib import closing

log = logging.getLogger("pilot_progress")

Task = namedtuple(
    "Task", "code label unit queries how manual short broker_label broker_how action_label action",
    defaults=("", "", "", "", "", ""),
)
# short: <= 3 words shown to the reader (the list row says which tasks are still missing); codes stay internal.


def _t(code, label, short, unit, queries, how, manual=""):
    return Task(code, label, unit, queries, how, manual, short)


# manual: the part of a measured task that only a human can tell (shown under the task, never counted).
# Queries use ? (or ?1 when the broker id appears several times); the only parameter is the broker id.

# Source of the list: docs/pilot/ke-hoach-moi-moi-gioi-2026-12-06.md section 4.2 (T1-T8).
TASKS = (
    _t("T1", "Chuyển tiếp bài đăng vào bot", "chuyển bài", "căn",
         ("SELECT COUNT(*), MIN(created_at) FROM tg_listings WHERE broker_id = ?",),
         "Căn đã tạo từ bài môi giới gửi (mọi kênh)"),
    _t("T2", "Bấm «Đúng rồi» hoặc sửa thẻ căn", "xác nhận thẻ", "lần",
         ("SELECT COUNT(*), MIN(e.created_at) FROM tg_events e JOIN tg_listings l ON l.id = e.listing_id"
          " WHERE l.broker_id = ? AND e.changed_by NOT IN ('admin', 'system')"
          " AND ((e.old_status IN ('draft', 'pending_info') AND e.new_status = 'submitted')"
          " OR e.old_status LIKE 'edit:%')",),
         "Thẻ nháp được xác nhận lưu, hoặc một trường của căn được sửa"),
    _t("T3", "Nhập khách đang tìm", "nhập khách", "khách",
         ("SELECT COUNT(*), MIN(created_at) FROM clients WHERE broker_id = ?",),
         "Khách môi giới đã nhập"),
    _t("T4", "Gửi link /s/ cho khách", "gửi link", "link",
         ("SELECT COUNT(*), MIN(created_at) FROM share_pages WHERE broker_id = ?",),
         "Link chia sẻ đã tạo (không biết gửi qua kênh nào)"),
    _t("T5", "Thử đặt lịch xem", "đặt lịch", "lịch",
         ("SELECT COUNT(*), MIN(created_at) FROM viewings WHERE broker_id = ?",
          "SELECT COUNT(*), MIN(created_at) FROM share_bookings WHERE broker_id = ?"),
         "Lịch xem môi giới ghi, hoặc khách đặt từ link /s/"),
    _t("T6", "Đăng tìm liên môi giới", "liên môi giới", "lần",
         ("SELECT COUNT(*), MIN(created_at) FROM match_requests WHERE broker_id = ?",),
         "Yêu cầu tìm căn gửi các môi giới khác"),
    _t("T7", "Nối Zalo hoặc WhatsApp", "nối Zalo", "kênh",
         ("SELECT COUNT(*), MIN(linked_at) FROM zalo_links WHERE telegram_id = ?",
          "SELECT COUNT(*), MIN(linked_at) FROM wa_links WHERE telegram_id = ?"),
         "Tài khoản Zalo/WhatsApp đã nối với bot"),
    _t("T8", "Trả lời phản hồi", "trả lời hỏi", "câu",
         ("SELECT COUNT(*), MIN(answered_at) FROM pilot_feedback WHERE broker_id = ? AND answered_at IS NOT NULL",),
         "Câu hỏi dùng thử đã được môi giới trả lời"),
    # T9-T15: Khanh 06/12 (review-06-12/danh-sach-tinh-nang-mg.md of the coordinator); tables checked against db/*.py.
    _t("T9", "Trang môi giới cá nhân /m/", "trang /m/", "trang",
         ("SELECT COUNT(*), MIN(p.created_at) FROM broker_pages p WHERE p.broker_id = ?1 AND ("
          "EXISTS (SELECT 1 FROM broker_page_views v WHERE v.broker_id = ?1 AND v.views > 0)"
          " OR EXISTS (SELECT 1 FROM share_bookings b JOIN broker_page_share s ON s.token = b.token"
          " WHERE s.broker_id = ?1))",),
         "Có trang /m/ và trang có lượt mở hoặc lịch đặt từ /m/ (lượt mở có thể gồm chính môi giới)"),
    _t("T10", "Ghi kết quả buổi xem hoặc ghi deal", "ghi kết quả", "lần",
         ("SELECT COUNT(*), MIN(updated_at) FROM viewings WHERE broker_id = ? AND status = 'done'",
          "SELECT COUNT(*), MIN(at) FROM deal_outcomes WHERE broker_id = ?",
          "SELECT COUNT(*), MIN(created_at) FROM deals WHERE broker_id = ?"),
         "Lịch xem ghi xong, kết quả từng căn của lịch khách TrueNest, hoặc deal đã ghi"),
    _t("T11", "Thêm bot vào nhóm Telegram của môi giới", "bot vào nhóm", "lần",
         ("SELECT COUNT(*), MIN(added_at) FROM group_memberships WHERE broker_id = ?",
          "SELECT COUNT(*), MIN(seen_at) FROM group_post_seen WHERE broker_id = ?"),
         "Môi giới thêm bot vào nhóm, hoặc bot đã đọc bài của họ trong nhóm"),
    _t("T12", "Gửi lại căn cũ để cập nhật", "gửi lại căn", "lần",
         ("SELECT COUNT(*), MIN(created_at) FROM listing_duplicate_holds WHERE broker_id = ?",),
         "Bot nhận ra bài gửi lại trùng căn đã có và hỏi môi giới",
         "Môi giới chọn cập nhật hay giữ riêng: chưa tách được"),
    _t("T13", "Nhận tin căn hợp khách", "tin căn hợp", "tin",
         ("SELECT COUNT(*), MIN(sent_at) FROM reminder_log WHERE broker_id = ? AND kind = 'listing_match'"
          " AND status = 'sent'",
          "SELECT COUNT(*), MIN(sent_at) FROM match_notifications WHERE broker_id = ?"),
         "Bot đã báo căn mới hợp khách của môi giới, hoặc yêu cầu tìm căn hợp căn của họ",
         "Môi giới có mở tin hay không: không đo được"),
    _t("T14", "Nhận bản tin sáng và nhắc lịch xem", "bản tin sáng", "tin",
         ("SELECT COUNT(*), MIN(sent_at) FROM reminder_log WHERE broker_id = ? AND status = 'sent'"
          " AND kind IN ('morning_brief', 'digest_midday', 'digest_evening', 'viewing_pre')",),
         "Bot đã gửi bản tin sáng/trưa/tối hoặc tin nhắc trước giờ xem",
         "Nhận xét của môi giới: phản hồi tay, không đo được"),
    _t("T15", "Cài mặc định đăng căn (/macdinh)", "cài mặc định", "mục",
         ("SELECT COUNT(*), MIN(updated_at) FROM broker_listing_defaults WHERE broker_id = ?",),
         "Số mục mặc định môi giới đã đặt"),
)

# Broker-facing strings are owner-approved verbatim in cau-chu.md section 1.
_BROKER_TASKS = {
    "T1": ("Chuyển tiếp bài đăng vào bot", "Chuyển tiếp một bài cho thuê từ Zalo hoặc Telegram vào chat bot.", "Mở bot", "bot"),
    "T2": ("Xác nhận hoặc sửa thẻ căn", "Bấm «Đúng rồi» dưới thẻ căn bot gửi, hoặc sửa một mục của căn.", "Xem căn", "/listings"),
    "T3": ("Nhập một khách đang tìm căn", "Thêm khách và nhu cầu: khu vực, giá, số phòng ngủ.", "Thêm khách", "/clients/new"),
    "T4": ("Gửi link căn cho khách", "Chọn căn rồi bấm Chia sẻ để tạo link gửi khách.", "Chọn căn", "/listings"),
    "T5": ("Đặt một lịch xem", "Ghi lịch xem cho khách. Muốn thử phía khách: mở link căn bằng trình duyệt điện thoại, không cần Telegram.", "Đặt lịch", "/viewings/new"),
    "T6": ("Đăng tìm căn với môi giới khác", "Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. Cần một môi giới thử khác cùng làm.", "Đăng tìm", "/xbroker"),
    "T7": ("Liên kết Zalo hoặc WhatsApp", "Liên kết để chuyển tiếp bài từ Zalo hoặc WhatsApp về bot.", "Liên kết", "/settings/bridges"),
    "T8": ("Trả lời câu hỏi của TrueNest", "Bot hỏi vào ngày 1, 3 và 7. Bấm nút trả lời hoặc gõ vài chữ.", "Mở bot", "bot"),
    "T9": ("Mở trang môi giới cá nhân", "Trang gom các căn đang cho thuê của {you}. Tự mở link bằng trình duyệt điện thoại và đặt thử một lịch.", "Mở trang", "/settings/kho"),
    "T10": ("Ghi kết quả buổi xem hoặc giao dịch", "Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. Ghi «đã xem» được từ 15 phút trước giờ hẹn.", "Ghi kết quả", "/viewings"),
    "T11": ("Thêm bot vào nhóm Telegram của {you}", "Bot đọc bài {you} đăng trong nhóm và tự lưu căn.", "Thêm bot", "startgroup"),
    "T12": ("Gửi lại một căn cũ để cập nhật", "Chuyển tiếp lại bài của căn đã có (ví dụ đổi giá), bot sẽ hỏi có cập nhật không.", "Mở bot", "bot"),
    "T13": ("Nhận tin căn phù hợp với khách", "Nhập khách đủ khu vực, giá, số phòng ngủ: bot báo ngay các căn phù hợp {you} đang có, và báo tiếp khi có căn mới.", "Xem khách", "/clients"),
    "T14": ("Nhận bản tin sáng và nhắc lịch xem", "Bot gửi bản tin mỗi sáng và nhắc trước giờ xem.", "Bật nhắc", "/profile/notifications"),
    "T15": ("Cài mặc định khi đăng căn", "Đặt sẵn cọc, thuê tối thiểu, thú cưng để bot khỏi hỏi lại.", "Cài đặt", "/settings/defaults"),
}
TASKS = tuple(t._replace(broker_label=_BROKER_TASKS[t.code][0], broker_how=_BROKER_TASKS[t.code][1],
                         action_label=_BROKER_TASKS[t.code][2], action=_BROKER_TASKS[t.code][3]) for t in TASKS)



def broker_text(text, pronoun):
    """Fill the {you} placeholder of an approved broker sentence with the broker's own word (db.brokers.broker_pronoun)."""
    return str(text or "").replace("{You}", str(pronoun).capitalize()).replace("{you}", str(pronoun))


NUDGE_ORDER = ("T1", "T2", "T3", "T4", "T5", "T7", "T11", "T6", "T10", "T15", "T9", "T12")


def nudge_pick(marks):
    """At most three unfinished broker tasks, in owner-approved Q8 order."""
    states = {m.get("code"): m.get("status") for m in (marks or []) if isinstance(m, dict)}
    return [code for code in NUDGE_ORDER if states.get(code) != "done"][:3]

UNMEASURED_VI = "không đo được tự động"


def measured_tasks(tasks=None):
    return [t for t in (TASKS if tasks is None else tasks) if t.queries]


def _connect(path):
    from db.core import connect
    return connect(path)


def _missing_table(exc):
    return isinstance(exc, sqlite3.OperationalError) and "no such table" in str(exc).lower()


def _measure(conn, task, broker_id):
    """{"status": done|todo|unmeasured|error, "count", "first_at"} for one broker and one task."""
    if not task.queries:
        return {"status": "unmeasured", "count": None, "first_at": None}
    count, first = 0, None
    for sql in task.queries:
        try:
            row = conn.execute(sql, (int(broker_id),)).fetchone()
        except Exception as exc:  # noqa: BLE001
            if _missing_table(exc):
                continue
            log.warning("pilot_progress: %s unreadable for a broker: %s", task.code, exc)
            return {"status": "error", "count": None, "first_at": None}
        n, ts = (row[0] or 0, row[1]) if row is not None else (0, None)
        count += int(n)
        if ts is not None and (first is None or float(ts) < first):
            first = float(ts)
    return {"status": "done" if count > 0 else "todo", "count": count, "first_at": first}


def _members(conn):
    try:
        return [dict(r) for r in conn.execute(
            "SELECT s.broker_id AS broker_id, s.checked_at AS checked_at, b.user_id AS known,"
            " b.display_name AS display_name, b.name AS name, b.username AS username, b.created_at AS opened_at"
            " FROM broker_group_status s LEFT JOIN brokers b ON b.user_id = s.broker_id"
            " WHERE s.in_group = 1 AND s.broker_id > 0"
            " ORDER BY COALESCE(b.created_at, s.checked_at), s.broker_id")]
    except Exception as exc:  # noqa: BLE001
        if _missing_table(exc):
            return []
        raise


def progress(path=None, tasks=None):
    """The whole picture for the screen and the report. Raises only when the member list itself is unreadable."""
    tasks = TASKS if tasks is None else tasks
    n = len(measured_tasks(tasks))
    brokers = []
    with closing(_connect(path)) as conn:
        for m in _members(conn):
            bid = int(m["broker_id"])
            opened = m["known"] is not None
            marks = []
            for t in tasks:
                mark = _measure(conn, t, bid) if opened else {"status": "nodata", "count": None, "first_at": None}
                marks.append(dict(mark, code=t.code))
            done = sum(1 for x in marks if x["status"] == "done")
            brokers.append({
                "broker_id": bid,
                "name": (m["display_name"] or m["name"] or (("@" + m["username"]) if m["username"] else "")
                         or "Môi giới " + str(bid)[-3:]),
                "username": m["username"] or "",
                "opened_at": m["opened_at"] if opened else None,
                "checked_at": m["checked_at"],
                "done": done,
                "all_done": opened and n > 0 and done == n,
                "tasks": marks,
            })
        funnel = _funnel(conn, [b["broker_id"] for b in brokers if b["opened_at"] is not None], path)
    return {
        "tasks": [{"code": t.code, "label": t.label, "short": t.short or t.label, "unit": t.unit, "how": t.how, "manual": t.manual,
                   "measured": bool(t.queries)} for t in tasks],
        "measured_n": n,
        "brokers": brokers,
        "totals": {"members_known": len(brokers),
                   "opened": sum(1 for b in brokers if b["opened_at"] is not None),
                   "all_done": sum(1 for b in brokers if b["all_done"])},
        "funnel": funnel,
    }


def _funnel(conn, opened_ids, path=None):
    """Where people stop before T1 (not a broker task): the group gate and the Terms consent gate.
    gate_out: brokers whose last getChatMember answer is «not in the group» (refused at the door, or left).
    terms_pending: members who opened Daisy without accepting the current Terms + Privacy; None = consent gate off."""
    try:
        gate_out = conn.execute("SELECT COUNT(*) FROM broker_group_status WHERE in_group = 0 AND broker_id > 0"
                                ).fetchone()[0]
    except Exception as exc:  # noqa: BLE001
        if not _missing_table(exc):
            raise
        gate_out = 0
    from db import consent
    if not consent.enabled(path):
        return {"gate_out": int(gate_out), "terms_pending": None}
    from core import config
    pending = 0
    for bid in opened_ids:
        if config.is_admin(bid):
            continue
        try:
            docs = {r[0] for r in conn.execute(
                "SELECT doc FROM broker_consent WHERE broker_id = ? AND ((doc = 'tos' AND version = ?)"
                " OR (doc = 'privacy' AND version = ?))", (bid, consent.TOS_VERSION, consent.PRIVACY_VERSION))}
        except Exception as exc:  # noqa: BLE001
            if not _missing_table(exc):
                raise
            docs = set()
        if docs != {"tos", "privacy"}:
            pending += 1
    return {"gate_out": int(gate_out), "terms_pending": pending}


def detail(broker_id, path=None, tasks=None, require_member=True):
    """Progress for one broker; by default retain the admin view's member restriction."""
    data = progress(path, tasks)
    one = [b for b in data["brokers"] if b["broker_id"] == int(broker_id)]
    if not one and not require_member:
        selected = TASKS if tasks is None else tasks
        with closing(_connect(path)) as conn:
            row = conn.execute("SELECT user_id,display_name,name,username,created_at FROM brokers WHERE user_id=?",
                               (int(broker_id),)).fetchone()
            if not row:
                return None
            marks = [dict(_measure(conn, task, int(broker_id)), code=task.code) for task in selected]
        n = len(measured_tasks(selected))
        done = sum(1 for mark in marks if mark["status"] == "done")
        one = [{"broker_id": int(broker_id), "name": row["display_name"] or row["name"] or "",
                "username": row["username"] or "", "opened_at": row["created_at"], "checked_at": time.time(),
                "done": done, "all_done": n > 0 and done == n, "tasks": marks}]
    if not one:
        return None
    return {"tasks": data["tasks"], "measured_n": data["measured_n"], "broker": one[0]}


def broker_view(broker_id, path=None):
    """The filtered, broker-facing progress envelope shared by HTTP surfaces."""
    from db import gate
    if not gate.pilot_mode_status(path).get("enabled"):
        return {"on": False}
    data = detail(broker_id, path=path, require_member=False)
    if not data:
        return {"on": True, "checked_at": time.time(), "done": 0,
                "total": len(measured_tasks()), "tasks": []}
    marks = {m["code"]: m for m in data["broker"]["tasks"]}
    from db import brokers as _brokers
    pn = _brokers.broker_pronoun(broker_id, path=path)
    tasks = []
    for task in TASKS:
        mark = marks[task.code]
        # label_tpl / how_tpl: the same sentences before {you} is filled in, so the app can translate the template
        # (BROKER-EN 09/12) and then fill "you"; the Vietnamese app keeps showing label / how.
        tasks.append({"code": task.code, "label": broker_text(task.broker_label, pn), "how": broker_text(task.broker_how, pn),
                      "label_tpl": task.broker_label, "how_tpl": task.broker_how,
                      "action_label": task.action_label, "action": task.action,
                      "status": mark["status"], "count": mark["count"], "unit": task.unit,
                      "first_at": mark["first_at"]})
    return {"on": True, "checked_at": data["broker"]["checked_at"],
            "done": data["broker"]["done"], "total": data["measured_n"], "tasks": tasks}


def broker_summary(broker_id, path=None):
    """Small Q1 counter for the home hub, counted by the same source as broker_view()."""
    view = broker_view(broker_id, path=path)
    return {key: view[key] for key in ("on", "done", "total") if key in view}


# ------------------------------------------------------------------ Telegram member count (optional)
MEMBER_COUNT_TTL = 300
HTTP_TIMEOUT = 4
_count_lock = threading.Lock()
_count_cache = {}   # chat -> (value, at)


def _fetch_count(chat):
    from core import config
    token = config.BOT_TOKEN
    if not token:
        raise RuntimeError("no bot token")
    url = ("https://api.telegram.org/bot%s/getChatMemberCount?%s"
           % (token, urllib.parse.urlencode({"chat_id": chat})))
    try:
        with urllib.request.urlopen(url, timeout=HTTP_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError("HTTP %s" % e.code) from None
    if not body.get("ok"):
        raise RuntimeError(str(body.get("description") or "telegram error"))
    return int(body["result"])


def member_count(fetch=None, chat=None, now=None):
    """Telegram's member count of the test group (admin and bots included), or None (no group set / call failed)."""
    from core import group_gate
    chat = group_gate.group_id() if chat is None else chat
    if chat is None:
        return None
    now = time.time() if now is None else now
    with _count_lock:
        hit = _count_cache.get(chat)
    if hit is not None and now - hit[1] < MEMBER_COUNT_TTL:
        return hit[0]
    try:
        value = int((fetch or _fetch_count)(chat))
    except Exception as exc:  # noqa: BLE001 - the screen and the report go on without it
        log.warning("pilot_progress: member count unreadable: %s", exc)
        return None
    with _count_lock:
        _count_cache[chat] = (value, now)
    return value


def clear_count_cache():
    with _count_lock:
        _count_cache.clear()


def group_state():
    """'off' (switch off), 'no_group' (on, no valid chat id) or 'on'."""
    from core import group_gate
    if not group_gate.enabled():
        return "off"
    return "on" if group_gate.group_id() is not None else "no_group"


# ------------------------------------------------------------------ the morning report line
def report_lines(path=None, fetch=None):
    """1-2 lines for the ops morning report. Never raises: a failure becomes «không đọc được số nhóm»."""
    try:
        state = group_state()
        if state == "no_group":
            return ["• Nhóm thử nghiệm: chưa cấu hình mã nhóm"]
        data = progress(path)
    except Exception:  # noqa: BLE001
        log.warning("pilot_progress: report line failed", exc_info=True)
        return ["• Nhóm thử nghiệm: không đọc được số nhóm"]
    t, n = data["totals"], data["measured_n"]
    count = None
    if state == "on":
        try:
            count = member_count(fetch=fetch)
        except Exception:  # noqa: BLE001
            count = None
    head = ("%d thành viên (Telegram)" % count) if count is not None else "không đọc được số thành viên"
    lines = ["• Nhóm thử nghiệm: %s · %d đã mở Daisy · %d làm đủ %d việc đo được"
             % (head, t["opened"], t["all_done"], n)]
    f = data.get("funnel") or {}
    terms = ("không áp dụng (cổng đồng ý đang tắt)" if f.get("terms_pending") is None
             else "%d chưa đồng ý" % f["terms_pending"])
    lines.append("• Kẹt trước khi bắt đầu: %d ở cổng nhóm · Điều khoản: %s" % (f.get("gate_out", 0), terms))
    if state == "off":
        lines.append("• Cổng nhóm đang tắt: số trên chỉ gồm môi giới đã được kiểm khi cổng còn bật")
    return lines
