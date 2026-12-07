"""ASKQ domain rules shared by the renter web app and Daisy."""
import json
import sqlite3
import uuid
from contextlib import closing

from ai import translate as ai_translate
from db import brokers, outbox_block, renter, send_queue, vntime
from db.contact_guard import find_contact
from db.core import connect, _now
from renter import renter_offers, renter_stock, renter_text


WAITING = ("queued", "sent_to_broker")
NUDGE_SECONDS = 2 * 3600
OPS_SECONDS = 6 * 3600
EXPIRE_SECONDS = 48 * 3600

C = {
    "C01": {"vi": "Hỏi thêm về căn", "en": "Ask about this home"},
    "C02": {"vi": "Chọn câu hỏi hoặc tự gõ. Câu nào tin đăng đã có, {you} thấy câu trả lời ngay.", "en": "Pick a question or type your own. If the listing already has the answer, you'll see it right away."},
    "C03": {"vi": "Gõ câu hỏi của {you} (tối đa 300 ký tự)", "en": "Type your question (up to 300 characters)"},
    "C04": {"vi": "Gửi câu hỏi", "en": "Send question"},
    "C05": {"vi": "Đã gửi. Môi giới trả lời thì câu trả lời hiện ở đây và gửi cho {you} qua tin nhắn này.", "en": "Sent. The agent's answer will appear here and in this chat."},
    "C06": {"vi": "Môi giới đang ngoài giờ nhận tin, sẽ nhận câu hỏi lúc {t}.", "en": "The agent is off for now and will get your question at {t}."},
    "C07": {"vi": "Câu hỏi có số điện thoại, tài khoản hoặc đường link nên chưa gửi được. {You} bỏ phần đó rồi gửi lại nhé.", "en": "Your question contains a phone number, account or link, so it wasn't sent. Please remove it and try again."},
    "C08": {"vi": "{You} đang có 3 câu chờ trả lời. Chờ môi giới trả lời rồi hỏi tiếp nhé.", "en": "You have 3 questions waiting. Please wait for an answer before asking more."},
    "C09": {"vi": "Hôm nay {you} đã hỏi đủ 10 câu. Mai {you} hỏi tiếp được.", "en": "You've asked 10 questions today. You can ask more tomorrow."},
    "C10": {"vi": "Theo tin đăng:", "en": "From the listing:"},
    "C11": {"vi": "Vẫn hỏi môi giới", "en": "Ask the agent anyway"},
    "C12": {"vi": "Môi giới chưa trả lời. {You} có thể chọn căn này và đặt giờ xem để hỏi trực tiếp.", "en": "No answer yet. You can pick this home and book a viewing to ask in person."},
    "C13": {"vi": "Hiện chưa liên lạc được với môi giới này. TrueNest đã được báo và sẽ xử lý.", "en": "We can't reach this agent right now. TrueNest has been notified."},
    "C15": {"vi": "Số điện thoại và Zalo của môi giới sẽ mở khi {you} chốt giờ xem.", "en": "The agent's phone and Zalo open once your viewing is booked."},
    "C16": {"vi": "Chưa dịch được, đây là nguyên văn của môi giới.", "en": "We couldn't translate this yet; here is the agent's original reply."},
    "C17": {"vi": "Xem nguyên văn", "en": "Show original"},
    "C18": {"vi": "Đang chờ trả lời", "en": "Waiting for answer"},
    "C19": {"vi": "Môi giới trả lời:", "en": "Agent's answer:"},
    "C20": {"vi": "Chưa gửi được, {you} thử lại sau ít phút nhé.", "en": "Couldn't send. Please try again in a few minutes."},
    "C21": {"vi": "Câu hỏi đã quá 48 giờ chưa có trả lời.", "en": "No answer after 48 hours."},
    "AUTO": {"vi": "Đã dịch tự động", "en": "Auto-translated"},
}
Q = {
    "Q1": {"vi": "Cọc mấy tháng?", "en": "How many months' deposit?"},
    "Q2": {"vi": "Thuê tối thiểu bao lâu?", "en": "What's the minimum lease?"},
    "Q3": {"vi": "Điện, nước tính thế nào?", "en": "How are electricity and water charged?"},
    "Q4": {"vi": "Giá đã gồm phí quản lý chưa?", "en": "Does the price include the management fee?"},
    "Q5": {"vi": "Nuôi thú cưng được không?", "en": "Are pets allowed?"},
    "Q6": {"vi": "Khi nào vào ở được?", "en": "When can I move in?"},
}
M07 = "Câu này môi giới sẽ trả lời trực tiếp khi {you} xem nhà. {You} chọn căn này và đặt giờ xem nhé."


def _ts(now):
    return float(now.timestamp()) if hasattr(now, "timestamp") else float(now)


def _lang(row):
    value = renter_offers._language(row)
    return value if value in ("vi", "en") else "vi"


def _text(code, lang, **values):
    return C[code].get(lang, C[code]["vi"]).format(
        you=renter_text.renter_address(), You=renter_text.renter_address(capital=True), **values)


def _target(row, key, now):
    """Resolve an offer key to its visible listing without exposing it to the UI."""
    brokers_rows, _ = renter_offers._broker_rows(row, now)
    for broker in brokers_rows:
        if broker["banned"]:
            continue
        for source in broker["homes"]:
            if source["public"]["key"] != key:
                continue
            if source["hidden_copy"]:
                if not source["rep"] or source["rep"][0]["banned"]:
                    return None
                broker, source = source["rep"]
            return {
                "broker_id": int(broker["id"]),
                "listing_id": str(source["listing"]["id"]),
                "listing": source["listing"],
                "home": source["public"],
            }
    return None


def _booked(conn, request_id, broker_id):
    return bool(conn.execute(
        "SELECT 1 FROM renter_contact_intents WHERE request_id=? AND broker_id=? AND status='booked'",
        (request_id, broker_id)).fetchone())


def _quick(detail, parsed):
    def known(value):
        value = str(value or "").strip()
        return None if value in ("", "—") else value
    lease = parsed.get("min_lease_months")
    lease_text = ("%s tháng" % lease) if lease not in (None, "") else None
    utilities = [known(detail.get("electric_text")), known(detail.get("water_text"))]
    answers = {
        "Q1": known(detail.get("deposit_text")),
        "Q2": lease_text,
        "Q3": " · ".join(x for x in utilities if x) or None,
        "Q4": known(detail.get("fee_text")),
        "Q5": known(detail.get("pet_text")),
        "Q6": known(detail.get("available_text")),
    }
    return [{"preset": code, "answer": answers[code]} for code in Q]


def _item(row, lang, now):
    item = {
        "id": row["id"], "preset": row["preset"], "question": row["question_src"],
        "status": row["status"], "created_at": row["created_at"],
    }
    if row["status"] in WAITING:
        item["status_text"] = _text("C18", lang)
        if row["status"] == "queued":
            from db import notify
            due = notify.broker_quiet_until(int(row["broker_id"]), _ts(now))
            if due > _ts(now):
                item["status_text"] = _text("C06", lang, t=vntime.from_ts(due).strftime("%H:%M"))
        if row["ops_at"] is not None:
            item["status_text"] = _text("C12", lang)
    elif row["status"] == "broker_unreachable":
        item["status_text"] = _text("C13", lang)
    elif row["status"] == "expired":
        item["status_text"] = _text("C21", lang)
    if row["answer_vi"]:
        item["answer_original"] = row["answer_vi"]
        if lang != "vi" and row["answer_tr"]:
            item["answer"] = row["answer_tr"]
            item["translation_label"] = _text("AUTO", lang)
        else:
            item["answer"] = row["answer_vi"]
            if lang != "vi":
                item["translation_note"] = _text("C16", lang)
    return item


def block(row, key, detail, now):
    """Build the server-authoritative ASKQ block for one visible home."""
    target = _target(row, key, now)
    if not target:
        return None
    lang = _lang(row)
    reason, _reason_text, _days = renter_offers._read_only(row, now, lang)
    with closing(connect()) as conn:
        booked = _booked(conn, row["id"], target["broker_id"])
        rows = conn.execute(
            "SELECT * FROM renter_questions WHERE request_id=? AND listing_id=? ORDER BY created_at DESC,id DESC",
            (row["id"], target["listing_id"])).fetchall()
        pending = conn.execute(
            "SELECT COUNT(*) FROM renter_questions WHERE request_id=? AND status IN ('queued','sent_to_broker')",
            (row["id"],)).fetchone()[0]
    if booked:
        return None
    copy = {code: _text(code, lang, t="{t}") for code in
            ("C01", "C02", "C03", "C04", "C05", "C10", "C11", "C15", "C17", "C19", "C20")}
    copy.update({code: values.get(lang, values["vi"]) for code, values in Q.items()})
    return {
        "on": not target["home"].get("gone") and reason is None,
        "items": [_item(item, lang, now) for item in rows],
        "pending": int(pending),
        "quick": _quick(detail, target["listing"].get("parsed") or {}),
        "texts": copy,
    }


def ask(row, key, body, now):
    """Validate and persist one renter question."""
    if not isinstance(body, dict):
        return {"error": "bad_field", "reason": "invalid"}, 400
    target = _target(row, key, now)
    if not target or target["home"].get("gone"):
        return {"error": "not_found"}, 404
    lang = _lang(row)
    stamp = _ts(now)
    reason, _reason_text, _days = renter_offers._read_only(row, now, lang)
    preset = body.get("preset")
    if preset is not None and preset not in Q:
        return {"error": "bad_field", "reason": "invalid"}, 400
    raw = body.get("text")
    text = (str(raw).strip() if raw is not None else "") or (Q[preset].get(lang, Q[preset]["vi"]) if preset else "")
    if not 1 <= len(text) <= 300:
        return {"error": "bad_field", "reason": "invalid"}, 400
    if find_contact(text):
        return {"error": "contact_blocked", "text": _text("C07", lang)}, 400
    with closing(connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if _booked(conn, row["id"], target["broker_id"]):
            return {"error": "contact_open"}, 409
        if reason:
            return {"error": "read_only"}, 409
        duplicate = conn.execute(
            "SELECT * FROM renter_questions WHERE request_id=? AND listing_id=? AND question_src=?"
            " AND status IN ('queued','sent_to_broker') ORDER BY created_at LIMIT 1",
            (row["id"], target["listing_id"], text)).fetchone()
        if duplicate:
            return {"ok": True, "item": _item(duplicate, lang, now), "text": _text("C05", lang)}, 200
        pending = conn.execute(
            "SELECT COUNT(*) FROM renter_questions WHERE request_id=? AND status IN ('queued','sent_to_broker')",
            (row["id"],)).fetchone()[0]
        if pending >= 3:
            return {"error": "too_many_pending", "text": _text("C08", lang)}, 409
        today = vntime.from_ts(stamp).date()
        recent = conn.execute(
            "SELECT created_at FROM renter_questions WHERE request_id=? AND created_at>=?",
            (row["id"], stamp - 172800)).fetchall()
        if sum(vntime.from_ts(float(item[0])).date() == today for item in recent) >= 10:
            return {"error": "daily_cap", "text": _text("C09", lang)}, 429
        qid = "askq:" + uuid.uuid4().hex[:12]
        conn.execute(
            "INSERT INTO renter_questions(id,request_id,renter_telegram_id,broker_id,listing_id,home_key,lang,preset,"
            "question_src,question_vi,status,created_at) VALUES (?,?,?,?,?,?,?,?,?,?, 'queued',?)",
            (qid, row["id"], row["renter_telegram_id"], target["broker_id"], target["listing_id"], key,
             lang, preset, text, text if lang == "vi" else None, stamp))
        conn.commit()
        saved = conn.execute("SELECT * FROM renter_questions WHERE id=?", (qid,)).fetchone()
    return {"ok": True, "item": _item(saved, lang, now), "text": _text("C05", lang)}, 200


def list_items(row, key, now):
    target = _target(row, key, now)
    if not target:
        return None
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM renter_questions WHERE request_id=? AND listing_id=? ORDER BY created_at DESC,id DESC",
            (row["id"], target["listing_id"])).fetchall()
        pending = conn.execute(
            "SELECT COUNT(*) FROM renter_questions WHERE request_id=? AND status IN ('queued','sent_to_broker')",
            (row["id"],)).fetchone()[0]
    return {"items": [_item(item, _lang(row), now) for item in rows], "pending": int(pending)}


def _broker_parts(row):
    listing = renter_offers.get_listing(row["listing_id"]) or {}
    parsed = listing.get("parsed") or {}
    title = renter_offers.safe_title(parsed, "vi")
    price = parsed.get("price_vnd")
    price_text = renter_text.money(price / 1_000_000, "vi") if isinstance(price, (int, float)) else "—"
    request = renter.get_request(row["request_id"]) or {}
    need = renter_stock.need_line(request, "vi") or "—"
    question = row["question_vi"] or row["question_src"]
    original = ""
    if row["lang"] != "vi":
        original = (f"\nNguyên văn ({row['lang']}): «{row['question_src']}»" if row["question_vi"]
                    else f"\n{row['question_src']}\n(chưa dịch được, đây là nguyên văn của khách)")
    pronoun = brokers.broker_pronoun(int(row["broker_id"]))
    text = (f"❓ Khách TrueNest hỏi về căn {title} · {price_text}\n«{question}»{original}\n"
            f"Khách cần: {need}.\n{pronoun.capitalize()} trả lời để TrueNest chuyển cho khách. Không ghi số điện thoại, "
            "Zalo hay link: thông tin liên hệ mở cho khách khi chốt giờ xem.")
    return text, title


def dispatch(now=None):
    """Translate/queue new questions and advance the 2h/6h/48h clock."""
    stamp = _now() if now is None else float(now)
    renter.migrate()
    with closing(connect()) as conn:
        rows = [dict(row) for row in conn.execute(
            "SELECT * FROM renter_questions WHERE status IN ('queued','sent_to_broker') ORDER BY created_at,id")]
    made = 0
    alerts = []
    for row in rows:
        with closing(connect()) as conn:
            booked = _booked(conn, row["request_id"], row["broker_id"])
        if row["status"] == "sent_to_broker" and row["delivered_at"] is not None:
            age = stamp - float(row["delivered_at"])
            if age >= EXPIRE_SECONDS:
                with closing(connect()) as conn:
                    conn.execute("UPDATE renter_questions SET status='expired' WHERE id=? AND status='sent_to_broker'", (row["id"],))
                    conn.commit()
                continue
            if not booked and age >= OPS_SECONDS and row["ops_at"] is None:
                broker = renter.offer_broker(row["broker_id"]) or {}
                _text_m01, title = _broker_parts(row)
                alerts.append(f"Câu hỏi khách chưa được trả lời sau 6 giờ: MG {broker.get('display_name') or broker.get('name') or '—'} ({row['broker_id']}), căn {title}. Việc nên làm: nhắn MG.")
                with closing(connect()) as conn:
                    conn.execute("UPDATE renter_questions SET ops_at=? WHERE id=? AND ops_at IS NULL", (stamp, row["id"]))
                    conn.commit()
            if not booked and age >= NUDGE_SECONDS and row["reminded_at"] is None:
                _message, title = _broker_parts(row)
                send_queue.enqueue("askq_nudge", row["id"], int(row["broker_id"]),
                                   {"qid": row["id"], "title": title, "question": row["question_vi"] or row["question_src"]}, now=stamp)
                with closing(connect()) as conn:
                    conn.execute("UPDATE renter_questions SET reminded_at=? WHERE id=? AND reminded_at IS NULL", (stamp, row["id"]))
                    conn.commit()
            continue
        if outbox_block.is_blocked(int(row["broker_id"])):
            broker = renter.offer_broker(row["broker_id"]) or {}
            alerts.append(f"Không gửi được câu hỏi khách cho MG {broker.get('display_name') or broker.get('name') or '—'} ({row['broker_id']}): MG đã chặn Daisy. Việc nên làm: liên hệ MG ngoài bot.")
            with closing(connect()) as conn:
                conn.execute("UPDATE renter_questions SET status='broker_unreachable',ops_at=? WHERE id=? AND status='queued'", (stamp, row["id"]))
                conn.commit()
            continue
        if row["lang"] != "vi" and not row["question_vi"]:
            translated = ai_translate.translate(row["question_src"], "vi", source_lang=row["lang"])
            if translated and not find_contact(translated):
                with closing(connect()) as conn:
                    conn.execute("UPDATE renter_questions SET question_vi=? WHERE id=?", (translated, row["id"]))
                    conn.commit()
        if send_queue.enqueue("askq_question", row["id"], int(row["broker_id"]), {"qid": row["id"]}, now=stamp):
            made += 1
    return {"queued": made, "ops": alerts}


def broker_message(qid):
    with closing(connect()) as conn:
        row = conn.execute("SELECT * FROM renter_questions WHERE id=?", (qid,)).fetchone()
    return _broker_parts(dict(row))[0] if row else None


def mark_delivered(qid, message_id, now=None):
    with closing(connect()) as conn:
        conn.execute("UPDATE renter_questions SET status='sent_to_broker',broker_msg_id=?,delivered_at=?"
                     " WHERE id=? AND status='queued'", (message_id, _now() if now is None else now, qid))
        conn.commit()


def mark_prompt(qid, broker_id, message_id):
    with closing(connect()) as conn:
        cur = conn.execute("UPDATE renter_questions SET prompt_msg_id=? WHERE id=? AND broker_id=?",
                           (message_id, qid, broker_id))
        conn.commit()
        return bool(cur.rowcount)


def question_for_reply(broker_id, message_id):
    if not message_id:
        return None
    with closing(connect()) as conn:
        try:
            row = conn.execute(
                "SELECT * FROM renter_questions WHERE broker_id=? AND (broker_msg_id=? OR prompt_msg_id=?)"
                " ORDER BY created_at DESC LIMIT 1", (broker_id, message_id, message_id)).fetchone()
        except sqlite3.OperationalError as exc:
            if "no such table: renter_questions" not in str(exc).lower():
                raise
            return None
    return dict(row) if row else None


def save_answer(qid, broker_id, answer, now=None):
    answer = str(answer or "").strip()
    with closing(connect()) as conn:
        row = conn.execute("SELECT * FROM renter_questions WHERE id=? AND broker_id=?", (qid, broker_id)).fetchone()
        if not row:
            return {"error": "not_found"}
        row = dict(row)
        if row["status"] == "answered":
            return {"error": "answered"}
        if row["status"] not in WAITING:
            return {"error": "closed"}
        if not 1 <= len(answer) <= 1000:
            return {"error": "bad_field"}
        if find_contact(answer):
            return {"error": "contact_blocked"}
        translated = None
        if row["lang"] != "vi":
            candidate = ai_translate.translate(answer, row["lang"], source_lang="vi")
            translated = candidate if candidate and not find_contact(candidate) else None
        stamp = _now() if now is None else now
        conn.execute("UPDATE renter_questions SET status='answered',answer_vi=?,answer_tr=?,answered_at=?,renter_delivery='queued'"
                     " WHERE id=?", (answer, translated, stamp, qid))
        booked = _booked(conn, row["request_id"], row["broker_id"])
        conn.commit()
    renter.queue_message(row["renter_telegram_id"], "notice:askq_answer", {"qid": qid}, row["request_id"])
    return {"ok": True, "booked": booked}


def invite(qid, broker_id, now=None):
    result = save_answer(qid, broker_id, M07.format(
        you=renter_text.renter_address(), You=renter_text.renter_address(capital=True)), now)
    return result


def notice_content(qid):
    with closing(connect()) as conn:
        row = conn.execute("SELECT * FROM renter_questions WHERE id=?", (qid,)).fetchone()
    if not row:
        return None
    row = dict(row)
    listing = renter_offers.get_listing(row["listing_id"]) or {}
    home = renter_offers.safe_title(listing.get("parsed") or {}, row["lang"])
    lang = row["lang"] if row["lang"] in ("vi", "en") else "vi"
    answer = row["answer_tr"] if lang != "vi" and row["answer_tr"] else row["answer_vi"]
    if lang == "en":
        body = f'The agent answered your question about {home}:\n"{row["question_src"]}"\n→ {answer}'
        if row["answer_tr"]:
            body += "\n" + _text("AUTO", lang)
        elif row["answer_vi"]:
            body += "\n" + _text("C16", lang)
        label = "View home"
    else:
        body = (f"Môi giới đã trả lời câu hỏi của {renter_text.renter_address()} về căn {home}:\n"
                f"«{row['question_src']}»\n→ {answer}")
        label = "Xem căn"
    return body, label, f"/offers/{row['request_id']}/home/{row['home_key']}"


def mark_renter_delivery(qid, value):
    with closing(connect()) as conn:
        conn.execute("UPDATE renter_questions SET renter_delivery=? WHERE id=?", (value, qid))
        conn.commit()
