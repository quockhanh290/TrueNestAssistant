"""SASKQ (Khanh 08/12/2026): «Hoi them ve can» on the public /s/<token> page.

A guest of a share link asks a question about one home of the link; the broker gets it from Daisy and answers; the
answer is read back on the page by token. renter_questions needs a renter request (request_id NOT NULL) so a /s/
guest cannot use it: this is its own table, same rules as renter/renter_askq.py (3 waiting, 10 a day, nudge after 2 h,
ops after 6 h, expire after 48 h counted from the moment the broker got it, so the broker's quiet hours never eat
the clock). Spec of the wording: ui/mock-saskq-2026-12-08/.
"""
import logging
import sqlite3
import uuid
from contextlib import closing

from .core import connect, _now
from .contact_guard import find_contact
from . import vntime

log = logging.getLogger(__name__)

WAITING = ("queued", "sent_to_broker")
NUDGE_SECONDS = 2 * 3600
OPS_SECONDS = 6 * 3600
EXPIRE_SECONDS = 48 * 3600
MAX_PENDING = 3
MAX_DAILY = 10
MAX_QUESTION = 300
MAX_ANSWER = 1000

DDL = """
CREATE TABLE IF NOT EXISTS share_questions (
    id           TEXT PRIMARY KEY,
    token        TEXT NOT NULL,
    broker_id    INTEGER NOT NULL,
    listing_id   TEXT NOT NULL,
    client_id    TEXT,
    request_id   TEXT,
    lang         TEXT NOT NULL DEFAULT 'vi',
    preset       TEXT,
    question_src TEXT NOT NULL,
    question_vi  TEXT,
    status       TEXT NOT NULL DEFAULT 'queued',
    answer_vi    TEXT,
    answer_tr    TEXT,
    created_at   REAL NOT NULL,
    delivered_at REAL,
    broker_msg_id INTEGER,
    prompt_msg_id INTEGER,
    reminded_at  REAL,
    ops_at       REAL,
    answered_at  REAL
);
CREATE INDEX IF NOT EXISTS idx_shareq_token ON share_questions(token, created_at);
CREATE INDEX IF NOT EXISTS idx_shareq_status ON share_questions(status, created_at);
CREATE INDEX IF NOT EXISTS idx_shareq_broker_msg ON share_questions(broker_id, broker_msg_id);
"""
# columns added after the first release go here (name -> SQL type); old databases get them by ALTER
_LATER_COLUMNS = {"request_id": "TEXT", "prompt_msg_id": "INTEGER", "reminded_at": "REAL", "ops_at": "REAL",
                  "answered_at": "REAL", "answer_tr": "TEXT", "question_vi": "TEXT"}

# preset chips: the six of ASKQ (renter/renter_askq.py Q1-Q6), same words
PRESETS = {
    "Q1": {"vi": "Cọc mấy tháng?", "en": "How many months' deposit?"},
    "Q2": {"vi": "Thuê tối thiểu bao lâu?", "en": "What's the minimum lease?"},
    "Q3": {"vi": "Điện, nước tính thế nào?", "en": "How are electricity and water charged?"},
    "Q4": {"vi": "Giá đã gồm phí quản lý chưa?", "en": "Does the price include the management fee?"},
    "Q5": {"vi": "Nuôi thú cưng được không?", "en": "Are pets allowed?"},
    "Q6": {"vi": "Khi nào vào ở được?", "en": "When can I move in?"},
}

# Words the page / API shows the guest. "{t}" = a clock time. en lines marked (N) are new in SASKQ and wait for approval
# (the mock is Vietnamese only); the rest are ASKQ's C-lines with "bạn" for {you}.
TEXT = {
    "vi": {
        "sent": "Đã gửi. Môi giới trả lời thì câu trả lời hiện ở trang này. {You} quay lại link này bất cứ lúc nào để xem.",
        "offhours": "Môi giới đang ngoài giờ nhận tin, sẽ nhận câu hỏi lúc {t}.",
        "contact": "Câu hỏi có số điện thoại, tài khoản hoặc đường link nên chưa gửi được. {You} bỏ phần đó rồi gửi lại nhé.",
        "pending": "{You} đang có 3 câu chờ trả lời. Chờ môi giới trả lời rồi hỏi tiếp nhé.",
        "daily": "Hôm nay {you} đã hỏi đủ 10 câu. Mai {you} hỏi tiếp được.",
        "waiting": "Đang chờ trả lời",
        "noreply": "Môi giới chưa trả lời. {You} có thể thêm căn này vào danh sách xem và đặt lịch để hỏi trực tiếp.",
        "unreachable": "Hiện chưa liên lạc được với môi giới này. TrueNest đã được báo và sẽ xử lý.",
        "expired": "Câu hỏi đã quá 48 giờ chưa có trả lời.",
        "answer_label": "Môi giới trả lời:",
        "auto": "Đã dịch tự động",
        "untranslated": "Chưa dịch được, đây là nguyên văn của môi giới.",
        "rate": "{You} thao tác quá nhanh, vui lòng thử lại sau ít phút.",
        "failed": "Chưa gửi được, {you} thử lại sau ít phút nhé.",
        "invite": "Câu này môi giới sẽ trả lời trực tiếp khi {you} xem nhà. {You} thêm căn này vào danh sách xem và đặt giờ nhé.",
    },
    "en": {
        "sent": "Sent. When the agent replies, the answer will show on this page. Come back to this link any time to see it.",   # (N)
        "offhours": "The agent is off for now and will get your question at {t}.",
        "contact": "Your question contains a phone number, account or link, so it wasn't sent. Please remove it and try again.",
        "pending": "You have 3 questions waiting. Please wait for an answer before asking more.",
        "daily": "You've asked 10 questions today. You can ask more tomorrow.",
        "waiting": "Waiting for answer",
        "noreply": "No answer yet. You can add this home to your viewing list and book a time to ask in person.",             # (N)
        "unreachable": "We can't reach this agent right now. TrueNest has been notified.",
        "expired": "No answer after 48 hours.",
        "answer_label": "Agent's answer:",
        "auto": "Auto-translated",
        "untranslated": "We couldn't translate this yet; here is the agent's original reply.",
        "rate": "You're going too fast. Please try again in a few minutes.",                                                  # (N)
        "failed": "Couldn't send. Please try again in a few minutes.",
        "invite": "The agent will answer this in person at the viewing. Add this home to your viewing list and pick a time.",
    },
    "ko": {
        "sent": "전송되었습니다. 중개인이 답변하면 이 페이지에 답변이 표시됩니다. 이 링크로 언제든 다시 들어와 확인하실 수 있습니다.",
        "offhours": "중개인이 지금은 메시지를 받지 않는 시간이며, {t}에 질문을 받게 됩니다.",
        "contact": "질문에 전화번호, 계정 또는 링크가 포함되어 있어 보내지 못했습니다. 해당 부분을 지우고 다시 보내 주십시오.",
        "pending": "답변 대기 중인 질문이 3개 있습니다. 중개인의 답변을 기다리신 후 다시 문의해 주십시오.",
        "daily": "오늘 10개의 질문을 모두 하셨습니다. 내일 다시 문의하실 수 있습니다.",
        "waiting": "답변 대기 중",
        "noreply": "중개인의 답변이 아직 없습니다. 이 집을 방문 목록에 추가하고 일정을 예약하시면 직접 문의하실 수 있습니다.",
        "unreachable": "현재 이 중개인과 연락이 닿지 않습니다. TrueNest에 알렸으며 처리하겠습니다.",
        "expired": "질문한 지 48시간이 지났으나 답변이 없습니다.",
        "answer_label": "중개인의 답변:",
        "auto": "자동 번역",
        "untranslated": "아직 번역하지 못했습니다. 중개인의 원문을 보여 드립니다.",
        "rate": "너무 빠르게 요청하셨습니다. 잠시 후 다시 시도해 주십시오.",
        "failed": "보내지 못했습니다. 잠시 후 다시 시도해 주십시오.",
        "invite": "이 질문은 방문하실 때 중개인이 직접 답변해 드립니다. 이 집을 방문 목록에 추가하고 시간을 정해 주십시오.",
    },
    "zh": {
        "sent": "已发送。经纪人回复后，您会在此页面看到回复内容。您可随时回到此链接查看。",
        "offhours": "经纪人目前不在接收消息的时段，将在 {t} 收到您的问题。",
        "contact": "您的问题包含电话号码、账号或链接，因此未能发送。请删除该部分后重新发送。",
        "pending": "您有 3 个问题正在等待回复。请等经纪人回复后再继续提问。",
        "daily": "您今天已提出 10 个问题。明天可以继续提问。",
        "waiting": "等待回复",
        "noreply": "经纪人暂未回复。您可以把这套房源加入看房清单并预约时间，当面咨询。",
        "unreachable": "目前无法联系到这位经纪人。TrueNest 已收到通知，会进行处理。",
        "expired": "问题提出已超过 48 小时，仍无回复。",
        "answer_label": "经纪人的回复：",
        "auto": "自动翻译",
        "untranslated": "暂时无法翻译，以下为经纪人的原文。",
        "rate": "您的操作过快，请稍后再试。",
        "failed": "未能发送，请稍后再试。",
        "invite": "此问题经纪人将在看房时当面回答。请把这套房源加入看房清单并选择时间。",
    },
    "ru": {
        "sent": "Отправлено. Когда агент ответит, ответ появится на этой странице. Вы можете вернуться по этой ссылке в любое время.",
        "offhours": "Сейчас агент не принимает сообщения и получит ваш вопрос в {t}.",
        "contact": "В вашем вопросе есть номер телефона, аккаунт или ссылка, поэтому он не отправлен. Удалите эту часть и отправьте снова.",
        "pending": "У вас 3 вопроса ждут ответа. Дождитесь ответа агента, прежде чем задавать новые.",
        "daily": "Сегодня вы уже задали 10 вопросов. Завтра можно будет спросить снова.",
        "waiting": "Ждёт ответа",
        "noreply": "Агент пока не ответил. Вы можете добавить этот объект в список просмотров и записаться на просмотр, чтобы спросить лично.",
        "unreachable": "Сейчас не удаётся связаться с этим агентом. TrueNest уведомлён и займётся этим.",
        "expired": "Ответа на вопрос нет уже более 48 часов.",
        "answer_label": "Ответ агента:",
        "auto": "Автоперевод",
        "untranslated": "Перевести пока не удалось, ниже оригинальный ответ агента.",
        "rate": "Вы действуете слишком быстро. Повторите попытку через несколько минут.",
        "failed": "Не удалось отправить. Повторите попытку через несколько минут.",
        "invite": "На этот вопрос агент ответит лично во время просмотра. Добавьте этот объект в список просмотров и выберите время.",
    },
}


def words(lang, key, **values):
    """Guest-visible line. {you}/{You} = the address of renter copy (renter_text.renter_address), {t} = a clock time."""
    from renter import renter_text
    table = TEXT.get(lang) or TEXT["en"]
    return table[key].format(you=renter_text.renter_address(), You=renter_text.renter_address(capital=True), **values)


def migrate(conn):
    conn.executescript(DDL)
    have = {row[1] for row in conn.execute("PRAGMA table_info(share_questions)")}
    for column, sql_type in _LATER_COLUMNS.items():
        if column not in have:
            conn.execute("ALTER TABLE share_questions ADD COLUMN %s %s" % (column, sql_type))


def _conn(path=None):
    conn = connect(path)
    ready = False
    try:
        migrate(conn)
        ready = True
    finally:
        if not ready:
            conn.close()
    return conn


def _ts(now):
    return float(now.timestamp()) if hasattr(now, "timestamp") else float(now)


def link_listing_ids(page, path=None):
    """Homes the link may ask about: its own plus (client link) the earlier ones it shows. Same set as /book."""
    from . import share as share_db
    own = [str(x) for x in (page.get("listing_ids") or [])]
    return own + [str(x) for x in share_db.earlier_listing_ids(page, path=path)]


# ---- guest side -----------------------------------------------------------------------------------------------------

def item(row, lang, now=None):
    """One question as the page shows it. status: waiting | answered | expired | unreachable."""
    now = _now() if now is None else _ts(now)
    row = dict(row)
    state = ("answered" if row["status"] == "answered" else "expired" if row["status"] == "expired"
             else "unreachable" if row["status"] == "broker_unreachable" else "waiting")
    out = {"id": row["id"], "listing_id": row["listing_id"], "preset": row["preset"], "question": row["question_src"],
           "status": state, "created_at": row["created_at"], "answered_at": row["answered_at"]}
    # state_hint: machine flag so the page never compares sentences: answered | waiting | offhours | stale | unreachable | expired
    out["state_hint"] = state
    if state == "waiting":
        out["status_text"] = words(lang, "waiting")
        if row["status"] == "queued":
            from . import notify
            due = notify.broker_quiet_until(int(row["broker_id"]), now)
            if due > now:
                out["status_text"] = words(lang, "offhours", t=vntime.from_ts(due).strftime("%H:%M"))
                out["state_hint"] = "offhours"
        if row["ops_at"] is not None:
            out["status_text"] = words(lang, "noreply")
            out["state_hint"] = "stale"
    elif state == "unreachable":
        out["status_text"] = words(lang, "unreachable")
    elif state == "expired":
        out["status_text"] = words(lang, "expired")
    if row["answer_vi"]:
        out["answer_label"] = words(lang, "answer_label")
        out["answer_original"] = row["answer_vi"]
        if lang != "vi" and row["answer_tr"]:
            out["answer"] = row["answer_tr"]
            out["translation_label"] = words(lang, "auto")
        else:
            out["answer"] = row["answer_vi"]
            if lang != "vi":
                out["translation_note"] = words(lang, "untranslated")
    return out


def list_items(token, lang, listing_id=None, ids=None, now=None, path=None):
    sql = "SELECT * FROM share_questions WHERE token=?"
    args = [token]
    if listing_id:
        sql += " AND listing_id=?"
        args.append(str(listing_id))
    if ids is not None:
        ids = [str(x) for x in ids][:50]
        sql += " AND id IN (%s)" % ",".join("?" * len(ids)) if ids else " AND 0"
        args += ids
    with closing(_conn(path)) as conn:
        rows = conn.execute(sql + " ORDER BY created_at DESC, id DESC", args).fetchall()
    return [item(r, lang, now) for r in rows]


def validate(page, listing_id, preset, text, lang, path=None):
    """Shape check of one question, no writes. Returns (error payload + status, None) or (None, final text)."""
    if not isinstance(listing_id, str) or listing_id not in link_listing_ids(page, path=path):
        return ({"error": "invalid_listing"}, 400), None
    if preset is not None and preset not in PRESETS:
        return ({"error": "bad_field", "reason": "invalid"}, 400), None
    text = (text.strip() if isinstance(text, str) else "")
    if not text and preset:
        text = PRESETS[preset].get(lang) or (PRESETS[preset]["en"] if lang != "vi" else PRESETS[preset]["vi"])
    if not 1 <= len(text) <= MAX_QUESTION:
        return ({"error": "bad_field", "reason": "invalid"}, 400), None
    if find_contact(text):
        return ({"error": "contact_blocked", "text": words(lang, "contact")}, 400), None
    return None, text


def create(page, listing_id, preset, text, lang, now=None, path=None):
    """Validate and store one question. Returns (payload, http status); error payload has "error" and "text"."""
    token = page["token"]
    lang = lang or "vi"
    stamp = _now() if now is None else _ts(now)
    bad, text = validate(page, listing_id, preset, text, lang, path)
    if bad:
        return bad
    with closing(_conn(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        dup = conn.execute(
            "SELECT * FROM share_questions WHERE token=? AND listing_id=? AND question_src=? AND status IN ('queued','sent_to_broker')"
            " ORDER BY created_at LIMIT 1", (token, listing_id, text)).fetchone()
        if dup:
            return {"ok": True, "item": item(dup, lang, stamp), "text": words(lang, "sent")}, 200
        pending = conn.execute("SELECT COUNT(*) FROM share_questions WHERE token=? AND status IN ('queued','sent_to_broker')",
                               (token,)).fetchone()[0]
        if pending >= MAX_PENDING:
            return {"error": "too_many_pending", "text": words(lang, "pending")}, 409
        today = vntime.from_ts(stamp).date()
        recent = conn.execute("SELECT created_at FROM share_questions WHERE token=? AND created_at>=?",
                              (token, stamp - 172800)).fetchall()
        if sum(vntime.from_ts(float(r[0])).date() == today for r in recent) >= MAX_DAILY:
            return {"error": "daily_cap", "text": words(lang, "daily")}, 429
        from . import pair_events
        try:
            request_id = pair_events.request_for_client(conn, page["broker_id"], page.get("client_id"))
        except sqlite3.OperationalError:          # renter tables not created yet: a broker-only database
            request_id = None
        qid = "shq:" + uuid.uuid4().hex[:12]
        conn.execute(
            "INSERT INTO share_questions(id,token,broker_id,listing_id,client_id,request_id,lang,preset,question_src,"
            "question_vi,status,created_at) VALUES (?,?,?,?,?,?,?,?,?,?, 'queued',?)",
            (qid, token, int(page["broker_id"]), listing_id, page.get("client_id"), request_id, lang, preset, text,
             text if lang == "vi" else None, stamp))
        if request_id:       # timeline only for a TrueNest renter's link (a broker's own client has no request)
            pair_events.record(conn, request_id=request_id, broker_id=page["broker_id"], kind="question_asked",
                               actor="renter", listing_id=listing_id, now=stamp, dedup_key="live:shq:ask:" + qid)
        conn.commit()
        saved = conn.execute("SELECT * FROM share_questions WHERE id=?", (qid,)).fetchone()
    return {"ok": True, "item": item(saved, lang, stamp), "text": words(lang, "sent")}, 200


# ---- broker side (Daisy) --------------------------------------------------------------------------------------------

def _row(qid, path=None):
    with closing(_conn(path)) as conn:
        row = conn.execute("SELECT * FROM share_questions WHERE id=?", (qid,)).fetchone()
    return dict(row) if row else None


def broker_message(qid, path=None):
    """The card the broker gets (ui/mock-saskq-2026-12-08/bot.html). A link of a named client says whose; a link with
    no client says only «link gui dd/mm · n can». The first two lines are the SASKQ wording; the rest is ASKQ's."""
    import json
    from . import brokers, clients, listings
    from renter import renter_offers, renter_text
    row = _row(qid, path)
    if not row:
        return None
    listing = listings.get_listing(row["listing_id"]) or {}
    parsed = (listing.get("parsed") if isinstance(listing, dict) else None) or {}
    title = renter_offers.safe_title(parsed, "vi")
    price = parsed.get("price_vnd")
    price_text = renter_text.money(price / 1_000_000, "vi") if isinstance(price, (int, float)) else "—"
    with closing(_conn(path)) as conn:
        page = conn.execute("SELECT * FROM share_pages WHERE token=?", (row["token"],)).fetchone()
    when, count = "", 0
    if page:
        page = dict(page)
        stamp = page.get("sent_confirmed_at") or page.get("created_at") or row["created_at"]
        when = vntime.from_ts(float(stamp)).strftime("%d/%m")
        try:
            count = len(json.loads(page.get("listing_ids") or "[]"))
        except (TypeError, ValueError):
            count = 0
    meta = "gửi %s · %d căn" % (when, count) if when else ""
    name = ""
    if row["client_id"]:
        client = clients.get_client(row["client_id"], broker_id=row["broker_id"], path=path)
        name = ((client or {}).get("name") or "").strip()
    if name:
        source = "Từ link «Căn cho %s»%s" % (name, " (%s)" % meta if meta else "")
    else:
        source = "Từ link %s" % meta if meta else "Từ link khách"
    question = row["question_vi"] or row["question_src"]
    original = ""
    if row["lang"] != "vi":
        original = ("\nNguyên văn (%s): «%s»" % (row["lang"], row["question_src"]) if row["question_vi"]
                    else "\n%s\n(chưa dịch được, đây là nguyên văn của khách)" % row["question_src"])
    pronoun = brokers.broker_pronoun(int(row["broker_id"]), path=path).capitalize()
    return ("❓ Khách hỏi về căn %s · %s\n%s\n«%s»%s\n%s trả lời để TrueNest hiện câu trả lời trên trang link của khách. "
            "Không ghi số điện thoại, Zalo hay link." % (title, price_text, source, question, original, pronoun)), title


def mark_delivered(qid, message_id, now=None, path=None):
    with closing(_conn(path)) as conn:
        conn.execute("UPDATE share_questions SET status='sent_to_broker',broker_msg_id=?,delivered_at=?"
                     " WHERE id=? AND status='queued'", (message_id, _now() if now is None else now, qid))
        conn.commit()


def mark_prompt(qid, broker_id, message_id, path=None):
    with closing(_conn(path)) as conn:
        cur = conn.execute("UPDATE share_questions SET prompt_msg_id=? WHERE id=? AND broker_id=?",
                           (message_id, qid, broker_id))
        conn.commit()
        return bool(cur.rowcount)


def question_for_reply(broker_id, message_id, path=None):
    if not message_id:
        return None
    try:
        with closing(_conn(path)) as conn:
            row = conn.execute(
                "SELECT * FROM share_questions WHERE broker_id=? AND (broker_msg_id=? OR prompt_msg_id=?)"
                " ORDER BY created_at DESC LIMIT 1", (broker_id, message_id, message_id)).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(row) if row else None


def get_for_broker(qid, broker_id, path=None):
    row = _row(qid, path)
    return row if row and int(row["broker_id"]) == int(broker_id) else None


def save_answer(qid, broker_id, answer, now=None, path=None):
    """The broker's reply. Errors: not_found, answered, closed, bad_field, contact_blocked."""
    answer = str(answer or "").strip()
    row = get_for_broker(qid, broker_id, path)
    if not row:
        return {"error": "not_found"}
    if row["status"] == "answered":
        return {"error": "answered"}
    if row["status"] not in WAITING:
        return {"error": "closed"}
    if not 1 <= len(answer) <= MAX_ANSWER:
        return {"error": "bad_field"}
    if find_contact(answer):
        return {"error": "contact_blocked"}
    translated = None
    if row["lang"] != "vi":
        from ai import translate as ai_translate
        candidate = ai_translate.translate(answer, row["lang"], source_lang="vi")
        translated = candidate if candidate and not find_contact(candidate) else None
    stamp = _now() if now is None else _ts(now)
    with closing(_conn(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("UPDATE share_questions SET status='answered',answer_vi=?,answer_tr=?,answered_at=?"
                           " WHERE id=? AND status IN ('queued','sent_to_broker')", (answer, translated, stamp, qid))
        if not cur.rowcount:
            conn.rollback()
            return {"error": "answered"}
        if row["request_id"]:
            from . import pair_events
            pair_events.record(conn, request_id=row["request_id"], broker_id=broker_id, kind="question_answered",
                               actor="broker", listing_id=row["listing_id"], now=stamp,
                               dedup_key="live:shq:answer:" + qid)
        conn.commit()
    return {"ok": True}


def invite(qid, broker_id, now=None, path=None):
    """«Moi khach dat lich xem»: the canned answer (ASKQ M07 for a /s/ guest)."""
    return save_answer(qid, broker_id, words("vi", "invite"), now, path)


def dispatch(now=None, path=None):
    """Translate/queue new questions; nudge after 2 h, tell ops after 6 h, expire after 48 h. {"queued": n, "ops": [text]}."""
    from . import send_queue, outbox_block, brokers
    stamp = _now() if now is None else _ts(now)
    with closing(_conn(path)) as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM share_questions WHERE status IN ('queued','sent_to_broker') ORDER BY created_at,id")]
    made, alerts = 0, []

    def set_(sql, args):
        with closing(_conn(path)) as conn:
            conn.execute(sql, args)
            conn.commit()

    def who(row):
        broker = brokers.get_broker(row["broker_id"], path=path) or {}
        return broker.get("display_name") or broker.get("name") or "—"

    for row in rows:
        if row["status"] == "sent_to_broker" and row["delivered_at"] is not None:
            age = stamp - float(row["delivered_at"])
            if age >= EXPIRE_SECONDS:
                set_("UPDATE share_questions SET status='expired' WHERE id=? AND status='sent_to_broker'", (row["id"],))
                continue
            if age >= OPS_SECONDS and row["ops_at"] is None:
                alerts.append("Câu hỏi của khách trên link chưa được trả lời sau 6 giờ: MG %s (%s). Việc nên làm: nhắn MG."
                              % (who(row), row["broker_id"]))
                set_("UPDATE share_questions SET ops_at=? WHERE id=? AND ops_at IS NULL", (stamp, row["id"]))
            if age >= NUDGE_SECONDS and row["reminded_at"] is None:
                send_queue.enqueue("share_question_nudge", row["id"], int(row["broker_id"]),
                                   {"qid": row["id"], "question": row["question_vi"] or row["question_src"]},
                                   now=stamp, path=path)
                set_("UPDATE share_questions SET reminded_at=? WHERE id=? AND reminded_at IS NULL", (stamp, row["id"]))
            continue
        if outbox_block.is_blocked(int(row["broker_id"]), path):
            alerts.append("Không gửi được câu hỏi của khách trên link cho MG %s (%s): MG đã chặn Daisy. Việc nên làm: liên hệ MG ngoài bot."
                          % (who(row), row["broker_id"]))
            set_("UPDATE share_questions SET status='broker_unreachable',ops_at=? WHERE id=? AND status='queued'", (stamp, row["id"]))
            continue
        if row["lang"] != "vi" and not row["question_vi"]:
            from ai import translate as ai_translate
            translated = ai_translate.translate(row["question_src"], "vi", source_lang=row["lang"])
            if translated and not find_contact(translated):
                set_("UPDATE share_questions SET question_vi=? WHERE id=?", (translated, row["id"]))
        if send_queue.enqueue("share_question", row["id"], int(row["broker_id"]), {"qid": row["id"]}, now=stamp, path=path):
            made += 1
    return {"queued": made, "ops": alerts}
