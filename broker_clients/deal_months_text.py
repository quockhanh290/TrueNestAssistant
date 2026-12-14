"""DEALMONTHS 12/12: the words of the bot's «lease months» step when a deal is recorded (readiness N10).

The rent fee is halved for a lease under TRUENEST_FEE_SHORT_LEASE_MONTHS, and the mini app deal form already has the
lease-months field; the bot did not ask, so a short lease recorded by bot paid the full fee.

Every sentence here except QUESTION is the mini app's own, already approved with its English (webapp/broker_text.EN).
QUESTION is new: Khanh approved its Vietnamese and English verbatim 12/12 (QUESTION_EN_APPROVED). Setting the flag
back to False makes a broker who chose English (core.broker_lang) see the whole step in Vietnamese, never a mixed
message (step_lang decides once for the question, note, buttons and error).
"""

QUESTION = "Thời hạn thuê bao nhiêu tháng ạ? Chọn nhanh hoặc gõ số tháng."
QUESTION_EN = "How many months is the lease? Tap one or type the number of months."
QUESTION_EN_APPROVED = True           # Khanh duyet nguyen van vi + en 12/12

# Reused verbatim from the mini app deal form (webapp/static/v3/pages-forms-more.js, forms3.js).
HALF_NOTE = "Phí tính theo số tháng thuê: 6 tháng bằng nửa phí 12 tháng. Bỏ trống = tính 12 tháng."   # FEEMONTH 13/12 (cho Khanh duyet nguyen van)
MONTHS_LABEL = "{n} tháng"
LEASE_LABEL = "Thời hạn thuê (tháng)"
LEASE_ERROR = "Thời hạn thuê từ 1 đến 60 tháng"
SKIP = "Bỏ qua"
CANCEL = "Hủy"

REUSED = (HALF_NOTE, MONTHS_LABEL, LEASE_LABEL, LEASE_ERROR, SKIP, CANCEL)

# Quick picks: the mini app's 6 / 12 / 24 plus 3, so a short lease is one tap too.
QUICK_MONTHS = (3, 6, 12, 24)


def text_for(lang, vi):
    """The approved English of one sentence of this step when lang is 'en', else the Vietnamese. English comes from
    the mini app's BROKER-EN table (webapp/broker_text.EN, same Vietnamese key) or, for QUESTION, only once approved."""
    if lang != "en":
        return vi
    if vi == QUESTION:
        return QUESTION_EN if QUESTION_EN_APPROVED else vi
    from webapp.broker_text import EN
    return EN.get(vi) or vi


def step_lang(broker_id):
    """'en' only when the broker chose English (core.broker_lang, BOTLANG) AND the question's English is approved:
    the whole step (question, note, buttons, error) then goes out in one language."""
    from core.broker_lang import broker_lang
    return "en" if QUESTION_EN_APPROVED and broker_lang(broker_id) == "en" else "vi"
