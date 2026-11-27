"""Dat ten + mo ta + mo ta ngan cho 2 bot staging truoc dot thu moi gioi (27/11/2026). CHUA CHAY: cho Khanh OK.

Chay tren VPS (token doc tu /etc/truenest/staging.env, khong in token):
  ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 '/opt/truenest/venv/bin/python -I -' < deploy/vps/set_bot_profile_staging.py            # chi in ke hoach + hien trang
  ssh -i ~/.ssh/id_ed25519_vps root@103.82.26.218 '/opt/truenest/venv/bin/python -I - --apply' < deploy/vps/set_bot_profile_staging.py    # goi set*

Do 27/11 17:30 gio VN (getMy*): ca 2 bot staging mo ta va mo ta ngan TRONG o moi ngon ngu -> nguoi moi mo bot
chi thay khung trong + nut Bat dau. Lenh va nut Menu da co (bot tu dat luc khoi dong: account/feat_menu.py post_init,
renter/renter_menu.py) nen script nay KHONG dong toi lenh/Menu (dat tay se bi bot ghi de khi restart).
"""
import json
import sys
import urllib.request

APPLY = "--apply" in sys.argv

# Ten (setMyName, <=64), mo ta (<=512), mo ta ngan (<=120). Khanh duyet 27/11: bot moi gioi ten Daisy, bot khach ten Ember.
# Ten bot moi gioi: phuong an A (dang dung) / B o docs/pilot/ten-mo-ta-bot-duyet-lan-cuoi.md.
BROKER = {
    "": {  # mac dinh: moi gioi dung Telegram tieng Viet hay ngon ngu khac deu thay ban nay
        "name": "Daisy · Trợ lý ảo TrueNest",
        "description": (
            "Daisy - Trợ lý ảo, hỗ trợ môi giới cho thuê nhà ở Đà Nẵng (bản thử).\n\n"
            "• Quản lý kho hàng: chuyển tiếp tin đăng cho thuê (ảnh + chữ) vào đây, Daisy tự tạo thẻ căn.\n"
            "• Tạo trang chia sẻ thông tin căn hộ chuyên nghiệp để gửi khách.\n"
            "• Quản lý khách và nhu cầu của khách.\n"
            "• Báo ngay khi có khách tìm căn phù hợp với căn trong kho hàng của anh/chị.\n\n"
            "Bấm Bắt đầu để dùng thử."),
        "short_description": "Trợ lý ảo cho môi giới cho thuê nhà Đà Nẵng: quản lý kho hàng, khách, gửi khách trang căn chuyên nghiệp.",
    },
}
RENTER = {  # en lam chuan (luat 4/11), vi/ko/zh/ru dich tu ban en
    "": {
        "name": "Ember · TrueNest Rental Assistant",
        "description": (
            "Ember - virtual assistant for renting a home in Da Nang (test version).\n\n"
            "• Tell Ember what you need: area, budget, bedrooms, move-in date.\n"
            "• Get matching homes from local agents, with photos and a map.\n"
            "• Book a viewing right here.\n\n"
            "Free for renters. Tap Start to begin."),
        "short_description": "Rent a home in Da Nang: tell Ember what you need, local agents send matching homes.",
    },
    "vi": {
        "name": "Ember · Trợ lý ảo thuê nhà TrueNest",
        "description": (
            "Ember - Trợ lý ảo giúp bạn thuê nhà ở Đà Nẵng (bản thử).\n\n"
            "• Cho Ember biết nhu cầu: khu vực, ngân sách, số phòng ngủ, ngày vào ở.\n"
            "• Nhận căn phù hợp từ môi giới địa phương, có ảnh và bản đồ.\n"
            "• Đặt lịch xem nhà ngay tại đây.\n\n"
            "Miễn phí cho người thuê. Bấm Bắt đầu để dùng."),
        "short_description": "Thuê nhà Đà Nẵng: nói nhu cầu với Ember, môi giới địa phương gửi căn hợp kèm ảnh.",
    },
    "ko": {
        "name": "Ember · TrueNest 임대 도우미",
        "description": (
            "Ember - 다낭에서 집 구하기를 돕는 가상 비서입니다 (테스트 버전).\n\n"
            "• 원하는 조건을 Ember에게 알려 주세요: 지역, 예산, 침실 수, 입주일.\n"
            "• 현지 중개인이 사진과 지도가 있는 맞춤 매물을 보내 드립니다.\n"
            "• 여기에서 바로 집 보기를 예약하세요.\n\n"
            "세입자는 무료입니다. 아래 버튼을 눌러 시작하세요."),
        "short_description": "다낭 집 구하기: Ember에게 조건을 알려 주면 현지 중개인이 맞춤 매물을 보내 드립니다.",
    },
    "zh": {
        "name": "Ember · TrueNest 租房助手",
        "description": (
            "Ember - 帮你在岘港租房的虚拟助手（测试版）。\n\n"
            "• 告诉 Ember 你的需求：区域、预算、卧室数、入住日期。\n"
            "• 当地中介为你发送匹配的房源，附照片和地图。\n"
            "• 在这里直接预约看房。\n\n"
            "租客免费使用。点击下方按钮开始。"),
        "short_description": "岘港租房：告诉 Ember 你的需求，当地中介为你发送匹配房源。",
    },
    "ru": {
        "name": "Ember · помощник TrueNest по аренде",
        "description": (
            "Ember - виртуальный помощник по аренде жилья в Дананге (тестовая версия).\n\n"
            "• Расскажите Ember, что вам нужно: район, бюджет, число спален, дата заезда.\n"
            "• Местные агенты пришлют подходящие варианты с фото и картой.\n"
            "• Записывайтесь на просмотр прямо здесь.\n\n"
            "Для арендаторов бесплатно. Нажмите кнопку внизу, чтобы начать."),
        "short_description": "Аренда жилья в Дананге: расскажите Ember, что нужно, местные агенты пришлют варианты.",
    },
}


def env_file(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        if "=" in line and not line.startswith("#"):
            k, v = line.rstrip("\n").split("=", 1)
            out[k] = v.strip().strip('"')
    return out


def call(token, method, params):
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}",
                                 data=json.dumps(params).encode(), headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=15))
    except Exception as e:  # khong in URL (co token)
        return {"ok": False, "error": type(e).__name__}


def main():
    env = env_file("/etc/truenest/staging.env")
    rc = 0
    for name, key, plan in (("bot moi gioi", "TELEGRAM_BOT_TOKEN", BROKER), ("bot khach", "RENTER_BOT_TOKEN", RENTER)):
        tok = env.get(key)
        if not tok:
            print(f"{name}: THIEU {key}"); rc = 1; continue
        me = call(tok, "getMe", {}).get("result") or {}
        print(f"== {name} @{me.get('username')}")
        for lang, texts in plan.items():
            p = {"language_code": lang} if lang else {}
            assert len(texts["name"]) <= 64 and len(texts["description"]) <= 512 and len(texts["short_description"]) <= 120
            cur_n = (call(tok, "getMyName", p).get("result") or {}).get("name", "")
            cur_d = (call(tok, "getMyDescription", p).get("result") or {}).get("description", "")
            cur_s = (call(tok, "getMyShortDescription", p).get("result") or {}).get("short_description", "")
            print(f"  [{lang or 'mac dinh'}] hien: ten {cur_n!r}, mo ta {len(cur_d)} ky tu, ngan {len(cur_s)} ky tu"
                  f" -> se dat ten {texts['name']!r}, {len(texts['description'])}/{len(texts['short_description'])}")
            if APPLY:
                r0 = call(tok, "setMyName", {**p, "name": texts["name"]})
                r1 = call(tok, "setMyDescription", {**p, "description": texts["description"]})
                r2 = call(tok, "setMyShortDescription", {**p, "short_description": texts["short_description"]})
                print(f"    setMyName ok={r0.get('ok')} setMyDescription ok={r1.get('ok')} setMyShortDescription ok={r2.get('ok')}")
                rc |= 0 if (r0.get("ok") and r1.get("ok") and r2.get("ok")) else 1
    if not APPLY:
        print("Chua goi set* (them --apply).")
    return rc


if __name__ == "__main__":
    sys.exit(main())
