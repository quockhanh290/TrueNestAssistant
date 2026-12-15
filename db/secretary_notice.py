"""SECNOTIFY 15/12 (Khanh «Báo ngay từng lần»): each time the secretary leaves a customer unanswered, the broker gets
ONE silent line in his own chat with the bot: the customer's name and the reason, never the customer's words.

Kept only until sent: (broker, chat, name, reason).  One line per customer per NOTICE_GAP_SECONDS (several skipped
messages in a row become one line; after the gap the next one is reported again -- never silent for good).
Logic only (R24); broker_clients.feat_secretary.flush_notices sends with disable_notification.
"""
from . import vntime

# Khanh 15/12 «Đưa vào cài đặt cho môi giới tự cài»: secretary setting notify_silent
MODES = ("each", "digest", "errors", "off")      # each = default
ERROR_REASONS = ("cannot_send", "unreadable", "ai_cap")   # what "errors" still reports
DIGEST_HOUR = 20                                # the digest goes out from 20:00 Vietnam time, once a day
DIGEST_CHAT = -1                                # throttle key: the day of the last digest
NOTICE_GAP_SECONDS = 10 * 60
AI_CAP_GAP_SECONDS = 24 * 3600     # the AI ceiling line: once a day per broker
AI_CAP_CHAT = 0                    # throttle key of the AI ceiling line (no customer)

# KHANH DUYET 15/12 -- every line below is new.
LINE = {"vi": "🤫 Thư ký chưa trả lời khách {name}: {reason}.",
        "en": "🤫 The secretary did not answer {name}: {reason}."}
NO_NAME = {"vi": "(chưa có tên)", "en": "(no name)"}
REASON = {
    "not_rental": {"vi": "tin không giống yêu cầu thuê nhà",
                   "en": "the message does not look like a rental request"},
    "not_text": {"vi": "khách gửi ảnh, nhãn dán hoặc tin thoại, thư ký chỉ đọc chữ",
                 "en": "the customer sent a photo, sticker or voice message; the secretary only reads text"},
    "edited": {"vi": "khách sửa một tin cũ, thư ký không đọc tin đã sửa",
               "en": "the customer edited an earlier message; the secretary does not read edits"},
    "said_no": {"vi": "khách bấm Không (không tìm thuê)",
                "en": "the customer tapped No (not looking to rent)"},
    "abandoned": {"vi": "khách không trả lời câu hỏi có đang tìm thuê không",
                  "en": "the customer did not answer whether they are looking to rent"},
    "cannot_send": {"vi": "Telegram không cho gửi tin (quá 24 giờ từ tin cuối của khách hoặc thư ký chưa có quyền trả lời)",
                    "en": "Telegram did not let the secretary send (over 24 hours since the customer's last message, "
                          "or no permission to reply)"},
    # AIGATE 15/12: KHANH DUYET 15/12
    "too_many": {"vi": "khách nhắn quá nhiều tin, thư ký chỉ dùng bộ đọc thường cho tin này",
                 "en": "the customer sent too many messages; the secretary used the standard reader for this one"},
    "unreadable": {"vi": "thư ký không đọc được tin của khách",
                   "en": "the secretary could not read the customer's messages"},
}
AI_CAP_LINE = {"vi": "🤫 Hôm nay thư ký đã dùng hết lượt đọc AI, phần «yêu cầu khác» của khách được đọc bằng bộ đọc thường.",
               "en": "🤫 The secretary used up today's AI readings; customers' «other requests» are read with the "
                     "standard reader."}
REASONS = tuple(REASON) + ("ai_cap",)
# KHANH DUYET 15/12 -- the digest (mode "digest")
DIGEST_HEAD = {"vi": "🤫 Hôm nay thư ký chưa trả lời {n} lượt khách:", "en": "🤫 Today the secretary did not answer {n} times:"}
DIGEST_ITEM = {"vi": "• {time} {name}: {reason}", "en": "• {time} {name}: {reason}"}
DIGEST_AI = {"vi": "• {time} hết lượt đọc AI trong ngày, phần «yêu cầu khác» đọc bằng bộ đọc thường",
             "en": "• {time} today's AI readings used up; «other requests» read with the standard reader"}


def ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS business_notice_queue (id INTEGER PRIMARY KEY AUTOINCREMENT,"
                 " broker_id INTEGER NOT NULL, chat_id INTEGER NOT NULL, customer_name TEXT NOT NULL DEFAULT '',"
                 " reason TEXT NOT NULL, created_at REAL NOT NULL, digest INTEGER NOT NULL DEFAULT 0)")
    if "digest" not in {r[1] for r in conn.execute("PRAGMA table_info(business_notice_queue)").fetchall()}:
        conn.execute("ALTER TABLE business_notice_queue ADD COLUMN digest INTEGER NOT NULL DEFAULT 0")
    conn.execute("CREATE TABLE IF NOT EXISTS business_notice_last (broker_id INTEGER NOT NULL, chat_id INTEGER NOT NULL,"
                 " last_at REAL NOT NULL, PRIMARY KEY(broker_id, chat_id))")


LAST_KEEP_SECONDS = 30 * 86400      # LEGALSEC 15/12 (Khanh): the privacy policy says 30 days


def purge(now, path=None):
    """Clear the throttle rows older than 30 days (the digest marker DIGEST_CHAT is NOT a time: it holds the day number, so it is left alone).
    Called by secretary.purge_old from the periodic sweep.  -> rows removed."""
    from contextlib import closing
    from .core import connect
    with closing(connect(path)) as conn:
        ensure(conn)
        n = conn.execute("DELETE FROM business_notice_last WHERE last_at<? AND chat_id!=?", (now - LAST_KEEP_SECONDS, DIGEST_CHAT)).rowcount
        conn.commit()
    return n


def _now():
    return vntime.to_ts(vntime.now())


def note(broker_id, chat_id, name, reason, now=None, path=None):
    """Queue one line unless this customer already had one in the last 10 minutes.  -> True when queued."""
    from .secretary import _rows, _run
    if reason not in REASONS:
        raise ValueError(reason)
    now = _now() if now is None else now
    from . import secretary_auto
    mode = secretary_auto.get_settings(broker_id, path).get("notify_silent", "each")
    if mode == "off" or (mode == "errors" and reason not in ERROR_REASONS):
        return False
    gap = AI_CAP_GAP_SECONDS if reason == "ai_cap" else NOTICE_GAP_SECONDS
    rows = _rows("SELECT last_at FROM business_notice_last WHERE broker_id=? AND chat_id=?", (broker_id, chat_id), path)
    if rows and now - rows[0]["last_at"] < gap:
        return False
    _run("INSERT INTO business_notice_last (broker_id, chat_id, last_at) VALUES (?,?,?) ON CONFLICT(broker_id, chat_id)"
         " DO UPDATE SET last_at=excluded.last_at", (broker_id, chat_id, now), path)
    _run("INSERT INTO business_notice_queue (broker_id, chat_id, customer_name, reason, created_at, digest)"
         " VALUES (?,?,?,?,?,?)", (broker_id, chat_id, (name or "")[:80], reason, now, 1 if mode == "digest" else 0), path)
    return True


def note_ai_cap(broker_id, now=None, path=None):
    return note(broker_id, AI_CAP_CHAT, "", "ai_cap", now, path)


def text_for(broker_id, name, reason):
    lang = _lang(broker_id)
    if reason == "ai_cap":
        return AI_CAP_LINE[lang]
    return LINE[lang].format(name=name or NO_NAME[lang], reason=REASON[reason][lang])


def take(path=None):
    """Every queued line, removed from the queue (the name is not kept after this).  -> [{"broker_id", "text"}]."""
    from .secretary import _rows, _run
    rows = _rows("SELECT * FROM business_notice_queue WHERE digest=0 ORDER BY id", (), path)
    if not rows:
        return []
    ids = [r["id"] for r in rows]
    _run("DELETE FROM business_notice_queue WHERE id IN (%s)" % ",".join("?" * len(ids)), ids, path)
    return [{"broker_id": r["broker_id"], "text": text_for(r["broker_id"], r["customer_name"], r["reason"])}
            for r in rows]


def _lang(broker_id):
    from core.broker_lang import broker_lang
    return "en" if broker_lang(broker_id) == "en" else "vi"


def take_digests(now=None, path=None):
    """From 20:00 Vietnam time, once a day per broker: ONE message listing the waiting lines (time, name, reason),
    then the list is deleted.  -> [{"broker_id", "text"}]."""
    from .secretary import _rows, _run
    now = _now() if now is None else now
    local = vntime.from_ts(now)
    if local.hour < DIGEST_HOUR:
        return []
    cut = vntime.to_ts(local.replace(hour=DIGEST_HOUR, minute=0, second=0, microsecond=0))
    today = local.date().toordinal()
    out = []
    for b in _rows("SELECT DISTINCT broker_id FROM business_notice_queue WHERE digest=1", (), path):
        broker_id = b["broker_id"]
        last = _rows("SELECT last_at FROM business_notice_last WHERE broker_id=? AND chat_id=?",
                     (broker_id, DIGEST_CHAT), path)
        if last and int(last[0]["last_at"]) >= today:
            continue
        rows = _rows("SELECT * FROM business_notice_queue WHERE digest=1 AND broker_id=? AND created_at<? ORDER BY id",
                     (broker_id, cut), path)
        if not rows:
            continue
        lang = _lang(broker_id)
        lines = [DIGEST_HEAD[lang].format(n=len(rows))]
        for r in rows:
            clock = vntime.fmt(r["created_at"], "%H:%M")
            if r["reason"] == "ai_cap":
                lines.append(DIGEST_AI[lang].format(time=clock))
            else:
                lines.append(DIGEST_ITEM[lang].format(time=clock, name=r["customer_name"] or NO_NAME[lang],
                                                      reason=REASON[r["reason"]][lang]))
        ids = [r["id"] for r in rows]
        _run("DELETE FROM business_notice_queue WHERE id IN (%s)" % ",".join("?" * len(ids)), ids, path)
        _run("INSERT INTO business_notice_last (broker_id, chat_id, last_at) VALUES (?,?,?) ON CONFLICT(broker_id,"
             " chat_id) DO UPDATE SET last_at=excluded.last_at", (broker_id, DIGEST_CHAT, today), path)
        out.append({"broker_id": broker_id, "text": "\n".join(lines)})
    return out
