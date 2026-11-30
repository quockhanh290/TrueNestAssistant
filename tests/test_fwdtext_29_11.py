"""FWDTEXT (Khanh 29/11): chữ tiếng Việt người dùng thấy dùng «chuyển tiếp», không «forward»."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Tệp có chuỗi tiếng Việt gửi môi giới (bot, tin cầu, mini app v3).
FILES = [
    "account/help_commands.py", "db/bridge_links.py", "intake/feat_intake.py",
    "intake/feat_whatsapp.py", "intake/feat_zalo.py", "intake/feat_bridge.py",
    "intake/feat_bridge_link.py", "core/utils.py", "bot.py",
    "whatsapp_bridge/bridge.py", "zalo_bridge/core.js",
    "webapp/static/v3/pages-settings.js",
]
STR = re.compile(r"""("(?:[^"\\n]|\.)*"|'(?:[^'\\n]|\.)*')""")
VI = re.compile(r"[àáảãạăâêôơưđèéìòùỳ]|\b(tin|bài|anh|chị|trên|về|vào|khi)\b", re.I)
FWD = re.compile(r"\bforward(ed|ing)?\b", re.I)


def _offenders(rel):
    bad = []
    for n, line in enumerate((ROOT / rel).read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if s.startswith(("#", "//", "*")):
            continue
        for lit in STR.findall(line):
            if FWD.search(lit) and VI.search(lit) and " " in lit:
                bad.append(f"{rel}:{n}: {lit[:90]}")
    return bad


def test_no_forward_in_vietnamese_user_strings():
    bad = [b for f in FILES for b in _offenders(f)]
    assert not bad, "\n".join(bad)


def test_add_listing_channel_sentence_in_help_page_and_bot():
    sent = "huyển tiếp tin đăng (kèm ảnh) từ Telegram, Zalo, WhatsApp, hoặc chép chữ bài đăng Facebook dán vào"
    assert sent in (ROOT / "bot.py").read_text(encoding="utf-8")
    # HELPMODES (29/11): the /help page draws its steps from account/help_commands.MODES, not static JS text
    assert "Thêm căn: chuyển tiếp hoặc dán tin" in (ROOT / "account/help_commands.py").read_text(encoding="utf-8")
    assert (ROOT / "bot.py").read_text(encoding="utf-8").count(sent) >= 2  # /help + /start
