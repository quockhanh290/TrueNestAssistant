"""Dat mo ta + mo ta ngan cho 2 bot staging truoc dot thu moi gioi (27/11/2026). CHUA CHAY: cho Khanh OK.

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

BROKER = {
    "": {  # mac dinh (moi giới dung Telegram tieng Viet hoac khac deu thay ban nay)
        "description": (
            "TrueNest Assistant - trợ lý cho môi giới cho thuê nhà ở Đà Nẵng (bản thử).\n\n"
            "• Chuyển tiếp bài đăng (ảnh + chữ) vào đây, bot tự tạo thẻ căn.\n"
            "• Lưu khách và nhu cầu, bot tìm căn hợp với khách.\n"
            "• Gửi căn cho khách bằng một link có ảnh và bản đồ.\n"
            "• Nối Zalo/WhatsApp để gửi bài từ đó.\n\n"
            "Bấm Bắt đầu để dùng thử."),
        "short_description": "Trợ lý môi giới cho thuê Đà Nẵng: chuyển tiếp bài là có thẻ căn, gửi khách một link.",
    },
}
RENTER = {
    "": {
        "description": (
            "TrueNest helps you rent a home in Da Nang (test version).\n\n"
            "Tell us what you need (area, budget, bedrooms, move-in date). Local agents send you matching homes "
            "with photos, and you book a viewing here."),
        "short_description": "Rent a home in Da Nang: tell us what you need, local agents send matching homes.",
    },
    "vi": {
        "description": (
            "TrueNest giúp bạn thuê nhà ở Đà Nẵng (bản thử).\n\n"
            "Cho biết nhu cầu (khu vực, ngân sách, số phòng ngủ, ngày vào ở). Môi giới địa phương gửi căn hợp "
            "kèm ảnh, bạn đặt lịch xem ngay tại đây."),
        "short_description": "Thuê nhà Đà Nẵng: nói nhu cầu, môi giới địa phương gửi căn hợp kèm ảnh.",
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
            assert len(texts["description"]) <= 512 and len(texts["short_description"]) <= 120
            cur_d = (call(tok, "getMyDescription", p).get("result") or {}).get("description", "")
            cur_s = (call(tok, "getMyShortDescription", p).get("result") or {}).get("short_description", "")
            print(f"  [{lang or 'mac dinh'}] hien: mo ta {len(cur_d)} ky tu, ngan {len(cur_s)} ky tu"
                  f" -> se dat {len(texts['description'])}/{len(texts['short_description'])}")
            if APPLY:
                r1 = call(tok, "setMyDescription", {**p, "description": texts["description"]})
                r2 = call(tok, "setMyShortDescription", {**p, "short_description": texts["short_description"]})
                print(f"    setMyDescription ok={r1.get('ok')} setMyShortDescription ok={r2.get('ok')}")
                rc |= 0 if (r1.get("ok") and r2.get("ok")) else 1
    if not APPLY:
        print("Chua goi set* (them --apply).")
    return rc


if __name__ == "__main__":
    sys.exit(main())
