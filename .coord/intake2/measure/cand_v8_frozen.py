"""Candidate rules for INTAKE2. Tuned on DEV only (gold 300, sim corpus 30, hand variants).
Codex ports the three functions into parser.py as they stand; measure.md holds their numbers.
parser.py is imported read-only from the tree on sys.path."""
import re
import parser as lp


def _low(s):
    return lp._norm(lp._ascii_digits(s))


def _fold(s):
    return lp._strip_accents(_low(s))


def _fold_keep_breve(s):
    """Fold accents but keep "căn" apart from "cần": "can" stays only for cần or plain can."""
    return lp._strip_accents(_low(s).replace("ă", "@"))


GREETING = re.compile(r"^\W*(?:hi+|hello+|hey+|xin\s+chao|chao|good\s+(?:morning|afternoon|evening))(?:\s+(?:everyone|everybody|all|guys|there|moi\s+nguoi|ca\s+nha|anh\s+chi|cac\s+ban))?(?![a-z@])\W*")
OFFER_BODY = re.compile(r"cho\s+thue|for\s+rent|vacancy|available|c[a@]n\s+nay|nha\s+nay|lien\s+he\s+xem")
NOT_HOME = re.compile(r"(?:thue|tim|looking\s+for|need)\s+(?:\S+\s+){0,2}?(?:xe|o\s*to|oto|mat\s+bang|mat\s+tien|kiot|van\s+phong|nhan\s+vien|restaurant|office|shop(?:house)?)(?![a-z@])|(?:cat|dog|kitten|puppy|meo|cun)\b[^\n]{0,20}looking")
HEAD = 110
PREFIX_VETO = re.compile(r"(?<![a-z@])(?:phu\s+hop|danh\s+cho|perfect|ideal|great|neu|ban\s+nao|khach\s+nao|lien\s+he|chuyen|nhan)(?![a-z@])")
SUPPLY = re.compile(r"cho\s+thue|cho\s+muon|for\s+rent|available|for\s+lease|sublet|sublease|sang\s+nhuong|pass\s+lai")
WANT_DWELLING = r"(?:c[a@]n\s+ho|chung\s+cu|nha|phong|studio|villa|biet\s+thu|c[a@]n|\d\s*pn|\d\s*phong\s+ngu)"
SEEK_VI = re.compile(
    r"(?<![a-z@])(?:(?:can|muon|dang|hien|tim|kiem)\s+){1,3}thue(?![a-z@])"
    r"|(?<![a-z@])(?:tim|kiem)\s+(?:(?:cho|giup|ho|gap)\s+)?(?:\S+\s+){0,3}?" + WANT_DWELLING + r"(?![a-z@])"
    r"|(?<![a-z@])can\s+(?:(?:gap|1|mot)\s+)*(?:c[a@]n\s+ho|chung\s+cu|nha\s+nguyen\s+c[a@]n|phong\s+tro|\d\s*pn)(?![a-z@])"
    r"|(?<![a-z@])(?:(?:anh\s+chi|anh\s+em|ban|ae|ac)\s+nao\s+co|co\s+ai\s+(?:co|cho\s+thue)|ai\s+co)\s+[^\n]{0,60}?" + WANT_DWELLING + r"(?![a-z@])")
SEEK_EN = re.compile(
    r"(?<![a-z])(?:looking\s+(?:for|to\s+rent)|searching\s+for|seeking|in\s+search\s+of|"
    r"(?:i|we)\s+(?:need|want)|needs?|wanted|want\s+to\s+rent|"
    r"anyone\s+(?:has|have|got|know)|does\s+anyone|do\s+you\s+have|is\s+there\s+any)"
    r"(?![a-z])[^\n]{0,70}?(?<![a-z])(?:apartments?|flats?|condos?|studios?|villas?|houses?|rooms?|homes?|place|rentals?|accommodation|(?:\d|one|two|three)[\s-]*(?:br|bed(?:room)?s?))(?![a-z])")
NOT_SEEK = re.compile(r"(?:tim|kiem|can|looking\s+for|seeking|need)\s+(?:\S+\s+){0,2}?(?:khach\s+thue|tenants?|nguoi\s+thue|renters?|occupants?|roommates?|flatmates?|housemates?|professionals?)(?![a-z])|rent\s+out(?![a-z])")
AUDIENCE_BEFORE = re.compile(r"(?:(?<![a-z@])(?:ai|ban|anh\s+chi|quy\s+khach|nhieu\s+(?:ban|nguoi|khach)|cac\s+ban|(?:ban|anh\s+chi|khach)\s+nao)\s+(?:(?:dang|can|muon|van)\s+)+|(?<![a-z])(?:if|whoever|anyone\s+who|those|for\s+anyone|for\s+those)\s+(?:you\s*(?:are|'re)?\s+|who\s+(?:are\s+)?)?(?:still\s+|currently\s+)?|(?<![a-z])are\s+you\s+(?:still\s+|currently\s+)?)$")
SUPPLY_LATER = re.compile(r"(?<![a-z@])(?:em|minh|ben\s+em|ben\s+minh|toi|chung\s+toi)\s+(?:dang\s+|hien\s+|van\s+)?(?:co|con)\s+(?:san\s+|\d+\s+|mot\s+|vai\s+)?(?:c[a@]n|phong|nha|studio)(?![a-z@])|(?<![a-z@])(?:con|trong)\s+(?:\d+|mot)\s+(?:c[a@]n|phong)(?![a-z@])|(?<![a-z])(?:i|we)\s+(?:have|'ve\s+got)\s+(?:one|a|an|some|\d+)\b[^\n.]{0,24}?(?<![a-z])(?:in|apartments?|flats?|studios?|houses?|rooms?|units?|villas?)(?![a-z])|this\s+one\s+is\s+for\s+you|xem\s+tin\s+nay|xem\s+ngay")
AD_REST_NEED = re.compile(r"ngan\s+sach|budget|tai\s+chinh|up\s+to|around|tam\s+\d|duoi\s+\d|toi\s+da|khach\s+(?:em|minh)|\bminh\s+can|\bem\s+can|\b(?:i|we)(?:\s+am|'m|\s+are)?\s+(?:need|look|want)|please\s+(?:help|advise|recommend|suggest|dm|pm|let\s+me)|giup")

# Structure of an offer: a fixed rent, a described home, a way to reach the writer, and no voice of need.
_MONEY = r"\d[\d.,]*\s*(?:tr(?:ieu)?\d*|million|mil|m|k|usd|vnd|\$|d)?"
RATE = re.compile(r"(?:^|[^\d])(" + _MONEY + r")\s*(?:/|per\s+|a\s+|mot\s+|moi\s+)\s*(?:thang|th|month|mo|nguoi|person)(?![a-z])|\$\s*\d+[^\n]{0,3}/\s*(?:thang|month|mo)(?![a-z])")
BUDGET_BEFORE = re.compile(r"(?:ngan\s+sach|budget|tai\s+chinh|tam|khoang|duoi|toi\s+da|max|up\s+to|around|under|below|from|tu)\W*(?:\w+\W+){0,2}$")
DETAIL = re.compile(r"\d\s*(?:pn|br|wc|phong\s+ngu|bed)|noi\s+that|furnished|full\s+do|\d\s*(?:m2|m²|sqm)|ban\s+cong|balcony|may\s+lanh|dieu\s+hoa|san\s+(?:de\s+)?xe|gac|camera|khoa\s+van\s+tay|phong\s+sach|brand\s+new|moi\s+(?:xay|100)|view|walk\s+to")
CONTACT = re.compile(r"(?<![a-z@])(?:lh|lien\s+he|inbox|ib|zalo|contact|call|sdt|dm|pm|nhan\s+tin)(?![a-z@])|(?:\+?84|0)[\d .]{8,}")
AI_OPEN = re.compile(r"^ai\s+(?!co\s+(?!nhu\s+cau))(?!biet)")


def offer_shape(text, need_contact=True):
    """A home described and priced by whoever holds it, not a budget."""
    t = _fold_keep_breve(text)
    if AD_REST_NEED.search(t):
        return False
    fixed = any(not BUDGET_BEFORE.search(t[max(0, m.start() - 28):m.start() + 1]) for m in RATE.finditer(t))
    return bool(fixed and DETAIL.search(t) and (CONTACT.search(t) or not need_contact))


def looks_like_renter_request(text):
    """The opening sentence of the post asks for a home. Offers never reach True."""
    if looks_like_sale(text):
        return False                      # the verdict tries sale first; "dang thue" in a sale means rented out
    head = GREETING.sub("", _fold_keep_breve(text).lstrip())[:HEAD]
    head = re.split(r"\n|[.!?](?:\s|$)", head, maxsplit=1)[0]
    m = SEEK_VI.search(head) or SEEK_EN.search(head)
    if not m or NOT_SEEK.search(head) or NOT_HOME.search(head):
        return False
    before = head[:m.start()]
    if AI_OPEN.search(head) and offer_shape(text, need_contact=False):
        return False                      # "Ai can thue...": asks the reader, then offers
    if AUDIENCE_BEFORE.search(before) or SUPPLY_LATER.search(_fold_keep_breve(text)):
        return False                      # the seeker is the reader, or the author goes on to offer a home
    first_line = _fold_keep_breve(text).lstrip().split("\n", 1)[0]
    q = first_line.find("?")
    if q >= 0 and q < HEAD:               # a question used as an advert headline: the rest answers it with an offer
        whole = _fold_keep_breve(text)
        rest = whole[whole.find("?") + 1:]
        if OFFER_BODY.search(whole) or offer_shape(rest) or (len(rest.strip()) > 8 and lp._rental_price_evidence(rest) and not AD_REST_NEED.search(whole)):
            return False
    return not (SUPPLY.search(before) or PREFIX_VETO.search(before) or len(before.split()) > 8)


SALE_OPEN = re.compile(r"^\W*(?:(?:cần|chính\s+chủ|gia\s+đình|nhà\s+em|em|mình|tôi|chủ\s+nhà)\s+)*bán(?![^\W\d_])", re.I)
SALE_ANY = re.compile(r"(?:^|[^\w])(?:cần\s+bán|bán\s+(?:gấp\s+)?(?:nhà|đất|căn|lô|xe|ô\s*tô|oto|chung\s+cư|biệt\s+thự|villa)|for\s+sale|house\s+sale)(?!\w)", re.I)
SALE_EARLY = re.compile(r"(?:^|[^\w])bán(?!\s+(?:kính|đảo|hàng|thời|kết|nguyệt|công))(?![^\W\d_])", re.I)
BILLION = re.compile(r"\d\s*(?:ty|ti|billion|b\s+vnd)(?![a-z])")
RENT_OFFER = re.compile(r"cho\s+thue|cho\s+muon|for\s+rent|for\s+lease|\bthue\b|\brent(?:al)?\b|/\s*thang|/\s*month|\bmonthly\b")
EITHER = re.compile(r"vua\s+ban\s+vua\s+(?:cho\s+)?thue|(?<![a-z])ban\s+(?:gia\s+)?\d[\d.,]*\s*(?:ty|ti)(?:\s*\d{1,3})?[\s,;.-]{0,3}(?:&|\+|/|va|hoac)\s*(?:cho\s+)?thue(?!\s+lai)|(?:ban|nhuong)(?:\s+gap)?\s*(?:hoac|va|/|&|\+)\s*(?:cho\s+)?thue(?!\s+lai)|cho\s+thue\s*(?:hoac|va|/|&|\+)\s*(?:ban|sang|nhuong)|(?:sale|sell)\s*(?:or|and|/|&|\+)\s*(?:for\s+)?rent|rent\s*(?:or|and|/|&|\+)\s*(?:for\s+)?(?:sale|sell)")
SELL = re.compile(r"(?:(?<![^\W\d_])(?<!mua\s)(?<!buôn\s)bán(?![^\W\d_])(?!\s+(?:kính|đảo|hàng|thời|kết|nguyệt|công))|(?<![^\W\d_])(?:selling|sell|for\s+sale|asking|chuyển\s+nhượng|chuyen\s+nhuong|thanh\s+khoản|thanh\s+khoan|cắt\s+lỗ|mua\s+(?:nhà|căn|đất))(?![^\W\d_])|(?<![a-z])ban\s+(?:gap\s+)?(?:nha|can|dat|lo|chung\s+cu|biet\s+thu|studio)(?![a-z]))", re.I)
THIRD_TENANT = r"dang\s+(?:co\s+\S+(?:\s+\S+)?\s+|cho\s+(?:\S+\s+){0,3}?)thue|co\s+san\s+khach(?:\s+thue)?|kin\s+khach|nguoi\s+thue\s+hien\s+tai|ben\s+thu\s+(?:3|ba)\s+thue|currently\s+(?:rented|leased|tenanted)|with\s+(?:\S+\s+){0,3}?tenants?|tenants?\s+in\s+place|fully\s+(?:occupied|rented|leased)"
THIRD = re.compile(THIRD_TENANT)
SITTING = re.compile(r"dang\s+thue|hop\s+dong\s+thue|" + THIRD_TENANT)
YIELD = re.compile(r"\d\s*%\s*(?:/|mot|moi|per|a)?\s*(?:nam|year)|ty\s+suat\s+(?:loi|cho)|yield\s*\W{0,3}\d")
DEED = re.compile(r"sổ\s+(?:hồng|đỏ|lâu\s+dài)|sang\s+tên|hđmb|hợp\s+đồng\s+mua\s+bán")
TRANSFER = re.compile(r"nhuong\s+lai|sang\s+nhuong")
PASS_CONTRACT = re.compile(r"(?:chuyen\s+nhuong|nhuong|sang|pass|ban)\s+(?:lai\s+)?(?:hop\s+dong|hd)(?![a-z])|thue\s+lai\s+(?:hop\s+dong|hd)(?![a-z])|tiep\s+quan\s+(?:hop\s+dong|hd)(?![a-z])")
LEASE_LEFT = re.compile(r"(?:hop\s+dong|hd)\s+(?:thue\s+)?con(?![a-z])|con\s+(?:lai\s+)?\d+\s+thang|(?:minh|em|toi)\s+dang\s+thue|(?<![a-z])pass\s+(?:lai|phong|can|nha)(?![a-z])|sublet|sublease|lease\s+(?:transfer|take)|take\s*over")
BUILDING = re.compile(r"toan\s+bo\s+toa|nguyen\s+toa|ca\s+toa|toa\s+(?:can\s+ho|nha|chdv)|(?:apartment|serviced|whole|entire)\s+building|day\s+(?:phong|tro)")
EARNING = re.compile(r"kin\s+(?:khach|phong)|full\s+(?:khach|phong)|fully\s+(?:occupied|leased|rented)|doanh\s+thu|revenue|cash\s*flow")
NOT_ASSET = re.compile(r"cho\s+thue|for\s+rent|lease|rental|doi\s+tac|hop\s+tac|thue\s+thau|can\s+thue|tim\s+thue|con\s+(?:\d+\s+|vai\s+|it\s+|mot\s+)?(?:phong|can)(?![a-z])|phong\s+trong|available|vacan")


def looks_like_sale(text):
    """A post that sells: opens with bán, or says for sale, and offers no rent early on.
    A sale post with a sitting tenant still opens with bán and quotes billions."""
    low, fold = _low(text), _fold(text)
    if EITHER.search(fold):
        return False                      # offered both ways: still a rental the broker can list
    billed = BILLION.search(fold)
    if not billed and (PASS_CONTRACT.search(fold) or (LEASE_LEFT.search(fold) and not SALE_OPEN.search(low) and not THIRD.search(fold))):
        return False                      # the lease changes hands, not the home: a rental the next tenant can take on
    if not re.match(r"\W*(?:cho\s+thue|for\s+rent|for\s+lease)", fold) and ((SELL.search(low) or SELL.search(fold)) and (billed or SITTING.search(fold) or YIELD.search(fold) or DEED.search(low)) or (billed and THIRD.search(fold))):
        return True                       # the pair decides, wherever the sale word sits, tenant or not; billions with a tenant in place need no sale word
    if not re.match(r"\W*(?:cho\s+thue|for\s+rent|for\s+lease)", fold) and TRANSFER.search(fold) and (billed or YIELD.search(fold) or DEED.search(low)):
        return True                       # "nhuong lai" alone is often a lease, so it needs proof of ownership or a sale price
    if BUILDING.search(fold) and (EARNING.search(fold) or "dòng tiền" in low) and not NOT_ASSET.search(fold):
        return True                       # a whole building that already earns, offered to nobody as a tenant
    billion, rent = BILLION.search(fold), RENT_OFFER.search(fold)
    if billion and (not rent or billion.start() < rent.start()):
        return True                       # a home priced in billions before any rent word, even with a sitting tenant
    if RENT_OFFER.search(fold[:60]):
        return False
    opens = bool(SALE_OPEN.search(low) or SALE_EARLY.search(low[:60]))
    if opens and BILLION.search(fold):
        return True
    if RENT_OFFER.search(fold):
        return False
    return opens or bool(SALE_ANY.search(low))


# ---- several rent prices ----------------------------------------------------
_UNIT = r"(?:tr|trieu|million|mil|mln)(?![a-z])"
_NUM = r"\d{1,3}(?:[.,]\d{1,3})?"
_FULL = r"\d{1,3}(?:[.,]\d{3}){2}"
_BADGE = re.compile(r"₫\s*[\d.,]+(?:\s*-\s*\d+)?")
_RANGES = (re.compile(rf"(?<![\d.,]){_NUM}\s*(?:{_UNIT})?\s*(?:-|–|—|~|den|to)\s*{_NUM}\s*{_UNIT}"),
           re.compile(rf"(?<![\d.,]){_FULL}\s*(?:vnd|d|dong)?\s*(?:-|–|—|~|den|to)\s*{_FULL}"))
_PAIR = re.compile(rf"(?<![\d.,])({_NUM})\s*(?:&|va|and|/)\s*({_NUM})\s*{_UNIT}")
_AMT = re.compile(
    rf"(?<![\d.,])({_NUM})\s*tr(\d{{1,3}})(?![\d])"          # 5tr5
    rf"|(?<![\d.,])({_FULL})(?![\d.,])"                      # 12.000.000
    rf"|(?<![\d.,])({_NUM})\s*{_UNIT}"                       # 12tr, 12,5 trieu
    rf"|(?<![\d.,])({_NUM})\s*m(?![a-z0-9²])(?=\s*(?:/\s*(?:month|mo|thang)|vnd))")  # 12m/month
_SKIP_BEFORE = re.compile(
    r"(?:\b(?:coc|deposit)\b[^\n]{0,14}|\b(?:dien|nuoc(?!\s+ngoai)|electric|water|phi|fee|quan\s+ly|management|cu|old|giam|discount|sale|"
    r"internet|wifi|tiet\s+kiem|save|chi\s+phi|doanh\s+thu|dong\s+tien|hon|revenue|income)\b[^\n\d]{0,14})$")
_LIST_M = re.compile(r"(?:studio|\d\s*(?:br|pn)|phong|room|small|medium|large)\s*[:\-]?\s*(\d{1,3}(?:[.,]\d)?)\s*m(?![a-z0-9²])")
_SKIP_AFTER = re.compile(r"\s*(?:coc|deposit|dien|nuoc|phi|/\s*(?:nguoi|person|m2|m²|ngay|day|night|dem|kwh|so|khoi|m3))")


def _to_millions(m):
    if m.group(1):
        return float(m.group(1).replace(",", ".")) + float("0." + m.group(2))
    if m.group(3):
        return float(re.sub(r"[.,]", "", m.group(3))) / 1e6
    return float((m.group(4) or m.group(5)).replace(",", "."))


def rent_amounts(text):
    """Distinct amounts that read as a monthly rent, in millions of dong, in order of first appearance."""
    t = _BADGE.sub(" ", re.sub(r"#\S+", " ", _fold(text)))
    out = []
    def keep(value):
        if 1.5 <= value <= 300 and value not in out:
            out.append(value)
    for m in _PAIR.finditer(t):
        keep(float(m.group(1).replace(",", "."))); keep(float(m.group(2).replace(",", ".")))
    for m in _LIST_M.finditer(t):
        keep(float(m.group(1).replace(",", ".")))
    t = _PAIR.sub(" ", t)
    for pattern in _RANGES:             # a range is one advertised price, parser.parse_price reads its minimum
        t = pattern.sub(" ", t)
    for m in _AMT.finditer(t):
        if not _SKIP_BEFORE.search(t[max(0, m.start() - 26):m.start()]) and not _SKIP_AFTER.match(t[m.end():m.end() + 14]):
            keep(_to_millions(m))
    return out


def has_several_prices(text):
    return len(rent_amounts(text)) >= 2


