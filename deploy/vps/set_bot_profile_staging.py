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
        "name": 'Daisy · Trợ lý ảo TrueNest',
        "description": (
            '🌼 Em là Daisy – trợ lý ảo môi giới cho thuê Đà Nẵng.\n'
            '\n'
            '📥 Lưu tin đăng vào danh mục cho thuê – Chuyển tiếp tin Telegram, Zalo, WhatsApp, em tự lưu.\n'
            '🏡 Gửi căn chuyên nghiệp – Trang riêng từng căn, đủ ảnh, thông tin.\n'
            '📅 Đặt lịch xem – Khách tự đặt, em chốt lịch.\n'
            '👥 Quản lý khách – Ghi nhu cầu, em lọc căn phù hợp.\n'
            '🤝 Kết nối môi giới – Danh mục chưa có căn, em tìm môi giới có căn.\n'
            '🔒 Bảo mật – Liên hệ khách mở khi chốt lịch.\n'
            '📱 Gọn trong Mini App.\n'
            '\n'
            '✨ Bớt việc thủ công, thêm thời gian chốt khách.\n'
            '⚠️ Bản thử, chưa nhận tin Facebook.'),
        "short_description": 'Em lo việc vặt cho môi giới cho thuê Đà Nẵng: thẻ căn, trang căn gửi khách, tìm căn phù hợp, chốt lịch xem.',
    },
}
RENTER = {  # en lam chuan (luat 4/11), vi/ko/zh/ru dich tu ban en. Moi loi hua co co che trong code: docs/pilot/ten-mo-ta-bot-duyet-lan-cuoi.md muc 6, 11.
    '': {
        "name": 'Ember · TrueNest Rental Assistant',
        "description": (
            "Hi, I'm Ember, your Da Nang rental helper (beta).\n"
            '\n'
            "😩 Posted in a group and got buried in agent comments, DMs and homes that don't fit?\n"
            '📝 Tell me your needs once.\n'
            '🏠 Only homes matching your area, budget and bedrooms, from up to 5 agents at a time.\n'
            '🖼️ Photos and comparison in one place: keep what you like, skip the rest.\n'
            '📅 Book a viewing in the app; the agent confirms the time.\n'
            "🔒 Both sides' contact details show once it's confirmed.\n"
            '✏️ Check or update your request in the mini app.\n'
            '\n'
            'Free for renters.'),
        "short_description": 'Rent in Da Nang without digging through comments: only homes that fit your needs, with photos, viewings booked in-app.',
    },
    'vi': {
        "name": 'Ember · Trợ lý ảo thuê nhà TrueNest',
        "description": (
            'Chào bạn, mình là Ember, trợ lý thuê nhà ở Đà Nẵng (bản thử).\n'
            '\n'
            '😩 Đăng tìm nhà trên nhóm là ngập bình luận, tin nhắn môi giới và căn không đúng ý?\n'
            '📝 Bạn chỉ cần nói nhu cầu một lần.\n'
            '🏠 Chỉ nhận căn khớp khu vực, ngân sách, số phòng, mỗi lượt tối đa 5 môi giới.\n'
            '🖼️ Ảnh và bảng so sánh ở một chỗ. Giữ căn ưng, bỏ qua căn không ưng.\n'
            '📅 Đặt lịch xem ngay trong app, môi giới chốt giờ.\n'
            '🔒 Thông tin liên hệ hai bên chỉ hiện khi đã chốt lịch.\n'
            '✏️ Xem và cập nhật nhu cầu trong mini app.\n'
            '\n'
            'Miễn phí cho người thuê.'),
        "short_description": 'Thuê nhà Đà Nẵng không cần lục bình luận: chỉ căn phù hợp nhu cầu, có ảnh, hẹn xem ngay trong app.',
    },
    'ko': {
        "name": 'Ember · TrueNest 임대 도우미',
        "description": (
            '안녕하세요, 다낭 집 구하기 도우미 Ember예요 (테스트 버전).\n'
            '\n'
            '😩 그룹에 글을 올렸다가 중개인 댓글, DM, 맞지 않는 매물에 파묻히셨나요?\n'
            '📝 원하는 조건을 한 번만 알려 주세요.\n'
            '🏠 지역, 예산, 침실 수에 맞는 매물만, 한 번에 최대 5명의 중개인에게서 받아요.\n'
            '🖼️ 사진과 비교표를 한곳에서 보고, 마음에 드는 집은 저장, 나머지는 건너뛰세요.\n'
            '📅 앱에서 집 보기를 예약하면 중개인이 시간을 확정해요.\n'
            '🔒 양측 연락처는 일정이 확정된 뒤에만 보여요.\n'
            '✏️ 미니 앱에서 요청을 확인하고 수정할 수 있어요.\n'
            '\n'
            '세입자는 무료예요.'),
        "short_description": '댓글 뒤질 필요 없는 다낭 집 구하기: 조건에 맞는 매물만, 사진과 함께, 앱에서 바로 집 보기 예약.',
    },
    'zh': {
        "name": 'Ember · TrueNest 租房助手',
        "description": (
            '你好，我是 Ember，你在岘港的租房小帮手（测试版）。\n'
            '\n'
            '😩 在群里发了找房帖，结果被中介评论、私信和不合适的房源淹没？\n'
            '📝 只需告诉我一次你的需求。\n'
            '🏠 只收到符合你区域、预算和卧室数的房源，每轮最多 5 位中介。\n'
            '🖼️ 照片和对比表集中在一处，喜欢的收藏，其余跳过。\n'
            '📅 在应用内预约看房，由中介确认时间。\n'
            '🔒 看房时间确认后，双方才能看到彼此的联系方式。\n'
            '✏️ 可在小程序中查看和更新需求。\n'
            '\n'
            '租客免费使用。'),
        "short_description": '在岘港租房，不用翻评论：只看符合需求的房源，附照片，在应用内直接预约看房。',
    },
    'ru': {
        "name": 'Ember · помощник TrueNest по аренде',
        "description": (
            'Привет, я Ember, помощник по аренде в Дананге (тестовая версия).\n'
            '\n'
            '😩 Написали в группу и утонули в сообщениях агентов и неподходящих вариантах?\n'
            '📝 Расскажите, что нужно, один раз.\n'
            '🏠 Только жильё по вашему району, бюджету и числу спален, до 5 агентов за раз.\n'
            '🖼️ Фото и сравнение в одном месте, сохраняйте нужное.\n'
            '📅 Запись на просмотр в приложении, агент подтверждает время.\n'
            '🔒 Контакты обеих сторон видны после подтверждения просмотра.\n'
            '✏️ Запрос можно менять в мини-приложении.\n'
            '\n'
            'Для арендаторов бесплатно.'),
        "short_description": 'Аренда в Дананге без поиска по комментариям: только подходящее жильё с фото и запись на просмотр в приложении.',
    },
}


def u16(text):  # Telegram dem gioi han theo don vi UTF-16 (emoji = 2)
    return len(text.encode("utf-16-le")) // 2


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
            assert u16(texts["name"]) <= 64 and u16(texts["description"]) <= 512 and u16(texts["short_description"]) <= 120
            cur_n = (call(tok, "getMyName", p).get("result") or {}).get("name", "")
            cur_d = (call(tok, "getMyDescription", p).get("result") or {}).get("description", "")
            cur_s = (call(tok, "getMyShortDescription", p).get("result") or {}).get("short_description", "")
            print(f"  [{lang or 'mac dinh'}] hien: ten {cur_n!r}, mo ta {len(cur_d)} ky tu, ngan {len(cur_s)} ky tu"
                  f" -> se dat ten {texts['name']!r}, {u16(texts['description'])}/{u16(texts['short_description'])}")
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
