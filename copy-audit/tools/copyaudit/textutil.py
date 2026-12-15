"""Hàm chữ dùng chung: nhận diện tiếng Việt, chữ ký biến động, chữ ký định dạng, băm ổn định."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter

VI_CHARS = "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
VI = re.compile("[%s]" % VI_CHARS, re.I)
LETTERS2 = re.compile(r"[^\W\d_]{2}")
WORD = re.compile(r"\w+", re.U)

# Placeholder: {expr} (f-string / str.format / chỗ trống mini app), ${expr} (JS template), %s %d %(name)s,
# __ADDRESS__ (xưng hô), <<pn>>, [[You]] (token dịch).
_PH = re.compile(
    r"\$\{(?:[^{}]|\{[^{}]*\})*\}"          # ${...} JS
    r"|\{\{|\}\}"                          # dấu ngoặc thoát, bỏ qua
    r"|\{(?:[^{}]|\{[^{}]*\})*\}"          # {...} một tầng lồng
    r"|%\([A-Za-z_]\w*\)[-#0 +]*\d*(?:\.\d+)?[sdifr]"
    r"|%[-#0 +]*\d*(?:\.\d+)?[sdifr]"
    r"|__[A-Z][A-Z_]+__"
    r"|<<\w+>>"
    r"|\[\[\w+\]\]"
)
_TAG = re.compile(r"</?([a-zA-Z][a-zA-Z0-9-]*)\b[^<>]*?/?>")
_URL = re.compile(r"https?://[^\s<>\"')]+|\b[a-z0-9.-]+\.(?:me|com|vn|app|io|net)/[^\s<>\"')]*", re.I)
_CMD = re.compile(r"(?<![\w/])/[a-z][a-z0-9_]{1,31}\b")
_NUM = re.compile(r"(?<![\w{])\d[\d.,]*(?:\s?(?:%|k|tr|triệu|đ|₫|USD|VND))?", re.I)
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅❌⬆-⬇↩↪⤴⤵〰〽㊗㊙️]")
_ENTITY = re.compile(r"&(?:#\d+|#x[0-9a-f]+|[a-z]+);", re.I)
_MD = re.compile(r"(?<!\w)(\*\*|\*|__|_|`{1,3})(?=\S)")


def has_vi(s: str) -> bool:
    return bool(VI.search(s or ""))


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def norm(s: str) -> str:
    """Chuẩn hoá để so khớp nguyên văn: NFC, gộp khoảng trắng, bỏ khoảng trắng đầu/cuối. Không bỏ dấu, không hạ chữ."""
    return re.sub(r"[ \t ]+", " ", nfc(s)).strip()


def placeholders(s: str) -> list[str]:
    """Danh sách placeholder (đã chuẩn hoá khoảng trắng), giữ thứ tự xuất hiện, bỏ {{ }} thoát."""
    out = []
    for m in _PH.finditer(s or ""):
        t = m.group(0)
        if t in ("{{", "}}"):
            continue
        out.append(re.sub(r"\s+", "", t))
    return out


def placeholder_signature(s: str) -> str:
    """Chữ ký biến động: multiset placeholder, sắp xếp. Đổi thứ tự trong câu vẫn giữ chữ ký (tiếng Việt hay đảo vị trí)."""
    c = Counter(placeholders(s))
    return "|".join("%s×%d" % (k, c[k]) if c[k] > 1 else k for k in sorted(c))


def strip_placeholders(s: str) -> str:
    return _PH.sub("\x00", s or "")


def format_features(s: str) -> dict:
    """Các thành phần định dạng mà biên tập không được làm mất: thẻ HTML, URL, lệnh bot, số, emoji, xuống dòng, markdown."""
    body = strip_placeholders(s)
    return {
        "tags": dict(sorted(Counter(re.sub(r"\s.*", "", m.group(0).lower()).rstrip(">/") for m in _TAG.finditer(body)).items())),
        "urls": sorted(set(_URL.findall(body))),
        "commands": sorted(set(_CMD.findall(re.sub(_URL, "", body)))),
        "numbers": sorted(Counter(n.strip() for n in _NUM.findall(re.sub(_TAG, "", re.sub(_URL, "", body)))).elements()),
        "emoji": sorted(Counter(_EMOJI.findall(body)).elements()),
        "newlines": body.count("\n"),
        "entities": sorted(Counter(_ENTITY.findall(body)).elements()),
        "markdown": len(_MD.findall(re.sub(_TAG, "", body))),
    }


def format_signature(s: str) -> str:
    f = format_features(s)
    parts = []
    if f["tags"]:
        parts.append("tags:" + ",".join("%s×%d" % kv for kv in f["tags"].items()))
    for k in ("urls", "commands", "emoji", "entities"):
        if f[k]:
            parts.append("%s:%s" % (k, ",".join(f[k])))
    parts.append("nl:%d" % f["newlines"])
    return ";".join(parts)


def sha(s: str, n: int = 16) -> str:
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()[:n]


def stable_json(o) -> str:
    return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def word_count(s: str) -> int:
    return len(WORD.findall(strip_placeholders(s or "").replace("\x00", " ")))


def is_texty(s: str) -> bool:
    """Có ít nhất hai chữ cái liền nhau ngoài placeholder (loại chuỗi chỉ toàn ký hiệu / biến)."""
    return bool(LETTERS2.search(strip_placeholders(s or "").replace("\x00", " ")))


_SECRET = re.compile(r"(?i)(api[_-]?key|token|secret|password|passwd|bearer)\s*[:=]\s*['\"][^'\"]{8,}['\"]|\b\d{8,10}:[A-Za-z0-9_-]{30,}\b|sk-[A-Za-z0-9_-]{20,}")
_PHONE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.]?\d){9,10}(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def scrub(s: str) -> str:
    """Che bí mật/số điện thoại/email trong đoạn ngữ cảnh code trước khi xuất ra ngoài repo."""
    s = _SECRET.sub("«đã che»", s or "")
    s = _EMAIL.sub("«email»", s)
    return _PHONE.sub(lambda m: m.group(0) if re.fullmatch(r"0905 ?123 ?456", m.group(0).strip()) else "«số ĐT»", s)
