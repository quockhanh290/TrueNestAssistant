"""SECFIX 14/12 (4): does one customer chat line ask about renting?  Secretary-only rule (no telegram, no I/O).

The shared renter-request test (broker_clients/client_request) stays as it is for the client intake flow; this
module only ADDS signals that matter in a one-to-one chat with a broker -- price, availability, viewing, move-in
date, lease term, deposit, "this flat" -- using the housing words of the Radar intent filter
(.coord/leadharness/radar_src/legacy/demand_pulse_intent.py: HOUSING_VN, HOUSING_NOUNS, QUESTION_WORDS).
Greetings, thanks and private talk match nothing here and stay unread."""
import re
import unicodedata


def fold(text):
    """Lower-case, accents removed (đ -> d): chat text is often typed without accents."""
    s = unicodedata.normalize("NFD", (text or "").lower()).replace("đ", "d")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


_HOUSE = (r"(nha|phong|can ho|can|studio|tro|chung cu|villa|apartment|flat|room|house|condo|place|bedroom|rental)")
_NUM = r"\d+(?:[.,]\d+)?"
_RULES = [
    # housing demand verbs (Radar HOUSING_VN / DANG_TIM / NEED_HOUSING)
    r"\b(thue|tim|can thue|muon thue|dang tim|can tim)\s+(?:\w+\s+){0,2}" + _HOUSE + r"\b",
    r"\b(looking (for|to rent)|searching for|need|want)\b.{0,30}\b" + _HOUSE + r"\b",
    r"\b(for rent|to rent|rent)\b", r"\bthue\b",
    # bedrooms / bathrooms / room specs (pn, br, wc, phong ngu)
    r"\b\d\s*(pn|br|bed|bedroom|phong ngu|phong)\b", r"\b(wc|toilet|ban cong|balcony|furnished|noi that)\b",
    # price: amounts and asking the price
    r"\b" + _NUM + r"\s*(tr|trieu|cu|usd|vnd|dong)\b", r"\d\s*\$|\$\s*\d", r"\b" + _NUM + r"\s*(tr|trieu)\s*/?\s*(thang|th)\b",
    r"\b(gia(?!\s+(dinh|dao|dung|su))|bao gia|xin gia|price|rent per|how much|bao nhieu tien|nhieu tien|gia nhieu|gia sao|gia bn|gia bao nhieu)\b",
    # availability
    r"\bcon\s+(trong|phong|can|nha|ko|k|khong)\b", r"\b(still available|available|vacant)\b", r"\bcon trong\b",
    # viewing
    r"\b(xem|di xem|view|viewing|see)\s+(?:\w+\s+){0,3}(nha|phong|can|place|flat|apartment|room|it|this)\b",
    r"\b(xem nha|xem phong|xem can)\b",
    # move-in date
    r"\b(vao o|don vao|chuyen vao|dan vao|nhan phong|nhan nha|move in|moving in|move-in)\b",
    r"\b(thang sau|dau thang|cuoi thang|tuan sau)\s+(em\s+|minh\s+|toi\s+|e\s+)?(vao|don|chuyen)\b",
    r"\b(vao|don|chuyen)\s+(vao\s+)?(ngay\s+\d|thang\s+\d|dau thang|tuan sau)",
    # lease term and deposit
    r"\b(hop dong|thoi han thue|lease|minimum stay|thue dai han|thue ngan han)\b",
    r"\b(thue|hop dong)\s+\d+\s*(thang|nam|month|year)\b", r"\b(coc|dat coc|deposit)\b",
    # "this flat / this room" with a question word
    r"\b(can|phong|nha)\s+(nay|do|kia)\b.{0,30}\b(con|gia|xem|thue|bao nhieu)\b",
    r"\b(con|gia|xem|thue)\b.{0,30}\b(can|phong|nha)\s+(nay|do|kia)\b",
    r"\bnha\s+nay\b",
]
_RES = [re.compile(r, re.IGNORECASE) for r in _RULES]
# "an" / "phong" alone are common words: a bare housing noun is never enough (all rules above pair it with a verb,
# number or question word).


def looks_like_rental_ask(text):
    t = fold(text)
    if len(t) < 3:
        return False
    return any(r.search(t) for r in _RES)


def is_rental(text):
    """Stable entry point for outside scoring: True when the chat line asks about renting."""
    return looks_like_rental_ask(text)
