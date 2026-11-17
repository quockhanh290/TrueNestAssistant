#!/usr/bin/env python3
"""Demand Pulse: Context-aware intent-first classifier.

Per Khanh's requirement: "phải đọc context chứ ko thể chỉ dựa vào keyword"
(Must read context, can't just rely on keywords)

Approach:
  Step 1: Detect post INTENT (LISTING / QUESTION / SHARING / UNKNOWN)
  Step 2: For QUESTION posts only, categorize TOPIC
          (HOUSING / PETS / SCHOOLS / PAPERWORK / OTHER)
  Step 3: Extract actionable details

This fixes the keyword-only problem where rental listings mentioning
"near school" or "pet friendly" were falsely flagged as school/pet questions.

Rule-based, no ML API calls. Vietnamese + English patterns.
When uncertain, mark UNKNOWN and exclude (conservative).
"""
import re

# ============================================================================
# STEP 1: INTENT DETECTION
# ============================================================================

# --- Listing indicators ---
# Price patterns: VND, USD, EUR, triệu/tr, million
# Note: Vietnamese shorthand "10tr5" (= 10.5 triệu) needs its own alternative
# because \b after "tr" fails before the trailing digit.
# v4: bare "12M"/"8M" (agent shorthand for million VND/month) also counts —
# the demand-side veto protects genuine seekers ("budget 10M").
PRICE_RE = re.compile(
    r"(\d+tr\d+)|"  # 10tr5, 12tr5 (Vietnamese decimal shorthand)
    r"(\d+(?:[.,]\d+)?\s*(?:triệu|tr\b|million|mln\b|mils?\b|vnd|vnđ|đ\b))|"
    r"(\$\s*\d+)|"
    r"(€\s*\d+)|"
    r"(\d{1,3}(?:[.,]\d{3})+\s*(?:vnd|vnđ|đ\b)?)|"  # 2026-10-09: bare 7.200.000
    r"(\d+\s*(?:k|m)\s*/\s*month)|"
    r"(\b\d+(?:[.,]\d+)?\s*M\b)|"  # bare "12M"/"8M" agent shorthand
    r"(giá\s*\d+\s*x)",  # 2026-10-09: "Giá 2x" placeholder price
    re.IGNORECASE
)

# Phone patterns: Vietnamese mobile, +84, WhatsApp/Zalo numbers
# (allows parens: "(+84) 373 299 410")
PHONE_RE = re.compile(
    r"(\+?84[()\d.\s\-]{8,})|"
    r"(0\d{2}[\d.\s\-]{7,})|"
    r"(zalo[\s:]*[\d.\s]+)|"
    r"(whatsapp[\s:]*[\+?\d.\s]+)",
    re.IGNORECASE
)

# Listing phrases (Vietnamese + English)
LISTING_PHRASES = [
    # Vietnamese
    "cho thuê", "cho thue", "cần cho thuê", "cần bán", "bán gấp",
    "chính chủ", "liên hệ", "lh ", "ib ", "inbox",
    # Vietnamese availability / furnishing markers (2026-10-08:
    # "TRỐNG SẴN - FULL NỘI THẤT" listings slipped through as SHARING)
    # Note: bare "trống" deliberately excluded - seekers ask "có phòng trống không?"
    "trống sẵn", "trong san", "full nội thất", "full noi that",
    "nội thất đầy đủ", "đầy đủ nội thất",
    # English
    "for rent", "for sale", "for lease", "available for",
    "available now", "available from", "available:", "move in",
    "contact me", "contact us", "message me", "message us", "pm me", "dm me",
    "book a viewing", "schedule a viewing",
    # Agent markers
    "my listings", "all listings", "more listings",
    "check my", "take a screenshot",
]

# Utility-price pattern: "Điện 4.3k/chữ", "Nước 100k/người", "phí dv 150k"
# (utility breakdowns appear in listings, never in genuine questions)
UTILITY_PRICE_RE = re.compile(
    r"(điện|dien|nước|nuoc|phí\s*d?v?|phi\s*d?v?)\s*[\d.,]+\s*k?\b",
    re.IGNORECASE
)

# Spec-combo listing: APARTMENT + BEDROOM + address in one post.
# A genuine question never combines all three ("BRAND NEW APARTMENT -
# 1 BEDROOM ... Location: Tung Thien Vuong street"). Catches listings
# whose price/phone were truncated out of the snippet.
SPEC_COMBO_LISTING_RE = re.compile(
    r"\b(apartment|căn hộ|can ho)\b.{0,80}"
    r"\b(bedroom|1br|2br|3br|studio|phòng ngủ|pn\b)",
    re.IGNORECASE
)
ADDRESS_MARKER_RE = re.compile(
    r"(📍|location\s*:|địa chỉ|dia chi|address\s*:|"
    r"\bstreet\b|\bđường\b|(?<!nhà\s)(?<!nha\s)\bphố\b|\bpho\b)",
    re.IGNORECASE
)

# Contact-link in listing context: t.me / telegram group + housing specs
# ("Apartment Group: https://t.me/apartmentinDaNag ... 1 Bedroom")
CONTACT_LINK_LISTING_RE = re.compile(
    r"(t\.me|telegram|zalo\.me).{0,120}"
    r"(apartment|căn hộ|bedroom|cho thuê|for rent)",
    re.IGNORECASE
)

# ============================================================================
# v4 CONTEXT LAYER 1: LISTING TEMPLATE STRUCTURE
# ============================================================================
# Listings follow structured templates: emoji spec bullets (📍💰🏡✔️),
# section headers ("APARTMENT DETAILS:", "Highlights:", "Location:"),
# spec lines (m², floor, bedroom). Genuine questions are conversational
# and unstructured. A high template score + a weak signal (price-only or
# phone-only) is enough to call LISTING — this catches listings whose
# price/phone got truncated out of the snippet.
TEMPLATE_SPEC_EMOJI_RE = re.compile(
    r"[📍💰🏡🛏️🚿🍳✔️✨🔥📌🏊🌊🛵☕🌿🏖️🗺️💸📦❄️🛋️]"
)
TEMPLATE_HEADER_RE = re.compile(
    r"(apartment details|unit details|property details|"
    r"highlights|tiện ích|thông tin chi tiết|thông tin căn|"
    r"mô tả|mo ta|location\s*:|địa chỉ|dia chi|"
    r"giá thuê|rent\s*:|price\s*:)",
    re.IGNORECASE
)
TEMPLATE_SPEC_LINE_RE = re.compile(
    r"(\d+\s*m[²2]\b|\btầng\s*\d+|\bfloor\b|\d+(st|nd|rd|th)\s*floor)",
    re.IGNORECASE
)

def _template_score(t):
    """Structural listing-template score. Higher = more listing-like."""
    score = 0
    # Spec emojis (cap 6 — beyond that it's definitely templated)
    score += min(len(TEMPLATE_SPEC_EMOJI_RE.findall(t)), 6)
    # Section headers are strong template markers (2 pts each, cap 2 headers)
    score += min(len(TEMPLATE_HEADER_RE.findall(t)), 2) * 2
    # Spec lines: m², floor/tầng (cap 2)
    score += min(len(TEMPLATE_SPEC_LINE_RE.findall(t)), 2)
    return score

# ============================================================================
# v4 CONTEXT LAYER 2: GROUP-AWARE PRIOR
# ============================================================================
# "Apartments for rent in Da Nang" is 95% listings (measured 2026-10-08);
# "Expats in Da Nang City" is 80% questions. The group shifts the bar:
# in a listing group, price-only posts are listings until proven otherwise.
def _is_listing_group(group):
    if not group:
        return False
    g = group.lower()
    return any(k in g for k in
               ["for rent", "cho thuê", "mua bán", "bất động sản",
                "bat dong san", "nhà đất", "nha dat"])

# ============================================================================
# v4 CONTEXT LAYER 3: SEEKER-REQUEST DIRECTION ("DM me" disambiguation)
# ============================================================================
# "DM me for more pics" (agent offering) vs "Send me price and pics"
# (seeker requesting). Direction matters: requesting = demand side.
SEEKER_REQUEST_RE = re.compile(
    r"\bsend me\b.{0,30}(price|pics|pictures|photos|details|info|location|options)|"
    r"\b(dm|message|inbox|contact)\s+me\b.{0,30}(your|with)\b.{0,30}"
    r"(price|pics|pictures|listings|options|details|info)",
    re.IGNORECASE
)
# Agent-offering direction (for the listing-phrase check)
AGENT_OFFER_DM_RE = re.compile(
    r"\b(dm|message|inbox|contact)\s+me\b.{0,30}\bfor\b.{0,30}"
    r"(pics|pictures|photos|details|more info|viewing)",
    re.IGNORECASE
)

# ============================================================================
# v4 CONTEXT LAYER 5: LANGUAGE MIXING
# ============================================================================
# Vietnamese listings often mix: "CHO THUÊ" + English specs + VN address.
# Genuine expat questions are usually single-language. Mixed markers are a
# WEAK signal (veto-able: a VN seeker may write "tìm căn hộ 1 bedroom").
VN_LISTING_MARKERS = ["cho thuê", "trống sẵn", "liên hệ", "địa chỉ",
                      "giá thuê", "cọc", "thiện chí"]
EN_SPEC_WORDS = ["bedroom", "apartment", "balcony", "furnished",
                 "swimming pool", "studio apartment"]

# Strong listing reasons: survive the demand-side veto below.
# Weak reasons (price, listing_phrase, utility_price, spec_combo) describe
# specs+budget+area, which seekers ALSO write ("We need a 1-bedroom...
# Location: An Thuong... 8Mil/month"). A clear demand-side subject
# ("I'm looking for", "tôi đang tìm") vetoes weak-only evidence.
STRONG_LISTING_REASONS = {
    "phone", "listing_headline", "supply_side", "service_ad",
    "hotel_offer", "group_promo", "contact_link",
    "agent_offer_dm", "listing_template_strong",  # v4: structural + directional
}

def _has_strong_listing_signal(reasons):
    return any(r in STRONG_LISTING_REASONS for r in reasons)

# v4: reasons that prove AGENT authorship regardless of opening.
# If none of these are present, an explicit seeker opening ("Looking for...",
# "Tôi đang tìm...") beats contact info (phone/price) and template structure —
# seekers do post their own phone numbers and use emojis.
AGENT_MARKER_REASONS = {
    "supply_side", "service_ad", "hotel_offer", "group_promo",
    "listing_headline", "contact_link", "agent_offer_dm",
}

def _has_explicit_demand_opening(t):
    """True if the post OPENS as a seeker (not buried mid-text)."""
    return bool(LEADING_LOOKING_FOR_RE.match(t)) or \
           bool(re.match(r"^\s*[🏡🏢🏠✨🔥🌴*\s_]{0,8}"
                         r"(i'm|im|i am|we're|we are)\s+"
                         r"(looking for|searching for|trying to find|need|want)\b",
                         t, re.IGNORECASE)) or \
           bool(re.match(r"^\s*((xin chào|chào|hello|hi)[,.!\s]+)?"
                         r"(tôi|mình|em|tớ)\s+đang tìm\b", t,
                         re.IGNORECASE)) or \
           bool(RELOCATION_DEMAND_RE.match(t))

def _has_demand_subject(t):
    """True if the poster is clearly the demand side (a seeker, not a lister)."""
    return bool(FIRST_PERSON_QUESTION_RE.search(t)) or \
           bool(LEADING_LOOKING_FOR_RE.search(t)) or \
           bool(DANG_TIM_RE.search(t)) or \
           bool(RELOCATION_DEMAND_RE.search(t)) or \
           bool(SEEKER_REQUEST_RE.search(t))  # v4: "send me price/pics" = requesting

# Supply-side: agent/landlord looking for TENANTS (not a renter seeking a home)
# These look like demand ("cần tìm...") but are supply-side noise for our use case.
SUPPLY_PHRASES = [
    # Vietnamese
    "cần tìm khách thuê", "tìm khách thuê", "cần tìm khách",
    "khách cần thuê", "có khách cần thuê", "có khách cần tìm",
    "khách cần tìm", "khách có sẵn",
    "khách thuê", "khách trọ",
    # English
    "looking for tenants", "looking for tenant", "need tenants",
    "have a client", "my client needs",
    # Lease takeover / contract transfer (2026-10-08: "looking for a
    # replacement tenant" slipped through the demand-side veto as HOUSING)
    "replacement tenant", "replace me as tenant",
    "take over my lease", "take over the lease", "take over this lease",
    "pass my contract", "passing my contract",
    # Vietnamese
    "sang nhượng", "nhượng lại", "nhượng hợp đồng",
    "tìm người thuê lại", "cần người thuê lại", "cần sang nhượng",
]

# Short-term rental offer (2026-10-09): "Rent 1-3 months Luxury house"
# is a supply signal, but AMBIGUOUS ("looking to rent for 1-3 months" is
# demand). Kept as a WEAK listing signal (not an agent marker) so the
# demand-side veto can still save genuine seekers.
SHORT_TERM_OFFER_RE = re.compile(
    r"\brent\s+1\s*-\s*3\s*months\b",
    re.IGNORECASE
)

# Service ads (moving, cleaning, etc.) - not housing demand
SERVICE_PHRASES = [
    "dịch vụ chuyển nhà", "dịch vụ chuyển", "moving truck",
    "chuyển nhà", "chuyển văn phòng", "chuyển trọ",
    "dịch vụ vệ sinh", "cleaning service", "vệ sinh công nghiệp",
]

# Marketing second-person hooks: "Are YOU looking for...?" = advertising, not asking
SECOND_PERSON_MARKETING_RE = re.compile(
    r"(bạn đang tìm|bạn cần|bạn muốn|quý khách|"
    r"are you looking|do you need|looking for your dream|"
    r"you're planning|planning a trip)",
    re.IGNORECASE
)

# Hotel/accommodation offer: "I'm assisting a hotel... message me for rates"
HOTEL_OFFER_RE = re.compile(
    r"(hotel|resort|homestay|hostel).{0,250}"
    r"(message me|contact me|inbox|book|rates|đặt phòng)",
    re.IGNORECASE
)

# Ad headline: post OPENS with CHO THUÊ / FOR RENT (pure listing, even w/o price/phone)
LISTING_HEADLINE_RE = re.compile(
    r"^\s*[🏡🏢🏠✨*_\s]{0,12}(CHO THUÊ|CHO THUE|CẦN CHO THUÊ|BÁN GẤP|FOR RENT|FOR SALE)\b",
    re.IGNORECASE
)

# Article/guide markers: listicle or guide shared as a post, not a genuine question
ARTICLE_RE = re.compile(
    r"(top\s+\d+|estimated monthly expenses|things to do in|"
    r"ultimate guide|#\s*top|monthly expenses)",
    re.IGNORECASE
)

# Group-promo listing: "Tham gia nhóm... căn hộ" / "Join the group... apartments"
# (agent group promos with no price/phone, still promotional not demand)
PROMO_LISTING_RE = re.compile(
    r"(tham gia nhóm|join the group|join our group).{0,80}"
    r"(căn hộ|apartment|cho thuê|for rent)",
    re.IGNORECASE
)
# Bare group-promo CTA is inherently promotional
PROMO_CTA_RE = re.compile(
    r"(tham gia nhóm|join the group|join our group)",
    re.IGNORECASE
)

# Strong listing: price + contact + listing language
def _has_listing_signals(t, group=None, original_text=None):
    """t is lowercase text. Returns (is_listing, reasons)."""
    reasons = []
    # For caps detection, use original if provided
    _caps_text = original_text if original_text else t
    has_price = bool(PRICE_RE.search(t))
    has_phone = bool(PHONE_RE.search(t))
    # v4: "dm me"/"message me" is only a listing phrase in the AGENT-OFFERING
    # direction ("DM me for more pics"). A seeker requesting ("send me price",
    # "DM me your listings") must not trip the listing phrase.
    seeker_requesting = bool(SEEKER_REQUEST_RE.search(t))
    has_phrase = any(p in t for p in LISTING_PHRASES
                     if not (seeker_requesting and p in
                             ("dm me", "message me", "inbox", "contact me",
                              "pm me", "ib ", "contact us", "message us")))

    if has_price:
        reasons.append("price")
    if has_phone:
        reasons.append("phone")
    if has_phrase:
        reasons.append("listing_phrase")

    # Strong listing = price AND (phone OR listing phrase)
    # OR phone AND listing phrase (agent inventory without explicit price)
    # OR supply-side (looking for tenants) / service ad (not renter demand)
    has_supply = any(p in t for p in SUPPLY_PHRASES)
    has_service = any(p in t for p in SERVICE_PHRASES)
    # 2026-10-09: weak signal, NOT an agent marker (demand-side veto applies)
    has_short_term_offer = bool(SHORT_TERM_OFFER_RE.search(t))
    if has_short_term_offer:
        reasons.append("short_term_offer")
    has_hotel_offer = bool(HOTEL_OFFER_RE.search(t))
    has_promo = bool(PROMO_LISTING_RE.search(t)) or bool(PROMO_CTA_RE.search(t))
    has_headline = bool(LISTING_HEADLINE_RE.search(t))
    # 2026-10-08: listings with truncated price/phone slipped through as SHARING.
    # Utility-price breakdowns ("Điện 4.3k/chữ") only appear in listings.
    has_utility = bool(UTILITY_PRICE_RE.search(t))
    # Spec-combo: APARTMENT + BEDROOM + address marker in one post is never
    # a genuine question ("BRAND NEW APARTMENT - 1 BEDROOM ... Location: ... street")
    has_spec_combo = bool(SPEC_COMBO_LISTING_RE.search(t)) and bool(ADDRESS_MARKER_RE.search(t))
    # Contact link (t.me/telegram) + housing specs = agent promo
    has_contact_link = bool(CONTACT_LINK_LISTING_RE.search(t))
    # v4: agent-offering DM ("DM me for more pics/viewing") + housing specs
    # = agent listing. (Seeker-requesting "send me price" is protected by the
    # demand-side veto via SEEKER_REQUEST_RE.)
    has_agent_dm = bool(AGENT_OFFER_DM_RE.search(t)) and \
        bool(re.search(r"\b(bedroom|1br|2br|3br|studio|apartment|căn hộ|"
                       r"furnished)\b", t, re.IGNORECASE))
    if has_agent_dm:
        reasons.append("agent_offer_dm")
    # 2026-10-09: "Available: 2 bedrooms" = listing (availability + specs)
    if "available:" in t and bool(re.search(r"\b(\d+\s*bedroom|\d+br|studio|furnished)\b", t)):
        reasons.append("available_listing")
    # 2026-10-09: bare "contact" + phone + housing specs = listing
    # (agent "consultation" ads: "Contact 0373425039 for consultation")
    if has_phone and "contact" in t and bool(re.search(r"\b(bedroom|\dbr|studio|apartment|căn hộ)\b", t)):
        reasons.append("contact_listing")
    # 2026-10-09: ALL-CAPS headline with bedroom specs = listing
    # "NEW MODERN 1 BEDROOM APARTMENT IN SON TRA"
    if len(_caps_text) > 30:
        alpha = [c for c in _caps_text if c.isalpha()]
        if alpha:
            upper_ratio = sum(1 for c in _caps_text if c.isupper()) / len(alpha)
            has_bedroom_spec = bool(re.search(r"\b(\d+\s*bedroom|\d+br|studio)\b", t, re.IGNORECASE))
            if upper_ratio > 0.6 and has_bedroom_spec:
                reasons.append("caps_headline")
    if has_supply:
        reasons.append("supply_side")
    if has_service:
        reasons.append("service_ad")
    if has_hotel_offer:
        reasons.append("hotel_offer")
    if has_promo:
        reasons.append("group_promo")
    if has_headline:
        reasons.append("listing_headline")
    if has_utility:
        reasons.append("utility_price")
    if has_spec_combo:
        reasons.append("spec_combo")
    if has_contact_link:
        reasons.append("contact_link")

    # --- v4 contextual layers ---
    # Layer 1: listing template structure. Score >= 5 alone is never a
    # genuine question (conversational posts don't use spec-bullet templates)
    # -> STRONG. Score 3-4 + a weak signal (price/phone/address) is listing
    # but WEAK (veto-able: a seeker could bullet their requirements).
    tmpl = _template_score(t)
    has_address = bool(ADDRESS_MARKER_RE.search(t))
    if tmpl >= 5:
        reasons.append("listing_template_strong")
    elif tmpl >= 3 and (has_price or has_phone or has_address):
        reasons.append("listing_template")

    # Layer 2: group-aware prior. In a listing group (95% listings measured),
    # a price standing alone is a listing until proven otherwise — but keep it
    # WEAK (veto-able) so genuine seekers posting there aren't misclassified.
    listing_group = _is_listing_group(group)
    if listing_group and has_price and not (has_phone or has_phrase):
        reasons.append("price_in_listing_group")

    # Layer 5: language mixing — VN listing markers + EN spec words.
    # WEAK signal: a VN seeker may write "tìm căn hộ 1 bedroom".
    vn_marks = sum(1 for m in VN_LISTING_MARKERS if m in t)
    en_specs = sum(1 for w in EN_SPEC_WORDS if w in t)
    if vn_marks >= 1 and en_specs >= 2:
        reasons.append("mixed_lang_listing")

    is_listing = (has_price and (has_phone or has_phrase)) or \
                 (has_phone and has_phrase) or \
                 (has_short_term_offer and has_price) or \
                 (has_utility and (has_phrase or has_spec_combo or has_price)) or \
                 has_supply or has_service or has_hotel_offer or has_promo or \
                 has_headline or has_spec_combo or has_contact_link or \
                 has_agent_dm or "caps_headline" in reasons or "available_listing" in reasons or "contact_listing" in reasons or \
                 "listing_template_strong" in reasons or \
                 "listing_template" in reasons or \
                 "price_in_listing_group" in reasons  # v4: weak, veto-able
    return is_listing, reasons

# --- Question indicators ---
QUESTION_WORDS = [
    # Vietnamese
    # Note: "đang tìm" handled separately via DANG_TIM_RE to exclude
    # "bạn đang tìm" (you are looking = marketing)
    "ai biết", "có ai", "ai có", "mọi người",
    "cần tìm",
    "ở đâu", "làm sao", "như thế nào", "bao nhiêu",
    "có không", "không ạ", "không mọi người",
    # "xin chào" is a greeting, not a question - require "xin hỏi"/"xin nhờ"
    "xin hỏi", "xin nhờ", "nhờ giúp", "cần giúp",
    "recommend",  # also used in English
    # English - first-person only for "looking for"
    # (bare "looking for" matches marketing copy like "workers looking for space")
    "i'm looking", "im looking", "i am looking",
    "we're looking", "we are looking",
    "anyone know", "does anyone", "any recommendations",
    "searching for", "in search of",
    "where can", "how do", "how can", "what is the best",
    "any leads", "help me find", "i need help",
    "is there", "are there",
    # 2026-10-09: "what sports bar should I", "which restaurant would you recommend"
    "what should", "which should", "what would", "which would",
]

# Vietnamese "đang tìm" (looking for) - but NOT "bạn đang tìm" (you are looking)
# "bạn đang tìm" is marketing ("Are you looking for...?"), not a genuine question
DANG_TIM_RE = re.compile(
    r"(?<!bạn\s)(?<!ban\s)(đang tìm|cần tìm|muốn tìm|đang cần)",
    re.IGNORECASE
)

# First-person question patterns (genuine seeker)
# These are strong signals the poster is ASKING, not listing
# 2026-10-08: added "trying to find" + optional adverb ("we are currently
# trying to find housing") - relocation posts slipped through as SHARING
FIRST_PERSON_QUESTION_RE = re.compile(
    r"\b(i'm|im|i am|we're|we are|i|we)\s+"
    r"(currently|really|just|still\s+)?"
    r"(looking for|searching for|trying to find|need|want)\b",
    re.IGNORECASE
)

# Fix 2026-10-08 (audit): allow up to 40 chars between pronoun and "looking for"
# e.g., "We're a couple of two people currently looking for an apartment"
FIRST_PERSON_QUESTION_LOOSE_RE = re.compile(
    r"\b(i'm|im|i am|we're|we are)\b.{0,40}?\b(looking for|searching for|trying to find)\b",
    re.IGNORECASE
)

# Fix 2026-10-08 (audit): "I'm looking apartments" (broken English, missing "for")
# Common in expat groups from non-native speakers
LOOKING_NO_FOR_RE = re.compile(
    r"\b(looking|searching)\s+(an?\s+|some\s+)?"
    r"(apartment|house|flat|studio|room|villa|condo|place)s?\b",
    re.IGNORECASE
)

# Relocation demand: "relocating to Da Nang", "trying to find housing",
# "looking to find a place" - family/couple moves are high-value leads
RELOCATION_DEMAND_RE = re.compile(
    r"(relocating to|relocate to|moving to).{0,40}(da\s*nang|danang|vietnam)|"
    r"(trying to find|looking to find|need to find|want to find).{0,40}"
    r"(housing|accommodation|a place|an? apartment|a house|a condo)|"
    r"\bfind(ing)?\s+(housing|accommodation)\b",
    re.IGNORECASE
)

# "Looking for..." at the start of a post implies "I am looking for..."
# (common in expat groups). But "looking for" buried in marketing copy
# (e.g. "workers looking for more space") is NOT a question.
# v4: allow leading emojis (🏡 Looking for...) — agents use them, seekers do too.
LEADING_LOOKING_FOR_RE = re.compile(
    r"^\s*[🏡🏢🏠✨🔥🌴*\s_]{0,8}(hi|hello|hey)?[,.!\s]*looking (for|to rent)\b",
    re.IGNORECASE
)

# Marketing hook: "Looking for X?" as a headline followed by listing
# e.g. "Looking for a modern home? This is perfect for you: [listing details]"
# This is NOT a genuine question - it's advertising copy.
MARKETING_HOOK_RE = re.compile(
    r"looking for.{0,120}\?",
    re.IGNORECASE
)

# Marketing language (Vietnamese + English)
# If present, the "?" is rhetorical marketing, not a genuine question
MARKETING_PHRASES = [
    "chào đón bạn", "chào đón quý khách",
    "ưu đãi", "khuyến mãi", "giảm giá",
    "grand opening", "khai trương",
    "welcome you", "special offer", "discount",
    "book now", "đặt ngay",
]

def _has_question_signals(t, group=None):
    """t is lowercase text. Returns (is_question, reasons)."""
    reasons = []
    has_qmark = "?" in t
    matched_words = [w for w in QUESTION_WORDS if w in t]
    # 2026-10-09: "what sports bar should I", "which hotel would you recommend"
    import re as _re
    if _re.search(r"\b(what|which)\b.{0,30}\b(should|would|could)\b", t):
        matched_words.append("what_which_should")
    has_first_person = bool(FIRST_PERSON_QUESTION_RE.search(t)) or \
                       bool(FIRST_PERSON_QUESTION_LOOSE_RE.search(t)) or \
                       bool(LOOKING_NO_FOR_RE.search(t))
    has_leading_looking = bool(LEADING_LOOKING_FOR_RE.search(t))
    # Marketing hook only counts when "?" is followed by a sales pitch.
    # A trailing "?" ("Looking for X?") with nothing after = genuine question.
    _hook_m = MARKETING_HOOK_RE.search(t)
    is_marketing_hook = bool(_hook_m) and len(t[_hook_m.end():].strip()) > 40
    has_dang_tim = bool(DANG_TIM_RE.search(t))  # "đang tìm" not preceded by "bạn"
    has_relocation = bool(RELOCATION_DEMAND_RE.search(t))
    # v4: "send me price/pics" = seeker requesting info (demand direction)
    has_seeker_request = bool(SEEKER_REQUEST_RE.search(t))
    has_marketing_lang = any(p in t for p in MARKETING_PHRASES)
    has_2nd_person_mkt = bool(SECOND_PERSON_MARKETING_RE.search(t))
    is_article = bool(ARTICLE_RE.search(t))

    if has_qmark:
        reasons.append("question_mark")
    if matched_words:
        reasons.append(f"question_words:{matched_words[:3]}")
    if has_first_person:
        reasons.append("first_person_question")
    if has_leading_looking:
        reasons.append("leading_looking_for")
    if is_marketing_hook:
        reasons.append("marketing_hook")
    if has_dang_tim:
        reasons.append("dang_tim")
    if has_relocation:
        reasons.append("relocation_demand")
    if has_seeker_request:
        reasons.append("seeker_request")
    if has_marketing_lang:
        reasons.append("marketing_language")
    if has_2nd_person_mkt:
        reasons.append("second_person_marketing")
    if is_article:
        reasons.append("article_guide")

    # Marketing disqualifies: hook or language + "?" = rhetorical, not genuine.
    # Second-person marketing ("Bạn đang tìm căn hộ?", "Are you looking for...?")
    # is advertising copy addressed AT the reader, not a question FROM the poster.
    # Exception: explicit first-person ("Tôi đang tìm", "I'm looking") still counts
    # as genuine even when phrased "Looking for X?".
    if (is_marketing_hook and not has_first_person and not has_dang_tim) or \
       (has_marketing_lang and has_qmark and not has_first_person) or \
       (has_2nd_person_mkt and not has_first_person and not has_dang_tim) or \
       (is_article and not has_first_person):
        return False, reasons

    # Question = has first-person question pattern
    #         OR "looking for" at start (implied "I am")
    #         OR "đang tìm" (not "bạn đang tìm")
    #         OR relocation demand ("relocating to Da Nang", "trying to find housing")
    #         OR seeker requesting info ("send me price/pics") — v4
    #         OR has question words (ai biết, anyone know, etc.)
    #         OR has ? without listing signals
    is_question = has_first_person or has_leading_looking or \
                  has_dang_tim or has_relocation or has_seeker_request or \
                  bool(matched_words) or \
                  (has_qmark and not _has_listing_signals(t, group)[0])
    return is_question, reasons

def detect_intent(text, group=None, author_name=None):
    """Classify post intent.

    Returns: (intent, reasons)
    intent in: LISTING, QUESTION, SHARING, UNKNOWN
    group: Facebook group name (v4: group-aware prior — listing groups
    shift the bar for weak listing signals).
    """
    if not text or not text.strip():
        return "UNKNOWN", ["empty_text"]

    t = text.lower().strip()
    # 2026-10-09: normalize iOS smart quotes (’ → ') for question matching
    t = t.replace('\u2019', "'").replace('\u2018', "'")

    # Too short to classify reliably
    if len(t) < 20:
        return "UNKNOWN", ["too_short"]

    is_listing, listing_reasons = _has_listing_signals(t, group, original_text=text)
    is_question, question_reasons = _has_question_signals(t, group)

    # Demand-side veto (2026-10-08): a seeker describing requirements
    # (budget + specs + area) trips weak listing signals. If the poster is
    # clearly the demand side and evidence is weak-only (no phone, headline,
    # supply/service/hotel/promo/contact-link), fall through to question.
    #
    # v4: an EXPLICIT demand opening ("Looking for...", "Tôi đang tìm...")
    # beats even contact info and template structure — unless agent markers
    # prove otherwise. Seekers post their own phones and use emojis too.
    # ("Looking for an Apartment to Rent 📍 Location: An Hải... 💰 Budget:
    # 8 million" is a seeker, not a listing.)
    has_agent_marker = any(r in AGENT_MARKER_REASONS for r in listing_reasons)
    if is_listing and not has_agent_marker and \
            (_has_explicit_demand_opening(t) or
             (_has_demand_subject(t) and
              not _has_strong_listing_signal(listing_reasons))):
        is_listing = False
        listing_reasons = [r + "+vetoed" for r in listing_reasons]

    # Foreign-name prior (2026-10-08, Khanh): author_name with non-VN
    # name = likely expat (demand side); VN name = likely agent (supply).
    # Used as tie-breaker when signals are weak/ambiguous only — never
    # overrides strong signals.
    foreign_prior = None
    if author_name:
        foreign_prior = is_foreign_name(author_name)
    if foreign_prior is True and not is_listing and not is_question:
        # Ambiguous + foreign author -> lean QUESTION (potential demand)
        # (topics must still match for it to become a pulse lead)
        is_question = True
        question_reasons = ["foreign_author_prior"]

    # Priority: LISTING wins if strong signals
    # (A listing with "?" is still a listing, e.g. "Looking for tenants?")
    if is_listing:
        # Unless it's clearly a seeker with first-person + question
        # and NO price/phone (genuine demand, not supply)
        return "LISTING", listing_reasons

    if is_question:
        return "QUESTION", question_reasons

    # Has content but no clear listing or question signals
    # Could be sharing experience, news, etc.
    # Check if it has substantive content (not just emoji/links)
    words = re.findall(r"[a-zà-ỹ]{3,}", t)
    # Lower threshold: even short posts like "Beautiful sunset!" are sharing
    # if they have no listing/question signals
    if len(words) >= 5:
        return "SHARING", ["substantive_no_signals"]
    else:
        return "UNKNOWN", ["insufficient_signals"]

# ============================================================================
# STEP 2: TOPIC CATEGORIZATION (only for QUESTION posts)
# ============================================================================
#
# Precision rules (Khanh 2026-10-08: "phải đọc context chứ ko thể chỉ dựa vào keyword"):
# - Short English keywords (cat/pet/dog/vet/school) use \b word boundaries:
#   "certificate" must NOT match "cat", "overcomplicate" must NOT match "cat".
# - PETS: negation ("không nuôi", "no pets allowed") excludes the topic.
# - SCHOOLS/PAPERWORK: require seeking intent, not mere mention.
# - HOUSING: "studio" only counts with housing context (not yoga/photo studio);
#   supply-side ("tìm khách thuê") is already LISTING at intent level.

def _wb_res(words):
    """Compile word-boundary regexes (safe for short English keywords)."""
    return [re.compile(r"\b" + re.escape(w) + r"\b", re.IGNORECASE)
            for w in words]

def _any_re(res, t):
    return any(r.search(t) for r in res)

# --- PETS ---
PETS_POS_RE = _wb_res([
    # Vietnamese
    "chó", "mèo", "thú cưng", "thú y",
    "nuôi pet", "cho phép nuôi",
    # English (word-boundaried: "certificate" != "cat")
    "dog", "cat", "pet", "puppy", "puppies", "kitten", "kittens",
    "vet", "veterinarian", "pet friendly",
])
# Explicit no-pet policy -> NOT a pet question (e.g. "không nuôi thú cưng")
PET_NEGATION_RE = re.compile(
    r"(không\s+(nuôi|cho\s*nuôi|được\s*nuôi)|"
    r"cấm\s+(nuôi\s+)?(thú cưng|chó|mèo)|"
    r"no\s+pets?(\s+allowed|\s+welcome)?|"
    r"pets?\s+not\s+allowed)",
    re.IGNORECASE
)
# Housing negation (2026-10-09): "NOT looking for apartment" should not be HOUSING
HOUSING_NEGATION_RE = re.compile(
    r"(not\s+(looking for|searching for|need|want).{0,30}(apartment|house|room|studio|place)|"
    r"không\s+(cần\s+|muốn\s+)?(tìm|thuê).{0,30}(căn hộ|nhà|phòng|studio)|"
    r"don't\s+need.{0,30}(apartment|house|room))",
    re.IGNORECASE
)
# Genuine pet-seeking overrides negation
# ("chỗ cũ không cho nuôi, đang tìm chỗ nuôi được chó")
PET_SEEK_RE = re.compile(
    r"((tìm|looking for|need|cần).{0,40}(pet|chó|mèo|thú cưng)|"
    r"\bvet\b|bác sĩ thú y)",
    re.IGNORECASE
)

# --- SCHOOLS: require seeking/choosing intent, not mere mention ---
SCHOOL_SEEK_RE = re.compile(
    r"(tìm trường|trường nào|trường.*(tốt|uy tín)|"
    r"recommend.{0,30}school|school.{0,30}recommend|"
    r"cho (con|bé).{0,20}(đi học|học)|"
    r"nhập học|enroll|học phí|tuition|"
    r"trường quốc tế|international school|"
    r"kindergarten|preschool|trường mầm non|mẫu giáo|tiểu học|trung học)",
    re.IGNORECASE
)

# --- PAPERWORK: require explicit visa/legal context ---
PAPERWORK_RE = re.compile(
    r"(work permit|giấy phép lao động|"
    r"\btrc\b|temporary residence|thẻ tạm trú|tạm trú|thường trú|"
    r"visa run|border run|gia hạn visa|extend.{0,20}visa|"
    r"e-?visa|immigration|"
    r"passport service|renew.{0,20}passport|làm.{0,20}hộ chiếu|"  # 2026-10-09: passport services
    r"\bvisa\b.{0,40}(làm|gia hạn|extend|apply|renew|hỏi|question)|"
    r"(làm|gia hạn|extend|apply|renew).{0,40}\bvisa\b)",
    re.IGNORECASE
)

# --- HOUSING ---
# Vietnamese demand phrases (safe substrings)
HOUSING_VN = [
    "thuê nhà", "thuê phòng", "thuê căn", "cần thuê",
    "tìm nhà", "tìm phòng", "tìm căn hộ",
    "nhà trọ", "phòng trọ", "mặt bằng",  # "mặt bằng" only counts if demand-side;
                                          # supply-side caught at intent level
    "room for rent", "apartment for rent",
    "place to live", "place to stay", "accommodation",
]
# "looking for X" with housing noun (English)
# v4: added "studio" (bare "looking for studio" is housing demand),
# "home" ("looking for a home"), "N-bed" variants.
HOUSING_NOUNS = ["apartment", "room", "house", "villa",
                 "flat", "condo", "accommodation", "housing",
                 "rental", "rent", "bedroom", "1br", "2br", "3br",
                 "1-bed", "2-bed", "3-bed", "studio", "home",
                 "place",
                 # 2026-10-09: common typos
                 "appartement", "appartment", "apartement",
                 "appartmen", "aparmtent"]
LOOKING_FOR_HOUSING_RE = re.compile(
    r"looking for.{0,40}\b(" + "|".join(HOUSING_NOUNS) + r")\b",
    re.IGNORECASE
)
# Fix 2026-10-08: "I'm looking apartments" (broken English, missing "for")
LOOKING_NO_FOR_HOUSING_RE = re.compile(
    r"\blooking\s+(an?\s+|some\s+)?(" + "|".join(HOUSING_NOUNS) + r")s?\b",
    re.IGNORECASE
)
# Fix 2026-10-09: "looking to rent an apartment", "need apartment"
LOOKING_TO_RENT_RE = re.compile(
    r"\blooking\s+to\s+rent\b",
    re.IGNORECASE
)
NEED_HOUSING_RE = re.compile(
    r"\bneed\s+(?:\w+\s+){0,2}(" + "|".join(HOUSING_NOUNS) + r")\b",
    re.IGNORECASE
)
# "studio" ONLY with housing context (not yoga/photo/dance studio)
STUDIO_HOUSING_RE = re.compile(
    r"(studio\s+(apartment|for rent)|căn\s+studio|phòng\s+studio|"
    r"thuê\s+studio|studio.{0,12}(1\s?br|1-bedroom|1 phòng)|"
    r"(studio|1br)\s*/\s*(1br|studio))",
    re.IGNORECASE
)
STUDIO_NON_HOUSING_RE = re.compile(
    # v4: \b on both sides — "art" must not match inside "apartment"
    r"\b(yoga|photo|dance|music|art|pilates|fitness|йоговск)\b.{0,20}\bstudio\b|"
    r"\bstudio\b.{0,20}\b(yoga|class|lesson|dance)\b",
    re.IGNORECASE
)
# "ở đâu" alone is too broad ("ăn ở đâu ngon?") - require housing context
# v5 2026-10-08: \b on "rent" — bare "rent" matched inside "different"
# ("rent sizes), anyone knows where" from "different sizes").
ODAU_HOUSING_RE = re.compile(
    r"((thuê|\brent\b).{0,30}ở đâu|ở đâu.{0,30}(thuê|\brent\b|trọ)|"
    r"where.{0,30}\brent\b|\brent\b.{0,30}where)",
    re.IGNORECASE
)

# --- HOUSING: non-housing rental objects (v5 2026-10-08) ---
# "rent" + clearly non-housing object -> NOT housing demand.
# e.g. "renting roller skates", "rent a motorbike", "thuê xe máy",
# "looking for a dress to rent", "rent a car with driver".
# Checked BEFORE other housing rules; only excluded when NO housing
# noun is present (so "rent an apartment, also need a motorbike"
# still counts as HOUSING).
NON_HOUSING_RENT_OBJECTS = [
    # vehicles
    "motorbike", "motor bike", "xe máy", "xe may",
    "car", "xe hơi", "xe hoi", "ô tô", "o to", "xe oto",
    "bicycle", "bike", "xe đạp", "xe dap", "scooter",
    "van", "truck", "xe tải", "xe tai",
    # sports / recreation gear
    "skates", "skateboard", "patin", "trượt patin", "truot patin",
    "surfboard", "kayak",
    # clothing
    "dress", "váy", "vay", "suit", "vest", "áo dài", "ao dai",
    # equipment
    "camera", "máy ảnh", "may anh",
    "equipment", "thiết bị", "thiet bi",
    "tools", "dụng cụ", "dung cu",
    # misc rentals
    "jet ski", "jetski", "boat", "thuyền", "thuyen",
]
# Housing nouns that CONFIRM housing context (excludes bare "rent"/"rental"
# which are the ambiguous ones). If any of these appear, the non-housing
# exclusion does not apply.
HOUSING_CONFIRM_RES = (
    # English single words — word-boundaried
    [re.compile(r"\b" + w + r"\b", re.IGNORECASE) for w in
     ["apartment", "room", "house", "villa", "flat", "condo",
      "accommodation", "housing", "studio", "home"]] +
    # Vietnamese — word-boundaried; "nhà" excludes nhà hàng/thuốc/sách
    [re.compile(r"\bcăn hộ\b|\bcan ho\b", re.IGNORECASE),
     re.compile(r"\bphòng\b|\bphong\b", re.IGNORECASE),
     re.compile(r"\bnhà\b(?!\s+(hàng|thuốc|sách|vệ sinh|kho|hang|thuoc|sach))", re.IGNORECASE),
     re.compile(r"\bchung cư\b|\bchung cu\b|\bbiệt thự\b|\bbiet thu\b", re.IGNORECASE),
     re.compile(r"place to (stay|live)", re.IGNORECASE)]
)

def _rent_non_housing_object(t):
    """True if text is about renting a clearly non-housing object."""
    for obj in NON_HOUSING_RENT_OBJECTS:
        o = re.escape(obj)
        # "rent a motorbike" / "renting skates" / "motorbike for rent"
        if re.search(r"\brent(ing|al)?\b.{0,30}\b" + o + r"\b", t):
            return True
        if re.search(r"\b" + o + r"\b.{0,30}\brent(ing|al)?\b", t):
            return True
        # Vietnamese: "thuê xe máy" / "cần thuê xe máy" / "cho thuê xe"
        if re.search(r"thuê.{0,20}" + o, t):
            return True
    return False

# v5: "looking for X" where X is clearly not a place to live.
# - Pet adoption: "forever home for two rescued kittens" (PETS, not HOUSING)
# - Commercial: "office space for rent" (not residential housing)
# - Jobs: "looking for a live-in caregiver" (employment, not housing)
NON_HOUSING_LOOKING_FOR_RE = re.compile(
    r"looking for.{0,40}\b("
    # pet adoption
    r"forever home|adopt|foster|"
    # commercial space
    r"office space|commercial space|co-working|"
    # jobs
    r"caregiver|nanny|babysitter|maid|cleaner|driver|teacher|tutor|"
    r"staff|employee|assistant|cook|chef|gardener|guard"
    r")\b",
    re.IGNORECASE
)
# Vietnamese equivalents
NON_HOUSING_LOOKING_FOR_VN_RE = re.compile(
    r"(tìm|tuyển).{0,30}(giúp việc|bảo mẫu|tài xế|gia sư|nhân viên|"
    r"mặt bằng kinh doanh|văn phòng cho thuê)",
    re.IGNORECASE
)

def _has_housing_confirm_noun(t):
    """True if text has an explicit housing noun (not bare rent/rental)."""
    return any(r.search(t) for r in HOUSING_CONFIRM_RES)

def _housing_topic(t):
    """Housing demand topic with studio disambiguation."""
    # False-positive suppression (2026-10-09, from LLM review):
    # - Pet adoption: "home" for animals, not housing
    # - "home health nurse": healthcare, not housing
    if re.search(r"\b(adopt|foster|rescue|rehom)\w*\b", t) and \
       re.search(r"\b(dog|cat|puppy|kitten|pup|kitty|pet|animal)\b", t):
        return False
    if "home health" in t:
        return False
    # 2026-10-09: "come to my home" + service provider = SERVICES, not housing
    # (swimming instructor, cleaner, tutor coming to your home)
    if re.search(r"come to my home", t) and \
       re.search(r"\b(instructor|tutor|teacher|trainer|massage|cleaner|cleaning|nanny)\b", t):
        return False
    # 2026-10-09: non-residential/commercial = not housing demand
    # (refined: incidental co-working question in a detailed housing post
    #  with budget/specs should NOT suppress HOUSING)
    if re.search(r"\b(non-residential|coworking|co-working|office space)\b", t):
        if not re.search(r"\b(budget|[123]\s?br\b|bedroom|bathroom|villa to rent|apartment to rent)", t):
            return False
    if "mặt bằng" in t and re.search(r"\b(coffee|cafe|office|shop|store)\b", t):
        return False
    # Negation check (2026-10-09): "NOT looking for apartment" is not housing demand
    if HOUSING_NEGATION_RE.search(t):
        return False
    # Non-housing "studio" (yoga/photo/dance) is checked FIRST — v4 added
    # "studio" to LOOKING_FOR_HOUSING_RE nouns, so "looking for yoga studio"
    # would otherwise false-positive.
    if STUDIO_NON_HOUSING_RE.search(t):
        return False
    # v5: renting non-housing objects (motorbike, skates, dress, car...)
    # is NOT housing demand — unless a housing noun is also present.
    # ("Renting Roller Skates... where can I find it?" was HOUSING before.)
    if _rent_non_housing_object(t) and not _has_housing_confirm_noun(t):
        return False
    # v5: "looking for" a non-place (pet adoption, office, job) is not housing.
    # ("forever home for two rescued kittens" -> PETS, not HOUSING)
    if NON_HOUSING_LOOKING_FOR_RE.search(t):
        return False
    if NON_HOUSING_LOOKING_FOR_VN_RE.search(t):
        return False
    if any(p in t for p in HOUSING_VN):
        return True
    if LOOKING_FOR_HOUSING_RE.search(t):
        return True
    if LOOKING_NO_FOR_HOUSING_RE.search(t):
        return True
    if LOOKING_TO_RENT_RE.search(t):  # 2026-10-09: "looking to rent an apartment"
        return True
    if NEED_HOUSING_RE.search(t):  # 2026-10-09: "need apartment"
        return True
    # 2026-10-09: "where to stay", "place to stay"
    if re.search(r"\bwhere\s+to\s+stay\b", t, re.IGNORECASE):
        return True
    if ODAU_HOUSING_RE.search(t):
        return True
    if STUDIO_HOUSING_RE.search(t):
        return True
    # v4: bare bedroom spec ("2BR") + demand context (seeker requesting,
    # budget mentioned) = housing demand. ("2BR An Thuong, budget 10M.
    # Send me price and pics")
    if re.search(r"\b[123]\s?br\b", t, re.IGNORECASE) and \
            (_has_demand_subject(t) or "budget" in t):
        return True
    # Bare "studio" without context: ambiguous -> do NOT count (conservative)
    return False

def categorize_topic(text, intent):
    """Categorize topic for QUESTION posts, plus COMPLAINT for SHARING.

    Returns: list of topics (can be multiple, e.g. PETS + HOUSING)
    """
    t = text.lower()
    topics = []

    # COMPLAINT works for both QUESTION and SHARING (2026-10-09)
    # People share warnings about bad landlords
    if intent in ("QUESTION", "SHARING"):
        if re.search(r"\b(landlord|property|agent|owner)\b", t) and \
           re.search(r"\b(do not recommend|don't recommend|scam|dishonest|fraud|beware|avoid|cancelled|terrible|awful)\b", t):
            topics.append("COMPLAINT")
            return topics  # Complaint is the primary topic

    if intent != "QUESTION":
        return topics

    # HOUSING (with studio disambiguation)
    if _housing_topic(t):
        topics.append("HOUSING")

    # PETS (word-boundaried + negation handling)
    if _any_re(PETS_POS_RE, t):
        if PET_NEGATION_RE.search(t) and not PET_SEEK_RE.search(t):
            pass  # explicit no-pet policy, not a pet question
        else:
            topics.append("PETS")

    # SCHOOLS (seeking intent required)
    if SCHOOL_SEEK_RE.search(t):
        topics.append("SCHOOLS")

    # PAPERWORK (explicit visa/legal context required)
    if PAPERWORK_RE.search(t):
        topics.append("PAPERWORK")

    # FOOD (2026-10-09: 220 posts in 3mo data)
    if re.search(r"\b(restaurant|food|eat|cafe|coffee|bar|brunch|dinner|lunch|breakfast)\b", t):
        topics.append("FOOD")

    # TRANSPORT (2026-10-09: 106 posts)
    if re.search(r"\b(taxi|grab|motorbike|motor bike|car rental|driver)\b", t):
        topics.append("TRANSPORT")

    # JOBS (2026-10-09: 75 posts)
    if re.search(r"\b(job|hiring|recruit|teacher|tutor|english teacher)\b", t):
        topics.append("JOBS")

    # TRAVEL (2026-10-09: 53 posts)
    if re.search(r"\b(travel|trip|tour|day trip|excursion)\b", t):
        topics.append("TRAVEL")

    # SPORTS (2026-10-09: 46 posts in OTHER)
    if re.search(r"\b(gym|yoga|volleyball|football|swim|tennis|golf|boxing|workout)\b", t):
        topics.append("SPORTS")

    # BUY_SELL (2026-10-09: 37 posts)
    if re.search(r"\b(sell|sold|buying|for sale)\b", t):
        topics.append("BUY_SELL")

    # SERVICES (2026-10-09: 28 posts)
    if re.search(r"\b(salon|massage|repair|hair|nails)\b", t):
        topics.append("SERVICES")

    # HEALTH (2026-10-09: 24 posts)
    if re.search(r"\b(doctor|hospital|clinic|dentist|physio|vet|tooth)\b", t):
        topics.append("HEALTH")

    # EDUCATION (2026-10-09: 27 posts)
    if re.search(r"\b(learn|teach|tutor|course|class|lesson)\b", t):
        topics.append("EDUCATION")

    # SHOPPING (2026-10-09: 23 posts)
    if re.search(r"\b(where to buy|shop|market|supermarket|mall)\b", t):
        topics.append("SHOPPING")

    # WEATHER (2026-10-09: 20 posts)
    if re.search(r"\b(weather|rain|typhoon|storm)\b", t):
        topics.append("WEATHER")

    # MONEY (2026-10-09: 15 posts)
    if re.search(r"\b(bank|atm|exchange|transfer|wise)\b", t):
        topics.append("MONEY")

    # SOCIAL (2026-10-09: 14 posts)
    if re.search(r"\b(meetup|hang out|make friends)\b", t):
        topics.append("SOCIAL")

    # ADVICE (2026-10-09: 41 posts - Khanh: cứ thêm)
    if re.search(r"\b(any tips|advice|suggestion)\b", t):
        topics.append("ADVICE")

    # If question but no topic keywords matched -> OTHER
    if not topics:
        topics = ["OTHER"]

    return topics

# ============================================================================
# STEP 3: DETAIL EXTRACTION
# ============================================================================

URGENCY_WORDS = [
    "urgent", "asap", "gấp", "khẩn", "ngay",
    "this week", "tuần này", "today", "hôm nay",
    "tomorrow", "ngày mai",
    # v4: already-here seekers are highest-intent leads
    "in da nang now", "already in da nang", "already here",
    "đang ở đà nẵng",
]

# v4 CONTEXT LAYER 4: TEMPORAL CONTEXT
# "Move-in Oct 25" + "2 months" = short-term seeker (different outreach
# than long-term). Extracted into details for lead prioritization.
MONTHS = ("january|february|march|april|may|june|july|august|september|"
          "october|november|december|"
          "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec")
MOVE_IN_RE = re.compile(
    r"(move[-\s]?in|moving in|chuyển vào|nhận phòng|dọn vào).{0,40}"
    r"\b(" + MONTHS + r")\b.{0,8}\d{0,2}|"
    r"(move[-\s]?in|moving in|chuyển vào|nhận phòng|dọn vào).{0,40}"
    r"(tháng\s*\d{1,2}|\d{1,2}/\d{2,4})",
    re.IGNORECASE
)
LEASE_LENGTH_RE = re.compile(
    r"((\d+)\s*-?\s*months?\s*(rental|lease|stay)?|"
    r"for\s+(\d+)\s*months?|"
    r"(\d+)\s*tháng|"
    r"(long[-\s]?term|dài hạn|lâu dài)|"
    r"(short[-\s]?term|ngắn hạn))",
    re.IGNORECASE
)
IN_LOCATION_NOW_RE = re.compile(
    r"(i'm|im|i am|we're|we are).{0,20}(in da nang|already here|in town)|"
    r"đang ở đà nẵng",
    re.IGNORECASE
)

# ============================================================================
# COMBINED INTENTS (2026-10-09, Khanh)
# Topic combinations have specific meaning:
# - HOUSING + PETS → looking for pet-friendly housing
# - HOUSING + PARKING → looking for housing with parking
# ============================================================================

# Subcategories: (primary_category, subcategory) for topic combinations
# e.g. HOUSING + PETS → category=HOUSING, subcategory=PET_FRIENDLY
SUBCATEGORY_RULES = [
    (['HOUSING', 'PETS'], 'HOUSING', 'PET_FRIENDLY'),
    (['HOUSING', 'PARKING'], 'HOUSING', 'WITH_PARKING'),
    (['FOOD', 'TRANSPORT'], 'FOOD', 'DELIVERY'),
    (['HOUSING', 'FURNISHED'], 'HOUSING', 'FURNISHED'),
]

def get_subcategory(topics):
    """Get (category, subcategory) from topic list. Returns (None, None) if no match."""
    if not topics or len(topics) < 2:
        return None, None
    topic_set = set(topics)
    for required, category, subcategory in SUBCATEGORY_RULES:
        if all(t in topic_set for t in required):
            return category, subcategory
    return None, None

def extract_details(text, intent, topics):
    """Extract actionable details from a QUESTION post.

    Returns dict with:
      - question_summary: first 200 chars (the core question)
      - urgency: bool + matched words
      - contact: phone if present
      - topics: list
    """
    details = {
        "topics": topics,
        "question_summary": "",
        "urgency": False,
        "urgency_words": [],
        "contact": None,
        # v4 temporal context
        "move_in": None,
        "lease_length": None,
        "in_location_now": False,
    }

    if intent != "QUESTION":
        return details

    t = text.lower()

    # Question summary: first meaningful sentence(s), max 200 chars
    # Prefer sentences with ? or question words
    sentences = re.split(r"[.!?\n]+", text.strip())
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]
    if sentences:
        # Pick first 2 sentences, or first with question word
        summary = " ".join(sentences[:2])[:200]
        details["question_summary"] = summary

    # Urgency
    matched = [w for w in URGENCY_WORDS if w in t]
    if matched:
        details["urgency"] = True
        details["urgency_words"] = matched

    # Contact (if seeker provided phone)
    m = PHONE_RE.search(text)
    if m:
        details["contact"] = m.group(0).strip()[:30]

    # v4: temporal context — move-in timeframe, lease length, already-here
    mi = MOVE_IN_RE.search(text)
    if mi:
        details["move_in"] = mi.group(0).strip()[:60]
    ll = LEASE_LENGTH_RE.search(text)
    if ll:
        details["lease_length"] = ll.group(0).strip()[:40]
    if IN_LOCATION_NOW_RE.search(text):
        details["in_location_now"] = True
        details["urgency"] = True
        details["urgency_words"].append("in_location_now")

    return details

# ============================================================================
# MAIN CLASSIFIER
# ============================================================================

# Foreign name heuristic (2026-10-08, Khanh: "post bởi user có tên nước ngoài về house thường là demand")
# Vietnamese names typically have diacritics or common VN surnames (Nguyen, Tran, Le, Pham, Hoang, etc.)
# Foreign names (John, Maria, Dmitri, etc.) posting about housing = likely a seeker, not an agent
VN_SURNAMES = {
    'nguyen', 'tran', 'le', 'pham', 'hoang', 'huynh', 'phan', 'vu', 'vo', 'dang',
    'bui', 'do', 'ho', 'ngo', 'duong', 'ly', 'dinh', 'cao', 'luong', 'truong',
}

def is_foreign_name(name):
    """Heuristic: does this look like a non-Vietnamese name?"""
    if not name or not name.strip():
        return False
    # Has Vietnamese diacritics = likely Vietnamese
    import unicodedata
    normalized = unicodedata.normalize('NFD', name.lower())
    has_diacritics = any(unicodedata.category(c) == 'Mn' for c in normalized)
    if has_diacritics:
        return False
    # Check surname against common VN surnames
    parts = name.lower().split()
    if parts and parts[0] in VN_SURNAMES:
        return False
    if parts and parts[-1] in VN_SURNAMES:
        return False
    # No diacritics, no VN surname = likely foreign
    return True


def classify_post(text, post_id=None, post_url=None, group=None, author_name=None):
    """Full intent-first classification pipeline.

    Returns dict:
      {
        "intent": "LISTING" | "QUESTION" | "SHARING" | "UNKNOWN",
        "intent_reasons": [...],
        "topics": [...],  # only for QUESTION
        "details": {...},  # only for QUESTION
        "include_in_pulse": bool,  # True for QUESTION+topics (demand) or SHARING (reference)
        "pulse_type": "demand" | "reference" | None,
      }
    """
    intent, reasons = detect_intent(text, group, author_name)
    topics = categorize_topic(text, intent)
    details = extract_details(text, intent, topics)

    # QUESTION with topics -> actionable demand (Pulse)
    # SHARING -> reference material for future consulting (Khanh 2026-10-08: keep, don't exclude)
    # LISTING/UNKNOWN -> exclude
    include = (intent == "QUESTION" and len(topics) > 0) or (intent == "SHARING")
    pulse_type = "demand" if (intent == "QUESTION" and len(topics) > 0) else ("reference" if intent == "SHARING" else None)

    # Confidence score (2026-10-09): based on signal strength
    # Strong signals (price+phone, explicit demand) = high confidence
    # Weak/ambiguous = low confidence, needs manual review
    confidence = 0.5  # default
    if intent == "LISTING":
        strong_signals = sum(1 for r in reasons if r in ("price", "phone", "listing_phrase", "agent_offer_dm", "supply_side"))
        if strong_signals >= 2:
            confidence = 0.9
        elif strong_signals == 1:
            confidence = 0.7
        else:
            confidence = 0.5
    elif intent == "QUESTION":
        if "foreign_author_prior" in reasons:
            confidence = 0.6  # weak prior, needs topic confirmation
        elif len(reasons) >= 2:
            confidence = 0.85
        else:
            confidence = 0.7
    elif intent == "SHARING":
        confidence = 0.7
    else:  # UNKNOWN
        confidence = 0.3
    
    # Subcategory from topic combinations (2026-10-09, Khanh)
    # e.g. HOUSING + PETS → category=HOUSING, subcategory=PET_FRIENDLY
    category, subcategory = get_subcategory(topics)

    result = {
        "intent": intent,
        "intent_reasons": reasons,
        "confidence": round(confidence, 2),
        "topics": topics,
        "category": category,  # primary category for subcategory
        "subcategory": subcategory,  # e.g. PET_FRIENDLY (for HOUSING+PETS)
        "details": details,
        "include_in_pulse": include,
        "pulse_type": pulse_type,  # "demand" | "reference" | None
    }
    if post_id:
        result["post_id"] = str(post_id)
    if post_url:
        result["post_url"] = post_url
    if group:
        result["group"] = group
    if author_name:
        result["author_name"] = author_name
        result["is_foreign_name"] = is_foreign_name(author_name)
    return result

# ============================================================================
# CLI
# ============================================================================

def log_classifier_feedback(post_id, predicted_intent, actual_intent, notes=""):
    """Log classifier feedback for future tuning (2026-10-09).
    
    When admin marks a post as wrong classification, call this to record
    it. The feedback can be used to tune thresholds and patterns.
    """
    import os
    from datetime import datetime
    feedback_file = os.path.expanduser("~/workspace/rental-leads/classifier_feedback.jsonl")
    entry = {
        "timestamp": datetime.now().isoformat(),
        "post_id": str(post_id),
        "predicted": predicted_intent,
        "actual": actual_intent,
        "notes": notes,
    }
    with open(feedback_file, "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return True

if __name__ == "__main__":
    import sys, json

    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        # Quick self-test with design examples + precision-fix cases
        tests = [
            # --- original design examples ---
            ("Căn hộ 2PN gần biển, cho thuê 12tr, LH 0901234567",
             "LISTING", []),
            ("Ai biết trường quốc tế nào tốt ở Đà Nẵng không?",
             "QUESTION", ["SCHOOLS"]),
            ("Nhà mình có 2 chó, cần tìm căn hộ cho phép nuôi pet",
             "QUESTION", ["PETS", "HOUSING"]),
            ("Looking for a 1BR apartment near My Khe beach, budget 8 million",
             "QUESTION", ["HOUSING"]),
            ("Visa run to Laos next week, anyone want to join?",
             "QUESTION", ["PAPERWORK"]),
            ("Beautiful sunset at My Khe beach today! 🌅",
             "SHARING", []),
            ("", "UNKNOWN", []),
            # --- supply vs demand ---
            ("Cần tìm khách thuê căn góc 2Pn FPT Plaza 3, LH 0906565095",
             "LISTING", []),
            ("Em có khách cần thuê mặt bằng này, mọi người có info liên hệ nha",
             "LISTING", []),
            # --- service ads ---
            ("DỊCH VỤ CHUYỂN NHÀ – MOVING TRUCK ZALO 0788 284 386, nhận chuyển trọ",
             "LISTING", []),
            # --- studio disambiguation ---
            ("I'm looking for a yoga studio with Ashtanga classes, reasonable prices?",
             "QUESTION", ["OTHER"]),
            ("Looking for studio apartment in An Thuong, budget 7 million?",
             "QUESTION", ["HOUSING"]),
            # --- marketing rhetorical ---
            ("Bạn đang tìm căn hộ cho thuê tại Đà Nẵng? Tham gia nhóm để cập nhật!",
             "LISTING", []),
            ("Looking for your dream home? Discover La Anima Hotel, book now!",
             "LISTING", []),
            # --- PETS negation ---
            ("Căn hộ không cho nuôi thú cưng, 2PN giá 10tr ở Sơn Trà?",
             "QUESTION", ["OTHER"]),
            ("Did anyone get the Tax Certificate after 6 months in Vietnam?",
             "QUESTION", ["OTHER"]),
            ("YOUR NEW YORK PIZZA SEARCH ENDS HERE. No need to overcomplicate it!",
             "SHARING", []),
            # --- SCHOOLS stricter ---
            ("We need help these children go to school with warm coats (charity trip)?",
             "QUESTION", ["OTHER"]),
            # --- PAPERWORK stricter ---
            ("How to extend my visa in Da Nang? Need advice on the process?",
             "QUESTION", ["PAPERWORK"]),
            # --- genuine demand kept ---
            ("Tôi đang tìm căn hộ để thuê dài hạn ở Mỹ An, 1 phòng ngủ riêng?",
             "QUESTION", ["HOUSING"]),
            ("Looking for a 7 month rental in An Thuong, 1 bed place?",
             "QUESTION", ["HOUSING"]),
            # --- v5 2026-10-08: non-housing rental objects -> OTHER ---
            ("Renting Roller Skates 🛼 I'm trying to find places to rent some "
             "skates (different sizes), anyone knows where can I find it?",
             "QUESTION", ["OTHER"]),
            ("Anyone know where to rent a motorbike monthly in Da Nang?",
             "QUESTION", ["OTHER"]),
            ("Looking for a dress to rent for a wedding this weekend?",
             "QUESTION", ["OTHER"]),
            ("Where can I rent a car with driver for a day trip to Hoi An?",
             "QUESTION", ["OTHER"]),
            ("Cần thuê xe máy theo tháng ở Đà Nẵng, ai biết chỗ nào uy tín không?",
             "QUESTION", ["OTHER"]),
            # housing noun present -> exclusion does not apply
            ("Looking for a room and also need to rent a motorbike, any tips?",
             "QUESTION", ["HOUSING"]),
            # --- v5: "looking for" non-places -> not HOUSING ---
            ("We're urgently looking for a forever home for two rescued kittens!",
             "QUESTION", ["PETS"]),
            ("Hi! I'm looking for a comfortable office space for rent in Da Nang?",
             "QUESTION", ["OTHER"]),
            ("Hello everyone. We are looking for a Live-In Caregiver, please DM?",
             "QUESTION", ["OTHER"]),
            # --- ad headline / hotel offer / greeting ---
            ("🏡 CHO THUÊ CĂN HỘ HOÀ BÌNH GREEN – ĐÀ NẴNG ✨ Tìm nơi ở tuyệt đẹp?",
             "LISTING", []),
            ("I'm assisting a small hotel in An Thuong. Planning a trip? Message me for rates!",
             "LISTING", []),
            ("Xin chào các bạn! Căn hộ mới 100% tại An Thượng, thân thiện thú cưng.",
             "SHARING", []),
            # --- 2026-10-08: listings misclassified as SHARING ---
            # spec-combo: APARTMENT + BEDROOM + address, no price/phone in snippet
            ("🏡 BRAND NEW APARTMENT - 1 BEDROOM - MODERN - BALCONY 📍 Location: "
             "Tung Thien Vuong street • 100% brand new apartment, modern design",
             "LISTING", []),
            # Vietnamese decimal shorthand price "10tr5"
            ("🔥 1PN Lê Văn Hưu – Bắc Mỹ An 💸 10tr5/tháng ✨ Full nội thất "
             "✨ 45m², tầng 7 📞 0366564074 – Huy",
             "LISTING", []),
            # t.me contact link + housing specs = agent promo
            ("✨ BRAND NEW 1 BEDROOM APARTMENT – MY AN AREA 📲 Apartment Group: "
             "https://t.me/apartmentinDaNag 📍 Location: Mai Thuc Lan Street",
             "LISTING", []),
            # "TRỐNG SẴN - FULL NỘI THẤT" + utility price breakdown
            ("TRỐNG SẴN - FULL NỘI THẤT 🏡Địa chỉ: Đường 3 tháng 2 - Hải Châu "
             "- Điện 4.3k/chữ. Nước + phí dv 150k/người. Cọc 1 tháng",
             "LISTING", []),
            # "12tr5" price variant
            ("Căn hộ 2PN view biển, giá 12tr5/tháng, liên hệ 0901234567",
             "LISTING", []),
            # --- 2026-10-08: relocation demand misclassified as SHARING ---
            ("Hi! My family and I are relocating to Da Nang In December. We are "
             "currently trying to find housing. Looking for a 4 Bedroom house or "
             "condo. Preferably near the beach with a budget of 20 million VND",
             "QUESTION", ["HOUSING"]),
            ("We are moving to Da Nang next month and need to find accommodation "
             "for 2 people, any recommendations?",
             "QUESTION", ["HOUSING"]),
            # --- guard: seeker asking about vacancy must NOT be a listing ---
            ("Chào mọi người, cho mình hỏi khu An Thượng còn phòng trống không ạ?",
             "QUESTION", ["OTHER"]),
            # --- lease takeover = supply-side, not renter demand ---
            ("Apartment for Rent (Direct listing - No agency fee). I am looking "
             "for a replacement tenant for this 2-bedroom apartment (I am the "
             "current tenant).",
             "LISTING", []),
            # === v4: listing template structure ===
            ("🏡✨ BEAUTIFUL STUDIO – CON DAU 24, CAM LE | FULLY FURNISHED "
             "📍 Con Dau 24 – Cam Le, Da Nang 🗺️ Google Maps: https://maps.app.goo.gl/xxx "
             "🏠 APARTMENT DETAILS: 🛏️ Studio, fully furnished, private balcony",
             "LISTING", []),
            ("🔥✨ HOT DEAL – NEW APARTMENT | CHU HUY MAN – SON TRA ✨ "
             "📍 Chu Huy Mân – Sơn Trà, Da Nang 🏡 Great location 💰 RENT: 12M "
             "✨ Highlights: ✔️ Beautiful location ✔️ Modern apartment",
             "LISTING", []),
            ("🏡✨ MODERN 4TH-FLOOR STUDIO | BALCONY | BRIGHT & OPEN VIEW "
             "📍 Dang Vu Hy, Da Nang 💰 10,000,000 VND/month 🏢 4th Floor "
             "🛏️ Studio Apartment 🌿 Private balcony",
             "LISTING", []),
            ("🔥 ATTRACTIVE OFFER ON LUXURY APARTMENTS 🔥 🌊 Location: Vo Nhu Hung "
             "Street, Ngu Hanh Son ✨ Fully furnished – Just bring your suitcase! "
             "Highlights: ✔️ Private bedroom ☎️ 0901234567",
             "LISTING", []),
            # === v4: DM direction ===
            # seeker requesting (demand)
            ("2BR An Thuong, budget 10M. Send me price and pics please",
             "QUESTION", ["HOUSING"]),
            ("Looking for 2BR under 12M in An Thuong. Please DM me your listings "
             "with price and pics",
             "QUESTION", ["HOUSING"]),
            # agent offering (supply)
            ("1BR An Thuong 8M, fully furnished. DM me for more pics and viewing",
             "LISTING", []),
            # === v4: bare-M price veto guard (seeker must stay QUESTION) ===
            ("Looking for 1BR, budget around 12M, An Thuong area. DM me your listings",
             "QUESTION", ["HOUSING"]),
            # === v4: structured seeker requirements must NOT become listing ===
            ("Looking for: 1BR under 8M in An Thuong. Must have: balcony, washing "
             "machine. Send me options please",
             "QUESTION", ["HOUSING"]),
            # === v4: group-aware prior ===
            # price + "available now" phrase = listing in any group
            ("Spacious 2BR near My Khe, 15M/month, available now",
             "LISTING", []),
            # === v4: language mixing ===
            ("CHO THUÊ căn hộ 2 bedroom full furnished tại Sơn Trà, liên hệ xem phòng",
             "LISTING", []),
            # === v4: explicit demand opening beats phone/price/template ===
            # (seekers post their own phones and use emojis too)
            ("Looking for an Apartment to Rent 📍 Location: An Hai area. "
             "🏠 Apartment type: Studio / 1BR. 💰 Budget: 8 million VND per month. "
             "Please send me details!",
             "QUESTION", ["HOUSING"]),
            ("Xin chào! Tôi đang tìm căn hộ để thuê dài hạn ở Mỹ An. "
             "Ngân sách 7 triệu. Liên hệ: 0901234567",
             "QUESTION", ["HOUSING"]),
            # agent with "looking for tenants" buried mid-text stays LISTING
            ("Beautiful 2BR An Thuong 12M, fully furnished. Looking for tenants, "
             "contact 0901234567",
             "LISTING", []),
        ]
        passed = 0
        for text, exp_intent, exp_topics in tests:
            r = classify_post(text)
            ok = (r["intent"] == exp_intent and
                  set(r["topics"]) == set(exp_topics))
            status = "PASS" if ok else "FAIL"
            if ok:
                passed += 1
            print(f"[{status}] {text[:50]!r}")
            print(f"         intent={r['intent']} (exp {exp_intent}), "
                  f"topics={r['topics']} (exp {exp_topics})")
        print(f"\n{passed}/{len(tests)} passed")
        # === v4: group-aware tests (need group= param) ===
        group_tests = [
            # price-only in listing group -> LISTING (weak, veto-able)
            ("Nice 2BR near the beach, 14M per month, quiet area",
             "Apartments for rent in Da Nang", "LISTING", []),
            # same text in expat group, no template -> SHARING (conservative:
            # price-only without structure isn't enough outside listing groups)
            ("Nice 2BR near the beach, 14M per month, quiet area",
             "Expats in Da Nang City", "SHARING", []),
            # seeker with budget in listing group stays QUESTION (veto)
            ("Looking for 1BR An Thuong, budget 9M. Send me options",
             "Apartments for rent in Da Nang", "QUESTION", ["HOUSING"]),
            # template + phone in listing group -> LISTING
            ("🏡 Cozy studio 📍 An Thuong ✨ Fully furnished ✔️ Balcony "
             "☎️ 0901234567",
             "Apartments for rent in Da Nang", "LISTING", []),
        ]
        gpassed = 0
        for text, group, exp_intent, exp_topics in group_tests:
            r = classify_post(text, group=group)
            ok = (r["intent"] == exp_intent and
                  set(r["topics"]) == set(exp_topics))
            status = "PASS" if ok else "FAIL"
            if ok:
                gpassed += 1
            print(f"[{status}] [group={group[:20]}] {text[:40]!r}")
            print(f"         intent={r['intent']} (exp {exp_intent}), "
                  f"topics={r['topics']} (exp {exp_topics})")
        print(f"\n{gpassed}/{len(group_tests)} group tests passed")
        total = passed + gpassed
        total_n = len(tests) + len(group_tests)
        print(f"\nTOTAL: {total}/{total_n} passed")
        sys.exit(0 if total == total_n else 1)
    else:
        print(__doc__)
        print("Usage: python3 demand_pulse_intent.py --test")
