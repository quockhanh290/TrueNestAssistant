"""Single-source listing code table reader (data/listing_codes.json)."""
import json
import re
import unicodedata
from datetime import date as date_type
from pathlib import Path

from geo import cities

CODE_TABLE = json.loads((Path(__file__).resolve().parent.parent.joinpath("data") / "listing_codes.json").read_text(encoding="utf-8"))
ALIASES = json.loads((Path(__file__).resolve().parent.parent.joinpath("data") / "listing_aliases.json").read_text(encoding="utf-8"))

# Older catalogue data contains only the four cardinal balcony directions.
# Public pages also store these four diagonal codes, so keep them in the same
# language-keyed table instead of making each renderer maintain its own labels.
CODE_TABLE.setdefault("balcony_direction", {}).update({
    "northeast": {"vi": "Đông Bắc", "en": "Northeast", "ko": "북동쪽",
                  "zh": "东北", "ru": "северо-восток"},
    "southeast": {"vi": "Đông Nam", "en": "Southeast", "ko": "남동쪽",
                  "zh": "东南", "ru": "юго-восток"},
    "southwest": {"vi": "Tây Nam", "en": "Southwest", "ko": "남서쪽",
                  "zh": "西南", "ru": "юго-запад"},
    "northwest": {"vi": "Tây Bắc", "en": "Northwest", "ko": "북서쪽",
                  "zh": "西北", "ru": "северо-запад"},
})

_PUBLIC_TEXT = {
    "market_very_good": ("Rất tốt", "Excellent", "매우 좋음", "非常划算", "Очень выгодно"),
    "market_good": ("Tốt", "Good", "좋음", "划算", "Выгодно"),
    "market_fair": ("Hợp lý", "Fair", "적정", "合理", "Разумно"),
    "market_high": ("Cao", "High", "높음", "偏高", "Высоко"),
    "market_very_high": ("Rất cao", "Very high", "매우 높음", "很高", "Очень высоко"),
    "market_lower": ("thấp hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà",
                     "{pct}% below the median of homes in the same district, bedrooms and type",
                     "같은 구·침실 수·유형 매물 중앙값보다 {pct}% 낮음",
                     "比同区同卧室数同类型房源的中位价低 {pct}%",
                     "на {pct}% ниже медианы объектов того же района, числа спален и типа"),
    "market_higher": ("cao hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà",
                      "{pct}% above the median of homes in the same district, bedrooms and type",
                      "같은 구·침실 수·유형 매물 중앙값보다 {pct}% 높음",
                      "比同区同卧室数同类型房源的中位价高 {pct}%",
                      "на {pct}% выше медианы объектов того же района, числа спален и типа"),
    "market_equal": ("ngang trung vị căn cùng quận, số PN, loại nhà",
                     "in line with the median of homes in the same district, bedrooms and type",
                     "같은 구·침실 수·유형 매물 중앙값 수준",
                     "与同区同卧室数同类型房源的中位价相当",
                     "на уровне медианы объектов того же района, числа спален и типа"),
    "uncertain_warning": ("⚠️ Chưa xác nhận còn trống.", "⚠️ Availability has not been confirmed.",
                          "⚠️ 공실 여부가 확인되지 않았습니다.", "⚠️ 尚未确认是否有空房。",
                          "⚠️ Наличие свободного жилья не подтверждено."),
}
_PUBLIC_LANG_INDEX = {"vi": 0, "en": 1, "ko": 2, "zh": 3, "ru": 4}


def public_text(key, lang="vi", **values):
    """Small domain-owned text set shared by non-UI localization adapters."""
    options = _PUBLIC_TEXT.get(key)
    if not options:
        return key
    value = options[_PUBLIC_LANG_INDEX.get(lang, 0)]
    return value.format(**values)

_UTILITY_TRIGGERS = {
    "electricity_unit": r"(?<!xe )(?<!toan )\bdien(?! (tich|thoai|bien|ban|vien|mao|hinh|may|thoai|ngoc|nam|hong|tu))\b|electricity|electric\b(?! (vehicle|bike|car|scooter|motor|kettle|appliance|stove|and gasoline))|\bpower\b",
    "water_unit": r"(?<!non )\bnuoc\b(?! (ngoai|nong|uong|hoa|mat|mia|ep|suoi|non|bien|beach|man|market|area))|\bnc\b|\bn\.(?=\s*\d)|(?<!hot )(?<!salt )\bwater\b(?! (heater|heating|view|park|front|purifier|filter|filtration|system|sports|pu))",
}
_VIEW_TRIGGER = r"(?<!to )(?<!a )(?<!arrange )\bviews?\b(?! (the|this|room|house|apartment|unit|photos|more|now|from glass))|nhin ra|huong nhin|tam nhin|overlook(s|ing)?|huong (bien|song|nui|ho)"
_MONTH_UNIT = r"(?:thang|months?|mo\b)"
_TERM_UNIT = r"(?:thang|months?|mo\b|nam|years?|yrs?)"
_TERM_CUE = r"(?:minimum|\bmin\b|at least|toi thieu|hop dong|\bhd\b|contracts?|lease|\bthue\b|\bky\b|stay|below)"
_PAYMENT_CUE = r"(?:\bcoc\b|deposit|\bdong\b|thanh toan|payment|\bpay\b)"
_UTILITY_FEE = r"(?:service|phi dich vu|phi quan ly|cleaning|internet|wifi|rac)\b"

def _months(number, unit):
    return int(number) * (12 if re.fullmatch(r"nam|years?|yrs?", unit) else 1)

def _price(value):
    match = re.search(r"\d[\d.,]*\s*(k|d|vnd|dong)?\b", value)
    if not match:
        return None
    raw, suffix = match.group(0), (match.group(1) or "").lower()
    numeric = re.sub(r"\s*(k|d|vnd|dong)\b", "", raw).strip()
    if re.fullmatch(r"\d{1,3}[.,]\d{3}(?:[.,]\d{3})*", numeric):
        value = int(re.sub(r"[.,]", "", numeric))
    else:
        value = float(numeric.replace(",", "."))
    return int(value * 1000) if suffix == "k" else int(value)

def _fold(text):
    """Accent-fold while preserving one output position per input character."""
    text = str(text or "")
    def fold_char(char):
        if char in "đĐ":
            return "d"
        base = unicodedata.normalize("NFD", char)[0]
        return base.lower() if len(base.lower()) == 1 else base
    return "".join(fold_char(char) for char in text)

def match_field(field, text):
    """Return ordered alias matches, including source spans on the input text."""
    original = str(text or "")
    needs_nfkc = any(0x1D400 <= ord(char) <= 0x1D7FF or
                     0xFF00 <= ord(char) <= 0xFFEF for char in original)
    normalized = unicodedata.normalize("NFKC", original) if needs_nfkc else original
    folded = _fold(normalized); hits = []

    def snippet(start, end, left=30, right=50):
        """Return readable evidence without cutting the first word in half."""
        begin = max(0, start-left)
        while begin and original[begin-1].isalnum():
            begin -= 1
        return original[begin:end+right]
    span_map = None
    if normalized != original:
        # Map each NFKC output character back to the source character that
        # introduced it; combining marks may compose without adding a column.
        span_map = []
        previous = ""
        for index in range(len(original)):
            current = unicodedata.normalize("NFKC", original[:index + 1])
            if len(current) > len(previous):
                span_map.extend([index] * (len(current) - len(previous)))
            previous = current

    def finish(items):
        if span_map is None:
            return sorted(items, key=lambda hit: (hit["span"][0], hit["span"][1], str(hit["code"])))
        mapped = []
        for hit in items:
            start, end = hit["span"]
            copy = dict(hit)
            source_start = span_map[start] if start < len(span_map) else len(original)
            source_end = span_map[end - 1] + 1 if end else source_start
            copy["span"] = (source_start, source_end)
            copy["snippet"] = original[max(0, source_start-30):source_end+50]
            mapped.append(copy)
        return sorted(mapped, key=lambda hit: (hit["span"][0], hit["span"][1], str(hit["code"])))
    if field == "pet_policy":
        for code, patterns in ALIASES.get(field, {}).items():
            for pattern in patterns:
                for m in re.finditer(pattern, folded):
                    if (code == "short_term" and
                            any("range" in hit and 0 <= hit["span"][0] - m.end() <= 20
                                for hit in hits)):
                        continue
                    hits.append({"code": code, "span": m.span(),
                                 "snippet": str(text)[max(0, m.start()-30):m.end()+50]})
        # These policies are mutually exclusive at the phrase level. A broad
        # affirmative alias must not leak through a negated or small-pet clause.
        for preferred in ("not_allowed", "small_only"):
            selected = [hit for hit in hits if hit["code"] == preferred]
            if selected:
                return sorted(selected, key=lambda hit: (hit["span"][0], hit["span"][1]))
        return finish(hits)
    if field == "lease_type":
        def is_payment(span):
            before = folded[max(0, span[0]-24):span[0]]
            after = folded[span[1]:span[1]+16]
            return bool(re.search(_PAYMENT_CUE, before) or
                        re.match(r"\s*(?:rent|deposit|payment|pay)\b", after))

        # A written range is an explicit term even without the word "lease".
        # For 1-3-6 tháng, retain the outer bounds rather than treating it as
        # three unrelated durations.
        mixed_range_rx = re.compile(rf"(?<!\d)(\d+)\s*({_TERM_UNIT})\s*(?:[-–]|\bto\b|\bor\b)\s*(\d+)\s*({_TERM_UNIT})")
        for m in mixed_range_rx.finditer(folded):
            low, high = _months(m.group(1), m.group(2)), _months(m.group(3), m.group(4))
            code = "short_term" if high < 3 else "long_term" if low >= 3 else "flexible"
            hits.append({"code": code, "span": m.span(),
                         "snippet": str(text)[max(0, m.start()-30):m.end()+50],
                         "range": [low, high]})
        range_rx = re.compile(rf"(?<!\d)(\d+)(?:\s*(?:[-–/]|\bto\b|\bor\b)\s*\d+)*\s*(?:[-–/]|\bto\b|\bor\b)\s*(\d+)\s*{_TERM_UNIT}")
        for m in range_rx.finditer(folded):
            low, high = int(m.group(1)), _months(m.group(2), re.search(_TERM_UNIT, m.group(0)).group(0))
            code = "short_term" if high < 3 else "long_term" if low >= 3 else "flexible"
            hits.append({"code": code, "span": m.span(),
                         "snippet": str(text)[max(0, m.start()-30):m.end()+50],
                         "range": [low, high]})

        term_rx = re.compile(rf"{_TERM_CUE}[^\d\n|.;]{{0,20}}?(\d+)\s*({_TERM_UNIT})")
        reverse_term_rx = re.compile(rf"(\d+)\s*-?\s*({_TERM_UNIT})\s*-?\s*(?:hop dong|\bhd\b|contracts?|lease|minimum|\bmin\b|toi thieu|tro len|or (?:more|longer))(?!\s+cycle\b)")
        for rx in (term_rx, reverse_term_rx):
            for m in rx.finditer(folded):
                if is_payment(m.span()) and not re.search(r"hop dong|\bhd\b|contract|lease", m.group(0)):
                    continue
                months = _months(m.group(1), m.group(2))
                code = "short_term" if m.group(0).lstrip().startswith("below") else (
                    "long_term" if months >= 3 else "short_term")
                hits.append({"code": code, "span": m.span(),
                             "snippet": str(text)[max(0, m.start()-30):m.end()+50],
                             "months": months})

        static = {
            "long_term": (r"long[- ]?term|dai han|lau dai",),
            "short_term": (r"short[- ]?term|ngan han|theo ngay|by (the )?(day|night|week)|daily (rent|rental|rate|price|stay)|nightly|weekly (rent|rental|rate|price|stay)|theo tuan|\bper (day|night)\b|thue (theo )?ngay",),
            "flexible": (r"flexible (term|contract|lease)|(?:hop dong|lease|term|thue) linh hoat|linh hoat (?:hop dong|lease|term)|negotiable (term|contract)",),
        }
        for code, patterns in static.items():
            for pattern in patterns:
                for m in re.finditer(pattern, folded):
                    if code == "long_term":
                        before = folded[max(0, m.start()-40):m.start()]
                        after = folded[m.end():m.end()+20]
                        descriptive = re.search(r"suitable|perfect|famil|phu hop|thuan tien|discount|voucher|tenant|khach|uu dai|giam gia", before)
                        offered = (re.search(r"(?:cho thue|\bthue|rent(?:al)?|lease|offer(?:ed)?|available)\s*$", before) or
                                   re.match(r"\s*(?:rental|lease|stay|stays)\b", after))
                        if descriptive or not offered:
                            continue
                    if (code == "short_term" and
                            any("range" in hit and 0 <= hit["span"][0] - m.end() <= 20
                                for hit in hits)):
                        continue
                    hits.append({"code": code, "span": m.span(),
                                 "snippet": str(text)[max(0, m.start()-30):m.end()+50]})
        return finish(hits)
    if field == "deposit":
        # ``deposit_months`` is a legacy code name, but its evidence must
        # carry the actual quantity so callers do not have to re-parse the
        # listing text.  Handle money first: a monetary deposit is never a
        # month count, even when its leading digit is 1, 2 or 3.
        trigger = r"(?:(?:dat\s+)?coc|deposit)"
        money_rx = re.compile(
            rf"(?<![a-z0-9]){trigger}\b[^\n|;]{{0,16}}?"
            r"(?P<amount>\d[\d.,]*)\s*(?P<unit>k|tr|trieu|m|million|mil|vnd|vnd|d|dong)\b")
        formatted_money_rx = re.compile(
            rf"(?<![a-z0-9]){trigger}\b[^\n|;]{{0,16}}?"
            r"(?P<amount>\d{1,3}(?:[,.]\d{3})+)(?![\d.,])")

        def deposit_amount(raw, unit=""):
            unit = unit.lower()
            compact = raw.replace(" ", "")
            if re.fullmatch(r"\d{1,3}(?:[,.]\d{3})+", compact):
                number = int(re.sub(r"[,.]", "", compact))
            else:
                number = float(compact.replace(",", "."))
            factor = (1_000 if unit == "k" else
                      1_000_000 if unit in {"tr", "trieu", "m", "million", "mil"} else 1)
            return int(number * factor)

        money_hits = []
        for rx in (money_rx, formatted_money_rx):
            for m in rx.finditer(folded):
                money_hits.append({"code": "deposit_months", "span": m.span(),
                                   "snippet": snippet(m.start(), m.end()),
                                   "amount": deposit_amount(m.group("amount"),
                                                             m.groupdict().get("unit") or "")})
        if money_hits:
            return _dedupe_codes(money_hits)

        words = {"mot": 1, "hai": 2, "ba": 3, "one": 1, "two": 2, "three": 3}
        count = r"(?P<count>\d+(?:[.,]\d+)?|mot|hai|ba|one|two|three)"
        month = r"(?:thang|months?|mo\b)"
        month_patterns = (
            re.compile(rf"(?<![a-z0-9]){trigger}\b[^\n|;\d]{{0,16}}?{count}\s*{month}\b"),
            re.compile(rf"(?<![a-z0-9]){count}\s*-?\s*{month}(?:'s)?\s*(?:tien\s*)?(?:deposit|coc)\b"),
            # Bare 1/2/3 after a deposit label is common shorthand.  Keep it
            # bounded and reject a following money unit, which was handled
            # above, so ``cọc 5 triệu`` cannot become five months.
            re.compile(rf"(?<![a-z0-9]){trigger}\b\s*[:=-]?\s*{count}"
                       rf"(?!\d|[.,]\d)(?!(?:\s*(?:k|tr|trieu|m|million|mil|vnd|vnd|d|dong)\b))"),
        )

        month_hits = []
        for rx in month_patterns:
            for m in rx.finditer(folded):
                raw = m.group("count")
                months = words.get(raw, None)
                if months is None:
                    value = float(raw.replace(",", "."))
                    months = int(value) if value.is_integer() else value
                month_hits.append({"code": "deposit_months", "span": m.span(),
                                   "snippet": snippet(m.start(), m.end()), "months": months})
        if month_hits:
            return _dedupe_codes(month_hits)
    # Price-unit words are generic.  They are only meaningful in the bounded
    # clause immediately following their own utility trigger.
    if field in _UTILITY_TRIGGERS:
        utility_word = (r"(?:nuoc|water|utilities)" if field == "water_unit"
                        else r"(?:dien|electricity|electric|utilities)")
        affirmative_inclusion = re.compile(
            rf"(?:utilities\s+included|{utility_word}\s+included|(?:da\s+)?bao(?:\s+gom)?\s+(?:dien\s+nuoc|nuoc\s+dien|{utility_word}))")
        included = affirmative_inclusion.search(folded)
        def is_negated_inclusion(start, end):
            context = folded[max(0, start-24):min(len(folded), end+24)]
            return bool(re.search(r"not\s+included|chua\s+bao\s+gom|khong\s+bao", context))
        if included and not is_negated_inclusion(*included.span()):
            return [{"code": "included", "span": included.span(),
                     "snippet": snippet(included.start(), included.end())}]
        shared = list(re.finditer(r"\b(?:dien nuoc|electricity and water)\b", folded))
        triggers = shared or list(re.finditer(_UTILITY_TRIGGERS[field], folded))
        # A neighbouring utility starts a new clause even when the author used
        # a comma rather than the normal bullet/semicolon separator.
        other = "water_unit" if field == "electricity_unit" else "electricity_unit"
        boundaries = [] if shared else [m.start() for m in re.finditer(_UTILITY_TRIGGERS[other], folded)]
        for trigger in triggers:
            if field == "water_unit":
                combined = re.search(r"(?:service fee|phi dich vu)[^\d]{0,30}(\d[\d.,]*\s*(?:k|d|vnd|dong)?\s*/\s*(?:nguoi|person|pax|head|ng)(?:\s*/\s*(?:thang|month|mo))?)", folded[trigger.end():trigger.end()+100])
                if combined:
                    a, b = trigger.end() + combined.start(1), trigger.end() + combined.end(1)
                    hits.append({"code": "per_person", "price": _price(combined.group(1)),
                                 "combined_with_service": True, "span": (a, b),
                                 "snippet": snippet(a, b)})
                    continue
            hit_start = len(hits)
            end = min(len(folded), trigger.end() + 45)
            next_boundary = next((point for point in boundaries if point >= trigger.end()), None)
            if next_boundary is not None:
                end = min(end, next_boundary)
            stop = re.search(r"[\n|•;]", folded[trigger.end():end])
            fee_or_emoji = re.search(rf"{_UTILITY_FEE}|[\u2600-\u27bf\U0001F000-\U0010FFFF]", folded[trigger.end():end])
            if fee_or_emoji and (not stop or fee_or_emoji.start() < stop.start()):
                stop = fee_or_emoji
            if stop:
                end = trigger.end() + stop.start()
            for code, patterns in ALIASES.get(field, {}).items():
                for pattern in patterns:
                    for found in re.finditer(pattern, folded[trigger.end():end]):
                        a, b = trigger.end() + found.start(), trigger.end() + found.end()
                        if code == "included" and is_negated_inclusion(a, b):
                            continue
                        hits.append({"code": code, "span": (a, b),
                                     "snippet": snippet(a, b)})
            if shared and re.search(r"tinh rieng", folded[trigger.end():end]):
                match = re.search(r"tinh rieng", folded[trigger.end():end])
                a, b = trigger.end() + match.start(), trigger.end() + match.end()
                hits.append({"code": "metered", "span": (a, b),
                             "snippet": snippet(a, b)})
            if field == "water_unit":
                for found in re.finditer(r"\d[\d.,]*\s*(?:k|d|vnd|dong)?\s*/\s*(?:thang|month|mo)\s*/\s*(?:nguoi|person|pax|head|ng)\b", folded[trigger.end():end]):
                    a, b = trigger.end() + found.start(), trigger.end() + found.end()
                    hits.append({"code": "per_person", "span": (a, b),
                                 "snippet": snippet(a, b)})
            candidates = hits[hit_start:]
            retained = []
            for hit in candidates:
                value = folded[hit["span"][0]:hit["span"][1]]
                if hit["code"] == "metered" and value == "separately":
                    continue
                if field == "water_unit" and hit["code"] == "per_person":
                    person_marked = re.search(r"/\s*(nguoi|person|pax|head|ng|p)\b|\bper\s+(person|head|pax|guest)\b|\b(nguoi|person|pax|head)\s*/\s*(thang|month|mo)\b|\b(thang|month|mo)\s*/\s*(nguoi|person|pax|head)\b", value)
                    if not person_marked:
                        continue
                price = _price(value)
                if price is not None:
                    hit["price"] = price
                retained.append(hit)
            if any(hit["code"] == "per_person" for hit in retained):
                retained = [hit for hit in retained if hit["code"] == "per_person"]
            hits[hit_start:] = retained
        return _dedupe_codes(hits)
    # A view object belongs to the same clause as its view word.  In
    # particular, do not let a beach before a comma qualify ``park view``.
    # The nearest object wins: this also gives ``hồ bơi`` precedence over its
    # shorter ``hồ`` alias.
    if field == "view":
        # Do this locally instead of relying on the scanner's look-behinds:
        # ``sea view`` happens to end in ``a `` and must not be mistaken for
        # the English article in ``a view``.
        trigger_rx = re.compile(r"\bviews?\b|nhin ra|huong nhin|tam nhin|overlook(?:s|ing)?|huong (?:bien|song|nui|ho)")
        # A comma often sits inside one description (``the river, nice
        # view``); distance resolves that safely.  Only real list/line
        # boundaries end the phrase, so a neighbouring amenity on another
        # bullet cannot become a view object.
        separators = re.compile(r"[|\n;\u2022]")
        clauses = []
        start = 0
        for separator in separators.finditer(folded):
            clauses.append((start, separator.start()))
            start = separator.end()
        clauses.append((start, len(folded)))

        def objects(a, b):
            found = []
            for code, patterns in ALIASES.get(field, {}).items():
                for pattern in patterns:
                    if code == "panorama":
                        pattern = pattern.replace("panoram", r"panoram(?:ic)?")
                    for match in re.finditer(r"(?<![a-z0-9])(?:" + pattern + r")(?![a-z0-9])", folded[a:b]):
                        value = match.group(0)
                        if code == "mountain" and value in cities.all_folded_districts():
                            continue
                        # A bare street name is not a street view.  ``phố`` is
                        # treated as street only in the explicit view construction.
                        if code == "street" and value not in {"pho", "street", "duong pho"}:
                            continue
                        if code == "city" and value == "pho":
                            # ``phố`` is a street object only in an actual
                            # view construction, never a city alias by itself.
                            code = "street"
                        found.append((a + match.start(), a + match.end(), code))
            return found

        trigger_matches = list(trigger_rx.finditer(folded))

        # Vietnamese headings commonly omit ``view`` altogether (``biển và
        # núi``).  Treat only a complete, explicitly coordinated object list
        # as a view phrase; ordinary proximity text still needs a trigger.
        if not trigger_matches:
            bare = objects(0, len(folded))
            if len(bare) >= 2:
                residue = folded
                for item_start, item_end, _ in sorted(bare, reverse=True):
                    residue = residue[:item_start] + residue[item_end:]
                if (re.fullmatch(r"\s*(?:(?:,|&|and|va)\s*)+", residue) and
                        re.search(r"&|\band\b|\bva\b", residue)):
                    hits.extend({"code": code, "span": (item_start, item_end),
                                 "snippet": original[max(0, item_start-30):item_end+50]}
                                for item_start, item_end, code in bare)

        def coordinated(anchor, candidates, direction):
            """Return an explicitly joined object list anchored at ``anchor``."""
            ordered_candidates = sorted(candidates)
            index = ordered_candidates.index(anchor)
            if direction == "before":
                group = [anchor]; cursor = index
                # The item touching ``view`` must itself be joined by a real
                # conjunction.  Thus ``pool and gym, city view`` remains city.
                first_gap = folded[ordered_candidates[cursor-1][1]:anchor[0]] if cursor else ""
                if not re.fullmatch(r"\s*(?:and|&|va)\s*", first_gap):
                    return group
                while cursor:
                    previous = ordered_candidates[cursor-1]
                    gap = folded[previous[1]:ordered_candidates[cursor][0]]
                    if not re.fullmatch(r"\s*(?:,|and|&|va)\s*", gap):
                        break
                    group.insert(0, previous); cursor -= 1
                return group
            group = [anchor]; cursor = index; has_conjunction = False
            while cursor + 1 < len(ordered_candidates):
                following = ordered_candidates[cursor+1]
                gap = folded[ordered_candidates[cursor][1]:following[0]]
                if not re.fullmatch(r"\s*(?:,|and|&|va)\s*", gap):
                    break
                has_conjunction |= bool(re.search(r"&|\band\b|\bva\b", gap))
                group.append(following); cursor += 1
            return group if has_conjunction else [anchor]

        for trigger in trigger_matches:
            # Reject ordinary grammatical uses such as "a view" while not
            # rejecting the final letters of "sea view".
            if re.search(r"\b(?:to|a|arrange)\s+$", folded[:trigger.start()]):
                continue
            clause = next((item for item in clauses if item[0] <= trigger.start() < item[1]), None)
            if clause is None:
                continue
            a, b = clause
            candidates = objects(a, b)
            # Keep the same compact evidence windows as the reference scan.
            # They deliberately admit natural prose such as ``river, very nice
            # view`` while the clause boundary stops an earlier comma-separated
            # object (``beach, park view``) leaking into this phrase.
            after = [item for item in candidates
                     if trigger.end() <= item[0] < trigger.end() + 22]
            inside = [item for item in candidates
                      if item[0] >= trigger.start() and item[1] <= trigger.end()]
            # ``X view`` is valid only when X touches view (with at most a
            # hyphen or a space); it may not reach back into a prior phrase.
            before = [item for item in candidates
                      if item[1] <= trigger.start() and trigger.start() - item[1] <= 18]
            after = [item for item in after
                     if not re.search(r"(?:walk|steps?)\s+to|near|close\s+to",
                                      folded[trigger.end():item[0]])]
            before = [item for item in before
                      if not re.search(r"(?:near|close\s+to|gan)\s+(?:han\s+)?$",
                                       folded[max(a, item[0]-16):item[0]])]
            selected = []
            if after:
                anchor = min(after, key=lambda item: (item[0] - trigger.end(),
                                                       -(item[1] - item[0]), item[2]))
                direct_before = [item for item in before
                                 if trigger.start() - item[1] <= 2 and item[2] != "lake"]
                if anchor[2] == "pool" and direct_before:
                    selected = coordinated(min(direct_before, key=lambda item: item[1]), before, "before")
                else:
                    selected = coordinated(anchor, after, "after")
            elif inside:
                selected = [min(inside, key=lambda item: (trigger.end() - item[1],
                                                          -(item[1] - item[0]), item[2]))]
            elif trigger.group(0).startswith("view") and before:
                anchor = min(before, key=lambda item: (trigger.start() - item[1],
                                                        -(item[1] - item[0]), item[2]))
                selected = coordinated(anchor, before, "before")
            if selected:
                # Overlapping aliases (notably ``sông Hàn``) are one object
                # in this view phrase, while a later independent trigger may
                # still retain its own evidence span.
                selected_codes = set()
                for item_start, item_end, code in selected:
                    if code in selected_codes:
                        continue
                    selected_codes.add(code)
                    hits.append({"code": code, "span": (item_start, item_end),
                                 "snippet": original[max(0, item_start-30):item_end+50]})
        # There may be several genuine view clauses in one listing.  Each
        # trigger contributes one nearest object, so aliases such as ``sông
        # Hàn`` cannot duplicate a river hit, while separate river views keep
        # their evidence spans for downstream coverage.
        ordered = sorted(hits, key=lambda hit: (hit["span"][0], hit["span"][1], hit["code"]))
        seen = set()
        return [hit for hit in ordered
                if not ((hit["code"], hit["span"]) in seen or
                        seen.add((hit["code"], hit["span"]))) ]
    for code, patterns in ALIASES.get(field, {}).items():
        for pattern in patterns:
            for m in re.finditer(pattern, folded):
                hits.append({"code": code, "span": m.span(),
                             "snippet": str(text)[max(0, m.start()-30):m.end()+50]})
    return sorted(hits, key=lambda hit: (hit["span"][0], hit["span"][1], hit["code"]))

def _dedupe_codes(hits):
    """One deterministic evidence span per code; callers consume codes, not counts."""
    ordered = sorted(hits, key=lambda hit: (hit["span"][0], hit["span"][1], hit["code"]))
    seen = set()
    return [hit for hit in ordered if not (hit["code"] in seen or seen.add(hit["code"]))]

def codes(field): return tuple(CODE_TABLE.get(field, {}))
def landmark_of(text):
    """Nhận khu quen gọi từ bảng mã; chưa được nối vào guess_area."""
    entries = CODE_TABLE.get("area_landmark", {})
    folded = _fold(text)
    for code, entry in entries.items():
        for alias in entry.get("aliases", ()):
            key = _fold(alias)
            if re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", folded):
                return {"code": code, "ward": entry["ward"], "district": entry["district"]}
    return None
def label(field, value, lang="vi"):
    if value is None: return ""
    return CODE_TABLE.get(field, {}).get(str(value).strip().lower(), {}).get(lang, value)
def options(field, lang="vi"):
    return [{"code": code, "label": label(field, code, lang)} for code in codes(field)]
def pet_policy(value):
    if value is True: return "allowed"
    if value is False: return "not_allowed"
    return value if value in codes("pet_policy") else None


def pet_friendly_from_policy(value):
    """Project the detailed pet policy onto the legacy filter field."""
    return {
        "allowed": True,
        "small_only": True,
        "not_allowed": False,
        "ask": None,
    }.get(value)


def availability(parsed, status=None, today=None):
    """Return the shared human-facing availability state and label.

    ``today`` is injectable for deterministic callers/tests; production callers
    retain the current-date default.
    """
    labels = CODE_TABLE.get("availability", {})

    def state(name, ok):
        return {"state": name, "label": labels.get(name, {}).get("vi", ""), "ok": ok}

    if status in ("rented", "deposited", "expired", "deleted"):
        return state("unavailable", False)
    raw_date = (parsed or {}).get("available_from")
    if raw_date:
        try:
            available_on = date_type.fromisoformat(str(raw_date)[:10])
        except ValueError:
            available_on = None
        if available_on:
            # VNTODAY (Khanh 02/12): "hôm nay" theo giờ Việt Nam, không theo ngày của máy chủ (Calgary chậm 14 giờ):
            # căn trống từ hôm nay (giờ VN) từng hiện «Từ 02/12» thay «Trống ngay» suốt buổi tối Calgary.
            from db import vntime
            reference = (date_type.fromisoformat(today) if isinstance(today, str)
                         else today or vntime.today())
            if available_on <= reference:
                return state("now", True)
            suffix = available_on.strftime("%d/%m")
            if available_on.year != reference.year:
                suffix += available_on.strftime("/%Y")
            return {"state": "dated", "label": "Từ " + suffix, "ok": True, "date": available_on.isoformat()}
    if status in ("active", "available", "submitted"):
        return state("now", True)
    return {"state": "unknown", "label": labels.get("uncertain", {}).get("vi", ""),
            "ok": False}
