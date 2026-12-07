"""HOTRO 07/12: yêu cầu hỗ trợ của môi giới (câu hỏi, khiếu nại, báo lỗi) - bảng chỉ thêm dòng + luật, không Telegram, không HTTP.

Đặc tả: review-06-12/hotro-dac-ta.md (mục 2, 3, 5) + quyết định Khanh 07/12 (gộp «Báo lỗi» PILOTBUG, trần 10/2/1).
- support_tickets: đầu yêu cầu, chỉ INSERT. support_events: mọi việc xảy ra với yêu cầu, chỉ INSERT.
- Trạng thái hiện tại = sự kiện kind='status' mới nhất (không cột nào bị UPDATE). Trigger chặn UPDATE/DELETE cả hai bảng.
- Báo lỗi PILOTBUG (pilot_bug_reports) được chép sang yêu cầu một lần (legacy_bug_id UNIQUE), mỗi lần migrate.
- Nội dung yêu cầu không qua AI. Ngày tính theo giờ Việt Nam (db.vntime).
Câu chữ S*/O* = mục 5 của đặc tả, Khanh duyệt nguyên văn 07/12.
"""
import datetime as dt
import json
import sqlite3
import time
from contextlib import closing

from . import core, vntime

# ---------------------------------------------------------------- 5.1 danh mục (khoá, tên, dòng phụ)
CATEGORIES = (
    ("dang_can", "Đăng căn và ảnh", "Bot đọc sai giá, địa chỉ; mất ảnh, ghép nhầm căn"),
    ("khach", "Khách và căn phù hợp", "Báo căn không hợp, bỏ sót căn hợp"),
    ("lich", "Lịch xem và nhắc", "Sai giờ, nhắc sai, không nhắc"),
    ("gui_can", "Gửi căn cho khách", "Link căn, trang môi giới cá nhân"),
    ("lien_mg", "Tìm căn với môi giới khác", "Đăng tìm, báo căn, xin coi căn"),
    ("goi", "Gói, phí và thanh toán", "Premium, phí giao dịch, hoá đơn"),
    ("khoa", "Tài khoản bị khoá", "Bị khoá hoặc tạm khoá, xin mở lại"),
    ("bot", "Bot Daisy trả lời sai hoặc im lặng", "Bot không trả lời, trả lời chậm, hiểu sai"),
    ("cau", "Cầu Zalo / WhatsApp", "Liên kết, bài không về bot"),
    ("app", "Mini app hiển thị sai", "Sai số, sai chữ, màn trống, nút không bấm được"),
    ("khac", "Câu hỏi hoặc góp ý khác", "Không thuộc các mục trên"),
)
CAT_NAME = {k: n for k, n, _ in CATEGORIES}
# Danh mục «lỗi»: đóng yêu cầu thì hỏi kết quả Đã sửa / Không phải lỗi (mục 2.5, O8). Gói, khoá, câu hỏi khác thì không.
BUG_CATEGORIES = frozenset({"dang_can", "khach", "lich", "gui_can", "lien_mg", "bot", "cau", "app"})
# PILOTBUG -> yêu cầu: danh mục báo lỗi cũ sang danh mục mới gần nhất.
LEGACY_CATEGORY = {"bot_read": "dang_can", "photo": "dang_can", "match": "khach", "viewing": "lich", "app": "app",
                   "silent": "bot", "bridge": "cau", "pay": "goi", "other": "khac"}

# A5: nhãn trạng thái. Khoá hiển thị = outcome (fixed/notbug) khi yêu cầu đóng có kết quả, không thì status.
STATUSES = ("new", "doing", "replied", "closed")
STATUS_NAME = {"new": "Mới", "doing": "Đang xử lý", "replied": "Đã trả lời", "closed": "Đã đóng",
               "fixed": "Đã sửa", "notbug": "Không phải lỗi"}
OUTCOMES = ("fixed", "notbug")

# 3.1 trần (ngày giờ VN, chung bot + mini app)
LIMITS_NORMAL = {"per_day": 10, "open": None, "followups": 10}
LIMITS_BANNED = {"per_day": 2, "open": 1, "followups": 3}
LIMITS_OUTSIDE = {"per_day": 2, "open": None, "followups": 10}       # Khanh 07/12: ngoài nhóm thử 2 yêu cầu/ngày
MAX_PHOTOS = 3
TEXT_MIN, TEXT_MAX = 5, 2000
AUTO_CLOSE_DAYS = 7
WAIT_SECONDS = 600


class SupportError(ValueError):
    def __init__(self, code, error_vi="", status=400, **extra):
        super().__init__(code)
        self.code, self.error_vi, self.status, self.extra = code, error_vi, status, extra


def _cap(p):
    return p[:1].upper() + p[1:]


# ---------------------------------------------------------------- câu chữ (mục 5.2, 5.4) - một chỗ cho bot và web
def _ops_o2(so):
    """O2: câu bot ops gửi Khanh (quản trị), không phải xưng hô với môi giới."""
    return f"Trả lời yêu cầu #{so}: anh gõ câu trả lời bằng cách trả lời tin này. Em gửi nguyên văn cho môi giới."


def text(code, pn=None, **kw):
    """Câu S*/O* nguyên văn (Khanh duyệt 07/12). pn = xưng hô (db.brokers.broker_pronoun); None = xưng hô mặc định."""
    if pn is None:
        from .brokers import broker_pronoun
        pn = broker_pronoun(broker={})
    P = _cap(pn)
    n, so, cat = kw.get("n"), kw.get("so"), kw.get("cat", "")
    return {
        "L1": "Hỏi hoặc báo lỗi cho TrueNest",
        "L2": "Gửi câu hỏi, khiếu nại hoặc báo lỗi. TrueNest trả lời qua bot và trong mục Hỗ trợ của app.",
        "S1": f"{P} cần hỗ trợ về việc gì? Chọn một mục bên dưới.",
        "S2": f"Mục: {cat}. {P} gõ một tin kể việc cần hỗ trợ, gửi kèm tối đa 3 ảnh nếu có. Gõ /huy để bỏ.",
        "S2b": (f"Tài khoản của {pn} đang bị khoá. {P} gõ một tin nói lý do {pn} cho rằng đây là nhầm lẫn, gửi kèm "
                f"ảnh nếu có. TrueNest sẽ xem và trả lời qua bot. Gõ /huy để bỏ."),
        "S3": f"Em đã nhận {n} ảnh. {P} gõ thêm một tin mô tả để em gửi yêu cầu.",
        "S4": f"Em đã gửi yêu cầu #{so} ({cat}) cho TrueNest. Có trả lời em sẽ nhắn {pn} ngay tại đây.",
        "S5": f"Yêu cầu hỗ trợ chưa gửi nên em đã hủy. Cần thì {pn} gõ /hotro lại nhé.",
        "S6": "Đã hủy yêu cầu hỗ trợ.",
        "S7": f"💬 TrueNest trả lời yêu cầu #{so} ({cat}):\n«{kw.get('reply', '')}»",
        "S8": f"{P} gõ một tin hỏi thêm về yêu cầu #{so}, em gửi tiếp cho TrueNest.",
        "S8b": f"Em đã gửi thêm vào yêu cầu #{so}.",
        "S9": f"Đã đóng yêu cầu #{so}. Cảm ơn {pn}!",
        "S10": f"Yêu cầu #{so} ({cat}) đã đóng. Cần hỏi tiếp thì {pn} gõ /hotro.",
        "S11": (f"Hôm nay {pn} đã gửi {n} yêu cầu, đủ mức trong ngày. TrueNest vẫn đang xem các yêu cầu đã gửi; "
                f"mai {pn} gửi thêm được."),
        "S11b": f"{P} đã có yêu cầu #{so} đang chờ TrueNest trả lời. Có trả lời em sẽ nhắn {pn} ngay.",
        "S12": f"Em chưa lưu được yêu cầu, {pn} gửi lại tin vừa rồi giúp em nhé.",
        "S13": f"Hỗ trợ chỉ mở trong Telegram: {pn} gõ /hotro trong chat với bot TrueNest.",
        "S14": (f"🚫 Tài khoản của {pn} đã bị khoá do vi phạm nhiều lần. Nếu {pn} cho rằng đây là nhầm lẫn, "
                f"gõ /hotro để gửi yêu cầu cho TrueNest."),
        "S16": "Tài khoản đang bị khoá hoặc tạm khoá, chưa thao tác này được. Gõ /hotro trong chat bot để được hỗ trợ.",
        "A13": f"Chưa gửi được yêu cầu vì mất kết nối. Nội dung vẫn giữ nguyên, {pn} bấm Gửi lại.",
        "A14": f"Hôm nay {pn} đã gửi đủ {n} yêu cầu. Mai {pn} gửi thêm được.",
        "O2": _ops_o2(so),
        "O3": f"Đã gửi trả lời yêu cầu #{so} cho {kw.get('name', '')}.",
        "O5": f"Không gửi được trả lời yêu cầu #{so} cho {kw.get('name', '')}: {kw.get('reason', '')}. Yêu cầu vẫn được lưu.",
        "O6": f"{kw.get('name', '')} · mã {kw.get('bid', '')} đã chạm trần {n} yêu cầu hôm nay; tin sau không mở yêu cầu mới.",
        "O7": f"Hỗ trợ: {n} mới · {kw.get('m', 0)} đang xử lý · {kw.get('k', 0)} chưa báo được",
        "O8": f"Đóng yêu cầu #{so} với kết quả:",
        "O9": f"Đã chuyển yêu cầu #{so} sang «{kw.get('status', '')}».",
    }[code]


# Nút (bot + ops)
BTN_OPEN_APP = "📱 Mở trong app"
BTN_CANCEL = "Hủy"
BTN_SEE = "📱 Xem yêu cầu"
BTN_MORE = "💬 Hỏi thêm"
BTN_DONE = "✅ Đã xong"
BTN_SUPPORT = "Hỗ trợ"
OPS_REPLY, OPS_DOING, OPS_CLOSE, OPS_OPEN = "✍️ Trả lời", "Đang xử lý", "Đóng yêu cầu", "📱 Mở yêu cầu"
OPS_FIXED, OPS_NOTBUG, OPS_CLOSEONLY = "Đã sửa", "Không phải lỗi", "Chỉ đóng"


# ---------------------------------------------------------------- bảng
def migrate(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS support_tickets (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          broker_id INTEGER NOT NULL,
          category TEXT NOT NULL,
          source TEXT NOT NULL CHECK (source IN ('bot','webapp')),
          was_banned INTEGER NOT NULL DEFAULT 0,
          screen TEXT,
          last_bot_msg TEXT,
          recent_actions TEXT NOT NULL DEFAULT '[]',
          version TEXT NOT NULL DEFAULT '',
          created_at REAL NOT NULL,
          legacy_bug_id INTEGER UNIQUE
        );
        CREATE INDEX IF NOT EXISTS idx_support_tickets_broker ON support_tickets(broker_id, created_at DESC);
        CREATE TABLE IF NOT EXISTS support_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          ticket_id INTEGER NOT NULL REFERENCES support_tickets(id),
          at REAL NOT NULL,
          actor TEXT NOT NULL CHECK (actor IN ('broker','admin','system')),
          kind TEXT NOT NULL CHECK (kind IN ('open','message','reply','status','notify_ok','notify_fail')),
          text TEXT NOT NULL DEFAULT '',
          photos TEXT NOT NULL DEFAULT '[]',
          status TEXT,
          outcome TEXT,
          source TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_support_events_ticket ON support_events(ticket_id, id);
        CREATE TRIGGER IF NOT EXISTS support_tickets_no_update BEFORE UPDATE ON support_tickets
          BEGIN SELECT RAISE(ABORT, 'support_tickets is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS support_tickets_no_delete BEFORE DELETE ON support_tickets
          BEGIN SELECT RAISE(ABORT, 'support_tickets is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS support_events_no_update BEFORE UPDATE ON support_events
          BEGIN SELECT RAISE(ABORT, 'support_events is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS support_events_no_delete BEFORE DELETE ON support_events
          BEGIN SELECT RAISE(ABORT, 'support_events is append-only'); END;
    """)
    _copy_legacy(conn)


def _copy_legacy(conn):
    """PILOTBUG -> yêu cầu (Khanh 07/12: Hỗ trợ nuốt Báo lỗi, chuyển dữ liệu). Mỗi báo lỗi chưa chép thành một yêu cầu:
    sự kiện open (chữ + ảnh), status (mới/đang xử lý, hoặc đóng kèm kết quả), ghi chú quản trị thành câu trả lời."""
    try:
        rows = conn.execute("SELECT p.* FROM pilot_bug_reports p WHERE NOT EXISTS "
                            "(SELECT 1 FROM support_tickets t WHERE t.legacy_bug_id = p.id) ORDER BY p.id").fetchall()
    except sqlite3.OperationalError:
        return 0
    for r in rows:
        src = r["source"] if r["source"] in ("bot", "webapp") else "webapp"
        cur = conn.execute(
            "INSERT INTO support_tickets (broker_id,category,source,was_banned,screen,last_bot_msg,recent_actions,"
            "version,created_at,legacy_bug_id) VALUES (?,?,?,0,?,?,?,?,?,?)",
            (r["broker_id"], LEGACY_CATEGORY.get(r["category"], "khac"), src, r["screen"], r["last_bot_msg"],
             r["recent_actions"] or "[]", r["version"] or "", r["created_at"], r["id"]))
        tid = cur.lastrowid
        _event(conn, tid, r["created_at"], "broker", "open", r["text"], r["photos"] or "[]", source=src)
        _event(conn, tid, r["created_at"], "system", "status", status="new")
        note = (r["admin_note"] or "").strip()
        at = r["updated_at"] or r["created_at"]
        if note:
            _event(conn, tid, at, "admin", "reply", note)
        if r["status"] == "doing":
            _event(conn, tid, at, "admin", "status", status="doing")
        elif r["status"] in OUTCOMES:
            _event(conn, tid, at, "admin", "status", status="closed", outcome=r["status"])
        elif note:
            _event(conn, tid, at, "admin", "status", status="replied")
        if r["notified_at"]:
            _event(conn, tid, r["notified_at"], "system", "notify_ok")
        elif r["notify_error"]:
            _event(conn, tid, at, "system", "notify_fail", r["notify_error"])
    return len(rows)


def _event(conn, tid, at, actor, kind, text_value="", photos="[]", status=None, outcome=None, source=None):
    if not isinstance(photos, str):
        photos = json.dumps(list(photos), ensure_ascii=False)
    cur = conn.execute("INSERT INTO support_events (ticket_id,at,actor,kind,text,photos,status,outcome,source) "
                       "VALUES (?,?,?,?,?,?,?,?,?)", (int(tid), float(at), actor, kind, text_value or "", photos,
                                                      status, outcome, source))
    return int(cur.lastrowid)


def _connect(path):
    conn = core.connect(path)
    ok = False
    try:
        migrate(conn)
        ok = True
    finally:
        if not ok:                       # migrate lỗi: đóng kết nối rồi mới ném lỗi lên (người gọi dùng closing())
            conn.close()
    return conn


def _now(now_ts):
    return float(time.time() if now_ts is None else now_ts)


def vn_day_bounds(now_ts):
    day = vntime.from_ts(now_ts).date()
    start = vntime.to_ts(dt.datetime.combine(day, dt.time.min))
    return start, start + 86400


# ---------------------------------------------------------------- ai là ai
def is_banned(broker_id, path=None):
    from .spam import get_spam_status
    try:
        return bool(get_spam_status(broker_id, path=path).get("banned"))
    except Exception:  # noqa: BLE001 - missing table on an old DB: not banned
        return False


def is_outside_group(broker_id):
    try:
        from core import group_gate
        return int(broker_id) in group_gate.excluded_ids()
    except Exception:  # noqa: BLE001 - the gate unreadable: treat as inside (normal limits)
        return False


def limits_for(broker_id, path=None):
    if is_banned(broker_id, path):
        return dict(LIMITS_BANNED, kind="banned")
    if is_outside_group(broker_id):
        return dict(LIMITS_OUTSIDE, kind="outside")
    return dict(LIMITS_NORMAL, kind="normal")


def broker_name(broker_id, path=None, conn=None):
    def read(c):
        try:
            return c.execute("SELECT display_name,name,username FROM brokers WHERE user_id=?",
                             (int(broker_id),)).fetchone()
        except sqlite3.OperationalError:
            return None
    if conn is not None:
        row = read(conn)
    else:
        with closing(core.connect(path)) as c:
            row = read(c)
    name = ""
    if row:
        name = row["display_name"] or row["name"] or (("@" + row["username"]) if row["username"] else "")
    return name or ("Môi giới " + str(broker_id)[-3:])


# ---------------------------------------------------------------- đọc
def _status_of(conn, tid):
    row = conn.execute("SELECT status, outcome FROM support_events WHERE ticket_id=? AND kind='status' "
                       "ORDER BY id DESC LIMIT 1", (int(tid),)).fetchone()
    return (row["status"], row["outcome"]) if row else ("new", None)


def status_key(status, outcome):
    return outcome if status == "closed" and outcome in OUTCOMES else (status or "new")


def _decode_json(v, default):
    try:
        out = json.loads(v) if v else default
    except (TypeError, ValueError):
        return default
    return out if out is not None else default


def _event_out(e):
    e["photos"] = _decode_json(e.get("photos"), [])
    if e.get("kind") == "status":
        e["status_name"] = STATUS_NAME.get(status_key(e.get("status"), e.get("outcome")), e.get("status"))
    return e


def _ticket(conn, row, with_events=False):
    t = dict(row)
    t.pop("legacy_bug_id", None)
    t["last_bot_msg"] = _decode_json(t.get("last_bot_msg"), None)
    t["recent_actions"] = _decode_json(t.get("recent_actions"), [])
    t["was_banned"] = bool(t.get("was_banned"))
    status, outcome = _status_of(conn, t["id"])
    t["status"], t["outcome"] = status, outcome
    t["status_key"] = status_key(status, outcome)
    t["status_name"] = STATUS_NAME.get(t["status_key"], t["status_key"])
    t["category_name"] = CAT_NAME.get(t["category"], t["category"])
    first = conn.execute("SELECT text, photos FROM support_events WHERE ticket_id=? AND kind='open' ORDER BY id LIMIT 1",
                         (t["id"],)).fetchone()
    t["text"] = first["text"] if first else ""
    t["photos"] = _decode_json(first["photos"], []) if first else []
    last = conn.execute("SELECT at FROM support_events WHERE ticket_id=? AND kind IN ('open','message','reply','status') "
                        "ORDER BY id DESC LIMIT 1", (t["id"],)).fetchone()
    t["updated_at"] = last["at"] if last else t["created_at"]
    if with_events:
        t["events"] = [_event_out(dict(e)) for e in conn.execute(
            "SELECT id,at,actor,kind,text,photos,status,outcome,source FROM support_events WHERE ticket_id=? "
            "ORDER BY id", (t["id"],)).fetchall()]
        t["thread"] = [e for e in t["events"] if e["kind"] in ("open", "message", "reply")]
    return t


def list_mine(broker_id, path=None):
    with closing(_connect(path)) as conn:
        conn.commit()
        rows = conn.execute("SELECT * FROM support_tickets WHERE broker_id=? ORDER BY created_at DESC, id DESC",
                            (int(broker_id),)).fetchall()
        return [_ticket(conn, r) for r in rows]


def get_mine(broker_id, ticket_id, path=None):
    with closing(_connect(path)) as conn:
        conn.commit()
        row = conn.execute("SELECT * FROM support_tickets WHERE id=? AND broker_id=?",
                           (int(ticket_id), int(broker_id))).fetchone()
        return _ticket(conn, row, True) if row else None


def get(ticket_id, path=None):
    with closing(_connect(path)) as conn:
        conn.commit()
        row = conn.execute("SELECT * FROM support_tickets WHERE id=?", (int(ticket_id),)).fetchone()
        return _ticket(conn, row, True) if row else None


ADMIN_FILTERS = ("new", "doing", "replied", "closed", "all")


def admin_list(status=None, path=None):
    status = status or "new"
    if status not in ADMIN_FILTERS:
        raise SupportError("bad_status", "Trạng thái không hợp lệ.")
    with closing(_connect(path)) as conn:
        conn.commit()
        rows = conn.execute("SELECT * FROM support_tickets ORDER BY created_at DESC, id DESC").fetchall()
        items = [_ticket(conn, r) for r in rows]
        names = {}
        for t in items:
            if t["broker_id"] not in names:
                names[t["broker_id"]] = broker_name(t["broker_id"], conn=conn)
            t["broker_name"] = names[t["broker_id"]]
    counts = {k: 0 for k in STATUSES}
    for t in items:
        counts[t["status"]] = counts.get(t["status"], 0) + 1
    counts["all"] = len(items)
    shown = [t for t in items if status == "all" or t["status"] == status]
    return {"items": shown, "counts": counts, "status": status}


def admin_get(ticket_id, path=None):
    t = get(ticket_id, path)
    if t:
        t["broker_name"] = broker_name(t["broker_id"], path)
    return t


def open_ticket(broker_id, path=None):
    """Yêu cầu chưa đóng mới nhất của môi giới (luật «1 yêu cầu mở» của tài khoản bị khoá), hoặc None."""
    with closing(_connect(path)) as conn:
        conn.commit()
        for r in conn.execute("SELECT id FROM support_tickets WHERE broker_id=? ORDER BY id DESC",
                              (int(broker_id),)).fetchall():
            if _status_of(conn, r["id"])[0] != "closed":
                return int(r["id"])
    return None


def count_today(broker_id, now_ts=None, path=None):
    start, end = vn_day_bounds(_now(now_ts))
    with closing(_connect(path)) as conn:
        conn.commit()
        n = conn.execute("SELECT COUNT(*) FROM support_tickets WHERE broker_id=? AND created_at>=? AND created_at<? "
                         "AND legacy_bug_id IS NULL", (int(broker_id), start, end)).fetchone()[0]
    return int(n)


def check_can_open(broker_id, now_ts=None, path=None):
    """None, or SupportError daily_limit (S11/A14, n = trần) / open_limit (S11b, so = yêu cầu đang mở)."""
    lim = limits_for(broker_id, path)
    if lim["open"]:
        tid = open_ticket(broker_id, path)
        if tid:
            return SupportError("open_limit", "", 429, so=tid, n=lim["per_day"])
    if count_today(broker_id, now_ts, path) >= lim["per_day"]:
        return SupportError("daily_limit", "", 429, n=lim["per_day"])
    return None


def cap_notice_due(broker_id, now_ts=None, path=None):
    """O6 tối đa 1 lần mỗi môi giới mỗi ngày VN. True = lần đầu hôm nay (đã ghi nhận)."""
    from . import ops_act as store
    name = f"support_cap:{int(broker_id)}"
    if store.get_counter(name, now=_now(now_ts), path=path):
        return False
    store.bump_counter(name, 1, now=_now(now_ts), path=path)
    return True


# ---------------------------------------------------------------- ghi
def _clean_text(value):
    if not isinstance(value, str) or not TEXT_MIN <= len(value.strip()) <= TEXT_MAX:
        raise SupportError("bad_text", "Nội dung phải có từ 5 đến 2000 ký tự.")
    return value.strip()


def _clean_photos(photos):
    photos = photos or []
    if not isinstance(photos, list) or len(photos) > MAX_PHOTOS or any(not isinstance(x, str) or not x.strip()
                                                                       for x in photos):
        raise SupportError("bad_photos", "Chỉ được gửi tối đa 3 ảnh hợp lệ.")
    return [x.strip() for x in photos]


def _attachments(conn, broker_id, screen, now_ts):
    from .pilot_bugs import _attachments as pilot_attachments      # PILOTBUG Q6: «máy tự kèm» giữ nguyên
    try:
        return pilot_attachments(conn, broker_id, screen, now_ts)
    except sqlite3.OperationalError:
        return None, []


def o1_text(head, body, photo_count, name):
    ban = " · 🚫 tài khoản bị khoá" if head["was_banned"] else ""
    origin = "chat bot, màn —" if head["source"] == "bot" else f"app, màn {head.get('screen') or '—'}"
    return (f"🆘 Yêu cầu #{head['id']} · {CAT_NAME.get(head['category'], head['category'])}{ban}\n"
            f"{name} · mã {head['broker_id']}\nTừ: {origin}\n«{body[:300]}»\n{photo_count} ảnh")


def o4_text(tid, name, body):
    return f"💬 Yêu cầu #{tid} có tin mới từ {name}:\n«{body[:300]}»"


def _notify(notify_ops, payload, tid, now_ts, path):
    if not notify_ops:
        return None
    try:
        ok, err = bool(notify_ops(payload)), None
    except Exception as exc:  # noqa: BLE001 - the saved ticket must survive an ops outage (3.3)
        ok, err = False, type(exc).__name__
    with closing(_connect(path)) as conn:
        # source của sự kiện hỗ trợ (kênh báo), không phải changed_by của căn: truyền theo vị trí để bộ quét nguồn đổi căn bỏ qua
        _event(conn, tid, now_ts, "system", "notify_ok" if ok else "notify_fail", "" if ok else (err or "send_failed"),
               "[]", None, None, "ops")
        conn.commit()
    return ok


def create_ticket(broker_id, category, text_value, *, source="webapp", screen=None, photos=None, now_ts=None,
                  path=None, notify_ops=None, notify_cap=None):
    """Mở yêu cầu. Tài khoản bị khoá: danh mục luôn «khoa», was_banned=1. Quá trần: SupportError (không dòng mới, không
    O1); notify_cap(payload O6) tối đa 1 lần/ngày. Trả {"id", "category", "category_name"}."""
    now_ts = _now(now_ts)
    if source not in ("bot", "webapp"):
        raise SupportError("bad_source", "Nguồn yêu cầu không hợp lệ.")
    banned = is_banned(broker_id, path)
    if banned:
        category = "khoa"
    if category not in CAT_NAME:
        raise SupportError("bad_category", "Danh mục không hợp lệ.")
    body = _clean_text(text_value)
    photos = _clean_photos(photos)
    if screen is not None and not isinstance(screen, str):
        raise SupportError("bad_screen", "Màn đang mở không hợp lệ.")
    refusal = check_can_open(broker_id, now_ts, path)
    if refusal:
        if refusal.code == "daily_limit" and notify_cap and cap_notice_due(broker_id, now_ts, path):
            try:
                notify_cap({"text": text("O6", n=refusal.extra["n"], name=broker_name(broker_id, path),
                                         bid=broker_id), "broker_id": int(broker_id)})
            except Exception:  # noqa: BLE001 - a lost O6 never blocks the broker's answer
                pass
        raise refusal
    from .pilot_bugs import app_version
    web_screen = screen if source == "webapp" else None
    with closing(_connect(path)) as conn:
        last_bot, actions = _attachments(conn, int(broker_id), web_screen, now_ts)
        cur = conn.execute(
            "INSERT INTO support_tickets (broker_id,category,source,was_banned,screen,last_bot_msg,recent_actions,"
            "version,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (int(broker_id), category, source, 1 if banned else 0, web_screen,
             json.dumps(last_bot, ensure_ascii=False) if last_bot else None, json.dumps(actions, ensure_ascii=False),
             app_version(), now_ts))
        tid = int(cur.lastrowid)
        _event(conn, tid, now_ts, "broker", "open", body, photos, source=source)
        _event(conn, tid, now_ts, "system", "status", status="new")
        name = broker_name(broker_id, conn=conn)
        conn.commit()
    head = {"id": tid, "category": category, "source": source, "was_banned": banned, "broker_id": int(broker_id),
            "screen": web_screen}
    _notify(notify_ops, {"kind": "open", "ticket_id": tid, "broker_id": int(broker_id),
                         "text": o1_text(head, body, len(photos), name)}, tid, now_ts, path)
    return {"id": tid, "category": category, "category_name": CAT_NAME[category]}


def add_message(broker_id, ticket_id, text_value, *, source="webapp", photos=None, now_ts=None, path=None,
                notify_ops=None):
    """«Hỏi thêm»: thêm vào cùng yêu cầu, trạng thái về «Mới», ops nhận O4. Yêu cầu đã đóng không nhận tin."""
    now_ts = _now(now_ts)
    body = _clean_text(text_value)
    photos = _clean_photos(photos)
    lim = limits_for(broker_id, path)
    start, end = vn_day_bounds(now_ts)
    with closing(_connect(path)) as conn:
        row = conn.execute("SELECT * FROM support_tickets WHERE id=? AND broker_id=?",
                           (int(ticket_id), int(broker_id))).fetchone()
        if not row:
            conn.commit()
            raise SupportError("not_found", "Không thấy yêu cầu này.", 404)
        if _status_of(conn, row["id"])[0] == "closed":
            conn.commit()
            raise SupportError("closed", "Yêu cầu đã đóng.", 409, so=row["id"])
        n = conn.execute("SELECT COUNT(*) FROM support_events WHERE ticket_id=? AND kind='message' AND at>=? AND at<?",
                         (row["id"], start, end)).fetchone()[0]
        if n >= lim["followups"]:
            conn.commit()
            raise SupportError("followup_limit", "", 429, n=lim["followups"], so=row["id"])
        _event(conn, row["id"], now_ts, "broker", "message", body, photos, source=source)
        _event(conn, row["id"], now_ts, "system", "status", status="new")
        name = broker_name(broker_id, conn=conn)
        conn.commit()
    _notify(notify_ops, {"kind": "message", "ticket_id": int(row["id"]), "broker_id": int(broker_id),
                         "text": o4_text(row["id"], name, body)}, row["id"], now_ts, path)
    return {"id": int(row["id"])}


def reply(ticket_id, text_value, *, actor_id=None, now_ts=None, path=None):
    """Khanh trả lời: sự kiện reply + status «Đã trả lời» + một dòng outbox support_reply (Daisy gửi S7)."""
    now_ts = _now(now_ts)
    if not isinstance(text_value, str) or not 1 <= len(text_value.strip()) <= 4000:
        raise SupportError("bad_text", "Câu trả lời phải có từ 1 đến 4000 ký tự.")
    body = text_value.strip()
    with closing(_connect(path)) as conn:
        row = conn.execute("SELECT * FROM support_tickets WHERE id=?", (int(ticket_id),)).fetchone()
        if not row:
            conn.commit()
            raise SupportError("not_found", "Không thấy yêu cầu này.", 404)
        if _status_of(conn, row["id"])[0] == "closed":
            conn.commit()
            raise SupportError("closed", "Yêu cầu đã đóng.", 409, so=row["id"])
        eid = _event(conn, row["id"], now_ts, "admin", "reply", body)
        _event(conn, row["id"], now_ts, "admin", "status", status="replied")
        conn.commit()
    from .notify import queue_notification
    queue_notification("support_reply", request_id=f"support:{int(row['id'])}:{eid}",
                       payload={"ticket_id": int(row["id"]), "event_id": eid, "broker_id": int(row["broker_id"])},
                       path=path)
    return admin_get(row["id"], path)


def set_status(ticket_id, status, outcome=None, *, actor="admin", broker_id=None, now_ts=None, path=None):
    """Đổi trạng thái = thêm một sự kiện status. Đóng bởi quản trị -> outbox support_closed (S10). Đóng bởi môi giới
    («Đã xong») -> không outbox (bot trả S9 ngay). Trả (ticket, changed)."""
    now_ts = _now(now_ts)
    if status not in STATUSES or (outcome is not None and (status != "closed" or outcome not in OUTCOMES)):
        raise SupportError("bad_status", "Trạng thái không hợp lệ.")
    with closing(_connect(path)) as conn:
        row = conn.execute("SELECT * FROM support_tickets WHERE id=?", (int(ticket_id),)).fetchone()
        if not row or (broker_id is not None and int(row["broker_id"]) != int(broker_id)):
            conn.commit()
            raise SupportError("not_found", "Không thấy yêu cầu này.", 404)
        cur_status, cur_outcome = _status_of(conn, row["id"])
        if cur_status == "closed" or (cur_status == status and cur_outcome == outcome):
            conn.commit()
            return _ticket(conn, row, True), False
        _event(conn, row["id"], now_ts, actor, "status", status=status, outcome=outcome)
        conn.commit()
        out = _ticket(conn, row, True)
    if status == "closed" and actor == "admin":
        from .notify import queue_notification
        queue_notification("support_closed", request_id=f"support:{int(row['id'])}:closed",
                           payload={"ticket_id": int(row["id"]), "broker_id": int(row["broker_id"])}, path=path)
    return out, True


def mark_notified(ticket_id, ok, detail="", now_ts=None, path=None):
    with closing(_connect(path)) as conn:
        _event(conn, ticket_id, _now(now_ts), "system", "notify_ok" if ok else "notify_fail",
               "" if ok else str(detail or "")[:300], source="broker")
        conn.commit()


def auto_close(now_ts=None, path=None):
    """Mục 2.5: yêu cầu «Đã trả lời» 7 ngày không có tin mới thì tự đóng (sự kiện system), không nhắn ai."""
    now_ts = _now(now_ts)
    cut = now_ts - AUTO_CLOSE_DAYS * 86400
    closed = []
    with closing(_connect(path)) as conn:
        for r in conn.execute("SELECT id FROM support_tickets").fetchall():
            if _status_of(conn, r["id"])[0] != "replied":
                continue
            last = conn.execute("SELECT MAX(at) FROM support_events WHERE ticket_id=? AND kind IN "
                                "('open','message','reply','status')", (r["id"],)).fetchone()[0]
            if last is not None and last <= cut:
                _event(conn, r["id"], now_ts, "system", "status", status="closed")
                closed.append(int(r["id"]))
        conn.commit()
    return closed


def reply_text_for_broker(ticket_id, event_id, path=None):
    """(broker_id, S7) cho một dòng outbox support_reply, hoặc None khi yêu cầu/sự kiện không còn."""
    from .brokers import broker_pronoun
    t = get(ticket_id, path)
    if not t:
        return None
    ev = next((e for e in t["events"] if e["id"] == int(event_id) and e["kind"] == "reply"), None)
    if not ev:
        return None
    pn = broker_pronoun(t["broker_id"], path=path)
    return t["broker_id"], text("S7", pn, so=t["id"], cat=t["category_name"], reply=ev["text"])


def closed_text_for_broker(ticket_id, path=None):
    """(broker_id, câu) cho một dòng outbox support_closed: S10; đóng lỗi có kết quả thì giữ câu PILOTBUG B7/B8 (mục 2.5)."""
    from .brokers import broker_pronoun
    t = get(ticket_id, path)
    if not t:
        return None
    pn = broker_pronoun(t["broker_id"], path=path)
    if t["outcome"] == "fixed":
        return t["broker_id"], (f"✅ Lỗi {pn} báo #{t['id']} ({t['category_name']}, ngày "
                                f"{vntime.fmt(t['created_at'], '%d/%m')}) đã được sửa. {_cap(pn)} thử lại giúp em nhé. "
                                f"Vẫn còn lỗi thì gõ /baoloi.")
    if t["outcome"] == "notbug":
        return t["broker_id"], (f"Lỗi {pn} báo #{t['id']} ({t['category_name']}): TrueNest kiểm tra thấy đây không "
                                f"phải lỗi hệ thống. Cần hỏi thêm thì gõ /baoloi.")
    return t["broker_id"], text("S10", pn, so=t["id"], cat=t["category_name"])


def group_draft_text(ticket):
    """G1 (PILOTBUG, giữ nguyên câu): nháp tin nhóm thử khi Khanh đóng yêu cầu lỗi «Đã sửa»; tóm tắt = câu trả lời cuối."""
    from .pilot_bugs import _summary
    last = next((e["text"] for e in reversed(ticket.get("events") or []) if e["kind"] == "reply"), "")
    summary = _summary(last)
    middle = (" — " + summary) if summary else ""
    return (f"🔧 TrueNest vừa sửa: {ticket['category_name']}{middle}. Cảm ơn anh chị đã báo lỗi. "
            "Gặp lỗi khác cứ gõ /baoloi trong chat với Daisy nhé.")


def ops_counts(path=None):
    """O7: (mới, đang xử lý, chưa báo được). «Chưa báo được» = yêu cầu chưa đóng có lần báo ops cuối cùng bị lỗi."""
    new = doing = failed = 0
    with closing(_connect(path)) as conn:
        conn.commit()
        for r in conn.execute("SELECT id FROM support_tickets").fetchall():
            status, _ = _status_of(conn, r["id"])
            new += status == "new"
            doing += status == "doing"
            last = conn.execute("SELECT kind FROM support_events WHERE ticket_id=? AND kind IN "
                                "('notify_ok','notify_fail') AND COALESCE(source,'ops')='ops' ORDER BY id DESC LIMIT 1",
                                (r["id"],)).fetchone()
            failed += bool(last and last["kind"] == "notify_fail" and status != "closed")
    return new, doing, failed


def meta():
    return {"categories": [{"key": k, "name": n, "sub": s} for k, n, s in CATEGORIES],
            "statuses": [{"key": k, "name": STATUS_NAME[k]} for k in ("new", "doing", "replied", "closed", "fixed",
                                                                         "notbug")],
            "limits": {"photos": MAX_PHOTOS, "min": TEXT_MIN, "max": TEXT_MAX}}
