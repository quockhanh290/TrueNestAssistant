"""Fixed translation table for the catalogue highlight lines ("tien ich") that
parser.parse_highlights and the enrichment buttons produce.  Keys are the
Vietnamese labels stored on the listing.  No AI: labels missing from the table
(free text typed by the broker) are kept, folded to plain letters."""
import re

HIGHLIGHT_I18N = {
    "View biển trực diện": {"en": "Direct sea view", "ko": "정면 바다 전망", "zh": "正对海景", "ru": "прямой вид на море"},
    "Ban công view biển": {"en": "Sea-view balcony", "ko": "바다 전망 발코니", "zh": "海景阳台", "ru": "балкон с видом на море"},
    "View biển": {"en": "Sea view", "ko": "바다 전망", "zh": "海景", "ru": "вид на море"},
    "View sông": {"en": "River view", "ko": "강 전망", "zh": "河景", "ru": "вид на реку"},
    "View thành phố": {"en": "City view", "ko": "시내 전망", "zh": "城市景观", "ru": "вид на город"},
    "View núi": {"en": "Mountain view", "ko": "산 전망", "zh": "山景", "ru": "вид на горы"},
    "Cách biển {0} phút đi bộ": {"en": "{0} min walk to the beach", "ko": "해변까지 도보 {0}분", "zh": "距海滩步行{0}分钟", "ru": "{0} мин пешком до пляжа"},
    "Sát biển": {"en": "Right by the beach", "ko": "해변 바로 앞", "zh": "紧邻海滩", "ru": "у самого пляжа"},
    "Mặt tiền biển": {"en": "Beachfront", "ko": "해변 정면", "zh": "海滨", "ru": "первая линия у моря"},
    "Gần biển": {"en": "Near the beach", "ko": "해변 근처", "zh": "靠近海滩", "ru": "рядом с пляжем"},
    "Gần chợ": {"en": "Near the market", "ko": "시장 근처", "zh": "靠近市场", "ru": "рядом с рынком"},
    "Gần trường học": {"en": "Near schools", "ko": "학교 근처", "zh": "靠近学校", "ru": "рядом со школами"},
    "Gần sân bay": {"en": "Near the airport", "ko": "공항 근처", "zh": "靠近机场", "ru": "рядом с аэропортом"},
    "Gần cầu Rồng": {"en": "Near the Dragon Bridge", "ko": "용다리 근처", "zh": "靠近龙桥", "ru": "рядом с Драконьим мостом"},
    "Vị trí trung tâm": {"en": "Central location", "ko": "중심가 위치", "zh": "市中心位置", "ru": "центральное расположение"},
    "Hồ bơi vô cực": {"en": "Infinity pool", "ko": "인피니티 풀", "zh": "无边泳池", "ru": "бесконечный бассейн"},
    "Hồ bơi": {"en": "Swimming pool", "ko": "수영장", "zh": "游泳池", "ru": "бассейн"},
    "Phòng gym": {"en": "Gym", "ko": "헬스장", "zh": "健身房", "ru": "спортзал"},
    "Spa": {"en": "Spa", "ko": "스파", "zh": "水疗", "ru": "спа"},
    "Sân tennis": {"en": "Tennis court", "ko": "테니스장", "zh": "网球场", "ru": "теннисный корт"},
    "Khu BBQ": {"en": "BBQ area", "ko": "바비큐 공간", "zh": "烧烤区", "ru": "зона барбекю"},
    "Gần công viên": {"en": "Near a park", "ko": "공원 근처", "zh": "靠近公园", "ru": "рядом с парком"},
    "Mới xây": {"en": "Newly built", "ko": "신축", "zh": "新建", "ru": "новостройка"},
    "Mới renovate": {"en": "Newly renovated", "ko": "새로 리모델링", "zh": "刚翻新", "ru": "недавний ремонт"},
    "Vừa sơn mới": {"en": "Freshly painted", "ko": "새로 페인트칠", "zh": "刚粉刷", "ru": "свежая покраска"},
    "Nội thất mới 100%": {"en": "Brand-new furniture", "ko": "가구 100% 새것", "zh": "家具全新", "ru": "абсолютно новая мебель"},
    "Mới 100%": {"en": "Brand new", "ko": "100% 새것", "zh": "全新", "ru": "совершенно новое"},
    "Ban công rộng": {"en": "Large balcony", "ko": "넓은 발코니", "zh": "宽敞阳台", "ru": "большой балкон"},
    "Sân thượng": {"en": "Rooftop terrace", "ko": "루프탑 테라스", "zh": "屋顶露台", "ru": "терраса на крыше"},
    "Có thang máy": {"en": "Elevator", "ko": "엘리베이터 있음", "zh": "有电梯", "ru": "есть лифт"},
    "Chỗ đậu ô tô": {"en": "Car parking", "ko": "자동차 주차", "zh": "汽车停车位", "ru": "парковка для авто"},
    "An ninh 24/7": {"en": "24/7 security", "ko": "24시간 보안", "zh": "24小时安保", "ru": "охрана 24/7"},
    "Khu yên tĩnh": {"en": "Quiet area", "ko": "조용한 동네", "zh": "安静的区域", "ru": "тихий район"},
    "Thoáng mát": {"en": "Airy and cool", "ko": "시원하고 통풍 좋음", "zh": "通风凉爽", "ru": "светло и прохладно"},
    "Nhiều cây xanh": {"en": "Lots of greenery", "ko": "녹지 풍부", "zh": "绿化丰富", "ru": "много зелени"},
    "Nhiều ánh sáng tự nhiên": {"en": "Lots of natural light", "ko": "자연광 풍부", "zh": "采光充足", "ru": "много естественного света"},
    "Thoáng đãng": {"en": "Open and airy", "ko": "탁 트인 공간", "zh": "开阔通透", "ru": "просторно и воздушно"},
}

_CATALOG_FOLDED = {key.casefold(): entry for key, entry in HIGHLIGHT_I18N.items()}
_MINUTES = re.compile(r"^Cách biển (\d+) phút đi bộ$", re.IGNORECASE)


def translate_highlight(text, lang, stored=None):
    """One highlight line for a non-vi message language.

    Order: catalog table (case-insensitive), else the stored AI translation in `stored`
    ({source text: translation}, see db.translations.stored_highlight_map), else fold.
    """
    from db.post_lang import fold_place_name
    raw = str(text or "").strip()
    m = _MINUTES.match(raw)
    entry = HIGHLIGHT_I18N["Cách biển {0} phút đi bộ"] if m else _CATALOG_FOLDED.get(raw.casefold())
    if entry and lang in entry:
        return entry[lang].format(m.group(1)) if m else entry[lang]
    if stored:
        from db.descsrc import clean_public_text
        found = stored.get(clean_public_text(raw))
        if found:
            return found
    return fold_place_name(raw)
