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
            "• Kho hàng: chuyển tiếp tin đăng (ảnh + chữ) vào đây hoặc qua Zalo/WhatsApp là có thẻ căn.\n"
            "• Gửi khách trang căn hộ chuyên nghiệp có ảnh, bản đồ; khách tự đặt lịch xem.\n"
            "• Có khách: nhập nhu cầu ở Quản lý khách, Daisy gợi ý căn hợp trong kho; chưa có căn thì đăng tìm liên môi giới.\n"
            "• Báo ngay khi có khách cần căn hợp kho của anh/chị.\n"
            "• Tin càng đủ thông tin (giá, khu, số phòng, ảnh, diện tích…) càng dễ khớp khách.\n\n"
            "Bấm Bắt đầu để dùng thử."),
        "short_description": "Trợ lý ảo cho môi giới cho thuê Đà Nẵng: quản lý kho hàng và khách, gợi ý căn hợp, gửi khách trang căn.",
    },
}
RENTER = {  # en lam chuan (luat 4/11), vi/ko/zh/ru dich tu ban en. Moi loi hua co co che trong code: docs/pilot/ten-mo-ta-bot-duyet-lan-cuoi.md muc 6.
    "": {
        "name": "Ember · TrueNest Rental Assistant",
        "description": (
            "Ember - your rental assistant in Da Nang (test version).\n\n"
            "Posting in groups means a flood of agent comments, DMs and homes that don't fit. Send your needs to Ember once instead:\n"
            "• Only homes matching your area, budget and bedrooms, ranked by fit, from up to 5 agents at a time.\n"
            "• Photos and side-by-side comparison in one place. Shortlist, skip, book a viewing in the app.\n"
            "• Your number stays hidden until you book and the agent confirms.\n"
            "• Check or update your request in the mini app.\n\n"
            "Free for renters."),
        "short_description": "Da Nang rentals: send your needs once, get only matching homes with photos, no agent DMs.",
    },
    "vi": {
        "name": "Ember · Trợ lý ảo thuê nhà TrueNest",
        "description": (
            "Ember - Trợ lý ảo thuê nhà ở Đà Nẵng (bản thử).\n\n"
            "Đăng tìm nhà trên nhóm là ngập bình luận, tin nhắn môi giới và căn không đúng ý. Ở đây bạn gửi nhu cầu một lần:\n"
            "• Chỉ nhận căn khớp khu vực, ngân sách, số phòng, xếp theo độ hợp, mỗi lượt tối đa 5 môi giới.\n"
            "• Ảnh và bảng so sánh ở một chỗ. Giữ căn ưng, bỏ qua căn không ưng, đặt lịch xem ngay trong app.\n"
            "• Số của bạn được giấu tới khi bạn đặt lịch và môi giới chốt giờ.\n"
            "• Xem và cập nhật nhu cầu trong mini app.\n\n"
            "Miễn phí cho người thuê."),
        "short_description": "Thuê nhà Đà Nẵng: gửi nhu cầu một lần, chỉ nhận căn hợp kèm ảnh, không bị môi giới nhắn tràn lan.",
    },
    "ko": {
        "name": "Ember · TrueNest 임대 도우미",
        "description": (
            "Ember - 다낭 집 구하기 도우미입니다 (테스트 버전).\n\n"
            "그룹에 글을 올리면 중개인 댓글, 메시지, 조건에 안 맞는 매물이 쏟아집니다. 여기서는 조건을 한 번만 보내세요:\n"
            "• 지역, 예산, 침실 수에 맞는 매물만, 적합도 순으로, 한 번에 최대 5명의 중개인에게서 받습니다.\n"
            "• 사진과 비교표를 한곳에서 보고, 저장하거나 건너뛰고, 앱에서 바로 집 보기를 예약하세요.\n"
            "• 예약하고 중개인이 시간을 확정하기 전까지 연락처는 공개되지 않습니다.\n"
            "• 미니 앱에서 요청을 확인하고 수정할 수 있습니다.\n\n"
            "세입자는 무료입니다."),
        "short_description": "다낭 임대: 조건을 한 번만 보내면 사진과 함께 맞는 매물만 받습니다. 중개인 DM 없음.",
    },
    "zh": {
        "name": "Ember · TrueNest 租房助手",
        "description": (
            "Ember - 你在岘港的租房助手（测试版）。\n\n"
            "在群里发租房帖，会被中介评论、私信和不合适的房源淹没。在这里只需提交一次需求：\n"
            "• 只收到符合你区域、预算和卧室数的房源，按匹配度排序，每轮最多 5 位中介。\n"
            "• 照片和对比表集中在一处：收藏、跳过，在应用内直接预约看房。\n"
            "• 在你预约且中介确认时间之前，你的电话号码不会公开。\n"
            "• 可在小程序中查看和更新你的需求。\n\n"
            "租客免费使用。"),
        "short_description": "岘港租房：只需提交一次需求，只收到带照片的匹配房源，没有中介私信轰炸。",
    },
    "ru": {
        "name": "Ember · помощник TrueNest по аренде",
        "description": (
            "Ember - ваш помощник по аренде жилья в Дананге (тестовая версия).\n\n"
            "В группах - поток комментариев и сообщений от агентов и неподходящие варианты. Здесь - один запрос:\n"
            "• Только жильё по вашему району, бюджету и числу спален, по степени совпадения, до 5 агентов за раз.\n"
            "• Фото и сравнение в одном месте: сохраняйте, пропускайте, записывайтесь на просмотр в приложении.\n"
            "• Ваш номер скрыт, пока вы не запишетесь и агент не подтвердит время.\n"
            "• Запрос можно менять в мини-приложении.\n\n"
            "Для арендаторов бесплатно."),
        "short_description": "Аренда в Дананге: один запрос, только подходящее жильё с фото, без потока сообщений от агентов.",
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
