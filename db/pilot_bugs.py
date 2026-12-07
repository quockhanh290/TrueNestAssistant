"""PILOTBUG: persistence and rules for broker bug reports and pilot feedback."""
import json
import os
import subprocess
import time
import sqlite3
from contextlib import closing

from . import core, vntime


CATEGORIES = (
    ("bot_read", "Bot đọc tin sai", "Sai giá, địa chỉ, số phòng, tiện ích…"),
    ("photo", "Ảnh", "Mất ảnh, ghép nhầm căn, ảnh lỗi"),
    ("match", "Khớp khách sai", "Báo căn không phù hợp với khách, hoặc bỏ sót căn phù hợp"),
    ("viewing", "Lịch xem và nhắc", "Sai giờ, nhắc sai, không nhắc"),
    ("app", "Mini app hiển thị sai", "Sai số, sai chữ, màn trống, nút bấm không được"),
    ("silent", "Bot không trả lời", "Gửi tin mà bot im lặng hoặc trả lời rất chậm"),
    ("bridge", "Cầu Zalo / WhatsApp", "Bài từ Zalo hoặc WhatsApp không về bot"),
    ("pay", "Thanh toán và gói", "Phí, hoá đơn, gói Premium"),
    ("other", "Khác", "Lỗi không thuộc các mục trên"),
)
STATUSES = (("new", "Mới"), ("doing", "Đang xử lý"),
            ("fixed", "Đã sửa"), ("notbug", "Không phải lỗi"))
CAT_NAME = dict((key, name) for key, name, _ in CATEGORIES)
STATUS_NAME = dict(STATUSES)


class PilotBugError(ValueError):
    def __init__(self, code, error_vi, status=400):
        super().__init__(error_vi)
        self.code, self.error_vi, self.status = code, error_vi, status


def migrate(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS pilot_bug_reports (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          broker_id INTEGER NOT NULL,
          category TEXT NOT NULL,
          text TEXT NOT NULL,
          photos TEXT NOT NULL DEFAULT '[]',
          source TEXT NOT NULL,
          screen TEXT,
          last_bot_msg TEXT,
          recent_actions TEXT NOT NULL DEFAULT '[]',
          version TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'new',
          admin_note TEXT NOT NULL DEFAULT '',
          created_at REAL NOT NULL,
          updated_at REAL NOT NULL,
          notified_at REAL,
          notify_error TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_pilot_bugs_broker_created
          ON pilot_bug_reports(broker_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_pilot_bugs_status_created
          ON pilot_bug_reports(status, created_at DESC);
        CREATE TABLE IF NOT EXISTS pilot_feedback (
          broker_id INTEGER NOT NULL,
          day INTEGER NOT NULL,
          question TEXT NOT NULL,
          choice TEXT,
          text TEXT,
          asked_at REAL NOT NULL,
          answered_at REAL,
          UNIQUE(broker_id, day, question)
        );
        CREATE TABLE IF NOT EXISTS pilot_group_drafts (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          source TEXT NOT NULL,
          bug_id INTEGER,
          text TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'draft',
          created_at REAL NOT NULL,
          sent_at REAL,
          error TEXT
        );
    """)


_VERSION = None
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # thư mục release (chứa .release-commit trên VPS)


def app_version():
    global _VERSION
    if _VERSION:
        return _VERSION
    _VERSION = (os.environ.get("APP_VERSION") or os.environ.get("GIT_COMMIT") or "").strip()
    root = _ROOT
    if not _VERSION:
        # TGFIX 07/12: bản VPS giải nén bằng git archive (không có .git); deploy.sh ghi hash đầy đủ vào .release-commit
        try:
            with open(os.path.join(root, ".release-commit"), encoding="utf-8") as fh:
                _VERSION = fh.read().strip()[:8]
        except OSError:
            _VERSION = ""
    if not _VERSION:
        try:
            _VERSION = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"], cwd=root, text=True,
                stderr=subprocess.DEVNULL, timeout=2).strip()
        except Exception:  # pragma: no cover - deployed bundles may omit .git
            _VERSION = "unknown"
    return _VERSION


def meta():
    return {"categories": [{"key": k, "name": n, "sub": s} for k, n, s in CATEGORIES],
            "statuses": [{"key": k, "name": n} for k, n in STATUSES]}


def _vn_day_bounds(now_ts):
    import datetime as dt
    day = vntime.from_ts(now_ts).date()
    start = vntime.to_ts(dt.datetime.combine(day, dt.time.min))
    return start, start + 86400


def _validate_create(category, text, source, screen, photos):
    if category not in CAT_NAME:
        raise PilotBugError("bad_category", "Loại lỗi không hợp lệ.")
    if not isinstance(text, str) or not 5 <= len(text.strip()) <= 2000:
        raise PilotBugError("bad_text", "Mô tả phải có từ 5 đến 2000 ký tự.")
    if source not in ("webapp", "bot"):
        raise PilotBugError("bad_source", "Nguồn báo lỗi không hợp lệ.")
    if source == "bot" and screen:
        raise PilotBugError("bad_screen", "Báo lỗi từ bot không có màn đang mở.")
    if not isinstance(photos, list) or len(photos) > 3 or any(not isinstance(x, str) or not x.strip() for x in photos):
        raise PilotBugError("bad_photos", "Chỉ được gửi tối đa 3 ảnh hợp lệ.")
    if screen is not None and not isinstance(screen, str):
        raise PilotBugError("bad_screen", "Màn đang mở không hợp lệ.")
    return text.strip(), [x.strip() for x in photos]


def _attachments(conn, broker_id, screen, now_ts):
    try:
        last = conn.execute("SELECT at, text FROM bot_reply_log WHERE broker_id=? ORDER BY at DESC, id DESC LIMIT 1",
                            (broker_id,)).fetchone()
    except sqlite3.OperationalError as exc:
        if "no such table" not in str(exc).lower():
            raise
        last = None
    last_bot = {"at": last["at"], "text": last["text"]} if last else None
    rows = conn.execute(
        "SELECT received_at, kind, text, caption, callback_data FROM intake_events "
        "WHERE broker_id=? AND received_at>=? ORDER BY received_at DESC, id DESC LIMIT 5",
        (broker_id, now_ts - 1800)).fetchall()
    actions = [{"at": r["received_at"], "what": r["callback_data"] or r["text"] or r["caption"] or r["kind"]}
               for r in rows]
    if screen:
        actions.append({"at": now_ts, "what": "Mở màn " + screen})
        actions = sorted(actions, key=lambda x: x["at"], reverse=True)[:5]
    return last_bot, actions


def create_report(broker_id, category, text, *, source="webapp", screen=None, photos=None,
                  now_ts=None, path=None, notify_ops=None):
    now_ts = float(time.time() if now_ts is None else now_ts)
    text, photos = _validate_create(category, text, source, screen, photos or [])
    with closing(core.connect(path)) as conn:
        migrate(conn)
        start, end = _vn_day_bounds(now_ts)
        n = conn.execute("SELECT COUNT(*) FROM pilot_bug_reports WHERE broker_id=? AND created_at>=? AND created_at<?",
                         (int(broker_id), start, end)).fetchone()[0]
        if n >= 20:
            from . import brokers as _brokers
            you = _brokers.broker_pronoun(int(broker_id), path=path).capitalize()
            raise PilotBugError("daily_limit", f"{you} đã gửi đủ 20 báo lỗi trong hôm nay.", 429)
        last_bot, actions = _attachments(conn, int(broker_id), screen, now_ts)
        cur = conn.execute(
            "INSERT INTO pilot_bug_reports (broker_id,category,text,photos,source,screen,last_bot_msg,recent_actions,"
            "version,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,'new',?,?)",
            (int(broker_id), category, text, json.dumps(photos, ensure_ascii=False), source, screen,
             json.dumps(last_bot, ensure_ascii=False) if last_bot else None,
             json.dumps(actions, ensure_ascii=False), app_version(), now_ts, now_ts))
        bug_id = int(cur.lastrowid)
        broker = conn.execute("SELECT display_name,name,username FROM brokers WHERE user_id=?", (int(broker_id),)).fetchone()
        broker_name = ((broker["display_name"] or broker["name"] or ("@" + broker["username"] if broker["username"] else ""))
                       if broker else "") or ("Môi giới " + str(broker_id)[-3:])
        conn.commit()
    payload = o1_payload(bug_id, int(broker_id), broker_name, category, text, source, screen, len(photos))
    if notify_ops:
        try:
            ok, error = bool(notify_ops(payload)), None
        except Exception as exc:  # noqa: BLE001 - the saved report must survive an ops outage
            ok, error = False, type(exc).__name__
        with closing(core.connect(path)) as conn:
            conn.execute("UPDATE pilot_bug_reports SET notified_at=?,notify_error=? WHERE id=?",
                         (now_ts if ok else None, error or (None if ok else "send_failed"), bug_id))
            conn.commit()
    return {"id": bug_id}


def o1_payload(bug_id, broker_id, broker_name, category, text, source, screen, photo_count):
    origin = ("mini app, màn " + (screen or "")) if source == "webapp" else "chat bot"
    body = (f"🐞 Báo lỗi mới #{bug_id} · {CAT_NAME[category]}\n{broker_name} · mã {broker_id}\n"
            f"Từ: {origin}\n«{text[:300]}»\n{photo_count} ảnh chụp")
    return {"text": body, "broker_id": broker_id, "bug_id": bug_id}


def _decode(row):
    if not row:
        return None
    out = dict(row)
    for key in ("photos", "last_bot_msg", "recent_actions"):
        try:
            out[key] = json.loads(out.get(key) or ("[]" if key != "last_bot_msg" else "null"))
        except (TypeError, ValueError):
            out[key] = [] if key != "last_bot_msg" else None
    out["category_name"] = CAT_NAME.get(out.get("category"), out.get("category", ""))
    out["status_name"] = STATUS_NAME.get(out.get("status"), out.get("status", ""))
    return out


def _select(conn, where="", args=()):
    return [_decode(r) for r in conn.execute(
        "SELECT p.*, COALESCE(NULLIF(b.display_name,''),NULLIF(b.name,''),"
        "CASE WHEN b.username IS NOT NULL AND b.username<>'' THEN '@'||b.username END,'Môi giới '||substr(p.broker_id,-3)) broker_name "
        "FROM pilot_bug_reports p LEFT JOIN brokers b ON b.user_id=p.broker_id " + where +
        " ORDER BY p.created_at DESC,p.id DESC", args).fetchall()]


def list_mine(broker_id, path=None):
    with closing(core.connect(path)) as conn:
        migrate(conn)
        items = _select(conn, "WHERE p.broker_id=?", (int(broker_id),))
    for item in items:
        item.pop("broker_name", None)
    return items


def get_mine(broker_id, bug_id, path=None):
    with closing(core.connect(path)) as conn:
        migrate(conn)
        rows = _select(conn, "WHERE p.broker_id=? AND p.id=?", (int(broker_id), int(bug_id)))
    if rows:
        rows[0].pop("broker_name", None)
    return rows[0] if rows else None


def admin_list(status=None, path=None):
    if status not in (None, "", *STATUS_NAME):
        raise PilotBugError("bad_status", "Trạng thái không hợp lệ.")
    with closing(core.connect(path)) as conn:
        migrate(conn)
        items = _select(conn, "WHERE p.status=?" if status else "", (status,) if status else ())
        rows = conn.execute("SELECT status,COUNT(*) n FROM pilot_bug_reports GROUP BY status").fetchall()
    counts = {key: 0 for key in STATUS_NAME}
    counts.update({r["status"]: int(r["n"]) for r in rows})
    counts["all"] = sum(counts.values())
    return {"items": items, "counts": counts}


def admin_get(bug_id, path=None):
    with closing(core.connect(path)) as conn:
        migrate(conn)
        rows = _select(conn, "WHERE p.id=?", (int(bug_id),))
    return rows[0] if rows else None


def _summary(note):
    first = str(note or "").strip().splitlines()[0].strip() if str(note or "").strip() else ""
    return first if len(first) <= 120 else first[:119].rstrip() + "…"


def _draft_text(category, note):
    summary = _summary(note)
    middle = (" — " + summary) if summary else ""
    return (f"🔧 TrueNest vừa sửa: {CAT_NAME[category]}{middle}. Cảm ơn anh chị đã báo lỗi. "
            "Gặp lỗi khác cứ gõ /baoloi trong chat với Daisy nhé.")


def update_report(bug_id, status, note="", *, now_ts=None, path=None, notify_ops=None):
    if status not in STATUS_NAME:
        raise PilotBugError("bad_status", "Trạng thái không hợp lệ.")
    if not isinstance(note, str) or len(note) > 2000:
        raise PilotBugError("bad_note", "Ghi chú không hợp lệ.")
    now_ts = float(time.time() if now_ts is None else now_ts)
    ops_payload = None
    with closing(core.connect(path)) as conn:
        migrate(conn)
        row = conn.execute("SELECT * FROM pilot_bug_reports WHERE id=?", (int(bug_id),)).fetchone()
        if not row:
            return None
        old = row["status"]
        conn.execute("UPDATE pilot_bug_reports SET status=?,admin_note=?,updated_at=? WHERE id=?",
                     (status, note, now_ts, int(bug_id)))
        if old != status and status in ("fixed", "notbug"):
            from .brokers import broker_pronoun
            pn = broker_pronoun(row["broker_id"], path=path)
            quoted = (" «" + note.strip() + "»") if note.strip() else ""
            if status == "fixed":
                visible = (f"✅ Lỗi {pn} báo #{bug_id} ({CAT_NAME[row['category']]}, ngày {vntime.fmt(row['created_at'], '%d/%m')}) "
                           f"đã được sửa.{quoted} {pn.capitalize()} thử lại giúp em nhé. Vẫn còn lỗi thì gõ /baoloi.")
            else:
                visible = (f"Lỗi {pn} báo #{bug_id} ({CAT_NAME[row['category']]}): TrueNest kiểm tra thấy đây không phải lỗi hệ thống."
                           f"{quoted} Cần hỏi thêm thì gõ /baoloi.")
            import uuid
            conn.execute("INSERT INTO outbox_notifications(id,ntype,request_id,payload,created_at) VALUES(?,?,?,?,?)",
                         ("notif:" + uuid.uuid4().hex[:12], "pilot_bug_status", f"bug:{bug_id}:{status}",
                          json.dumps({"broker_id": row["broker_id"], "bug_id": int(bug_id), "status": status,
                                      "text": visible}, ensure_ascii=False), now_ts))
        if old != status and status == "fixed":
            draft = _draft_text(row["category"], note)
            cur = conn.execute("INSERT INTO pilot_group_drafts(source,bug_id,text,status,created_at) VALUES('bug',?,?,'draft',?)",
                               (int(bug_id), draft, now_ts))
            ops_payload = {"text": "📝 Nháp tin cho nhóm thử nghiệm:\n\n" + draft,
                           "draft_id": int(cur.lastrowid), "bug_id": int(bug_id)}
        conn.commit()
    if ops_payload and notify_ops:
        try:
            notify_ops(ops_payload)
        except Exception:  # noqa: BLE001 - draft stays pending for retry
            pass
    return admin_get(bug_id, path)


def broker_blocks(broker_id, path=None):
    with closing(core.connect(path)) as conn:
        migrate(conn)
        bugs = _select(conn, "WHERE p.broker_id=?", (int(broker_id),))
        feedback = [dict(r) for r in conn.execute(
            "SELECT broker_id,day,question,choice,text,asked_at,answered_at FROM pilot_feedback "
            "WHERE broker_id=? ORDER BY asked_at DESC,question", (int(broker_id),)).fetchall()]
    return {"bug_reports": bugs, "feedback": feedback}


def open_counts(path=None):
    with closing(core.connect(path)) as conn:
        migrate(conn)
        rows = conn.execute("SELECT status,COUNT(*) n FROM pilot_bug_reports WHERE status IN ('new','doing') GROUP BY status").fetchall()
    got = {r["status"]: int(r["n"]) for r in rows}
    return got.get("new", 0), got.get("doing", 0)


# ---------------------------------------------------------------- lượt B (bot): tin B7/B8, nháp tin nhóm
def status_message(bug_id, status, path=None):
    """B7 («fixed») / B8 («notbug») as cau-chu.md words them; the admin note is added as plain text, not in «»."""
    from .brokers import broker_pronoun
    row = admin_get(bug_id, path)
    if not row or status not in ("fixed", "notbug"):
        return None
    pn = broker_pronoun(row["broker_id"], path=path)
    note = (" " + row["admin_note"].strip()) if (row.get("admin_note") or "").strip() else ""
    if status == "fixed":
        return (f"✅ Lỗi {pn} báo #{row['id']} ({row['category_name']}, ngày {vntime.fmt(row['created_at'], '%d/%m')}) "
                f"đã được sửa.{note} {pn.capitalize()} thử lại giúp em nhé. Vẫn còn lỗi thì gõ /baoloi.")
    return (f"Lỗi {pn} báo #{row['id']} ({row['category_name']}): TrueNest kiểm tra thấy đây không phải lỗi hệ thống."
            f"{note} Cần hỏi thêm thì gõ /baoloi.")


def mark_notified(bug_id, ok, error=None, now_ts=None, path=None):
    now_ts = float(time.time() if now_ts is None else now_ts)
    with closing(core.connect(path)) as conn:
        migrate(conn)
        conn.execute("UPDATE pilot_bug_reports SET notified_at=?, notify_error=? WHERE id=?",
                     (now_ts if ok else None, None if ok else (error or "send_failed"), int(bug_id)))
        conn.commit()


def create_draft(source, text, bug_id=None, now_ts=None, path=None):
    now_ts = float(time.time() if now_ts is None else now_ts)
    with closing(core.connect(path)) as conn:
        migrate(conn)
        cur = conn.execute("INSERT INTO pilot_group_drafts(source,bug_id,text,status,created_at) VALUES(?,?,?,'draft',?)",
                           (source, bug_id, text, now_ts))
        conn.commit()
        return int(cur.lastrowid)


def get_draft(draft_id, path=None):
    with closing(core.connect(path)) as conn:
        migrate(conn)
        row = conn.execute("SELECT * FROM pilot_group_drafts WHERE id=?", (int(draft_id),)).fetchone()
    return dict(row) if row else None


_DRAFT_FIELDS = ("status", "text", "sent_at", "error")


def set_draft(draft_id, path=None, **fields):
    bad = set(fields) - set(_DRAFT_FIELDS)
    if bad:
        raise ValueError("unknown draft fields: %s" % sorted(bad))
    if not fields:
        return
    with closing(core.connect(path)) as conn:
        migrate(conn)
        conn.execute("UPDATE pilot_group_drafts SET " + ",".join(f"{k}=?" for k in fields) + " WHERE id=?",
                     (*fields.values(), int(draft_id)))
        conn.commit()
