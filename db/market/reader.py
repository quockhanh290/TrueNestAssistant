"""Quy tac dem "chu de" trong van ban (khach cau gi / tin dang co noi toi gi).

Dung chung cho tin cua khach (cau) va tin dang cho thue (cung). Van ban duoc bo dau, ha chu thuong
truoc khi so (xem fold). Moi chu de la MOT mau regex = "van ban co nhac toi chu de nay".
Day la dem bang TU KHOA, khong dung AI.  Do chinh xac: xem manual_check.json + bao cao.

Khong chua du lieu ca nhan.
"""
from __future__ import annotations

import re
import unicodedata


def fold(text: str) -> str:
    """Chu thuong, bo dau tieng Viet (d-gach -> d), giu chu so."""
    t = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


# (id, nhan tieng Viet, nhom, regex tren van ban da fold)
# nhom: core = thong tin co ban; home = dac diem can; money = tien; legal = giay to/hop dong; place = vi tri
TOPICS = [
    ("furnished", "Noi that (day du / co ban)", "home", r"noi that|furnish|full do|day du do|do dac"),
    ("pets", "Nuoi thu cung (cho/meo)", "home", r"thu cung|\bpets?\b|\bdogs?\b|\bcats?\b|\bpuppy|kitten|\bcho\b|\bmeo\b|nuoi (cho|meo)"),
    ("car_parking", "Cho de o to", "home", r"o to|\boto\b|car ?park|parking for (a )?car|\bgarage\b|\bgara\b|ham (de )?xe|do xe hoi|dau o to|\bcar\b"),
    ("parking", "Cho de xe (bat ky)", "home", r"giu xe|de xe|do xe|bai xe|parking|dau xe|xe may|motorbike|scooter|\bbike"),
    ("quiet", "Yen tinh", "home", r"yen tinh|\bquiet\b|peaceful|\bcalm\b|it on|khong on|not noisy|low noise"),
    ("no_noise_construction", "Khong gan cong trinh / on", "home", r"cong trinh|construction|\bnoise|noisy|on ao"),
    ("no_mold", "Khong am moc", "home", r"am moc|\bmou?ld\b|\bdamp\b|am thap|mui hoi|\bsmell"),
    ("light", "Anh sang / thoang / cua so", "home", r"anh sang|natural light|\bbright\b|\bsunny\b|sunlight|thoang|cua so|\bwindows?\b|nhieu nang|co nang|nang (chieu|som|nhieu)|du nang"),
    ("balcony", "Ban cong", "home", r"ban cong|balcon"),
    ("kitchen", "Bep (bep rieng / nau an)", "home", r"\bbep\b|kitchen|nau an|cooking|\bcook\b"),
    ("washer", "May giat", "home", r"may giat|washing|washer|laundry|\bdryer\b|may say"),
    ("aircon", "May lanh / dieu hoa", "home", r"may lanh|dieu hoa|air ?con|\bac\b|air condition"),
    ("wifi", "Wifi / internet", "home", r"wi-?fi|internet|cap quang|fiber|\bmang\b"),
    ("pool_gym", "Ho boi / gym", "home", r"ho boi|\bpool\b|swimming|\bgym\b|fitness|phong tap"),
    ("elevator", "Thang may", "home", r"thang may|elevator|\blift\b"),
    ("floor", "Tang (cao / thap / so tang)", "home", r"tang cao|tang thap|tang tret|high floor|low floor|ground floor|top floor|\btang \d|\d(st|nd|rd|th) floor|floor \d|\bfloor\b"),
    ("view", "View (bien / song / thanh pho)", "home", r"\bview\b|huong (bien|song|thanh pho)|nhin (ra )?(bien|song)|sea view|ocean|river"),
    ("workspace", "Cho lam viec / ban lam viec", "home", r"lam viec|workspace|work ?space|\bdesk\b|work from home|\bwfh\b|\bremote\b|cowork|phong lam viec|home office"),
    ("safety", "An ninh / bao ve / camera", "home", r"an ninh|security|\bsafe\b|bao ve|camera|gated|khoa van tay|smart ?lock|cong tu"),
    ("ev", "Sac xe dien", "home", r"xe dien|\bev\b|charging|sac xe|e-?scooter"),
    ("bathroom", "Phong tam (rieng / so luong)", "home", r"phong tam|\bwc\b|toilet|bathroom|bon tam|bathtub|\bbath\b"),
    ("shared_private", "O ghep / phong rieng / khep kin", "home", r"o ghep|share[d]?\b|roommate|phong rieng|private room|khep kin|rieng biet|chung chu|own entrance"),
    ("area_size", "Dien tich (m2)", "home", r"\bm2\b|m²|sqm|met vuong|square met|dien tich|\barea of\b"),
    ("deposit", "Coc (may thang)", "money", r"\bcoc\b|dat coc|deposit"),
    ("utilities", "Gia dien nuoc / bao gom hoa don", "money", r"gia dien|tien dien|tien nuoc|dien nuoc|electric|water bill|utilit|bills? (are )?included|\bbills?\b|gia nuoc|\bk\s?wh\b|/kwh"),
    ("mgmt_fee", "Phi quan ly / dich vu / ve sinh", "money", r"phi quan ly|phi dich vu|management fee|service fee|phi ve sinh|cleaning fee|phi gui xe|dich vu phong"),
    ("negotiable", "Thuong luong gia", "money", r"thuong luong|thoa thuan|negotiab|bargain|fix gia|co the giam|best price"),
    ("contract", "Hop dong (loai, thoi han)", "legal", r"hop dong|contract|lease agreement|\bhdong\b|ky hop dong"),
    ("invoice", "Xuat hoa don / VAT", "legal", r"hoa don|\bvat\b|invoice|receipt|xuat hd"),
    ("registration", "Dang ky tam tru / giay to", "legal", r"tam tru|residen|\bvisa\b|registration|\bho khau|\bcccd\b|passport|ho chieu|tam vang|work permit|giay phep lao dong|\bcct\b|\bkt3\b"),
    ("foreigner", "Nguoi nuoc ngoai thue duoc", "legal", r"nguoi nuoc ngoai|foreigner|expat|khach tay|nguoi tay|cho tay|for tay|khach nuoc ngoai|western"),
    ("near_beach", "Gan bien", "place", r"gan bien|near (the )?beach|my khe|beach|bien \d|sat bien|mat bien|\bphut\b.{0,15}\bbien"),
    ("near_school", "Gan truong hoc", "place", r"truong|\bschool|kindergarten|mam non|dai hoc|universit|\bvinschool|\bsis\b|\bapec\b"),
    ("near_amenities", "Gan cho / sieu thi / quan ca phe / tien ich", "place", r"gan cho\b|sieu thi|supermarket|coffee|\bcafe\b|\bgym\b.{0,5}gan|convenien|tien ich xung quanh|market|\bshops?\b|restaurant|nha hang"),
    ("near_center", "Gan trung tam / san bay / cong viec", "place", r"trung tam|center|centre|downtown|san bay|airport|\bcau (rong|han|song han)|dragon bridge|han river|vincom|lotte"),
    ("family_kids", "Gia dinh / tre em", "household", r"gia dinh|\bfamily\b|con nho|tre em|\bchild|\bkids?\b|\bbaby\b|\bdaughter\b|\bmy son\b|con trai|con gai|\bem be\b"),
    ("couple", "Cap doi / vo chong", "household", r"cap doi|vo chong|\bcouple\b|\bhusband|\bwife\b|\bpartner\b"),
    ("solo", "O mot minh / 1 nguoi", "household", r"\b1 nguoi\b|mot minh|\bsolo\b|just me|\bmyself\b|\balone\b|one person|\b1 person|for me\b|\b1 pax"),
    ("area_by_map", "Khoanh khu vuc tren anh / ban do (khong ghi ten khu)", "place", r"attached (map|photo|image|picture)|red[- ]?(circle|circled)|circled|highlighted|\bmarked\b|in this area|(this|the|same) area|nhu (tren|hinh|anh|trong)|trong (hinh|anh)|duoc danh dau|khoanh|khu vuc (nhu|trong) |nhu ben|as shown|shown (on|in)|see (map|photo)"),
    ("ask_photos", "Xin anh / video / so sanh", "ask", r"(send|share|dm|inbox|\bib\b|\bpm\b|gui|xin|kem|include|comment|cmt|show)\W+(?:\w+\W+){0,8}?(photos?|pictures?|pics?|videos?|\banh\b|\bhinh\b|clip)|(photos?|pictures?|pics?|videos?)\W+(and|or|\+|&)\W+(price|gia|location|video)"),
    ("ask_location", "Xin vi tri chinh xac / ghim ban do", "ask", r"(exact|precise|specific) (location|address|pin)|google ?maps? (link|pin)|maps? link|\bpin\b.{0,15}(location|map)|dia chi (cu the|chinh xac)|vi tri (cu the|chinh xac)|gui (vi tri|dia chi|link map)|location details|share .{0,12}location"),
    ("ask_price", "Xin bao gia / gia chi tiet", "ask", r"bao gia|bao giup|gui gia|monthly price|exact price|price (and|\+)|send (me )?(the )?price|gia (va|\+) |report .{0,20}price"),    ("move_in", "Ngay vao o", "core", r"vao o|nhan phong|move[- ]?in|from \w+ \d|\bstart(ing)?\b|tu ngay|tu \d+/\d+|available (from|now)|ngay trong|thue ngay|asap|as soon as|sap toi|from (the )?\d+|tu thang"),
    ("lease_term", "Thoi han thue", "core", r"dai han|long[- ]term|ngan han|short[- ]term|\d+ thang\b|\d+[- ]months?\b|\d+ nam\b|\d+ years?\b|\d+ weeks?\b|6 thang|1 nam|nua nam|monthly|theo thang|lau dai"),
]

TOPIC_IDS = [t[0] for t in TOPICS]
TOPIC_LABEL = {t[0]: t[1] for t in TOPICS}
TOPIC_GROUP = {t[0]: t[2] for t in TOPICS}
_RX = {t[0]: re.compile(t[3]) for t in TOPICS}

# Khach noi "khong nuoi thu cung" thi KHONG phai la can o nuoi: loai khoi dem phia cau
_PET_NEG = re.compile(r"no pets?\b|no animals?|khong nuoi|khong co (thu cung|cho|meo|pet)|without pets?|pets? (not|none)|khong cho nuoi|cam (nuoi|thu cung|pet)")
_PET_STRICT = re.compile(r"thu cung|\bpets?\b|\bdogs?\b|\bcats?\b|\bpuppy|kitten|\bmeo\b|nuoi (cho|meo)|\bcon cho\b|\bchu cho\b|\bcho (to|lon|nho|cung)\b|pet[- ]friendly|\bchihuahua|\bpoodle|\bcorgi")


def topics_in(text: str, side: str = "demand") -> set:
    """Tap chu de co nhac toi.  side='demand': khach (loai phu dinh thu cung); 'supply': tin dang."""
    t = fold(text)
    found = set()
    for tid, rx in _RX.items():
        if tid == "pets":
            if _PET_STRICT.search(t):
                if side == "demand" and _PET_NEG.search(t) and not re.search(r"pet[- ]friendly|co (cho|meo)|have (a )?(cat|dog)|\bmy (cat|dog)", t):
                    continue
                found.add(tid)
            continue
        if rx.search(t):
            found.add(tid)
    return found


_VN_CHARS = re.compile("[ăâđêôơưàáạảãấầẩẫậắằẳẵặèéẹẻẽếềểễệìíịỉĩòóọỏõốồổỗộớờởỡợùúụủũứừửữựỳýỵỷỹ]", re.I)
_VN_WORDS = re.compile(r"\b(toi|minh|em|chung toi|can thue|can tim|tim nha|tim can|tim thue|can ho|phong ngu|trieu|ngan sach|tai chinh|khu vuc|xin chao|giup|nhe|ak|ban|gia dinh|nguyen can|vao o|gan|cho thue|khach)\b")


def is_vietnamese(text: str) -> bool:
    """True neu bai viet bang tieng Viet (khong phai quoc tich nguoi dang)."""
    raw = text or ""
    letters = sum(1 for ch in raw if ch.isalpha())
    if letters == 0:
        return False
    vn = len(_VN_CHARS.findall(raw))
    words = len(_VN_WORDS.findall(fold(raw)))
    return words >= 3 or (vn / letters >= 0.03 and words >= 1) or vn / letters >= 0.08

# Các helper chuyển nguyên hành vi từ measure.py.
def text_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", fold(text))[:140]


def quant(values, q):
    values = sorted(values)
    if not values:
        return None
    i = (len(values) - 1) * q
    lo = int(i)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (i - lo)


def budget_vnd(parsed):
    value = parsed.get("max_price") or parsed.get("min_price")
    if parsed.get("price_basis") == "per_person":
        return None
    return value

